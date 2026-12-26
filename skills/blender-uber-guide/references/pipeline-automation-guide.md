# Pipeline Automation Reference Guide

Scope: run repeatable headless Blender 5.3+ jobs over folders or file lists with `batch_process.py` — inventory (`report`), convert formats, or run a tool script per file — and read its per-file JSON records, summary, sharding, and exit codes. Use the live MCP for the open scene; use this background pipeline for batches.

Pairs with [core-workflow-guide.md](./core-workflow-guide.md) for live MCP execution, scene safety, and script contracts. Engine-specific export presets and delivery verification live in [export-optimization-guide.md](./export-optimization-guide.md); mesh/asset checks live in [asset-qa-guide.md](./asset-qa-guide.md). If the MCP connection is unknown, start with [setup-guide.md](./setup-guide.md).

## Contents

- [Choose the Execution Path](#choose-the-execution-path)
- [Scripts and Invocation](#scripts-and-invocation)
- [Inputs, Outputs, and Conflicts](#inputs-outputs-and-conflicts)
- [Operations: report, convert, script](#operations-report-convert-script)
- [Per-File Records, Summary, and Exit Codes](#per-file-records-summary-and-exit-codes)
- [Batch Run Checklist](#batch-run-checklist)
- [Parallel Shards](#parallel-shards)
- [Reproduce and Verify a Failure](#reproduce-and-verify-a-failure)
- [Common Pitfalls](#common-pitfalls)

## Choose the Execution Path

| Task | Path | Why |
|---|---|---|
| Inspect or edit the open scene with unsaved edits; visual checks; single loaded asset | Live MCP (`execute_blender_code`, summary/screenshot tools) | Sees the live GUI session; see [core-workflow-guide.md](./core-workflow-guide.md) |
| Inventory, convert, or run a tool script over a folder or list of files | `../scripts/batch_process.py` launched through `run_in_blender.py` | Runs in a separate background process and replaces the open file per input |
| Record Blender build/version evidence alongside a job | `../scripts/env_report.py` | Read-only JSON: Blender build, engines, GPU, add-ons, units, scene stats |
| Verify a converted output before the full batch | `../scripts/check_export.py` (or `export_asset` presets) | Re-imports and compares geometry/UVs/skin/motion; see [export-optimization-guide.md](./export-optimization-guide.md) |
| Geometry/material QA inside a batch | `--op script --script ../scripts/qa_check.py` | Per-file JSON with `pass` feeds `rejected` (exit 3 with `--require-pass`); see [asset-qa-guide.md](./asset-qa-guide.md) |

Never run `batch_process` inside the live Blender GUI or MCP session. It is background-only, replaces the open file per input, and raises `RuntimeError: batch_process replaces the open file. Run in a separate background Blender.` when `bpy.app.background` is false. Do not reset a user's live scene to get a clean context.

## Scripts and Invocation

| Script | Runs in | Purpose |
|---|---|---|
| `../scripts/batch_process.py` | Background Blender only | Folder/list batch: `report`, `convert`, `script`; per-file JSON records and summary; sharding |
| `../scripts/run_in_blender.py` | Host Python 3.9+ (`bpy` not needed) | Finds Blender, launches `--tool` or script path, forwards JSON lines, maps exit codes |
| `../scripts/env_report.py` | Live MCP or background | Environment evidence (version, build, engines, GPU, add-ons, units) |
| `../scripts/qa_check.py` | Background or live MCP | Typical `--op script` target; returns `pass`, `errors`, `warnings` |
| `../scripts/check_export.py` | Background | Re-import verification of a converted/exported file |

`<skill-dir>` below is the installed skill root (the folder containing `SKILL.md`); from `references/` the launcher is `../scripts/run_in_blender.py`. Discover the tool and its exact options first:

```bash
python <skill-dir>/scripts/run_in_blender.py --list
python <skill-dir>/scripts/run_in_blender.py --which
python <skill-dir>/scripts/run_in_blender.py --tool batch_process -- --help
```

- `--list` prints the installed headless tool catalog; `--which` prints the Blender executable the runner would use.
- Host flags (`--tool`, `--require-pass`, `--blend`, `--empty`, `--user-prefs`) go before `--`; script flags go after `--`. `run_in_blender.py --help` shows runner help; `--tool batch_process -- --help` prints the script's JSON option schema.
- The runner forces `--factory-startup` unless `--user-prefs` is passed and always passes `--python-exit-code 1`. It resolves Blender as `$BLENDER_EXE` → `PATH` → standard install locations (newest version wins), including WSL2 + Windows Blender. For batch jobs omit `--blend`/`--empty`: `batch_process` opens each input itself.

MCP call form applies only to live-safe helpers. From `execute_blender_code`, read-only `env_report` works through the standard contract:

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import env_report
result = env_report.run()
```

`batch_process.py` exposes `run(**kwargs) -> dict`, but only inside a background Blender process; calling it from live MCP raises the background error. Launch it from a terminal instead:

```bash
python <skill-dir>/scripts/run_in_blender.py --tool batch_process -- --in library/ --op report
# direct background equivalent (Blender flags before the script, script flags after --):
<blender> -b --factory-startup --python-exit-code 1 -P <skill-dir>/scripts/batch_process.py -- --in library/ --op report
```

On Windows use the full Blender executable path when `blender` is not on PATH, or let the runner resolve it (set `$BLENDER_EXE` to override).

## Inputs, Outputs, and Conflicts

1. **Supported inputs:** `.blend`, `.fbx`, `.glb`, `.gltf`, `.obj`, `.stl`, `.ply`, `.abc`, `.usd`, `.usda`, `.usdc`, `.usdz` (extension matching is case-insensitive). A directory `--in` is walked recursively; a non-directory `--in` is expanded as a recursive glob. Quote globs so the tool expands them (`--in "source/**/*.fbx"`). Other file extensions are ignored silently; zero matches raises `ValueError: no supported input files matched --in`. `--in` accepts one or more paths (`nargs="+"`).
2. **One input, one load.** Each file replaces the current scene: `.blend` via `wm.open_mainfile(filepath, load_ui=False)`; interchange files via `wm.read_factory_settings(use_empty=True)` followed by the importer (`bx.import_asset`). A failed load raises `RuntimeError: could not load <path>: [...]` or `could not import <path>: [...]` and marks that record failed.
3. **Unique basenames, separate output directory.** Outputs are named `<stem>.<to>` for convert, or `<stem>.blend` for `--op script --save-to`. Without `--out`, conversions write beside the inputs; without `--save-to`, script scene edits are discarded (unless the script writes files itself). Existing unrelated outputs may be replaced. Give every source a unique basename and write to a separate empty directory outside the input tree.
4. **Collision pre-flight covers the whole batch.** Before sharding, every planned output is normalized with `realpath` + `normcase` (case-insensitive on Windows) and checked against all collected inputs and all planned outputs. Rejected cases: destination equals an input (`output would overwrite an input file`) or two inputs map to one destination (`multiple inputs map to the same output path`). Examples: two folders each with `chair.fbx` converting to `out/chair.glb`, or `--op convert --to blend` on `.blend` inputs without `--out`. Affected records get `ok: false` and the error; no input is overwritten.
5. **Use absolute paths.** Resolve batch roots, scripts, shared resources, and destinations as absolute paths. Relative `--out`/`--save-to`/`--script` destinations are resolved once before any file is opened, while `//` paths inside per-file scripts resolve against the currently opened `.blend` (interchange imports start from an empty unsaved scene). For WSL targeting a Windows `blender.exe`, the runner converts known path flags (`--in`, `--out`, `--save-to`, `--script`, `--source-dir`, etc.) but does not rewrite paths embedded inside `--kwargs` JSON — pass Windows-visible paths there.
6. **Per-file script destinations are not conflict-checked.** If a script writes files itself (bakes, renders, sidecars), check those nested destinations separately.

| Operation | `--out` / `--save-to` omitted | Directory supplied | Notes |
|---|---|---|---|
| `report` | No files written | `--out` ignored; `--save-to` rejected (`--save-to only applies to --op script`) | Read-only inventory |
| `convert` | Writes `<input_dir>/<stem>.<to>` | Writes `<out>/<stem>.<to>`; output dir is created on demand when the shard has a non-conflicting convert input | `--save-to` is rejected for convert; `--out` ignored by other ops |
| `script` | Scene edits discarded unless the script writes files itself | `--save-to` writes `<save_to>/<stem>.blend` as a copy when the record is `ok`, including `pass: false` rejected checks | `--save-to` with a non-script op raises `--save-to only applies to --op script` |

Options (verified from `batch_process -- --help`):

| Option | Default | Meaning |
|---|---|---|
| `--in` | required, `nargs="+"` | Folder, glob, or list of inputs (`dest: inp`) |
| `--op` | `report` | `report`, `convert`, or `script`; other values raise `unknown batch operation` |
| `--to` | `glb` | Convert target: `glb`, `fbx`, `obj`, `stl`, `usd`, `usdz`, `blend` |
| `--out` | `""` | Convert output directory (write beside input when empty) |
| `--script` | none | Module path for `--op script`; required for that op (`--op script needs --script`) |
| `--kwargs` | none | JSON object string passed to the script's `run(**kwargs)` |
| `--save-to` | none | `.blend` copy output directory for `--op script` |
| `--shard` | none | `i/n` slice for parallel processes (`0 <= i < n`) |
| `--set` | none | One or more `key=value` exporter kwargs for `--op convert` |

## Operations: report, convert, script

### report

```bash
python <skill-dir>/scripts/run_in_blender.py --tool batch_process -- --in library/ --op report
```

The inventory inspects the active scene of each file: `objects` (counts by object type), `tris` (evaluated triangles summed over mesh objects, with modifiers), `materials` (distinct materials in mesh slots), `images` (all `bpy.data.images` datablocks, including internal ones), `missing_images` (up to 10 unpacked `FILE` images whose resolved path does not exist), and `actions` (`len(bpy.data.actions)`). `missing_images` does not audit packed images or linked libraries; run full QA from [asset-qa-guide.md](./asset-qa-guide.md) for texture problems.

Verified report record and summary for a cube `.blend`:

```json
{"file":".../src/Crate.blend","objects":{"MESH":2,"LIGHT":1,"CAMERA":1},"tris":24,"materials":1,"images":2,"missing_images":[],"actions":0,"ok":true,"sec":0.01}
{"ok":true,"op":"report","files":1,"failed":[],"sec":0.0,"results":"streamed"}
```

Compare the summary `files` count with the requested scope, then open representative files (including one difficult asset with external textures, linked data, or a rig) to investigate unusual values.

### convert

```bash
python <skill-dir>/scripts/run_in_blender.py --tool batch_process -- --in "source/**/*.fbx" --op convert --to glb --out converted/
python <skill-dir>/scripts/run_in_blender.py --tool batch_process -- --in "source/*.blend" --op convert --to glb --out converted/ --set export_apply=true export_yup=false
```

| `--to` | Exporter call | Notes |
|---|---|---|
| `glb` | `bpy.ops.export_scene.gltf(filepath=..., export_format="GLB", **kw)` | GLB container only |
| `fbx` | `bpy.ops.export_scene.fbx(filepath=..., **kw)` | Passes `add_leaf_bones=False` unless overridden with `--set add_leaf_bones=true` |
| `obj` | `bpy.ops.wm.obj_export(filepath=..., **kw)` | |
| `stl` | `bpy.ops.wm.stl_export(filepath=..., **kw)` | |
| `usd`, `usdz` | `bpy.ops.wm.usd_export(filepath=..., **kw)` | Output extension is `.usd` or `.usdz` |
| `blend` | `bpy.ops.wm.save_as_mainfile(filepath=..., copy=True)` | Cannot target an input `.blend` path (collision pre-flight) |

- `--set key=value` values are coerced: integers first, then floats, then case-insensitive `true`/`false` to booleans, everything else stays a string. Each token is split on the first `=`; a token without `=` raises an error. `--set` applies to `--op convert` only.
- A conversion succeeds only when the exporter returns `{"FINISHED"}` and the destination exists and is non-empty; otherwise the record fails with `RuntimeError: export failed: <dst> ([...])`.
- For engine presets (Unity, Unreal, Godot, web, Roblox), naming conventions, and import verification use [export-optimization-guide.md](./export-optimization-guide.md). Open at least one converted result with `check_export` before processing the full library.

### script

```bash
python <skill-dir>/scripts/run_in_blender.py --tool batch_process --require-pass -- --in "source/*.blend" --op script --script <skill-dir>/scripts/qa_check.py --kwargs '{"profile":"game"}' --save-to out/blend
```

- `--script` must point to a trusted module exposing `run(**kwargs) -> dict`. It is loaded from its path (its directory is added to `sys.path`, module name `batch_target`) and called once per input. Query its options with `python <skill-dir>/scripts/run_in_blender.py --tool qa_check -- --help` and pass the `dest` keys in the `--kwargs` JSON object. Invalid JSON or a non-object raises an error.
- Scope deterministically: tools such as `qa_check` default their object scope to selected objects, else visible objects, so a file's saved selection can change results. Pass `objects` explicitly when needed, for example `--kwargs '{"objects":["Crate"],"profile":"game"}'`.
- `--save-to` saves `<stem>.blend` with `bpy.ops.wm.save_as_mainfile(filepath=dst, copy=True)` only when the record is `ok`; without it edits vanish. A script may still write its own files.
- Result semantics:

  | Script return | Record | Summary effect |
  |---|---|---|
  | dict with `"ok"` absent or true, no `"pass"` | `ok: true`, `result: {...}` | Counted as executed |
  | `{"ok": false, "error": "..."}` | `ok: false`, `error` = returned error or `script returned ok=false` | Added to `failed` |
  | dict containing `"pass"` | `ok` stays true unless the dict also sets `"ok": false`; `pass: false` alone does not fail execution | Counted as checked; `pass` not `true` adds file to `rejected`; working copy still saved with `--save-to` when `ok` is true |
  | exception | `ok: false`, `error: "Type: message"` | Added to `failed` |

- Allocate enough time and disk for per-file work; a rejected check (`pass: false`, record `ok: true`) with `--save-to` still leaves a `.blend` on disk that must be treated as diagnostic until fixed. Failed records (`ok: false`) are not saved.
- Minimal batch-compatible tool module (returns `ok: false` for missing scope and `pass` for acceptance; saves nothing itself):

  ```python
  import bpy


  def run(objects=None, min_objects=1):
      """Per-file script for `--op script`; returns a JSON-serialisable dict."""
      if objects is None:
          objects = [ob.name for ob in bpy.context.scene.objects if ob.type == "MESH"]
      missing = [name for name in objects if name not in bpy.data.objects]
      if missing:
          return {"ok": False, "error": f"objects not found: {missing}"}
      meshes = [bpy.data.objects[name] for name in objects if bpy.data.objects[name].type == "MESH"]
      return {"ok": True, "pass": len(meshes) >= min_objects, "mesh_objects": len(meshes),
              "names": [ob.name for ob in meshes]}
  ```

  Call it with `--script <absolute-path>/check_meshes.py --kwargs '{"objects":["Crate"],"min_objects":1}'`; the per-file record stores the returned dict under `result`.

## Per-File Records, Summary, and Exit Codes

`batch_process.py` CLI always streams: one JSON line per file when it finishes, then one final summary line. Through `run_in_blender.py` each `@@JSON@@` payload comes out as a plain JSON line in completion order. Direct `blender -b -P batch_process.py -- ...` prints the same lines prefixed with `@@JSON@@` plus Blender log noise. Programmatic `run(..., stream=False)` (background Python only) returns the summary with `results` as the record list; CLI summaries carry `"results": "streamed"`.

| Record key | Present when | Meaning |
|---|---|---|
| `file` | Always | Absolute input path |
| `ok` | Always | `true` unless load/export/script/conflict/save failed |
| `error` | Failure | `Type: message`; conflict, missing file, export failure, or script error |
| `sec` | Always | Per-file wall time rounded to 0.01 s |
| `objects`, `tris`, `materials`, `images`, `missing_images`, `actions` | `report` | Inventory fields described above |
| `out` | `convert` success | Absolute converted file path |
| `result` | `script` returned a dict | Dict returned by the script (absent when the file failed to load or the script raised) |
| `saved` | `script` with `--save-to` and `ok` | Absolute saved `.blend` copy path |

Summary keys: `ok` (`true` when `failed` is empty), `op`, `files` (count processed by this process/shard), `failed` (absolute paths with execution errors), `sec`, `results` (`"streamed"` for CLI, else records list). When any script result contains a `pass` key, the summary also carries `pass` (`ok` and every processed file returned a `pass` key and `rejected` is empty) and `rejected` (absolute paths whose `pass` was not `true`). There is no separate `checked` key in emitted JSON.

Verified convert output (one record line, then summary):

```json
{"file":".../src/Crate.blend","out":".../out/Crate.glb","ok":true,"sec":1.51}
{"ok":true,"op":"convert","files":1,"failed":[],"sec":1.5,"results":"streamed"}
```

Verified QA script summary where the check ran but failed (`--save-to` still wrote the diagnostic copy, and `--require-pass` turns this into exit 3):

```json
{"ok":true,"op":"script","files":1,"failed":[],"sec":0.0,"results":"streamed","pass":false,"rejected":[".../src/Crate.blend"]}
```

| Runner exit | Meaning for a batch job |
|---|---|
| `0` | All emitted records and the summary had `ok: true`; with `--require-pass`, the final summary also had `pass: true` |
| `1` | Execution failure: any record or the summary had `ok: false`, Blender failed, or no JSON was emitted. Also covers script argument errors (for example invalid `--shard` or missing `--script`), which emit `{"ok":false,"error":"ValueError: ..."}` |
| `2` | Runner-level invalid request or Blender unavailable (unknown tool, unrecognized/malformed runner host flags such as `--shard` placed before `--`, Blender not found; set `BLENDER_EXE`) |
| `3` | `--require-pass` was given, nothing failed with `ok: false`, but the final summary did not have `pass: true` — a check returned `pass: false` / non-empty `rejected`, or the summary has no `pass` key at all (for example `--require-pass` on `report`/`convert`) |

Direct `blender -b -P batch_process.py` exits `0` on success, `1` when the script reports `ok: false` (including any failed file in the summary), and `2` on CLI argument errors. A missing summary or any nonzero process status means the job needs review.

| Observation | Interpretation | Action |
|---|---|---|
| `ok: true` records, `failed: []`, exit 0 | Job ran; check `pass`/`rejected` if present | Inspect counts and outputs; `pass: false` still needs review |
| Record `ok: false`, non-empty `failed`, exit 1 | Execution error (load, export, conflict, script exception) | Read `error`, reproduce that one file (below) |
| Non-empty `rejected`, exit 3 with `--require-pass` | Checks ran and at least one did not return `pass: true` | Inspect `result.errors`; saved copies are diagnostic only |
| Exit 1 with no summary line | Blender/script crashed or emitted no JSON | Read the runner's trailing JSON (`error`, or `returncode` with `log_tail`) |
| Exit 2 | Runner could not start or arguments invalid | Fix invocation; check `--which` and `BLENDER_EXE` |

## Batch Run Checklist

1. **Pick the op and scope.** `report` for inventory, `convert` for format delivery, `script` for audits/edits. Run a small representative subset first, including one difficult asset with external textures, linked data, or a rig.
2. **Freeze inputs and destinations.** Confirm extensions and expected counts, use absolute paths, give every source a unique basename, and choose a separate empty output directory outside the input tree. Quote globs so `batch_process` expands them.
3. **Record environment evidence.** Run `env_report` with the same runner/Blender and keep its JSON next to the job log; record the exact command lines and options.
4. **Run the subset.** Start with `report`, validate one `convert`/`script` result, and use `--require-pass` whenever a script returns `pass`. Read every JSON record and the summary; treat `failed` as execution errors and `rejected` as failed checks whose saved copies are diagnostic.
5. **Verify a sample before scaling.** Run `check_export` on at least one converted file ([export-optimization-guide.md](./export-optimization-guide.md)) and inspect QA output ([asset-qa-guide.md](./asset-qa-guide.md)). Fix the cause and rerun only failed paths first.
6. **Run the full library (optionally sharded).** Compare the union of completed input paths and output files with the frozen inventory, check each shard's exit code, and store the per-file records, summary, `env_report` JSON, and exit codes as job evidence. Report only checks actually executed; a missing summary or nonzero status means review, not success.

## Parallel Shards

```bash
python <skill-dir>/scripts/run_in_blender.py --tool batch_process -- --in library/ --op convert --to glb --out converted/ --shard 0/2
python <skill-dir>/scripts/run_in_blender.py --tool batch_process -- --in library/ --op convert --to glb --out converted/ --shard 1/2
```

1. Give every worker the same frozen input list, options, and distinct `--shard i/n` (`0 <= i < n`; invalid syntax raises `--shard must be i/n with 0 <= i < n`). Inputs are sorted unique absolute paths and sliced `files[i::n]`.
2. Collision pre-flight runs over the whole batch before slicing, so two workers cannot claim the same output path or overwrite an input even when their shards differ. Conflicting inputs still fail in whichever shard contains them.
3. Start with two workers and watch RAM, VRAM, and disk. Each worker still processes its slice sequentially inside one Blender process; when inputs need persistent handlers, expensive caches, or different dependencies, isolate each input in its own Blender process instead.
4. Each shard summary reports only its own slice (`files` = shard size), and each process has its own exit code. Compare the union of completed paths (`file` / `out` / `saved`) with the input inventory, then retry failed paths separately after fixing the cause.

## Reproduce and Verify a Failure

1. **Record environment evidence.** Run `env_report` with the same runner/Blender (or in live MCP with the import contract above) and store the JSON beside the job log:

   ```bash
   python <skill-dir>/scripts/run_in_blender.py --empty --tool env_report
   ```

   Verified fields include `blender`, `build`, `python`, `engines`, `engine`, `gpu`, `addons_enabled`, `units`, and `color`. Reproduce the failure under the same `BLENDER_EXE`, OCIO configuration, and device.

2. **Run just the failing input.** Place Blender flags before the script and tool flags after `--`:

   ```bash
   <blender> -b --factory-startup sample.blend --python-exit-code 1 -P <skill-dir>/scripts/qa_check.py -- --profile game
   ```

   Or through the runner (add `--require-pass` to turn a completed `pass: false` into exit 3):

   ```bash
   python <skill-dir>/scripts/run_in_blender.py --blend sample.blend --tool qa_check --require-pass -- --profile game
   ```

3. **Respect datablock and save rules in custom per-file code.**
   - Discard all datablock references after a file change; the next input replaces the scene.
   - Resolve linked files with `bpy.path.abspath(path, library=id.library)`.
   - Use `bpy.data.libraries.write` for selected datablocks or `bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)` for checkpoints.
   - Verify a saved file in a fresh process, never only in the process that wrote it.
   - Isolate inputs with persistent handlers, expensive caches, or different dependencies in their own Blender processes.

4. **Hand off to delivery checks.** Open a converted sample with `check_export` before converting the whole library ([export-optimization-guide.md](./export-optimization-guide.md)); for geometry or material failures, use the QA workflow in [asset-qa-guide.md](./asset-qa-guide.md). Report the tool, options, Blender build, file counts, failed/rejected lists, and exit codes actually observed.

## Common Pitfalls

- **`batch_process` raises "replaces the open file" inside MCP** — `--op script`/`convert`/`report` is background-only and `bpy.app.background` is false in the live GUI → launch it via `run_in_blender.py --tool batch_process -- ...` or `blender -b -P batch_process.py -- ...` in a separate background process; never import it into `execute_blender_code`.
- **A file fails with `output would overwrite an input file`** — the planned output resolves to a collected input, for example `--op convert --to blend` on a `.blend` without `--out` → pass an `--out` directory outside the input tree (or skip that conversion); input files are protected by the pre-flight check.
- **Two inputs fail with `multiple inputs map to the same output path`** — duplicate basenames across folders map to one `<stem>.<to>` destination → rename sources to unique basenames or split jobs/rename outputs in a custom script; the whole batch is checked before sharding.
- **An existing unrelated output is silently overwritten** — only collisions with collected inputs and planned outputs are rejected; files already in `--out` are not → write to a fresh empty output directory outside the input tree and treat it as disposable.
- **Outputs are missing or land beside the source files** — `--out` was omitted (convert writes beside inputs) or `--save-to` was omitted (script saves and scene edits disappear) → always pass `--out` for convert and `--save-to` for script when outputs are wanted; pass a directory outside the input tree.
- **`--save-to` or `--script` errors** — `--save-to` is valid only with `--op script` (`--save-to only applies to --op script`), and `--op script` requires `--script` (`--op script needs --script`) → fix the option combination; use `--op convert --to blend` with `--out` for plain `.blend` copies.
- **A script rejects a file but a `.blend` copy still lands in `--save-to`** — `pass: false` keeps the record `ok: true`, so the copy is saved; it is diagnostic material only → inspect `result.errors` and do not ship rejected copies; rerun with `--require-pass` to make the job exit 3.
- **Exit 0 is mistaken for passing QA** — without `--require-pass`, a completed check with `pass: false` returns exit 0; with `--require-pass` it returns exit 3 → add `--require-pass` on QA batches and check summary `pass`/`rejected` even on exit 0.
- **`failed` and `rejected` are confused** — `failed` lists execution errors (records with `ok: false`); `rejected` lists completed checks whose result had a `pass` key that was not `true` → fix execution errors first, then inspect per-file `result` for rejections.
- **Runner exit 1 on a rejected batch instead of exit 3** — exit 1 wins whenever any record/summary has `ok: false`; exit 3 only applies when execution succeeded but the final summary lacks `pass: true` → read the JSON lines to see whether a record failed or a check was rejected.
- **`--kwargs` breaks or a Windows path inside it is not found** — the value must be one JSON object string (`--kwargs '{"profile":"game"}'`, single-quoted in PowerShell) and invalid JSON or a non-object raises; WSL path conversion does not touch paths inside JSON → quote JSON as a single argument and use Windows-visible absolute paths inside it (for example `D:/proj/tex.png`).
- **`--set` exports with the wrong type or errors** — tokens split on the first `=` (a token without `=` errors), numeric-looking strings become int/float, `true`/`false` become booleans, and `--set` only affects `--op convert` → pass matching exporter kwargs and check the installed operator; for engine presets use [export-optimization-guide.md](./export-optimization-guide.md) instead of raw exporter kwargs.
- **A tool returns stale results across files** — files are processed sequentially in one Blender process; saved selections, handlers, caches, or module state can leak from one input to the next → pass explicit `objects` in `--kwargs` and isolate inputs with persistent handlers, expensive caches, or different dependencies in separate Blender processes.
- **Per-file scripts see the wrong selection scope** — `bx.objects` defaults to selected objects of the requested types, else visible objects, and saved `.blend` selections differ per file → pass `objects` explicitly in `--kwargs` (`{"objects":["Chair"]}`); a missing name raises `KeyError` and fails that file.
- **Relative paths misbehave after the first file** — `--out`/`--save-to`/`--script` resolve once before opening files, while `//` inside a per-file script resolves against the currently opened `.blend` and interchange imports start in an empty unsaved scene → use absolute paths for batch roots, scripts, resources, and JSON-embedded paths; check nested script destinations separately.
- **A folder job reports `no supported input files matched --in`** — the path/glob matched only unsupported extensions (or nothing) because only `.blend .fbx .glb .gltf .obj .stl .ply .abc .usd .usda .usdc .usdz` are collected → check extensions and quote globs (`--in "source/**/*.fbx"`); folders are walked recursively, globs need quoting so the tool expands them.
- **One shard covers fewer files than expected or fails with `--shard must be i/n with 0 <= i < n`** — each shard processes only `files[i::n]` and reports its own slice count; zero-based index must satisfy `0 <= i < n` → give all workers the same frozen input list and distinct shards, then compare the union of completed paths with the inventory; start with two workers and watch RAM/VRAM/disk.
- **`results` is the string `"streamed"` in the CLI summary** — CLI stream mode emits per-file JSON lines and sets `results: "streamed"`; a records array only appears from programmatic `run()` with `stream=False` in background Python → parse each JSON line plus the final summary, and treat a missing summary or nonzero exit as a job needing review.
- **`missing_images` is empty but textures are missing in the engine** — the report field only flags unpacked `FILE` images with nonexistent paths (up to 10 names); packed images, linked libraries, and material-node paths are not audited → run `qa_check` via `--op script` and verify the converted file with `check_export`.
- **`blender` is not recognized or the runner counts the wrong version** — Blender is not on PATH and multiple versions exist → set `$BLENDER_EXE` or let the runner pick the newest standard install; confirm with `run_in_blender.py --which`. `--tool` discovery also requires the installed skill to include its `SKILL.md`; from a partial checkout invoke the script path positionally.
- **A single file hangs or needs different add-ons/settings** — the batch loop reuses one Blender process and `--factory-startup` by default; user preferences are disabled unless `--user-prefs` is passed → reproduce that file alone, decide explicitly whether user preferences are needed, and isolate inputs with persistent handlers, caches, or dependencies in their own Blender process.
