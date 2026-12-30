# MCP Setup Reference Guide

Scope: verify, repair, and register the official Blender Lab MCP connection used by this skill (Blender 5.3+ only). Run this guide before any Blender work whenever the MCP connection is unknown, newly configured, or failing.

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract, read-only scene inspection, and orchestration once preflight passes. Rendering details live in [rendering-guide.md](rendering-guide.md).

## Contents

- [Preflight](#preflight)
- [Official Lab MCP Requirements](#official-lab-mcp-requirements)
- [MCP Client Registration](#mcp-client-registration)
- [Reproducible Setup](#reproducible-setup)
- [Screenshot and Render Quick Facts](#screenshot-and-render-quick-facts)
- [Common Pitfalls](#common-pitfalls)

## Preflight

Run these checks in order. Stop at the first FAIL and apply its remediation. Do not run any scene-mutating code (create, delete, transform, save, render) until Steps 1–4 PASS.

Use your MCP client's tool listing/discovery to confirm the `blender` server's tool names and argument schemas before calling them; never guess signatures. Call each tool with the JSON arguments shown below through your MCP client's normal tool-call mechanism.

### Step 1 — Discover the `blender` tools

List the tools exposed by the `blender` MCP server in your client and confirm the `execute_blender_code` tool, read-only summary tools, and screenshot tools are present.

- **PASS:** the `blender` server is connected and `execute_blender_code` resolves alongside at least one read-only summary tool and one screenshot tool.
- **FAIL:** the server or its tools are missing → the MCP server is not registered or not connected. Go to [MCP Client Registration](#mcp-client-registration), confirm your client shows the `blender` server connected, and re-run this step after the configuration reloads.

Tools referenced in this guide (use your client's tool discovery to get exact arguments before calling; never guess a signature):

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

Call `get_blendfile_summary_path_info` with `{}`.

- **PASS:** an envelope (`status` / `result`) comes back without a transport error. An empty or unsaved path still proves the bridge is live.
- **FAIL:** timeout or connection error → the MCP process cannot reach Blender. Confirm the Blender GUI is running and the MCP Bridge Server is listening on `127.0.0.1:9876` in [Official Lab MCP Requirements](#official-lab-mcp-requirements).

### Step 3 — Read-only scene summary

Call `get_objects_summary` with `{}`.

- **PASS:** the object summary comes back (an empty scene is valid).
- **FAIL:** same remediation as Step 2. Steps 2–3 failing while Step 1 passed means the tools are registered but calls are not reaching Blender — check the bridge inside Blender and that the `blender-mcp` server process is still running.

### Step 4 — `execute_blender_code` smoke test

Call `execute_blender_code` with this Python source as `code`:

```python
import bpy
result = {"version": bpy.app.version_string}
```

- **PASS:** `status: "ok"` and the reported version is `5.3` or newer (including 6.x); compare the parsed numeric version rather than a string prefix. Check the outer `status` and any inner `result` status: a call that returns without throwing is not proof of success.
- **FAIL (status error):** read the returned traceback. `execute_blender_code` runs top-level code — it must assign `result` and must not use `return` (see [core-workflow-guide.md](core-workflow-guide.md) for the full contract). Fix and re-run.
- **FAIL (version below 5.3):** stop. This skill targets Blender 5.3+ only; upgrade Blender and the MCP add-on before continuing.

### Step 5 — Screenshot smoke test

Call `get_screenshot_of_area_as_image` with `{ "area_ui_type": "VIEW_3D" }`.

- **PASS:** a screenshot image appears in the conversation. The tool's return value may be `null`/empty even on success (see [Screenshot and Render Quick Facts](#screenshot-and-render-quick-facts)) — judge by the attached image, not the return value.
- **FAIL (background mode rejected):** Blender is running headless (`bpy.app.background`). Screenshots require an interactive GUI; restart Blender with its window open.

### Preflight result table

| Step | Check | Tool | PASS evidence | FAIL → remediation |
|---|---|---|---|---|
| 1 | Tool discovery | Client tool list | `execute_blender_code` resolves | Register/reconnect server → [MCP Client Registration](#mcp-client-registration) |
| 2 | Blend path info | `get_blendfile_summary_path_info({})` | Envelope returned, no transport error | Start Blender GUI + MCP Bridge Server → [Official Lab MCP Requirements](#official-lab-mcp-requirements) |
| 3 | Scene summary | `get_objects_summary({})` | Object summary returned | Same as Step 2 |
| 4 | Code smoke | `execute_blender_code` | `status: "ok"`, version `5.3+` | Fix traceback; if version < 5.3, stop and upgrade |
| 5 | Screenshot smoke | `get_screenshot_of_area_as_image` | Image attached to the conversation | Restart Blender in interactive GUI mode |

### Quick triage

| Symptom | Most likely cause | Go to |
|---|---|---|
| `blender` server or tools missing in the MCP client | Server not registered, or the process failed to launch | [MCP Client Registration](#mcp-client-registration); check the client's server status/log and registered command/cwd |
| Server listed but not connected | Wrong executable path or `cwd`, missing dependencies, or launch failure | [MCP Client Registration](#mcp-client-registration); [Reference paths and discovery](#reference-paths-and-discovery) |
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

This skill uses only the official Blender Lab MCP (`blender` server). No other Blender MCP server or add-on is part of this skill.

```text
MCP client / agent host
  └─ stdio ─▶ blender-mcp(.exe)  (separate MCP server process)
                └─ TCP 127.0.0.1:9876 ─▶ MCP Bridge Server (inside the running Blender GUI)
                                            └─ lab_blender_org/mcp add-on
```

- **Blender 5.3+** — skill scope. The official MCP itself requires Blender ≥ 5.1.
- **Extension add-on enabled** — `lab_blender_org/mcp`, installed from the `https://lab.blender.org/` extension repository, in Blender Preferences → Add-ons → MCP.
- **MCP Bridge Server started** — enabling the add-on is not enough. Start the bridge (socket) server from the add-on preferences inside Blender.
- **Bridge TCP endpoint** — `127.0.0.1:9876` by default (add-on defaults; overridable with environment variables `BLENDER_MCP_HOST` and `BLENDER_MCP_PORT`).
- **Separate stdio MCP process** — `blender-mcp` (`blender-mcp.exe` on Windows) is launched by your MCP client over stdio and connects to the add-on bridge over TCP 9876. Enabling the add-on alone does not register tools in your client.
- **Running Blender GUI** — the bridge lives inside the open Blender GUI. Closing Blender breaks all `blender` tool calls.
- **Matching host/port** — if you change `BLENDER_MCP_HOST` or `BLENDER_MCP_PORT`, set the same values for the add-on and for the MCP server process environment.
- **Trusted environment only** — the official MCP executes arbitrary Python inside Blender; run it only where you trust the prompts and code.

### Reference paths and discovery

These are typical locations and discovery commands; substitute the values found on your machine. `<mcp-clone>` is the local directory where you clone the official MCP repository.

| Item | Typical location | Discover on your machine |
|---|---|---|
| Blender executable (Windows) | `C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` | `Get-Process blender \| Select-Object Path`; `Get-ChildItem "C:\Program Files\Blender Foundation" -Directory` |
| Blender executable (macOS) | `/Applications/Blender.app/Contents/MacOS/Blender` | `which blender`; `ls /Applications \| grep -i blender` |
| Blender executable (Linux) | `/usr/bin/blender` or `/opt/blender*/blender` | `which blender`; `ls -d /opt/blender* ~/blender* 2>/dev/null` |
| Installed add-on | `%APPDATA%\Blender Foundation\Blender\5.3\extensions\lab_blender_org\mcp` (Windows); `~/Library/Application Support/Blender/5.3/extensions/lab_blender_org/mcp` (macOS); `~/.config/blender/5.3/extensions/lab_blender_org/mcp` (Linux) | Blender Preferences → Add-ons → MCP, or list the Blender user config directory |
| MCP repo clone | `<mcp-clone>` (any local path you choose) | your chosen path |
| Python venv | `<mcp-clone>/.venv` (Python 3.12) | Windows `<mcp-clone>\.venv\Scripts\python.exe --version`; macOS/Linux `<mcp-clone>/.venv/bin/python --version` |
| MCP entry point | Windows `<mcp-clone>\.venv\Scripts\blender-mcp.exe`; macOS/Linux `<mcp-clone>/.venv/bin/blender-mcp` | inspect the venv `Scripts`/`bin` directory |
| Bridge endpoint | TCP `127.0.0.1:9876` | port check below |
| Bundled API docs | `<mcp-clone>/mcp/blmcp/data/api/` and `<mcp-clone>/mcp/blmcp/data/manual/` (RST; also reachable via `search_api_docs`) | Windows `Get-ChildItem "<mcp-clone>\mcp\blmcp\data"`; macOS/Linux `ls <mcp-clone>/mcp/blmcp/data` |

### Bridge port check

Windows (PowerShell):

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

macOS / Linux (POSIX):

```bash
# 1-2. Is anything listening on the bridge port, and which process owns it?
lsof -nP -iTCP:9876 -sTCP:LISTEN
# or, where ss is available:
ss -ltnp 'sport = :9876'

# 3. Is Blender running, and from where?
pgrep -alf blender
```

- **PASS:** a `Listen` entry on `127.0.0.1:9876` (or your configured port) owned by the Blender process.
- **Nothing listening:** the add-on may be enabled while the MCP Bridge Server is not started, or Blender is closed. Open Blender → Preferences → Add-ons → MCP → start the MCP Bridge Server, then re-check.
- **Port owned by a different process:** port conflict. Close the other listener, or change `BLENDER_MCP_PORT` in the add-on preferences and in the MCP server environment to an unused port.

## MCP Client Registration

Register the `blender-mcp` executable as a local stdio MCP server in your MCP client or agent host. Configuration syntax, reload behavior, and server-status display depend on the client — follow that client's MCP configuration documentation.

Typical local stdio server settings:

| Setting | Value |
|---|---|
| Executable / command | Windows: `<mcp-clone>\.venv\Scripts\blender-mcp.exe`; macOS/Linux: `<mcp-clone>/.venv/bin/blender-mcp` (absolute path; not on PATH) |
| Arguments | none for the default stdio bridge |
| Working directory / cwd | `<mcp-clone>` |
| Environment | set `BLENDER_MCP_HOST` / `BLENDER_MCP_PORT` only if you changed them on the add-on; the values must match |
| Transport | stdio (local process) |

Steps:

1. **Add the server entry** to your client configuration, substituting `<mcp-clone>` with your local clone path and merging into existing entries without replacing unrelated configuration.
2. **Reload or reconnect** the client's MCP connections (some clients apply configuration live; others need a restart).
3. **Confirm the client shows the `blender` server connected** and exposes its tools.
4. **Re-run Preflight Step 1** to verify `execute_blender_code`, summary tools, and screenshot tools resolve.

If the client cannot start the server, run the venv executable (`<mcp-clone>\.venv\Scripts\blender-mcp.exe --help` on Windows; `<mcp-clone>/.venv/bin/blender-mcp --help` on macOS/Linux) from `<mcp-clone>`, check the Python 3.12 venv exists (see [Reproducible Setup](#reproducible-setup)), and read the client's server log. If the client shows the server connected but calls time out, confirm the Blender GUI and MCP Bridge Server are running ([Bridge port check](#bridge-port-check)).

## Reproducible Setup

This is a reinstall runbook only. On the already-configured machine nothing here is required — start at [Preflight](#preflight).

Official references: [Blender Lab MCP page](https://www.blender.org/lab/mcp-server/) and [official source/setup](https://projects.blender.org/lab/blender_mcp).

1. **Clone the official MCP repo** to a local path of your choice (`<mcp-clone>`; use the clone URL from the official source link above for `<official-repo-url>`):

   ```bash
   git clone <official-repo-url> <mcp-clone>
   ```

2. **Create a Python 3.12 venv and install the server** (no activation needed — call the venv executables directly):

   Windows (PowerShell):

   ```powershell
   Set-Location <mcp-clone>
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   .\.venv\Scripts\python.exe -m pip install -r mcp\requirements.txt
   .\.venv\Scripts\python.exe -m pip install -e mcp
   .\.venv\Scripts\blender-mcp.exe --help
   ```

   macOS / Linux:

   ```bash
   cd <mcp-clone>
   python3.12 -m venv .venv
   .venv/bin/python -m pip install --upgrade pip
   .venv/bin/python -m pip install -r mcp/requirements.txt
   .venv/bin/python -m pip install -e mcp
   .venv/bin/blender-mcp --help
   ```

   Select Python 3.12 explicitly because a system default `python` may be a different version. The final `--help` prints usage.

3. **Install and enable the add-on in Blender** — add `https://lab.blender.org/` as an extension repository, install/enable `lab_blender_org/mcp`, then start the MCP Bridge Server in the add-on preferences.

4. **Rebuild the add-on only if you changed add-on code** — run from the clone root with the full Blender executable path (substitute the path discovered in [Reference paths and discovery](#reference-paths-and-discovery)):

   Windows (PowerShell):

   ```powershell
   $blender = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
   & $blender -c extension build --source-dir .\addon\blender_mcp_addon
   & $blender -c extension install-file mcp-1.0.0.zip --repo=user_default
   ```

   macOS / Linux:

   ```bash
   blender --command extension build --source-dir ./addon/blender_mcp_addon
   blender --command extension install-file mcp-1.0.0.zip --repo=user_default
   ```

   The build output is named `<id>-<version>.zip` from the add-on manifest — check `addon/blender_mcp_addon/blender_manifest.toml` for the current `id` and `version` and substitute the resulting archive name. A locally built clone may be older than the installed official add-on; keep the installed add-on unless you specifically need to change add-on code. Reloading the add-on restarts the bridge and disrupts the live connection.

5. **Register the server in your MCP client** — see [MCP Client Registration](#mcp-client-registration), then run [Preflight](#preflight) from Step 1.

## Screenshot and Render Quick Facts

| Tool | Returns | Use when |
|---|---|---|
| `get_screenshot_of_window_as_image({})` | Image of the full Blender window, including UI, panels, overlays | UI state or panel context matters |
| `get_screenshot_of_area_as_image({ "area_ui_type": "VIEW_3D" })` | Image of one area; uses the context area if it matches, otherwise the largest matching area; in Quad View the whole area (all quadrants) is captured | Judging viewport composition or model shape |
| `get_screenshot_of_window_as_json({})` | Layout, areas, and active-object description | Structural check without an image |
| `render_viewport_to_path` / `render_thumbnail_to_path` | Normal render written to Blender's MCP scratch directory; returned `result.filepath` is authoritative | Final look of materials and lighting |

- **Interactive GUI only:** screenshots require an interactive Blender GUI; background mode (`bpy.app.background`) is rejected. In headless/background mode use a render instead, and never interpret unavailable GUI capture as a successful visual check.
- **Message size limit:** images are auto-downscaled to fit the 1 MiB MCP message limit (about 768 KB raw PNG). The tool's return value may come back `null` or empty even though the image is attached to the conversation — judge by the image appearing, not by the return value.
- **Render-to-path tools:** `render_viewport_to_path` and `render_thumbnail_to_path` write to the MCP scratch directory, not the requested directory — always read the returned `result.filepath`; the full quirk and exact-destination method live in [rendering-guide.md](rendering-guide.md#render-contract).
- **Full rendering recipes** (engine, AgX looks, EEVEE 5.3 settings, slow first render) → [rendering-guide.md](rendering-guide.md).
- **Execution contract, read-only summaries, timeouts, and orchestration** → [core-workflow-guide.md](core-workflow-guide.md).

## Common Pitfalls

- **Upstream wiki page returns a Cloudflare "Just a moment..." challenge** — the Blender Lab wiki is Cloudflare-protected, so fetch/curl cannot read it → read the identical local guide at `<mcp-clone>/readme_local_llm.rst` or use the bundled RST docs through `search_api_docs`.
- **Setup page tells you to download `.gguf` models or run `llama-server`** — that page covers llama.cpp as the MCP client (including `blender-mcp --transport http --port 9191`) and is not needed for a stdio MCP client → point your MCP client at the stdio server executable and skip every llama.cpp step.
- **Something is listening on port 8080 and you assume it is an LLM or the bridge** — another local service such as Docker may own port 8080 → do not infer an LLM or MCP bridge from port 8080; the add-on bridge defaults to TCP 9876.
- **`blender-mcp` is not found or the MCP client cannot launch it** — the venv executable is not on PATH → call the venv executable by absolute path (`<mcp-clone>\.venv\Scripts\blender-mcp.exe` on Windows; `<mcp-clone>/.venv/bin/blender-mcp` on macOS/Linux) and set the server's working directory to `<mcp-clone>`.
- **`blender` is not recognized as a command** — Blender is not on PATH → use the full executable path (`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe` on Windows; `/Applications/Blender.app/Contents/MacOS/Blender` on macOS) or discover it with `Get-Process blender | Select-Object Path` / `which blender` / `pgrep -alf blender`.
- **Upstream setup commands fail with `source` or `export` not recognized** — upstream docs use bash syntax and the Windows shell is PowerShell → call `.venv\Scripts\python.exe` and `.venv\Scripts\blender-mcp.exe` directly without activation, and use `$env:VAR = "value"` for environment variables.
- **Installed add-on differs from the local clone** — the clone's add-on manifest version can differ from the installed official add-on → check the manifest version, keep the installed add-on unless you specifically need to change add-on code, and rebuild/install only then.
- **Add-on is enabled but no tools appear in the MCP client** — enabling the add-on does not start the bridge socket and does not register tools in the agent host → start the MCP Bridge Server in the add-on preferences, register the separate stdio `blender-mcp` server in your MCP client, and verify with the port check and client tool discovery.
- **All `blender` tool calls break after closing Blender** — the bridge runs inside the Blender GUI process → reopen Blender, start the MCP Bridge Server, and re-run the preflight; there is no headless bridge path for MCP calls.
- **Live connection drops while Blender stays open** — reloading the add-on restarts the bridge and disrupts the active connection → avoid reloading the add-on mid-session; if the connection drops, restart the bridge and re-run the preflight.
- **Bridge will not start or calls time out with a port error** — port `9876` is already in use by another listener (for example a second Blender instance) → inspect the listener with `Get-NetTCPConnection -LocalPort 9876` on Windows or `lsof -nP -iTCP:9876 -sTCP:LISTEN` / `ss -ltnp` on macOS/Linux and its owning process, close the duplicate listener, or set the same unused `BLENDER_MCP_PORT` (and `BLENDER_MCP_HOST`) on both the add-on and the MCP server process.
