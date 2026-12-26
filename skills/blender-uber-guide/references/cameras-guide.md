# Cameras Reference Guide

Scope: Create, reuse, fit, animate, and validate Blender 5.3+ cameras for stills and shots: focal length and sensors, composition and safe areas, multi-frame fitting with `camera_frame.py`, depth of field, and animated camera moves.

Pairs with [core-workflow-guide.md](./core-workflow-guide.md) for the `execute_blender_code` contract and Quad View viewport behavior. Lighting rigs live in [lighting-guide.md](./lighting-guide.md), engine and output settings in [rendering-guide.md](./rendering-guide.md), animation curve/slot details in [animation-guide.md](./animation-guide.md), and orthographic reference-view alignment in [multiview-reference-modeling-guide.md](./multiview-reference-modeling-guide.md).

## Contents

- [Shot Audit Before Moving Anything](#shot-audit-before-moving-anything)
- [Focal Length and Sensor](#focal-length-and-sensor)
- [Composition and Safe Areas](#composition-and-safe-areas)
- [Framing and Multi-Frame Fitting](#framing-and-multi-frame-fitting)
- [Depth of Field](#depth-of-field)
- [Camera Creation and Reuse](#camera-creation-and-reuse)
- [Animated Cameras](#animated-cameras)
- [Validation and Render Check](#validation-and-render-check)
- [Common Pitfalls](#common-pitfalls)

Snippets run at top level inside `execute_blender_code`: assign the final dict to `result` and never use `return`. Read-only discovery uses the official MCP summary tools; camera edits go through `execute_blender_code`.

## Shot Audit Before Moving Anything

Decide which edges of the subject are meant to stay visible. A close-up can crop a body deliberately; in that case name the product detail, head mesh, or other subject that carries the shot. Before editing anything, read the scene's delivery resolution, pixel aspect, active camera, and frame range:

```python
import bpy

scene = bpy.context.scene
r = scene.render
result = {
    "camera": scene.camera.name if scene.camera else None,
    "resolution": [r.resolution_x, r.resolution_y, r.resolution_percentage],
    "pixel_aspect": [r.pixel_aspect_x, r.pixel_aspect_y],
    "frame_range": [scene.frame_start, scene.frame_end],
    "fps": r.fps,
    "camera_markers": [m.name for m in scene.timeline_markers if m.camera],
    "render_border": bool(r.use_border),
}
```

Use `get_objects_summary({})` or the `env_report` tool (see [core-workflow-guide.md](./core-workflow-guide.md)) when you need exact geometry names for `--objects`.

| Situation | Action |
|---|---|
| Existing rigged, tracked, or animated camera | Audit it with `camera_frame` (`camera="Main"`); adjust its controls or framing in the source rig only when requested. Auditing never edits the camera. |
| New static shot | Fit a fresh camera with `create="Name"`; pass `activate=True` to make it the scene camera; give each shot its own camera. |
| Animated subject or moving camera | Sample sparse frames for layout (`1-96:4`), then run the full range when every frame must pass. The check evaluates camera animation, parents, constraints, lens shift, modifiers, and subject transforms at each sampled frame. |
| Subject geometry lives in nested collections | Pass `collection="Product"` instead of `objects`; the tool includes geometry in child collections. Check `subjects` for unwanted floors or helpers; keep light rigs out of that collection. |
| Flat elevations / consistent part size | Use `projection="ORTHO"`; the tool solves `ortho_scale` from the delivery aspect ratio. |
| Round or rotating meshes | Pass `vertices=True` for a tighter fit than box corners; requires evaluated mesh vertices on every subject. |
| Panoramic camera | `camera_frame` only supports `PERSP` and `ORTHO`; render a manual review instead. |

## Focal Length and Sensor

| Lens | Character | Use for |
|---|---|---|
| 14–24 mm | Very wide, exaggerated perspective | Architecture, interiors, claustrophobic scenes, landscapes, establishing spectacle |
| 24–35 mm | Wide, documentary | Establishing shots, environment layouts, environmental portraits |
| 50 mm | Neutral (close to human eye) | Default storytelling |
| 85 mm | Short telephoto, flattering | Portraits, character close-ups |
| 100–135 mm | Telephoto | Hero product shots, isolated subjects |
| 200 mm+ | Long telephoto, heavy compression | Wildlife, surveillance look, compressed backgrounds |

Quick rule: 85 mm for intimacy, 24 mm for spectacle, 50 mm for neutral, 100 mm + shallow depth of field for a product hero. Focal length and sensor width together define field of view; for matching a real camera, set the sensor width as well.

| Sensor | Width (mm) | Notes |
|---|---|---|
| Full frame / 35 mm cinema | 36 | Blender default (`sensor_width = 36`) |
| APS-C | 22.5 | 1.5–1.6× crop factor |
| Super 35 | 24.89 | Most cinema cameras |
| Micro Four Thirds | 17.3 | Smaller mirrorless |
| Smartphone reference | 9.8 | Phone-class camera |

- A longer lens from farther away flattens perspective for the same crop; a short lens close to the subject exaggerates the nearest edge.
- To add depth between near and far features, try a shorter lens and refit; changing focal length alone on a fixed camera only changes the crop.

```python
import bpy

cam_data = bpy.data.cameras.new("CAM-hero")
cam_data.lens = 60.0            # focal length in mm (1-5000 for camera_frame --create)
cam_data.sensor_width = 36.0    # full-frame baseline
cam_data.sensor_fit = "AUTO"    # default; uses the larger frame dimension
cam_data.shift_x = 0.0          # lens shift is respected by camera_frame's view_frame math
cam_data.shift_y = 0.0
cam = bpy.data.objects.new("CAM-hero", cam_data)
bpy.context.collection.objects.link(cam)
bpy.context.scene.camera = cam
result = {"camera": cam.name, "lens": cam_data.lens, "sensor": cam_data.sensor_width}
```

## Composition and Safe Areas

| Rule | How to apply |
|---|---|
| Rule of thirds | Place the subject at one of the four intersection points, not dead center unless deliberate |
| Headroom | Leave roughly 10% above a character's head |
| Nose / look room | If the subject faces left, leave space on the left for them to look into |
| Leading lines | Use roads, walls, edges, and light beams to guide the eye to the subject |
| Depth layers | Separate foreground, midground, and background; out-of-focus foreground elements add depth |
| 180° rule | Across cuts, keep screen direction consistent (character A stays on the same side) |
| Horizon | For landscapes, drop the horizon to the lower third so sky occupies the upper two thirds |

### Built-in composition guides

These camera-data flags draw overlays in the viewport only; they never appear in renders:

```python
import bpy

data = bpy.data.objects["CAM-hero"].data
data.show_composition_thirds = True          # rule of thirds
data.show_composition_golden = False         # golden ratio
data.show_composition_golden_tria_a = False  # golden triangle
data.show_composition_center = False         # center cross
data.show_composition_center_diagonal = False  # diagonal X
```

Other available overlays: `show_composition_golden_tria_b`, `show_composition_harmony_tri_a`, `show_composition_harmony_tri_b`.

### Safe areas

- `--safe L B R T` / `safe=[L, B, R, T]` is a rectangle in normalized frame coordinates with the origin at the **bottom left**. Defaults are `0.05 0.05 0.95 0.95` (5% margin on every side).
- For a 1080 × 1920 vertical image with 192 px reserved at the bottom, `192 / 1920 = 0.10` → `--safe 0.05 0.10 0.95 0.95`.
- For a horizontal product shot where the rightmost 36% must stay clear of the subject bounds → `--safe 0.06 0.08 0.64 0.92`.
- `camera_frame` computes camera-plane coordinates through `Camera.view_frame`, so safe coordinates account for sensor fit, lens shift (`shift_x`/`shift_y`), and pixel aspect.
- `fill` is the larger of the fractions of safe width and height occupied by the union of all sampled frames. A subject can pass every edge and still be too small; enforce size with `min_fill`.

## Framing and Multi-Frame Fitting

| Script | Purpose | Key arguments | Result schema |
|---|---|---|---|
| [`../scripts/camera_frame.py`](../scripts/camera_frame.py) | Audit an existing camera over sampled frames, or fit and link a new static camera | `objects` or `collection` (exactly one), `camera`, `create`, `activate`, `projection` (`PERSP`\|`ORTHO`), `lens`, `azimuth`, `elevation`, `safe`, `frames`, `vertices`, `min_fill`; CLI adds `--save` | `ok`, `pass`, `camera`, `created`, `method` (`boxes`\|`vertices`), `fill`, `min_fill`, `underfilled`, `subjects`, `safe`, `bounds`, `tightest_frames`, `samples`, `failed_count`, `failures`, `warnings` |

- **MCP** (inside `execute_blender_code`; replace `<skill-dir>` with the installed `blender-uber-guide` folder):

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import camera_frame
result = camera_frame.run(objects=["Body", "Bag"], camera="Main", frames="1-96:4")
```

- **Headless** (run from this `references/` directory, or prefix `../scripts/` with the installed skill path):

```powershell
python ../scripts/run_in_blender.py --blend shot.blend --tool camera_frame --require-pass -- --objects Body Bag --camera Main --frames 1-96:4
python ../scripts/run_in_blender.py --blend shot.blend --tool camera_frame -- --objects Product Dial --create Packshot --lens 70 --azimuth 30 --elevation 12 --safe 0.06 0.08 0.64 0.92 --activate --save framed.blend
python ../scripts/run_in_blender.py --blend shot.blend --tool camera_frame -- --collection Product --vertices --frames 1-48 --safe 0.06 0.08 0.64 0.92 --min-fill 0.9 --create Campaign --activate --save campaign.blend
python ../scripts/run_in_blender.py --tool camera_frame -- --help
```

`--require-pass` is a runner flag (before `--`): it exits with code 3 when the tool returns `pass: false`. `ok` means execution succeeded; `pass` means the framing check accepted every sampled frame.

| Argument | Default | Meaning |
|---|---|---|
| `objects` / `collection` | one required | Target geometry; `collection` includes nested child collections. Types outside geometry (e.g. lights/empties) are not valid subjects. |
| `camera` | current scene camera | Existing camera to audit; the tool never modifies it. |
| `create` | none | Unique new camera name to fit and link; reusing an existing name raises `ValueError`. |
| `activate` | `False` | Make the created camera `scene.camera`; without it the previous active camera remains. |
| `projection` | `"PERSP"` | `"PERSP"` or `"ORTHO"` only. |
| `lens` | `50.0` | Focal length in mm for the created camera (1–5000). |
| `azimuth` | `30.0` | Degrees from −Y toward +X (azimuth 0 looks from −Y). |
| `elevation` | `15.0` | Degrees above horizontal (−90 to 90). |
| `safe` | `(0.05, 0.05, 0.95, 0.95)` | Left bottom right top in `[0, 1]` with positive width/height. |
| `frames` | current frame | `"1,12,24"` or `"1-96:4"`; ranges include both endpoints and a stride still samples the endpoint. |
| `vertices` | `False` | Project evaluated mesh vertices instead of bounding-box corners. |
| `min_fill` | none | Minimum fraction (0–1) of safe width or height that must be used across the shot. |

### Workflow

1. **Audit the current camera first.** Pass `camera` (or omit it to use the scene camera) and the subject list. `camera_frame` evaluates each sampled frame, then restores the frame, subframe, and active scene camera even if an exception occurs.
2. **Read the evidence.**
   - `pass` is true only when no sampled frame failed and the shot is not underfilled.
   - `bounds` is the union of projectable subjects in normalized L/B/R/T order (`null` when no sampled frame projects a box).
   - `fill` is the larger of the fractions of safe width and height used by the union; `underfilled` reports a `min_fill` failure even when no individual frame clips.
   - `failed_count` counts failing frames; `failures` lists the first 20 with `frame`, `issues`, and `bounds`. Issue names are the offending edges (`left`, `bottom`, `right`, `top`) or depth problems: `near_clip`, `far_clip`, `behind` (a point at or behind a perspective camera has no valid screen rectangle).
   - `tightest_frames` maps each edge (`left`, `bottom`, `right`, `top`) to the sampled frame whose projected sample sits closest to that edge, or `null` when nothing projects. Render those frames plus the first and last frame.
   - Read `warnings`: subjects hidden for rendering, render border enabled, or timeline camera markers each change how to interpret the result.
3. **Sample frames deliberately.** Use sparse sampling (`1-96:4`) to iterate layout, then `--frames 1-96` (or the full shot) when every frame must pass. Check each shot separately across camera cuts.
4. **Fit a new static camera when needed.** Choose a fresh `create` name, lens, azimuth, elevation, and safe rectangle; add `activate=True` (CLI `--activate`) to set it as the render camera. Without `activate`, the new camera is linked and fitted but the original `scene.camera` stays active. The solver places the camera from the combined sampled bounds and sets `dof.focus_distance`, `clip_start`, and `clip_end` to cover the subject; for `ORTHO` it sets `ortho_scale` from the delivery aspect ratio.
5. **Tighten the fit with `vertices=True` when boxes are too loose.** Round or rotating meshes waste space in empty box corners; vertex mode projects evaluated mesh vertices (including loose vertices) and samples motion twice when creating a camera. It requires evaluated mesh vertices on every subject, so bake time-dependent geometry first.
6. **Enforce minimum size.** Set `min_fill` (for example `0.9`) when passing edges is not enough; the result marks `underfilled=true` and `pass=false` even if no frame clips. To enforce a specific width, compute `(bounds[2] - bounds[0]) / (safe[2] - safe[0])` yourself.
7. **Use orthographic when flat elevations are required.** `projection="ORTHO"` solves scale from the delivery aspect ratio; `camera_frame` rejects panoramic cameras because their projection is non-linear.
8. **Render the evidence frames.** Render `tightest_frames` plus first and last frame and inspect them. Projected bounds do not test occlusion, cuts, blur, render-only geometry, particles, instances, or render borders.

## Depth of Field

Enable depth of field on the camera data, focus on the important surface (or set an explicit distance), and control blur strength with the f-stop:

```python
import bpy

cam = bpy.data.objects["CAM-hero"]
dof = cam.data.dof
dof.use_dof = True
dof.focus_object = bpy.data.objects.get("GEO-hero")  # None -> focus_distance is used
dof.focus_distance = 3.2                              # metres
dof.aperture_fstop = 2.8
dof.aperture_blades = 7
result = {"dof": dof.use_dof, "fstop": dof.aperture_fstop, "focus": dof.focus_distance}
```

- When `focus_object` is set, it overrides `focus_distance`; set `focus_object = None` to drive focus manually by distance.
- `focus_object` focuses on the object's origin, which may not lie on the visible surface (especially for multi-part meshes or geometry offset from its origin). Use an Empty or explicit `focus_distance` when that happens.
- Depth of field depends on real-world scene scale, lens focal length, and sensor width; confirm scene units before tuning f-stop.

| f-stop | Depth of field | Use |
|---|---|---|
| f/1.2 | Razor thin | Macro, dreamy hero portraits |
| f/2.0 | Very shallow | Product hero, character close-up |
| f/2.8 | Shallow | Standard portrait |
| f/4.0 | Moderate | Two subjects in frame, both sharp |
| f/5.6 | Medium | Group portraits, subject with environment context |
| f/8.0 | Deep | Landscape, "everything sharp" |
| f/16+ | Very deep | Architecture, technical product photography |

- Lower f-numbers increase blur quickly (every stop wider roughly doubles blur intensity); pick the widest aperture that still keeps the important surface sharp.
- Compare a sharp render with the depth-of-field version, especially around branding, transparent edges, small fasteners, eyes, and hair. DoF adds render cost, so set focus and f-stop at preview resolution before final renders.

## Camera Creation and Reuse

- **Naming:** `CAM-<purpose>` (for example `CAM-hero`, `CAM-orbit`, `CAM-establish`, `CAM-product`); avoid renaming existing cameras.
- **Link explicitly:** create camera data with `bpy.data.cameras.new`, create the object, link it to the collection, then set `scene.camera` when it should render.
- **Set clip range for the scene scale.** `clip_end` defaults to 1000 m, which clips large ground planes; raise it (for example 6000 m for a 3000 m ground plane). For close-ups and macro work set a small `clip_start` (0.01 m).
- **Reuse by copying, not mutating a shared camera:** for another shot, create a new camera or copy `data.copy()` / `cam.copy()`, link the copy, and activate it. Keep an existing rigged or tracked camera intact.
- **Preserve tracked/rigged cameras:** audit them first and adjust controls or framing in the source rig only when requested. For a new camera, aim with a `TRACK_TO` constraint instead of manual Euler tuning:

```python
import bpy

cam = bpy.data.objects["CAM-hero"]
target = bpy.data.objects["GEO-hero"]
empty = bpy.data.objects.get("Empty-camera_target")
if empty is None:
    empty = bpy.data.objects.new("Empty-camera_target", None)
    bpy.context.collection.objects.link(empty)
empty.location = target.matrix_world.translation.copy()

track = cam.constraints.new("TRACK_TO")
track.name = "Aim"
track.target = empty
track.track_axis = "TRACK_NEGATIVE_Z"
track.up_axis = "UP_Y"

cam.data.clip_start = 0.01
cam.data.clip_end = 6000.0   # default 1000 clips large ground planes
bpy.context.scene.camera = cam
result = {"camera": cam.name, "aim": track.target.name, "clip_end": cam.data.clip_end}
```

- **Multiple cameras:** `scene.timeline_markers` with `marker.camera` assigned switch the render camera at those frames. `camera_frame` checks one camera throughout and emits a warning when camera markers exist, so audit each shot separately.
- **Fit before DoF:** `camera_frame --create` sets `dof.focus_distance` to the fitted camera distance, so apply custom focus/DoF settings after fitting.

## Animated Cameras

Decide what moves. For a product look-dev loop where the camera, lights, and backdrop orbit a stationary asset, prefer the `turntable.py` rig in [lighting-guide.md](./lighting-guide.md). For camera-only moves:

### Orbit (10 s turntable, 240 frames at 24 fps)

1. Create an Empty pivot at the target's world location.
2. Parent the camera to the pivot, position it with a local offset, and tilt it toward the target (or add a `TRACK_TO` constraint).
3. Keyframe the pivot's Z rotation from 0 to `2π` with keys at frame 1 and frame `N+1`; frame `N+1` equals frame 1, so the loop has no duplicate pose.
4. Set linear interpolation on the pivot's Z F-curve. In 5.3 actions are layered/slotted: `action.fcurves` is gone, so read curves through the channelbag for the action slot.

```python
import math
import bpy
from bpy_extras import anim_utils

target = bpy.data.objects["GEO-hero"]
pivot = bpy.data.objects.new("CAM-pivot", None)
pivot.location = target.matrix_world.translation.copy()
bpy.context.collection.objects.link(pivot)

data = bpy.data.cameras.new("CAM-orbit")
data.lens = 50.0
cam = bpy.data.objects.new("CAM-orbit", data)
bpy.context.collection.objects.link(cam)
cam.parent = pivot
cam.location = (0.0, -5.0, 0.5)
cam.rotation_euler = (math.radians(85), 0.0, 0.0)
bpy.context.scene.camera = cam

frames = 240
pivot.rotation_euler = (0.0, 0.0, 0.0)
pivot.keyframe_insert("rotation_euler", index=2, frame=1)
pivot.rotation_euler = (0.0, 0.0, math.tau)
pivot.keyframe_insert("rotation_euler", index=2, frame=frames + 1)

ad = pivot.animation_data
bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
for fc in (bag.fcurves if bag else []):
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"
bpy.context.scene.frame_start, bpy.context.scene.frame_end = 1, frames
result = {"camera": cam.name, "pivot": pivot.name, "frames": frames}
```

### Dolly, push-in, and zoom

```python
import bpy

cam = bpy.data.objects["CAM-hero"]          # add a TRACK_TO aim first if the heading must follow the subject
cam.location = (3.0, -8.0, 1.6)
cam.keyframe_insert("location", frame=1)
cam.location = (3.0, -4.0, 1.6)
cam.keyframe_insert("location", frame=120)
result = {"camera": cam.name, "keys": [1, 120]}
```

- A **push-in** (physical move toward the subject) changes perspective and feels cinematic; a **zoom** (focal length key) only crops and is associated with surveillance/news looks. Prefer push-ins or dollies for cinematic motion.
- Keep the lens constant while moving; keyframe `location` only. If the heading should stay on the subject, attach `TRACK_TO` (`TRACK_NEGATIVE_Z`, `UP_Y`) before keyframing so aim is solved automatically.
- Use linear or eased interpolation deliberately, and audit the whole range with `camera_frame` so no frame clips the subject or drifts below the ground plane.

## Validation and Render Check

1. **Projected-bounds check:** run `camera_frame` across the sampled frames; require `pass: true`, `failed_count: 0`, and (when size matters) `fill >= min_fill`.
2. **Render the tightest frames:** set `scene.camera` to the intended camera, set an explicit output filepath, and render from `execute_blender_code` (because `render_viewport_to_path`/`render_thumbnail_to_path` write into the MCP scratch directory — either trust their returned `filepath` or render directly):

```python
import os
import bpy

scene = bpy.context.scene
scene.camera = bpy.data.objects["CAM-hero"]
scene.render.filepath = r"D:\renders\framing_check.png"
bpy.ops.render.render(write_still=True)
result = {"exists": os.path.isfile(scene.render.filepath), "camera": scene.camera.name}
```

3. **Inspect the images visually:**
   - View at delivery aspect and thumbnail size first, then check focal detail at 100% (eyes, lettering, fasteners).
   - Confirm intended safe areas stay clear (copy space, captions, UI overlays) and that any intentional cropping reads cleanly.
   - Compare the sharp reference with the depth-of-field version.
   - Check occlusion, cuts, blur, render-only geometry, particles, instances, and render borders — projected bounds cannot see them.
   - Render and check every shot separately across camera cuts; preview with viewport screenshots (`get_screenshot_of_area_as_image({ area_ui_type: "VIEW_3D" })`, interactive GUI only) only for quick layout, not final acceptance.
4. **Engine and view settings:** render engine choice, resolution percentage, view transform/AgX looks, output formats, and first-render shader compilation timing live in [rendering-guide.md](./rendering-guide.md). For viewport state such as Quad View quaternion/rotation-lock behavior, see [core-workflow-guide.md](./core-workflow-guide.md).

## Common Pitfalls

- **Large ground plane clipped at distance** — camera `clip_end` defaults to 1000 m → raise `cam.data.clip_end` to cover the scene (for example `6000` for a 3000 m ground plane); `camera_frame --create` only extends `clip_end` to subject distance + size, not unrelated ground.
- **Quad View side views, rotation-lock, or pan/zoom behave unexpectedly from code** — after `bpy.ops.screen.region_quadview()`, `space.region_quadviews` holds four views (Top, Front, Right, user perspective); Lock Rotation restricts side views to Top/Front/Right, Left needs a temporary orthographic user-view quaternion `(0.5, -0.5, -0.5, -0.5)`, and scripted pan operators pass through without moving the view. Force a redraw before screenshots → see [core-workflow-guide.md](./core-workflow-guide.md) for the full Quad View quaternion, rotation-lock, redraw, and viewport-limit behavior.
- **`behind` failure or a subject with no screen rectangle** — a point sits at or behind a perspective camera → reposition or re-aim the camera; check Track-To targets, parent transforms, and animated camera keys before fitting.
- **`near_clip` or `far_clip` failure** — geometry is closer than `clip_start` or farther than `clip_end` → lower `clip_start` for close-ups/macro or move the camera back; raise `clip_end` for deep exteriors.
- **Portrait faces look distorted** — a 14–35 mm lens placed close to a person exaggerates the nose and nearest edge → use 50 mm or more, with 85 mm for flattering portraits, and step back instead.
- **Subject is blurred while the background is sharp** — depth-of-field focus landed on the background or `focus_object`'s origin is not on the visible surface → set `focus_object` to a surface at the subject or use an explicit `focus_distance`, then compare a sharp reference render.
- **Orbit camera tilts wildly or drifts off the subject** — manual per-frame camera rotation instead of an orbiting pivot / constraint → parent the camera to a pivot at the target and/or add `TRACK_TO` (`TRACK_NEGATIVE_Z`, `UP_Y`), animating only the pivot's Z rotation.
- **Camera dips below the floor during animation** — unchecked Z location keyframes → inspect the location Z curve and clamp keys above ground before re-rendering (or constrain a pivot/helper).
- **Changing focal length alone does not change perspective depth** — it only crops the frame → move the camera closer or farther (dolly/push-in) and refit; a longer lens from farther away flattens perspective for the same crop.
- **Round or rotating subject looks loose or clips despite a "pass"** — default bounding boxes overestimate non-box silhouettes and sample motion once → use `--vertices` for a tighter fit; bake time-dependent geometry first; `--vertices` requires evaluated mesh vertices and errors on non-mesh subjects.
- **Every frame passes but the subject is tiny in frame** — `pass` only checks edge clipping unless `min_fill` is set → pass `min_fill` (for example `0.9`) so underfilled shots return `underfilled=true` and `pass=false`, or compute the width fraction from `bounds` and safe width.
- **New camera is fitted but the render still uses the old camera** — `activate` was omitted → pass `activate=True` (CLI `--activate`) or assign `scene.camera` explicitly. `create` must be a fresh unique name or the tool raises.
- **Camera markers or render border make the audit lie** — markers can switch the render camera mid-shot, and `render.use_border` makes bounds refer to the full frame → the tool warns; audit each shot separately and disable render border while checking.
- **Editing a tracked/rigged camera breaks its animation** — mutating a camera that has parents, constraints, or animation keys → audit existing cameras without editing, change only the source rig controls when requested, and create a new camera or copies for another shot.
- **Time-dependent geometry moves between samples** — modifiers or simulations change across frames; the solver samples motion twice when creating → bake time-dependent geometry before fitting, and audit the full frame range when every frame must pass.
- **`camera_frame` rejects a panoramic camera** — only `PERSP` and `ORTHO` have `view_frame`-based projection math → render a manual visual review for `PANO` cameras.
- **Composition guide lines are missing from the render** — `show_composition_*` flags are viewport-only overlays → enable them for layout, never expect them in final output.
- **`focus_object` does not focus the visible surface** — focus uses the object origin, which may sit at the world origin or center of a multi-part mesh → use an Empty at the intended surface or set `focus_distance` manually (with `focus_object = None`).
- **Vertical/portrait safe areas were computed wrong** — safe coordinates are normalized with a bottom-left origin, not pixels or top-left → divide reserved pixel bars by the corresponding frame dimension (192 px of 1920 → bottom margin 0.10 → `--safe 0.05 0.10 0.95 0.95`).
- **Loop seam stutters or repeats a frame** — the orbit end key at frame `N+1` equals frame 1 and `scene.frame_end` was set to `N+1` → set `frame_end = N` and render frames `1..N`; linear interpolation keeps orbit speed constant.
- **DoF previews feel slow and waste render time** — f-stop DoF adds sampling cost → lock focus and f-stop with low-resolution preview renders before final renders.
- **Custom DoF or focus distance is overwritten by a camera fit** — `camera_frame --create` sets `dof.focus_distance` to the fitted distance and may shrink `clip_start` / grow `clip_end` → configure focus and DoF after fitting the camera.
