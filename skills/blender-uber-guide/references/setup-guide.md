# MCP Setup Reference Guide

Scope: verify, repair, and register the official Blender Lab MCP connection used by this skill (Blender 5.3+ only). Run this guide before any Blender work whenever the MCP connection is unknown, newly configured, or failing.

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract, read-only scene inspection, and orchestration once preflight passes. Rendering details live in [rendering-guide.md](rendering-guide.md).

## Contents

- [Preflight](#preflight)
- [Official Lab MCP Requirements](#official-lab-mcp-requirements)
- [OpenCode Registration](#opencode-registration)
- [Reproducible Setup](#reproducible-setup)
- [Screenshot and Render Quick Facts](#screenshot-and-render-quick-facts)
- [Common Pitfalls](#common-pitfalls)

## Preflight

Run these checks in order. Stop at the first FAIL and apply its remediation. Do not run any scene-mutating code (create, delete, transform, save, render) until Steps 1–4 PASS.

All `await tools.blender.*` calls run inside the `execute` tool (Code Mode). Discover signatures first with `search({ namespace: "blender", query: "..." })`. Wrap Python source in `String.raw` template literals so backslashes (raw Windows paths, `\n`) survive the trip from JavaScript to Python.

### Step 1 — Discover the `blender` tools

In Code Mode, discover tool signatures:

```js
search({ namespace: "blender", query: "execute_blender_code" });
```

Repeat with `query: "summary"` and `query: "screenshot"` to confirm the read-only and screenshot tools exist.

- **PASS:** the `blender` namespace is exposed and `tools.blender.execute_blender_code` resolves.
- **FAIL:** namespace or tools missing → the MCP server is not registered or not connected in OpenCode. Go to [OpenCode Registration](#opencode-registration), confirm the OpenCode CLI's `mcp list` shows `blender connected`, and re-run this step after the config reloads.

Official tools referenced in this guide (use `search` to get exact arguments before calling; never guess a signature):

| Tool | Purpose |
|---|---|
| `execute_blender_code` | Run Python with `bpy` inside the live Blender GUI; assign `result`. |
| `get_blendfile_summary_path_info` | Read-only path info for the open `.blend` file. |
| `get_blendfile_summary_datablocks` | Read-only datablock summary. |
| `get_objects_summary` | Read-only collection/object summary of the scene. |
| `get_object_detail_summary` | Details for one object by `name` (dimensions, not mesh counts). |
| `get_screenshot_of_area_as_image` | Screenshot one area (for example `VIEW_3D`). |
| `get_screenshot_of_window_as_image` | Screenshot the full Blender window. |
| `get_screenshot_of_window_as_json` | Layout/areas/active-object description as JSON. |
| `render_viewport_to_path` / `render_thumbnail_to_path` | Render to the MCP scratch directory (see [Screenshot and Render Quick Facts](#screenshot-and-render-quick-facts)). |
| `search_api_docs` | Query the bundled Blender API/manual RST docs. |

### Step 2 — Read-only blend path info

```js
return await tools.blender.get_blendfile_summary_path_info({});
```

- **PASS:** an envelope (`status` / `result`) comes back without a transport error. An empty or unsaved path still proves the bridge is live.
- **FAIL:** timeout or connection error → the MCP process cannot reach Blender. Confirm the Blender GUI is running and the MCP Bridge Server is listening on `127.0.0.1:9876` in [Official Lab MCP Requirements](#official-lab-mcp-requirements).

### Step 3 — Read-only scene summary

```js
return await tools.blender.get_objects_summary({});
```

- **PASS:** the object summary comes back (an empty scene is valid).
- **FAIL:** same remediation as Step 2. Steps 2–3 failing while Step 1 passed means the tools are registered but calls are not reaching Blender — check the bridge inside Blender and that the `blender-mcp.exe` process is still running.

### Step 4 — `execute_blender_code` smoke test

```js
const code = String.raw`
import bpy
result = {"version": bpy.app.version_string}
`;
return await tools.blender.execute_blender_code({ code });
```

- **PASS:** `status: "ok"` and `result.version` starts with `5.3` (or a higher 5.x). Check the outer `status` and any inner `result` status: a call that returns without throwing is not proof of success.
- **FAIL (status error):** read the returned traceback. `execute_blender_code` runs top-level code — it must assign `result` and must not use `return` (see [core-workflow-guide.md](core-workflow-guide.md) for the full contract). Fix and re-run.
- **FAIL (version below 5.3):** stop. This skill targets Blender 5.3+ only; upgrade Blender and the MCP add-on before continuing.

### Step 5 — Screenshot smoke test

```js
return await tools.blender.get_screenshot_of_area_as_image({
  area_ui_type: "VIEW_3D",
});
```

- **PASS:** a screenshot image appears in the conversation. The JS return value may be `null`/empty even on success (see [Screenshot and Render Quick Facts](#screenshot-and-render-quick-facts)) — judge by the attached image, not the return value.
- **FAIL (background mode rejected):** Blender is running headless (`bpy.app.background`). Screenshots require an interactive GUI; restart Blender with its window open.

### Preflight result table

| Step | Check | Tool | PASS evidence | FAIL → remediation |
|---|---|---|---|---|
| 1 | Tool discovery | `search({ namespace: "blender", ... })` | `tools.blender.execute_blender_code` resolves | Register/reconnect server → [OpenCode Registration](#opencode-registration) |
| 2 | Blend path info | `get_blendfile_summary_path_info({})` | Envelope returned, no transport error | Start Blender GUI + MCP Bridge Server → [Official Lab MCP Requirements](#official-lab-mcp-requirements) |
| 3 | Scene summary | `get_objects_summary({})` | Object summary returned | Same as Step 2 |
| 4 | Code smoke | `execute_blender_code` | `status: "ok"`, version `5.3+` | Fix traceback; if version < 5.3, stop and upgrade |
| 5 | Screenshot smoke | `get_screenshot_of_area_as_image` | Image attached to the conversation | Restart Blender in interactive GUI mode |

### Quick triage

| Symptom | Most likely cause | Go to |
|---|---|---|
| `blender` namespace missing in Code Mode | Server not registered, or the process failed to launch | [OpenCode Registration](#opencode-registration); check the OpenCode CLI's `mcp list` and `command`/`cwd` |
| OpenCode CLI's `mcp list` does not show `blender connected` | Wrong exe path or `cwd`, or `protocol` probe issue | [OpenCode Registration](#opencode-registration); [Verified example paths](#verified-example-paths-reference-machine-only) |
| Tools resolve but summary calls time out | Blender closed, or MCP Bridge Server not started | [Official Lab MCP Requirements](#official-lab-mcp-requirements); [Bridge port check](#bridge-port-check) |
| Nothing listening on port 9876 | Add-on enabled but the bridge server was never started | [Bridge port check](#bridge-port-check) |
| Port 9876 owned by a non-Blender process | Port conflict with another listener or duplicate Blender | [Bridge port check](#bridge-port-check) |
| `execute_blender_code` returns a status error | Python snippet bug (for example a top-level `return`) | Step 4 above; [core-workflow-guide.md](core-workflow-guide.md) |
| Screenshot call errors | Blender running headless/background | Step 5 above |
| Screenshot return value is `null` but no error | Normal size-limit attachment behavior | [Screenshot and Render Quick Facts](#screenshot-and-render-quick-facts) |
| Blender version below 5.3 | Out of scope for this skill | Stop and upgrade Blender |

### Where to stop

- **Steps 1–4 are blocking.** No workflow guide or scene mutation is attempted until all four PASS.
- **Step 5 is blocking only for visual acceptance.** A failed screenshot does not block code execution, but it does block screenshot-based visual checks. Use the render path in [rendering-guide.md](rendering-guide.md) or report that visual verification is unavailable — never claim visual success without an image.
- **Blender version below 5.3 is a hard stop.** Report the version and ask for an upgrade; do not apply older-version workarounds.
- When preflight passes, continue with [core-workflow-guide.md](core-workflow-guide.md).

## Official Lab MCP Requirements

This skill uses only the official Blender Lab MCP (`blender` namespace in OpenCode). No other Blender MCP server or add-on is part of this skill.

```text
OpenCode (Code Mode execute)
  └─ stdio ─▶ blender-mcp.exe  (separate MCP server process)
                └─ TCP 127.0.0.1:9876 ─▶ MCP Bridge Server (inside the running Blender GUI)
                                            └─ lab_blender_org/mcp add-on
```

- **Blender 5.3+** — skill scope. The official MCP itself requires Blender ≥ 5.1.
- **Extension add-on enabled** — `lab_blender_org/mcp`, installed from the `https://lab.blender.org/` extension repository, in Blender Preferences → Add-ons → MCP.
- **MCP Bridge Server started** — enabling the add-on is not enough. Start the bridge (socket) server from the add-on preferences inside Blender.
- **Bridge TCP endpoint** — `127.0.0.1:9876` by default (add-on defaults; overridable with environment variables `BLENDER_MCP_HOST` and `BLENDER_MCP_PORT`).
- **Separate stdio MCP process** — `blender-mcp.exe` is launched by OpenCode over stdio and connects to the add-on bridge over TCP 9876. Enabling the add-on alone does not register tools in OpenCode.
- **Running Blender GUI** — the bridge lives inside the open Blender GUI. Closing Blender breaks all `blender` tool calls.
- **Matching host/port** — if you change `BLENDER_MCP_HOST` or `BLENDER_MCP_PORT`, set the same values for the add-on and for the MCP server process environment.
- **Trusted environment only** — the official MCP executes arbitrary Python inside Blender; run it only where you trust the prompts and code.

### Verified example paths (reference machine only)

Every value in the verified-example column was observed on one Windows machine (Blender 5.3.0, OpenCode 2.6.6). Treat each one as an **example**, not a requirement: discover the real value on your machine with the PowerShell command in the right column. (`<clone>` = the MCP repo clone root.)

| Item | Verified example | Discover on your machine |
|---|---|---|
| Blender executable | `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` | `Get-Process blender \| Select-Object Path`; `Get-ChildItem "C:\Program Files\Blender Foundation" -Directory` |
| Installed add-on | `%APPDATA%\Blender Foundation\Blender\5.3\extensions\lab_blender_org\mcp` (v1.0.3) | `Get-ChildItem "$env:APPDATA\Blender Foundation\Blender" -Directory` |
| MCP repo clone | `D:\Tools\blender_mcp` | `(Get-Content "$HOME\.config\opencode\opencode.json" -Raw \| ConvertFrom-Json).mcp.servers.blender.cwd` |
| Python venv | `D:\Tools\blender_mcp\.venv` (Python 3.12) | `& "<clone>\.venv\Scripts\python.exe" --version` |
| MCP entry point | `D:\Tools\blender_mcp\.venv\Scripts\blender-mcp.exe` | `(Get-Content "$HOME\.config\opencode\opencode.json" -Raw \| ConvertFrom-Json).mcp.servers.blender.command` |
| Installed package | `blender-mcp 1.0.2` (editable install of `<clone>\mcp`); deps `mcp 1.30.0`, `pydantic 2.14.4`, `docutils 0.23.2`, `pyyaml 6.0.5` | `& "<clone>\.venv\Scripts\python.exe" -m pip list` |
| OpenCode global config | `%USERPROFILE%\.config\opencode\opencode.json` (portable: `$HOME\.config\opencode\opencode.json`) | `Get-ChildItem "$HOME\.config\opencode"` |
| OpenCode CLI | `%APPDATA%\rune-opencode.stable\cli\2.6.6-x64-f91d737a6ff1\opencode-cli.exe` (v2.6.6; version/hash folder changes on updates) | `Get-Process opencode-cli \| Select-Object Path` |
| Bridge endpoint | TCP `127.0.0.1:9876` | port check below |
| Bundled API docs | `<clone>\mcp\blmcp\data\api\` and `<clone>\mcp\blmcp\data\manual\` (RST; also reachable via `search_api_docs`) | `Get-ChildItem "<clone>\mcp\blmcp\data"` |

### Bridge port check

```powershell
# 1. Is anything listening on the bridge port? (empty output = nothing listening)
Get-NetTCPConnection -LocalPort 9876 -State Listen -ErrorAction SilentlyContinue |
  Select-Object LocalAddress, LocalPort, OwningProcess

# 2. Which process owns the listener? (expect the running Blender GUI)
Get-NetTCPConnection -LocalPort 9876 -State Listen -ErrorAction SilentlyContinue |
  ForEach-Object { Get-Process -Id $_.OwningProcess } |
  Select-Object ProcessName, Id, Path

# 3. Is Blender running, and from where?
Get-Process blender -ErrorAction SilentlyContinue | Select-Object Id, Path
```

- **PASS:** a `Listen` entry on `127.0.0.1:9876` (or your configured port) owned by the Blender process.
- **Nothing listening:** the add-on may be enabled while the MCP Bridge Server is not started, or Blender is closed. Open Blender → Preferences → Add-ons → MCP → start the MCP Bridge Server, then re-check.
- **Port owned by a different process:** port conflict. Close the other listener, or change `BLENDER_MCP_PORT` in the add-on preferences and in the MCP server environment to an unused port.

## OpenCode Registration

OpenCode stores MCP servers in the global config `$HOME\.config\opencode\opencode.json` (verified example: `%USERPROFILE%\.config\opencode\opencode.json`). Merge the `blender` entry into your existing `opencode.json`; do not replace unrelated keys.

### Add via the CLI, then refine

Discover the CLI executable (it is not on PATH):

```powershell
$cli = (Get-Process opencode-cli | Select-Object -First 1).Path
```

If `opencode-cli` is not running, find the newest binary instead and assign it to `$cli` (the version/hash folder changes on updates):

```powershell
$cli = (Get-ChildItem "$env:APPDATA\rune-opencode.stable\cli" -Recurse -Filter opencode-cli.exe |
  Sort-Object LastWriteTime -Descending | Select-Object -First 1).FullName
```

Register the server and list it (verified flow):

```powershell
& $cli mcp add blender --global -- "D:\Tools\blender_mcp\.venv\Scripts\blender-mcp.exe"
& $cli mcp list
# ✓ blender  connected
```

`mcp add` writes the `blender` entry using the executable you passed; then edit the generated entry in `opencode.json` to add `cwd` and `protocol` as shown below. The exe path above is the verified example — substitute the `blender-mcp.exe` you discovered.

### Verified `opencode.json` entry

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "blender": {
        "type": "local",
        "command": ["D:\\Tools\\blender_mcp\\.venv\\Scripts\\blender-mcp.exe"],
        "cwd": "D:\\Tools\\blender_mcp",
        "protocol": "legacy"
      }
    }
  }
}
```

| Field | Value | Why |
|---|---|---|
| `type` | `"local"` | stdio MCP server process launched by OpenCode (not a remote HTTP server). |
| `command` | absolute path to `blender-mcp.exe` | `blender-mcp.exe` is not on PATH; call the venv executable directly. |
| `cwd` | MCP repo clone root | Working directory for the MCP server process. |
| `protocol` | `"legacy"` | OpenCode transport-mode setting. Intentional here: the bundled `mcp` SDK (mcp 1.30.0) predates the 2026-07-28 revision, and `"legacy"` avoids the extra startup probe that revision defines. |

Keep `protocol: "legacy"` unless the bundled MCP SDK is upgraded; removing it re-enables the extra startup probe this SDK version predates.

### Reload and verify

- **Live reload:** OpenCode reloads `opencode.json` live — no restart needed.
- After saving, `& $cli mcp list` should report `✓ blender  connected`.
- OpenCode injects the server's instructions and exposes the `blender` namespace in Code Mode. Re-run Preflight Step 1 (`search({ namespace: "blender", ... })`).
- If `& $cli mcp list` shows the server as not connected, confirm the Blender GUI and MCP Bridge Server are running (bridge port check above), then re-run the preflight.

### Do not edit `service.json`

Do not hand-edit `service.json` in the OpenCode config directory (verified example: `%USERPROFILE%\.config\opencode\service.json`). It holds internal service credentials and routing. Make all user configuration changes in `opencode.json`; they apply live.

## Reproducible Setup

This is a reinstall runbook only. On the already-configured machine nothing here is required — start at [Preflight](#preflight).

Official references: [Blender Lab MCP page](https://www.blender.org/lab/mcp-server/) and [official source/setup](https://projects.blender.org/lab/blender_mcp).

1. **Clone the official MCP repo** to a local tools path (verified example: `D:\Tools\blender_mcp`; use the clone URL from the official source link above for `<official-repo-url>`):

   ```powershell
   git clone <official-repo-url> D:\Tools\blender_mcp
   ```

2. **Create a Python 3.12 venv and install the server** (PowerShell; no activation needed — call the venv executables directly):

   ```powershell
   Set-Location D:\Tools\blender_mcp
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   .\.venv\Scripts\python.exe -m pip install -r mcp\requirements.txt
   .\.venv\Scripts\python.exe -m pip install -e mcp
   .\.venv\Scripts\blender-mcp.exe --help
   ```

   Verified result: `blender-mcp 1.0.2` editable install with `mcp 1.30.0`, `pydantic 2.14.4`, `docutils 0.23.2`, `pyyaml 6.0.5`; `--help` prints usage. The default `python` on the verified machine is 3.14, so Python 3.12 is selected explicitly via the `py` launcher.

3. **Install and enable the add-on in Blender** — add `https://lab.blender.org/` as an extension repository, install/enable `lab_blender_org/mcp`, then start the MCP Bridge Server in the add-on preferences. On the verified machine the add-on was already installed (v1.0.3) and no rebuild was needed.

4. **Rebuild the add-on only if you changed add-on code** — run from the clone root with the full Blender executable path (verified example `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`, since `blender` is not on PATH):

   ```powershell
   $blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
   & $blender -c extension build --source-dir .\addon\blender_mcp_addon
   & $blender -c extension install-file mcp-1.0.0.zip --repo=user_default
   ```

   The build output is named `<id>-<version>.zip` from the add-on manifest — `blender_manifest.toml` declares `id = "mcp"` and `version = "1.0.0"`, so the package is `mcp-1.0.0.zip` (re-check the manifest version if the clone is updated). That v1.0.0 clone build is older than the installed official add-on v1.0.3; keep the installed add-on unless you specifically need to change add-on code. Reloading the add-on restarts the bridge and disrupts the live connection.

5. **Register the server in OpenCode** — see [OpenCode Registration](#opencode-registration), then run [Preflight](#preflight) from Step 1.

## Screenshot and Render Quick Facts

| Tool | Returns | Use when |
|---|---|---|
| `get_screenshot_of_window_as_image({})` | Image of the full Blender window, including UI, panels, overlays | UI state or panel context matters |
| `get_screenshot_of_area_as_image({ area_ui_type: "VIEW_3D" })` | Image of one area; uses the context area if it matches, otherwise the largest matching area; in Quad View the whole area (all quadrants) is captured | Judging viewport composition or model shape |
| `get_screenshot_of_window_as_json({})` | Layout, areas, and active-object description | Structural check without an image |
| `render_viewport_to_path` / `render_thumbnail_to_path` | Normal render written to Blender's MCP scratch directory; returned `result.filepath` is authoritative | Final look of materials and lighting |

- **Interactive GUI only:** screenshots require an interactive Blender GUI; background mode (`bpy.app.background`) is rejected. In headless/background mode use a render instead, and never interpret unavailable GUI capture as a successful visual check.
- **Message size limit:** images are auto-downscaled to fit the 1 MiB MCP message limit (about 768 KB raw PNG). Inside `execute`, the awaited value may come back `null` or empty even though the image is attached to the conversation — judge by the image appearing, not the JS return value.
- **Render-to-path scratch-directory quirk:** `render_viewport_to_path` and `render_thumbnail_to_path` are misleading names. They perform a normal `bpy.ops.render.render` and write into `<Blender tempdir>\blender_mcp\<basename>`, ignoring the directory you pass. Always read the returned `result.filepath`, never assume the requested path was written. To render to an exact destination, call Blender directly inside `execute_blender_code`:

  ```js
  const code = String.raw`
  import bpy, os
  scene = bpy.context.scene
  scene.render.filepath = r"D:\renders\out.png"
  bpy.ops.render.render(write_still=True)
  result = {"exists": os.path.exists(scene.render.filepath)}
  `;
  return await tools.blender.execute_blender_code({ code });
  ```

- **Full rendering recipes** (engine, AgX looks, EEVEE 5.3 settings, slow first render) → [rendering-guide.md](rendering-guide.md).
- **Execution contract, read-only summaries, timeouts, and orchestration** → [core-workflow-guide.md](core-workflow-guide.md).

## Common Pitfalls

- **Upstream wiki page returns a Cloudflare "Just a moment..." challenge** — the Blender Lab wiki is Cloudflare-protected, so fetch/curl cannot read it → read the identical local guide at `<clone>\readme_local_llm.rst` or use the bundled RST docs through `search_api_docs`.
- **Setup page tells you to download `.gguf` models or run `llama-server`** — that page covers llama.cpp as the MCP client (including `blender-mcp --transport http --port 9191`) and is not needed for OpenCode → OpenCode launches `blender-mcp.exe` over stdio itself; skip every llama.cpp step.
- **Something is listening on port 8080 and you assume it is an LLM or the bridge** — on the verified machine port 8080 is Docker's backend → do not infer a local LLM or MCP bridge from port 8080; the add-on bridge defaults to TCP 9876.
- **`opencode` is not recognized as a command** — the OpenCode CLI is not on PATH → locate it with `Get-Process opencode-cli | Select-Object Path` (or the newest `opencode-cli.exe` under `%APPDATA%\rune-opencode.stable\cli\`); the version/hash folder changes on updates, so re-discover after upgrading.
- **`blender` is not recognized as a command** — Blender is not on PATH → use the full executable path (verified example `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`) or discover it with `Get-Process blender | Select-Object Path`.
- **Upstream setup commands fail with `source` or `export` not recognized** — upstream docs use bash syntax and the Windows shell is PowerShell → call `.venv\Scripts\python.exe` and `.venv\Scripts\blender-mcp.exe` directly without activation, and use `$env:VAR = "value"` for environment variables.
- **Installed add-on differs from the local clone** — the clone's add-on manifest is v1.0.0 while the installed official add-on is v1.0.3 → keep the installed add-on unless you specifically need to change add-on code; rebuild/install only then.
- **Add-on is enabled but no tools appear in OpenCode** — enabling the add-on does not start the bridge socket and does not register tools in the agent host → start the MCP Bridge Server in the add-on preferences, register the separate `blender-mcp.exe` stdio server in `opencode.json`, and verify with the port check and the OpenCode CLI's `mcp list`. Start the bridge server itself, not just the add-on.
- **All `blender` tool calls break after closing Blender** — the bridge runs inside the Blender GUI process → reopen Blender, start the MCP Bridge Server, and re-run the preflight; there is no headless bridge path for MCP calls.
- **Live connection drops while Blender stays open** — reloading the add-on restarts the bridge and disrupts the active connection → avoid reloading the add-on mid-session; if the connection drops, restart the bridge and re-run the preflight.
- **Bridge will not start or calls time out with a port error** — port `9876` is already in use by another listener (for example a second Blender instance) → inspect `Get-NetTCPConnection -LocalPort 9876` and its owning process, close the duplicate listener, or set the same unused `BLENDER_MCP_PORT` (and `BLENDER_MCP_HOST`) on both the add-on and the MCP server process.
- **MCP server hits an unexpected startup probe in OpenCode** — `protocol` was omitted or changed away from `"legacy"`; the bundled `mcp` SDK (1.30.0) predates the 2026-07-28 revision and `"legacy"` avoids the extra startup probe → keep `"protocol": "legacy"` in the `blender` server entry in `opencode.json` and let OpenCode reload.
- **Tempted to edit `service.json` to fix the connection** — `service.json` holds internal service credentials and routes and is not user configuration → never hand-edit it; change `opencode.json` instead, which applies live.
