---
name: aipbr-studio-mcp
description: Generate seamless 5-map PBR materials (Albedo, Normal, Roughness, Metallic, Height) and B&W masks via AI PBR Studio MCP server or Code Mode Python SDK/CLI, with strict credit awareness, dry-run cost quotes, budget guardrails, and live DCC bridge dispatch to Unreal Engine 5, 3ds Max, and Blender.
---

# AI PBR Studio — MCP & Code Mode

## Credit Pricing (MANDATORY — Check Before Spending)

| Operation | Resolution | Credits | Notes |
|---|---|---|---|
| `txt2pbr` / `img2img_seamless` / `ai_vision_pbr` / `outpaint_4x` / `bw_mask` | `512` / `1024` | **1** | Seamless 5-map PBR set |
| `txt2pbr` / `img2img_seamless` / `ai_vision_pbr` / `outpaint_4x` / `bw_mask` | `2048` | **2** | High-res 2K |
| `txt2pbr` / `img2img_seamless` / `ai_vision_pbr` / `outpaint_4x` / `bw_mask` | `4096` | **3** | Ultra 4K |
| `chord_direct` (photo → PBR extract only, no diffusion) | `512` / `1024` / `2048` / `4096` | **0.5 / 0.5 / 1 / 1.5** | 50% cheaper than full generation |
| `balance`, `pricing`, `estimate`, `dry_run=True`, `presets`, `local_library`, `apply_to_dcc` | any | **0** | Free operations |

- **Auto-refund:** Failed ComfyUI jobs or unreachable upstream gateway automatically refund consumed credits.
- **Agent rules:**
  1. Call `pbr_list_local_library` first to reuse existing free materials before generating new ones.
  2. Call `pbr_get_balance` and `pbr_estimate_cost` (or pass `dry_run=True`) before multi-material runs.
  3. Always tell the user how many credits a generation will spend before calling a paid tool without `dry_run=True`.
  4. Always set `max_credits_budget` on `pbr_batch_generate`.
  5. Every paid response includes a `billing` envelope (`credits_before`, `credits_charged`, `credits_refunded`, `credits_remaining`, `pricing_tier`, `buy_credits_url`).

## MCP Server (10 Tools + 3 Resources)

- Free tools: `pbr_get_balance`, `pbr_estimate_cost`, `pbr_list_presets`, `pbr_list_local_library`, `pbr_check_dcc_bridges`, `pbr_apply_to_dcc`
- Paid tools: `pbr_generate_material`, `pbr_from_reference`, `pbr_generate_bw_mask`, `pbr_batch_generate`
- Resources: `aipbr://account/balance`, `aipbr://pricing`, `aipbr://dcc/status`

Launch manually:
```powershell
# stdio (Antigravity / Cursor / Claude Desktop / Claude Code)
python -m aipbr_mcp.mcp_server --transport stdio

# Streamable HTTP
python -m aipbr_mcp.mcp_server --transport streamable-http --host 127.0.0.1 --port 8768 --path /mcp
```

## Code Mode (Python SDK & CLI)

```python
from aipbr_mcp import AIPBRClient

client = AIPBRClient()
print(client.get_balance())
quote = client.estimate_cost([
    {"prompt": "architectural white concrete", "res_px": 2048},
    {"prompt": "brushed bronze metal", "res_px": 1024},
], max_credits_budget=5)
print(quote)

res = client.batch_generate(
    jobs=[
        {"prompt": "architectural white concrete", "res_px": 2048, "target_dcc": "3dsmax"},
        {"prompt": "brushed bronze metal", "res_px": 1024, "target_dcc": "3dsmax"},
    ],
    max_credits_budget=5,
    dry_run=True,  # set False only after user approves credit spend
)
```

CLI:
```powershell
python -m aipbr_mcp.cli balance --json
python -m aipbr_mcp.cli estimate --res 2048 --json
python -m aipbr_mcp.cli generate "brushed bronze" --res 1024 --dry-run --json
python -m aipbr_mcp.cli mcp-config
```

## Local DCC Bridge Ports (Non-Conflicting)

- **Unreal Engine 5 (`unreal_bridge.py`):** `127.0.0.1:8766`
- **3ds Max AI PBR Listener:** `127.0.0.1:8769` (+ `bridge_cmd_max.ms` & `apply_corona_material.ms` fallback; avoids port `8765`)
- **Blender AI PBR Listener:** `127.0.0.1:8770` (+ `apply_blender_material.py` fallback)
