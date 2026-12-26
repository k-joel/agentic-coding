# Validation Reference Guide

Scope: turn "looks close" into measurable gates for reference-locked work — source manifests, masks and overlays, geometry metrics (IoU, SSIM, bbox, centroid), landmark gates, dependency-aware repair queues, and look calibration — and refuse final export when a hard gate fails (Blender 5.3+, official Blender Lab MCP only). This guide measures, routes, and blocks; it does not model or rebuild the asset.

Pairs with [reference-reconstruction-guide.md](reference-reconstruction-guide.md) for construction recipes and [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md) for orthographic registration, multi-view constraint checks, and the fit-loop that produces fit reports. Geometry edits route to [modeling-guide.md](modeling-guide.md); look fixes hand off to [materials-guide.md](materials-guide.md), [lighting-guide.md](lighting-guide.md), [cameras-guide.md](cameras-guide.md), and [rendering-guide.md](rendering-guide.md).

## Contents

- [Validation Gate Ladder](#validation-gate-ladder)
- [Metrics and Thresholds](#metrics-and-thresholds)
- [Validation Renders and Masks](#validation-renders-and-masks)
- [Repair Queue Workflow](#repair-queue-workflow)
- [Landmark Repair Gates](#landmark-repair-gates)
- [Look Calibration](#look-calibration)
- [Offline Analysis Scripts](#offline-analysis-scripts)
- [External Image-Analysis Dependencies](#external-image-analysis-dependencies)
- [Fail Before Export](#fail-before-export)
- [Common Pitfalls](#common-pitfalls)

## Validation Gate Ladder

Run the gates in order. A later gate is meaningful only when every earlier gate passes; never model or export until a source manifest and a threshold set exist.

| Gate | Required artifacts | Pass condition | On fail |
|---|---|---|---|
| 0. Source manifest | `reference_manifest.json`, `source_analysis/*.json` | Every source classified by view role; hard expected part counts and thresholds recorded | Stop modeling. Classify sources and promote measured components into expected counts first |
| 1. Masks and overlays | `validation/front_mask_validation.json`, `validation/front_overlay_reference.png`, plus the reference-behind-render overlay | Matching orthographic render at reference resolution with reference planes hidden; same modality compared; overlays reviewed | Re-render at the matching crop/modality; route silhouette/depth failure below |
| 2. Geometry metrics | Mask report JSON (IoU, SSIM, bbox, centroid) and landmark report | Structural part count exact; IoU, centroid, and bbox drift within gates; landmarks within tolerance | Queue geometry repair (stage 2/3) before touching UVs or look |
| 3. Look calibration | `validation/look_fit_report.json` with before/after metrics and overlays | Object-mask and accent-band IoU, brightness, saturation, and hue drift within gates on accepted geometry | Queue look repair (stage 5); do not mask shape errors with look |
| 4. Fail before export | Complete gate evidence plus `ALIGNMENT_REPAIR_QUEUE.json` | Every hard gate green; no open queue item; no unresolved source conflict | Refuse final export; record the measured failure and route it |

### Step-by-step gate run

1. **Classify sources.** Label each input as front, side, back, top, texture atlas, decals, maps, lightmap, or aura/context. Filename guesses are a starting point only — confirm with an image/overlay review before promoting them to hard contract roles.
2. **Build or refresh `reference_manifest.json`** with hard expected counts, view roles, and thresholds. Existing analyzers may seed this file, but the expected parts and thresholds are an explicit decision, not a guess.
3. **Extract masks and components** from each source (alpha, Otsu polarity, or edges; component area, perimeter, bbox, centroid). Save per-source results under `source_analysis/*.json`.
4. **Render the model** from a matching orthographic camera with reference planes hidden — see [Validation Renders and Masks](#validation-renders-and-masks). Use the coordinate contract owned by [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md); do not improvise a new crop.
5. **Compare reference mask vs render mask** with the same modality (see [Validation Renders and Masks](#validation-renders-and-masks) and the modality rule in [Metrics and Thresholds](#metrics-and-thresholds)) and write `validation/front_mask_validation.json` plus at least one visual overlay.
6. **Gate landmarks** by name and view, including face features separately from the body silhouette — see [Landmark Repair Gates](#landmark-repair-gates).
7. **Calibrate look last**, only after geometry and UV gates pass — see [Look Calibration](#look-calibration).
8. **Refuse final export** if any hard gate fails. A repeated mismatch is routed, not retried blindly (see [Repair Queue Workflow](#repair-queue-workflow)).

### Failure routing

| Measured failure | Route to |
|---|---|
| Wrong silhouette (front IoU below floor after modality check) | [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md) (contour-to-mesh) and [reference-reconstruction-guide.md](reference-reconstruction-guide.md) |
| Wrong depth, side, back, or top projection | [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md) (orthographic registration, constraints, fit loop) |
| Incompatible axis ratios across templates | Source-conflict gate in [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md) |
| Wrong textures or atlas regions | [uv-texturing-guide.md](uv-texturing-guide.md) |
| Wrong whole construction workflow or part layout | [reference-reconstruction-guide.md](reference-reconstruction-guide.md) |
| Brightness, saturation, hue, glow, or accent mismatch | [materials-guide.md](materials-guide.md), [lighting-guide.md](lighting-guide.md), [cameras-guide.md](cameras-guide.md), [rendering-guide.md](rendering-guide.md) |
| Export packaging once all gates pass | [asset-qa-guide.md](asset-qa-guide.md) and [export-optimization-guide.md](export-optimization-guide.md) |

## Metrics and Thresholds

| Metric | Definition | Gate |
|---|---|---|
| Primary structural part count | Count of manifest-declared structural meshes | **Exact.** Decorative arcs, glow/context nodes, shadows, guide marks, and background rings never count as structural unless the manifest declares them |
| Mask IoU | `intersection(mask_ref, mask_render) / union(mask_ref, mask_render)` | ≥ 0.90 for a final flat/front-logo (rigid/logotype) match; ≥ 0.85 for a final mascot/soft-surface match only when detail landmarks also pass; ≥ 0.82 acceptable for a first mascot reconstruction pass; < 0.80 never export as final |
| Centroid drift | Binary-mask centroid offset from image moments; report absolute pixels and percent of image diagonal | ≤ 12 px at a 1024 px validation render, or ≤ 1.2% of width |
| Bounding box drift | Center x/y, width, and height deltas between reference and render masks | Center ≤ 12 px (at 1024 px); size ≤ 3% of image size |
| SSIM | Perceptual similarity between masks (or flat-color overlays) | Diagnostic only, never the sole gate: ≥ 0.75 early textured validation; ≥ 0.88 near-final flat-color overlay. Use after binary masks pass |
| Landmark drift | Per-name, per-view distance between source and product landmarks | ≤ 2% of image dimension for face/eye/smile landmarks when defined; named structural landmarks within the manifest tolerance (helper default 12 px) |
| Look: object bright-mask IoU | IoU of bright/saturated object masks (reference vs product) | Repair queue flags a look item when `< 0.75` |
| Look: brightness | Mean HSV V under the object mask | Product V mean > 1.25 × reference V mean flags `product too bright` |
| Look: saturation | Mean HSV S under the object mask | Product S mean < 0.85 × reference S mean flags `product too desaturated` |
| Look: hue drift | Mean HSV H delta on the OpenCV 0–179 hue scale | `abs(delta) > 6` flags `hue drift` |
| Accent/glow mask IoU | IoU of a configured hue-band mask for glow/accent assets | Must pass for the accent/glow to count as matched; never shift accent hue away from the source without explicit user approval |

Rules that apply to every metric:

- **Modality first.** Compare like with like: silhouette-vs-silhouette, matte-vs-matte, or edge-vs-edge. A wireframe edge mask compared against a shaded beauty render produces misleadingly low IoU; render a flat silhouette/matte pass instead or compare edges to edges.
- **SSIM is contextual.** It is unfair when materials or lighting differ; read it only after binary mask gates pass.
- **Report format.** Ship the metric JSON plus at least one visual overlay; numbers without an overlay are not reviewable.
- **Thresholds are recorded, not implicit.** Write the chosen values into `reference_manifest.json` so validation, repair queue, and look reports use the same numbers.

## Validation Renders and Masks

Render a validation frame at the exact reference resolution and crop. Camera framing and ortho scale come from the coordinate contract in [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md) and [cameras-guide.md](cameras-guide.md); rendering engine settings live in [rendering-guide.md](rendering-guide.md).

### Silhouette / matte pass via `execute_blender_code`

Use an RGBA render with a transparent film so geometry defines the mask. Tag reference planes/empties with `obj["is_reference_plane"] = True` when importing them, or hide them explicitly; never delete them.

```python
import bpy

scene = bpy.context.scene
cam = scene.camera
assert cam is not None, "no active scene camera"

scene.render.resolution_x = 1024          # match reference width
scene.render.resolution_y = 1024          # match reference height
scene.render.resolution_percentage = 100
scene.render.image_settings.media_type = 'IMAGE'   # precede file_format (Blender 5.x)
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.film_transparent = True
scene.render.filepath = r"C:\validation\front_matte.png"

cam.data.type = 'ORTHO'
# Ortho scale and camera placement come from the shared coordinate contract;
# never adjust them to compensate for a geometry mismatch.

for obj in scene.objects:
    if obj.get("is_reference_plane") or obj.type == 'EMPTY':
        obj.hide_render = True

bpy.ops.render.render(write_still=True)
result = {
    "matte": scene.render.filepath,
    "camera": cam.name,
    "ortho_scale": cam.data.ortho_scale,
    "resolution": [scene.render.resolution_x, scene.render.resolution_y],
}
```

- **Explicit render path.** Call `bpy.ops.render.render(write_still=True)` inside `execute_blender_code` with `scene.render.filepath` set to the exact destination. The MCP viewport-render helpers write to Blender's scratch directory and ignore the requested directory (see [setup-guide.md](setup-guide.md)); never assume a scratch render landed in `validation/`.
- **Alpha matte caveat.** If any structural material uses alpha transparency/blending, the RGBA alpha will have holes. For the matte pass, temporarily assign an opaque flat white/gray emission material (or a view-layer material override), render, then restore. Flat-color matte renders are also the right input for SSIM.
- **Reference-behind-model overlay.** For the second overlay, render the beauty/front view and composite the original reference semi-transparent behind it (or blend in your external image tool). The first overlay is the color-coded mask overlay: reference in cyan/magenta, render in yellow/green, difference in red (the reference external validator writes cyan reference, yellow render, green overlap, red XOR).

### Mask extraction modes (external image scripts)

The unvendored image scripts (contract documented in [External Image-Analysis Dependencies](#external-image-analysis-dependencies)) extract masks with one of these modes:

| Mode | Behavior |
|---|---|
| `auto` | Alpha (`A > 8/255`) when the image has 4 channels; otherwise Otsu threshold (`bright_on_dark` fallback in the overlay validator; smaller-foreground polarity picked in the manifest compiler) |
| `alpha` | Alpha channel > 8/255; on images without alpha it falls back to the same Otsu path as `auto` |
| `edges` | 3×3 Gaussian blur then Canny with thresholds 40/120 |
| `bright_on_dark` | Otsu binary threshold (bright foreground) |
| `dark_on_bright` | Otsu inverted threshold (dark foreground) |

Use separate reference and render modes (`--reference-mode` / `--render-mode`) when the source and render need different extraction — for example `edges` for a wireframe reference against `alpha` for a matte render. If the render mask resolution differs from the reference, the validator nearest-resizes it; fix the render resolution instead of relying on that. A foreground-ratio warning (`min/max < 0.25`) means the two masks are almost certainly different modalities — resolve that before reading IoU.

## Repair Queue Workflow

Use this when validation shows misalignment. The source templates are the contract; the current model is disposable. Multi-view constraint solving and fit-loop procedure live in [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md); this section turns their reports into an ordered, dependency-aware queue.

### Sequential vs parallel repair

| Mode | When | Tracks |
|---|---|---|
| **Sequential (default)** | Failures are coupled: source conflict unresolved; front silhouette or part count fails; geometry dimensions fail before UVs can be trusted; texture region boundaries depend on geometry changes; lighting/look depends on final material placement | One stage at a time in the mandatory order below |
| **Parallel** | Only independent tracks with disjoint write scopes | Geometry recipe/placement tuning; atlas-region classification; material/look calibration; validation tooling improvements |

Never parallelize two tasks that edit the same Blender recipe, object transforms, or UV assignment file.

### Mandatory repair order

```text
0 source-conflict / multiview-rigidity gate
1 structural part count
2 front silhouette and landmarks
3 side/back/top depth and projection
4 UV/texture region fit
5 material/light/look calibration
6 export and final validation
```

If an earlier stage fails, later stages may be analyzed but must not be finalized.

### Source-conflict gate

Before repairing geometry, check that the templates are mutually satisfiable (constraint solving in [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md)). If the same physical axis receives incompatible ratios across views, write a conflict report and require an explicit canonical policy:

- front + side canonical;
- front + top canonical;
- corrected template sheet;
- view-specific cheat renders only — not a rigid 3D model.

### Queue schema and outputs

Each repair item carries these fields: `id`, `stage`, `view_scope`, `failure`, `measured_delta`, `proposed_action`, `write_scope`, `parallel_group`, `blocked_by`, `acceptance_gate`. The queue root uses schema `fit_repair_queue.v1` with `source_fit_report`, `source_texture_lighting_report`, `strategy`, `source_conflict`, and `repair_queue`. Write the project outputs as `ALIGNMENT_REPAIR_QUEUE.json` and the human-readable `ALIGNMENT_REPAIR_METHOD.md`.

### Automate with `fit_repair_queue.py`

`../scripts/analysis/fit_repair_queue.py` is an offline Python 3 stdlib helper (host Python, not Blender):

```powershell
python ../scripts/analysis/fit_repair_queue.py `
  --fit-report validation/multiview_fit_report.json `
  --texture-lighting-report validation/texture_lighting_report.json `
  --out ALIGNMENT_REPAIR_QUEUE.json `
  --method-md ALIGNMENT_REPAIR_METHOD.md
```

`--texture-lighting-report` and `--method-md` are optional; the command prints `{"items": <n>, "source_conflict": <bool>}`. It reads reports with these shapes:

```json
{
  "views": {
    "front": {
      "reference_bbox": [100, 100, 400, 500],
      "render_bbox": [104, 102, 398, 497],
      "bbox_center_drift_px": [3, -1],
      "bbox_size_ratio": 0.994,
      "pass_bbox_center_1p5pct": true,
      "pass_bbox_size_5pct": true
    }
  }
}
```

```json
{
  "front": {
    "texture_usage": { "supplemental_maps_connected": false },
    "lighting_vs_originals": {
      "original": {
        "object_iou_bright_mask": 0.71,
        "accent_hue_iou": 0.4,
        "ref_color_stats": { "mean_hsv": [10, 120, 180] },
        "product_color_stats": { "mean_hsv": [12, 100, 190] }
      }
    }
  }
}
```

What the helper emits:

- **`R0-source-conflict`** (`0-source-conflict`) when both `side` and `top` reference bboxes exist and `abs(side.w/side.h - top.h/top.w) > 0.25`. It records `side_depth_height_ratio`, `top_depth_width_ratio`, and `difference`, sets `source_conflict`, and puts `R0-source-conflict` in `blocked_by` of every `R2-*` item.
- **`R2-<view>-bbox`** (`2-geometry-fit`) for every view whose `pass_bbox_center_1p5pct` or `pass_bbox_size_5pct` is false or missing. Missing flags are treated as failures — include explicit booleans in every view.
- **`R4-<key>-supplemental-maps`** (`4-texture`) when `texture_usage.supplemental_maps_connected` is `false`; action is to classify emissive/bump/lightmap regions and connect only matching UV regions or bake explicit maps.
- **`R5-<key>-look-<ref>`** (`5-lighting-look`) when `lighting_vs_originals.<ref>.object_iou_bright_mask < 0.75` (a missing value defaults to `0`, so it also flags `R5-*` — include the metric in every look report); blocked by `R2-front-bbox` and `R4-<key>-supplemental-maps`, gate "reference look mask/color metrics pass".
- **`ALIGNMENT_REPAIR_METHOD.md`** with the strategy statement, conflict ratios, and each item's stage/scope/failure/action/dependencies/gate.

Queue notes:

- `blocked_by` names dependency IDs even when the dependency item is absent because its gate already passed (for example `R2-front-bbox` on a passing front view). Treat a referenced ID with no matching queue item as satisfied, not as a hidden blocker.
- The helper reads fit-report tolerance flags named `..._1p5pct` / `..._5pct`; the validator defaults in [Metrics and Thresholds](#metrics-and-thresholds) are 12 px center and 3% size at 1024 px. Record the tolerances you actually use in the manifest so both reports agree.
- Treat an empty `repair_queue` as clear only after confirming the fit report contains every required view with explicit `pass_bbox_center_1p5pct` / `pass_bbox_size_5pct` booleans — an empty `views` mapping yields zero items and `source_conflict: false` with nothing checked, and views omitted from the report are never queued.

### Repeated-failure rule

If the same failure recurs twice, stop before another rebuild. Capture the evidence, diagnose the missing method or parameter, fix the recipe (or the guide/threshold that was wrong), then generate a fresh queue. Common routing:

- geometry mismatch → [reference-reconstruction-guide.md](reference-reconstruction-guide.md) or [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md);
- UV/texture mismatch → [uv-texturing-guide.md](uv-texturing-guide.md);
- lighting/look mismatch → [materials-guide.md](materials-guide.md) or [lighting-guide.md](lighting-guide.md);
- validation mismatch → re-check modality, manifest roles, and thresholds in this guide.

## Landmark Repair Gates

Bbox and IoU are too coarse for final mascot/logo matching. Named landmarks turn feature drift into recipe edits. Landmark classes:

| Class | Meaning |
|---|---|
| `structural_tip` | Outer part tips and extrema |
| `shell_corner` | Face/shell/rim corners |
| `feature` | Eyes, smile, brows, decals |
| `ring` | Aura/HUD center, radius, dots |
| `depth_marker` | Side/back/top thickness markers |

### Landmark JSON contract

```json
{
  "schema": "landmarks.v1",
  "image_size": [1024, 1024],
  "landmarks": [
    {"view": "front", "name": "leaf_top_tip", "class": "structural_tip", "x": 627, "y": 130}
  ]
}
```

### Workflow

1. Define source landmarks for the reference image (one JSON per reference set).
2. Detect or render the corresponding product landmarks at the same resolution and crop, using identical names and views.
3. Compare source and product JSON by `(view, name)` with `landmark_fit_report.py`.
4. Convert each delta into a repair action: move a boundary control point, scale one component, shift a feature curve, tune depth, or adjust aura radius.
5. Rebuild from the recipe; never hand-edit final geometry without updating the recipe/manifest that produced it.

For part masks, seed initial landmarks from extremum points (top/bottom/left/right), centroid, and contour inflection points, then rename them to semantic names before repair.

### Automate with `landmark_fit_report.py`

`../scripts/analysis/landmark_fit_report.py` is an offline Python 3 stdlib helper (host Python, not Blender):

```powershell
python ../scripts/analysis/landmark_fit_report.py `
  --source source_landmarks.json `
  --product product_landmarks.json `
  --out validation/landmark_fit_report.json `
  --tolerance-px 20
```

- `--tolerance-px` defaults to `12`. Pass the gate explicitly — for example `20` for 1024 px at the 2%-of-image-dimension landmark gate — and record that tolerance in the manifest.
- Output schema is `landmark_fit_report.v1` with `tolerance_px` and `all_pass`. Only source landmarks are iterated; an extra product landmark is ignored.
- Matched landmarks report `source`, `product`, `delta_px` (`product - source`), `distance_px`, `pass` (`distance_px <= tolerance_px`), and `proposed_action` (`move recipe/control point '<name>' by -dx,-dy px in <view> view`).
- A source landmark absent from the product JSON is recorded as `status: "missing_product"` with no `pass` field, which forces `all_pass: false`. Fix missing names before reading deltas.
- The script prints `{"landmarks": <n>, "all_pass": <bool>}`.
- Empty-input guard: `all_pass` is `all(...)` over the report rows, so an empty or misnamed `landmarks` list prints `{"landmarks": 0, "all_pass": true}` with nothing checked. Require at least one structural/feature landmark and confirm the printed `landmarks` count is > 0 (equivalently, `len(report["landmarks"]) > 0` in `landmark_fit_report.json`) before trusting `all_pass`.

### Hard gates

- No final export while any named structural landmark exceeds tolerance (`all_pass: false`).
- Require at least one structural/feature landmark and confirm `landmarks > 0` (`len(report["landmarks"]) > 0`) before trusting `all_pass`; an empty landmark set passes vacuously.
- Face features are validated separately from body silhouette.
- Aura/context landmarks must not affect base GLB acceptance.
- Landmark gates feed the same repair order as geometry (stage 2); multi-view fit-loop iteration itself belongs to [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md).

## Look Calibration

Look calibration is the final visual match after geometry and UVs are locked. It must not compensate for wrong shape, wrong UVs, or wrong camera framing.

**Inputs:** accepted geometry/UV fit reports; reference/original images; product preview renders; optional mask overlays and multiview fit reports (`validation/multiview_fit_report*.json`).

**Metrics to record** (schema `look_fit_report.v1` from the external look-fit contract): object/bright-mask IoU and bbox extent; configured hue-band mask IoU for glow/accent assets; mean/std HSV and BGR under the object mask; brightness mean and p95; saturation mean; hue drift (`mean_hsv_delta`, whose H component is the hue delta); and a `diagnosis` list flagging `product too bright`, `product too desaturated`, and `hue drift`. Mask definitions in the look-fit contract:

- **Bright object mask:** OpenCV HSV `V > 30` and `S > 30`.
- **Accent/glow hue band:** OpenCV HSV hue inside `[min, max]` (0–179; wraps when `min > max`) and `S > 45` and `V > 35`; resize the product to reference dimensions before comparing.

### Calibration order

1. **Camera crop / orthographic scale** — object extent must match before any color tuning.
2. **World / background darkness.**
3. **Base material hue / value / saturation.**
4. **Emission strength and glow color.**
5. **Aura/HUD ring color and thickness.**
6. **Color management / exposure / gamma.**
7. **Final render overlay and metrics.**

### Before/after evidence

Write look metrics **before** and **after** calibration, not only at the end:

1. Render the accepted-geometry preview from the locked camera and compute `validation/look_fit_report.before.json` plus an overlay.
2. Apply changes in the calibration order above, one step at a time; re-render and recompute after each meaningful change.
3. Record the final merged result as `validation/look_fit_report.json` with the final overlay; keep the before metrics alongside it so the delta is auditable.

### Hard rules

- Do not tune lighting before geometry/UV fit gates pass.
- Do not change accent/glow hue away from the source reference unless the user explicitly asks.
- Do not hide mismatched geometry with bloom, fog, or overexposure.
- Always write look metrics before and after calibration.

### Handoff

| Mismatch | Adjust in | Guide |
|---|---|---|
| Object extent, crop, orthographic scale | Camera framing | [cameras-guide.md](cameras-guide.md), [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md) |
| Background darkness | World / backdrop | [lighting-guide.md](lighting-guide.md) |
| Base material hue, value, saturation | Base materials | [materials-guide.md](materials-guide.md) |
| Emission strength, glow color | Emissive materials | [materials-guide.md](materials-guide.md) |
| Aura/HUD ring color and thickness | Materials (color), mesh (thickness) | [materials-guide.md](materials-guide.md), [modeling-guide.md](modeling-guide.md) |
| Exposure, gamma, view transform / look | Color management | [rendering-guide.md](rendering-guide.md) |
| Glow/fog covering a shape error | Do not adjust look | Fix geometry via [reference-reconstruction-guide.md](reference-reconstruction-guide.md) |

## Offline Analysis Scripts

Both helpers are offline Python 3 stdlib scripts in `../scripts/analysis/`. They are outside the `run_in_blender.py` tool catalog (the catalog only scans `scripts/*.py`), so invoke them directly with host `python` — never via `run_in_blender.py --tool`, and do not import them inside a Blender MCP snippet. They never mutate the Blender scene.

| Script | Purpose | Invocation |
|---|---|---|
| `../scripts/analysis/fit_repair_queue.py` | Build a dependency-aware repair queue from fit and texture/lighting reports | `python ../scripts/analysis/fit_repair_queue.py --fit-report <fit.json> [--texture-lighting-report <tl.json>] --out <queue.json> [--method-md <method.md>]` |
| `../scripts/analysis/landmark_fit_report.py` | Compare named source/product landmarks and emit per-landmark deltas and pass/fail | `python ../scripts/analysis/landmark_fit_report.py --source <source.json> --product <product.json> --out <report.json> [--tolerance-px 12]` |

Multi-view constraint and fit-loop reporting helpers live with the multi-view workflow — see [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md).

## External Image-Analysis Dependencies

The image-analysis scripts that compile manifests, compare masks, and compute look metrics are **not bundled** in this skill: they require external Python packages that Blender's bundled Python does not provide. Reimplement the contracts below in a separate host Python environment (`numpy` + `opencv-python`; optional `scikit-image` for SSIM) or compute equivalents inline.

- **Do not install packages into Blender's bundled Python.** Blender's Python has `numpy` but not `cv2`, `PIL`, `scipy`, or `skimage`. Run image analysis in its own host venv.
- If `scikit-image` is missing, SSIM is reported as `null` — record SSIM as unavailable rather than treating it as passed.

### Manifest compiler contract

- Classify files by name patterns into roles: `front` (front/avatar/master/hero), `side`, `back`, `top`, `basecolor` (basecolor/albedo/diffuse/atlas), `emissive`, `roughness`, `bump` (bump/height/normal), `lightmap`, `decal` (decal/face/expression), `aura` (aura/hud/ring/halo); other files become `unknown`.
- Extract each image's mask (`auto`/`alpha`/`edges`/`bright_on_dark`/`dark_on_bright`), then external contours with minimum area 80 px by default (`--min-area`), sorted by area descending. Each component records `area`, `perimeter`, `bbox`, `centroid`, `points`; keep the 20 largest.
- Output schema `reference_manifest.v1`: `primary_view` (`front`), `source_files` (path, `role_guess`, image width/height/channels, `mask_mode`, `component_count`, `largest_components`), `expected_primary_parts` (promote measured components here manually), and `validation_thresholds` defaults (`front_mask_iou_min: 0.85`, `bbox_center_tolerance_px: 12`, `bbox_size_tolerance_ratio: 0.03`, `part_count_exact: true`). Role guesses are not final authority.

### Overlay validator contract

- Inputs: reference image, render image, output report JSON, optional overlay image path, and mask modes (single `--mode` or separate `--reference-mode` / `--render-mode`).
- Compare masks at reference resolution (nearest-resize the render mask if shapes differ, but fix the render instead).
- Report schema fields: `iou`, `mse`, `ssim` (nullable), `reference_mode`, `render_mode`, `reference_foreground_ratio`, `render_foreground_ratio`, `reference_bbox`, `render_bbox`, `reference_centroid`, `render_centroid`, `centroid_drift_px` (`render - reference`). Add `warning` when `min/max` foreground ratio < 0.25.
- Overlay pixels: reference cyan `[0,255,255]`, render yellow `[255,255,0]`, overlap green `[0,255,0]`, XOR difference red `[255,0,0]`.

### Look-fit contract

- Inputs: reference image, product render, output JSON, optional overlay, optional accent hue band (`--accent-hue-min`, `--accent-hue-max` on the OpenCV 0–179 hue scale).
- Report schema `look_fit_report.v1`: `reference`, `product`, `object_iou_bright_mask`, `reference_bbox`, `product_bbox`, `reference_stats`, `product_stats` (each with `mean_bgr`, `std_bgr`, `mean_hsv`, `std_hsv`, `brightness_mean`, `brightness_p95`, `saturation_mean`), optional `accent_hue_band` + `accent_hue_iou`, `mean_hsv_delta`, and `diagnosis` flags (`product too bright` when product V mean > 1.25 × reference, `product too desaturated` when product S mean < 0.85 × reference, `hue drift` when `abs(delta H) > 6`).
- Product renders are resized to reference dimensions before comparison. Keep the exact JSON keys above: `fit_repair_queue.py` reads `lighting_vs_originals.<ref>.object_iou_bright_mask`, `accent_hue_iou`, `ref_color_stats.mean_hsv`, and `product_color_stats.mean_hsv`.

## Fail Before Export

Do not export until every item is checked:

- [ ] `reference_manifest.json` lists every source with a confirmed role, hard expected part count, and the thresholds used in later reports.
- [ ] Structural mesh count equals the manifest count exactly; decorative/context objects are excluded from the count (verify with `get_objects_summary` or a read-only `execute_blender_code` count of `bpy.data.objects` where `type == 'MESH'`).
- [ ] Front mask IoU, bbox center/size, centroid drift, and landmark gates pass; face features checked separately from body silhouette; `landmark_fit_report.json` has at least one structural/feature landmark and `landmarks > 0` before its `all_pass` is trusted (an empty landmark list passes vacuously).
- [ ] At least one mask overlay and one reference-behind-render overlay exist and were actually reviewed (numerical pass alone is not approval).
- [ ] Look metrics exist before and after calibration; accent/glow hue and glow masks match; no geometry mismatch is hidden by bloom, fog, or exposure (see [materials-guide.md](materials-guide.md), [lighting-guide.md](lighting-guide.md), [rendering-guide.md](rendering-guide.md)).
- [ ] `ALIGNMENT_REPAIR_QUEUE.json` has no open item and no unresolved `R0-source-conflict` (a canonical policy is recorded if a conflict was raised) — only after confirming the fit report contains every required view with explicit `pass_*` booleans, because views omitted from the fit report are never queued and an empty queue alone does not prove coverage.
- [ ] Validation renders were regenerated from the current scene state, not reused from an earlier iteration.
- [ ] Export checks and packaging run per [asset-qa-guide.md](asset-qa-guide.md) and [export-optimization-guide.md](export-optimization-guide.md).

## Common Pitfalls

- **Numerical metrics pass but the asset still looks wrong** — masks and SSIM only measure what they cover, so shading, seams, or internal proportions can be visibly off while scores are green → treat metrics as gates, not approval: review at least one visual overlay and a beauty render side-by-side before declaring success.
- **Validation compares a stale render from the previous iteration** — the image on disk predates the latest geometry or material edit (or a scratch-directory render never landed in `validation/`) → re-render from the live scene with `bpy.ops.render.render(write_still=True)` to the exact validation path right before measuring, and overwrite old outputs so stale files cannot be misread.
- **Bbox-only approval** — silhouette bbox and IoU pass while eyes, smile, leaf tips, or rim corners are visibly drifted → add named landmarks, gate face features separately from the body silhouette, and require the landmark report's `all_pass` (after confirming `landmarks > 0`).
- **Wireframe reference compared against a shaded beauty render** — mismatched modalities give misleadingly low IoU → render a flat silhouette/matte pass or compare edges to edges; use separate `--reference-mode` / `--render-mode`, and treat a foreground-ratio warning (`min/max < 0.25`) as a modality error, not a close miss.
- **Decorative aura, glow, shadow, or background ring counted as a structural part** — part-count gate breaks or decorative geometry leaks into the export contract → count only manifest-declared structural meshes; keep aura/context landmarks out of base GLB acceptance.
- **Landmark report shows `missing_product` and only partial deltas** — a source landmark name/view is absent from the product JSON, so it has no `pass` field and forces `all_pass: false` → use identical names and views in both files; fix missing entries before applying repair actions.
- **Landmark or constraint gate reports `all_pass: true` with nothing checked** — `landmark_fit_report.py` computes `all_pass` over an empty row list and `view_constraint_report.py` returns `all_pass: true` with zero comparisons, so an empty or misspelled `landmarks`/`views` key passes silently → require at least one structural/feature landmark and confirm `landmarks > 0`; confirm `views_present`/`comparisons` are non-empty before trusting `all_pass`/`conflicts`.
- **Look or UV repair runs before geometry is locked** — later repairs get invalidated when geometry moves, or look tuning hides a shape error → follow mandatory repair order 0→6; only analyze later stages while earlier gates fail, and never start look calibration before geometry/UV gates pass.
- **Templates have incompatible side/top ratios but fitting continues** — rigid 3D fit is impossible when one physical axis disagrees across views → run the source-conflict gate (`R0-source-conflict` when `|side w/h − top h/w| > 0.25`), record a canonical policy or switch to view-specific cheat renders, and never claim final rigid fit.
- **Repair queue reports a blocker whose item does not exist** — `blocked_by` names fixed dependency IDs such as `R2-front-bbox` even when that gate already passed → treat missing referenced IDs as satisfied, not as a reason to stall; act only on open items.
- **Fit report omits boolean flags and the queue flags every view** — missing `pass_bbox_center_1p5pct` / `pass_bbox_size_5pct` count as failures → write explicit booleans for every view and keep tolerance names consistent with the manifest thresholds; an empty `views` mapping (or one missing the required views) instead yields zero queue items, so confirm every required view is present before treating an empty queue as clear.
- **Same failure repaired repeatedly with another rebuild** — rebuilding without diagnosing repeats the same defect → stop after two occurrences, capture evidence, fix the missing method/parameter/recipe, then regenerate the queue.
- **Camera crop or ortho scale adjusted to pass bbox** — camera tricks compensate for geometry error and corrupt look calibration → fix geometry/recipe instead; camera crop is tuned only in look-calibration step 1 after geometry/UV gates pass.
- **Too bright, desaturated, or wrong hue guessed by eye** — small color deltas are easy to miss without stats → compute object-mask HSV stats before and after (`mean_hsv_delta`, diagnosis flags: V mean > 1.25× = too bright, S mean < 0.85× = too desaturated, `|ΔH| > 6` = hue drift), and adjust base material before emission or color management.
- **Geometry mismatch hidden with bloom, fog, or overexposure** — look effects mask silhouette errors → forbidden; fix the shape first and never change accent/glow hue away from the source unless the user explicitly asks.
- **`fit_repair_queue.py` or `landmark_fit_report.py` invoked through `run_in_blender.py --tool` or imported inside Blender** — analysis helpers live under `scripts/analysis/`, outside the runner catalog, and are stdlib-only offline tools → run them directly with host `python ../scripts/analysis/<name>.py ...`.
- **Unvendored image-analysis script fails with `ModuleNotFoundError: cv2`** — OpenCV/scikit-image are not in Blender's bundled Python, and those scripts are intentionally not bundled → run them in a separate host Python environment and treat a `null` SSIM as unavailable rather than passed.
