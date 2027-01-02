# -*- coding: utf-8 -*-
"""AI PBR Studio MCP Server (compatible with mcp 2.x MCPServer & 1.x FastMCP).

Transports:
- stdio (default): Antigravity, Cursor, Claude Desktop, Claude Code
- streamable-http: http://127.0.0.1:8768/mcp

Credit-aware contract:
- Every paid tool explicitly documents its credit cost and refund policy.
- Paid tools support `dry_run=True` (0 credits) and `max_credits` / `max_credits_budget` guardrails.
- Every paid response returns a structured `billing` envelope.
"""

import argparse
import hmac
import json
import os
import sys
from typing import Any, Dict, List, Optional

try:
    from mcp.server.mcpserver import MCPServer as _BaseMCP
except ImportError:
    from mcp.server.fastmcp import FastMCP as _BaseMCP  # type: ignore

from .engine import AIPBRClient

SERVER_INSTRUCTIONS = (
    "AI PBR Studio generates seamless 5-map PBR materials (Albedo, Normal, Roughness, Metallic, Height) "
    "and B&W masks using your paid AI PBR Credits.\n"
    "CREDIT RULES (ALWAYS FOLLOW):\n"
    "1. Pricing: txt2pbr / img2img_seamless / ai_vision_pbr / outpaint_4x / bw_mask cost "
    "1 credit (512/1024), 2 credits (2048), or 3 credits (4096). "
    "chord_direct (photo -> PBR extract only) costs 0.5x: 0.5 / 0.5 / 1 / 1.5 credits. "
    "Failed generations auto-refund.\n"
    "2. Free tools (0 credits): pbr_get_balance, pbr_estimate_cost, pbr_list_presets, "
    "pbr_list_local_library, pbr_check_dcc_bridges, pbr_apply_to_dcc, and dry_run=True.\n"
    "3. Check pbr_list_local_library first to reuse existing free materials before generating new ones.\n"
    "4. Always check pbr_get_balance / pbr_estimate_cost (or dry_run=True) and inform the user of the "
    "credit cost before spending credits, especially before pbr_batch_generate.\n"
    "5. Always specify max_credits_budget on pbr_batch_generate."
)

mcp = _BaseMCP(
    "ai-pbr-studio",
    instructions=SERVER_INSTRUCTIONS,
)
_client = AIPBRClient()


def _dumps(data: Dict[str, Any]) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


@mcp.tool()
def pbr_get_balance(sync_server: bool = True) -> str:
    """[FREE | 0 credits] Return live AI PBR Studio credit balance, Copy ID, GPU gateway status, and pricing table."""
    return _dumps(_client.get_balance(sync_server=sync_server))


@mcp.tool()
def pbr_estimate_cost(
    jobs: List[Dict[str, Any]],
    max_credits_budget: Optional[float] = None,
    sync_server: bool = False,
) -> str:
    """[FREE | 0 credits] Calculate exact credit cost for 1-20 generation jobs before spending credits.

    Each job dict accepts: job_type ('txt2pbr'|'from_reference'|'bw_mask'), res_px (512|1024|2048|4096),
    ref_mode ('chord_direct'|'img2img_seamless'|'ai_vision_pbr'|'outpaint_4x'), model ('chord'|'da2'|'flux_chord'|'wan_chord'|'tatami').
    """
    return _dumps(_client.estimate_cost(jobs=jobs, max_credits_budget=max_credits_budget, sync_server=sync_server))


@mcp.tool()
def pbr_list_presets(category: str = "", query: str = "", limit: int = 30) -> str:
    """[FREE | 0 credits] Search 289 built-in architectural PBR material presets by category or keyword."""
    return _dumps(_client.list_presets(category=category, query=query, limit=limit))


@mcp.tool()
def pbr_list_local_library(category: str = "", query: str = "", limit: int = 30, output_root: str = "") -> str:
    """[FREE | 0 credits] List already-generated local PBR materials so you can reuse them without spending credits."""
    return _dumps(_client.list_local_library(category=category, query=query, limit=limit, output_root=output_root))


@mcp.tool()
def pbr_check_dcc_bridges() -> str:
    """[FREE | 0 credits] Check live localhost bridges for Unreal Engine 5 (8766), 3ds Max (8769), and Blender (8770)."""
    return _dumps(_client.check_dcc_bridges())


@mcp.tool()
def pbr_generate_material(
    prompt: str,
    res_px: int = 1024,
    model: str = "chord",
    pattern_scale: float = 2.0,
    seed: Optional[int] = None,
    output_dir: str = "",
    target_dcc: str = "none",
    apply_to_selection: bool = True,
    medit_slot: int = 1,
    dry_run: bool = False,
    max_credits: Optional[float] = None,
    actor_label: str = "",
    slot_idx: int = 0,
    ue_folder: str = "",
) -> str:
    """[PAID | COSTS 1 credit (512/1K), 2 credits (2K), or 3 credits (4K); auto-refunds on failure]
    Generate a seamless 5-map PBR material (Albedo, Normal, Roughness, Metallic, Height) from a text prompt.

    Pass dry_run=True to preview exact cost & projected balance without spending credits.
    Pass max_credits to enforce a hard spend ceiling. target_dcc: 'none'|'3dsmax'|'ue5'|'blender'.
    For UE5, optionally set actor_label, slot_idx, and ue_folder.
    """
    return _dumps(
        _client.generate_material(
            prompt=prompt,
            res_px=res_px,
            model=model,
            pattern_scale=pattern_scale,
            seed=seed,
            output_dir=output_dir,
            target_dcc=target_dcc,
            apply_to_selection=apply_to_selection,
            medit_slot=medit_slot,
            dry_run=dry_run,
            max_credits=max_credits,
            actor_label=actor_label,
            slot_idx=slot_idx,
            ue_folder=ue_folder,
        )
    )


@mcp.tool()
def pbr_from_reference(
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
    dry_run: bool = False,
    max_credits: Optional[float] = None,
    actor_label: str = "",
    slot_idx: int = 0,
    ue_folder: str = "",
) -> str:
    """[PAID | COSTS 0.5/0.5/1/1.5 credits for chord_direct, or 1/1/2/3 credits for img2img_seamless/ai_vision_pbr/outpaint_4x; auto-refunds on failure]
    Convert a local reference photo into a seamless PBR texture set.

    Pass dry_run=True to preview exact credit cost without spending credits.
    """
    return _dumps(
        _client.generate_from_reference(
            image_path=image_path,
            ref_mode=ref_mode,
            prompt_hint=prompt_hint,
            res_px=res_px,
            model=model,
            denoise=denoise,
            seed=seed,
            output_dir=output_dir,
            target_dcc=target_dcc,
            apply_to_selection=apply_to_selection,
            dry_run=dry_run,
            max_credits=max_credits,
            actor_label=actor_label,
            slot_idx=slot_idx,
            ue_folder=ue_folder,
        )
    )


@mcp.tool()
def pbr_generate_bw_mask(
    prompt: str,
    res_px: int = 1024,
    model: str = "chord",
    seed: Optional[int] = None,
    output_dir: str = "",
    dry_run: bool = False,
    max_credits: Optional[float] = None,
) -> str:
    """[PAID | COSTS 1 credit (512/1K), 2 credits (2K), or 3 credits (4K); auto-refunds on failure]
    Generate a seamless monochrome B&W blend mask PNG for layered materials.

    Pass dry_run=True to preview exact credit cost without spending credits.
    """
    return _dumps(
        _client.generate_bw_mask(
            prompt=prompt,
            res_px=res_px,
            model=model,
            seed=seed,
            output_dir=output_dir,
            dry_run=dry_run,
            max_credits=max_credits,
        )
    )


@mcp.tool()
def pbr_batch_generate(
    jobs: List[Dict[str, Any]],
    max_credits_budget: float = 10.0,
    stop_on_error: bool = False,
    dry_run: bool = False,
    output_dir: str = "",
) -> str:
    """[PAID | CODE MODE BATCH | COSTS sum of job credits; rejects upfront if total > max_credits_budget or balance; auto-refunds failed jobs]
    Generate up to 20 PBR materials/masks in a single call for full-scene texturing.

    Always check with dry_run=True first and set max_credits_budget explicitly.
    """
    return _dumps(
        _client.batch_generate(
            jobs=jobs,
            max_credits_budget=max_credits_budget,
            stop_on_error=stop_on_error,
            dry_run=dry_run,
            output_dir=output_dir,
        )
    )


@mcp.tool()
def pbr_apply_to_dcc(
    material_dir: str,
    target_dcc: str = "3dsmax",
    material_name: str = "",
    category: str = "auto",
    apply_to_selection: bool = True,
    tiling_uv: float = 1.0,
    actor_label: str = "",
    slot_idx: int = 0,
    ue_folder: str = "",
) -> str:
    """[FREE | 0 credits] Apply an existing local PBR material folder to UE5 (8766), 3ds Max (8769 + script fallback), or Blender (8770 + script fallback)."""
    return _dumps(
        _client.apply_local_material(
            material_dir=material_dir,
            target_dcc=target_dcc,
            material_name=material_name,
            category=category,
            apply_to_selection=apply_to_selection,
            tiling_uv=tiling_uv,
            actor_label=actor_label,
            slot_idx=slot_idx,
            ue_folder=ue_folder,
        )
    )


@mcp.resource("aipbr://account/balance")
def resource_balance() -> str:
    """Live credit balance, Copy ID, and low-credit warning."""
    return _dumps(_client.get_balance(sync_server=True))


@mcp.resource("aipbr://pricing")
def resource_pricing() -> str:
    """Authoritative credit pricing table and refund policy."""
    return _dumps(_client.get_pricing())


@mcp.resource("aipbr://dcc/status")
def resource_dcc_status() -> str:
    """Live status of local UE5, 3ds Max, and Blender PBR bridges."""
    return _dumps(_client.check_dcc_bridges())


LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


class _BearerAuthMiddleware:
    """ASGI middleware enforcing `Authorization: Bearer <token>` on HTTP MCP transports."""

    def __init__(self, app: Any, token: str) -> None:
        self.app = app
        self._token = str(token).encode("utf-8")

    async def __call__(self, scope: Dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        headers = {k.lower(): v for k, v in (scope.get("headers") or [])}
        auth_val = headers.get(b"authorization", b"")
        provided = auth_val[7:].strip() if auth_val[:7].lower() == b"bearer " else b""
        if not provided or not hmac.compare_digest(provided, self._token):
            body = b'{"error": "Unauthorized: valid Bearer token required."}'
            await send(
                {
                    "type": "http.response.start",
                    "status": 401,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode("ascii")),
                        (b"www-authenticate", b"Bearer"),
                    ],
                }
            )
            await send({"type": "http.response.body", "body": body})
            return
        await self.app(scope, receive, send)


def build_http_app(
    transport: str = "streamable-http",
    host: str = "127.0.0.1",
    path: str = "/mcp",
    auth_token: str = "",
) -> Any:
    """Builds a Starlette ASGI app for HTTP MCP transports with non-loopback Bearer auth enforcement."""
    host_norm = str(host or "127.0.0.1").strip().lower()
    tok = str(auth_token or "").strip()
    if host_norm not in LOOPBACK_HOSTS and len(tok) < 16:
        raise RuntimeError(
            "Refusing to bind MCP HTTP server to non-loopback host "
            f"'{host}' without AIPBR_MCP_AUTH_TOKEN (>=16 chars)."
        )
    if transport == "streamable-http":
        if hasattr(mcp, "streamable_http_app"):
            app = mcp.streamable_http_app(streamable_http_path=path, host=host)
        else:
            raise RuntimeError("Installed mcp package does not expose streamable_http_app().")
    else:
        if hasattr(mcp, "sse_app"):
            app = mcp.sse_app()
        else:
            raise RuntimeError("Installed mcp package does not expose sse_app().")
    if tok:
        app = _BearerAuthMiddleware(app, tok)
    return app


def main() -> None:
    parser = argparse.ArgumentParser(description="AI PBR Studio MCP Server")
    parser.add_argument(
        "--transport",
        choices=("stdio", "streamable-http", "sse"),
        default="stdio",
        help="MCP transport mode (default: stdio)",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host for HTTP transports")
    parser.add_argument("--port", type=int, default=8768, help="Bind port for HTTP transports")
    parser.add_argument("--path", default="/mcp", help="HTTP endpoint path for streamable-http")
    args = parser.parse_args()

    if args.transport == "stdio":
        mcp.run(transport="stdio")
        return

    auth_token = (os.environ.get("AIPBR_MCP_AUTH_TOKEN") or "").strip()
    try:
        app = build_http_app(
            transport=args.transport,
            host=args.host,
            path=args.path,
            auth_token=auth_token,
        )
    except RuntimeError as exc:
        print(f"[AI PBR Studio MCP] Security refusal: {exc}", file=sys.stderr)
        raise SystemExit(2)

    import uvicorn

    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
