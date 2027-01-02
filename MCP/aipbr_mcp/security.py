# -*- coding: utf-8 -*-
"""Security helpers for AI PBR Studio MCP, Code Mode SDK, and local DCC bridges.

Provides:
- Per-user shared secret token for localhost DCC TCP bridges (`%LOCALAPPDATA%\\UE5PBRStudio\\bridge_token`).
- Constant-time token verification & HTTP verb probe detection (anti DNS-rebinding / browser CSRF).
- Strict path allowlists for output directories, material folders, reference images, and UE5 `/Game/...` paths.
"""

from __future__ import annotations

import glob
import hmac
import os
import re
import secrets
import subprocess
from typing import List, Optional

BRIDGE_TOKEN_ENV = "PBR_DCC_BRIDGE_TOKEN"
BRIDGE_TOKEN_PATH = os.path.join(
    os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"),
    "UE5PBRStudio",
    "bridge_token",
)

_HTTP_PREFIXES = (
    b"GET ",
    b"POST ",
    b"PUT ",
    b"DELETE ",
    b"HEAD ",
    b"OPTIONS ",
    b"PATCH ",
    b"CONNECT ",
)

ALLOWED_IMAGE_EXTS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".tga",
    ".tif",
    ".tiff",
    ".bmp",
    ".exr",
}

FORBIDDEN_PATH_PARTS = (
    "windows\\system32",
    "windows\\syswow64",
    "windows/system32",
    "windows/syswow64",
    "program files",
    "start menu\\programs\\startup",
    "start menu/programs/startup",
    "scripts\\startup",
    "scripts/startup",
    "\\.ssh",
    "/.ssh",
    "\\.aws",
    "/.aws",
    "\\.gemini",
    "/.gemini",
)

_UE_FOLDER_RE = re.compile(r"^/Game(?:/[A-Za-z0-9_.-]+)*$")


def get_package_parent_dir() -> str:
    """Returns the directory containing the `aipbr_mcp` package."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def find_plugin_core_dir() -> str:
    """Locates the shared AI PBR core module folder (comfy_to_corona, pbr_credits_ledger, presets_data)."""
    pkg_parent = get_package_parent_dir()
    repo_root = os.path.dirname(pkg_parent)
    local_app = os.environ.get("LOCALAPPDATA") or ""
    candidates: List[str] = [
        (os.environ.get("AIPBR_PLUGIN_DIR") or "").strip(),
        os.path.join(pkg_parent, "Corona_ComfyUI_PBR_Plugin"),
        os.path.join(repo_root, "3dsMax"),
        os.path.join(pkg_parent, "3dsMax"),
        os.path.join(repo_root, "AIPBRMaterialStudio", "Content", "Python"),
    ]
    if local_app:
        candidates.extend(
            sorted(
                glob.glob(os.path.join(local_app, "Autodesk", "3dsMax", "*", "ENU", "scripts", "AIPBRMaterialStudio")),
                reverse=True,
            )
        )
    first_existing = ""
    for cand in candidates:
        if not cand or not os.path.isdir(cand):
            continue
        if not first_existing:
            first_existing = cand
        if os.path.isfile(os.path.join(cand, "comfy_to_corona.py")):
            return cand
    return first_existing


def find_blender_addon_dir() -> str:
    """Locates the Blender AI PBR Studio add-on folder if present."""
    pkg_parent = get_package_parent_dir()
    repo_root = os.path.dirname(pkg_parent)
    candidates = [
        (os.environ.get("AIPBR_BLENDER_DIR") or "").strip(),
        os.path.join(pkg_parent, "Blender_PBR_Studio"),
        os.path.join(repo_root, "Blender"),
    ]
    for cand in candidates:
        if cand and os.path.isdir(cand):
            return cand
    return ""


_WORKSPACE_ROOT = (os.environ.get("AIPBR_WORKSPACE_ROOT") or "").strip() or get_package_parent_dir()


def _restrict_file_permissions(path: str) -> None:
    """Best-effort restrict token file permissions to the current OS user."""
    try:
        if os.name == "nt":
            username = (os.environ.get("USERNAME") or os.environ.get("USER") or "").strip()
            if username:
                subprocess.run(
                    ["icacls", path, "/inheritance:r", "/grant:r", f"{username}:F"],
                    shell=False,
                    capture_output=True,
                    timeout=5,
                    check=False,
                )
        else:
            os.chmod(path, 0o600)
    except Exception:
        pass


def read_bridge_token() -> str:
    """Reads the local DCC bridge token from env or disk without creating a new one."""
    env_tok = (os.environ.get(BRIDGE_TOKEN_ENV) or "").strip()
    if env_tok:
        return env_tok
    try:
        if os.path.isfile(BRIDGE_TOKEN_PATH):
            with open(BRIDGE_TOKEN_PATH, "r", encoding="utf-8") as f:
                return f.read().strip()
    except Exception:
        pass
    return ""


def get_or_create_bridge_token() -> str:
    """Returns the per-user DCC bridge token, generating and locking it down if missing."""
    tok = read_bridge_token()
    if tok:
        return tok
    new_tok = secrets.token_urlsafe(32)
    parent = os.path.dirname(BRIDGE_TOKEN_PATH)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(BRIDGE_TOKEN_PATH, "w", encoding="utf-8") as f:
        f.write(new_tok)
    _restrict_file_permissions(BRIDGE_TOKEN_PATH)
    return new_tok


def verify_bridge_token(provided: str) -> bool:
    """Constant-time verification of a client-supplied DCC bridge token."""
    cand = str(provided or "").strip()
    if not cand:
        return False
    expected = get_or_create_bridge_token()
    if not expected:
        return False
    return hmac.compare_digest(cand.encode("utf-8"), expected.encode("utf-8"))


def is_http_probe(raw_bytes: bytes) -> bool:
    """Detects HTTP verb prefixes sent to raw JSON-line TCP sockets (browser/CSRF probes)."""
    head = bytes(raw_bytes or b"").lstrip()[:12].upper()
    return any(head.startswith(p) for p in _HTTP_PREFIXES)


def _has_forbidden_segment(path_str: str) -> bool:
    low = str(path_str or "").replace("/", "\\").lower()
    if "\\windows\\" in low or low.endswith("\\windows"):
        return True
    if low.startswith(("c:\\windows", "d:\\windows")):
        return True
    for part in FORBIDDEN_PATH_PARTS:
        p_norm = part.replace("/", "\\").lower()
        if p_norm in low:
            return True
    return False


def _is_within_root(target_real: str, root_real: str) -> bool:
    try:
        t_norm = os.path.normcase(os.path.realpath(target_real))
        r_norm = os.path.normcase(os.path.realpath(root_real))
        return os.path.commonpath([t_norm, r_norm]) == r_norm
    except Exception:
        return False


def get_allowed_write_roots(default_root: str = "") -> List[str]:
    """Returns canonical realpaths allowed for reading/writing generated PBR folders & scripts."""
    candidates: List[str] = []
    if default_root:
        candidates.append(default_root)
    if os.path.isdir(_WORKSPACE_ROOT):
        candidates.append(_WORKSPACE_ROOT)
    extra_raw = (os.environ.get("AIPBR_ALLOWED_DIRS") or "").strip()
    if extra_raw:
        for chunk in re.split(f"[{re.escape(os.pathsep)},]", extra_raw):
            c = chunk.strip()
            if c:
                candidates.append(c)

    roots: List[str] = []
    seen = set()
    for cand in candidates:
        rp = os.path.realpath(cand)
        key = os.path.normcase(rp)
        if key not in seen:
            seen.add(key)
            roots.append(rp)
    return roots


def _get_allowed_read_image_roots(default_root: str = "") -> List[str]:
    """Returns canonical realpaths allowed for reference images (workspace + user media folders)."""
    roots = get_allowed_write_roots(default_root)
    home = os.path.expanduser("~")
    extras = [
        os.path.join(home, "Desktop"),
        os.path.join(home, "Downloads"),
        os.path.join(home, "Documents"),
        os.path.join(home, "Pictures"),
        os.path.join(home, "OneDrive"),
        os.environ.get("TEMP") or "",
        os.environ.get("TMP") or "",
    ]
    seen = {os.path.normcase(r) for r in roots}
    for cand in extras:
        if not cand:
            continue
        rp = os.path.realpath(cand)
        key = os.path.normcase(rp)
        if key not in seen:
            seen.add(key)
            roots.append(rp)
    return roots


def validate_output_dir(path: str, default_root: str) -> str:
    """Validates that an output directory is inside allowlisted workspace roots."""
    raw = str(path or "").strip()
    if not raw:
        return os.path.realpath(default_root)
    if _has_forbidden_segment(raw):
        raise ValueError(f"Output directory is forbidden: {raw}")
    rp = os.path.realpath(raw)
    if _has_forbidden_segment(rp):
        raise ValueError(f"Output directory resolves to a forbidden location: {rp}")
    allowed = get_allowed_write_roots(default_root)
    if not any(_is_within_root(rp, root) for root in allowed):
        raise ValueError(
            f"Output directory '{raw}' is outside allowed roots. "
            "Configure AIPBR_ALLOWED_DIRS to permit an additional directory."
        )
    return rp


def validate_material_dir(path: str, default_root: str) -> str:
    """Validates that a material folder to apply to DCC is inside allowlisted workspace roots."""
    raw = str(path or "").strip()
    if not raw:
        raise ValueError("material_dir must not be empty.")
    if _has_forbidden_segment(raw):
        raise ValueError(f"Material directory is forbidden: {raw}")
    rp = os.path.realpath(raw)
    if _has_forbidden_segment(rp):
        raise ValueError(f"Material directory resolves to a forbidden location: {rp}")
    allowed = get_allowed_write_roots(default_root)
    if not any(_is_within_root(rp, root) for root in allowed):
        raise ValueError(
            f"Material directory '{raw}' is outside allowed roots. "
            "Configure AIPBR_ALLOWED_DIRS to permit an additional directory."
        )
    return rp


def validate_reference_image(
    path: str,
    require_exists: bool = True,
    default_root: str = "",
) -> str:
    """Validates reference image extension, forbidden segments, and (when existing) allowed roots."""
    raw = str(path or "").strip()
    if not raw:
        raise ValueError("image_path must not be empty.")
    ext = os.path.splitext(raw)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTS:
        raise ValueError(
            f"Unsupported reference image extension '{ext or '(none)'}'. "
            f"Allowed: {', '.join(sorted(ALLOWED_IMAGE_EXTS))}"
        )
    if _has_forbidden_segment(raw):
        raise ValueError(f"Reference image path is forbidden: {raw}")
    if not require_exists:
        return raw

    rp = os.path.realpath(raw)
    if _has_forbidden_segment(rp):
        raise ValueError(f"Reference image resolves to a forbidden location: {rp}")
    if not os.path.isfile(rp):
        raise FileNotFoundError(f"Reference image not found: {raw}")
    allowed = _get_allowed_read_image_roots(default_root)
    if not any(_is_within_root(rp, root) for root in allowed):
        raise ValueError(
            f"Reference image '{raw}' is outside allowed directories. "
            "Configure AIPBR_ALLOWED_DIRS to permit an additional directory."
        )
    return rp


def validate_ue_folder(ue_folder: Optional[str]) -> str:
    """Validates Unreal Engine Content Browser destination path (`^/Game(?:/[A-Za-z0-9_.-]+)*$`)."""
    raw = str(ue_folder or "").strip().rstrip("/")
    if not raw:
        return "/Game/ArchViz/AI_PBR_MCP"
    if ".." in raw or "\\" in raw or "//" in raw:
        raise ValueError(f"Invalid Unreal folder path (traversal or illegal separator): {raw}")
    if not _UE_FOLDER_RE.fullmatch(raw):
        raise ValueError(
            f"Invalid Unreal folder path '{raw}'. Expected format '/Game/Subfolder/Name'."
        )
    return raw
