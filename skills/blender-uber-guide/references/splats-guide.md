# Gaussian Splats Reference Guide

Scope: identify, inspect, import, audit, filter and validate 3D Gaussian splat captures (Gaussian PLY or SPZ) using Blender 5.3+ native Gaussian splat point clouds and `splat.py`. A splat stores direction-dependent radiance, anisotropic scale and opacity, so standard mesh QA cannot establish its quality.

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract, scene inspection and saving copies. For preview renders use [rendering-guide.md](rendering-guide.md); for camera views use [cameras-guide.md](cameras-guide.md).

## Contents

- [What Counts as a Gaussian Splat](#what-counts-as-a-gaussian-splat)
- [Script Map](#script-map)
- [Inspect the Header First](#inspect-the-header-first)
- [Import the Capture](#import-the-capture)
- [Audit and Measure](#audit-and-measure)
- [Make a Filtered Copy](#make-a-filtered-copy)
- [Verify and Hand Off](#verify-and-hand-off)
- [Common Pitfalls](#common-pitfalls)

## What Counts as a Gaussian Splat

Use this guide only for trained Gaussian splat captures. Related file types need different workflows:

| Input | Identifying signs | Route |
|---|---|---|
| Gaussian splat PLY | Vertex properties include `x`, `y`, `z`, `f_dc_0..2`, `opacity`, `scale_0..2`, `rot_0..3`, optional `f_rest_*` spherical harmonics | `splat.py` header check, native import, audit, filtered copy |
| Gaussian splat SPZ | Header magic `NGSP` (optionally gzip-compressed), version, point count, SH degree | `splat.py` header check, native import (`wm.spz_import`) |
| Conventional mesh PLY | Missing `f_dc_*`, `opacity`, `scale_*` or `rot_*` | Modeling or export pipeline, not splat QA |
| LiDAR point cloud | Positions (and maybe colors/normals) only; no anisotropic scale, rotation or radiance fields | Point-cloud or mesh reconstruction workflow |
| Terrain splat map | A 2D texture, not a point cloud | Materials or environment workflow |

- A PLY missing `f_dc_*`, `opacity`, `scale_*` or `rot_*` may be a conventional mesh, a plain cloud or a packed splat variant. Identify the source encoder before converting; never relabel an ordinary cloud as splats.
- Native Gaussian splats require **Blender 5.3+**. The object is a `POINTCLOUD` whose data type is `GAUSSIAN_SPLAT`, with these attributes on the `POINT` domain:

| Attribute | Type | Meaning |
|---|---|---|
| `position` | `FLOAT_VECTOR` | Local-space splat center |
| `scale` | `FLOAT_VECTOR` | Per-axis local Gaussian scale (must be positive) |
| `rotation` | `QUATERNION` | Local orientation (must be non-zero; unit norm expected) |
| `radiance:base` | `FLOAT4` | RGB color plus opacity (alpha in `[0, 1]`) |
| `radiance:sh_*` | `FLOAT_VECTOR` | Optional spherical-harmonic coefficients (0..N attributes) |

If the importer rejects a file, supply a supported SPZ encoding or a standard Gaussian PLY instead of inventing attributes.

## Script Map

| Script | Purpose | Runner catalog |
|---|---|---|
| `../scripts/splat.py` | Inspect a PLY/SPZ header, import native splats, audit validity, preview filters and create a hidden filtered copy | Yes (`--tool splat`) |

No `../scripts/analysis/` helper is needed for splat inspection.

**MCP pattern (inside `execute_blender_code`):**

```python
import bpy, sys
sys.path.insert(0, r"<skill-dir>/scripts")
import splat

# Header check only — decodes no payload
result = splat.run(file=r"C:\captures\scan.spz", header_only=True, max_points=3000000)
```

To import in a live session, save explicitly — `splat.run()` has no `save` parameter (the CLI's `--save` is consumed by the runner wrapper):

```python
import bpy, sys
sys.path.insert(0, r"<skill-dir>/scripts")
import splat
result = splat.run(file=r"C:\captures\scan.spz", max_points=3000000)
bpy.ops.wm.save_as_mainfile(filepath=r"C:\work\scan.blend", copy=True)
```

**Headless pattern (from a shell):**

```bash
python ../scripts/run_in_blender.py --empty --tool splat -- --file scan.spz --max-points 3000000 --save scan.blend
```

`--require-pass` makes the runner exit 3 unless the last result has `pass: true`. For large captures use the headless runner and pass `--file` once; `--empty` starts without the factory cube, camera or light.

| Flag / `run()` keyword | Default | Behavior |
|---|---|---|
| `--file` / `file` | `None` | `.ply` or `.spz` capture to inspect or import; pass `file` or `object`, never both |
| `--object` / `object` | `None` | Name of an existing native Gaussian splat point-cloud object to audit or filter |
| `--header-only` / `header_only` | `False` | Read header metadata only; requires `file` and rejects filter/copy options |
| `--max-points` / `max_points` | `None` | Point budget: header `pass` requires `points <= max_points`; import or audit raises above it |
| `--min-opacity` / `min_opacity` | `0.0` | Keep points whose `radiance:base` alpha is `>=` the value; must be in `[0, 1]` |
| `--max-scale` / `max_scale` | `None` | Keep points whose every local scale axis is `<=` the value; must be positive and finite |
| `--bounds` / `bounds` | `None` | Six floats `xmin ymin zmin xmax ymax zmax`; keep points whose local center is inside (inclusive), with min `<=` max |
| `--copy` / `copy` | `None` | Create an independent hidden filtered copy with this new object name |
| `--save` | `None` | CLI/runner only: save the resulting `.blend` after success and add `saved` to the result; not a `run()` parameter |

`run()` raises `ValueError` for invalid combinations: both or neither of `file`/`object`, `header_only` with filters, `copy` colliding with an existing object name, opacity outside `[0, 1]`, non-positive `max_scale`, malformed `bounds`, or a path that is not `.ply`/`.spz`.

## Inspect the Header First

Inspect metadata before paying import cost or memory:

```bash
python ../scripts/run_in_blender.py --tool splat --require-pass -- --file scan.ply --header-only --max-points 3000000
```

`--header-only` parses a conventional Gaussian PLY vertex declaration or the common SPZ header. **`pass` here only means plausible fields, a positive point count and compliance with the optional `--max-points` budget; it does not decode payloads.** Treat the budget as a project choice: header counts alone cannot predict peak memory. A 3-million-point capture with 15 float3 spherical-harmonic attributes needs about 540 MB for those coefficients alone.

Return shape (`header_only=True`):

```text
{"ok": true, "pass": true, "native": true, "header": {...}, "within_budget": true}
```

| `header` field | Format | Meaning |
|---|---|---|
| `format` | PLY or SPZ | Detected container |
| `points` | both | Declared point count |
| `version`, `sh_degree` | SPZ | SPZ format version and spherical-harmonic degree |
| `missing_fields` | PLY | Required Gaussian fields absent from the PLY header; empty list means all present |
| `sh_scalars` | PLY | Count of `f_rest_*` scalar properties present |

- PLY required header names are `x`, `y`, `z`, `opacity`, `scale_0..2`, `rot_0..3` and `f_dc_0..2`. The header scan is bounded to the first 1 MiB of the file; an incomplete or oversized header raises.
- `native` reports whether this Blender build exposes the native Gaussian splat `PointCloud.type` property (true on 5.3+). If it is false, do not import — upgrade Blender.
- `within_budget` is false when the declared count exceeds `--max-points`; `pass` is then false.

## Import the Capture

1. **Start from a clean, saved file**, or use `--empty` for a fresh headless process. Import only one capture with `--file`; a large capture belongs in a separate background process, not the interactive GUI session.
2. **Import and save:**

   ```bash
   python ../scripts/run_in_blender.py --empty --tool splat -- --file scan.spz --max-points 3000000 --save scan.blend
   ```

3. **Check the result JSON** and note the exact `object` name the importer created. The importer requires Object Mode, runs `wm.ply_import` or `wm.spz_import`, and requires exactly one new `POINTCLOUD` object with `FINISHED` status; selection and active object are restored afterward. Any mismatch raises instead of leaving a partial claim of success.
4. **Reopen the saved `.blend`** for all follow-up calls and pass the exact `object` name. Do not re-import the source for each filter test.
5. **Confirm point count and validity** from the returned fields (`points`, `invalid_points`, `pass`, `warnings`, `header`). If imported `points` differs from `header.points`, the tool sets `pass: false` and adds a warning. `warnings` also reports non-unit rotations and whether modifiers are present on the object.
6. **Verify attributes survived** before continuing: `position`, `scale`, `rotation`, `radiance:base` and all `radiance:sh_*`. Preserve every one through later steps; dropping `radiance:sh_*` or `radiance:base` loses trained appearance.

## Audit and Measure

Audit an existing native point cloud (no import, no changes):

```bash
python ../scripts/run_in_blender.py --blend scan.blend --tool splat -- --object scan --min-opacity 0.02 --bounds -2 -2 0 2 2 3
```

`run(object=..., ...)` reads the original point data, not modifier results; if the object has modifiers the result warns `Uses original point data before modifiers`. The object must exist, be a `POINTCLOUD` with data type `GAUSSIAN_SPLAT`, have a non-zero point count, and have every required attribute with the exact type listed in [What Counts as a Gaussian Splat](#what-counts-as-a-gaussian-splat). Every `radiance:sh_*` attribute must be a `FLOAT_VECTOR`.

| Result field | Meaning |
|---|---|
| `ok` | Execution succeeded |
| `pass` | Source data validity: true when `invalid_points == 0` (and, on import, the count matches the header). Filters never change `pass` |
| `points` | Decoded point count |
| `sh_attributes` | Number of `radiance:sh_*` vector attributes found |
| `invalid_points` | Points failing validity checks |
| `kept` | Points surviving validity plus requested filters |
| `center_bounds` | `[[xmin, ymin, zmin], [xmax, ymax, zmax]]` of finite local point centers |
| `opacity_range` | `[min, max]` of finite `radiance:base` opacity values |
| `object` | Native point-cloud object name |
| `header` | Parsed header (import runs only) |
| `hidden_copy` | Name of the created copy when `copy` is set |
| `warnings` | Non-unit rotation count, modifiers notice, imported-count mismatch |

- **`center_bounds` is in local coordinates and covers point centers only.** A rotated, elongated Gaussian extends outside its center. Confirm axes and real scale against a known feature before choosing a crop box.
- **Validity governs `pass`:** non-finite attribute values, non-positive scale on any axis, a near-zero quaternion (`norm <= 1e-8`) and opacity outside `[0, 1]` mark a point invalid, and filters exclude invalid points. Non-unit rotations beyond `1e-3` deviation only add a warning.
- **Filters govern `keep`/`kept`:** `--min-opacity` uses decoded `radiance:base` alpha, `--max-scale` limits the largest local scale component on every axis, and `--bounds` is an inclusive local-center box. Compare one filter at a time. Without `--copy`, filters only predict `kept` and change nothing.
- **Do not over-filter faint splats:** faint splats can carry edges, hair, reflections and thin structure. Raise opacity or tighten bounds gradually and inspect the result visually.

## Make a Filtered Copy

Materialize the predicted filter as an independent object with `--copy`, leaving the source untouched:

```bash
python ../scripts/run_in_blender.py --blend scan.blend --tool splat -- --object scan --min-opacity 0.02 --bounds -2 -2 0 2 2 3 --copy Trimmed --save variants.blend
```

The copy is built from the source's point-cloud data before modifiers, with only `kept` points, at the source transform. It is linked to the active scene's master collection and starts **hidden in both viewport and render**. The source stays visible and untouched — never delete the source just to compare. `--copy` requires a name not already present in `bpy.data.objects`.

- **The tool refuses to silently discard attributes.** Copy fails if any source point-cloud attribute is not on the `POINT` domain or uses an unsupported type (supported: `FLOAT_VECTOR`, `FLOAT4`, `QUATERNION`, `FLOAT_COLOR`, `FLOAT2`, `FLOAT`, `INT`, `BOOLEAN`). It also fails when the filter would leave no points. The error names the offending attributes.
- **The copy carries no modifiers** from the source object; audit the copy separately (`--object Trimmed`). On actual cloud data `pass` describes the source; the copy has its own point count and validity.
- **A/B render setup:** hide the source and reveal the copy in **both** viewport and render, otherwise overlapping copies double opacity or the original masks the copy:

```python
import bpy
src, trim = bpy.data.objects["scan"], bpy.data.objects["Trimmed"]
src.hide_render = True
src.hide_set(True)
trim.hide_render = False
trim.hide_set(False)
```

Setting `hide_render` alone still leaves the object visible in the viewport; set both flags. For a saved comparison, save the `.blend` after toggling visibility or render with an explicit camera and path (see [rendering-guide.md](rendering-guide.md)).

## Verify and Hand Off

1. **Render matching front, oblique and side views**, then a **short moving-camera preview**. Inspect silhouettes, thin structures, floaters and view-dependent changes. A single frontal view can hide missing coverage and direction-dependent failures.
2. **Compare the filtered copy against the source** in those views under the same camera, resolution and lighting. Linear rendering differences appear in bright translucent regions; see the Blender [point cloud manual](https://docs.blender.org/manual/en/5.3/modeling/point_cloud/properties.html) for the display/rendering details.
3. **Reopen the saved `.blend`** and verify point count, `points`, `sh_attributes`, `center_bounds` and that `radiance:base`, every `radiance:sh_*`, `rotation` and `scale` are still present after the round trip.
4. **Deliver the native `.blend` together with the original capture.** Ordinary mesh export or point positions alone will lose the trained appearance; do not present a mesh conversion as the splat deliverable.

## Common Pitfalls

- **A mesh PLY is missing `f_dc_*`, `opacity`, `scale_*` or `rot_*`** — it may be a conventional mesh, a plain point cloud or a packed splat variant → identify the source encoder first and never relabel an ordinary cloud as splats; use a supported SPZ encoding or standard Gaussian PLY.
- **Header check passed but import runs out of memory or stalls the live session** — `--header-only` validates fields and counts without decoding payloads and cannot predict peak memory (3 million points with 15 float3 SH attributes ≈ 540 MB for coefficients alone) → treat `--max-points` as a project budget and import large captures with the headless runner in a separate background process.
- **Import fails with "file did not import as one native point cloud" or "import splats in Object Mode"** — the file was not imported in Object Mode, produced zero/multiple objects, or is not a `POINTCLOUD` → switch to Object Mode and use a supported SPZ encoding or standard Gaussian PLY; do not assume a mesh PLY or relabeled cloud will pass.
- **Native Gaussian splats are unavailable** — `native` is false or the audit says the object is not a native Gaussian splat point cloud → this workflow requires Blender 5.3+ with `PointCloud.type = 'GAUSSIAN_SPLAT'`; upgrade Blender instead of working around it.
- **Crop box misses visible splats or cuts thin structures** — `center_bounds` covers point centers only; rotated, elongated Gaussians extend beyond their centers → confirm local axes and real scale against a known feature before setting `--bounds`, then inspect the preview.
- **`pass` is false even though kept points look valid** — `pass` describes source validity (non-finite attributes, non-positive scale, zero-length quaternion, opacity outside `[0, 1]`) and filters never change it → fix or replace invalid source data; on an import run compare `points` with `header.points`; re-audit a copy separately.
- **A filter run without `--copy` appears to do nothing** — without `--copy`, filters only predict `kept` → that is intended; add `--copy NEW_NAME` to materialize the filtered copy.
- **`--copy` fails with unsupported attributes or "filter would leave no points"** — the copy refuses to drop non-point or unsupported attribute types and requires at least one surviving point → keep the source, inspect the offender listed in the error, relax the filter or fix the source encoding, and choose a fresh copy name if one already exists.
- **Renders show doubled opacity, or the original still appears alongside the copy** — a filtered copy starts hidden in viewport and render, and overlapping copies double opacity → hide the source with both `hide_render = True` and `hide_set(True)`, and reveal the copy in both viewport and render; never delete the source to compare.
- **Filtering removes hair, edges or reflections** — faint splats carry thin or view-dependent details that an aggressive opacity/scale threshold drops → raise opacity or tighten bounds gradually, compare one filter at a time, and inspect from multiple angles.
- **A single frontal render looks complete but views are missing** — one view hides missing coverage and view-dependent appearance → render front, oblique and side views plus a short moving-camera preview; inspect silhouettes, thin structures and floaters.
- **Delivered conversion to mesh/points loses the trained look** — appearance depends on `radiance:base`, `radiance:sh_*`, `rotation` and `scale`; ordinary mesh export or point positions alone drop them → keep the native `.blend` and original capture, and verify point count and attributes after reopening.
- **`splat.run(..., save=...)` raises `TypeError` and does not save the `.blend`** — `save` is not a `run()` parameter and `run()` has no `**kwargs` catch-all; only the CLI wrapper consumes `--save` → save with `bpy.ops.wm.save_as_mainfile(filepath=..., copy=True)` from MCP code or use the runner's `--save`.
- **`--header-only` rejects filter options or an object target** — header-only reads files only: it requires `file` and rejects `--copy`, `--bounds`, `--min-opacity` and `--max-scale` → drop filters and pass a `.ply` or `.spz` path; use `--object` only for full audits.
- **Audit ignores modifiers or reports warnings about them** — `splat.py` reads original point data before modifiers → apply edits to the data or audit a copy; do not expect modifier-evaluated points in `points`, `kept` or bounds.
