# -*- coding: utf-8 -*-
"""Optional localhost TCP JSON-line listeners for live AI PBR Studio DCC bridging.

Run inside 3ds Max Python (`start_max_pbr_agent_listener()`) on port 8769
or inside Blender Python (`start_blender_pbr_agent_listener()`) on port 8770.
Security model:
- Strictly bound to 127.0.0.1 (never collides with ComfyUI / 3dsmax-mcp 8765 or UE5 8766).
- Requires valid per-user bridge token (`%LOCALAPPDATA%\\UE5PBRStudio\\bridge_token` or `PBR_DCC_BRIDGE_TOKEN`).
- Drops HTTP verb probes immediately (anti browser-CSRF / DNS-rebinding).
- Enforces typed RPC only (`ping` and `apply_pbr_material`) — ZERO raw `exec` / `exec_mxs`.
"""

import json
import os
import queue
import socket
import sys
import threading
import traceback
from typing import Dict, Optional

from . import security

MAX_AGENT_PORT = 8769
BLENDER_AGENT_PORT = 8770
MAX_LINE_BYTES = 262_144  # 256 KB cap


def _validate_texture_map(raw_textures: object) -> Dict[str, str]:
    if not isinstance(raw_textures, dict):
        raise ValueError("'textures' must be a JSON object mapping slot -> local image path.")
    validated: Dict[str, str] = {}
    for slot, path_val in raw_textures.items():
        if not path_val:
            continue
        slot_name = str(slot).strip().lower()
        validated[slot_name] = security.validate_reference_image(str(path_val), require_exists=True)
    if not validated:
        raise ValueError("No valid texture paths provided in 'textures'.")
    return validated


def _serve_queue(
    host: str,
    port: int,
    jobs: "queue.Queue",
    stop_event: Optional[threading.Event] = None,
) -> None:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((host, int(port)))
    srv.listen(4)
    srv.settimeout(0.5)
    try:
        while stop_event is None or not stop_event.is_set():
            try:
                conn, _addr = srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            try:
                conn.settimeout(5.0)
                chunks = []
                total = 0
                oversized = False
                while True:
                    buf = conn.recv(65536)
                    if not buf:
                        break
                    total += len(buf)
                    if total > MAX_LINE_BYTES:
                        oversized = True
                        break
                    chunks.append(buf)
                    if b"\n" in buf:
                        break
                if oversized:
                    conn.sendall(b'{"ok": false, "error": "request too large"}\n')
                    continue
                raw_bytes = b"".join(chunks)
                if security.is_http_probe(raw_bytes):
                    # Drop HTTP requests immediately without replying with CORS or executing.
                    continue
                raw = raw_bytes.decode("utf-8", errors="replace").strip()
                if not raw:
                    conn.sendall(b'{"ok": false, "error": "empty request"}\n')
                    continue
                req = json.loads(raw.splitlines()[0])
                if not isinstance(req, dict):
                    conn.sendall(b'{"ok": false, "error": "request must be a JSON object"}\n')
                    continue
                if not security.verify_bridge_token(str(req.get("token") or "")):
                    conn.sendall(b'{"ok": false, "error": "unauthorized: valid bridge token required"}\n')
                    continue
                done_evt = threading.Event()
                box: dict = {}
                jobs.put((req, box, done_evt))
                done_evt.wait(timeout=45.0)
                resp = box.get("resp") or {"ok": False, "error": "main-thread timeout"}
                conn.sendall((json.dumps(resp, ensure_ascii=False) + "\n").encode("utf-8"))
            except Exception as exc:
                err = {"ok": False, "error": str(exc), "trace": traceback.format_exc()[-500:]}
                try:
                    conn.sendall((json.dumps(err, ensure_ascii=False) + "\n").encode("utf-8"))
                except Exception:
                    pass
            finally:
                try:
                    conn.close()
                except Exception:
                    pass
    finally:
        try:
            srv.close()
        except Exception:
            pass


def start_max_pbr_agent_listener(port: int = MAX_AGENT_PORT):
    """Starts a token-authenticated typed AI PBR listener inside 3ds Max on 127.0.0.1:8769."""
    from pymxs import runtime as rt
    try:
        from PySide6 import QtCore
    except ImportError:
        from PySide2 import QtCore

    plugin_dir = security.find_plugin_core_dir()
    if plugin_dir and plugin_dir not in sys.path and os.path.isdir(plugin_dir):
        sys.path.insert(0, plugin_dir)

    security.get_or_create_bridge_token()
    jobs: "queue.Queue" = queue.Queue()

    def _pump():
        while not jobs.empty():
            req, box, evt = jobs.get_nowait()
            try:
                cmd = str(req.get("cmd") or "").strip().lower()
                if cmd == "ping":
                    box["resp"] = {"ok": True, "dcc": "3dsmax", "port": port, "auth": "token"}
                elif cmd == "apply_pbr_material":
                    import comfy_to_corona

                    tex_paths = _validate_texture_map(req.get("textures"))
                    ms_code = comfy_to_corona.build_corona_physical_mtl_maxscript(
                        material_name=str(req.get("material_name") or "AI_PBR_Mat")[:128],
                        category=str(req.get("category") or "stone")[:64],
                        tex_paths=tex_paths,
                        medit_slot=max(1, min(24, int(req.get("medit_slot", 1)))),
                        apply_to_selection=bool(req.get("apply_to_selection", True)),
                        uvw_box_mm=max(1.0, float(req.get("uvw_box_mm", 1000.0))),
                        tiling_uv=max(0.01, float(req.get("tiling_uv", 1.0))),
                        bump_strength=float(req.get("bump_strength", 1.0)),
                        enable_displacement=bool(req.get("enable_displacement", False)),
                    )
                    res = rt.execute(ms_code)
                    box["resp"] = {"ok": True, "result": str(res) if res is not None else ""}
                else:
                    box["resp"] = {"ok": False, "error": f"unknown or disallowed cmd: {cmd}"}
            except Exception as exc:
                box["resp"] = {"ok": False, "error": str(exc)}
            finally:
                evt.set()

    timer = QtCore.QTimer()
    timer.timeout.connect(_pump)
    timer.start(80)
    t = threading.Thread(target=_serve_queue, args=("127.0.0.1", port, jobs), daemon=True)
    t.start()
    print(f"[AI PBR Studio] 3ds Max typed agent listener ready on 127.0.0.1:{port} (token auth ON)")
    return timer


def start_blender_pbr_agent_listener(port: int = BLENDER_AGENT_PORT):
    """Starts a token-authenticated typed AI PBR listener inside Blender on 127.0.0.1:8770."""
    import bpy  # noqa: F401

    bdir = security.find_blender_addon_dir()
    if bdir and bdir not in sys.path and os.path.isdir(bdir):
        sys.path.insert(0, bdir)

    security.get_or_create_bridge_token()
    jobs: "queue.Queue" = queue.Queue()

    def _pump():
        while not jobs.empty():
            req, box, evt = jobs.get_nowait()
            try:
                cmd = str(req.get("cmd") or "").strip().lower()
                if cmd == "ping":
                    box["resp"] = {"ok": True, "dcc": "blender", "port": port, "auth": "token"}
                elif cmd == "apply_pbr_material":
                    from ai_pbr_material_studio import blender_material_builder as bmb

                    tex_paths = _validate_texture_map(req.get("textures"))
                    if not hasattr(bmb, "build_and_assign_pbr_material"):
                        raise RuntimeError("blender_material_builder.build_and_assign_pbr_material is unavailable.")
                    res = bmb.build_and_assign_pbr_material(
                        material_name=str(req.get("material_name") or "AI_PBR_Mat")[:128],
                        textures=tex_paths,
                        category=str(req.get("category") or "stone")[:64],
                        tiling_uv=max(0.01, float(req.get("tiling_uv", 1.0))),
                        apply_to_selection=bool(req.get("apply_to_selection", True)),
                    )
                    box["resp"] = {"ok": True, "result": res}
                else:
                    box["resp"] = {"ok": False, "error": f"unknown or disallowed cmd: {cmd}"}
            except Exception as exc:
                box["resp"] = {"ok": False, "error": str(exc)}
            finally:
                evt.set()
        return 0.08

    bpy.app.timers.register(_pump, persistent=True)
    t = threading.Thread(target=_serve_queue, args=("127.0.0.1", port, jobs), daemon=True)
    t.start()
    print(f"[AI PBR Studio] Blender typed agent listener ready on 127.0.0.1:{port} (token auth ON)")
