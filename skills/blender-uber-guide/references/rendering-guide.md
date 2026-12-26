# Rendering Reference Guide

Scope: the canonical render contract for Blender 5.3+ over the official Blender Lab MCP — engine selection, 5.3 EEVEE/Cycles settings, sampling and denoising, AgX color management, still/sequence/video output, the `render_batch.py` tool, and screenshot-vs-render validation.

Pairs with [core-workflow-guide.md](./core-workflow-guide.md) for the `execute_blender_code` contract and [setup-guide.md](./setup-guide.md) for MCP preflight. Framing lives in [cameras-guide.md](./cameras-guide.md), light design in [lighting-guide.md](./lighting-guide.md), surface recipes in [materials-guide.md](./materials-guide.md), post effects in [compositing-guide.md](./compositing-guide.md), and clip sequencing/encoding in [video-editing-guide.md](./video-editing-guide.md).

## Contents

- [Render Contract](#render-contract)
- [Engine Selection](#engine-selection)
- [Blender 5.3 Settings](#blender-53-settings)
- [Sampling, Denoising, and Presets](#sampling-denoising-and-presets)
- [Color Management](#color-management)
- [Resolution, Formats, and Video](#resolution-formats-and-video)
- [Render Tool: render_batch.py](#render-tool-render_batchpy)
- [Long Jobs and GPU Fallback](#long-jobs-and-gpu-fallback)
- [Screenshots vs Renders](#screenshots-vs-renders)
- [Pre-Render Checklist](#pre-render-checklist)
- [Common Pitfalls](#common-pitfalls)

Snippets run at top level inside `execute_blender_code`: assign the final dict to `result` and never use `return`. Read-only discovery uses the official MCP summary tools; rendering goes through `execute_blender_code` or the headless `run_in_blender.py` runner.

## Render Contract

A rendered image only counts as evidence when it was written to a known path and actually inspected. The canonical path from MCP is to render through `bpy` with an explicit `scene.render.filepath`:

```python
import bpy, os

scene = bpy.context.scene
scene.camera = scene.camera or next((o for o in bpy.data.objects if o.type == "CAMERA"), None)
if scene.camera is None:
    raise RuntimeError("No camera in scene — add one before rendering")
out_path = r"D:\renders\out.png"
os.makedirs(os.path.dirname(out_path), exist_ok=True)
scene.render.filepath = out_path
status = bpy.ops.render.render(write_still=True)
result = {"status": sorted(status), "exists": os.path.exists(scene.render.filepath), "file": scene.render.filepath}
```

The same call from OpenCode Code Mode wraps the Python in `String.raw` so backslashes survive:

```js
const code = String.raw`
import bpy, os
scene = bpy.context.scene
scene.camera = scene.camera or next((o for o in bpy.data.objects if o.type == "CAMERA"), None)
if scene.camera is None:
    raise RuntimeError("No camera in scene — add one before rendering")
scene.render.filepath = r"D:\renders\out.png"
bpy.ops.render.render(write_still=True)
result = {"exists": os.path.exists(scene.render.filepath)}
`;
return await tools.blender.execute_blender_code({ code });
```

Contract rules:

- **Set the camera explicitly.** `scene.camera = None` raises `Error: Cannot render, no camera`; fall back to the first `CAMERA` object only when that is the intent, otherwise raise. Camera creation, framing, and `clip_end` live in [cameras-guide.md](./cameras-guide.md).
- **Set the complete output path including the extension** before calling the operator, create parent folders first, and use `write_still=True` for a single image (`animation=True` for sequences, `write_still=False`). Use `//` only when the file is saved — it resolves beside the `.blend`; for unsaved scenes use an absolute path.
- **Check the result, not the call.** Require operator status `{'FINISHED'}`, `os.path.exists()`, non-zero bytes, and a fresh mtime. A stale file from an earlier run at the same path is not evidence; delete it or compare mtimes before re-rendering.
- **`render_viewport_to_path` and `render_thumbnail_to_path` are not viewport screenshots.** They run a normal `bpy.ops.render.render` and write into `<Blender tempdir>\blender_mcp\<basename>`, ignoring the directory you pass. Read the returned `result.filepath` (authoritative), or use the snippet above when an exact destination is required.
- **MCP timeout is 300 s.** A single frame normally finishes inside it; sequences and long CPU jobs belong in the headless runner ([Render Tool: render_batch.py](#render-tool-render_batchpy)). After a timeout, inspect the scene and output folder before retrying — never resubmit a render blindly.

Related details: preflight and screenshot quirk in [setup-guide.md](./setup-guide.md); display settings below; compositor effects before rendering in [compositing-guide.md](./compositing-guide.md).

## Engine Selection

| Engine | Identifier | Strongest for | Constraints |
|---|---|---|---|
| Cycles | `CYCLES` | Final products, archviz, indirect light, reflections, glass, volumes, caustics, accurate SSS | Path tracer; CPU always works; a GPU request probes for a supported backend and falls back to CPU |
| EEVEE | `BLENDER_EEVEE` | Fast previews, animation iteration, motion graphics, stylized / Shader-to-RGB looks | Real-time rasterizer; needs graphics support even in background; reflections/refraction are screen-space; no accurate caustics; limited volumetrics and single-bounce screen-space SSS |
| Workbench | `BLENDER_WORKBENCH` | Shape checks, playblasts, contact sheets, topology reads | Needs a graphics context; ignores shaders — cannot certify final materials, lights, or color |

Decision rules:

- Photoreal stills, hero shots, glass-rich or bounce-lit interiors → **Cycles**.
- Fast iteration, animation previews, stylized or cel looks → **EEVEE**; unknown → start with EEVEE for look-dev, switch to Cycles for finals.
- Shape/topology/contact sheets only → **Workbench**; never ship a Workbench image as a final material/lighting render.
- EEVEE tricks for missing features: screen-space reflections/refraction need reflection plane or cubemap probes and light probes for baked indirect light; glow comes from the compositor Glare node ([compositing-guide.md](./compositing-guide.md)).
- In Blender 5.3 the EEVEE identifier is `BLENDER_EEVEE`; `BLENDER_EEVEE_NEXT` raises `TypeError`.

## Blender 5.3 Settings

Dynamic enum introspection is unreliable: `scene.render.engine`, `scene.view_settings.view_transform`, and `look` report only `["NONE"]` (or a single item) through `bl_rna.properties[...].enum_items` even when other identifiers assign fine. Set enum values directly inside `try/except` and let the error message list accepted values:

```python
import bpy

scene = bpy.context.scene
for owner, prop, value in ((scene.render, "engine", "BLENDER_EEVEE"),
                           (scene.view_settings, "view_transform", "AgX"),
                           (scene.view_settings, "look", "AgX - Medium High Contrast")):
    try:
        setattr(owner, prop, value)
    except TypeError as exc:   # invalid identifier; message lists accepted values
        raise ValueError(f"{prop}={value!r} rejected: {exc}") from None
result = {"engine": scene.render.engine, "view": scene.view_settings.view_transform,
          "look": scene.view_settings.look}
```

The dedicated engine snippets below assign only verified 5.3 literals (`BLENDER_EEVEE`, `CYCLES`), which are known-good and need no probe.

### EEVEE 5.3 properties

| Property | Factory value | Values / purpose |
|---|---|---|
| `scene.eevee.taa_render_samples` | `64` | Final render samples; preview preset 16, final 128, product 256 |
| `scene.eevee.taa_samples` | `16` | Viewport samples |
| `scene.eevee.use_raytracing` | `False` | Enable ray-traced reflections/refraction (`render_batch`: preview off, final/product on) |
| `scene.eevee.ray_tracing_method` | `'SCREEN'` | `'SCREEN'` or `'PROBE'` |
| `scene.eevee.use_shadows` | `True` | Shadow toggle |
| `scene.eevee.shadow_ray_count` | `1` | Shadow rays per sample |
| `scene.eevee.shadow_step_count` | `6` | Shadow ray-march steps |
| `scene.eevee.use_fast_gi` | `True` | Fast GI approximation for indirect light / AO |
| `scene.eevee.fast_gi_method` | `'GLOBAL_ILLUMINATION'` | `'GLOBAL_ILLUMINATION'` or `'AMBIENT_OCCLUSION_ONLY'` |
| `scene.eevee.shadow_resolution_scale` | `1.0` | Shadow-map resolution scale |

`use_gtao`, `use_bloom`, `use_ssr`, and `use_ssr_refraction` do **not** exist on `scene.eevee` in 5.3. Use `use_raytracing` / `use_fast_gi` / the shadow fields above, and add glow with compositor Glare. Related AO distance (`view_layer.eevee.ambient_occlusion_distance`) and other 5.3 renames are listed in [core-workflow-guide.md](./core-workflow-guide.md#materials-and-rendering).

```python
import bpy

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
eevee = scene.eevee
eevee.taa_render_samples = 64        # final; preview 16, product 256
eevee.taa_samples = 16               # viewport
eevee.use_raytracing = True
eevee.ray_tracing_method = "SCREEN"  # or "PROBE"
eevee.use_shadows = True
eevee.shadow_ray_count = 1
eevee.shadow_step_count = 6
eevee.use_fast_gi = True
eevee.fast_gi_method = "GLOBAL_ILLUMINATION"   # or "AMBIENT_OCCLUSION_ONLY"
eevee.shadow_resolution_scale = 1.0
result = {"engine": scene.render.engine, "samples": eevee.taa_render_samples,
          "raytracing": eevee.use_raytracing}
```

### Cycles 5.3 properties

| Property | Factory value | Notes |
|---|---|---|
| `scene.cycles.device` | `'CPU'` | `'CPU'` or `'GPU'`; `render_batch --device GPU` probes and falls back to CPU |
| `scene.cycles.samples` | `4096` | Maximum samples; always pair with adaptive sampling and a deliberate value |
| `scene.cycles.use_adaptive_sampling` | `True` | Allocates samples per pixel until the noise threshold is met |
| `scene.cycles.adaptive_threshold` | `0.01` | Lower = cleaner/slower (final `0.01`, draft `0.05`) |
| `scene.cycles.adaptive_min_samples` | `0` | Minimum samples before adaptive stopping |
| `scene.cycles.use_denoising` | `True` | Denoise production renders |
| `scene.cycles.denoiser` | `'OPENIMAGEDENOISE'` | Universal CPU denoiser; `'OPTIX'` on supported NVIDIA RTX |
| `scene.cycles.max_bounces` | `12` | Total light-path bounces |
| `scene.cycles.diffuse_bounces` | `4` | Raise for bright bounce-lit interiors (`8`) |
| `scene.cycles.glossy_bounces` | `4` | Raise for mirror corridors (`8`) |
| `scene.cycles.transmission_bounces` | `12` | Raise to `16+` for glass/water |
| `scene.cycles.volume_bounces` | `0` | Raise to `4+` for fog/smoke |
| `scene.cycles.transparent_max_bounces` | `8` | Stacked alpha / foliage |
| `scene.cycles.denoising_input_passes` | `'RGB_ALBEDO_NORMAL'` | Also `'RGB'`, `'RGB_ALBEDO'` |

Not every Cycles property from older recipes exists: for example `scene.cycles.denoising_use_animation` is absent in 5.3. Guard optional settings with `hasattr(owner, prop)` before assigning.

```python
import bpy

scene = bpy.context.scene
scene.render.engine = "CYCLES"
cy = scene.cycles
cy.device = "GPU"          # use "CPU" when no supported GPU is available
cy.samples = 256
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.01
cy.adaptive_min_samples = 32
cy.use_denoising = True
cy.denoiser = "OPENIMAGEDENOISE"   # "OPTIX" on supported NVIDIA RTX
cy.max_bounces = 12
cy.transmission_bounces = 16       # glass-rich scenes; factory default is 12
result = {"engine": scene.render.engine, "device": cy.device, "samples": cy.samples}
```

For a raw MCP Cycles GPU run, configure `bpy.context.preferences.addons["cycles"].preferences` (`compute_device_type`, `devices[].use`, `has_active_device()`) or let `render_batch --device GPU` perform the probe: it tries `OPTIX`, `CUDA`, `HIP`, `METAL`, `ONEAPI` in order, falls back to CPU, restores preferences afterwards, and reports the chosen backend as `device`.

## Sampling, Denoising, and Presets

| Scene type | Cycles samples | Why |
|---|---|---|
| Outdoor, direct sun | `64–128` | Mostly direct light, low noise |
| General product / portrait | `256` | Standard quality |
| Indoor with bounce light | `512` | More indirect light = more noise |
| Caustics, glass, complex SSS | `1024–2048` | Hardest to converge |
| Final hero shot | `1024` + denoise | Polish |

- **Always pair high sample counts with adaptive sampling and denoising.** `256` samples + denoise visually rivals far higher raw counts; `4096` samples without denoise burns hours for little gain.
- **Denoisers:** `OPENIMAGEDENOISE` (OIDN) runs on CPU on every platform and is the safe default; `OPTIX` is fastest on NVIDIA RTX. Turn denoising off when grain is intentional (cel/stylized, halftone or pencil textures) and inspect thin moving features for smearing/flicker on animation.
- **Chase the cause of noise before adding samples:** larger light sources or more diffuse paths for a noisy indirect corner, more transmission bounces for glass, test clamping on a copy and compare lost highlights. Inspect denoised fine edges and motion for smearing.

`render_batch.py` presets (applied per engine; `--samples` overrides the sample count):

| Preset | Cycles | EEVEE | Resolution percentage | Other |
|---|---|---|---|---|
| `preview` | 64 samples, adaptive threshold `0.05`, denoise on | `taa_render_samples=16`, `use_raytracing=False` | `50` | Fast look-dev proof |
| `final` | 512 samples, `0.01`, denoise on | `taa_render_samples=128`, `use_raytracing=True` | `100` | Production stills/sequences |
| `product` | 1024 samples, `0.005`, denoise on | `taa_render_samples=256`, `use_raytracing=True` | `100` | `film_transparent=True` (alpha) |

Performance knobs when renders are slow:

```python
import bpy

scene = bpy.context.scene
scene.render.resolution_percentage = 50          # half-res proofs; keep aspect
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.05           # draft threshold
scene.cycles.max_bounces = 8                     # lower paths first, not samples first
scene.render.use_simplify = True                 # cap modifier cost in renders
scene.render.simplify_subdivision = 1
scene.render.simplify_subdivision_render = 2
scene.render.use_persistent_data = True          # animation: reuse mesh data between frames
result = {"percent": scene.render.resolution_percentage, "simplify": scene.render.use_simplify}
```

Test consecutive Cycles frames before enabling persistent data, and check [core-workflow-guide.md](./core-workflow-guide.md#531-corrective-release-checks) for 5.3.1 regression re-checks (persistent-data frames, volumes).

## Color Management

`scene.view_settings` applies the display transform at output; it is not a compositor effect. Keep scene data linear and choose the transform that matches the destination:

| View transform | Use for | Notes |
|---|---|---|
| `AgX` | Photographic stills and animation (default) | Smooth highlight roll-off, resists oversaturation |
| `Khronos PBR Neutral` | Product/color-review renders | Neutral hue and saturation for material checks |
| `Standard` | Display-referred graphics, matte-painting or UI-style output | Clips photographic highlights — do not use for photographic finals without checking highlights |
| `False Color` | Exposure debugging | Diagnostic only |

AgX looks: `'None'`, `'AgX - Base Contrast'`, `'AgX - Medium High Contrast'`, `'AgX - High Contrast'`, `'AgX - Punchy'` are valid (also `'AgX - Very High Contrast'`, `'AgX - Medium Low Contrast'`, `'AgX - Very Low Contrast'`). The bare `'Medium High Contrast'` is **invalid** — looks need the `AgX - ` prefix. The default view transform is `'AgX'`.

```python
import bpy

scene = bpy.context.scene
view = scene.view_settings
try:
    view.view_transform = "AgX"
    view.look = "AgX - Medium High Contrast"   # or "AgX - High Contrast", "AgX - Punchy", "AgX - Base Contrast"
except TypeError as exc:
    raise ValueError(f"color management rejected: {exc}") from None
view.exposure = 0.0   # stops; +1 doubles linear RGB
view.gamma = 1.0
result = {"view": view.view_transform, "look": view.look, "exposure": view.exposure}
```

- Match the destination OCIO transform and look; `look` and `view_transform` are dynamic enums, so set them in `try/except` as above (introspection reports only `["NONE"]`).
- Never use `Standard` for photographic output — bright emitters blow out and colors go neon. Grade on top of AgX, not Standard.
- Keep the same display transform across comparison renders; changing view/look between "before" and "after" invalidates the comparison.
- For EXR/plate handoff keep scene-linear data unconverted and apply the display transform once at the end ([compositing-guide.md](./compositing-guide.md#render-passes-aovs-and-exr-handoff)).

## Resolution, Formats, and Video

| Setting | Delivery value | Notes |
|---|---|---|
| `scene.render.resolution_x`, `resolution_y` | Final pixel dimensions, e.g. `1920`, `1080` | Keep the delivery aspect ratio during previews |
| `scene.render.resolution_percentage` | `100` | Use `50` (not a changed `x/y` ratio) for previews; effective size is `int(x * pct / 100)` |
| `scene.render.pixel_aspect_x`, `pixel_aspect_y` | `1.0`, `1.0` | Square pixels unless delivering anamorphic; changing it distorts framing |
| `scene.render.fps`, `fps_base` | e.g. `24`, `1.0` | Frame rate for animation and movie output |
| `scene.render.film_transparent` | `False` (set `True` for alpha) | Transparent background needs PNG/EXR with alpha |
| `scene.render.use_file_extension` | `True` | Keeps the extension from `file_format`/`filepath` |

Movie output requires even dimensions after applying `resolution_percentage`; `render_batch` rejects odd sizes. Keep delivery previews at the same aspect ratio as the final — crop with a render border instead of changing `resolution_x`/`resolution_y`.

| Intent | `media_type` | `file_format` | Notes |
|---|---|---|---|
| PNG still / sequence | `IMAGE` | `PNG` | `color_mode` `RGB`/`RGBA`, `color_depth` `8`/`16`; `RGBA` + `film_transparent` for alpha |
| JPEG preview | `IMAGE` | `JPEG` | Lossy, no alpha; never a final or grading source |
| Single-layer EXR | `IMAGE` | `OPEN_EXR` | Half-float with `color_depth='16'`, `exr_codec='ZIP'`; scene-linear |
| Multilayer EXR (all passes) | `MULTI_LAYER_IMAGE` | `OPEN_EXR_MULTILAYER` | Enable passes before rendering; inspect channel list |
| MP4 preview | `VIDEO` | `FFMPEG` | `ffmpeg.format='MPEG4'`, `ffmpeg.codec='H264'`, `ffmpeg.constant_rate_factor='HIGH'` |
| WebM preview | `VIDEO` | `FFMPEG` | `ffmpeg.format='WEBM'`, `ffmpeg.codec='AV1'` |

**`media_type` must be set before `file_format`.** With `media_type='IMAGE'` the format enum excludes `FFMPEG`, so assigning `file_format='FFMPEG'` directly raises `TypeError`; for stills, set `media_type='IMAGE'` before `PNG`/`JPEG`/`OPEN_EXR`. Assigning a format may reset other image settings, so configure `color_mode`, `color_depth`, and `exr_codec` after the format.

Still output configuration:

```python
import bpy

scene = bpy.context.scene
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1.0
images = scene.render.image_settings
images.media_type = "IMAGE"       # always before file_format
images.file_format = "PNG"
images.color_mode = "RGBA"
images.color_depth = "16"
scene.render.film_transparent = True
result = {"res": [scene.render.resolution_x * scene.render.resolution_percentage // 100,
                  scene.render.resolution_y * scene.render.resolution_percentage // 100],
          "format": [images.media_type, images.file_format]}
```

Sequence output (resumable PNG frames):

```python
import bpy

scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 240
scene.render.fps = 24
images = scene.render.image_settings
images.media_type = "IMAGE"
images.file_format = "PNG"
scene.render.filepath = r"D:\renders\anim\frame_"   # -> frame_0001.png, frame_0002.png, ...
scene.render.use_overwrite = False     # resume without redoing finished frames
scene.render.use_persistent_data = True
bpy.ops.render.render(animation=True)
result = {"frames": [scene.frame_start, scene.frame_end], "fps": scene.render.fps}
```

Video output note: direct video is for short previews. Prefer PNG/EXR sequences for long work, then encode (resume missing frames, re-encode without re-rendering; encoding and audio live in [video-editing-guide.md](./video-editing-guide.md)). When writing video from `bpy`, set `media_type='VIDEO'` **before** `file_format='FFMPEG'`, then set `ffmpeg.format`, `ffmpeg.codec`, and `ffmpeg.constant_rate_factor`:

```python
import bpy

scene = bpy.context.scene
images = scene.render.image_settings
images.media_type = "VIDEO"        # 5.3 requires VIDEO before FFMPEG
images.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "HIGH"
scene.render.filepath = r"D:\renders\turntable.mp4"
scene.frame_start, scene.frame_end = 1, 120
movie = scene.render.frame_path()      # read back the path Blender writes for movies
bpy.ops.render.render(animation=True)
result = {"format": [images.media_type, images.file_format], "movie": movie}
```

Always decode a delivered movie (frame count, dimensions, playback timing) and verify the file at delivery scale — the presence of an old file at the path is not evidence. A movie pattern such as `cut_####` expands to the frame range (`cut_1-120.mp4`) in `render_batch`.

## Render Tool: render_batch.py

| Script | Purpose | MCP call | Headless call |
|---|---|---|---|
| [`../scripts/render_batch.py`](../scripts/render_batch.py) | Render stills or sequences with preview/final/product presets, per-camera batches, region crops, PNG/JPEG/EXR/EXR_MULTI/MP4/WEBM output; restores scene settings afterwards | `sys.path.insert(0, r"<skill-dir>/scripts"); import render_batch; render_batch.run(**kwargs)` | `python ../scripts/run_in_blender.py --blend shot.blend --tool render_batch -- ...` |

```python
import sys

scripts = r"<skill-dir>/scripts"
if scripts not in sys.path:
    sys.path.insert(0, scripts)
import render_batch

result = render_batch.run(
    engine="CYCLES", preset="preview", res=(1920, 1080), percent=100,
    samples=24, frames="1", region=(0.25, 0.25, 0.75, 0.75),
    out="//review/detail.png",
)
```

Options (query exact schema with `--tool render_batch -- --help`):

| CLI flag | `run()` keyword | Default | Meaning |
|---|---|---|---|
| `--engine` | `engine` | current `scene.render.engine` | `CYCLES`, `BLENDER_EEVEE`, or `BLENDER_WORKBENCH` |
| `--preset` | `preset` | `preview` | `preview`, `final`, or `product` (see preset table above) |
| `--res W H` | `res` | scene resolution | Output resolution in pixels before percentage |
| `--percent N` | `percent` | preset value | Resolution percentage `1–100` |
| `--samples N` | `samples` | preset value | Override Cycles samples or EEVEE `taa_render_samples` |
| `--format` | `format` | `PNG` | `PNG`, `JPEG`, `EXR`, `EXR_MULTI`, `MP4`, `WEBM` |
| `--frames` | `frames` | current frame | `1,24,48` or ranges `1-120`, stride `1-120:12` (includes last frame) |
| `--cameras A B` | `cameras` | `scene.camera` | Render several named cameras; camera name is prefixed to output names |
| `--out` | `out` | `//render/####` | Literal filename for one image, `####` pattern, or prefix/directory |
| `--view`, `--look` | `view`, `look` | scene values | Override view transform / look (e.g. `AgX`, `"AgX - Punchy"`) |
| `--transparent` | `transparent` | preset value | Set `film_transparent` |
| `--device GPU\|CPU` | `device` | `GPU` | Cycles device request; probes and falls back to CPU |
| `--region L B R T` | `region` | none | Normalized crop from the lower left; stills only (PNG/JPEG/single-layer EXR) |

Result keys:

| Key | Meaning |
|---|---|
| `ok` | `true` when the job completed and files were written |
| `engine` | Engine actually used |
| `frames_per_camera` | Number of frames sampled per camera |
| `device` | Cycles only: backend chosen by the probe (`OPTIX`/`CUDA`/`HIP`/`METAL`/`ONEAPI`/`CPU`) |
| `res` | Output dimensions after percentage (for `region`, the cropped first file) |
| `full_res` | `region` only: full-frame resolution before cropping |
| `region` | `--region` only: requested normalized crop `[left, bottom, right, top]` |
| `view` | View transform in effect |
| `files` | Absolute paths of written files, in render order |
| `sec_per_image` | Average wall seconds per image |
| `warning` | Present when an option conflicts with the request (e.g. JPEG/FFMPEG does not deliver alpha) |

Behaviour and failure checks:

- **Presets and restoration:** applies preset samples/percentage/transparency for the chosen engine, then restores the previous engine, resolution, percentage, `film_transparent`, filepath, extension flag, frame range, current frame, camera, color management view/look, image settings (`media_type`, format, color mode, depth, EXR codec), FFmpeg settings, and Cycles compute selection when the job ends. Read the JSON rather than assuming only the files changed.
- **Strict verification:** raises (returns `{"ok": false, "error": ...}`) if the render did not finish, the file is missing/empty, or an existing file's mtime did not change; also rejects duplicate output paths, non-contiguous or negative movie ranges, odd movie dimensions, invalid camera names/duplicates, bad percent/sample values, and invalid `region` input.
- **Paths:** `//` resolves relative to the input `.blend`; parent directories are created. A single still can use a literal filename (`//review/hero.png`); otherwise a `####` pattern or prefix generates numbered frames. Multi-camera outputs include the cleaned camera name (`Front_shot_0001.png`).
- **Region detail:** `--region LEFT BOTTOM RIGHT TOP` uses normalized coordinates from the lower left (`0.25 0.25 0.75 0.75` = middle half on both axes at 1:1). It renders only that part of the existing camera view at the intended pixel size (use `--percent 100`, same engine/exposure as the final), sets and restores the render border, and reports `full_res` and the first crop size in `res`. Allow extra margin for filtering/denoising; judge edge-dependent compositor effects on a full render.
- **Transparency:** `--transparent` or the `product` preset sets `film_transparent`; confirm the format carries alpha (PNG RGBA or EXR). JPEG/FFMPEG return a `warning` that alpha is not delivered.

Examples (paths after `--` are tool arguments):

```powershell
# Fast EEVEE proof
python ../scripts/run_in_blender.py --blend shot.blend --tool render_batch -- --engine BLENDER_EEVEE --preset preview --frames 1 --out //review/proof_####
# Cycles preview proof at sparse frames
python ../scripts/run_in_blender.py --blend shot.blend --tool render_batch -- --engine CYCLES --preset preview --samples 16 --res 1920 1080 --frames 1,24,48 --out //review/shot_####
# Detail crop at 1:1 delivery pixels
python ../scripts/run_in_blender.py --blend shot.blend --tool render_batch -- --engine CYCLES --res 1920 1080 --percent 100 --samples 24 --frames 1 --region 0.25 0.25 0.75 0.75 --out //review/detail.png
# Multilayer EXR for two cameras
python ../scripts/run_in_blender.py --blend shot.blend --tool render_batch -- --engine CYCLES --preset final --format EXR_MULTI --cameras Front Side --frames 1 --out //layers/shot_####
# Short MP4 preview (even dimensions required after --percent)
python ../scripts/run_in_blender.py --blend shot.blend --tool render_batch -- --preset preview --format MP4 --frames 1-120 --out //review/turntable.mp4
```

Inspect returned files at delivery scale before trusting them: silhouette, contact shadows, focus, noise, highlights, and alpha. Render a representative moving frame and the most expensive shot before committing to a long job.

## Long Jobs and GPU Fallback

A Cycles GPU request falls back to CPU when the probe finds no supported backend (`device: "CPU"` in the result). Check `device` on a proof before starting a long job:

- Render one representative frame at final settings (final samples, `--percent 100`) and multiply `sec_per_image` by the frame count. Report the estimate before starting a long CPU render.
- Before sending work to a farm or cloud service, show the user the expected time and cost and get approval. Test about 10 consecutive frames there and re-estimate the full range from them.
- Send a packed copy saved under a new name (`bpy.ops.file.pack_all()` then save a copy), never the original `.blend`; verify linked libraries and caches travel with it and keep API keys out of the scene, scripts, and logs.
- Prefer the headless runner for sequences: one process per invocation. Renders report `ok` and `files`, not a `pass` flag, so don't add `--require-pass`; inspect `ok` and `files` instead. Keep MCP calls under the 300 s client timeout by chunking frames into short jobs.

## Screenshots vs Renders

| | Viewport screenshot | Render |
|---|---|---|
| Tools | `get_screenshot_of_window_as_image({})`, `get_screenshot_of_area_as_image({ area_ui_type: "VIEW_3D" })`, `get_screenshot_of_window_as_json({})` | `execute_blender_code` with `bpy.ops.render.render(write_still=True)`; `render_viewport_to_path` / `render_thumbnail_to_path` (scratch directory); `render_batch.py` |
| Environment | Interactive Blender GUI only; `bpy.app.background` is rejected | GUI or headless (`blender -b`) |
| Shows | Viewport state, UI/overlays/gizmos, Solid/Material Preview shading, Quad View quadrants | Scene camera through the chosen engine, color management, and compositor |
| Limits | Screenshot downscaling and return-value limits: see Tool Contract in [core-workflow-guide.md](./core-workflow-guide.md#tool-contract) | Takes render time; the first EEVEE render is slow; long jobs can exceed the 300 s MCP timeout |
| Use for | UI/panel state, model shape, quick layout checks | Materials, lighting, color management, compositing, delivery acceptance, headless validation |

- **Screenshots require the interactive GUI.** In background/headless mode only renders are available; never treat an unavailable GUI capture as a successful visual check. Screenshot/Quad View mechanics and message-limit behavior live in [core-workflow-guide.md](./core-workflow-guide.md#tool-contract).
- **Prefer a render over a screenshot when judging look.** Viewport shading is not the final render; compositor effects, film transparency, and exact color management only appear in a render. Judge screenshots by the attached image, not by the JS return value.
- **Render validation checklist:** inspect the actual file at delivery scale for silhouette, contact shadows, focus, noise, highlights, and alpha; confirm expected dimensions; check a representative moving frame and the most expensive shot; decode delivered movies (frame count, dimensions, timing). Surface-level "the file exists" is not acceptance — see [core-workflow-guide.md](./core-workflow-guide.md#visual-validation-checkpoint).
- **Multi-angle Workbench contact sheets** (headless-safe) use `review_shots.py`; see [asset-qa-guide.md](./asset-qa-guide.md).

## Pre-Render Checklist

1. **Camera and frame:** `scene.camera` set; frame/range/fps correct; camera framing audited ([cameras-guide.md](./cameras-guide.md)).
2. **Resolution and aspect:** `resolution_x/y` at delivery aspect, `resolution_percentage=100` for delivery (50 for proofs), square pixel aspect, even dimensions for movies.
3. **Format and path:** `media_type` then `file_format`, color mode/depth (RGBA/16-bit for alpha or grading), `scene.render.filepath` with extension and existing parent folder.
4. **Engine and sampling:** engine selected for the job (`BLENDER_EEVEE`/`CYCLES`/`BLENDER_WORKBENCH`), samples/adaptive/denoise set, Cycles `device` checked.
5. **Color management:** `view_transform` (`AgX` default), valid `AgX - ...` look set in `try/except`, exposure/gamma as intended.
6. **Compositing:** effect stack inspected, `scene.render.use_compositing` on when needed, effects enabled for render, File Output paths checked ([compositing-guide.md](./compositing-guide.md)).
7. **Proof first:** render one frame (or a region), inspect the image file, and measure `sec_per_image` before a long sequence.
8. **Report evidence:** state the engine, resolution, files actually written, and which checks were performed.

## Common Pitfalls

- **`render_viewport_to_path` or `render_thumbnail_to_path` writes somewhere other than the directory you passed** — despite their names they run a normal `bpy.ops.render.render` and write into `<Blender tempdir>\blender_mcp\<basename>`, ignoring the directory argument → read the returned `result.filepath` (authoritative), or render through `execute_blender_code` with `scene.render.filepath = r"..."` then `bpy.ops.render.render(write_still=True)` and check `os.path.exists(scene.render.filepath)` (snippet in [Render Contract](#render-contract)); never inspect a stale file at the requested path.
- **Dynamic enum introspection reports only `["NONE"]`** — `bl_rna.properties[...].enum_items` for `scene.render.engine`, `scene.view_settings.view_transform`, and `look` under-reports in this context even though the values assign fine → don't validate or choose from the introspected list; set the value directly inside `try/except` and let the `TypeError` list accepted identifiers.
- **AgX look assignment fails** — bare `'Medium High Contrast'` raises `TypeError`; AgX looks need the `AgX - ` prefix → use valid tested looks `'AgX - Medium High Contrast'`, `'AgX - High Contrast'`, `'AgX - Punchy'`, `'AgX - Base Contrast'` (also `'AgX - Very High Contrast'`, `'AgX - Medium Low Contrast'`, `'AgX - Very Low Contrast'`, `'None'`), set in `try/except`; the default view transform is `'AgX'`.
- **Engine assignment fails with `BLENDER_EEVEE_NEXT` or the engine enum looks incomplete** — Blender 5.3's EEVEE identifier is `'BLENDER_EEVEE'` (the only identifier the dynamic enum introspects); `'BLENDER_EEVEE_NEXT'` raises `TypeError` → use `'BLENDER_EEVEE'`, `'CYCLES'`, or `'BLENDER_WORKBENCH'` and set them directly in `try/except`.
- **EEVEE settings from older recipes fail or silently do nothing** — `scene.eevee` in 5.3 exposes `taa_render_samples`, `taa_samples`, `use_raytracing`, `ray_tracing_method`, `use_shadows`, `shadow_ray_count`, `shadow_step_count`, `use_fast_gi`, `fast_gi_method`, `shadow_resolution_scale`; names such as `use_gtao`, `use_bloom`, `use_ssr`, `use_ssr_refraction` do not exist on `scene.eevee` in 5.3 → use the 5.3 property table in [Blender 5.3 Settings](#blender-53-settings) and get glow from compositor Glare ([compositing-guide.md](./compositing-guide.md)).
- **First EEVEE render takes ~13 s and looks like a hang** — the first render compiles shaders (~13 s observed); later renders are fast (~0.2–3 s at 720–1400 px) → it is not a hang; don't kill or resubmit it, and allow for the one-time compile before judging render speed.
- **Screenshots fail, are rejected, or return empty** — screenshot tools require an interactive Blender GUI (`bpy.app.background` is rejected), and message-limit downscaling plus `null` return values are covered under Tool Contract in [core-workflow-guide.md](./core-workflow-guide.md#tool-contract) → in background/headless mode validate with a render, and judge screenshots by the attached image.
- **Render fails with `Cannot render, no camera`** — `scene.camera` is `None` → assign the intended camera (or guard with the first `CAMERA` object and raise a clear error when none exists) before calling `bpy.ops.render.render`.
- **Output file missing, empty, or unchanged after rendering** — `write_still=True` omitted for a still, `scene.render.filepath` not set to the exact path with extension, or an old file at that path fooled the check → set the full path, call `bpy.ops.render.render(write_still=True)`, assert `{'FINISHED'}`, and verify existence/size/fresh mtime; `render_batch` raises when the written file did not change.
- **`file_format = 'FFMPEG'` raises `TypeError`** — `media_type` is still `'IMAGE'`, whose format enum excludes FFMPEG → set `scene.render.image_settings.media_type = 'VIDEO'` first, then `file_format = 'FFMPEG'`, then `ffmpeg.format`/`codec`/`constant_rate_factor`; set `'IMAGE'` before `PNG`/`EXR` for stills.
- **Direct MP4/WebM render is lost on crash or cannot be resumed** — video output encodes while rendering with no per-frame files → render a PNG/EXR sequence with `use_overwrite=False` (skip finished frames on re-run) and `use_persistent_data=True`, then encode afterwards; use direct video only for short previews with contiguous, increasing frames and even dimensions.
- **Glass renders black or interiors stay noisy** — too few transmission/diffuse bounces or over-aggressive clamping → raise `transmission_bounces` to `16+` for glass, `diffuse_bounces`/`glossy_bounces` for bright interiors, test clamping on a copy and compare lost highlights, and denoise.
- **Denoised output looks waxy or flickers on animation** — over-smoothing intentional grain or thin moving features at low samples → raise samples, inspect fine edges and motion, disable denoising when grain is part of the style, and check consecutive frames before enabling persistent data.
- **Highlights blow out and colors look neon** — view transform is `Standard` for photographic content → use `AgX` (default) and grade from there; `Standard` is for display-referred graphics only.
- **Cycles ignores the GPU request** — the device probe found no supported backend and fell back to CPU → read `device` in the `render_batch` result before estimating or launching a long job, and configure Cycles device preferences if a GPU is expected.
- **Preview render is half the expected pixel size** — `render_batch` `preview` preset renders at `50%` resolution → pass `--percent 100` (or use `final`) when checking a required pixel size and confirm `res` in the JSON.
- **`render_batch --region` rejected** — region requires a PNG, JPEG, or single-layer EXR still (not a movie or `EXR_MULTI`), normalized `left < right` and `bottom < top` within `[0, 1]`, with at least one pixel per axis → use a still format and delivery percentage, or render the full frame and crop separately.
