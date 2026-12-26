# Compositing Reference Guide

Scope: finish a Blender 5.3+ render in the compositor over the official Blender Lab MCP — inspect the 5.3 effect stack, apply reversible named grade/bloom/plate effects with `composite.py`, build glare/bloom/vignette/grade as removable compositor node groups, debug Viewer-vs-final differences, and hand off color-managed output.

Pairs with [core-workflow-guide.md](./core-workflow-guide.md) for the `execute_blender_code` contract and [rendering-guide.md](./rendering-guide.md) for engines, sampling, output formats, and scene color management. Light design lives in [lighting-guide.md](./lighting-guide.md), surface recipes in [materials-guide.md](./materials-guide.md), and clip sequencing/encoding in [video-editing-guide.md](./video-editing-guide.md).

## Contents

- [Start From the Deliverable](#start-from-the-deliverable)
- [Inspect the Effect Stack](#inspect-the-effect-stack)
- [Blender 5.3 Compositor API](#blender-53-compositor-api)
- [Tool: composite.py](#tool-compositepy)
- [Grade, Bloom, and Plate Recipes](#grade-bloom-and-plate-recipes)
- [Vignette and Lens Effects](#vignette-and-lens-effects)
- [Render Passes, AOVs, and EXR Handoff](#render-passes-aovs-and-exr-handoff)
- [Verify the Handoff](#verify-the-handoff)
- [Common Pitfalls](#common-pitfalls)

Snippets run at top level inside `execute_blender_code`: assign the final dict to `result` and never use `return`. Read-only discovery uses the official MCP summary tools; compositor edits go through `execute_blender_code` or the headless `run_in_blender.py` runner.

## Start From the Deliverable

Decide the output before wiring any nodes. A graded still, a transparent layer, and a multilayer EXR for another compositor need different renders and different compositor setups.

| Deliverable | Render first | Compositor setup |
|---|---|---|
| Graded still / animation (PNG) | Opaque render (or alpha where needed), engine and sampling per [rendering-guide.md](./rendering-guide.md) | Reversible grade/bloom/effect stack; scene `view_transform` applied at output |
| Render over a still plate | Transparent foreground (`film_transparent = True`, RGBA PNG or EXR) | Named plate effect behind the foreground, then grade/bloom ([Plate compositing](#plate-compositing)) |
| Transparent layer for an external compositor | RGBA PNG or single-layer EXR with alpha; keep premultiplied/straight conventions consistent | Usually none; verify alpha and edges in a render |
| Multilayer EXR handoff | Enable only the requested view-layer passes **before** rendering; `EXR_MULTI` | Keep depth/normals/masks as data; no display transform baked in ([EXR handoff](#exr-handoff)) |
| Scene-linear master to regrade later | Single-layer or multilayer EXR | Save the linear master before the display-transformed PNG; grade later from the EXR |

- Preserve a scene-linear master whenever the grade will be revised. A display transform baked into a PNG or plate and then applied again to the final image changes the match.
- Start without bloom or heavy grading; locate the real bright emitters and fix lighting/exposure first ([lighting-guide.md](./lighting-guide.md), [rendering-guide.md](./rendering-guide.md#color-management)).
- Keep each effect removable: one named effect per concern (grade, bloom, plate, vignette, lens) so any piece can be toggled or removed without touching the others.

## Inspect the Effect Stack

Read-only inspection is the first step of any compositing task, and again after any edit. Headless:

```powershell
python ../scripts/run_in_blender.py --blend shot.blend --tool composite --
```

From MCP:

```python
import sys

scripts = r"<skill-dir>/scripts"
if scripts not in sys.path:
    sys.path.insert(0, scripts)
import composite

result = composite.run()   # plain call = read-only report
```

Report keys:

| Key | Meaning |
|---|---|
| `ok` | Execution status |
| `stack` | `true` when `scene.compositor_effects` exists (the 5.3 effect stack) |
| `enabled` | `scene.render.use_compositing` — global switch; `false` adds warning `Render compositing is disabled` |
| `effects` | Ordered list of top-level effects: `name`, `group` (node-group name), `managed` (tool-owned), `render` (`enable_for_render`), `preview` (`enable_for_preview`), `output_linked` (active Group Output's first input is linked), `nodes` (top-level node count), `file_outputs` (non-muted Output File paths) |
| `warnings` | Actionable issues: no linked primary Group Output, File Output paths need checking, compositing disabled, opaque foreground hides plate, effect disabled for final renders |
| `changed` | Present after `--apply`/`--remove`: the effect name changed |

Inspection checklist:

- Confirm `enabled` is `true` when effects should appear, and confirm the ordered `effects` list matches expectation (stack order is evaluation order).
- Check `render` and `preview` flags on every effect: an effect can preview correctly yet be disabled for final renders.
- Check `output_linked` for every effect that should produce output; wire the primary image to the effect group's active `Group Output` ([Blender 5.3 Compositor API](#blender-53-compositor-api)).
- Check `file_outputs`: a **File Output node writes files during any render, including a test render**. The report lists top-level nodes only — inspect nested groups manually and redirect their paths in a working copy before rendering.
- `composite.run()` never edits the scene; use `--apply`/`--remove` or `execute_blender_code` for edits.

## Blender 5.3 Compositor API

Blender 5.3's compositor is an **effect stack of node groups**, not a single scene node tree.

| Concept | Blender 5.3 API |
|---|---|
| Effect stack | `scene.compositor_effects` — collection of effects; inspect `[fx.name for fx in scene.compositor_effects]` for evaluation order |
| Effect entry | `fx.name`, `fx.node_group` (`CompositorNodeTree`), `fx.enable_for_render`, `fx.enable_for_preview`, `fx.is_active` |
| Add an effect | Reuse `slot = stack.get("Grade")` or create it with `slot = stack.new("Grade")` when that returns `None`; then set `slot.node_group = group`. Calling `stack.new(...)` when the name already exists creates a duplicate named `"Grade.001"` — check `stack.get()` first |
| Image flow | The first effect receives the Combined pass; each later effect receives the previous effect's image through its `Group Input` (`NodeGroupInput`) and returns its result through a linked `Group Output` (`NodeGroupOutput`) |
| Active group property | `scene.compositing_node_group` still exists and points at the active effect's group; assigning it **replaces the active effect's group** (the effect stack above is the canonical 5.3 API) |
| Global switch | `scene.render.use_compositing` — must be `True` for effects to run |
| Viewer preview | `CompositorNodeViewer` (Viewer) is preview only; it is not the final output |
| Primary output | A linked `Group Output`; `CompositorNodeComposite` does not exist in 5.3 and `scene.node_tree` is gone |
| Render passes | `CompositorNodeRLayers` — use it for single standalone groups, **not** inside later stack effects (a Render Layers node mid-stack can discard earlier effects' changes) |

- Effects evaluate in stack order. `composite.py` appends new named effects in the order you create them; check `effects` before assuming which grade feeds which plate.
- Keep each concern in its own named effect/group so it can be removed or disabled (`fx.enable_for_render`, `fx.enable_for_preview`) by itself.
- When replacing `slot.node_group` manually, remove the previous node group if it has no users (`previous.users == 0`) so edited graphs do not accumulate as orphans.
- Other 5.3 node renames (interface sockets, `ShaderNodeMix`, File Output fields) are cross-listed in [core-workflow-guide.md](./core-workflow-guide.md#nodes-and-compositing).

### Glare and node sockets in 5.3

Glare options are **input sockets**, not RNA properties. In Blender 5.3 there is no `glare.glare_type`, `glare.threshold`, or `glare.quality`; older `glare.glare_type = 'BLOOM'` recipes fail. Look up sockets by name and use the exact title-case menu identifiers:

| Glare socket | Type | Values / default |
|---|---|---|
| `Image` | Color | Input image |
| `Type` | Menu | `'Bloom'`, `'Ghosts'`, `'Streaks'`, `'Fog Glow'`, `'Simple Star'`, `'Sun Beams'`, `'Kernel'` (default `'Streaks'`) |
| `Quality` | Menu | `'High'`, `'Medium'`, `'Low'` (default `'Medium'`) |
| `Threshold` | Float | Default `1.0`; scene-linear highlight threshold |
| `Strength` | Float | Default `1.0` (for bloom, `0.05–0.1` is subtle; `composite.py --bloom` sets it) |
| Other options | Mixed | `Smoothness`, `Clamp`, `Maximum`, `Saturation`, `Tint`, `Size`, `Streaks`, `Streaks Angle`, `Iterations`, `Fade`, `Color Modulation`, `Diagonal`, `Sun Position`, `Jitter`, `Kernel Data Type`, `Kernel` |
| Outputs | — | `Image` (with glare), `Glare` (glare only), `Highlights` |

Uppercase identifiers such as `'BLOOM'`, `'FOG_GLOW'`, or `'HIGH'` raise `TypeError`; use `'Bloom'`, `'Fog Glow'`, `'High'`. Other sockets used in this guide (verified in 5.3):

| Node (`bl_idname`) | Key inputs (by socket name) | Outputs |
|---|---|---|
| `CompositorNodeExposure` | `Image`, `Exposure` | `Image` |
| `CompositorNodeHueSat` | `Image`, `Hue`, `Saturation`, `Value`, `Factor` | `Image` |
| `CompositorNodeAlphaOver` | `Background`, `Foreground`, `Factor`, `Type`, `Straight Alpha` | `Image` |
| `CompositorNodeScale` | `Image`, `Type` (`Render Size`), `Frame Type` (`Crop`/`Fit`), `X`, `Y` | `Image` |
| `CompositorNodeEllipseMask` | `Operation` (`'Add'`/`'Subtract'`/`'Multiply'`/`'Not'`), `Mask`, `Value`, `Position`, `Size`, `Rotation` | `Mask` (Float) |
| `CompositorNodeBlur` | `Image`, `Size` (pixel vector), `Type` (`'Gaussian'` default; `'Flat'`, `'Tent'`, `'Quadratic'`, `'Cubic'`, `'Fast Gaussian'`, `'Catrom'`, `'Mitch'`), `Extend Bounds`, `Separable` | `Image` |
| `CompositorNodeLensdist` | `Image`, `Type` (`'Radial'`/`'Horizontal'`), `Distortion`, `Dispersion`, `Jitter`, `Fit` | `Image` |
| `CompositorNodeOutputFile` | RNA: `directory`, `file_name`, `file_output_items`, `format`, `save_as_render`, `use_file_extension` | Writes files during render |
| `CompositorNodeViewer` | `Image` | Preview only |
| `ShaderNodeMix` | `data_type = "RGBA"`, `blend_type = "MULTIPLY"`; re-check enabled sockets after changing `data_type` (`Factor`, `A`, `B`, `Result`) | `Result` |
| `CompositorNodeRLayers` | Scene render layers; outputs `Image`, `Alpha`, and enabled passes/AOVs by name | — |

### Build a removable bloom effect by hand

`composite.py --bloom` covers the standard Bloom case; use this pattern when you need another Glare type or custom options as a removable named effect:

```python
import bpy

scene = bpy.context.scene
group = bpy.data.node_groups.new("Finish Bloom", "CompositorNodeTree")
group.interface.new_socket("Image", in_out="INPUT", socket_type="NodeSocketColor")
group.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

nodes, links = group.nodes, group.links
src = nodes.new("NodeGroupInput")
glare = nodes.new("CompositorNodeGlare")
for key, value in (("Type", "Bloom"), ("Quality", "High"), ("Threshold", 2.0), ("Strength", 0.08)):
    glare.inputs[key].default_value = value
out = nodes.new("NodeGroupOutput")
links.new(src.outputs["Image"], glare.inputs["Image"])
links.new(glare.outputs["Image"], out.inputs["Image"])

stack = scene.compositor_effects
slot = stack.get("Bloom")
if slot is None:
    slot = stack.new("Bloom")
slot.node_group = group
scene.render.use_compositing = True
result = {"effects": [fx.name for fx in stack], "enabled": scene.render.use_compositing}
```

## Tool: composite.py

| Script | Purpose | MCP call | Headless call |
|---|---|---|---|
| [`../scripts/composite.py`](../scripts/composite.py) | Inspect the effect stack; add, update, or remove a reversible named effect (plate, exposure, saturation, bloom) stored as a compositor node group | `sys.path.insert(0, r"<skill-dir>/scripts"); import composite; composite.run(**kwargs)` | `python ../scripts/run_in_blender.py --blend shot.blend --tool composite -- ...` |

```python
import sys

scripts = r"<skill-dir>/scripts"
if scripts not in sys.path:
    sys.path.insert(0, scripts)
import composite

result = composite.run(apply=True, name="Finish", exposure=0.25, saturation=0.95,
                       bloom=0.08, threshold=2.0)
```

| Argument | CLI flag | Default | Meaning |
|---|---|---|---|
| `apply` | `--apply` | off | Build or replace a named effect |
| `remove` | `--remove` | off | Detach only this tool-owned named effect |
| `name` | `--name` | `Finish` | Effect name; non-empty, up to 63 UTF-8 bytes |
| `plate` | `--plate PATH` | none | Still image behind incoming alpha; must exist (`//` resolved beside the `.blend`) |
| `fit` | `--fit Crop\|Fit` | `Crop` | `Crop` fills the frame (may crop the plate); `Fit` preserves the whole background (possible bars) |
| `exposure` | `--exposure` | `0.0` | Scene-linear exposure in stops; `1` doubles linear RGB |
| `saturation` | `--saturation` | `1.0` | Saturation (`0–2`), applied after exposure |
| `bloom` | `--bloom` | `0.0` | Glare strength (`≥ 0`); `0` disables the Glare node |
| `threshold` | `--threshold` | `1.0` | Highlight threshold (`≥ 0`) after the grade |
| — | `--save FILE` | none | CLI only: save the resulting `.blend`; adds `saved` to the result |

How the managed effect is built:

- Creates a `CompositorNodeTree` group named `BAS <name>`, tagged with the owner property `bas_composite_name = <name>`. It is built off-scene first so a bad plate path or socket never breaks the existing graph, then assigned to the effect stack slot (restoring the previous active effect). On a fallback without an effect stack it assigns `scene.compositing_node_group` and removes the replaced group when it has no users.
- Internal chain, in order: optional plate (`Image` → `Scale(Type="Render Size", Frame Type=fit)` → `AlphaOver(Background=plate, Foreground=input)`) → optional `Exposure` (when `exposure != 0`) → optional `Hue/Saturation` (when `saturation != 1.0`) → optional `Glare(Type="Bloom", Quality="High", Threshold, Strength)` (when `bloom`) → linked `Group Output`.
- **Repeating the same name replaces that tool-owned effect in place.** Include all desired controls on every update — omitted controls reset to defaults (`exposure=0`, `saturation=1`, `bloom=0`, `threshold=1`, no plate). Use a distinct name to preserve other effects and hand edits; other effects, their order, their render flags, and the global compositing switch stay untouched.
- `--remove --name Finish` detaches only that tool-owned effect (removes its stack slot, or clears `scene.compositing_node_group` only when the tool owns it). Both `--apply` and `--remove` refuse with an error when the name belongs to a hand-built or other-owned effect.
- Validation refusals (return `{"ok": false, "error": ...}`): `--apply` and `--remove` together; grade controls without `--apply`; a name already owned by another effect or a hand-built graph (`bas_composite_name` mismatch); missing plate file (`FileNotFoundError`); non-finite values; saturation outside `[0, 2]`; negative bloom or threshold.
- Result fields: `ok`, `stack`, `enabled`, `effects[]`, `warnings[]`, `changed` (applied/removed name), plus `saved` via CLI `--save`. Typical warnings: `An opaque foreground hides the plate. Render a transparent film or supply alpha.`, `<name> remains disabled for final renders`, `Render compositing is disabled`, File Output path notices.

Typical lifecycle (build, preview-render, remove on a copy):

```powershell
python ../scripts/run_in_blender.py --blend shot.blend --tool composite -- --apply --name Finish --exposure 0.25 --saturation 0.95 --bloom 0.08 --threshold 2 --save graded.blend
python ../scripts/run_in_blender.py --blend graded.blend --tool render_batch -- --engine CYCLES --preset preview --format PNG --frames 12 --out //review/grade_####
python ../scripts/run_in_blender.py --blend graded.blend --tool composite -- --remove --name Finish --save clean.blend
```

## Grade, Bloom, and Plate Recipes

Split concerns into separate named effects so each can be toggled or removed independently:

| Concern | Command (add `--save` to persist) | Notes |
|---|---|---|
| Grade only | `--apply --name Grade --exposure 0.25 --saturation 0.95` | Exposure then saturation nodes only |
| Bloom only | `--apply --name Bloom --bloom 0.08 --threshold 2.0` | Glare `Type="Bloom"`, `Quality="High"` |
| Plate only | `--apply --name Plate --plate //plates/room.exr --fit Crop` | Behind incoming alpha |
| Combined | `--apply --name Finish --exposure 0.25 --saturation 0.95 --bloom 0.08 --threshold 2` | One effect, removed as a unit |

`composite.py` only removes effects it owns; to toggle a hand-built effect without deleting it, set `fx.enable_for_render = False` (or `enable_for_preview`) in `execute_blender_code` and restore it to `True` afterwards.

### Exposure and saturation

- `--exposure 1` doubles linear RGB (one stop); exposure is applied first, saturation second, bloom last. Values near `0.25` stops and saturation `0.9–1.0` are subtle finishing moves; verify on a before/after pair at matched exposure and display transform.
- Saturation is applied in scene-linear space inside the effect; judge skin tones and product brand colors against the untouched render, not in isolation.
- For foreground-only correction, grade in a separate upstream effect before the plate effect; the plate sits behind the foreground inside a combined effect, so a combined grade affects the composited result.

### Plate compositing

1. **Render the foreground with alpha.** Set `scene.render.film_transparent = True` with an RGBA PNG or EXR, or use `render_batch --transparent` / the `product` preset ([rendering-guide.md](./rendering-guide.md#resolution-formats-and-video)). A still plate behind an opaque foreground is hidden — `composite.py` warns `An opaque foreground hides the plate. Render a transparent film or supply alpha.`
2. **Add the plate as its own effect:** `composite.run(apply=True, name="Plate", plate="//plates/room.exr", fit="Crop")`. `Crop` fills the frame with possible edge cropping; `Fit` preserves the entire background with possible bars.
3. **Check the plate's color space and alpha mode.** Keep plates scene-linear (EXR) or color-space-matched; a display-transformed plate that receives the view transform again changes the match. `composite.py` loads the plate with `bpy.data.images.load(plate, check_existing=True)` — stills only; movie plates belong in the VSE ([video-editing-guide.md](./video-editing-guide.md)).
4. **Verify silhouette and edges** against both a light and a dark background, and confirm `warnings` is empty after the apply. Check the image file written by a proof render, not the Viewer alone.

### Glare and bloom

- Start with `bloom` off (`0`); locate bright emitters in scene-linear values. Set `threshold` above ordinary diffuse highlights (`1.0` is nominal white; `2.0` is a common starting point) and raise `strength` until only intended sources glow.
- Keep bloom subtle: `Strength ≈ 0.05–0.1` with a threshold above diffuse white avoids the hazy over-bloomed look; compare at delivery resolution, where glow size and falloff read differently than in a thumbnail.
- For non-Bloom Glare types (`'Streaks'`, `'Fog Glow'`, `'Ghosts'`, `'Simple Star'`, `'Sun Beams'`, `'Kernel'`), use the manual group pattern in [Build a removable bloom effect by hand](#build-a-removable-bloom-effect-by-hand) and change `Type`; keep the effect in its own named slot so it can be removed.

## Vignette and Lens Effects

### Vignette as a removable node group

`composite.py` has no vignette control; build one named effect that multiplies the image by a blurred ellipse mask. This group is verified in Blender 5.3 (center unchanged, corners darkened):

```python
import bpy

scene = bpy.context.scene
group = bpy.data.node_groups.new("Finish Vignette", "CompositorNodeTree")
group.interface.new_socket("Image", in_out="INPUT", socket_type="NodeSocketColor")
group.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")

def enabled(sockets, name):
    return next(s for s in sockets if s.name == name and s.enabled)

nodes, links = group.nodes, group.links
src = nodes.new("NodeGroupInput")
mask = nodes.new("CompositorNodeEllipseMask")
mask.inputs["Size"].default_value = (0.95, 0.95)     # ellipse fills most of the frame
blur = nodes.new("CompositorNodeBlur")
blur.inputs["Size"].default_value = (30.0, 30.0)     # pixels; scale with frame width
mix = nodes.new("ShaderNodeMix")
mix.data_type = "RGBA"
mix.blend_type = "MULTIPLY"
mix.inputs[0].default_value = 0.5                    # Factor: 0 = no vignette, 1 = full multiply
out = nodes.new("NodeGroupOutput")
links.new(src.outputs["Image"], enabled(mix.inputs, "A"))
links.new(mask.outputs["Mask"], blur.inputs["Image"])
links.new(blur.outputs["Image"], enabled(mix.inputs, "B"))
links.new(enabled(mix.outputs, "Result"), out.inputs["Image"])

stack = scene.compositor_effects
slot = stack.get("Vignette")
if slot is None:
    slot = stack.new("Vignette")
slot.node_group = group
scene.render.use_compositing = True
result = {"effects": [fx.name for fx in stack], "vignette_group": slot.node_group.name}
```

- `ShaderNodeMix` replaces the removed `CompositorNodeMixRGB`; set `data_type = "RGBA"` first and pick the enabled `A`, `B`, and `Result` sockets — socket indices shift with `data_type`.
- Blur `Size` is in pixels: scale it with the output width (30 px was ~30% of a 96 px test frame; for delivery frames keep the falloff proportional, roughly 8–15% of width).
- Keep the edge darkness natural (roughly 30–50% darkening, not crushed black): lower the Mix `Factor` (for example `0.4–0.6`) or soften/enlarge the ellipse. A `0.5` factor matches a subtle lens falloff; `1.0` gives the full multiply.
- This is an independent named effect: remove it with `composite.run(remove=True, name="Vignette")` or set `fx.enable_for_render = False` instead of deleting nodes.

### Lens distortion and dispersion

Wrap `CompositorNodeLensdist` in its own named effect (same Group Input/Output pattern as above). Its 5.3 controls are input sockets: `Type` (`'Radial'` or `'Horizontal'`), `Distortion` (float factor around zero, e.g. `±0.03–0.05` depending on the look), `Dispersion` (e.g. `0.005` for subtle chromatic fringing), `Jitter` (bool), and `Fit` (bool; crops back to frame). Set them through `node.inputs["Distortion"].default_value = ...`; there are no `use_jitter`/`use_fit` node properties in 5.3. Keep values subtle and inspect corners at 100% — strong dispersion and distortion read as defects, not lens character.

### Curves and color balance

Dedicated grade nodes such as `CompositorNodeColorBalance` (Lift/Gamma/Gain and related sockets) or `CompositorNodeCurveRGB` exist for S-curves and split-toning; put each in its own named effect after the exposure/saturation grade, and inspect its `inputs` table at runtime before scripting — socket names and counts are not obvious from the node name. Keep heavy stylistic grades off `Standard` view transforms (use AgX; see [rendering-guide.md](./rendering-guide.md#color-management)).

## Render Passes, AOVs, and EXR Handoff

Enable passes **before** rendering; a pass that was off during the render has no data in the compositor or EXR. All properties below exist on `bpy.context.view_layer` in 5.3 (defaults off except Combined):

| Pass | View-layer property | Use |
|---|---|---|
| Combined | `use_pass_combined` (on) | Beauty image |
| Depth (Z) | `use_pass_z` | Compositor DoF/fog, depth data |
| Mist | `use_pass_mist` | Atmospheric haze cheaper than volumes |
| Normal | `use_pass_normal` | Fake relighting, edge enhancement |
| Vector | `use_pass_vector` | Motion vectors |
| UV | `use_pass_uv` | Reprojection |
| Diffuse Direct / Indirect / Color | `use_pass_diffuse_direct`, `use_pass_diffuse_indirect`, `use_pass_diffuse_color` | Re-light or boost diffuse without re-rendering |
| Glossy Direct / Indirect / Color | `use_pass_glossy_direct`, `use_pass_glossy_indirect`, `use_pass_glossy_color` | Boost or rebalance reflections |
| Transmission Direct / Indirect / Color | `use_pass_transmission_direct`, `use_pass_transmission_indirect`, `use_pass_transmission_color` | Composite glass separately |
| Emission | `use_pass_emit` | Boost emissives without touching lighting |
| Ambient Occlusion | `use_pass_ambient_occlusion` | Crevice darkening |
| Environment | `use_pass_environment` | World/background pass |
| Cryptomatte | `use_pass_cryptomatte_object`, `use_pass_cryptomatte_material`, `use_pass_cryptomatte_asset`; `pass_cryptomatte_depth` (default `6`) | Per-object/material/asset masks |

```python
import bpy

view_layer = bpy.context.view_layer
view_layer.use_pass_z = True
view_layer.use_pass_normal = True
view_layer.use_pass_diffuse_direct = True
view_layer.use_pass_diffuse_indirect = True
view_layer.use_pass_glossy_direct = True
view_layer.use_pass_emit = True
view_layer.use_pass_ambient_occlusion = True
view_layer.use_pass_cryptomatte_object = True
result = {"z": view_layer.use_pass_z, "emission": view_layer.use_pass_emit,
          "cryptomatte_depth": view_layer.pass_cryptomatte_depth}
```

### Custom AOVs and Cryptomatte

```python
import bpy

view_layer = bpy.context.view_layer
aov = view_layer.aovs.add()
aov.name = "AOV-character_id"
aov.type = "COLOR"                      # "COLOR" or "VALUE"

mat = bpy.data.materials["MAT-character"]
nodes = mat.node_tree.nodes              # materials already carry a node tree
aov_out = nodes.new("ShaderNodeOutputAOV")
aov_out.aov_name = "AOV-character_id"    # matches the view-layer AOV name
rgb = nodes.new("ShaderNodeRGB")
mat.node_tree.links.new(rgb.outputs["Color"], aov_out.inputs["Color"])
result = {"aovs": [a.name for a in view_layer.aovs]}
```

- A named AOV appears as an extra output on the `CompositorNodeRLayers` node (for example `AOV-character_id`); wire it as a mask/grade input. There is a limit of 16 Color and 16 Value AOVs per view layer.
- Cryptomatte: enable `use_pass_cryptomatte_object` (and/or material/asset), then use `CompositorNodeCryptomatteV2` (input `Image`) to pick objects from the rendered image and generate clean masks — useful for correcting one object's color without re-rendering. `pass_cryptomatte_depth` controls stored mask layers (default `6`).

### EXR handoff

- Enable only the requested passes on the **correct view layer**, then render a multilayer EXR (`render_batch --format EXR_MULTI` sets `media_type='MULTI_LAYER_IMAGE'`, `file_format='OPEN_EXR_MULTILAYER'`, `color_depth='16'`, `exr_codec='ZIP'`) or a single-layer EXR for one pass set ([rendering-guide.md](./rendering-guide.md#resolution-formats-and-video)).
- Inspect the written channel list and sample values before handing off; a beauty PNG alone cannot verify the other passes.
- Keep depth, normals, and masks as data: do not apply a display transform to them. Never bake the final display transform into a plate that will receive the view transform again at output.
- Use `render_batch` or an explicit `scene.render.filepath` + `bpy.ops.render.render(write_still=True)` ([rendering-guide.md](./rendering-guide.md#render-contract)) so the EXR lands at the exact path, and verify the file on disk.

### File Output node

`CompositorNodeOutputFile` in 5.3 exposes `directory`, `file_name`, `file_output_items`, `format` (with its own color-management settings), `save_as_render`, and `use_file_extension` — not the older `base_path`/`file_slots`. It writes side files whenever a render runs, including test proofs. `composite.py` lists non-muted Output File nodes under `file_outputs` as `os.path.join(directory, file_name)`, but only for top-level nodes: inspect nested groups, keep output directories inside the project or temp space, and redirect paths in a working copy before test renders.

### Real-time compositor preview

Viewport shading can preview the compositor: `space.shading.use_compositor = "DISABLED" | "CAMERA" | "ALWAYS"` (`CAMERA` shows it only through camera view). Only a subset of nodes is supported and it runs continuously, so it can cost viewport FPS — use it for quick still previews, disable it for animation, and treat the full render as authoritative.

## Verify the Handoff

1. **Report is clean:** `composite.run()` shows `enabled: true`, expected effect order, `render: true` and `preview: true` on effects that should ship, `output_linked: true`, and no unresolved warnings.
2. **Before/after pair:** render the same frame and view layer with the effect enabled and bypassed (`enable_for_render = False` or remove on a copy), at matched exposure and display transform. Check corners, dark edges, clipped highlights, and alpha.
3. **Animation spot checks:** compare a dim frame, a peak-highlight frame, and the frames on either side of a cut; verify glow/vignette/plate do not flicker or pop between frames.
4. **Isolate artifacts:** restore or bypass the named effect to see whether a defect comes from the grade, bloom, plate, or vignette before changing nodes.
5. **Viewer vs final discrepancy:** compare the same frame and view layer, check effect visibility for preview vs render (`enable_for_preview` vs `enable_for_render`), confirm `scene.render.use_compositing`, confirm the active effect's Group Output is linked, then render the saved file in a fresh Blender process. Never accept the Viewer alone.
6. **Output files:** verify existence, dimensions, alpha where expected, EXR channel list and sample values, and decode any delivered movie (frame count, dimensions, timing). Save working copies (`--save`) rather than overwriting the user's `.blend`, and report the files actually written.

## Common Pitfalls

- **`glare.glare_type = 'BLOOM'` or `glare.threshold = ...` fails** — in Blender 5.3 Glare options are input sockets, not node properties, and menu identifiers are title case → set `glare.inputs["Type"].default_value = "Bloom"`, `glare.inputs["Quality"].default_value = "High"`, `glare.inputs["Threshold"].default_value`, `glare.inputs["Strength"].default_value`; valid Type values are `'Bloom'`, `'Ghosts'`, `'Streaks'`, `'Fog Glow'`, `'Simple Star'`, `'Sun Beams'`, `'Kernel'`; uppercase `'BLOOM'`/`'HIGH'` raise `TypeError`.
- **`scene.node_tree` is missing or `CompositorNodeComposite` does not exist** — Blender 5.3 compositing is an effect stack of compositor node groups, not one persistent scene tree (setting `scene.use_nodes` alone no longer gives you a tree to wire) → create a `CompositorNodeTree` group with `Group Input`/`Group Output` interface sockets, wire an effect (`stack = scene.compositor_effects; fx = stack.get("Grade") or stack.new("Grade"); fx.node_group = group`), enable `scene.render.use_compositing`, and wire the primary image to `Group Output` (Viewer is preview only).
- **Render is black, unchanged, or appears un-composited after compositor edits** — the global switch `scene.render.use_compositing` is off, the effect has `enable_for_render = False`, its active `Group Output` is unlinked, or you edited a group that is not the active effect's `node_group` → run the inspector and check `enabled`, `render`, `output_linked`, and `effects[].group`; `composite.py` warns about disabled compositing and unlinked outputs.
- **Assigning `scene.compositing_node_group` replaces the active effect's group** — in 5.3 that property maps to the active effect's group, so assigning a new group can swap out an existing graph, while `composite.py` refuses to overwrite unmanaged graphs (`bas_composite_name` mismatch) → inspect the stack first, use `composite.py --name` or a new named effect instead of overwriting hand-made graphs, and work on a copy.
- **Adding a Render Layers node midway through the effect stack discards earlier effects** — later effects already receive the previous effect's image through `Group Input`, and a fresh `CompositorNodeRLayers` restarts from the raw render pass → omit Render Layers from stack effects (the first effect already receives the Combined pass); use `CompositorNodeRLayers` only in a standalone single-group setup with no upstream effects.
- **`composite.py --apply` or `--remove` refuses your effect name** — an effect with that name already exists and is not owned by the tool (for example a hand-built effect or another tool's effect; owner property mismatch) → choose a different `--name`, or remove/rename the unmanaged effect manually; managed effects carry `bas_composite_name = <name>`.
- **Re-running `--apply` with the same name loses earlier controls** — repeating a name replaces that tool-owned effect in place with only the supplied arguments → include every desired control on each update (`--exposure`, `--saturation`, `--bloom`, `--threshold`, `--plate`, `--fit`); use separate names to keep independent effects.
- **`stack.new("Grade")` creates `"Grade.001"` and two grades stack up** — `scene.compositor_effects.new(name)` auto-renames when the name exists → always check `stack.get(name)` first (as `composite.py` does) or reuse the existing effect's `node_group`.
- **Plate does not appear behind the render** — the foreground is opaque (`film_transparent` off, so `composite.py` warns `An opaque foreground hides the plate. Render a transparent film or supply alpha.`), the format cannot carry alpha (JPEG/FFMPEG), or the plate is color-space-mismatched → render a transparent PNG/EXR foreground with alpha, keep the plate in its own effect behind it, and check the warning list plus the rendered file.
- **File Output node overwrites or scatters files during a test render** — File Output nodes write on every render, and the inspector lists top-level nodes only (nested groups are invisible to the report) → inspect nested groups, redirect `directory`/`file_name` in a working copy before test renders, and never point output at user folders.
- **Bloom looks hazy or like a 2010 video game; vignette crushes edges to black; graded highlights clip** — strength too high / threshold too low / vignette multiply at full strength / grading under `Standard` → start without bloom, set threshold above diffuse highlights (`~2.0` linear) with strength `0.05–0.1`, use Mix `Factor` `0.4–0.6` for vignette darkness around 30–50%, and grade on AgX ([rendering-guide.md](./rendering-guide.md#color-management)).
- **Viewer and final render disagree** — preview and render flags differ (`enable_for_preview` vs `enable_for_render`), a different frame or view layer is compared, an effect is muted/disabled, or the Viewer shows an upstream node → compare the same frame and view layer, check effect visibility and `scene.render.use_compositing`, confirm the Group Output link, and render the saved file in a fresh process.
- **Colors shift after compositing or in EXR handoff** — a display transform was baked into a plate and applied again at output, or passes were enabled after rendering (missing inputs), or the wrong view layer's passes were used → keep plates/EXRs scene-linear and color-space-matched, enable only requested passes before rendering, and inspect the written channel list and sample values.
- **Passes or AOVs are missing from the compositor** — passes were left off during the render, or the AOV name in `ShaderNodeOutputAOV.aov_name` does not match the view-layer AOV name → enable view-layer passes and AOVs before rendering on the correct layer; verify the `CompositorNodeRLayers` outputs and EXR channels.
- **Real-time compositor tanks viewport FPS or lacks a node** — viewport compositing supports only a subset of nodes and runs continuously when set to `CAMERA`/`ALWAYS` → use it for still previews only, disable it for animation, and judge the final result from the rendered file.
