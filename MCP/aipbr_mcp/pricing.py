# -*- coding: utf-8 -*-
"""Authoritative credit pricing, cost estimation, and billing envelopes for AI PBR Studio.

Mirrors the exact server-side charging math enforced by:
- Corona_ComfyUI_PBR_Plugin/pbr_credits_ledger.py
- server-side PBR gateway (/v1/pbr/submit)
- license_tools/audit_dashboard_server.py (/api/check_balance)
"""

from typing import Any, Dict, List, Optional, Union

BUY_CREDITS_URL = "https://danyasuhonosenko-ops.github.io/GitHub_Release_UE5_Material_Studio/#pricing"
LOW_CREDITS_THRESHOLD = 10

VALID_RESOLUTIONS = (512, 1024, 2048, 4096)
VALID_MODELS = ("chord", "da2", "flux_chord", "wan_chord", "tatami")
VALID_REF_MODES = ("chord_direct", "img2img_seamless", "ai_vision_pbr", "outpaint_4x")
VALID_JOB_TYPES = ("txt2pbr", "from_reference", "bw_mask")

BASE_COST_BY_RES: Dict[int, float] = {
    512: 1.0,
    1024: 1.0,
    2048: 2.0,
    4096: 3.0,
}

MAX_BATCH_JOBS = 20
REFUND_POLICY = "Automatic full refund if ComfyUI generation fails or upstream gateway is unreachable."

PRICING_TABLE: Dict[str, Any] = {
    "currency": "AI PBR Credits",
    "tiers": {
        "txt2pbr_or_redraw": {
            "512x512": 1,
            "1024x1024": 1,
            "2048x2048": 2,
            "4096x4096": 3,
        },
        "chord_direct_extract_only": {
            "512x512": 0.5,
            "1024x1024": 0.5,
            "2048x2048": 1,
            "4096x4096": 1.5,
        },
        "bw_mask": {
            "512x512": 1,
            "1024x1024": 1,
            "2048x2048": 2,
            "4096x4096": 3,
        },
        "free_operations": {
            "balance_and_pricing": 0,
            "cost_estimation_and_dry_run": 0,
            "preset_search": 0,
            "local_library_scan": 0,
            "dcc_bridge_apply_local_material": 0,
        },
    },
    "supported_models": list(VALID_MODELS),
    "supported_ref_modes": list(VALID_REF_MODES),
    "max_batch_jobs": MAX_BATCH_JOBS,
    "low_credits_warning_threshold": LOW_CREDITS_THRESHOLD,
    "refund_policy": REFUND_POLICY,
    "buy_credits_url": BUY_CREDITS_URL,
}


def normalize_credits(val: Any) -> Union[int, float]:
    """Returns int for whole-number credit amounts and rounded float (2 dec) for fractional values."""
    try:
        num = round(float(val), 2)
    except Exception:
        return 0
    if abs(num - round(num)) < 1e-6:
        return int(round(num))
    return num


def estimate_single_cost(
    job_type: str = "txt2pbr",
    res_px: int = 1024,
    ref_mode: str = "",
    model: str = "chord",
) -> Dict[str, Any]:
    """Calculates the exact credit cost of one AI PBR Studio job.

    Raises ValueError on unsupported resolution, model, job type, or ref_mode.
    """
    jt = str(job_type or "txt2pbr").strip().lower()
    if jt not in VALID_JOB_TYPES:
        raise ValueError(f"Unsupported job_type '{jt}'. Expected one of: {VALID_JOB_TYPES}")

    try:
        res_int = int(res_px)
    except Exception as exc:
        raise ValueError(f"Invalid resolution '{res_px}'. Expected one of: {VALID_RESOLUTIONS}") from exc
    if res_int not in BASE_COST_BY_RES:
        raise ValueError(f"Unsupported resolution {res_int}. Expected one of: {VALID_RESOLUTIONS}")

    mdl = str(model or "chord").strip().lower()
    if mdl not in VALID_MODELS:
        raise ValueError(f"Unsupported model '{mdl}'. Expected one of: {VALID_MODELS}")

    rm = str(ref_mode or "").strip().lower()
    if jt == "from_reference":
        if not rm:
            rm = "chord_direct"
        if rm not in VALID_REF_MODES:
            raise ValueError(f"Unsupported ref_mode '{rm}'. Expected one of: {VALID_REF_MODES}")

    base_cost = BASE_COST_BY_RES[res_int]
    if jt == "from_reference" and rm == "chord_direct":
        raw_cost = base_cost * 0.5
        pricing_tier = f"chord_direct_{res_int}"
    elif jt == "bw_mask":
        raw_cost = base_cost
        pricing_tier = f"bw_mask_{res_int}"
    elif jt == "from_reference":
        raw_cost = base_cost
        pricing_tier = f"ref_{rm}_{res_int}"
    else:
        raw_cost = base_cost
        pricing_tier = f"txt2pbr_{res_int}"

    return {
        "job_type": jt,
        "res_px": res_int,
        "ref_mode": rm,
        "model": mdl,
        "credits_cost": normalize_credits(raw_cost),
        "pricing_tier": pricing_tier,
        "refund_policy": REFUND_POLICY,
    }


def estimate_batch_cost(
    jobs: List[Dict[str, Any]],
    current_balance: Optional[float] = None,
    max_credits_budget: Optional[float] = None,
) -> Dict[str, Any]:
    """Calculates per-job and total credit cost for a batch of generation requests."""
    if not isinstance(jobs, list) or not jobs:
        raise ValueError("jobs must be a non-empty list of job dicts.")
    if len(jobs) > MAX_BATCH_JOBS:
        raise ValueError(f"Batch exceeds limit of {MAX_BATCH_JOBS} jobs (got {len(jobs)}).")

    per_job: List[Dict[str, Any]] = []
    total_raw = 0.0
    for idx, item in enumerate(jobs):
        if not isinstance(item, dict):
            raise ValueError(f"Job at index {idx} must be a dict.")
        jt = str(item.get("job_type") or ("from_reference" if item.get("image_path") else "txt2pbr")).strip().lower()
        res_px = int(item.get("res_px", 1024))
        ref_mode = str(item.get("ref_mode") or "").strip().lower()
        model = str(item.get("model") or "chord").strip().lower()
        q = estimate_single_cost(job_type=jt, res_px=res_px, ref_mode=ref_mode, model=model)
        label = str(item.get("name") or item.get("prompt") or item.get("prompt_hint") or item.get("image_path") or f"job_{idx + 1}")
        q["index"] = idx
        q["label"] = label[:80]
        per_job.append(q)
        total_raw += float(q["credits_cost"])

    total_credits = normalize_credits(total_raw)
    cur_bal_norm = normalize_credits(current_balance) if current_balance is not None else None
    bal_after = normalize_credits(max(0.0, float(current_balance) - total_raw)) if current_balance is not None else None
    sufficient = (float(current_balance) + 1e-6 >= total_raw) if current_balance is not None else None
    within_budget = (total_raw <= float(max_credits_budget) + 1e-6) if max_credits_budget is not None else True

    warnings: List[str] = []
    if current_balance is not None and not sufficient:
        warnings.append(
            f"Insufficient credits: batch requires {total_credits}, current balance is {cur_bal_norm}."
        )
    if max_credits_budget is not None and not within_budget:
        warnings.append(
            f"Budget exceeded: batch requires {total_credits} credits, max_credits_budget is {normalize_credits(max_credits_budget)}."
        )
    if bal_after is not None and sufficient and float(bal_after) < LOW_CREDITS_THRESHOLD:
        warnings.append(
            f"Low balance warning: only {bal_after} credits will remain after this operation."
        )

    return {
        "job_count": len(per_job),
        "total_credits": total_credits,
        "per_job": per_job,
        "current_balance": cur_bal_norm,
        "balance_after": bal_after,
        "sufficient_credits": sufficient,
        "max_credits_budget": normalize_credits(max_credits_budget) if max_credits_budget is not None else None,
        "within_budget": within_budget,
        "warnings": warnings,
        "refund_policy": REFUND_POLICY,
        "buy_credits_url": BUY_CREDITS_URL,
    }


def build_billing_envelope(
    credits_before: Optional[float],
    credits_charged: float,
    credits_remaining: Optional[float],
    copy_id: str,
    pricing_tier: str,
    credits_refunded: float = 0.0,
    dry_run: bool = False,
    estimated_cost: Optional[float] = None,
) -> Dict[str, Any]:
    """Standardized credit-accounting payload included in every tool/SDK response."""
    before_n = normalize_credits(credits_before) if credits_before is not None else None
    rem_n = normalize_credits(credits_remaining) if credits_remaining is not None else None
    charged_n = normalize_credits(credits_charged)
    refunded_n = normalize_credits(credits_refunded)
    est_n = normalize_credits(estimated_cost) if estimated_cost is not None else charged_n
    env: Dict[str, Any] = {
        "dry_run": bool(dry_run),
        "pricing_tier": pricing_tier,
        "estimated_cost": est_n,
        "credits_before": before_n,
        "credits_charged": charged_n,
        "credits_refunded": refunded_n,
        "credits_remaining": rem_n,
        "copy_id": copy_id,
        "low_credits_warning": bool(rem_n is not None and float(rem_n) < LOW_CREDITS_THRESHOLD),
        "refund_policy": REFUND_POLICY,
        "buy_credits_url": BUY_CREDITS_URL,
    }
    if dry_run and before_n is not None:
        env["projected_balance_after"] = normalize_credits(max(0.0, float(credits_before) - float(est_n)))
    return env


def get_pricing_table() -> Dict[str, Any]:
    """Returns a fresh copy of the authoritative AI PBR Studio pricing table."""
    return dict(PRICING_TABLE)
