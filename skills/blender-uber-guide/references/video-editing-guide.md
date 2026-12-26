# Video Editing and Motion Tracking Reference Guide

Scope: assemble movies, image sequences, stills, crossfades, a title and audio into an H.264/AAC video or PNG frame sequence with the Video Sequencer (`vse_edit.py`), and feature-track or camera-solve footage in a live Clip Editor (`track_camera.py`), on Blender 5.3+.

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract, scene inspection and saving copies. For rendering a 3D shot use [rendering-guide.md](rendering-guide.md); for grading or background-plate work use [compositing-guide.md](compositing-guide.md); for animated edit targets see [cameras-guide.md](cameras-guide.md).

## Contents

- [Choose the Execution Mode](#choose-the-execution-mode)
- [Inspect Footage Before Editing](#inspect-footage-before-editing)
- [Script Map](#script-map)
- [Assemble an Edit](#assemble-an-edit)
- [Read the Result and Verify](#read-the-result-and-verify)
- [Track and Solve a Camera](#track-and-solve-a-camera)
- [VSE and Tracking API Notes](#vse-and-tracking-api-notes)
- [Common Pitfalls](#common-pitfalls)

## Choose the Execution Mode

| Task | Execution path | Why |
|---|---|---|
| Sequence rendered shots, footage, stills, music and titles; render MP4/MOV/MKV or PNG frames | `vse_edit.py` through the headless runner or MCP | Builds its own scene and can run headless |
| Track features and solve camera motion, or solve a tripod pan | `track_camera.py` imported in a live Blender GUI session | Clip Editor operators need a real window; background mode raises and the runner catalog skips it |
| Render a 3D shot or animation | [rendering-guide.md](rendering-guide.md) | Engine, sampling and output settings |
| Grade a plate or composite footage over a background | [compositing-guide.md](compositing-guide.md) | Effect stack, glare and grade |
| Hand-edit strips (retime, trim, add effects) | `bpy` in the edit scene, or a new `--scene` name for any rerun of `vse_edit.py` | `vse_edit.py` rebuilds all strips in its own scene of that name |

## Inspect Footage Before Editing

Check source frame rates, resolution, orientation, color encoding and audio before building an edit. **Inspect the file list for gaps and duplicated frame numbers** before treating a folder as one shot.

| Clip input | Recognized by `vse_edit.py` | Handling |
|---|---|---|
| Movie | Existing file ending `.mp4`, `.mov`, `.mkv`, `.avi`, `.webm`, `.m4v` or `.mxf` | Movie strip (`new_movie`); its audio is also added on channel `channel + 5` when a sound strip can be created, silently skipped when the movie has no audio stream |
| Still image | Existing file ending `.png`, `.jpg`, `.jpeg`, `.exr`, `.tif`, `.tiff`, `.webp`, `.bmp` or `.tga` | Image strip held for `--still-seconds` (minimum 1 frame) |
| Image folder | Existing directory containing at least one image file | All images in the folder, sorted by filename, appended to one image strip |
| Frame pattern | Any path containing `#`, for example `//shots/render_####.png` | Glob matches exactly that many digits per `#` run (`####` matches 4 digits), excluding thumbnails, proxies and backups with other digit counts |
| Anything else | Missing file, unknown extension or empty folder | Raises before building |

- The timeline uses an **integer** `--fps` with `fps_base = 1.0`. The tool does not retime footage. Match `--fps` to the intended timeline; for fractional rates or mixed footage, set explicit time bases and retime the sources first.
- Audio is optional per movie. There is no audio-presence probe beyond trying to create the sound strip; verify the returned clip/strip count and audio tails when sync matters.
- The edit is set to view transform `Standard` and look `None` so footage passes through without an added photographic grade. For scene-linear EXR plates, check each strip's color space instead of relying on the view transform.

## Script Map

Bundled scripts share one contract: `run(**kwargs)` returns a JSON-safe dict, and headless runs print one `@@JSON@@` record. Call them from the live MCP session inside `execute_blender_code`, or run headless through the runner.

| Script | Purpose | Runner catalog |
|---|---|---|
| `../scripts/vse_edit.py` | Build the edit scene, strips, dissolves, title and audio; render H.264/AAC video or PNG frames | Yes (`--tool vse_edit`) |
| `../scripts/track_camera.py` | Detect and track features, solve a camera, optionally build the tracking scene | **No** — skipped by the runner catalog; live GUI import only |
| `../scripts/run_in_blender.py` | Headless runner for catalog tools | — |

**MCP pattern for `vse_edit.py` (inside `execute_blender_code`):**

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import vse_edit
result = vse_edit.run(
    clips=[r"C:/shots/intro_####.png", r"C:/shots/detail/", r"C:/logo.png"],
    fps=24, resolution=(1920, 1080), crossfade=8, still_seconds=2.0,
    title="Studio Series", audio=r"C:/music.wav", audio_fade=1.5,
    out=r"C:/review/cut.mp4", render=True,
)
```

**Headless pattern for `vse_edit.py` (from a shell):**

```bash
python ../scripts/run_in_blender.py --blend project.blend --tool vse_edit -- --clips //shots/intro_####.png //shots/detail/ //logo.png --fps 24 --resolution 1920 1080 --crossfade 8 --still-seconds 2 --title "Studio Series" --audio //music.wav --audio-fade 1.5 --out //review/cut.mp4 --render --save edit.blend
```

Paths beginning with `//` resolve beside the input `.blend`; use absolute paths for an unsaved scene. No `../scripts/analysis/` helper is needed for VSE editing or tracking.

## Assemble an Edit

`vse_edit.py` builds into its own scene, so the project's 3D scenes stay untouched. `--scene` defaults to `Edit`:

- If a scene with that name exists and was not created by `vse_edit`, the tool raises `belongs to another edit. Pass a new --scene name`.
- If it was created by `vse_edit`, the tool removes every existing strip and rebuilds the edit there. Choose a **new `--scene` name** to protect an earlier cut or manual refinements.
- On every run the edit scene is configured with `fps`, `fps_base = 1.0`, `resolution` at 100%, `use_sequencer = True`, view transform `Standard` and look `None`. When the workspace exposes `sequencer_scene`, it is switched to the edit scene.

**Channel layout:**

| Channel | Contents |
|---|---|
| 1 and 2 | Clips alternating between channels: movies, stills and image sequences in argument order |
| 3 | Cross dissolves (`CROSS`) between adjacent clips, limited by available footage; `--crossfade 0` gives hard cuts |
| 4 | Optional title overlay (`TEXT` effect) at frame 1 for `--title-seconds` |
| 6 and 7 | Audio from movie clips (channel `clip channel + 5`), shifted with the clip when it overlaps |
| 8 | Music bed (`--audio`) starting at frame 1, with a fade ending at the earlier of the music or edit end |

**Build sequence:**

1. Clips are placed in argument order. The first starts at frame 1; each next clip starts at the previous clip's `right_handle`.
2. With `--crossfade > 0`, the new clip and its audio slide back by the usable overlap and a channel-3 `CROSS` effect is created between the previous and new strip. The overlap is clamped to `min(crossfade, previous_length - previous_overlap - 1, new_length - 1)`, so two dissolves never overlap on a short middle clip. `0` means a hard cut; the actual overlap placed is reported per clip as `crossfade`.
3. The title is a channel-4 `TEXT` strip named `Title` at frame 1 for `max(1, round(title_seconds * fps))` frames. Text is `--title`; font size is `max(24, resolution_y * 0.07)`; location `(0.5, 0.15)` in the lower third, horizontally centered and anchored center, with drop shadow and `ALPHA_OVER`.
4. Movie audio is added on channel `channel + 5` when the movie has an audio stream and ignored when it does not. Music (`--audio`) is a channel-8 sound strip named `Music` at frame 1, trimmed to `frame_end + 1` when longer than the edit. Its fade is `max(1, round(audio_fade * fps))` frames: volume is keyed at `1.0` at `max(1, end_music - fade)` and `0.0` at `end_music`, where `end_music` is the earlier of the music end or edit end; the property is reset to `1.0` after keying.
5. Scene range is `frame_start = 1` to `frame_end = max(right_handle) - 1` over the placed clip and dissolve strips (computed before the title and music are added; the music bed is trimmed to `frame_end + 1`). The right handle stays exclusive.

**Options (`--flag` / `run()` keyword):**

| Flag / keyword | Default | Behavior |
|---|---|---|
| `--clips` / `clips` | required | One or more movie, still, folder or `#` pattern paths in order |
| `--fps` / `fps` | `30` | Integer timeline fps; must be positive |
| `--resolution` / `resolution` | `(1920, 1080)` | Output width and height; both must be positive |
| `--crossfade` / `crossfade` | `12` | Maximum dissolve length in frames; `0` = hard cuts; must be non-negative |
| `--still-seconds` / `still_seconds` | `3.0` | Hold duration for still images; must be positive; minimum 1 frame |
| `--title` / `title` | `None` | Optional title text; omit for no title strip |
| `--title-seconds` / `title_seconds` | `3.0` | Title hold duration in seconds (minimum 1 frame) |
| `--audio` / `audio` | `None` | Optional music file path; must exist |
| `--audio-fade` / `audio_fade` | `1.0` | Music fade-out duration in seconds (minimum 1 frame) |
| `--out` / `out` | `None` | Output path: `.mp4`, `.mov` or `.mkv` selects H.264/AAC video; any other path is a PNG frame path; a trailing slash is treated as a directory |
| `--render` / `render` | `False` | Render after building; requires `out` |
| `--scene` / `scene` | `"Edit"` | Target scene name (created or rebuilt only if owned by `vse_edit`) |
| `--save` | `None` | CLI/runner only: save the editable `.blend` after success; must end `.blend`; not a `run()` parameter |

**Output and render settings:**

- **Video (`.mp4`, `.mov`, `.mkv`):** the tool sets `scene.render.image_settings.media_type = "VIDEO"` **before** `file_format = "FFMPEG"` (Blender 5.x requires this order; setting `file_format` alone leaves output misconfigured). Container is `MPEG4` for `.mp4`, `QUICKTIME` for `.mov`, `MKV` for `.mkv`; codec `H264`, `constant_rate_factor = "HIGH"`, `ffmpeg_preset = "GOOD"`; audio codec `AAC`, `audio_bitrate = 192`, `audio_channels = "STEREO"`.
- **PNG frames (any other `out`):** `media_type = "IMAGE"`, `file_format = "PNG"`; `out` is used as the frame path base.
- **Render execution:** `render=True` runs `bpy.ops.render.render(animation=True, scene=sc.name)` under a scene override and requires `out`. After a video render the written path is re-read from `scene.render.frame_path()` and returned as `out`; non-empty bytes are mandatory. For PNG output every frame in the scene range is checked for a non-empty file after rendering. With `render=False`, `out` only configures the render settings and is still returned; nothing is rendered. For long edits prefer the headless runner so rendering is not tied to the interactive MCP session.

## Read the Result and Verify

`vse_edit.run()` returns:

```text
{"ok": true, "scene": "Edit",
 "clips": [{"name": "intro_0001", "start": 1, "end": 73, "crossfade": 8},
           {"name": "detail", "start": 65, "end": 137}, ...],
 "frame_end": 264, "fps": 24, "duration_s": 11.0, "strips": 9,
 "out": "C:/review/cut.mp4", "bytes": 1843200}
```

| Field | Meaning |
|---|---|
| `ok` | Execution succeeded |
| `scene` | Edit scene name |
| `clips` | Per-clip placement: `name`, `start` (left handle, inclusive), `end` (right handle, exclusive); clips given a dissolve also include the actual `crossfade` frames |
| `frame_end` | Inclusive last frame of the edit: `max(right_handle) - 1` over the placed clip and dissolve strips, computed before the title and music are added |
| `fps` | Integer timeline fps |
| `duration_s` | `round(frame_end / fps, 3)` |
| `strips` | Total strips currently in the edit scene (clips, audio, dissolves, title, music) |
| `out` | Present when `out` was supplied; for video renders this is the actual written path |
| `bytes` | Present for rendered video; byte size of the written file |
| `saved` | Present when run through the CLI with `--save`; absolute `.blend` path |

1. **Check `clips` and `frame_end`.** The right handle is exclusive: a 24-frame shot starting at frame 1 ends at handle 25. For the visual program, subtract the actual overlap frames from the sum of clip lengths. Inspect transitions around short middle shots, the last frame and audio tails.
2. **Decode the written movie**, not just its existence or byte size: compare size and duration against `frame_end`/`fps`, check first/middle/last frames, and listen for drift, clipping or abrupt fades. `bytes > 0` only proves the file is non-empty.
3. **Check color and strip timing.** The edit deliberately uses `Standard`/`None`; verify EXR plate color space on the strips and confirm start/end handles on each clip.
4. **Keep the editable project.** `--save` saves the `.blend` separately from the rendered media; from MCP, save explicitly with `bpy.ops.wm.save_as_mainfile(filepath=..., copy=True)` because `save` is not a `run()` parameter.

## Track and Solve a Camera

**Live-only caveat:** `track_camera.py` is **excluded from the runner catalog** (`run_in_blender.py` skips `run_in_blender` and `track_camera`). `python ../scripts/run_in_blender.py --tool track_camera -- ...` returns `Unknown headless tool 'track_camera'`, and running the file directly emits an error starting `track_camera needs a live session with a window` (background mode raises instead). Clip Editor motion-tracking operators need a real Blender window: import `track_camera` inside the live GUI session, or call `run()` from `execute_blender_code` in the MCP Code Mode. Never invoke it through the headless runner or `blender -b -P`.

**Work on a copy first.** The helper mutates the movie clip's tracking state, deletes short and high-error tracks, temporarily switches the largest window area to a Clip Editor (restored in `finally`), and with `setup_scene=True` changes the scene's frame range and adds a solved camera, constraint and clip background.

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import track_camera
result = track_camera.run(clip=r"C:/shots/dolly.mp4", sensor=36, focal=35, setup_scene=False)
```

**Options (`run()` keywords):**

| Keyword | Default | Behavior |
|---|---|---|
| `clip` | required | Movie file path; missing raises `ValueError` |
| `sensor` | `None` | Camera sensor width in mm; applied before `focal` |
| `focal` | `None` | Lens focal length in mm; when omitted, the solver is allowed to refine focal length automatically |
| `threshold` | `0.3` | Feature detection threshold passed to `clip.detect_features` |
| `min_distance` | `60` | Minimum pixel distance between detected features |
| `min_frames` | `10` | Tracks shorter than this are deleted before solving |
| `max_error` | `2.0` | If the first solve is valid but error exceeds half this value, tracks above `max_error` are removed and the clip is solved again |
| `tripod` | `False` | Rotation-only solve for nodal pans; switches off keyframe selection and enables the tripod solver |
| `setup_scene` | `True` | When the solve succeeds, set the scene frame range and run the Set Up Tracking Scene operator (`bpy.ops.clip.setup_tracking_scene()`) under a Clip Editor override |

**What the solve does:**

1. Loads the clip (`bpy.data.movieclips.load(..., check_existing=True)`) and makes it the scene's `active_clip`.
2. Sets `sensor_width` first, then `focal_length` — focal length is stored in pixels, so a later sensor change rescales the mm value. Configures tracking: pattern/search sizes 21/71, motion model `Loc`, brute force and normalization on, correlation minimum 0.75, keyframe selection on unless `tripod`, automatic focal refinement when `focal` is `None`.
3. Uses the largest window area as a Clip Editor, detects features at the first and last frames (margin 16), tracks forward from the start and backward from the end, selects all markers, and deletes tracks shorter than `min_frames`.
4. Solves; if `solved` and `solve_error_px > max_error * 0.5`, deletes tracks above `max_error` and re-solves, reporting how many were removed.
5. If `solved` and `setup_scene`, sets the scene frame range to the clip range and runs the Set Up Tracking Scene operator (`bpy.ops.clip.setup_tracking_scene()`) with a Clip Editor context override; `camera` reports the scene camera name when present.

**Result:**

```text
{"ok": true, "clip": "dolly.mp4", "frames": [1, 120], "solved": true,
 "solve_error_px": 0.42, "tracks": 48, "removed_high_error": 5, "bundles": 31,
 "focal_mm": 35.0, "tripod": false, "camera": "Camera"}
```

- `warning` is added when the solve failed (hint: supply real `focal`/`sensor`, track more frames, or use `tripod=True` for pans) or when `solve_error_px` exceeds 1.0 px (expect sliding; refine tracks around keyframes).
- Read `solved`, `tracks`, `bundles` and `solve_error_px`. A low average error can conceal sliding in one region: overlay a test grid or grounded object and inspect early, middle and late frames. Verify lens distortion and rolling-shutter effects separately.
- Match the solver to the shot: normal motion solving needs parallax, static features distributed through the image and points at multiple depths; use `tripod=True` for pure rotations. Reject tracking on moving subjects or reflections.
- Set the sensor width before the focal length when known, and pass real values when known for a more stable solve.
- A solve leaves global orientation and scale ambiguous: set a floor plane with three suitable tracks, an origin and a known distance between two tracks. Use plane tracking for a sign or screen replacement when no full 3D solve is needed.
- With `setup_scene=True`, inspect the new camera, solver constraint, clip background and frame range before rendering. Do not retry Clip Editor operators in a background process. For final renders follow [rendering-guide.md](rendering-guide.md).

## VSE and Tracking API Notes

- **Strip timing:** use `left_handle`, `right_handle` and `duration`; the older final-handle names are deprecated. Strip keyframes belong to the scene's action.
- **Multitrack files:** `strips.new_movie` and `strips.new_sound` accept a stream index to select a stream from a file that contains several audio/video streams.
- **Effects depend on strips:** removing a strip can also remove connected effects (such as crossfades). Reacquire effects by name after edits.
- **Blender 5.3 VSE behavior:** `scene.tool_settings.sequencer_tool_settings.overlap_mode = "RIPPLE"` controls rippling strip overlap (alongside `"OVERWRITE"` and `"SHUFFLE"`); strips are no longer clamped to content by default (`preferences.edit.clamp_strips_by_default`). Scene strips follow their source scene's range; `sequencer.update_scene_frame_range` is deprecated.
- **Sequencer context:** in 5.x the sequencer uses `context.sequencer_scene`; the workspace property `workspace.sequencer_scene` chooses which scene the Video Sequencer shows, and `vse_edit.py` sets it when available.
- **Video output:** set `scene.render.image_settings.media_type = "VIDEO"` before `file_format = "FFMPEG"`.
- **Blender 5.3.1 corrective release:** re-evaluate tracked footage after changing tracking settings, and recheck scene-strip view-layer names against the final render.

## Common Pitfalls

- **`--tool track_camera` reports "Unknown headless tool", or running the script in background mode fails** — the runner catalog intentionally skips `track_camera` because Clip Editor operators need a live window; its `__main__` always emits an error → import `track_camera` inside the live GUI/MCP session and call `track_camera.run(...)`; never retry Clip Editor operators in a background process.
- **Tracking raises "motion tracking needs a window" or borrows the wrong area** — `_clip_area` picks the largest area by width × height of the active window; no window raises → run in interactive Blender GUI, and expect the largest area to switch briefly to Clip Editor and be restored in `finally`.
- **Focal length changes when sensor width is set, or the solve is unstable** — focal length is stored in pixels, so a later sensor change rescales the mm value; wrong intrinsics destabilize the solve → set `sensor` before `focal` (the helper does), pass real values when known, or pass `focal=None` so the solver refines focal length.
- **Solve passes on average but objects slide in one region** — low average `solve_error_px` hides regional drift; moving subjects, reflections or too few depths corrupt tracks → inspect early/middle/late frames with a test grid or grounded object, delete bad tracks and re-solve, and enable `tripod=True` only for pure rotation shots.
- **Solved scene has the wrong scale or orientation** — a camera solve leaves global orientation and scale ambiguous → build a floor plane from three suitable tracks, set an origin and a known distance between two tracks; use plane tracking for sign or screen replacement when no full 3D solve is needed.
- **`solved` is false and there is no usable camera** — not enough parallax, frames or valid tracks, missing focal/sensor data, or pan-only footage solved without tripod mode → read `warning`, give real focal/sensor, track more frames, or pass `tripod=True` for pans; check `solved` before using `setup_scene`.
- **`vse_edit` raises "belongs to another edit" or rebuild wipes manual refinements** — the target scene name exists but was not created by `vse_edit`, or it is a tool-owned scene that gets all strips removed before rebuilding → pass a new `--scene` name for a new cut; copy manual refinements into a separate scene before re-running.
- **Program duration or transitions are shorter than expected** — crossfades overlap clips and are clamped to available footage so two dissolves never overlap on a short middle clip; the right handle is exclusive → subtract actual `clips[i]["crossfade"]` values from the sum of clip lengths, read `frame_end`, and inspect transitions around short middle shots and the last frame.
- **Folder clip picks up thumbnails, proxies or extra/gapped frames, or `#` pattern matches too many files** — a folder globs every image sorted by name, and a `#` pattern matches exactly the number of digits given (e.g. `####` = 4 digits); missing or duplicate numbers change timing → inspect the folder/file list for gaps and duplicates, use exact digit patterns, and verify `clips` names/start/end.
- **Audio is missing from movie clips or the music fade ends at the wrong time** — movie audio is a separate strip on channel 6/7 and silently skipped when the movie has no audio; the music fade ends at the earlier of the music end or edit end, after the music is trimmed to the edit → supply a separate `--audio` when movie audio is absent, verify strip count and audio tails, and set `--audio-fade` accordingly.
- **Rendered video is missing or `--render` fails immediately** — `--render` requires `--out`, and Blender 5.x needs `image_settings.media_type = "VIDEO"` before `file_format = "FFMPEG"` → pass both flags, let the tool configure media type, and read the returned `out`/`bytes` (for video the written path is re-read from `render.frame_path()`, not assumed from the requested string).
- **PNG frame output writes to an unexpected path or misses frames** — any non-video `--out` is a PNG frame path base; Blender derives the final filenames during animation render → inspect the written frames and remember `vse_edit.py` checks every frame in range is non-empty after rendering.
- **Edit looks graded, washed out or wrong compared with plates** — the edit forces view transform `Standard` and look `None` for editorial pass-through; scene-linear EXR plates need correct strip color space → don't add a second grade, check strip color space for EXR, and route lighting/grade work through [compositing-guide.md](compositing-guide.md) or [rendering-guide.md](rendering-guide.md).
- **Mixed frame rates drift or play at the wrong speed** — the tool sets integer fps with `fps_base = 1.0` and never retimes clips → match `--fps` to the intended timeline; for fractional rates or mixed sources, set explicit time bases and retime/conform sources before sequencing, then verify `fps`, `duration_s` and decoded output.
- **MCP call succeeds but the editable project was not saved** — `save` is consumed by the CLI wrapper, not a `run()` parameter (`**_` swallows an extra `save=` keyword) → save with `bpy.ops.wm.save_as_mainfile(filepath=..., copy=True)` from MCP code, or pass `--save file.blend` to the headless runner.
- **Custom strip edits lose their effects or use the wrong handle properties** — removing a strip can remove connected effects, and Blender 5.x uses `left_handle`, `right_handle`, `duration` and `context.sequencer_scene` → reacquire effects by name after edits, use the 5.x handle API, and set `scene.tool_settings.sequencer_tool_settings.overlap_mode = "RIPPLE"` for rippling overlap behavior.
- **Tracking edits misbehave after changing settings or scene strips after a minor upgrade** — Blender 5.3.1 changed tracking-setting re-evaluation and scene-strip view-layer bindings → re-evaluate tracked footage after changing tracking settings and recheck scene-strip view-layer names against the final render.
