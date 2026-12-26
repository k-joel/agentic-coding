# Add-on Development Reference Guide

Scope: build, validate, package, and debug a Blender 5.3+ extension add-on (manifest, registration, operators, panels, preferences, bundled wheels) starting from the bundled four-file template. Covers headless verification with `check_addon` and enablement/testing in Blender and the live MCP session.

Pairs with [core-workflow-guide.md](./core-workflow-guide.md) for the `execute_blender_code` contract and safe live-scene testing. If the MCP connection is not known to be working, run [setup-guide.md](./setup-guide.md) preflight first; folder-level batch jobs belong in [pipeline-automation-guide.md](./pipeline-automation-guide.md).

## Contents

- [Choose the Verification Path](#choose-the-verification-path)
- [Extension Layout and Manifest](#extension-layout-and-manifest)
- [Scaffold from the Template](#scaffold-from-the-template)
- [Implementation Contract](#implementation-contract)
- [Registration and Teardown](#registration-and-teardown)
- [Validate and Package with check_addon](#validate-and-package-with-check_addon)
- [Enable and Test Inside Blender and MCP](#enable-and-test-inside-blender-and-mcp)
- [Common Pitfalls](#common-pitfalls)

## Choose the Verification Path

| Situation | Path | What it proves |
|---|---|---|
| New add-on, manifest, operator, panel, or preferences | Scaffold from `../assets/addon_template/`, then `check_addon --source-dir ./my_tool` | Manifest parses, `extension build` produces one temp archive, every packaged `.py` compiles |
| Registration or teardown changed | `check_addon --source-dir ./my_tool --exercise` (reviewed code only) | Two register/unregister cycles leave common registered types, RNA properties, and handlers unchanged |
| Operator behavior, undo/redo, dialog, modal, drawing, menu/keymap cleanup, preferences persistence | Enable in the Blender GUI and test in the live MCP session or manually | Interactive behavior the headless checker cannot observe |
| Delivery archive (`.zip`) | `<blender> --factory-startup --command extension validate/build` | Manifest metadata validation and the packaged archive; installing into a profile is a separate action |

`check_addon` is background-only: its `run()` raises when `bpy.app.background` is false. Never invoke it from the live MCP `execute_blender_code` session; run it from a terminal through `run_in_blender.py` or `blender -b`.

## Extension Layout and Manifest

```text
my_tool/
├── blender_manifest.toml   # extension metadata, version floor, permissions, build excludes
├── __init__.py             # classes tuple, register(), unregister()
├── operators.py            # PropertyGroup + Operator
└── ui.py                   # Panel + AddonPreferences + menu callback
```

| Template file | Role |
|---|---|
| `blender_manifest.toml` | Extension identity and metadata, minimum Blender version, license, optional permissions/wheels, `[build]` exclude patterns |
| `__init__.py` | Imports `operators` and `ui`, declares `classes`, registers with collision check and rollback, unregisters in reverse order |
| `operators.py` | `MYTOOL_PG_settings` (scene PropertyGroup) and `MYTOOL_OT_offset_selected` (operator with `poll`, `invoke`, `execute`) |
| `ui.py` | `MYTOOL_PT_main` 3D Viewport sidebar panel, `MYTOOL_AP_preferences` add-on preferences, `menu_func` object-menu entry |

Manifest rules (edit every field to match the add-on):

| Field | Rule |
|---|---|
| `schema_version` | `"1.0.0"` in the template |
| `id` | Stable, lowercase, underscores only (`my_tool`); never change after publishing; `check_addon` also uses it as the imported package name |
| `version` | Semantic version; the build output is `<id>-<version>.zip` |
| `name`, `tagline`, `maintainer` | Display name; short tagline without a trailing period; `Name <email>` |
| `type` | Must be `"add-on"`; `check_addon` rejects other extension types |
| `license`, `tags` | SPDX expression list (template: `["SPDX:GPL-3.0-or-later"]`) and valid extension tags (template: `["Mesh", "Object"]`) |
| `blender_version_min`, `blender_version_max` | Set the minimum to the lowest release you actually support; use `"5.3.0"` when relying on 5.3-only APIs such as `UILayout.label_multiline`; maximum is optional |
| `[permissions]` | Declare only what you use, each with a short reason (`files = "Import/export files"`, `network = "Download assets"`); the template declares none |
| `platforms`, `wheels` | Only for platform-specific bundled wheels; test each target platform |
| `[build] paths_exclude_pattern` | Template excludes `__pycache__/`, `/.git/`, `/tests/`, `*.zip`; keeps caches, VCS data, tests, and old archives out of the package |

- Keep `id` synchronized with code: replace `my_tool` and `MYTOOL` consistently across the manifest, class names, operator IDs, panel button, menu callback, scene property, and preferences.
- Use package-relative imports (`from . import operators, ui`) and `__package__` for preferences. Never hard-code the extension module path.
- Keep registration declarative: no scene edits, file writes, or network access during enable/import.
- Use only Blender 5.3+ APIs and make sure `blender_version_min` covers any newer API you call (for example `UILayout.label_multiline` requires 5.3).

Renamed manifest example (template values filled in; add optional keys only when needed):

```toml
schema_version = "1.0.0"

id = "my_tool"                 # lowercase, underscores only; never change after publishing
version = "1.0.0"
name = "My Tool"
tagline = "Offset selected objects along one axis"
maintainer = "Your Name <you@example.com>"
type = "add-on"
tags = ["Mesh", "Object"]

blender_version_min = "5.3.0"
license = ["SPDX:GPL-3.0-or-later"]
# platforms = ["windows-x64", "macos-arm64", "linux-x64"]   # only with platform-specific wheels
# wheels = ["./wheels/somepkg-1.0-py3-none-any.whl"]

# [permissions]
# files = "Import/export files"

[build]
paths_exclude_pattern = ["__pycache__/", "/.git/", "/tests/", "*.zip"]
```

### Permissions and Bundled Wheels

- Add a `[permissions]` entry only for a capability the add-on actually uses, with a short reason string (`files`, `network` in the template comments). Request access from operator code and respect `bpy.app.online_access` before any network call.
- List compatible wheels as package-relative paths in `wheels` and declare `platforms` when shipping platform-specific binaries. Build and test on every target platform; a wheel that imports only on the build machine fails the packaged install.
- Keep `blender_version_min` at the lowest release actually supported by both your code and any bundled wheels.

## Scaffold from the Template

The bundled scaffold lives at `../assets/addon_template/` (`blender_manifest.toml`, `__init__.py`, `operators.py`, `ui.py`). Copy it into a project directory before editing — do not edit the asset in place.

```powershell
# <skill-dir> is the installed skill root (the folder containing SKILL.md)
Copy-Item -Recurse "<skill-dir>/assets/addon_template" "./my_tool"
```

Bash/macOS/Linux equivalent: `cp -r <skill-dir>/assets/addon_template ./my_tool`.

1. **Rename the identity.** Pick a stable lowercase package ID and replace `my_tool` / `MYTOOL` everywhere (manifest, class names, operator `bl_idname`, panel button operator string, menu callback, `Scene.my_tool` pointer property and lookups, panel category). A missed occurrence gives a button that calls a non-existent operator or a property read on the wrong name.
2. **Complete the manifest.** Set `id`, `version`, `name`, `tagline` (no trailing period), `maintainer`, `license`, `tags`, and `blender_version_min` to real values; uncomment and fill `[permissions]` only for capabilities you use.
3. **Rename classes and IDs.** The template class names appear in their defining files and in the `classes` tuple in `__init__.py`: `MYTOOL_PG_settings`, `MYTOOL_OT_offset_selected`, `MYTOOL_PT_main`, `MYTOOL_AP_preferences`. The operator ID `my_tool.offset_selected` appears in `bl_idname`, the panel's `self.layout.operator(...)`, and `menu_func`.
4. **Keep preferences dynamic.** Leave `AddonPreferences.bl_idname = __package__` and the lookup `context.preferences.addons.get(__package__)` package-relative; extension packages are imported under a repo-prefixed name, so a hard-coded module string returns `None`.
5. **Trim unused parts.** If you drop the menu entry, panel, or preferences class, remove it from `classes`, from `register()`, and from `unregister()` together.
6. **Run the checker before enabling.** The untouched template passes both checks on Blender 5.3 (`files: 4`, `scripts: 3`, `bytes: 2626`, `cycles: 2` after `--exercise`); your edited version must pass before GUI testing.

## Implementation Contract

Define the contract before writing behavior. The template operator moves each selected editable object's parent-space location along one axis; decide what yours changes, what stays untouched, and what one Undo reverts.

1. **Coordinates and selection.** State whether edits are local, parent-space, or world-space. Because the template changes each editable selection independently, selecting a parent and its child moves the child twice in world space — filter to intended roots or document the behavior.
2. **Locked and linked data.** Respect `ob.is_editable` (linked/library data is not editable), `ob.lock_location` / other locks, and hidden or excluded collections. Report skipped objects instead of silently assuming success.
3. **Properties.** Register `PropertyGroup` classes before types that depend on them (template order: `MYTOOL_PG_settings` first). Use annotated class properties such as `distance: bpy.props.FloatProperty(unit="LENGTH")`; on an existing RNA type assign a `PointerProperty`, check the property name is free first, and read it through attribute access. Use `update=` callbacks or explicit operators instead of mutating data from `draw()`.
4. **Operators.** Keep `poll(cls, context)` cheap and check the actual mode, selection, and context. Use `invoke(self, context, event)` to seed values from scene settings or open a dialog. Put the operation in `execute(self, context)` so background and script tests can supply arguments directly, return `{"CANCELLED"}` before any mutation on invalid input, and use `bl_options = {"REGISTER", "UNDO"}` for reversible data edits. Report `{"WARNING"}` / `{"INFO"}` via `self.report` instead of printing.
5. **UI and draw callbacks.** Draw from the current context (template panel: `VIEW_3D` / `UI` region, `bl_category` sidebar tab, `poll` checking `context.scene`). Never retain object pointers across undo or a file change, and never modify data from draw callbacks.
6. **Modal tools.** Create timer and draw handles per invocation, store them on the operator instance, and remove them on finish, cancellation, and every error path. A modal operator that leaks a timer keeps firing after disable or file change.
7. **Side effects and preferences.** Registration must not edit the scene, write files, or touch the network. Declare manifest permissions with reasons, respect `bpy.app.online_access`, and test bundled wheels on each target platform.

## Registration and Teardown

1. **Register in dependency order.** Property groups first, then operators, panels, and preferences (the template's `classes` tuple already follows this order). Register menu callbacks, handlers, keymaps, and RNA pointer properties only after the classes they depend on succeed.
2. **Check RNA property names before assigning.** The template refuses to double-register its scene property:
   ```python
   if hasattr(bpy.types.Scene, "my_tool"):
       raise RuntimeError("Scene.my_tool is already registered. Use a unique property name.")
   ```
3. **Roll back partial registration on exceptions.** Wrap the whole sequence in `try/except`; delete any RNA property added and unregister already-registered classes in reverse order (template `register()`):
   ```python
   registered = []
   try:
       for cls in classes:
           bpy.utils.register_class(cls)
           registered.append(cls)
       bpy.types.Scene.my_tool = bpy.props.PointerProperty(type=operators.MYTOOL_PG_settings)
       bpy.types.VIEW3D_MT_object.append(ui.menu_func)
   except Exception:
       if hasattr(bpy.types.Scene, "my_tool"):
           del bpy.types.Scene.my_tool
       for cls in reversed(registered):
           bpy.utils.unregister_class(cls)
       raise
   ```
   If you append anything after the menu callback, extend the rollback (remove the callback/handler/timer/keymap) because the template's `except` only removes the property and registered classes.
4. **Unwind everything on disable.** Remove menu callbacks, handlers, draw hooks, timers, and keymaps first; then delete RNA properties; then unregister classes in reverse order. Template `unregister()` does `VIEW3D_MT_object.remove(ui.menu_func)`, `del bpy.types.Scene.my_tool`, then `bpy.utils.unregister_class(c)` over `reversed(classes)`.
5. **Make teardown tolerant of partial registration.** If registration can fail before all hooks exist, or disable can be called twice, guard removals with `hasattr`/membership checks so `unregister()` does not raise on a missing menu entry or property.
6. **Verify state.** `check_addon --exercise` imports the packaged add-on in a disposable background process, runs `register()` / `unregister()` twice, and compares a snapshot of `dir(bpy.types)` type names, RNA properties of `Scene`, `Object`, `Mesh`, `Material`, `World`, `WindowManager`, `Armature`, `Bone`, and `bpy.app.handlers` list entries. Any difference fails the check with `added` / `removed` (up to 30 entries each) and `registration state changed after cycle N`.

## Validate and Package with check_addon

| Script | Runs in | Purpose |
|---|---|---|
| `../scripts/check_addon.py` | Background Blender only | Build an extension into a temp directory, check the archive and compile packaged Python, optionally exercise registration |
| `../scripts/run_in_blender.py` | Host Python 3.9+ (no `bpy`) | Discover Blender, launch `--tool check_addon`, forward JSON, map exit codes |
| `../assets/addon_template/` | n/a | The four-file scaffold copied above |

Because the checker requires `bpy.app.background`, call it from a terminal with the headless runner (from `references/` the launcher path is `../scripts/run_in_blender.py`; `<skill-dir>` is the installed skill root containing `SKILL.md`):

```bash
python <skill-dir>/scripts/run_in_blender.py --tool check_addon -- --help
python <skill-dir>/scripts/run_in_blender.py --tool check_addon --require-pass -- --source-dir ./my_tool
python <skill-dir>/scripts/run_in_blender.py --tool check_addon --require-pass -- --source-dir ./my_tool --exercise
```

Direct background equivalent (use the full Blender executable path on Windows when `blender` is not on PATH; the runner auto-finds Blender via `$BLENDER_EXE`, `PATH`, and standard install dirs, and `--which` prints its choice):

```bash
<blender> -b --factory-startup --python-exit-code 1 -P <skill-dir>/scripts/check_addon.py -- --source-dir ./my_tool
```

Options from `--help`:

| Option | Required | Behavior |
|---|---|---|
| `--source-dir` | Yes | Directory containing `blender_manifest.toml`; resolved with `bpy.path.abspath`, must exist; manifest `type` must be `"add-on"` |
| `--exercise` | No | Also extract the built archive to a temp folder, import the packaged `__init__.py` with current user permissions, and run two register/unregister cycles. Use only for code you have reviewed |

Workflow:

1. **Static check.** Run without `--exercise`. The checker reads the manifest with `tomllib`, runs `bpy.app.binary_path --factory-startup --command extension build --source-dir <source> --output-dir <tmp>`, requires exactly one `.zip`, checks the archive root contains `__init__.py` and `blender_manifest.toml`, and compiles every `.py` member. It never installs the extension or writes preferences.
2. **Read the JSON result.** `ok` means the check executed; `pass` means it passed; `stage` shows how far it got (`manifest` → `build` → `archive` → `registration` → `complete`).

   | Key | Meaning |
   |---|---|
   | `ok`, `pass` | Execution status vs acceptance status; validation failures return `ok: true`, `pass: false` |
   | `source`, `blender`, `id`, `version`, `permissions` | Resolved source path, Blender version, manifest id/version, sorted permission names (`[]` when none) |
   | `stage`, `cycles` | Last stage reached; `cycles` is `0` without `--exercise`, otherwise the last completed register/unregister cycle (`0` if registration or teardown raised before completing one; `2` after both succeed) |
   | `files`, `scripts`, `bytes` | Archive member count, `.py` member count, zip byte size |
   | `error`, `log_tail` | Error message on failure; `log_tail` holds the last 12 lines of extension-build output when the build fails |
   | `added`, `removed` | Sorted registration-state differences (up to 30 each) when `--exercise` detects a leak |

   Untouched template copy on Blender 5.3 (verified):

   ```json
   {"ok":true,"pass":true,"source":".../my_tool","stage":"complete","blender":"5.3.0","cycles":0,"id":"my_tool","version":"1.0.0","permissions":[],"files":4,"scripts":3,"bytes":2626}
   ```

   `--exercise` returns the same payload with `"cycles":2`. Always pass `--require-pass` to the runner: a missing manifest returns an abbreviated `{"ok":true,"pass":false,"stage":"manifest",...,"error":"FileNotFoundError: ...blender_manifest.toml"}` and, without `--require-pass`, exits 0 because `ok` is still true. With `--require-pass` the runner exits 3 only for a completed `ok: true` result whose final payload lacks `pass: true`; an `ok: false` payload (such as a missing `--source-dir` or extension directory) or a nonzero Blender exit returns 1 first.

3. **Triage failures by stage.**

   | Stage / field | Likely cause | Fix |
   |---|---|---|
   | `ok: false` with no stage | Required `--source-dir` flag missing or invalid argument reported by the CLI parser (with `usage`), or a nonexistent extension directory raised before the result dict (no `usage`) | Pass an existing `--source-dir <dir>`; read the JSON `error` (and `usage` for parser errors) |
   | `manifest` + `error` | `blender_manifest.toml` missing inside an existing directory, TOML error, or `type != "add-on"` | Fix the manifest fields or the directory path and rerun |
   | `build` + `log_tail` | Blender's `extension build` rejected the package | Read the log tail; validate the manifest manually with `extension validate` |
   | `archive` + `error` | Archive lacks `__init__.py` / `blender_manifest.toml`, or packaged `.py` fails to compile | Fix the source layout or syntax and rebuild |
   | `registration` + `added`/`removed` | `register()`/`unregister()` leaked a type, RNA property, or handler | Correct teardown order and guards; rerun `--exercise` |
   | `error` mentions already imported | Package id is already in `sys.modules` in that process | Run in a fresh background process and keep the package id unique |

4. **Exercise registration safely.** `--exercise` imports the packaged module with your user permissions in a disposable background process. Review the code before using it. It catches leaked classes/types, common RNA properties, and application handlers, but a headless package import cannot verify menu or keymap cleanup, installed dependencies, drawing, modal interaction, or preferences persistence. Test those manually in the intended editor (next section).
5. **Build a delivery archive only when requested.** Create the destination directory first — `extension build --output-dir` fails with `FATAL_ERROR: Error creating archive ... No such file or directory` if the folder does not exist (verified). Then validate metadata and build:

   ```bash
   mkdir -p dist
   <blender> --factory-startup --command extension validate ./my_tool
   <blender> --factory-startup --command extension build --source-dir ./my_tool --output-dir ./dist
   ```

   `extension validate` checks manifest metadata (it does not compile Python), so keep `check_addon` in the loop. The build writes `dist/<id>-<version>.zip` (template: `my_tool-1.0.0.zip`). Installing into a user profile is a separate action.
6. **Report.** State the Blender build used, archive path, tested operators, and remaining UI checks. Never claim GUI behavior from a headless check alone.

## Enable and Test Inside Blender and MCP

1. **Preflight first.** If the `blender` tools are not known to be connected, complete [setup-guide.md](./setup-guide.md). Never reload the MCP extension mid-session unless you accept that the bridge restarts and the live connection drops.
2. **Install and enable.** In the running Blender GUI, use Preferences → Add-ons to install from the built `.zip` (or enable a source install), then enable the add-on. From a terminal you can install into the user repository:

   ```bash
   <blender> --command extension install-file -r user_default -e ./dist/my_tool-1.0.0.zip
   ```

   `-r`/`--repo` is required and `-e`/`--enable` enables after install (verified from Blender 5.3 `--command extension install-file --help`). Installing writes the user profile; do it only for testing or requested delivery. If a CLI-installed package does not appear in an already-running GUI, restart Blender before enabling.

3. **Confirm registration through the live MCP.** Run this inside the `execute` tool (assign `result`, no `return`; wrap Python in `String.raw` so backslashes survive):

   ```js
   const code = String.raw`
   import bpy
   result = {
       "enabled": [a.module for a in bpy.context.preferences.addons if a.module.split(".")[-1] == "my_tool"],
       "operator": "offset_selected" in [n for n in dir(bpy.ops.my_tool) if not n.startswith("_")],
       "panel": hasattr(bpy.types, "MYTOOL_PT_main"),
       "scene_prop": "my_tool" in bpy.types.Scene.bl_rna.properties,
   }
   `;
   return await tools.blender.execute_blender_code({ code });
   ```

   After enabling, `enabled` contains an entry ending in `my_tool` (for example `bl_ext.user_default.my_tool`), and `operator`, `panel`, and `scene_prop` are true. After disabling, all three registration checks are false. These predicates were verified against template register/unregister on Blender 5.3; note that registered operator, PropertyGroup, and AddonPreferences classes are not reliably exposed as `hasattr(bpy.types, ...)`, so check `dir(bpy.ops.my_tool)`, the panel class, and `Scene.bl_rna.properties` instead.

4. **Exercise operator behavior in a disposable scene or saved copy.** Do not mutate the user's live scene for testing. Switch to Object Mode first, then run a probe that cleans up after itself (`MYTOOL_probe` is a temporary Empty):

   ```js
   const code = String.raw`
   import bpy
   if bpy.context.mode != "OBJECT":
       result = {"ok": False, "error": f"switch to Object Mode first (current: {bpy.context.mode})"}
   else:
       probe = bpy.data.objects.new("MYTOOL_probe", None)
       bpy.context.scene.collection.objects.link(probe)
       try:
           bpy.context.view_layer.update()
           for ob in bpy.context.view_layer.objects:
               ob.select_set(False)
           probe.select_set(True)
           bpy.context.view_layer.objects.active = probe
           start = tuple(probe.location)
           status = sorted(bpy.ops.my_tool.offset_selected(distance=0.25, axis="X"))
           delta = tuple(round(e - s, 4) for s, e in zip(start, probe.location))
           result = {"ok": True, "status": status, "delta": delta}
       finally:
           bpy.data.objects.remove(probe, do_unlink=True)
   `;
   return await tools.blender.execute_blender_code({ code });
   ```

   For the template operator, a valid call returns `status: ["FINISHED"]` and `delta: [0.25, 0.0, 0.0]` (verified on the template in Blender 5.3). Calling the operator when `poll()` fails (for example no editable selection) raises `RuntimeError: Operator ... poll() failed, context is incorrect`; when `poll()` passes but every target location axis is locked, `execute()` reports a WARNING and returns `{"CANCELLED"}` without moving anything (verified with `lock_location[0] = True`). Pass operator properties explicitly in scripted tests; `invoke()` is the UI path that seeds them from the panel's scene settings.

5. **Complete the manual checklist in the intended editor.**
   - One valid operation changes the expected data; one rejected operation (wrong mode, nothing selected, locked axis) leaves data unchanged and reports the reason.
   - One Undo reverts the whole operation; Redo and the operator panel (`REGISTER`) work; `UNDO` is set where reversible.
   - `invoke()` dialog/seed values behave as designed; cancelling performs no mutation.
   - Modal timers/draw handles stop on finish, cancel, and error.
   - Disabling removes the menu entry, panel, scene property, handlers, and timers; re-enabling works; repeated disable/enable cycles do not raise.
   - Preferences persist across restart; bundled wheels import on each target platform.
   - Re-run `check_addon --require-pass -- --source-dir ./my_tool --exercise` after any registration or teardown edit.

6. **After editing source.** Re-enable the add-on or restart Blender so fresh Python modules load; stale module state can mask edits. If the add-on you reload is the MCP extension itself, the bridge restarts and the MCP connection drops until the [setup-guide.md](./setup-guide.md) preflight and bridge server are restored — save work before doing that.

## Common Pitfalls

- **Calling `check_addon` from `execute_blender_code` fails** — the checker requires a background Blender process (`bpy.app.background` is false in the live GUI) → run it from a terminal via `run_in_blender.py --tool check_addon ...` or `blender -b --factory-startup -P check_addon.py -- --source-dir ...`; never import it into the MCP session.
- **`check_addon` exits 0 even though the build failed** — `ok` reports execution and validation failures return `ok: true`, `pass: false` (for example `stage: "manifest"` with `FileNotFoundError`) → always add the runner flag `--require-pass` so a non-passing result exits 3.
- **`--exercise` imports untrusted code or fails with "is already imported"** — exercise imports the packaged module with current user permissions in a disposable background process and rejects package ids already in `sys.modules` → run it only on reviewed code, in a fresh process, with a unique package id.
- **`--exercise` passes but menus, keymaps, drawing, modals, or preferences are broken** — the snapshot only compares `dir(bpy.types)` types, common RNA properties, and `bpy.app.handlers` lists; it cannot exercise UI or installed dependencies → manually test menu/keymap cleanup, drawing, modal cancel/error paths, preferences persistence, and bundled wheels in the intended editor.
- **`register()` raises "Scene.my_tool is already registered"** — a previous registration leaked the pointer property or another add-on uses the same name → unregister cleanly or restart Blender, choose a unique property name, and keep the collision check plus rollback in place.
- **Registering classes works but the operator/panel is missing after reload** — classes were registered in the wrong order, a class was left out of `classes`, or an old module remained loaded → register PropertyGroups first, include every class once, and disable/enable or restart Blender after source edits.
- **Operator works from the panel but not from scripted/MCP tests** — `invoke()` seeds values only on the UI path; `bpy.ops.<id>(...)` with no kwargs uses operator property defaults, and `poll()` failure raises `RuntimeError` instead of returning `{"CANCELLED"}` → keep logic in `execute()`, pass explicit properties in tests, satisfy `poll()` (Object Mode, editable selection) first, and return `{"CANCELLED"}` for invalid input before mutating data.
- **Selecting a parent and child moves the child twice** — the template edits each editable object's parent-space location independently → filter to intended root objects or document/implement the coordinate contract explicitly.
- **Locked or linked objects are skipped silently or fail** — `ob.is_editable` is false for linked data and locked channels are excluded by the template's filter → check `ob.is_editable` and locks up front, report skipped targets, and test with linked and locked objects.
- **Undo reverts the wrong scope or the operator is not redoable** — `bl_options` lacks `REGISTER`/`UNDO`, or data is mutated outside `execute()` (for example in draw callbacks or `invoke()`) → perform all edits in `execute()` with `{"REGISTER", "UNDO"}` and verify one Undo reverts the whole change.
- **Preferences are `None` or verbose toggles do nothing** — preferences were looked up or declared with a hard-coded module name; extension packages load under a repo-prefixed module path → set `AddonPreferences.bl_idname = __package__` and read `context.preferences.addons.get(__package__)` with a `None` guard.
- **Disable raises `KeyError`/`RuntimeError` or leaks handlers and timers** — `unregister()` blindly removes menu entries/properties and unregisters classes after partial registration or repeated disable, or never removes custom handlers/timers/keymaps → remove callbacks/hooks/timers/keymaps and RNA properties before dependent classes, unregister classes in reverse with guards, and extend rollback for anything added after the template's menu hook.
- **`extension build` fails with `FATAL_ERROR: Error creating archive ... No such file or directory`** — `--output-dir` does not exist; `extension build` does not create it → `mkdir -p dist` first, then validate/build; expect `dist/<id>-<version>.zip`.
- **Archive contains caches, tests, VCS files, or old zips** — `[build] paths_exclude_pattern` was weakened or removed → keep `__pycache__/`, `/.git/`, `/tests/`, and `*.zip` excluded and inspect `files` in the `check_addon` result.
- **Add-on works locally but fails on the declared minimum Blender version** — the add-on uses newer APIs while `blender_version_min` was set too low → set `blender_version_min` to the lowest version actually supported (`"5.3.0"` for 5.3-only APIs such as `UILayout.label_multiline`) and test on that version.
- **Enabling runs scene edits, writes files, or network calls** — side effects placed at import/register time instead of inside operators → keep registration declarative, declare `[permissions]` with reasons, respect `bpy.app.online_access`, and bundle compatible wheels for each target platform.
- **`blender` is not recognized as a command** — Blender is not on PATH on many Windows installs → use the full executable path for `extension validate/build/install-file`, or let `run_in_blender.py` resolve `$BLENDER_EXE`/standard install locations (`run_in_blender.py --which`).
- **Live MCP connection drops while testing add-on changes** — the edited add-on is the MCP extension itself, so reloading/restarting it restarts the bridge → avoid reloading it mid-session; if the connection drops, restore the bridge server and rerun the [setup-guide.md](./setup-guide.md) preflight.
