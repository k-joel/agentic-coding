# Stylized NPR Reference Guide

Scope: build cel-shaded toon bands, shadow tint, hard specular and rim highlights, inverted-hull outlines, Grease Pencil Line Art and engine outline normals in Blender 5.3+ with `toon_setup.py`, and remove them reversibly. Covers both a single-Sun key workflow and an EEVEE all-lights scene workflow.

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract, scene inspection and saving copies. For Principled material setup use [materials-guide.md](materials-guide.md); for light units and lookdev use [lighting-guide.md](lighting-guide.md); for render settings use [rendering-guide.md](rendering-guide.md); for post-render glow, grade or effect stacks use [compositing-guide.md](compositing-guide.md); for target export checks use [export-optimization-guide.md](export-optimization-guide.md).

## Contents

- [Pick the Target Look](#pick-the-target-look)
- [Script Map](#script-map)
- [Apply Toon Bands](#apply-toon-bands)
- [Choose a Line Treatment](#choose-a-line-treatment)
- [Verify and Remove](#verify-and-remove)
- [Common Pitfalls](#common-pitfalls)

## Pick the Target Look

Pick a target first. Check the original view transform, output material, object scale, UVs and explicit target objects before applying the look; save a working copy.

| Goal | Mode / method | Engine and notes |
|---|---|---|
| Portable toon bands in Cycles or EEVEE; matches engine toon shaders | `--lighting key` (default) | Compares shading normal `N` against one Sun direction `L` through a driver; no dependence on scene lights |
| Cast shadows and multiple lights driving the bands | `--lighting scene` | Uses Shader to RGB; render in EEVEE (`BLENDER_EEVEE`) — Shader to RGB is constant in Cycles |
| Outer contour around silhouettes | `--outline` inverted hull | Solidify `NPR_Outline` modifier plus `NPR_M_Outline` emission/transparent material |
| Creases, intersections and inner illustration lines | `--line-art --outline 0` | Scene-wide Grease Pencil `NPR_LineArt` with a Line Art modifier; needs a scene camera |
| Engine shader outline pass | `--smooth-normals` | Stores tangent-space outline normals in corner colors (`NPR_OutlineNormal`); requires a UV map |

`toon_setup.py` inserts a recorded `NPR_Toon` emission node group before the active Material Output's Surface and derives Base Color from the material's Principled BSDF. It sets the scene view transform to **Standard** (AgX desaturates flat colors) and records the previous transform for `--remove`. Inspect complex material mixes, alpha, emission and displacement separately — only Principled Base Color feeds the toon group.

**EEVEE vs compositor interactions:** toon bands, rim/specular and `--lighting scene` Shader to RGB are produced in-shader before output, and `scene` lighting responds only under EEVEE (`BLENDER_EEVEE`). Compositor effects run post-render on that finished output and cannot replace cel bands or Shader to RGB; use the compositor only for post-render glow, grade or vignette over the toon render and route those details to [compositing-guide.md](compositing-guide.md).

## Script Map

| Script | Purpose | Runner catalog |
|---|---|---|
| `../scripts/toon_setup.py` | Apply or remove reversible toon bands, rim, specular, outline hull, outline normals and Line Art | Yes (`--tool toon_setup`) |

No `../scripts/analysis/` helper is needed for NPR looks.

**MCP pattern (inside `execute_blender_code`):**

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import toon_setup
result = toon_setup.run(
    objects=["Figure", "Satchel"], bands=3, rim=0.3, outline=0.004,
    line_art=True, line_radius=0.002,
)
```

**Headless pattern (from a shell):**

```bash
python ../scripts/run_in_blender.py --blend shot.blend --tool toon_setup -- --objects Figure Satchel --bands 2 --rim 0.3 --outline 0.004 --save toon.blend
python ../scripts/run_in_blender.py --blend shot.blend --tool toon_setup -- --objects Figure --lighting scene --bands 3 --outline 0 --line-art --save ink.blend
```

`--save` is CLI/runner-only; from MCP save separately with `bpy.ops.wm.save_as_mainfile(filepath=..., copy=True)`.

**Options (`--flag` / `run()` keyword):**

| Flag / keyword | Default | Behavior |
|---|---|---|
| `--objects` / `objects` | `None` | Exact mesh object names; when omitted: selected meshes, else all visible meshes. Non-mesh objects are ignored |
| `--bands` / `bands` | `2` | CLI choices `2` or `3`; three bands add a midpoint band between the shadow and base colors |
| `--shadow-tint` / `shadow_tint` | `(0.6, 0.55, 0.75)` | Three sRGB multiplier values multiplied onto Base Color for the shadow band |
| `--threshold` / `threshold` | `0.0` | Shading value where the lit/shadow transition sits (signal range −1..1) |
| `--softness` / `softness` | `0.02` | Smoothstep half-width around the threshold; reduces crawling edges |
| `--rim` / `rim` | `0.0` | Adds a rim highlight on lit grazing angles; larger values widen the rim band (`0` = off) |
| `--spec` / `spec` | `0.0` | Adds a hard Blinn specular on the lit side; larger values enlarge the highlight (`0` = off) |
| `--lighting` / `lighting` | `"key"` | `key` = one Sun direction through drivers; `scene` = Shader to RGB reacting to every light in EEVEE |
| `--light` / `light` | `None` | Sun object name for `key` lighting; default is the first Sun in the scene; a `NPR_Key` Sun is created when none exists |
| `--outline` / `outline` | `0.004` | Inverted-hull thickness in metres (divided by scene unit scale); `0` disables the hull |
| `--outline-color` / `outline_color` | `(0.05, 0.04, 0.06)` | sRGB color for the outline material and Line Art material |
| `--outline-group` / `outline_group` | `None` | Existing vertex group name used to scale outline width on each target |
| `--smooth-normals` / `smooth_normals` | `False` | Writes `NPR_OutlineNormal` tangent-space corner colors; requires faces and a UV map |
| `--line-art` / `line_art` | `False` | Creates or updates the scene-wide Grease Pencil Line Art; with `--remove`, clears generated Line Art |
| `--line-radius` / `line_radius` | `0.002` | Line Art stroke radius in metres (divided by scene unit scale) |
| `--remove` / `remove` | `False` | Removes the toon layer, outline, outline-normal attribute; restores view transform and optional Line Art |
| `--save` | `None` | CLI/runner-only: save the `.blend` after a successful run and add `saved` to the result; not a `run()` parameter |

`run()` raises on unsupported `lighting` (anything other than `key`/`scene`), no editable mesh targets, a missing `light` Sun, a missing `--outline-group` vertex group, `--smooth-normals` without faces/UVs, or a conflicting `NPR_Outline` Solidify modifier.

## Apply Toon Bands

1. **Prepare and save a copy.** Work on an explicit set of mesh objects with their intended materials assigned. Shared mesh data and materials used by unselected objects are copied for the targets, so unselected users keep their original look. Non-mesh targets are dropped; objects without any material slot produce a `no material (skipped)` warning.
2. **Choose the band source.**
   - **`key` (default):** the tool compares `N` to a normalized Sun direction driven from the Sun's local +Z (`matrix_world[2][i]`), supplied by `--light` or the first Sun in the scene. If the scene has no Sun, the tool creates a tagged Sun `NPR_Key` (energy 3.0, rotation `(0.7, 0.0, 0.6)`) in the scene collection. Rotate the Sun until shapes read at thumbnail size.
   - **`scene`:** the tool feeds a Diffuse BSDF through Shader to RGB, converts to luminance and remaps `0..0.6` into the same `−1..1` shading range so every light and cast shadow drives the bands. Render in EEVEE; if `scene.render.engine != "BLENDER_EEVEE"` the result carries the warning `lighting=scene needs EEVEE (Shader to RGB is constant in Cycles)`.
3. **Tune the bands.**
   - `bands=2` gives shadow and lit colors; `bands=3` adds a midpoint band between about `threshold` and `threshold + 0.45`, mixed halfway between shadow and Base Color, for separation on broad curved forms.
   - `threshold` moves the transition and `softness` (default `0.02`) smooths it into a smoothstep, reducing crawling edges in motion.
   - `shadow_tint` is converted from sRGB to linear and multiplied onto Base Color. Start with a restrained cool tint and keep dark regions distinguishable.
   - `rim` widens the grazing-angle highlight on lit fragments (Layer Weight `Facing` above `1 - 0.35 × rim`, screen-blended white at 0.6); `spec` adds a hard Blinn highlight on the lit side (`N·H` above `1 - 0.03 × spec`, screen-blended white). Check both on dark and light backgrounds.
4. **Inspect the result.** Read `objects`, `materials`, `lighting` and `view_transform`. Materials without an active Material Output node are skipped and omitted from `materials`; a material without a Principled BSDF receives the group defaults (0.8 grey Base Color). The material keeps its recorded original surface link inside the layer custom property, so re-running on the same objects updates band inputs and the light driver without losing the original link.
5. **Iterate with explicit objects.** Re-running with the same `--objects` updates the existing `NPR_Toon` group inputs. To change the look safely, keep the working copy and re-apply; do not hand-edit or rename `NPR_Toon`.

**Result fields (`apply`):**

```text
{"ok": true, "objects": ["Figure", "Satchel"], "materials": ["M_Figure", "M_Satchel"],
 "lighting": "key", "view_transform": "Standard", "key_light": "Sun",
 "outline": {"modifier": "NPR_Outline", "thickness_m": 0.004}}
```

| Field | Meaning |
|---|---|
| `objects` | Mesh objects targeted |
| `materials` | Materials successfully given the toon layer |
| `lighting` | `key` or `scene` |
| `view_transform` | Always `"Standard"` after apply |
| `key_light` | Sun object name used for `key` lighting |
| `warning` | Present for scene mode without EEVEE, objects with no material, or Line Art without a scene camera |
| `outline` | Present when `outline > 0`: modifier name and `thickness_m` |
| `outline_normals` | Present with `smooth_normals`: per object `{"attribute": "NPR_OutlineNormal", "min_z": ...}` |
| `line_art` | Present with `line_art`: generated Grease Pencil object name (normally `NPR_LineArt`) |

## Choose a Line Treatment

| Need | Method | What it creates | Common failure |
|---|---|---|---|
| Outer contour | `--outline` (try `0.002`–`0.006` m on a human-scale mesh with applied scale) | Solidify modifier `NPR_Outline` on each target plus `NPR_M_Outline` material: thickness `outline / scene.unit_settings.scale_length`, `offset = 1.0`, flipped normals, quality normals, no rim; material slot appended or replaced. `--outline-group` tapers via an existing vertex group | Open seams, inside surfaces, doubled geometry, thickness changing with distance; an existing `NPR_Outline` modifier not owned by the tool raises |
| Creases, intersections, inner ink | `--line-art --outline 0` | Scene-wide Grease Pencil object `NPR_LineArt` (layer `Lines`), Grease Pencil material `NPR_M_Line` using `outline_color`, and a Line Art modifier with `source_type="SCENE"`, contour + crease + intersection enabled, `radius = line_radius / unit_scale` | Flicker during motion, unintended background contours, absent strokes without a scene camera |
| Outline pass in an engine | `--smooth-normals` | Corner color attribute `NPR_OutlineNormal` (`FLOAT_COLOR`, `CORNER`) holding position-averaged normals transformed into tangent space and packed as `0.5 + 0.5n` | Missing attribute, changed tangents, hard splits, color conversion in the destination |

- **Decode `NPR_OutlineNormal` in the engine shader** as `n = TBN × (2c − 1)` then normalize; read corner colors as raw data (no display color conversion). `--smooth-normals` requires faces with a UV map and computes tangents for the active UV layer, so unwrap first. The reported `min_z` is the minimum tangent-space z component over corners.
- **Faces with noisy bands:** test custom normals transferred from a smooth proxy on a masked copy; inspect eyelids, lips and the neck while turning the head.
- **Manually drawn strokes:** access `bpy.data.grease_pencils`, create a layer and frame, and call `drawing.add_strokes([point_count])` before setting point positions and radii.
- **Line Art is scene-wide** (`source_type="SCENE"`): background objects can generate strokes too. Give the scene a camera and tune `--line-radius`; re-run with `--line-art` to update the generated object.

## Verify and Remove

1. **Render a front view, a three-quarter angle and a motion sample at output size** (see [rendering-guide.md](rendering-guide.md) and [cameras-guide.md](cameras-guide.md)). Check highlights, outline breaks, unintended inner lines, unintended background contours and silhouette contrast. Remember the look is authored under view transform `Standard`.
2. **Remove reversibly on the same objects:**

   ```bash
   python ../scripts/run_in_blender.py --blend toon.blend --tool toon_setup -- --objects Figure Satchel --remove --line-art --save restored.blend
   ```

   `--remove` restores each material's recorded original surface link, removes the tool's outline modifier, material slot and `NPR_OutlineNormal` attribute, restores the recorded view transform when no material left in the scene still carries the toon layer, and — with `--line-art` — clears generated `NPR_LineArt`. It returns `{"ok": true, "removed": [...], "objects": [...]}`.
3. **Check the scene afterward.** Verify the active key light and color settings: the generated `NPR_Key` Sun is not deleted by `--remove`, and Line Art is only cleared when `--line-art` is passed with `--remove`.
4. **Record handoff values for games.** Preserve base textures and record band thresholds, shadow tint, Sun direction and outline units; recreate the shading in the target renderer. Export an outline shell only if its geometry cost is accepted, then verify the re-import with [export-optimization-guide.md](export-optimization-guide.md).

## Common Pitfalls

- **`--lighting scene` renders flat or constant** — Shader to RGB is constant in Cycles; scene mode relies on EEVEE → set `scene.render.engine = "BLENDER_EEVEE"` and check `result["warning"]`; use `--lighting key` for portable Cycles/EEVEE bands.
- **A new `NPR_Key` Sun appears, other materials brighten, or a light persists after removal** — key lighting uses `--light` or the first Sun in the scene, otherwise creates a Sun energy 3.0 with drivers from its local +Z, and `--remove` never deletes it → pass an existing Sun via `--light`, or find and delete `NPR_Key` manually after removing the look; rotate the Sun until bands read at thumbnail size.
- **Colors look flat, washed or desaturated after applying** — the tool forces view transform `Standard` because AgX desaturates flat colors, saving the previous value on the scene → author and judge the look under Standard, and rely on `--remove` to restore the recorded transform only when no toon material remains in the scene.
- **View transform was not restored after removal** — some material in the scene still carries the toon layer (for example on an unselected object), or removal ran in a different active scene context → remove the layer from every toon object in the active scene and check `scene.view_settings.view_transform` afterward.
- **Outline is doubled, appears on inside surfaces, or thickness changes with distance** — the inverted hull grows outward only (`offset = 1.0`, flipped normals); open seams, doubled geometry and unapplied object scale show through → fix open borders/doubles, apply scale before choosing thickness (try 0.002–0.006 m), and use `--outline-group` to taper.
- **"NPR_Outline is already in use" or user modifiers conflict** — a Solidify modifier named `NPR_Outline` exists without the tool's ownership marker, so the tool refuses to overwrite it → rename or remove the existing modifier, or let `toon_setup.py` own the outline stack.
- **`--outline-group` raises "missing outline group"** — the named vertex group must already exist on every target mesh before applying → create and weight the vertex group first, or omit the option.
- **`--smooth-normals` raises about UV maps/faces or an existing attribute** — tangent-space packing requires faces and a UV map, and a pre-existing `NPR_OutlineNormal` attribute not created by the tool is refused → unwrap the mesh, rename or remove the conflicting attribute, and apply on a copy; re-run after geometry changes.
- **Engine outline shader shows missing attribute, hard splits or wrong direction** — `NPR_OutlineNormal` is tangent-space the tool computed for the active UV layer and current tangents; changed tangents, changed UVs, hard splits or destination color conversion invalidate it → recompute after mesh/UV edits, decode `TBN × (2c − 1)` and normalize, keep the attribute raw (no sRGB conversion).
- **Line Art has no strokes** — the Line Art modifier needs a scene camera; the tool returns the warning `Line Art needs a scene camera` → assign `scene.camera` and re-run with `--line-art`.
- **Line Art flickers, draws background contours, or cannot be cleared** — it is a scene-wide Grease Pencil drawing (`source_type="SCENE"`) covering contour, crease and intersection with radius in metres → tune `--line-radius` (and unit scale), remove unwanted background objects from Line Art scope, and clear it with `--remove --line-art` on the same objects.
- **Re-running or removing fails with "toon node or material output has changed" / "original surface node is missing"** — the tool records the original surface node and socket on the material and owns nodes tagged `npr_toon`; manual rewiring, a user node renamed `NPR_toon` (node names are case-sensitive), or deleting the original surface node breaks validation → restore the material output link, rename colliding user nodes, or remove the layer before restructuring the material.
- **Complex materials lose alpha, mixes, bump or emission** — the toon group is an Emission group wired straight to the active Material Output and only reads Principled Base Color (or group defaults when no Principled exists) → keep target materials simple with base color in Principled, inspect mixes/alpha/emission/displacement separately, and test on a working copy first.
- **Application raises "choose at least one editable mesh", or the wrong objects changed** — there are no mesh targets (or a target is linked and not editable), or the default scope picked selected meshes instead of all visible meshes; non-mesh objects are ignored and materials without a node tree or active output are skipped → pass explicit editable `--objects` names and check `objects`/`materials`/`warning` in the result.
- **`--bands` or `--lighting` rejected on the CLI** — the CLI restricts `--bands` to `2`/`3` and `--lighting` to `key`/`scene`; `run()` raises on other lighting and treats bands above 2.5 as three bands → use the documented choices so results are predictable.
- **`--remove` leaves outlines, attributes or Line Art behind** — removal must target the same objects; Line Art is cleared only when `--line-art` is passed, and the outline is removed only from targeted meshes → rerun with identical `--objects` plus `--line-art`, then verify modifiers, material slots and the view transform.
- **`save=` in MCP code did not save** — `save` is not a `run()` parameter (the CLI wrapper consumes `--save`; extra keywords land in `**_`) → save with `bpy.ops.wm.save_as_mainfile(filepath=..., copy=True)` or use the runner's `--save`.
