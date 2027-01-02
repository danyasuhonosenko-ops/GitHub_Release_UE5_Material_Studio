# AI PBR Material Studio — MCP Server & Code Mode (v2.1.6)

> Connect **Claude Code, Claude Desktop, Cursor, Codex, or Antigravity** directly to **AI PBR Material Studio** via the **Model Context Protocol (MCP)** server or **Code Mode Python SDK / CLI**.
> Подключите **Claude Code, Claude Desktop, Cursor, Codex или Antigravity** напрямую к **AI PBR Material Studio** через **MCP-сервер** или **Code Mode Python SDK / CLI**.

[**English Guide**](#english-en) · [**Инструкция на русском**](#russian-ru)

---

<a id="english-en"></a>
## Overview & Repository Layout (EN)

`MCP/` contains the open, readable **`aipbr_mcp`** package:
- **MCP Server (`aipbr_mcp/mcp_server.py`)** — 10 credit-aware tools + 3 live resources (`stdio` and `streamable-http`).
- **Code Mode Python SDK (`aipbr_mcp/engine.py`)** — `AIPBRClient` for scripted single, reference, and batch material generation.
- **CLI (`aipbr_mcp/cli.py`)** — scriptable commands and ready-to-paste MCP client JSON generator (`mcp-config`).
- **Agent Rules (`aipbr_mcp/SKILL.md`)** — concise instructions to make agents check balance, reuse local materials, and respect budgets.
- **Optional DCC Listeners (`aipbr_mcp/dcc_listeners.py`)** — token-protected localhost listeners for live 3ds Max and Blender updates.

> **Keep the repository structure intact:** `aipbr_mcp` automatically discovers the companion `../3dsMax` core modules inside the cloned repository — no extra path setup is required.

### 1. Requirements & 1-Minute Install
- **Python 3.10+** (with `pip`)
- Full cloned repository (do not copy `MCP/` without `../3dsMax`)

```bash
git clone https://github.com/danyasuhonosenko-ops/GitHub_Release_UE5_Material_Studio.git
cd GitHub_Release_UE5_Material_Studio/MCP
pip install -r requirements.txt
python -m aipbr_mcp.cli mcp-config
```

The `mcp-config` command prints exact ready-to-paste JSON blocks (`stdio_config` and `streamable_http_config`) with your Python executable and `PYTHONPATH` pre-filled.

### 2. Connect Your AI Agent

#### Claude Code
Run in your terminal (replace `<path-to-repo>` with your actual clone path):
```bash
claude mcp add ai-pbr-studio -e PYTHONPATH="<path-to-repo>/MCP" -- python -m aipbr_mcp.mcp_server --transport stdio
```
Or paste the `stdio_config` JSON from `mcp-config` into your project's `.mcp.json` or `~/.claude.json`.

#### Claude Desktop
1. Open `%APPDATA%\Claude\claude_desktop_config.json` (Windows).
2. Paste the `stdio_config` block printed by `python -m aipbr_mcp.cli mcp-config` (merge into `mcpServers` if you already have servers).
3. Fully restart Claude Desktop.

#### Cursor
1. Paste the `stdio_config` block into `.cursor/mcp.json` (project) or `~/.cursor/mcp.json` (global).
2. Open **Cursor Settings → MCP** and reload/enable `ai-pbr-studio`.

#### Codex / Antigravity / Any MCP Client
- **Recommended (`stdio`):** paste `stdio_config` from `python -m aipbr_mcp.cli mcp-config` into your agent's MCP config file.
- **Streamable HTTP (`streamable-http`):** start the local HTTP server first, then paste `streamable_http_config`:
```powershell
# Windows (PowerShell)
$env:AIPBR_MCP_AUTH_TOKEN = "your-strong-random-token-16plus-chars"
python -m aipbr_mcp.mcp_server --transport streamable-http --host 127.0.0.1 --port 8768 --path /mcp
```
```cmd
:: Windows (CMD)
set AIPBR_MCP_AUTH_TOKEN=your-strong-random-token-16plus-chars
python -m aipbr_mcp.mcp_server --transport streamable-http --host 127.0.0.1 --port 8768 --path /mcp
```
Use `Authorization: Bearer ${AIPBR_MCP_AUTH_TOKEN}` in the client header.

> **Tip:** Copy or reference [`aipbr_mcp/SKILL.md`](aipbr_mcp/SKILL.md) in your agent's skills/rules so it always checks your local library first, quotes cost via `dry_run=True`, and sets `max_credits_budget` on batch runs.

### 3. Credits, Shared Wallet & Activation
- **UE5, 3ds Max, Blender, and MCP** all share the exact same hardware **Copy ID & Wallet**.
- Purchase a 12-word activation key pack on [Gumroad](https://danyasuhon.gumroad.com) and activate it inside any of the 3 plugins (**AI PBR Studio → Account**).
- **Auto-refund:** Failed ComfyUI jobs or unreachable upstream gateway errors automatically refund spent credits.
- Always quote costs first with `pbr_estimate_cost` or `dry_run=True`, and pass `max_credits_budget` on batch runs.

| Operation | 512 / 1024 | 2048 | 4096 |
| :--- | :---: | :---: | :---: |
| `txt2pbr` / `img2img_seamless` / `ai_vision_pbr` / `outpaint_4x` / `bw_mask` | **1 cr** | **2 cr** | **3 cr** |
| `chord_direct` (photo → PBR extract only, no diffusion) | **0.5 cr** | **1 cr** | **1.5 cr** |
| `balance`, `pricing`, `estimate`, `dry_run=True`, `presets`, `library`, `dcc-status`, `apply` | **0 cr** | **0 cr** | **0 cr** |

### 4. MCP Tools & Resources Reference
**Free tools (0 credits):**
- `pbr_get_balance` — live balance and hardware Copy ID
- `pbr_estimate_cost` — quote single or batch job cost against remaining balance
- `pbr_list_presets` — search built-in material presets
- `pbr_list_local_library` — list existing local PBR materials to reuse for free
- `pbr_check_dcc_bridges` — probe UE5 (`8766`), 3ds Max (`8769`), and Blender (`8770`) listeners
- `pbr_apply_to_dcc` — send an existing local PBR folder to a live DCC bridge (or write an offline apply script)

**Paid tools (support `dry_run=True`):**
- `pbr_generate_material` — text prompt → seamless 5-map PBR (`Albedo`, `Normal`, `Roughness`, `Metallic`, `Height`)
- `pbr_from_reference` — photo reference → seamless PBR (`chord_direct` or diffusion modes)
- `pbr_generate_bw_mask` — text prompt → seamless B&W blend/alpha mask
- `pbr_batch_generate` — batch generation guarded by `max_credits_budget`

**Resources (read-only, 0 credits):**
- `aipbr://account/balance`
- `aipbr://pricing`
- `aipbr://dcc/status`

### 5. Code Mode — Python SDK (`AIPBRClient`) & CLI
```python
from aipbr_mcp import AIPBRClient

client = AIPBRClient()
print(client.get_balance())

quote = client.estimate_cost([
    {"prompt": "beige honed travertine", "res_px": 2048},
    {"prompt": "brushed bronze metal", "res_px": 1024},
], max_credits_budget=5)
print(quote)

# Dry-run first (0 credits); switch dry_run=False when ready to spend
single = client.generate_material("brushed bronze metal", res_px=1024, dry_run=True)
from_photo = client.generate_from_reference("path/to/photo.jpg", ref_mode="chord_direct", res_px=1024, dry_run=True)
batch = client.batch_generate(
    jobs=[
        {"prompt": "architectural white concrete", "res_px": 2048, "target_dcc": "3dsmax"},
        {"prompt": "brushed bronze metal", "res_px": 1024, "target_dcc": "blender"},
    ],
    max_credits_budget=5,
    dry_run=True,
)
# Free apply of an already generated local folder
client.apply_local_material("path/to/material_folder", target_dcc="3dsmax")
```

**CLI commands:**
```bash
python -m aipbr_mcp.cli balance --json
python -m aipbr_mcp.cli pricing --json
python -m aipbr_mcp.cli library --query "wood" --json
python -m aipbr_mcp.cli dcc-status --json
python -m aipbr_mcp.cli estimate --res 2048 --json
python -m aipbr_mcp.cli generate "brushed bronze metal" --res 1024 --dry-run --json
python -m aipbr_mcp.cli from-ref path/to/photo.jpg --ref-mode chord_direct --res 1024 --dry-run --json
python -m aipbr_mcp.cli bw-mask "cracked plaster alpha mask" --res 1024 --dry-run --json
python -m aipbr_mcp.cli batch jobs.json --max-credits 5 --dry-run --json
python -m aipbr_mcp.cli apply path/to/material_folder --target-dcc 3dsmax --json
python -m aipbr_mcp.cli mcp-config
```

### 6. Live Local DCC Bridges
- **Unreal Engine 5 (`127.0.0.1:8766`):** works live while the UE5 AI PBR Studio bridge listener is running.
- **3ds Max + Corona (`127.0.0.1:8769`):** run inside **3ds Max Python Listener**:
```python
import sys
sys.path.insert(0, r"<path-to-repo>\MCP")
from aipbr_mcp.dcc_listeners import start_max_pbr_agent_listener
start_max_pbr_agent_listener()
```
If 3ds Max is closed or the listener is off, `pbr_apply_to_dcc` / `apply` automatically generates a ready-to-run `apply_corona_material.ms` script inside the material folder.
- **Blender (`127.0.0.1:8770`):** run inside **Blender Scripting Console**:
```python
import sys
sys.path.insert(0, r"<path-to-repo>\MCP")
from aipbr_mcp.dcc_listeners import start_blender_pbr_agent_listener
start_blender_pbr_agent_listener()
```
If Blender is closed or the listener is off, `pbr_apply_to_dcc` / `apply` automatically generates `apply_blender_material.py` inside the material folder.

### 7. Security, Environment Variables & Troubleshooting
- Localhost TCP bridges enforce a per-user secret token in `%LOCALAPPDATA%\UE5PBRStudio\bridge_token` (or `PBR_DCC_BRIDGE_TOKEN`).
- Listeners accept typed RPC only (`ping`, `apply_pbr_material` — zero arbitrary code execution) and drop HTTP requests to block CSRF / DNS rebinding.
- Non-loopback `streamable-http` binds refuse to start without `AIPBR_MCP_AUTH_TOKEN` (`>= 16` characters).
- Optional overrides: `AIPBR_PLUGIN_DIR`, `AIPBR_BLENDER_DIR`, `AIPBR_WORKSPACE_ROOT`, `AIPBR_ALLOWED_DIRS`.

| Issue | Fix |
| :--- | :--- |
| `ModuleNotFoundError: No module named 'mcp'` | Run `pip install -r requirements.txt` using the same Python executable shown by `mcp-config`. |
| `ModuleNotFoundError: No module named 'aipbr_mcp'` | Set `PYTHONPATH` to `<path-to-repo>/MCP` (as generated by `mcp-config`). |
| Core module import error (`pbr_credits_ledger` / `comfy_to_corona`) | Keep `MCP/` next to `../3dsMax` inside the cloned repo, or set `AIPBR_PLUGIN_DIR`. |
| Insufficient credits | Check `balance`, activate a 12-word key in any plugin (**Account**), or use `chord_direct` (50% cheaper). |

---

<a id="russian-ru"></a>
## Инструкция на русском (RU)

Папка `MCP/` содержит открытый читаемый пакет **`aipbr_mcp`**:
- **MCP-сервер (`aipbr_mcp/mcp_server.py`)** — 10 инструментов с учётом кредитов и 3 ресурса (`stdio` и `streamable-http`).
- **Code Mode Python SDK (`aipbr_mcp/engine.py`)** — класс `AIPBRClient` для пакетной и скриптовой генерации.
- **CLI (`aipbr_mcp/cli.py`)** — команды для терминала и генератор готового конфига (`mcp-config`).
- **Правила для агента (`aipbr_mcp/SKILL.md`)** — инструкция, чтобы агент сначала проверял библиотеку, баланс и стоимость (`dry_run=True`).
- **Опциональные локальные мосты (`aipbr_mcp/dcc_listeners.py`)** — защищённые токеном слушатели для 3ds Max и Blender.

> **Важно:** не копируйте папку `MCP/` отдельно — `aipbr_mcp` автоматически находит модули ядра в соседней папке `../3dsMax` внутри клонированного репозитория.

### 1. Установка за 1 минуту
Требуется **Python 3.10+**.
```bash
git clone https://github.com/danyasuhonosenko-ops/GitHub_Release_UE5_Material_Studio.git
cd GitHub_Release_UE5_Material_Studio/MCP
pip install -r requirements.txt
python -m aipbr_mcp.cli mcp-config
```
Команда `mcp-config` выведет готовые блоки `stdio_config` и `streamable_http_config` с путём до вашего Python и `PYTHONPATH`.

### 2. Подключение к AI-агентам
- **Claude Code:** выполните `claude mcp add ai-pbr-studio -e PYTHONPATH="<путь-к-репо>/MCP" -- python -m aipbr_mcp.mcp_server --transport stdio` или вставьте `stdio_config` в `.mcp.json` / `~/.claude.json`.
- **Claude Desktop:** вставьте `stdio_config` в `%APPDATA%\Claude\claude_desktop_config.json` (объедините внутри `mcpServers`) и полностью перезапустите Claude Desktop.
- **Cursor:** вставьте `stdio_config` в `.cursor/mcp.json` (проект) или `~/.cursor/mcp.json` (глобально) и обновите MCP в настройках Cursor.
- **Codex / Antigravity / любой MCP-клиент:** вставьте `stdio_config` (рекомендуемый режим). Для **Streamable HTTP** задайте `AIPBR_MCP_AUTH_TOKEN` (от 16 символов), запустите:
```powershell
$env:AIPBR_MCP_AUTH_TOKEN = "your-strong-random-token-16plus-chars"
python -m aipbr_mcp.mcp_server --transport streamable-http --host 127.0.0.1 --port 8768 --path /mcp
```
и вставьте `streamable_http_config` с заголовком `Authorization: Bearer ${AIPBR_MCP_AUTH_TOKEN}`.

> **Совет:** подключите [`aipbr_mcp/SKILL.md`](aipbr_mcp/SKILL.md) как skill/правила для агента, чтобы он всегда проверял локальную библиотеку, оценивал стоимость перед платным запуском и ставил `max_credits_budget`.

### 3. Кредиты, единый кошелёк и активация
- **UE5, 3ds Max, Blender и MCP** используют один общий **Copy ID и баланс кредитов**.
- Купить ключ на 12 слов можно на [Gumroad](https://danyasuhon.gumroad.com); активируется он внутри любого из трёх плагинов (**AI PBR Studio → Account**).
- При сбое генерации на сервере кредиты возвращаются автоматически (**auto-refund**).

| Операция | 512 / 1024 | 2048 | 4096 |
| :--- | :---: | :---: | :---: |
| `txt2pbr` / `img2img_seamless` / `ai_vision_pbr` / `outpaint_4x` / `bw_mask` | **1 кр** | **2 кр** | **3 кр** |
| `chord_direct` (только извлечение PBR из фото) | **0.5 кр** | **1 кр** | **1.5 кр** |
| `balance`, `pricing`, `estimate`, `dry_run=True`, `presets`, `library`, `dcc-status`, `apply` | **0 кр** | **0 кр** | **0 кр** |

### 4. Инструменты MCP (10 шт.) и ресурсы (3 шт.)
- **Бесплатные (0 кредитов):** `pbr_get_balance`, `pbr_estimate_cost`, `pbr_list_presets`, `pbr_list_local_library`, `pbr_check_dcc_bridges`, `pbr_apply_to_dcc`.
- **Платные (поддерживают `dry_run=True`):** `pbr_generate_material`, `pbr_from_reference`, `pbr_generate_bw_mask`, `pbr_batch_generate`.
- **Ресурсы (0 кредитов):** `aipbr://account/balance`, `aipbr://pricing`, `aipbr://dcc/status`.

### 5. Code Mode (Python SDK и CLI)
Используйте `AIPBRClient` из примера в [английском разделе выше](#english-en) или команды CLI:
```bash
python -m aipbr_mcp.cli balance --json
python -m aipbr_mcp.cli pricing --json
python -m aipbr_mcp.cli library --query "wood" --json
python -m aipbr_mcp.cli dcc-status --json
python -m aipbr_mcp.cli estimate --res 2048 --json
python -m aipbr_mcp.cli generate "brushed bronze metal" --res 1024 --dry-run --json
python -m aipbr_mcp.cli from-ref path/to/photo.jpg --ref-mode chord_direct --res 1024 --dry-run --json
python -m aipbr_mcp.cli bw-mask "cracked plaster alpha mask" --res 1024 --dry-run --json
python -m aipbr_mcp.cli batch jobs.json --max-credits 5 --dry-run --json
python -m aipbr_mcp.cli apply path/to/material_folder --target-dcc 3dsmax --json
python -m aipbr_mcp.cli mcp-config
```

### 6. Живые мосты UE5 / 3ds Max / Blender
- **Unreal Engine 5 (`127.0.0.1:8766`):** работает напрямую, когда запущен мост AI PBR Studio в UE5.
- **3ds Max + Corona (`127.0.0.1:8769`):** запустите в Python-консоли 3ds Max `start_max_pbr_agent_listener()` (пример выше). Если 3ds Max закрыт, автоматически создаётся готовый скрипт `apply_corona_material.ms`.
- **Blender (`127.0.0.1:8770`):** запустите в Scripting-консоли Blender `start_blender_pbr_agent_listener()` (пример выше). Если Blender закрыт, автоматически создаётся скрипт `apply_blender_material.py`.

### 7. Безопасность, переменные окружения и частые проблемы
- Локальные TCP-мосты требуют токен из `%LOCALAPPDATA%\UE5PBRStudio\bridge_token` (или `PBR_DCC_BRIDGE_TOKEN`), принимают только типизированный RPC (`ping`, `apply_pbr_material`) и отбрасывают HTTP-запросы.
- Привязка `streamable-http` не на `127.0.0.1` блокируется без `AIPBR_MCP_AUTH_TOKEN` (от 16 символов).
- Переменные для переопределения путей: `AIPBR_PLUGIN_DIR`, `AIPBR_BLENDER_DIR`, `AIPBR_WORKSPACE_ROOT`, `AIPBR_ALLOWED_DIRS`.
- `ModuleNotFoundError: mcp` → установите зависимости тем же Python, что указан в `mcp-config`.
- `ModuleNotFoundError: aipbr_mcp` → проверьте `PYTHONPATH` (должен указывать на `<путь-к-репо>/MCP`).
- Ошибка импорта модулей ядра → убедитесь, что рядом с `MCP/` есть папка `../3dsMax` (либо задайте `AIPBR_PLUGIN_DIR`).
