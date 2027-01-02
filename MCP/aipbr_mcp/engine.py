# -*- coding: utf-8 -*-
"""Code Mode Python SDK (`AIPBRClient`) for AI PBR Studio.

Wraps the existing ComfyUI PBR workflows (`comfy_to_corona.py`), preset catalog
(`presets_data.py`), and shared credit ledger (`pbr_credits_ledger.py`) with:
- Pre-flight credit balance verification & `max_credits` / `max_credits_budget` guardrails
- Zero-cost `dry_run=True` quote mode
- Auto-refund visibility on failure
- Standardized `billing` envelope on every response
- Optional live dispatch to UE5 (8766), 3ds Max (8769), and Blender (8770)
"""

import json
import os
import sys
import time
from typing import Any, Dict, List, Optional

from . import dcc_bridge  # noqa: E402
from . import security  # noqa: E402

_PLUGIN_DIR = security.find_plugin_core_dir()
if _PLUGIN_DIR and _PLUGIN_DIR not in sys.path and os.path.isdir(_PLUGIN_DIR):
    sys.path.insert(0, _PLUGIN_DIR)

import comfy_to_corona  # noqa: E402
import pbr_credits_ledger  # noqa: E402
import presets_data  # noqa: E402
from .pricing import (  # noqa: E402
    BUY_CREDITS_URL,
    LOW_CREDITS_THRESHOLD,
    MAX_BATCH_JOBS,
    build_billing_envelope,
    estimate_batch_cost,
    estimate_single_cost,
    get_pricing_table,
    normalize_credits,
)

# Pipeline IDs are resolved privately server-side (never ship checkpoint filenames in client/MCP).
MODEL_CKPT_MAP: Dict[str, str] = {}


class AIPBRClient:
    """Credit-aware Python SDK for AI PBR Studio (Code Mode & MCP backend)."""

    def __init__(self, default_output_root: str = "") -> None:
        self.default_output_root = (
            str(default_output_root).strip()
            if default_output_root
            else str(comfy_to_corona.DEFAULT_OUTPUT_ROOT)
        )

    def _copy_id(self) -> str:
        try:
            return str(pbr_credits_ledger.get_instance_fingerprint())
        except Exception:
            return "PBR-000000-000000"

    def _current_balance(self, sync_server: bool = True) -> float:
        try:
            return float(pbr_credits_ledger.get_remaining_generations(sync_server=sync_server))
        except Exception:
            return 0.0

    def get_pricing(self) -> Dict[str, Any]:
        """Returns the authoritative credit pricing table (0 credits)."""
        return {"ok": True, "credits_charged": 0, "pricing": get_pricing_table()}

    def get_balance(self, sync_server: bool = True) -> Dict[str, Any]:
        """Returns live credit balance, Copy ID, gateway status, and pricing guide (0 credits)."""
        bal = self._current_balance(sync_server=sync_server)
        bal_norm = normalize_credits(bal)
        copy_id = self._copy_id()
        gw_ok, gw_msg = False, ""
        try:
            gw_ok, gw_msg = comfy_to_corona.test_comfy_connection(timeout_sec=4.0)
        except Exception as exc:
            gw_msg = str(exc)
        low_warn = float(bal_norm) < LOW_CREDITS_THRESHOLD
        return {
            "ok": True,
            "copy_id": copy_id,
            "credits_remaining": bal_norm,
            "low_credits_warning": low_warn,
            "credits_charged": 0,
            "gateway_connected": bool(gw_ok),
            "gateway_status": str(gw_msg),
            "pricing": get_pricing_table(),
            "buy_credits_url": BUY_CREDITS_URL,
            "notice": (
                f"Low balance ({bal_norm} credits left). Top up at {BUY_CREDITS_URL}"
                if low_warn
                else "Each PBR generation deducts credits (1-3 cr, or 0.5-1.5 cr for chord_direct). Failed jobs auto-refund."
            ),
        }

    def list_presets(self, category: str = "", query: str = "", limit: int = 30) -> Dict[str, Any]:
        """Searches built-in AI PBR material presets across all categories (0 credits)."""
        cat_filter = str(category or "").strip().lower()
        q_filter = str(query or "").strip().lower()
        max_items = max(1, min(100, int(limit)))
        items: List[Dict[str, str]] = []
        categories = [{"id": cid, "label": clbl} for cid, clbl in presets_data.PRESET_CATEGORIES_ORDER]
        for cid, plist in presets_data.CATEGORY_PRESET_PROMPTS.items():
            if cat_filter and cid.lower() != cat_filter:
                continue
            for title, prompt_en in plist:
                if q_filter and q_filter not in title.lower() and q_filter not in prompt_en.lower() and q_filter not in cid.lower():
                    continue
                items.append({"category": cid, "title": title, "prompt": prompt_en})
                if len(items) >= max_items:
                    break
            if len(items) >= max_items:
                break
        return {
            "ok": True,
            "credits_charged": 0,
            "count": len(items),
            "categories": categories,
            "presets": items,
        }

    def list_local_library(
        self,
        category: str = "",
        query: str = "",
        limit: int = 30,
        output_root: str = "",
    ) -> Dict[str, Any]:
        """Scans local PBR library folders so agents can reuse existing materials for 0 credits."""
        try:
            root = security.validate_output_dir(output_root, self.default_output_root)
        except ValueError as ve:
            return {
                "ok": False,
                "credits_charged": 0,
                "error_code": "path_not_allowed",
                "error": str(ve),
            }
        cat_filter = str(category or "").strip().lower()
        q_filter = str(query or "").strip().lower()
        max_items = max(1, min(100, int(limit)))
        materials: List[Dict[str, Any]] = []
        if os.path.isdir(root):
            for cat_name in sorted(os.listdir(root)):
                cat_path = os.path.join(root, cat_name)
                if not os.path.isdir(cat_path):
                    continue
                if cat_filter and cat_name.lower() != cat_filter:
                    continue
                for mat_name in sorted(os.listdir(cat_path)):
                    mat_path = os.path.join(cat_path, mat_name)
                    if not os.path.isdir(mat_path):
                        continue
                    if q_filter and q_filter not in mat_name.lower() and q_filter not in cat_name.lower():
                        continue
                    files = [
                        os.path.join(mat_path, fn)
                        for fn in os.listdir(mat_path)
                        if fn.lower().endswith((".png", ".jpg", ".jpeg", ".tga", ".exr", ".tif", ".tiff"))
                    ]
                    if not files:
                        continue
                    slots: Dict[str, str] = {}
                    try:
                        scanned = comfy_to_corona.scan_pbr_textures_from_paths(files)
                        slots = dict(scanned.get("slots") or {})
                    except Exception:
                        pass
                    materials.append({
                        "category": cat_name,
                        "name": mat_name,
                        "material_dir": mat_path,
                        "texture_count": len(files),
                        "slots": slots,
                    })
                    if len(materials) >= max_items:
                        break
                if len(materials) >= max_items:
                    break
        return {
            "ok": True,
            "credits_charged": 0,
            "output_root": root,
            "count": len(materials),
            "materials": materials,
            "tip": "Reuse any local material via pbr_apply_to_dcc for 0 credits before paying to generate a new one.",
        }

    def estimate_cost(
        self,
        jobs: List[Dict[str, Any]],
        max_credits_budget: Optional[float] = None,
        sync_server: bool = False,
    ) -> Dict[str, Any]:
        """Quotes exact credit cost for one or more jobs against current balance (0 credits)."""
        bal = self._current_balance(sync_server=sync_server)
        quote = estimate_batch_cost(jobs, current_balance=bal, max_credits_budget=max_credits_budget)
        quote["ok"] = True
        quote["credits_charged"] = 0
        quote["copy_id"] = self._copy_id()
        return quote

    def check_dcc_bridges(self) -> Dict[str, Any]:
        """Probes live localhost bridges for UE5 (8766), 3ds Max (8769), and Blender (8770) (0 credits)."""
        return {"ok": True, "credits_charged": 0, "bridges": dcc_bridge.check_dcc_bridges()}

    def _preflight_single(
        self,
        quote: Dict[str, Any],
        dry_run: bool,
        max_credits: Optional[float],
    ) -> tuple[float, Optional[Dict[str, Any]]]:
        """Checks live balance & budget guardrail before calling ComfyUI."""
        est_cost = float(quote["credits_cost"])
        bal_before = self._current_balance(sync_server=True)
        copy_id = self._copy_id()
        tier = str(quote["pricing_tier"])

        if dry_run:
            return bal_before, {
                "ok": True,
                "status": "dry_run",
                "message": (
                    f"Dry run complete: this job would cost {quote['credits_cost']} credits "
                    f"(balance: {normalize_credits(bal_before)} -> {normalize_credits(max(0.0, bal_before - est_cost))}). "
                    "Pass dry_run=False to execute and spend credits."
                ),
                "quote": quote,
                "billing": build_billing_envelope(
                    credits_before=bal_before,
                    credits_charged=0,
                    credits_remaining=bal_before,
                    copy_id=copy_id,
                    pricing_tier=tier,
                    dry_run=True,
                    estimated_cost=est_cost,
                ),
            }

        if max_credits is not None and est_cost > float(max_credits) + 1e-6:
            return bal_before, {
                "ok": False,
                "status": "error",
                "error_code": "budget_exceeded",
                "error": (
                    f"Job costs {quote['credits_cost']} credits which exceeds max_credits={normalize_credits(max_credits)}. "
                    "No credits were charged."
                ),
                "quote": quote,
                "billing": build_billing_envelope(
                    credits_before=bal_before,
                    credits_charged=0,
                    credits_remaining=bal_before,
                    copy_id=copy_id,
                    pricing_tier=tier,
                    estimated_cost=est_cost,
                ),
            }

        if bal_before + 1e-6 < est_cost:
            return bal_before, {
                "ok": False,
                "status": "error",
                "error_code": "insufficient_credits",
                "error": (
                    f"Insufficient credits: need {quote['credits_cost']}, have {normalize_credits(bal_before)}. "
                    f"Top up at {BUY_CREDITS_URL}"
                ),
                "quote": quote,
                "billing": build_billing_envelope(
                    credits_before=bal_before,
                    credits_charged=0,
                    credits_remaining=bal_before,
                    copy_id=copy_id,
                    pricing_tier=tier,
                    estimated_cost=est_cost,
                ),
            }
        return bal_before, None

    def generate_material(
        self,
        prompt: str,
        res_px: int = 1024,
        model: str = "chord",
        pattern_scale: float = 2.0,
        seed: Optional[int] = None,
        output_dir: str = "",
        target_dcc: str = "none",
        apply_to_selection: bool = True,
        medit_slot: int = 1,
        uvw_box_mm: float = 1000.0,
        tiling_uv: float = 1.0,
        bump_strength: float = 1.0,
        enable_displacement: bool = False,
        dry_run: bool = False,
        max_credits: Optional[float] = None,
        actor_label: str = "",
        slot_idx: int = 0,
        ue_folder: str = "",
    ) -> Dict[str, Any]:
        """Generates a seamless 5-map PBR material from text prompt (COSTS 1-3 credits; 0 with dry_run=True)."""
        try:
            out_root = security.validate_output_dir(output_dir, self.default_output_root)
            safe_ue_folder = security.validate_ue_folder(ue_folder) if ue_folder else ""
        except ValueError as ve:
            return {
                "ok": False,
                "status": "error",
                "error_code": "path_not_allowed",
                "error": str(ve),
            }
        quote = estimate_single_cost(job_type="txt2pbr", res_px=res_px, model=model)
        bal_before, stop_resp = self._preflight_single(quote, dry_run=dry_run, max_credits=max_credits)
        if stop_resp is not None:
            return stop_resp

        est_cost = float(quote["credits_cost"])
        ckpt = ""
        copy_id = self._copy_id()
        try:
            gen = comfy_to_corona.generate_corona_pbr_from_prompt(
                prompt_text=prompt,
                res_px=quote["res_px"],
                pipeline_mode=quote["model"],
                ckpt_name=ckpt,
                medit_slot=medit_slot,
                apply_to_selection=apply_to_selection,
                uvw_box_mm=uvw_box_mm,
                tiling_uv=tiling_uv,
                bump_strength=bump_strength,
                enable_displacement=enable_displacement,
                output_root=out_root,
                charge_credits=True,
                seed=seed,
                send_to_max=False,
                pattern_scale=float(pattern_scale or 2.0),
            )
        except Exception as exc:
            bal_after = self._current_balance(sync_server=False)
            return {
                "ok": False,
                "status": "error",
                "error_code": "generation_failed",
                "error": str(exc),
                "billing": build_billing_envelope(
                    credits_before=bal_before,
                    credits_charged=0,
                    credits_refunded=est_cost,
                    credits_remaining=bal_after,
                    copy_id=copy_id,
                    pricing_tier=quote["pricing_tier"],
                    estimated_cost=est_cost,
                ),
            }

        dcc_res = dcc_bridge.apply_material_to_dcc(
            target_dcc=target_dcc,
            dest_folder=str(gen.get("dest_folder") or ""),
            material_name=str(gen.get("material_name") or ""),
            category=str(gen.get("category") or "stone"),
            textures=dict(gen.get("textures") or {}),
            apply_to_selection=apply_to_selection,
            medit_slot=medit_slot,
            uvw_box_mm=uvw_box_mm,
            tiling_uv=tiling_uv,
            bump_strength=bump_strength,
            enable_displacement=enable_displacement,
            actor_label=actor_label,
            slot_idx=slot_idx,
            ue_folder=safe_ue_folder,
        )
        bal_after = float(gen.get("credits_remaining", self._current_balance(sync_server=False)))
        return {
            "ok": True,
            "status": "ok",
            "material_name": gen.get("material_name"),
            "category": gen.get("category"),
            "prompt_en": gen.get("prompt_en"),
            "dest_folder": gen.get("dest_folder"),
            "textures": gen.get("textures"),
            "seed": gen.get("seed"),
            "dcc": dcc_res,
            "billing": build_billing_envelope(
                credits_before=bal_before,
                credits_charged=est_cost,
                credits_remaining=bal_after,
                copy_id=copy_id,
                pricing_tier=quote["pricing_tier"],
                estimated_cost=est_cost,
            ),
        }

    def generate_from_reference(
        self,
        image_path: str,
        ref_mode: str = "chord_direct",
        prompt_hint: str = "",
        res_px: int = 1024,
        model: str = "chord",
        denoise: float = 0.55,
        seed: Optional[int] = None,
        output_dir: str = "",
        target_dcc: str = "none",
        apply_to_selection: bool = True,
        medit_slot: int = 1,
        uvw_box_mm: float = 1000.0,
        tiling_uv: float = 1.0,
        bump_strength: float = 1.0,
        enable_displacement: bool = False,
        dry_run: bool = False,
        max_credits: Optional[float] = None,
        actor_label: str = "",
        slot_idx: int = 0,
        ue_folder: str = "",
    ) -> Dict[str, Any]:
        """Generates PBR maps from a reference photo (0.5-1.5 cr for chord_direct, 1-3 cr otherwise)."""
        try:
            out_root = security.validate_output_dir(output_dir, self.default_output_root)
            safe_ue_folder = security.validate_ue_folder(ue_folder) if ue_folder else ""
            safe_img_path = security.validate_reference_image(
                image_path,
                require_exists=False,
                default_root=self.default_output_root,
            )
        except ValueError as ve:
            return {
                "ok": False,
                "status": "error",
                "error_code": "path_not_allowed",
                "error": str(ve),
            }
        quote = estimate_single_cost(job_type="from_reference", res_px=res_px, ref_mode=ref_mode, model=model)
        bal_before, stop_resp = self._preflight_single(quote, dry_run=dry_run, max_credits=max_credits)
        if stop_resp is not None:
            return stop_resp

        try:
            safe_img_path = security.validate_reference_image(
                safe_img_path,
                require_exists=True,
                default_root=self.default_output_root,
            )
        except FileNotFoundError:
            return {
                "ok": False,
                "status": "error",
                "error_code": "file_not_found",
                "error": f"Reference image not found: {image_path}",
                "billing": build_billing_envelope(
                    credits_before=bal_before,
                    credits_charged=0,
                    credits_remaining=bal_before,
                    copy_id=self._copy_id(),
                    pricing_tier=quote["pricing_tier"],
                    estimated_cost=quote["credits_cost"],
                ),
            }
        except ValueError as ve:
            return {
                "ok": False,
                "status": "error",
                "error_code": "path_not_allowed",
                "error": str(ve),
                "billing": build_billing_envelope(
                    credits_before=bal_before,
                    credits_charged=0,
                    credits_remaining=bal_before,
                    copy_id=self._copy_id(),
                    pricing_tier=quote["pricing_tier"],
                    estimated_cost=quote["credits_cost"],
                ),
            }

        est_cost = float(quote["credits_cost"])
        ckpt = ""
        copy_id = self._copy_id()
        try:
            gen = comfy_to_corona.generate_corona_pbr_from_reference(
                reference_image_path=safe_img_path,
                ref_mode=quote["ref_mode"],
                prompt_hint=prompt_hint,
                denoise=float(denoise),
                res_px=quote["res_px"],
                pipeline_mode=quote["model"],
                ckpt_name=ckpt,
                medit_slot=medit_slot,
                apply_to_selection=apply_to_selection,
                uvw_box_mm=uvw_box_mm,
                tiling_uv=tiling_uv,
                bump_strength=bump_strength,
                enable_displacement=enable_displacement,
                output_root=out_root,
                charge_credits=True,
                seed=seed,
                send_to_max=False,
            )
        except Exception as exc:
            bal_after = self._current_balance(sync_server=False)
            return {
                "ok": False,
                "status": "error",
                "error_code": "generation_failed",
                "error": str(exc),
                "billing": build_billing_envelope(
                    credits_before=bal_before,
                    credits_charged=0,
                    credits_refunded=est_cost,
                    credits_remaining=bal_after,
                    copy_id=copy_id,
                    pricing_tier=quote["pricing_tier"],
                    estimated_cost=est_cost,
                ),
            }

        dcc_res = dcc_bridge.apply_material_to_dcc(
            target_dcc=target_dcc,
            dest_folder=str(gen.get("dest_folder") or ""),
            material_name=str(gen.get("material_name") or ""),
            category=str(gen.get("category") or "stone"),
            textures=dict(gen.get("textures") or {}),
            apply_to_selection=apply_to_selection,
            medit_slot=medit_slot,
            uvw_box_mm=uvw_box_mm,
            tiling_uv=tiling_uv,
            bump_strength=bump_strength,
            enable_displacement=enable_displacement,
            actor_label=actor_label,
            slot_idx=slot_idx,
            ue_folder=safe_ue_folder,
        )
        bal_after = float(gen.get("credits_remaining", self._current_balance(sync_server=False)))
        return {
            "ok": True,
            "status": "ok",
            "material_name": gen.get("material_name"),
            "category": gen.get("category"),
            "ref_mode": quote["ref_mode"],
            "dest_folder": gen.get("dest_folder"),
            "textures": gen.get("textures"),
            "seed": gen.get("seed"),
            "dcc": dcc_res,
            "billing": build_billing_envelope(
                credits_before=bal_before,
                credits_charged=est_cost,
                credits_remaining=bal_after,
                copy_id=copy_id,
                pricing_tier=quote["pricing_tier"],
                estimated_cost=est_cost,
            ),
        }

    def generate_bw_mask(
        self,
        prompt: str,
        res_px: int = 1024,
        model: str = "chord",
        seed: Optional[int] = None,
        output_dir: str = "",
        dry_run: bool = False,
        max_credits: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Generates a seamless monochrome B&W blend mask PNG (COSTS 1-3 credits; 0 with dry_run=True)."""
        try:
            out_root = security.validate_output_dir(output_dir, self.default_output_root)
        except ValueError as ve:
            return {
                "ok": False,
                "status": "error",
                "error_code": "path_not_allowed",
                "error": str(ve),
            }
        quote = estimate_single_cost(job_type="bw_mask", res_px=res_px, model=model)
        bal_before, stop_resp = self._preflight_single(quote, dry_run=dry_run, max_credits=max_credits)
        if stop_resp is not None:
            return stop_resp

        est_cost = float(quote["credits_cost"])
        ckpt = ""
        copy_id = self._copy_id()
        try:
            gen = comfy_to_corona.generate_corona_bw_mask_from_prompt(
                prompt_text=prompt,
                res_px=quote["res_px"],
                pipeline_mode=quote["model"],
                ckpt_name=ckpt,
                output_root=out_root,
                charge_credits=True,
                seed=seed,
            )
        except Exception as exc:
            bal_after = self._current_balance(sync_server=False)
            return {
                "ok": False,
                "status": "error",
                "error_code": "generation_failed",
                "error": str(exc),
                "billing": build_billing_envelope(
                    credits_before=bal_before,
                    credits_charged=0,
                    credits_refunded=est_cost,
                    credits_remaining=bal_after,
                    copy_id=copy_id,
                    pricing_tier=quote["pricing_tier"],
                    estimated_cost=est_cost,
                ),
            }

        bal_after = float(gen.get("credits_remaining", self._current_balance(sync_server=False)))
        return {
            "ok": True,
            "status": "ok",
            "mask_name": gen.get("mask_name"),
            "mask_path": gen.get("mask_path"),
            "seed": gen.get("seed"),
            "billing": build_billing_envelope(
                credits_before=bal_before,
                credits_charged=est_cost,
                credits_remaining=bal_after,
                copy_id=copy_id,
                pricing_tier=quote["pricing_tier"],
                estimated_cost=est_cost,
            ),
        }

    def batch_generate(
        self,
        jobs: List[Dict[str, Any]],
        max_credits_budget: float = 10.0,
        stop_on_error: bool = False,
        dry_run: bool = False,
        output_dir: str = "",
    ) -> Dict[str, Any]:
        """Code Mode batch executor with upfront total-cost check & strict budget guardrail."""
        if max_credits_budget is None or float(max_credits_budget) < 0:
            raise ValueError("max_credits_budget must be a non-negative number.")

        try:
            batch_out_root = security.validate_output_dir(output_dir, self.default_output_root)
            for idx, item in enumerate(jobs or []):
                if not isinstance(item, dict):
                    continue
                if item.get("output_dir"):
                    security.validate_output_dir(str(item.get("output_dir")), self.default_output_root)
                if item.get("ue_folder"):
                    security.validate_ue_folder(str(item.get("ue_folder")))
                jt_chk = str(item.get("job_type") or ("from_reference" if item.get("image_path") else "txt2pbr")).strip().lower()
                if jt_chk == "from_reference" and item.get("image_path"):
                    security.validate_reference_image(
                        str(item.get("image_path")),
                        require_exists=False,
                        default_root=self.default_output_root,
                    )
        except ValueError as ve:
            return {
                "ok": False,
                "status": "error",
                "error_code": "path_not_allowed",
                "error": str(ve),
            }

        bal_before = self._current_balance(sync_server=True)
        copy_id = self._copy_id()
        quote = estimate_batch_cost(jobs, current_balance=bal_before, max_credits_budget=max_credits_budget)

        if dry_run:
            return {
                "ok": True,
                "status": "dry_run",
                "message": (
                    f"Dry run complete for {quote['job_count']} jobs: total cost {quote['total_credits']} credits "
                    f"(balance: {quote['current_balance']} -> {quote['balance_after']}, "
                    f"within_budget={quote['within_budget']}). Pass dry_run=False to execute."
                ),
                "quote": quote,
                "billing": build_billing_envelope(
                    credits_before=bal_before,
                    credits_charged=0,
                    credits_remaining=bal_before,
                    copy_id=copy_id,
                    pricing_tier=f"batch_{quote['job_count']}_jobs",
                    dry_run=True,
                    estimated_cost=quote["total_credits"],
                ),
            }

        if not quote["within_budget"]:
            return {
                "ok": False,
                "status": "error",
                "error_code": "budget_exceeded",
                "error": (
                    f"Batch total ({quote['total_credits']} credits) exceeds max_credits_budget "
                    f"({normalize_credits(max_credits_budget)}). Zero jobs executed, zero credits charged."
                ),
                "quote": quote,
                "billing": build_billing_envelope(
                    credits_before=bal_before,
                    credits_charged=0,
                    credits_remaining=bal_before,
                    copy_id=copy_id,
                    pricing_tier=f"batch_{quote['job_count']}_jobs",
                    estimated_cost=quote["total_credits"],
                ),
            }

        if not quote["sufficient_credits"]:
            return {
                "ok": False,
                "status": "error",
                "error_code": "insufficient_credits",
                "error": (
                    f"Insufficient credits for batch: need {quote['total_credits']}, have {quote['current_balance']}. "
                    f"Zero jobs executed. Top up at {BUY_CREDITS_URL}"
                ),
                "quote": quote,
                "billing": build_billing_envelope(
                    credits_before=bal_before,
                    credits_charged=0,
                    credits_remaining=bal_before,
                    copy_id=copy_id,
                    pricing_tier=f"batch_{quote['job_count']}_jobs",
                    estimated_cost=quote["total_credits"],
                ),
            }

        results: List[Dict[str, Any]] = []
        total_charged = 0.0
        total_refunded = 0.0
        succeeded = 0
        failed = 0
        for idx, item in enumerate(jobs):
            jt = str(item.get("job_type") or ("from_reference" if item.get("image_path") else "txt2pbr")).strip().lower()
            out_dir = str(item.get("output_dir") or output_dir or self.default_output_root).strip()
            if jt == "from_reference":
                r = self.generate_from_reference(
                    image_path=str(item.get("image_path") or ""),
                    ref_mode=str(item.get("ref_mode") or "chord_direct"),
                    prompt_hint=str(item.get("prompt_hint") or item.get("prompt") or ""),
                    res_px=int(item.get("res_px", 1024)),
                    model=str(item.get("model") or "chord"),
                    denoise=float(item.get("denoise", 0.55)),
                    seed=item.get("seed"),
                    output_dir=out_dir,
                    target_dcc=str(item.get("target_dcc") or "none"),
                    apply_to_selection=bool(item.get("apply_to_selection", True)),
                    medit_slot=int(item.get("medit_slot", (idx % 24) + 1)),
                    dry_run=False,
                )
            elif jt == "bw_mask":
                r = self.generate_bw_mask(
                    prompt=str(item.get("prompt") or ""),
                    res_px=int(item.get("res_px", 1024)),
                    model=str(item.get("model") or "chord"),
                    seed=item.get("seed"),
                    output_dir=out_dir,
                    dry_run=False,
                )
            else:
                r = self.generate_material(
                    prompt=str(item.get("prompt") or ""),
                    res_px=int(item.get("res_px", 1024)),
                    model=str(item.get("model") or "chord"),
                    pattern_scale=float(item.get("pattern_scale", 2.0)),
                    seed=item.get("seed"),
                    output_dir=out_dir,
                    target_dcc=str(item.get("target_dcc") or "none"),
                    apply_to_selection=bool(item.get("apply_to_selection", True)),
                    medit_slot=int(item.get("medit_slot", (idx % 24) + 1)),
                    dry_run=False,
                )
            b = r.get("billing") or {}
            total_charged += float(b.get("credits_charged") or 0.0)
            total_refunded += float(b.get("credits_refunded") or 0.0)
            if r.get("ok"):
                succeeded += 1
            else:
                failed += 1
                if stop_on_error:
                    results.append(r)
                    break
            results.append(r)

        bal_after = self._current_balance(sync_server=False)
        manifest_path = ""
        manifest_root = batch_out_root
        if manifest_root and os.path.isdir(manifest_root):
            manifest_path = os.path.join(manifest_root, f"batch_manifest_{int(time.time())}.json")
            try:
                with open(manifest_path, "w", encoding="utf-8") as mf:
                    json.dump(
                        {
                            "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                            "succeeded": succeeded,
                            "failed": failed,
                            "results": results,
                        },
                        mf,
                        indent=2,
                        ensure_ascii=False,
                    )
            except Exception:
                manifest_path = ""

        return {
            "ok": failed == 0,
            "status": "ok" if failed == 0 else ("partial" if succeeded > 0 else "error"),
            "succeeded": succeeded,
            "failed": failed,
            "manifest_path": manifest_path,
            "results": results,
            "billing": build_billing_envelope(
                credits_before=bal_before,
                credits_charged=total_charged,
                credits_refunded=total_refunded,
                credits_remaining=bal_after,
                copy_id=copy_id,
                pricing_tier=f"batch_{len(results)}_jobs",
                estimated_cost=quote["total_credits"],
            ),
        }

    def apply_local_material(
        self,
        material_dir: str,
        target_dcc: str = "3dsmax",
        material_name: str = "",
        category: str = "auto",
        apply_to_selection: bool = True,
        medit_slot: int = 1,
        uvw_box_mm: float = 1000.0,
        tiling_uv: float = 1.0,
        bump_strength: float = 1.0,
        enable_displacement: bool = False,
        actor_label: str = "",
        slot_idx: int = 0,
        ue_folder: str = "",
    ) -> Dict[str, Any]:
        """Applies an existing local PBR folder to UE5 / 3ds Max / Blender (0 credits)."""
        try:
            material_dir = security.validate_material_dir(material_dir, self.default_output_root)
            safe_ue_folder = security.validate_ue_folder(ue_folder) if ue_folder else ""
        except ValueError as ve:
            return {
                "ok": False,
                "credits_charged": 0,
                "error_code": "path_not_allowed",
                "error": str(ve),
            }
        if not os.path.isdir(material_dir):
            return {
                "ok": False,
                "credits_charged": 0,
                "error_code": "dir_not_found",
                "error": f"Material folder not found: {material_dir}",
            }
        files = [
            os.path.join(material_dir, fn)
            for fn in os.listdir(material_dir)
            if fn.lower().endswith((".png", ".jpg", ".jpeg", ".tga", ".exr", ".tif", ".tiff"))
        ]
        if not files:
            return {
                "ok": False,
                "credits_charged": 0,
                "error_code": "no_textures",
                "error": f"No texture images found in: {material_dir}",
            }
        scanned = comfy_to_corona.scan_pbr_textures_from_paths(files)
        slots = dict(scanned.get("slots") or {})
        mat_name = str(material_name or "").strip() or os.path.basename(os.path.normpath(material_dir))
        cat = str(category or "auto").strip().lower()
        if cat == "auto":
            parent_name = os.path.basename(os.path.dirname(os.path.normpath(material_dir)))
            cat = parent_name.lower() if parent_name else "stone"
        dcc_res = dcc_bridge.apply_material_to_dcc(
            target_dcc=target_dcc,
            dest_folder=material_dir,
            material_name=mat_name,
            category=cat,
            textures=slots,
            apply_to_selection=apply_to_selection,
            medit_slot=medit_slot,
            uvw_box_mm=uvw_box_mm,
            tiling_uv=tiling_uv,
            bump_strength=bump_strength,
            enable_displacement=enable_displacement,
            actor_label=actor_label,
            slot_idx=slot_idx,
            ue_folder=safe_ue_folder,
        )
        return {
            "ok": True,
            "credits_charged": 0,
            "material_name": mat_name,
            "category": cat,
            "material_dir": material_dir,
            "slots": slots,
            "dcc": dcc_res,
        }
