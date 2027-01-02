# -*- coding: utf-8 -*-
"""Local DCC Bridge dispatcher for AI PBR Studio (UE5, 3ds Max, Blender).

Dedicated non-conflicting localhost TCP ports:
- Unreal Engine 5 (`unreal_bridge.py`):      127.0.0.1:8766
- 3ds Max AI PBR Agent listener:              127.0.0.1:8769  (avoids ComfyUI/3dsmax-mcp 8765!)
- Blender AI PBR Agent listener:              127.0.0.1:8770

Always writes offline drop-in helper scripts (`apply_corona_material.ms` / `apply_blender_material.py`)
into the material folder when dispatching to 3ds Max or Blender so assets can be applied even if
the DCC live listener is not running yet.
"""

import json
import os
import socket
import sys
from typing import Any, Dict, Optional

from . import security

_PLUGIN_DIR = security.find_plugin_core_dir()
if _PLUGIN_DIR and _PLUGIN_DIR not in sys.path and os.path.isdir(_PLUGIN_DIR):
    sys.path.insert(0, _PLUGIN_DIR)

UE5_HOST = "127.0.0.1"
UE5_PORT = 8766
MAX_AGENT_HOST = "127.0.0.1"
MAX_AGENT_PORT = 8769
BLENDER_AGENT_HOST = "127.0.0.1"
BLENDER_AGENT_PORT = 8770


def probe_tcp(host: str, port: int, timeout: float = 0.5) -> bool:
    """Fast TCP reachability probe for a localhost DCC bridge listener."""
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            return True
    except Exception:
        return False


def _send_json_line(host: str, port: int, payload: Dict[str, Any], timeout: float = 10.0) -> Dict[str, Any]:
    body = dict(payload)
    if "token" not in body:
        body["token"] = security.get_or_create_bridge_token()
    raw = (json.dumps(body, ensure_ascii=False) + "\n").encode("utf-8")
    with socket.create_connection((host, int(port)), timeout=timeout) as sock:
        sock.settimeout(timeout)
        sock.sendall(raw)
        chunks = []
        while True:
            buf = sock.recv(65536)
            if not buf:
                break
            chunks.append(buf)
            if b"\n" in buf:
                break
    text = b"".join(chunks).decode("utf-8", errors="replace").strip()
    if not text:
        return {"ok": False, "error": "Empty response from bridge."}
    first_line = text.splitlines()[0]
    try:
        return json.loads(first_line)
    except Exception:
        return {"ok": True, "raw": text[:400]}


def check_dcc_bridges() -> Dict[str, Any]:
    """Returns live status for UE5 (8766), 3ds Max (8769), and Blender (8770) bridges."""
    ue5_online = probe_tcp(UE5_HOST, UE5_PORT)
    max_online = probe_tcp(MAX_AGENT_HOST, MAX_AGENT_PORT)
    blender_online = probe_tcp(BLENDER_AGENT_HOST, BLENDER_AGENT_PORT)
    drop_cmd_path = ""
    try:
        import comfy_to_corona
        drop_cmd_path = str(getattr(comfy_to_corona, "MAX_BRIDGE_CMD_PATH", ""))
    except Exception:
        pass
    return {
        "ue5": {
            "host": UE5_HOST,
            "port": UE5_PORT,
            "online": ue5_online,
            "protocol": "tcp_json_line",
        },
        "3dsmax": {
            "host": MAX_AGENT_HOST,
            "port": MAX_AGENT_PORT,
            "online": max_online,
            "protocol": "tcp_json_line + bridge_cmd_max.ms fallback",
            "drop_file": drop_cmd_path,
            "note": "Uses dedicated port 8769 to avoid conflict with ComfyUI / 3dsmax-mcp on port 8765.",
        },
        "blender": {
            "host": BLENDER_AGENT_HOST,
            "port": BLENDER_AGENT_PORT,
            "online": blender_online,
            "protocol": "tcp_json_line + apply_blender_material.py fallback",
        },
    }


def apply_material_to_3dsmax(
    dest_folder: str,
    material_name: str,
    category: str,
    textures: Dict[str, str],
    apply_to_selection: bool = True,
    medit_slot: int = 1,
    uvw_box_mm: float = 1000.0,
    tiling_uv: float = 1.0,
    bump_strength: float = 1.0,
    enable_displacement: bool = False,
) -> Dict[str, Any]:
    """Builds CoronaPhysicalMtl MAXScript and applies live via port 8769 or saves script + drop file."""
    import comfy_to_corona

    ms_code = comfy_to_corona.build_corona_physical_mtl_maxscript(
        material_name=material_name,
        category=category,
        tex_paths=textures,
        medit_slot=medit_slot,
        apply_to_selection=apply_to_selection,
        uvw_box_mm=uvw_box_mm,
        tiling_uv=tiling_uv,
        bump_strength=bump_strength,
        enable_displacement=enable_displacement,
    )
    script_path = ""
    if dest_folder and os.path.isdir(dest_folder):
        script_path = os.path.join(dest_folder, "apply_corona_material.ms")
        try:
            with open(script_path, "w", encoding="utf-8-sig", newline="\r\n") as sf:
                sf.write(ms_code)
        except Exception:
            script_path = ""

    drop_written = False
    try:
        drop_written = bool(comfy_to_corona.send_maxscript_to_3dsmax(ms_code))
    except Exception:
        drop_written = False

    if probe_tcp(MAX_AGENT_HOST, MAX_AGENT_PORT):
        try:
            resp = _send_json_line(
                MAX_AGENT_HOST,
                MAX_AGENT_PORT,
                {
                    "cmd": "apply_pbr_material",
                    "material_name": material_name,
                    "category": category,
                    "textures": textures,
                    "apply_to_selection": bool(apply_to_selection),
                    "medit_slot": int(medit_slot),
                    "uvw_box_mm": float(uvw_box_mm),
                    "tiling_uv": float(tiling_uv),
                    "bump_strength": float(bump_strength),
                    "enable_displacement": bool(enable_displacement),
                },
                timeout=15.0,
            )
            return {
                "target_dcc": "3dsmax",
                "mode": "live_tcp",
                "port": MAX_AGENT_PORT,
                "applied": bool(resp.get("ok", True)),
                "response": resp,
                "script_path": script_path,
                "drop_written": drop_written,
            }
        except Exception as exc:
            return {
                "target_dcc": "3dsmax",
                "mode": "offline_fallback",
                "port": MAX_AGENT_PORT,
                "applied": False,
                "error": str(exc),
                "script_path": script_path,
                "drop_written": drop_written,
            }

    return {
        "target_dcc": "3dsmax",
        "mode": "offline_script_saved",
        "port": MAX_AGENT_PORT,
        "applied": False,
        "script_path": script_path,
        "drop_written": drop_written,
        "hint": (
            f"3ds Max AI PBR listener on {MAX_AGENT_HOST}:{MAX_AGENT_PORT} is offline. "
            f"Run '{script_path}' via Scripting -> Run Script, or start the listener via aipbr_mcp.dcc_listeners."
        ),
    }


def apply_material_to_ue5(
    dest_folder: str,
    material_name: str,
    category: str,
    textures: Dict[str, str],
    apply_to_selection: bool = True,
    tiling_uv: float = 1.0,
    actor_label: str = "",
    slot_idx: int = 0,
    ue_folder: str = "",
) -> Dict[str, Any]:
    """Imports PBR textures into UE5 (freeze-safe TextureFactory), creates MI, and assigns to actor(s)."""
    target_ue_folder = security.validate_ue_folder(ue_folder)
    if not probe_tcp(UE5_HOST, UE5_PORT):
        return {
            "target_dcc": "ue5",
            "mode": "offline",
            "port": UE5_PORT,
            "applied": False,
            "hint": f"Unreal Engine 5 bridge on {UE5_HOST}:{UE5_PORT} is offline.",
        }

    clean_mat = "".join(ch if (ch.isalnum() or ch == "_") else "_" for ch in str(material_name or "AI_PBR_Mat")).strip("_")
    if not clean_mat:
        clean_mat = "AI_PBR_Mat"
    if not clean_mat.startswith("MI_"):
        mi_name = "MI_" + clean_mat
    else:
        mi_name = clean_mat

    py_payload = f"""import json, os, traceback, unreal

_tex_paths = {json.dumps(textures, ensure_ascii=False)}
_ue_folder = {json.dumps(target_ue_folder, ensure_ascii=False)}
_tex_folder = _ue_folder + "/Textures"
_mi_folder = _ue_folder + "/Materials"
_mi_name = {json.dumps(mi_name, ensure_ascii=False)}
_actor_label = {json.dumps(str(actor_label or "").strip(), ensure_ascii=False)}
_slot_idx = int({int(slot_idx)})
_tiling_uv = float({float(tiling_uv)})
_apply_sel = bool({bool(apply_to_selection)!r})

_res = {{
    "ok": True,
    "mi_path": None,
    "parent_master": None,
    "imported_textures": {{}},
    "bound_params": {{}},
    "assigned_actors": [],
    "saved": [],
    "error": None,
}}

try:
    AT = unreal.AssetToolsHelpers.get_asset_tools()
    EAL = unreal.EditorAssetLibrary
    MEL = unreal.MaterialEditingLibrary
    TCS = unreal.TextureCompressionSettings
    TG = unreal.TextureGroup
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    # 1. Resolve target actors
    targets = []
    if _actor_label:
        all_actors = sub.get_all_level_actors()
        exact = [a for a in all_actors if a.get_actor_label() == _actor_label or a.get_name() == _actor_label]
        if exact:
            targets = exact
        else:
            lbl_l = _actor_label.lower()
            targets = [a for a in all_actors if a.get_actor_label().lower() == lbl_l or lbl_l in a.get_actor_label().lower()]
    elif _apply_sel:
        targets = list(sub.get_selected_level_actors() or [])

    # 2. Pick parent master material (reuse target actor's master when possible)
    parent = None
    if targets:
        for comp in targets[0].get_components_by_class(unreal.StaticMeshComponent):
            if comp.get_num_materials() > _slot_idx:
                cur_m = comp.get_material(_slot_idx)
                if cur_m:
                    if isinstance(cur_m, unreal.MaterialInstance):
                        p = cur_m.get_editor_property("parent")
                        while isinstance(p, unreal.MaterialInstance):
                            p = p.get_editor_property("parent")
                        if isinstance(p, unreal.Material):
                            parent = p
                            break
                    elif isinstance(cur_m, unreal.Material):
                        parent = cur_m
                        break
    if parent is None:
        for cand in (
            "/Game/Textures/ComfyUI/MM_ArchViz_Fabric",
            "/Game/Textures/ComfyUI/MM_ArchViz_PBR",
            "/Game/AI_PBR_Materials/M_AI_PBR_Master",
        ):
            if EAL.does_asset_exist(cand):
                parent = EAL.load_asset(cand)
                if parent:
                    break
    if parent is None:
        raise RuntimeError("No suitable master material found in UE5 project.")
    _res["parent_master"] = parent.get_path_name()

    # 3. Import textures safely via TextureFactory (avoids Interchange hang in run_python)
    _suffix_map = {{
        "albedo": ("BC", True, TCS.TC_DEFAULT, TG.TEXTUREGROUP_WORLD),
        "basecolor": ("BC", True, TCS.TC_DEFAULT, TG.TEXTUREGROUP_WORLD),
        "normal": ("N", False, TCS.TC_NORMALMAP, TG.TEXTUREGROUP_WORLD_NORMAL_MAP),
        "roughness": ("R", False, TCS.TC_MASKS, TG.TEXTUREGROUP_WORLD),
        "metallic": ("M", False, TCS.TC_MASKS, TG.TEXTUREGROUP_WORLD),
        "metalness": ("M", False, TCS.TC_MASKS, TG.TEXTUREGROUP_WORLD),
        "height": ("H", False, TCS.TC_MASKS, TG.TEXTUREGROUP_WORLD),
        "displacement": ("H", False, TCS.TC_MASKS, TG.TEXTUREGROUP_WORLD),
        "ao": ("AO", False, TCS.TC_MASKS, TG.TEXTUREGROUP_WORLD),
    }}
    _clean_tex_base = _mi_name[3:] if _mi_name.startswith("MI_") else _mi_name
    _seen_roles = set()
    for raw_role, src_path in _tex_paths.items():
        role = str(raw_role or "").strip().lower()
        if role not in _suffix_map or not src_path or not os.path.isfile(src_path):
            continue
        norm_role = "albedo" if role == "basecolor" else ("metallic" if role == "metalness" else ("height" if role == "displacement" else role))
        if norm_role in _seen_roles:
            continue
        _seen_roles.add(norm_role)
        suf, is_srgb, comp_set, lod_grp = _suffix_map[role]
        asset_name = "T_" + _clean_tex_base + "_" + suf
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", src_path)
        task.set_editor_property("destination_path", _tex_folder)
        task.set_editor_property("destination_name", asset_name)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", False)
        task.set_editor_property("factory", unreal.TextureFactory())
        AT.import_asset_tasks([task])
        imported_obj = None
        for op in (task.get_editor_property("imported_object_paths") or []):
            imported_obj = EAL.load_asset(op)
            if imported_obj:
                break
        if imported_obj is None:
            cand_p = _tex_folder + "/" + asset_name
            if EAL.does_asset_exist(cand_p):
                imported_obj = EAL.load_asset(cand_p)
        if imported_obj is not None:
            imported_obj.set_editor_property("srgb", is_srgb)
            imported_obj.set_editor_property("compression_settings", comp_set)
            imported_obj.set_editor_property("lod_group", lod_grp)
            _res["imported_textures"][norm_role] = imported_obj.get_path_name()

    # 4. Create unique MI & assign inside ScopedEditorTransaction (undoable with Ctrl+Z)
    mi_asset_name = _mi_name
    mi_pkg_path = _mi_folder + "/" + mi_asset_name
    sfx = 2
    while EAL.does_asset_exist(mi_pkg_path):
        mi_asset_name = _mi_name + "_" + str(sfx)
        mi_pkg_path = _mi_folder + "/" + mi_asset_name
        sfx += 1

    known_tex = [str(n) for n in MEL.get_texture_parameter_names(parent)]
    known_scl = [str(n) for n in MEL.get_scalar_parameter_names(parent)]

    _param_cands = {{
        "albedo": ("AlbedoTexture", "BaseColor_Map", "BaseColorTexture", "Albedo"),
        "normal": ("NormalTexture", "Normal_Map", "Normal"),
        "roughness": ("RoughnessTexture", "Roughness_Map", "Roughness"),
        "metallic": ("MetallicTexture", "Metallic_Map", "Metallic"),
        "height": ("HeightTexture", "Height_Map", "Height"),
    }}

    with unreal.ScopedEditorTransaction("ArchViz: AI PBR MCP Apply"):
        mi = AT.create_asset(mi_asset_name, _mi_folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, parent)
        for role, tex_path in _res["imported_textures"].items():
            tex_obj = EAL.load_asset(tex_path)
            if tex_obj is None:
                continue
            for pname in _param_cands.get(role, ()):
                if pname in known_tex:
                    MEL.set_material_instance_texture_parameter_value(mi, pname, tex_obj)
                    _res["bound_params"][pname] = tex_path
                    break
        for tname in ("UV_Tiling", "Tiling", "UVScale"):
            if tname in known_scl:
                MEL.set_material_instance_scalar_parameter_value(mi, tname, _tiling_uv)
                _res["bound_params"][tname] = _tiling_uv
                break
        if "Metallic_Strength" in known_scl and "MetallicTexture" in _res["bound_params"]:
            MEL.set_material_instance_scalar_parameter_value(mi, "Metallic_Strength", 1.0)
            _res["bound_params"]["Metallic_Strength"] = 1.0
        elif "Metallic_Strength" in known_scl:
            MEL.set_material_instance_scalar_parameter_value(mi, "Metallic_Strength", 0.0)
            _res["bound_params"]["Metallic_Strength"] = 0.0
        MEL.update_material_instance(mi)
        _res["mi_path"] = mi.get_path_name()

        for act in targets:
            for comp in act.get_components_by_class(unreal.StaticMeshComponent):
                if comp.get_num_materials() > _slot_idx:
                    comp.modify()
                    comp.set_material(_slot_idx, mi)
                    _res["assigned_actors"].append({{
                        "label": act.get_actor_label(),
                        "name": act.get_name(),
                        "component": comp.get_name(),
                        "slot_idx": _slot_idx,
                    }})
except Exception:
    _res["ok"] = False
    _res["error"] = traceback.format_exc(limit=5)

result = json.dumps(_res, ensure_ascii=False)
"""
    try:
        resp = _send_json_line(UE5_HOST, UE5_PORT, {"cmd": "exec", "code": py_payload}, timeout=60.0)
        parsed_inner = None
        if resp.get("ok") and isinstance(resp.get("result"), str):
            try:
                parsed_inner = json.loads(resp["result"])
            except Exception:
                parsed_inner = None
        if isinstance(parsed_inner, dict):
            return {
                "target_dcc": "ue5",
                "mode": "live_tcp",
                "port": UE5_PORT,
                "applied": bool(parsed_inner.get("ok")),
                "ue5_result": parsed_inner,
            }
        return {
            "target_dcc": "ue5",
            "mode": "live_tcp",
            "port": UE5_PORT,
            "applied": bool(resp.get("ok")),
            "response": resp,
        }
    except Exception as exc:
        return {
            "target_dcc": "ue5",
            "mode": "error",
            "port": UE5_PORT,
            "applied": False,
            "error": str(exc),
        }


def apply_material_to_blender(
    dest_folder: str,
    material_name: str,
    category: str,
    textures: Dict[str, str],
    apply_to_selection: bool = True,
    tiling_uv: float = 1.0,
) -> Dict[str, Any]:
    """Saves a Blender material-builder script and dispatches live via port 8770 if running."""
    blender_dir = security.find_blender_addon_dir()
    py_code = f"""# -*- coding: utf-8 -*-
import os, sys
_bdir = os.environ.get("AIPBR_BLENDER_DIR", "").strip() or {blender_dir!r}
if _bdir and _bdir not in sys.path and os.path.isdir(_bdir):
    sys.path.insert(0, _bdir)
from ai_pbr_material_studio import blender_material_builder as bmb
_tex = {json.dumps(textures, ensure_ascii=False)}
_res = bmb.build_and_assign_pbr_material(
    material_name={json.dumps(material_name, ensure_ascii=False)},
    textures=_tex,
    category={json.dumps(category, ensure_ascii=False)},
    tiling_uv={float(tiling_uv)!r},
    apply_to_selection={bool(apply_to_selection)!r},
) if hasattr(bmb, "build_and_assign_pbr_material") else None
print("AIPBR_BLENDER_APPLIED:", _res)
"""
    script_path = ""
    if dest_folder and os.path.isdir(dest_folder):
        script_path = os.path.join(dest_folder, "apply_blender_material.py")
        try:
            with open(script_path, "w", encoding="utf-8") as bf:
                bf.write(py_code)
        except Exception:
            script_path = ""

    if probe_tcp(BLENDER_AGENT_HOST, BLENDER_AGENT_PORT):
        try:
            resp = _send_json_line(
                BLENDER_AGENT_HOST,
                BLENDER_AGENT_PORT,
                {
                    "cmd": "apply_pbr_material",
                    "material_name": material_name,
                    "category": category,
                    "textures": textures,
                    "apply_to_selection": bool(apply_to_selection),
                    "tiling_uv": float(tiling_uv),
                },
                timeout=20.0,
            )
            return {
                "target_dcc": "blender",
                "mode": "live_tcp",
                "port": BLENDER_AGENT_PORT,
                "applied": bool(resp.get("ok", True)),
                "response": resp,
                "script_path": script_path,
            }
        except Exception as exc:
            return {
                "target_dcc": "blender",
                "mode": "offline_fallback",
                "port": BLENDER_AGENT_PORT,
                "applied": False,
                "error": str(exc),
                "script_path": script_path,
            }

    return {
        "target_dcc": "blender",
        "mode": "offline_script_saved",
        "port": BLENDER_AGENT_PORT,
        "applied": False,
        "script_path": script_path,
        "hint": (
            f"Blender AI PBR listener on {BLENDER_AGENT_HOST}:{BLENDER_AGENT_PORT} is offline. "
            f"Run '{script_path}' inside Blender Scripting workspace or start the listener."
        ),
    }


def apply_material_to_dcc(
    target_dcc: str,
    dest_folder: str,
    material_name: str,
    category: str,
    textures: Dict[str, str],
    apply_to_selection: bool = True,
    medit_slot: int = 1,
    uvw_box_mm: float = 1000.0,
    tiling_uv: float = 1.0,
    bump_strength: float = 1.0,
    enable_displacement: bool = False,
    actor_label: str = "",
    slot_idx: int = 0,
    ue_folder: str = "",
) -> Optional[Dict[str, Any]]:
    """Dispatches generated or local PBR textures to the requested DCC target."""
    tgt = str(target_dcc or "none").strip().lower()
    if tgt in ("", "none", "disk"):
        return None
    if tgt in ("3dsmax", "max", "corona"):
        return apply_material_to_3dsmax(
            dest_folder=dest_folder,
            material_name=material_name,
            category=category,
            textures=textures,
            apply_to_selection=apply_to_selection,
            medit_slot=medit_slot,
            uvw_box_mm=uvw_box_mm,
            tiling_uv=tiling_uv,
            bump_strength=bump_strength,
            enable_displacement=enable_displacement,
        )
    if tgt in ("ue5", "unreal", "ue"):
        return apply_material_to_ue5(
            dest_folder=dest_folder,
            material_name=material_name,
            category=category,
            textures=textures,
            apply_to_selection=apply_to_selection,
            tiling_uv=tiling_uv,
            actor_label=actor_label,
            slot_idx=slot_idx,
            ue_folder=ue_folder,
        )
    if tgt in ("blender", "bpy"):
        return apply_material_to_blender(
            dest_folder=dest_folder,
            material_name=material_name,
            category=category,
            textures=textures,
            apply_to_selection=apply_to_selection,
            tiling_uv=tiling_uv,
        )
    raise ValueError(f"Unsupported target_dcc '{target_dcc}'. Expected one of: none, 3dsmax, ue5, blender.")
