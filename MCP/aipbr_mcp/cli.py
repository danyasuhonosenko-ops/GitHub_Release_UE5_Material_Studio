# -*- coding: utf-8 -*-
"""Code Mode CLI & MCP config generator for AI PBR Studio."""

import argparse
import json
import sys
from typing import Any, Dict, List

from . import security
from .engine import AIPBRClient


def _print_result(data: Dict[str, Any], as_json: bool = True) -> None:
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        if "credits_remaining" in data:
            print(f"Balance: {data['credits_remaining']} credits (Copy ID: {data.get('copy_id', '')})")
        elif "total_credits" in data:
            print(f"Jobs: {data['job_count']} | Total cost: {data['total_credits']} credits | Balance after: {data.get('balance_after')}")
        else:
            print(json.dumps(data, ensure_ascii=False, indent=2))


def _build_mcp_configs() -> Dict[str, Any]:
    py_exe = sys.executable
    return {
        "stdio_config": {
            "mcpServers": {
                "ai-pbr-studio": {
                    "command": py_exe,
                    "args": ["-m", "aipbr_mcp.mcp_server", "--transport", "stdio"],
                    "env": {"PYTHONPATH": security.get_package_parent_dir()},
                }
            }
        },
        "streamable_http_config": {
            "mcpServers": {
                "ai-pbr-studio": {
                    "url": "http://127.0.0.1:8768/mcp",
                    "transport": "streamable-http",
                    "headers": {
                        "Authorization": "Bearer ${AIPBR_MCP_AUTH_TOKEN}",
                    },
                }
            },
            "start_command": f'"{py_exe}" -m aipbr_mcp.mcp_server --transport streamable-http --host 127.0.0.1 --port 8768 --path /mcp',
            "security_note": (
                "Set AIPBR_MCP_AUTH_TOKEN (>=16 chars) whenever exposing streamable-http beyond 127.0.0.1; "
                "non-loopback binds refuse to start without it."
            ),
        },
    }


def main(argv: List[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ap = argparse.ArgumentParser(prog="aipbr", description="AI PBR Studio Code Mode CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_bal = sub.add_parser("balance", help="Show live credit balance (0 credits)")
    p_bal.add_argument("--no-sync", action="store_true")
    p_bal.add_argument("--json", action="store_true")

    p_pr = sub.add_parser("pricing", help="Show credit pricing table (0 credits)")
    p_pr.add_argument("--json", action="store_true")

    p_pre = sub.add_parser("presets", help="Search material presets (0 credits)")
    p_pre.add_argument("--category", default="")
    p_pre.add_argument("--query", default="")
    p_pre.add_argument("--limit", type=int, default=30)
    p_pre.add_argument("--json", action="store_true")

    p_lib = sub.add_parser("library", help="List existing local PBR materials (0 credits)")
    p_lib.add_argument("--category", default="")
    p_lib.add_argument("--query", default="")
    p_lib.add_argument("--limit", type=int, default=30)
    p_lib.add_argument("--json", action="store_true")

    p_dcc = sub.add_parser("dcc-status", help="Check UE5/3dsMax/Blender bridge ports (0 credits)")
    p_dcc.add_argument("--json", action="store_true")

    p_est = sub.add_parser("estimate", help="Estimate credit cost for a job or batch JSON (0 credits)")
    p_est.add_argument("--job-type", default="txt2pbr")
    p_est.add_argument("--res", type=int, default=1024)
    p_est.add_argument("--ref-mode", default="")
    p_est.add_argument("--model", default="chord")
    p_est.add_argument("--file", default="", help="Optional JSON file containing list of jobs")
    p_est.add_argument("--max-credits", type=float, default=None)
    p_est.add_argument("--json", action="store_true")

    p_gen = sub.add_parser("generate", help="Generate seamless 5-map PBR material (1-3 credits)")
    p_gen.add_argument("prompt")
    p_gen.add_argument("--res", type=int, default=1024)
    p_gen.add_argument("--model", default="chord")
    p_gen.add_argument("--pattern-scale", type=float, default=2.0)
    p_gen.add_argument("--seed", type=int, default=None)
    p_gen.add_argument("--out", default="")
    p_gen.add_argument("--target-dcc", default="none")
    p_gen.add_argument("--dry-run", action="store_true")
    p_gen.add_argument("--max-credits", type=float, default=None)
    p_gen.add_argument("--json", action="store_true")

    p_ref = sub.add_parser("from-ref", help="Extract/generate PBR from photo (0.5-3 credits)")
    p_ref.add_argument("image_path")
    p_ref.add_argument("--ref-mode", default="chord_direct")
    p_ref.add_argument("--hint", default="")
    p_ref.add_argument("--res", type=int, default=1024)
    p_ref.add_argument("--model", default="chord")
    p_ref.add_argument("--target-dcc", default="none")
    p_ref.add_argument("--dry-run", action="store_true")
    p_ref.add_argument("--max-credits", type=float, default=None)
    p_ref.add_argument("--json", action="store_true")

    p_mask = sub.add_parser("bw-mask", help="Generate seamless B&W blend mask (1-3 credits)")
    p_mask.add_argument("prompt")
    p_mask.add_argument("--res", type=int, default=1024)
    p_mask.add_argument("--model", default="chord")
    p_mask.add_argument("--dry-run", action="store_true")
    p_mask.add_argument("--max-credits", type=float, default=None)
    p_mask.add_argument("--json", action="store_true")

    p_bat = sub.add_parser("batch", help="Code Mode batch generator from JSON file")
    p_bat.add_argument("jobs_json_file")
    p_bat.add_argument("--max-credits", type=float, default=10.0)
    p_bat.add_argument("--stop-on-error", action="store_true")
    p_bat.add_argument("--dry-run", action="store_true")
    p_bat.add_argument("--out", default="")
    p_bat.add_argument("--json", action="store_true")

    p_app = sub.add_parser("apply", help="Apply local PBR folder to UE5/3dsMax/Blender (0 credits)")
    p_app.add_argument("material_dir")
    p_app.add_argument("--target-dcc", default="3dsmax")
    p_app.add_argument("--name", default="")
    p_app.add_argument("--category", default="auto")
    p_app.add_argument("--json", action="store_true")

    sub.add_parser("mcp-config", help="Print ready-to-paste MCP client JSON configs")

    args = ap.parse_args(argv)
    client = AIPBRClient()

    if args.cmd == "mcp-config":
        print(json.dumps(_build_mcp_configs(), ensure_ascii=False, indent=2))
        return 0
    if args.cmd == "balance":
        res = client.get_balance(sync_server=not args.no_sync)
        _print_result(res, as_json=args.json or True)
        return 0 if res.get("ok") else 1
    if args.cmd == "pricing":
        _print_result(client.get_pricing(), as_json=True)
        return 0
    if args.cmd == "presets":
        _print_result(client.list_presets(args.category, args.query, args.limit), as_json=True)
        return 0
    if args.cmd == "library":
        _print_result(client.list_local_library(args.category, args.query, args.limit), as_json=True)
        return 0
    if args.cmd == "dcc-status":
        _print_result(client.check_dcc_bridges(), as_json=True)
        return 0
    if args.cmd == "estimate":
        if args.file:
            with open(args.file, "r", encoding="utf-8-sig") as f:
                jobs = json.load(f)
        else:
            jobs = [{"job_type": args.job_type, "res_px": args.res, "ref_mode": args.ref_mode, "model": args.model}]
        res = client.estimate_cost(jobs, max_credits_budget=args.max_credits, sync_server=False)
        _print_result(res, as_json=True)
        return 0
    if args.cmd == "generate":
        res = client.generate_material(
            prompt=args.prompt,
            res_px=args.res,
            model=args.model,
            pattern_scale=args.pattern_scale,
            seed=args.seed,
            output_dir=args.out,
            target_dcc=args.target_dcc,
            dry_run=args.dry_run,
            max_credits=args.max_credits,
        )
        _print_result(res, as_json=True)
        return 0 if res.get("ok") else 1
    if args.cmd == "from-ref":
        res = client.generate_from_reference(
            image_path=args.image_path,
            ref_mode=args.ref_mode,
            prompt_hint=args.hint,
            res_px=args.res,
            model=args.model,
            target_dcc=args.target_dcc,
            dry_run=args.dry_run,
            max_credits=args.max_credits,
        )
        _print_result(res, as_json=True)
        return 0 if res.get("ok") else 1
    if args.cmd == "bw-mask":
        res = client.generate_bw_mask(
            prompt=args.prompt,
            res_px=args.res,
            model=args.model,
            dry_run=args.dry_run,
            max_credits=args.max_credits,
        )
        _print_result(res, as_json=True)
        return 0 if res.get("ok") else 1
    if args.cmd == "batch":
        with open(args.jobs_json_file, "r", encoding="utf-8-sig") as f:
            jobs = json.load(f)
        res = client.batch_generate(
            jobs=jobs,
            max_credits_budget=args.max_credits,
            stop_on_error=args.stop_on_error,
            dry_run=args.dry_run,
            output_dir=args.out,
        )
        _print_result(res, as_json=True)
        return 0 if res.get("ok") else 1
    if args.cmd == "apply":
        res = client.apply_local_material(
            material_dir=args.material_dir,
            target_dcc=args.target_dcc,
            material_name=args.name,
            category=args.category,
        )
        _print_result(res, as_json=True)
        return 0 if res.get("ok") else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
