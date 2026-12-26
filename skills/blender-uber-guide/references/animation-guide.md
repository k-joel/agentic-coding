# Animation Reference Guide

Scope: author keyframes, F-curves, layered actions, NLA strips, and drivers in Blender 5.3+; retarget, bake, and loop-check character clips; animate shape keys, texture states, and orbital HUD motion; and gate the result through a contact-sheet review over the official Blender Lab MCP. Rig creation, skinning, and facial shape-key sculpting live in [rigging-guide.md](rigging-guide.md).

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract, scene inspection, and saving, and with [rigging-guide.md](rigging-guide.md) for skeletons, weights, and facial shape keys. Material sockets and texture setup are in [materials-guide.md](materials-guide.md); frame rendering is in [rendering-guide.md](rendering-guide.md); clip export and re-import verification are in [export-optimization-guide.md](export-optimization-guide.md).

## Contents

- [Pick the Motion System](#pick-the-motion-system)
- [Tooling and Invocation](#tooling-and-invocation)
- [Keyframes and F-Curves](#keyframes-and-f-curves)
- [Layered Actions and Slots (Blender 5.3)](#layered-actions-and-slots-blender-53)
- [NLA and Drivers](#nla-and-drivers)
- [Retarget a Mocap or Foreign Take](#retarget-a-mocap-or-foreign-take)
- [Bake Clips onto an Export Skeleton](#bake-clips-onto-an-export-skeleton)
- [Loop Boundary Checks](#loop-boundary-checks)
- [Shape-Key and Texture-State Animation](#shape-key-and-texture-state-animation)
- [Orbital HUD and Circular Motion](#orbital-hud-and-circular-motion)
- [Animation QA Contact-Sheet Gate](#animation-qa-contact-sheet-gate)
- [Timeline, Frame Range, and Markers](#timeline-frame-range-and-markers)
- [Common Pitfalls](#common-pitfalls)

## Pick the Motion System

Decide what owns the motion before keying anything: which ID owns the keys, which action and slot, the fps, the frame range, and whether travel belongs on the root or stays in place.

| Motion or need | System / tool | Section |
|---|---|---|
| Object, prop, light, or camera transforms over time | Keyframes on `location` / `rotation_euler` / `rotation_quaternion` / `scale` | [Keyframes and F-Curves](#keyframes-and-f-curves) |
| Pose-to-pose character motion | Pose-bone keyframes; quaternion for free or wide rotation, Euler for small mechanical rotation | [Keyframes and F-Curves](#keyframes-and-f-curves); rig setup in [rigging-guide.md](rigging-guide.md) |
| Mechanical linkage, look-at, or property follows property | Drivers (`SCRIPTED`, `AVERAGE`, `SUM`, `MIN`, `MAX`) | [NLA and Drivers](#nla-and-drivers) |
| Reusable, layered, or sequenced clips | NLA strips over slotted actions | [NLA and Drivers](#nla-and-drivers) |
| Mocap / BVH / Mixamo take onto another skeleton | `../scripts/retarget.py` | [Retarget a Mocap or Foreign Take](#retarget-a-mocap-or-foreign-take) |
| Control-rig animation baked onto an export skeleton | `../scripts/bake_action.py` | [Bake Clips onto an Export Skeleton](#bake-clips-onto-an-export-skeleton) |
| Prove a cycle seam has no pop or hitch | `../scripts/loop_check.py` | [Loop Boundary Checks](#loop-boundary-checks) |
| Facial morph, viseme, or corrective value | Shape-key animation on the Key datablock | [Shape-Key and Texture-State Animation](#shape-key-and-texture-state-animation); key setup in [rigging-guide.md](rigging-guide.md) |
| Material/texture state transitions | Layered transition plan + keyed material channels | [Shape-Key and Texture-State Animation](#shape-key-and-texture-state-animation) |
| Decorative circles, arcs, and orbit markers | Plotted arcs from a manifest + restrained keyed motion | [Orbital HUD and Circular Motion](#orbital-hud-and-circular-motion) |
| Accept or reject a finished animation | Sampled frames + contact sheet + failure analysis | [Animation QA Contact-Sheet Gate](#animation-qa-contact-sheet-gate) |

Set `scene.render.fps` / `scene.render.fps_base` and the frame range **before** authoring keys, importing motion, or retargeting. Read timing from `scene.render.fps / scene.render.fps_base`; a later fps change retimes every existing frame-based key and exported clip.

## Tooling and Invocation

| Script | Purpose | MCP inside `execute_blender_code` | Headless |
|---|---|---|---|
| `../scripts/retarget.py` | Transfer world-space rotation change from rest plus scaled hip travel from a source skeleton onto a target skeleton's slotted action | `retarget.run(source=..., target=..., ...)` | `python ../scripts/run_in_blender.py --blend mocap.blend --tool retarget -- --source Mocap --target Actor --show-map` |
| `../scripts/bake_action.py` | Visual-key control-rig clips onto an export skeleton, optional root motion, muted `CLIP_` NLA tracks; list clips | `bake_action.run(source=..., target=..., ...)` | `python ../scripts/run_in_blender.py --blend rig.blend --tool bake_action -- --list` |
| `../scripts/loop_check.py` | Seam pop/hitch check on endpoints and neighboring frames; optional endpoint fix | `loop_check.run(object=..., action=..., ...)` | `python ../scripts/run_in_blender.py --blend baked.blend --tool loop_check --require-pass -- --object GAME_RIG_Body --action GAME_RIG_Body\|Walk` |
| `../scripts/analysis/orbit_layout_manifest.py` | Offline stdlib-only orbit arc/marker manifest generator (host Python, no `bpy`) | not a `bpy` tool | `python ../scripts/analysis/orbit_layout_manifest.py --out "D:\work\orbit_manifest.json" --radii 0.82 0.93` |

Invocation contract:

- **From MCP:** prepend the skill scripts directory once per code block (`<skill-dir>` is the absolute path of the installed `blender-uber-guide` folder that contains `scripts/`), import by module name, and call `run(**kwargs)`. Each call returns a JSON-safe dict (`ok` only means the script ran; check `pass`, `loops`, `hitches`, `unmapped_key_parts`, `baked`, or `mapped` for the verdict). Scripts under `../scripts/` are vendored from EL4CTEO/blender-skills; `../scripts/analysis/orbit_layout_manifest.py` is from RobLe3/cc-blender-skill (see [ATTRIBUTION.md](../ATTRIBUTION.md)).

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import retarget, bake_action, loop_check

print(retarget.run(source="Mocap", target="Actor", show_map=True))
```

- **Headless:** run `python ../scripts/run_in_blender.py --blend FILE --tool NAME -- --help` to print the script's real option schema as JSON. The runner launches Blender with factory startup unless `--user-prefs` is passed. `--require-pass` (placed before `--`) exits with code 3 unless the tool's result has `pass: true` — use it for `loop_check`, `rig_check`, and `qa_check`. `--save FILE.blend` is handled by the shared CLI and saves only after a successful run; from MCP save with `bpy.ops.wm.save_as_mainfile` ([core-workflow-guide.md](core-workflow-guide.md)). Run headless checks against copies or pass `--save out.blend`; never overwrite production files.
- **Not vendored:** the upstream RobLe3/cc-blender-skill helpers `texture_transition_plan.py` and `animation_contact_sheet.py` require Pillow, which Blender's bundled Python does not ship. Their workflow, schemas, and thresholds are documented inline below; reproduce them by hand or with a separate host-side Pillow script.
- **Offline helper:** `../scripts/analysis/orbit_layout_manifest.py` is plain Python (`argparse`, `json`, `math`, `pathlib`), not a `bpy` script. The runner's catalog is non-recursive and never lists `scripts/analysis/*.py`, so run it directly with `python`.

## Keyframes and F-Curves

1. **Set timing first.** `scene.render.fps = 24`, `scene.render.fps_base = 1.0`, `scene.frame_start`, `scene.frame_end`.
2. **Call `scene.frame_set(frame)` before assigning the pose or property.** Assign the value, then `keyframe_insert`. `scene.frame_current = f` alone does not reliably re-evaluate dependencies; use `frame_set(f, subframe=...)`.
3. **Choose rotation representation per control.** Quaternion (`rotation_mode = "QUATERNION"`, key `rotation_quaternion`) for free or multi-axis limb rotation and anything past 180°. Euler for single-axis mechanical controls. To convert an already animated control, select its pose bone in Pose Mode and call the operator `bpy.ops.anim.rotation_mode_convert(mode="QUATERNION", bake=False)` — it switches the selected bones' mode and rewrites their existing Euler keys as quaternion curves. A per-bone `pose_bone.convert_rotation_mode(...)` method does not exist in Blender 5.3.0; use the operator.
4. **Key sparse story poses** (contact, weight acceptance, passing, push-off for a walk) and let interpolation carry the in-betweens; refine with F-curves instead of keying every frame.
5. **Shape curves and inspect.** Loop cycles, review silhouettes in flat shading, check overshoot, knee flips, and foot drift, then render frames around the extremes and the seam.

```python
import math
import bpy

scene = bpy.context.scene
scene.render.fps, scene.render.fps_base = 24, 1.0
scene.frame_start, scene.frame_end = 1, 25

prop = bpy.data.objects["GEO-prop"]
prop.rotation_mode = "XYZ"

# Contact (1) -> breakdown (7) -> extreme (13) -> return (25)
for frame, deg in [(1, 0.0), (7, 12.0), (13, 45.0), (25, 0.0)]:
    scene.frame_set(frame)
    prop.rotation_euler = (math.radians(deg), 0.0, 0.0)
    prop.keyframe_insert("rotation_euler", frame=frame)

rig = bpy.data.objects["RIG_Body"]
pb = rig.pose.bones["upper_arm.L"]
pb.rotation_mode = "QUATERNION"
for frame, deg in [(1, 0.0), (10, -60.0), (20, -70.0), (25, 0.0)]:
    scene.frame_set(frame)
    pb.rotation_quaternion = (math.cos(math.radians(deg) / 2), 0.0, math.sin(math.radians(deg) / 2), 0.0)
    pb.keyframe_insert("rotation_quaternion", frame=frame)
```

- **Single axis only:** pass `index=` (for example `obj.keyframe_insert("location", index=2, frame=f)` keys Z only; omit `index` to key all three components).
- **Quaternion sign continuity:** when authoring quaternions in bulk, keep each key on the same hemisphere as the previous key — if `q.dot(prev) < 0`, negate `q` — or linear quaternion interpolation takes the long way around and spins the limb.
- **Interpolation and easing:** pick per motion, not globally.

| Interpolation | Character | Easing (`kp.easing`) |
|---|---|---|
| `BEZIER` (default) | Natural slow-in / slow-out S-curves; `AUTO_CLAMPED` handles prevent overshoot between equal keys | — |
| `LINEAR` | Constant speed, mechanical motion, quaternion retarget/bake channels | — |
| `CONSTANT` | Stepped holds, discrete poses and states | — |
| `SINE`, `QUAD`, `CUBIC`, `QUART`, `QUINT` | Stylized ease-in/out curves | `AUTO`, `EASE_IN`, `EASE_OUT`, `EASE_IN_OUT` |
| `BOUNCE`, `ELASTIC`, `BACK` | Cartoon overshoot, bounce, anticipation | `AUTO`, `EASE_IN`, `EASE_OUT`, `EASE_IN_OUT` |

```python
from bpy_extras import anim_utils

def channelbag(id_block):
    ad = id_block.animation_data
    assert ad and ad.action and ad.action_slot, "assign an action and slot first"
    return anim_utils.action_ensure_channelbag_for_slot(ad.action, ad.action_slot)

obj = bpy.data.objects["GEO-prop"]
for fc in channelbag(obj).fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = "BEZIER"
        kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"

# Cartoon landing: overshoot the last key only
for fc in channelbag(obj).fcurves:
    if fc.data_path == "location" and fc.array_index == 2 and len(fc.keyframe_points) >= 2:
        last = fc.keyframe_points[-1]
        last.interpolation = "BOUNCE"
        last.easing = "EASE_OUT"
```

- **Cyclic motion:** add a `CYCLES` F-curve modifier for seamless playback beyond the keyed range (`for fc in channelbag(obj).fcurves: fc.modifiers.new("CYCLES")`). Modifiers and NLA do not prove what an exporter wrote — bake or verify imported clips ([export-optimization-guide.md](export-optimization-guide.md)).
- **Craft rules:** anticipation before the main move, arcs instead of straight lines, slow-in/slow-out on weight, follow-through on secondary parts (hair, cape, springs), squash and stretch via shape keys or scale, and offset secondary motion only after the main action carries weight.
- **World-space contacts:** for walks and planted hands keep contact points fixed in world space; if moving geometry nears the frame edge, reframe ([cameras-guide.md](cameras-guide.md)).

## Layered Actions and Slots (Blender 5.3)

Blender 5.3 actions are layered containers: `Action` → `ActionLayer` → `ActionStrip` (keyframe strips) → `ActionChannelbag` (one per slot) → F-curves. An `Action` owns `action.slots` (each slot has a `target_id_type` such as `OBJECT`, `KEY`, or `NODETREE`, a `name_display`, and an `identifier`). An animated ID plays one `Action` plus one `ActionSlot` via `animation_data.action` and `animation_data.action_slot`. `action.fcurves` was removed — read and write curves through channelbags.

| Need | API |
|---|---|
| Create an action + slot for an ID | `ad = id.animation_data or id.animation_data_create()`, `act = bpy.data.actions.new(name)`, `ad.action = act`, `slot = ad.action_slot or act.slots.new(id_type="OBJECT", name=id.name)`, `ad.action_slot = slot` |
| Assign an existing action | `ad.action = act`; if `ad.action_slot is None`, pick from `ad.action_suitable_slots` (or the slot whose `identifier` / `target_id_type` matches) |
| Keep a clip alive | Active action, an NLA strip, or `act.use_fake_user = True`; a fake user alone is not ownership for `bake_action` |
| Read one slot's curves | `bag = anim_utils.action_get_channelbag_for_slot(act, slot)` (may be `None`); iterate `bag.fcurves` |
| Read every curve in an action | `for layer in act.layers: for strip in layer.strips: for cb in strip.channelbags: for fc in cb.fcurves: ...` |
| Author or fetch one curve | `bag = anim_utils.action_ensure_channelbag_for_slot(act, slot)`; `fc = bag.fcurves.ensure(path, index=0, group_name="root")` or `bag.fcurves.find(path, index=0)` |
| Bulk-write keys | `fc.keyframe_points.add(n)`, `fc.keyframe_points.foreach_set("co", flat_frame_value_pairs)`, `fc.keyframe_points.foreach_set("interpolation", [enum_value] * n)`, `fc.update()` |
| Insert one evaluated key | `fc.keyframe_points.insert(frame, value, options={"FAST"})` |
| Inspect clips | `act.frame_range`, `act.is_empty`, `act.use_cyclic`, `act.slots`, or `bake_action.py --list` |

```python
import bpy
from bpy_extras import anim_utils

rig = bpy.data.objects["RIG_Body"]
ad = rig.animation_data
assert ad and ad.action and ad.action_slot, "assign an action + slot first"

# Authoring: get or create the channelbag for the active slot
bag = anim_utils.action_ensure_channelbag_for_slot(ad.action, ad.action_slot)
path = rig.pose.bones["root"].path_from_id("location")
curve = bag.fcurves.ensure(path, index=0, group_name="root")

# Raw bulk write (as retarget.py does): linear quaternion/location samples
linear = bpy.types.Keyframe.bl_rna.properties["interpolation"].enum_items["LINEAR"].value
samples = [(1, 0.0), (25, 0.12)]
curve.keyframe_points.add(len(samples))
curve.keyframe_points.foreach_set("co", [v for f, x in samples for v in (f, x)])
curve.keyframe_points.foreach_set("interpolation", [linear] * len(samples))
curve.update()
```

- **Resolve the real slot first** when an action animates several IDs. Assigning the wrong slot evaluates nothing or drives the wrong target; for NLA, set `strip.action_slot` on multi-slot actions.
- **Shape keys and node trees are separate IDs:** animating `mesh.data.shape_keys.key_blocks[...].value` creates animation data on the `Key` datablock (slot `id_type="KEY"`); keying a material or world socket creates animation data on that `NodeTree` (slot `id_type="NODETREE"`). The object's own action is a different ID.
- **`group_name` is ignored** if the curve already exists; call `ensure` with the final path/index.
- **Action ownership in tools:** `<target>|<clip>` actions created by `bake_action.py` are tagged with a `_bas_created_by` custom property; `bake_action` refuses to overwrite an existing target action it does not own. Rename the existing action before rebaking.

## NLA and Drivers

### NLA strips

Push an action to an NLA track to repeat, scale, blend, or stack it without touching source keys:

```python
import bpy

obj = bpy.data.objects["GEO-character"]
ad = obj.animation_data or obj.animation_data_create()
assert ad.action, "no active action to push down"

track = ad.nla_tracks.new()
track.name = "NLA-Locomotion"
strip = track.strips.new("Walk", int(ad.action.frame_range[0]), ad.action)
strip.action_slot = ad.action_slot     # required when the action has multiple slots
strip.repeat = 2.0                     # repeat range; strip.scale changes speed
strip.blend_type = "REPLACE"           # REPLACE, COMBINE, ADD, SUBTRACT, MULTIPLY

ad.action = None                       # hand playback to the NLA stack
```

- Build an animation library as separate actions (`Idle`, `Walk`, `Run`, `Jump`) and sequence them with one track per clip or one strip per beat; stacked tracks blend per `blend_type` and strip influence.
- **Push-down workflow:** animate → push the active action to an NLA strip → clear `ad.action` (or the active action overrides NLA playback) → repeat/scale/blend/stack → tweak mode edits a strip in NLA context. Set `track.mute = True` only on layers you mean to disable — a muted sole track produces no playback from the NLA stack.
- `strip.action_frame_start` / `strip.action_frame_end` trim the source range; `strip.frame_start` / `strip.frame_end` place it on the timeline; `strip.extrapolation` controls gaps (`HOLD` default).
- Exporters and `bake_action` look for per-clip actions; hidden/muted NLA strips do not guarantee an exporter wrote a clip — verify after import ([export-optimization-guide.md](export-optimization-guide.md)).

### Drivers

A driver sets one property as a function of other properties — eye look-at, wheel spin, door opening, or corrective shape keys.

```python
import bpy

obj = bpy.data.objects["GEO-follower"]
ctrl = bpy.data.objects["CTRL-leader"]

fc = obj.driver_add("location", 0)     # X location
drv = fc.driver
drv.type = "SCRIPTED"

var = drv.variables.new()
var.name = "lead_x"
var.type = "TRANSFORMS"
var.targets[0].id = ctrl
var.targets[0].transform_type = "LOC_X"
var.targets[0].transform_space = "WORLD_SPACE"

drv.expression = "lead_x * 0.5"
assert drv.is_valid, "driver has an unknown variable or invalid expression"
```

| Driver type | Evaluates | Needs Python expression |
|---|---|---|
| `AVERAGE`, `SUM`, `MIN`, `MAX` | Native combination of variables | No |
| `SCRIPTED` with `drv.is_simple_expression` | Native simple expression (arithmetic on variables) | No |
| `SCRIPTED` (complex) | Python expression every frame | Yes — file must be trusted with Auto Run Python Scripts enabled |

- **Variables:** `SINGLE_PROP` reads any RNA property (`targets[0].id` + `data_path`); `TRANSFORMS` reads an object/bone channel (`transform_type`, `transform_space`); `LOC_DIFF` and `ROTATION_DIFF` measure relationships; `CONTEXT_PROP` reads context data.
- **Drivers evaluate every frame:** hundreds of complex expressions slow viewport playback; prefer native driver types or simple expressions, and check `drv.is_valid`.
- **Facial correctives:** drive a corrective shape key's `value` from expression keys or bone rotation; full recipe and naming conventions are in [rigging-guide.md](rigging-guide.md).
- **Drivers during baking:** `bake_action.py` visually samples the posed armature (so rig-bone drivers influence baked keys); material, world, or shape-key drivers are not part of armature baking — key or bake them explicitly before export.

## Retarget a Mocap or Foreign Take

Use `retarget.py` to transfer a source skeleton's animated take (Mixamo, BVH, or hand-keyed) onto a different armature. It computes each mapped bone's **world-space rotation change from rest** and applies it to the target's own rest orientation, so different rolls, axes, and object rotation/scale do not matter. The hips also receive the source hips' translation scaled by hip-height ratio.

```bash
python ../scripts/run_in_blender.py --blend mocap.blend --tool retarget -- \
  --source Mocap --target Actor --show-map
python ../scripts/run_in_blender.py --blend mocap.blend --tool retarget -- \
  --source Mocap --target Actor --name Walk --frames 1 25 --save retargeted.blend
python ../scripts/run_in_blender.py --blend mocap.blend --tool retarget -- \
  --source Mocap --target Actor --map bones.json --name Walk --in-place --save retargeted.blend
```

| CLI flag / `run()` kwarg | Meaning |
|---|---|
| `--source` / `source` | Source armature object name (required); supplies the animated take |
| `--target` / `target` | Target armature object name (required); receives the new action |
| `--map auto` or `map="auto"` | Automatic canonical body-part mapping |
| `--map bones.json` / `map="bones.json"` | Custom JSON map `{target_bone: source_bone}` — **target to source**, e.g. `{"upper_arm.L": "mixamorig:LeftArm"}` |
| `--frames f0 f1` / `frames=[f0, f1]` | Inclusive source frame range; defaults to the source action's `frame_range` (required when the source has no action) |
| `--in-place` / `in_place=True` | Suppresses hip translation keys on every axis, including vertical motion |
| `--name` / `name` | Clip name; output action is `<target>\|<name>` (default: source action name or `Retarget`) |
| `--show-map` / `show_map=True` | Inspect mapping only — returns `map`, `hips`, `unmapped_key_parts` and writes nothing |
| `--save FILE.blend` | CLI-only save after success |

Numbered workflow:

1. **Match rest poses, ground plane, and forward orientation first.** T-pose vs A-pose mismatch is the main source of twisted arms and sliding feet; pose the target rest to match or pick a source rest frame.
2. **Inspect the map:** run `--show-map`; check `unmapped_key_parts` (computed for `hips`, `upperarm`, `forearm`, `thigh`, `shin`, `head`) and the `hips` bone. Automatic mapping handles Mixamo, Rigify `DEF-`/`ORG-`, `cc_base_`, and Biped (`bip01`) prefixes, `.L`/`.R` and Left/Right side tokens, canonical limb parts, proportional spine chains, and same-normalized-name extras such as fingers.
3. **Transfer the take:** set `--name` and explicit `--frames`; pass `--map bones.json` (target to source) when parts are missing or mis-mapped. Unmatched entries are filtered out silently, so re-check `mapped` and `unmapped_key_parts` in the result.
4. **Verify motion:** inspect wrists, toes, planted feet, contact height, hip trajectory, and hand-to-object alignment. If live constraints or IK on the target override the written channels, disable/mute them or bake from the target controls; otherwise they fight the keys.
5. **Confirm cycle/export state:** run `loop_check.py` on the retargeted action; export only after re-import verification ([export-optimization-guide.md](export-optimization-guide.md)).

What `run()` writes and returns:

- Creates a new slotted action `<target>|<name>` with `use_fake_user = True`, assigns it as the target's active action + slot (`id_type="OBJECT"`), and leaves the source untouched.
- Writes linear `rotation_quaternion` curves for every mapped bone (and sets those pose bones to `rotation_mode = "QUATERNION"`), plus `location` curves on the hips unless `--in-place`.
- Quaternion samples stay continuous across frames (sign is flipped when `q.dot(prev) < 0`).
- Returns `{"ok": true, "action", "frames", "mapped", "hips", "hips_scale", "unmapped_key_parts", "max_error_deg"}`.
- **`max_error_deg` only measures the rotation-mapping calculation** — a small value does not prove foot planting, contact height, or a matching T/A rest pose.
- For a missing skeleton or bad bind, fix rigging first ([rigging-guide.md](rigging-guide.md)); retargeting never repairs rest-pose or weight faults.

MCP equivalent:

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import retarget

print(retarget.run(source="Mocap", target="Actor", show_map=True))
result = retarget.run(source="Mocap", target="Actor", name="Walk", frames=[1, 25])
print(result["action"], result["mapped"], result["unmapped_key_parts"], result["max_error_deg"])
```

## Bake Clips onto an Export Skeleton

Use `bake_action.py` to visual-key a control rig's animation onto an export/game skeleton (for example `GAME_rig` from `rigify_build.py --game-skeleton` in [rigging-guide.md](rigging-guide.md)). The target must be an armature that already follows the control rig (for example via `COPY_TRANSFORMS` constraints); baking samples evaluated poses and writes clean FK keys.

```bash
python ../scripts/run_in_blender.py --blend rig.blend --tool bake_action -- --list
python ../scripts/run_in_blender.py --blend rig.blend --tool bake_action -- \
  --source RIG_Body --target GAME_RIG_Body --actions Walk --root-motion xy --hips spine --save baked.blend
python ../scripts/run_in_blender.py --blend baked.blend --tool bake_action -- --target GAME_RIG_Body --follow
```

1. **List first.** `--list` returns every action's `name`, `range`, `slots` (`type:name`), `fcurves`, `users`, `fake_user`, and `cyclic`. Use it to pick the intended clips on rigs with many actions.
2. **Choose clips.** Without `--actions`, the script takes all non-empty actions owned by the source: assigned to the source, stashed in its NLA strips, or carrying an `OBJECT` slot whose users include the source or whose name matches the source when unused. It skips `QA_` prefixed actions and `<target>|` actions. A fake user alone does not select a clip.
3. **Bake** with optional root motion and frame `--step` (default 1; last frame always sampled).
4. **Verify** the returned `baked[]` records and `target_constraints_muted`, then run `loop_check` through the runner with `--require-pass`, then export and re-import-verify the delivered clip headless (`check_export` with `--require skin animation`; [export-optimization-guide.md](export-optimization-guide.md)).

| CLI flag / `run()` kwarg | Effect |
|---|---|
| `--list` / `list=True` | Return `actions` inventory without changing the scene |
| `--source` / `--target` (`source`, `target`) | Control rig armature → export skeleton armature; both must be armatures |
| `--actions A B` / `actions=["Walk"]` | Restrict to named source actions |
| `--root-motion xy` or `xyz` (`root_motion="xy"` / `"xyz"`) | Cross-rig only: move horizontal (`xy`) or full (`xyz`) hip travel onto the root bone's `location` while keeping the root's rest orientation and the hips' sampled armature-space path; result notes the root/hips pair, or `"skipped (need root bone with a hips child)"` when `root == hips` or no child exists |
| `--hips NAME` / `hips` | Which target pose bone is the hips source for root motion; default is the root's first child |
| `--step N` / `step=N` | Sample every Nth frame plus the final frame (`N >= 1`) |
| `--no-clean` / `clean=False` | Keep redundant keys that curve cleanup would remove |
| `--follow` / `follow=True` | Unmute target constraints and clear the target's active action so the control rig drives the skeleton live again |
| `--save FILE.blend` | CLI-only save after success |

Behavior notes verified in source:

- **Visual keying:** uses `anim_utils.BakeOptions` with pose + location/rotation/scale, `do_visual_keying=True`, curve cleanup on by default; no BBone or custom-property baking.
- **Cross-rig bake:** target constraints are unmuted while sampling (so the target follows the control rig during visual keying), then muted after each clip. Each clip produces action `<target>|<source clip>` tagged with `_bas_created_by = "bake_action:<name>"` plus one muted NLA track `CLIP_<clip>` (strip `<clip>`); the first baked action becomes the target's active action. If an action with the same name already exists and is not owned by `bake_action`, the script refuses — rename it first.
- **Self-bake (`--source X --target X`)** bakes onto the same rig and clears its constraints (`do_constraint_clear=True`); use a separate copy for self-baking, and note root motion is skipped when source equals target.
- **`--follow`** returns `{"ok": true, "following": true}` and only touches target constraints and active action; pair with `--target` alone (no `--source`).
- **Errors, not partial runs:** a non-armature source/target, empty or object-slot-less clips, `--step <= 0`, or no owned source actions raises a clear error and leaves the file unsaved.

MCP equivalent:

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import bake_action

print(bake_action.run(list=True))
result = bake_action.run(source="RIG_Body", target="GAME_RIG_Body", actions=["Walk"],
                         root_motion="xy", hips="spine")
print(result["baked"], result["target_constraints_muted"])
```

## Loop Boundary Checks

`loop_check.py` evaluates the actual poses (constraints and drivers included) at the first and last frame plus two neighboring frames on each side, then reports seam pops (pose mismatch) and hitches (velocity kinks or speed dips). It works on armatures (per-bone armature-space pose matrices) and on plain objects (world matrix).

```bash
python ../scripts/run_in_blender.py --blend baked.blend --tool loop_check --require-pass -- \
  --object GAME_RIG_Body --action "GAME_RIG_Body|Walk" --root-motion root
python ../scripts/run_in_blender.py --blend baked.blend --tool loop_check -- \
  --object GAME_RIG_Body --action "GAME_RIG_Body|Walk" --fix --save baked_looped.blend
```

| CLI flag / `run()` kwarg | Meaning |
|---|---|
| `--object` / `object` | Armature or plain object (required) |
| `--action` / `action` | Temporarily assign this action and a suitable slot (defaults to the object's current action); prior action, slot, and frame/subframe are restored on exit |
| `--frames f0 f1` / `frames=[f0, f1]` | Explicit start/end frames; defaults to the action's `frame_range`; `f1` must be after `f0` |
| `--tol-deg` / `tol_deg` | Endpoint rotation tolerance in degrees (default `0.5`) |
| `--tol-m` / `tol_m` | Endpoint translation tolerance in meters (default `0.001`) |
| `--root-motion BONE` / `root_motion` | Ignore horizontal world travel of the named root bone (removed from the root and its descendants before comparing; vertical motion is still compared) |
| `--fix` / `fix=True` | Insert the frame-`f0` evaluated value at `f1` on every channelbag curve except the root bone's ground-plane location axes; re-run the check and report `fixed_curves` |
| `--save FILE.blend` | CLI-only save after success |

Result schema and verdict:

| Key | Meaning |
|---|---|
| `loops` | `true` when no bone/object exceeds the endpoint tolerances (`pops` empty) |
| `pops` | Up to 10 worst mismatches: `{"bone", "rot_deg", "loc_m"}`, sorted worst-first by `rot_deg + 100 * loc_m` |
| `hitches` | Up to 10 seam velocity faults: `{"bone", "deg_per_frame_in", "deg_per_frame_out", "kind"}`, where `kind` is `"kink"` or `"dip"` |
| `pass` | `true` only when `loops` is true **and** `hitches` is empty — `--require-pass` keys off this |
| `note` | Present when hitches exist: match tangents or re-pose frames `f0+1` / `f1-1` |
| `fixed_curves` | Only with `--fix` when pops were found (`loops`, `pops`, `hitches` are then re-evaluated) |

How the seam is measured (verified in source):

- **Pop:** compare evaluated pose at `f1` against `f0`: rotation difference over `tol_deg` or translation over `tol_m` is a pop.
- **Hitch — kink:** velocities are signed angular-velocity vectors from four steps around the seam (`f1-2 → f1-1 → f1` and `f0 → f0+1 → f0+2`). If the seam acceleration differs from the mean of its neighbors by more than `tol_deg` and exceeds both neighbor accelerations, it is a `kink`.
- **Hitch — dip:** when motion keeps the same direction across the seam and the slower of the two seam steps (`f1-1 → f1`, `f0 → f0+1`) falls below half of the slower outer step (`f1-2 → f1-1`, `f0+1 → f0+2`), with a gap above `tol_deg`, it is a `dip`.
- **Matching endpoints are not enough:** `loops: true` with a non-empty `hitches` list still fails `pass`. Fix tangents in the Graph Editor (or switch to cyclic/auto-clamped handles) or re-pose the frames next to the seam.
- **`--fix` limits:** it copies frame-`f0` curve values onto `f1` (evaluated at `f0`), skipping the root's horizontal ground-travel axes; it cannot repair timing, foot placement, or tangent kinks. Re-run without `--fix` and review interpolation after fixing.
- **Endpoint convention:** if frames 1 and 25 match, frames 1–24 are one 24-frame playback cycle (engines commonly drop the duplicate final frame on loop import); confirm the target importer's convention and check the frame count after export.
- The check samples `f0`, `f0+1`, `f0+2`, `f1-2`, `f1-1`, `f1`; a cycle shorter than about four frames has overlapping samples and is not meaningfully checked.

MCP equivalent:

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import loop_check

res = loop_check.run(object="GAME_RIG_Body", action="GAME_RIG_Body|Walk", root_motion="root")
print(res["pass"], res["loops"], res["pops"], res["hitches"])
```

## Shape-Key and Texture-State Animation

### Shape-key animation

Shape keys live on `mesh.data.shape_keys` (the `Key` datablock); animate each key block's `value`. Creating, sculpting, splitting, mirroring, and driving facial shape sets belongs to [rigging-guide.md](rigging-guide.md) (`shapekeys.py`).

```python
import bpy

scene = bpy.context.scene
mesh = bpy.data.objects["GEO-face"]
kb = mesh.data.shape_keys.key_blocks["viseme_aa"]

for frame, value in [(1, 0.0), (6, 1.0), (12, 0.0)]:
    scene.frame_set(frame)
    kb.value = value
    kb.keyframe_insert("value", frame=frame)

# Animation data belongs to the Key datablock, not the mesh object
key_ad = mesh.data.shape_keys.animation_data
print(key_ad.action.name, key_ad.action_slot.identifier)  # slot id_type is "KEY"
```

- **Stepped states:** set those keyframes to `CONSTANT` interpolation (via the channelbag loop above) for discrete visemes or blinks; smooth `BEZIER` for co-articulated blends.
- **Lip sync:** drive one viseme to 1.0 while the others stay 0.0, or overlap neighboring visemes across a short window; keep combined morph weights within the destination's limit. Standard 15-viseme and 52-channel ARKit naming lives in [rigging-guide.md](rigging-guide.md).
- **Commit edits first:** leave Edit Mode after sculpting a shape key before keying values; never change vertex count/order once keys exist.
- **Independent parts stay independent:** animate eye, teeth, and tongue keys alongside jaw keys, not baked into a single jaw morph.

### Texture-state animation

Distilled from the RobLe3/cc-blender-skill `texture-state-animation` workflow (its `texture_transition_plan.py` requires Pillow and is **not** vendored):

1. **Register states first:** crop, scale, align, and color-normalize all source states into one canvas and one semantic mask, so states share the same bbox and landmarks.
2. **Classify pixels/layers:** avatar surface/base, facial decal/features, glow/emission accents, background/aura/context, and HUD/circle elements.
3. **Choose a transition per layer** — never one global crossfade:

| Layer | Allowed transition |
|---|---|
| Avatar surface / base | Hold, shimmer, subtle value/roughness pulse, or masked dissolve |
| Facial features / decals | Hold or short opacity fade |
| Glow / emission accents | Emission-strength pulse or traveling highlight |
| Aura / background | Separate plane or compositor layer, never baked into the avatar unless requested |
| HUD / circle elements | Independent orbit / dash / dot animation ([Orbital HUD and Circular Motion](#orbital-hud-and-circular-motion)) |

4. **Use export-compatible channels:** keyframed material values, opacity, UV transform, shape keys, and object transforms; image sequences only if the target supports them. Avoid Blender Python frame handlers (`frame_change_pre` / `frame_change_post`) for final GLB unless the target runtime recreates them.
5. **Gate on a contact sheet and flicker report** before calling the animation acceptable (see [Animation QA Contact-Sheet Gate](#animation-qa-contact-sheet-gate)).

Transition plan manifest (`texture_transition_plan.v1`), as produced by the unvendored upstream helper:

```json
{
  "schema": "texture_transition_plan.v1",
  "states": [
    {"name": "calm", "path": "textures/calm.png", "size": [1024, 1024], "nonblack_bbox": [12, 8, 1008, 1016]},
    {"name": "glow", "path": "textures/glow.png", "size": [1024, 1024], "nonblack_bbox": [14, 8, 1009, 1016]}
  ],
  "recommended_layers": ["avatar_surface", "face_features", "glow_accents", "aura_context", "hud_orbits"],
  "transition_rules": {
    "avatar_surface": "hold or masked shimmer; no full-canvas crossfade unless registered",
    "glow_accents": "emission pulse/traveling highlight",
    "aura_context": "separate animated object/plane",
    "hud_orbits": "independent orbital animation"
  },
  "warnings": []
}
```

- What the upstream validator checked: each state's non-black bounding box (luminance > 12); mismatched canvas `size` across states warns to register/crop first; consecutive states whose bbox edges drift by more than 20 px warn to avoid direct full-image crossfade. Author the manifest by hand or with your own host-side Pillow script; do not install Pillow into Blender's Python.
- **Failure modes the plan prevents:** whole-frame crossfades between unrelated crops; Python handler-only playback in export deliverables; texture swaps that change silhouette, crop, or scale at the same moment as decorative motion; aura/background/HUD pixels mixed into the avatar surface; morph pulses that break locked geometry constraints such as constant depth.
- **Frame stepping:** choose per-layer transition frames, set the scene frame first, then key the layer's channel. Key material sockets on the material's `node_tree` (slot `id_type="NODETREE"`); put glow-only layers on a dedicated glow material (for example `MAT-avatar-glow`) so fading it leaves the base avatar untouched. Check socket names and shader setup in [materials-guide.md](materials-guide.md).

```python
import bpy

scene = bpy.context.scene
mat = bpy.data.materials["MAT-avatar-glow"]   # dedicated glow material, not the base avatar
tree = mat.node_tree
node = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
alpha = node.inputs["Alpha"]

# Hold the base state, then fade only the glow layer between frames 12 and 20
for frame, a in [(1, 1.0), (12, 1.0), (20, 0.0), (24, 0.0)]:
    scene.frame_set(frame)
    alpha.default_value = a
    alpha.keyframe_insert("default_value", frame=frame)
```

- **Acceptance gates for texture states:** every state registered to the same bbox/landmarks; no full-canvas crossfade unless states are registered and semantically match; avatar silhouette stable unless a morph is explicitly requested; context/aura elements separate from the avatar material; the exported format can reproduce the animation or the limitation is documented.

## Orbital HUD and Circular Motion

Decorations around a subject are design elements, not filler: derive them from the reference composition and keep the avatar dominant.

Design rules (distilled from the RobLe3/cc-blender-skill `orbital-hud-motion` skill):

- Keep the subject dominant; rings frame it, never trap or overpower it.
- Derive radii, arc breaks, marker positions, and dash density from the reference image when possible — no random full circles when the reference shows broken arcs or dashed guides.
- Layer separation: far/background aura (faint, slow, soft); mid orbit (thin arcs and dashes); markers/dots (sparse, synchronized); foreground accents (rare, short-lived).
- Prefer opacity, emission, and dash-phase animation over large rotation or scale changes; never animate every ring in the same direction and speed — use subtle counter-motion or parallax. A restrained rotation is about 1–12° per loop, not a full spin unless requested.
- Keep `HUD_CONTEXT` separate from `AVATAR_BASE`; do not include context rings in the base avatar mesh/export unless explicitly requested. Lock the static avatar baseline before animating any HUD element.

Recipe:

1. **Generate an orbit manifest** offline with normalized radii (fractions of subject radius), marker angles, and arc break angle:

```bash
python ../scripts/analysis/orbit_layout_manifest.py --out "D:\work\orbit_manifest.json" \
  --radii 0.82 0.93 --markers 0 90 180 270 --arc-break-deg 18
```

   Output schema `orbit_layout_manifest.v1`: two `arcs` per radius (`orbit_<i>_arc_a` from `arc_break_deg` to `180 - arc_break_deg`, `orbit_<i>_arc_b` from `180 + arc_break_deg` to `360 - arc_break_deg`, both `layer: "mid_orbit"`), `markers` (`{angle_deg, radius_norm, role: "marker"}` at the outermost radius), and `rules`. The helper is source-independent — radii and angles are parameters you derive from the reference.

2. **Build arcs and markers in a separate `HUD_CONTEXT` collection** from the manifest; orient the whole collection to face the camera with a parent empty, and sway each arc around its local Z:

```python
import json
import math
import bpy

with open(r"D:\work\orbit_manifest.json", encoding="utf-8") as fh:
    manifest = json.load(fh)
scene = bpy.context.scene
hud = bpy.data.collections.new("HUD_CONTEXT")
scene.collection.children.link(hud)
subject_radius = 1.0   # measured world-space radius of the subject

for arc in manifest["arcs"]:
    cu = bpy.data.curves.new(arc["name"], "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 0.004
    sp = cu.splines.new("POLY")
    n = 64
    sp.points.add(n)
    a0, a1 = math.radians(arc["start_deg"]), math.radians(arc["end_deg"])
    r = arc["radius_norm"] * subject_radius
    for i, point in enumerate(sp.points):
        angle = a0 + (a1 - a0) * i / n
        point.co = (r * math.cos(angle), r * math.sin(angle), 0.0, 1.0)
    ob = bpy.data.objects.new(arc["name"], cu)
    hud.objects.link(ob)
    for frame, deg in [(1, 0.0), (48, 8.0), (96, 0.0)]:   # subtle sway, not a spin
        scene.frame_set(frame)
        ob.rotation_euler.z = math.radians(deg)
        ob.keyframe_insert("rotation_euler", index=2, frame=frame)
```

3. **Keyframe HUD layers independently:** dash offset or arc reveal, emission-strength pulses on the glow material (key `default_value` on the socket as in the previous section), subtle per-ring rotation with different directions/speeds, and sparse marker opacity/scale blips aligned to story beats.
4. **Render a contact sheet with subject-only and with-HUD views** and reject if rings obscure the face or silhouette, or dominate the frame.
5. **For GLB, use object-transform and material keyframes** (or document runtime requirements); emissive pulses and rotation survive export, Python-driven dash tricks do not.

## Animation QA Contact-Sheet Gate

Do not accept an animation because it rendered. Accept it only after sampled frames and a contact-sheet review pass every dimension below.

| Review dimension | Pass condition |
|---|---|
| Subject dominance | Main asset stays readable and is not overwhelmed by HUD or context |
| Layer separation | Base subject, texture state, glow, HUD, and background are separate enough to control |
| Silhouette stability | Silhouette stays constant unless a deliberate morph is specified |
| Texture coherence | No ugly full-image crossfade, crop pop, or unregistered morph |
| Motion coherence | Arcs and dots have a reason, restrained speed, and coherent easing |
| Export truth | Final export can reproduce the effect or limitations are explicit |
| Frame aesthetics | Sampled frames look good as stills |

Hard gates:

- **No final animation without a contact sheet.**
- **No GLB claim** for texture swaps implemented only with Blender Python handlers.
- **No decorative context elements** in the base avatar export unless requested.
- **No morph that violates locked geometry constraints.**

If a user calls an animation ugly or bad, **stop rebuilding immediately**. Collect preview frames/contact sheet, name the failed dimension(s) from the table, choose a concrete fix (curves, timing, layer separation, material, or registration), and only then rebuild.

Frame sampling and contact-sheet validation (inline; the upstream RobLe3/cc-blender-skill `animation_contact_sheet.py` needed Pillow and is not vendored):

- **Which frames:** `scene.frame_start`, `scene.frame_end`, both seam neighbors (`f0+1`, `f1-1`, plus `f0`/`f1`), every contact/extreme marker, and evenly spaced in-betweens (8–12 stills for a short loop). For HUD work render one subject-only set and one with-HUD set.
- **Render each frame explicitly** to a known path; do not rely on the MCP render-to-path scratch behavior ([core-workflow-guide.md](core-workflow-guide.md), [rendering-guide.md](rendering-guide.md)):

```python
import os
import bpy

scene = bpy.context.scene
out_dir = r"D:\work\anim_qa"
os.makedirs(out_dir, exist_ok=True)
for frame in [1, 7, 13, 19, 24, 25]:
    scene.frame_set(frame)
    scene.render.filepath = os.path.join(out_dir, f"frame_{frame:04d}.png")
    bpy.ops.render.render(write_still=True)
```

- **Contact-sheet contract** (reproduce by hand, in the Video Sequencer, or with your own host-side Pillow script): thumbnails fit within 320×320 with the filename label, laid out `cols=4`; consecutive sampled frames are compared by mean RGB difference of the resized difference image. Emit `animation_contact_sheet_report.v1`:

```json
{
  "schema": "animation_contact_sheet_report.v1",
  "frames": ["frame_0001.png", "frame_0007.png", "frame_0013.png"],
  "frame_diff": [
    {"from": "frame_0001.png", "to": "frame_0007.png", "mean_rgb_diff": 3.2}
  ],
  "warnings": []
}
```

- **Threshold:** the upstream gate appended `"High frame-to-frame visual jump: <value>"` to `warnings` when the maximum `mean_rgb_diff` exceeded 45; treat any warning as a failed frame to inspect, not an automatic reject if the motion is a deliberate cut.
- **Sequence renders:** for full playback renders write a PNG sequence (`scene.render.image_settings.file_format = "PNG"`, `scene.render.filepath` prefix, `bpy.ops.render.render(animation=True)`) and encode afterward — a direct movie render that crashes loses every frame. Engine, color management, and path details follow [rendering-guide.md](rendering-guide.md); assembling frames or audio follows [video-editing-guide.md](video-editing-guide.md).
- **Record evidence:** per-dimension PASS/FAIL with frame paths and the concrete fix for each failure; attach the contact sheet alongside the sampled frames.

## Timeline, Frame Range, and Markers

```python
import bpy

scene = bpy.context.scene
scene.render.fps, scene.render.fps_base = 24, 1.0     # 24, 30, 60 typical
scene.frame_start, scene.frame_end = 1, 48
scene.frame_set(1, subframe=0.0)                      # evaluates animation at f + subframe

markers = scene.timeline_markers
markers.new(name="Walk_contact_L", frame=1)
markers.new(name="Walk_pass", frame=7)
markers.new(name="Walk_contact_R", frame=13)
cut = markers.new(name="Camera_cut", frame=25)
cut.camera = bpy.data.objects["CAM_Closeup"]           # binds a camera switch to this frame

for marker in scene.timeline_markers:
    cam = marker.camera.name if marker.camera else None
    print(marker.name, marker.frame, cam)

# markers.remove(marker) / markers.clear()
```

- **Frame range:** `scene.frame_start` / `scene.frame_end` define playback and animation renders; clip actions carry their own `frame_range` (`act.frame_range`), which `bake_action` and `loop_check` use when no frames are passed.
- **FPS:** set `scene.render.fps` and `scene.render.fps_base` before keying or importing; changing them later retimes playback and exported clip duration.
- **Markers:** `scene.timeline_markers.new(name, frame=...)` returns a marker with `name`, `frame`, and `camera`; assigning `camera` activates that camera on the marker's frame during playback and render. Use markers for story beats, contact poses, loop boundaries, and camera cuts so reviewers and the QA contact sheet reference the same frames.
- **Subframes:** `scene.frame_set(frame, subframe=0.0..1.0)` evaluates between integer frames; keyframes themselves still live on float frame values.
- **Save working copies** with `--save` on CLI tools or `bpy.ops.wm.save_as_mainfile(filepath=..., check_existing=False)` inside MCP code; never overwrite a user's open file ([core-workflow-guide.md](core-workflow-guide.md)).

## Common Pitfalls

- **`AttributeError: 'Action' object has no attribute 'fcurves'` or old scripts silently find no curves** — Blender 5.3 actions are layered (`layers → strips → channelbags → fcurves`) and `action.fcurves` no longer exists → iterate channelbags or use `bpy_extras.anim_utils.action_get_channelbag_for_slot(action, slot)` for reads and `action_ensure_channelbag_for_slot(action, slot)` for authoring.
- **Action assigned but nothing moves (or the wrong character moves)** — the ID's `animation_data.action_slot` is unset or points at another ID's slot, and multi-slot NLA strips need `strip.action_slot` → resolve the slot explicitly (`slot.identifier`, `slot.target_id_type`) and assign `ad.action_slot` / `strip.action_slot`.
- **Keys saved onto the wrong frame or pose** — the property was set before calling `scene.frame_set(frame)` or the pose was never evaluated → call `frame_set` (with `subframe` when needed) before assigning values and `keyframe_insert`; set fps before authoring.
- **Robotic, uniform motion** — leaving keys on `LINEAR` (or opting into it) or keying every frame kills weight and arcs → keep sparse keys and Bezier auto-clamped handles for organic motion, Linear only for mechanical/constant speed, and Constant for holds.
- **Rotation flips or takes the long way around past 180°** — animating `rotation_euler` through wide angles or mixing quaternion signs → use `rotation_quaternion` with sign continuity (`if q.dot(prev) < 0: q.negate()`) or split Euler spins into sub-180° keys.
- **Only one axis moved when a transform should animate** — `keyframe_insert("location", index=0)` keys X only → omit `index` to key all components, or pass the intended component explicitly.
- **Action lost on reload** — a new action had only the active-action user and it was cleared → keep it via an NLA strip or `act.use_fake_user = True` (fake user alone is not clip ownership for `bake_action`).
- **NLA stack ignored while the timeline action plays** — the active action overrides NLA tracks → push down and clear `ad.action = None`; mute tracks only when you mean to disable that layer.
- **Driver never updates or evaluates to zero** — expression has an unknown variable, `driver.is_valid` is false, or a complex Python `SCRIPTED` expression is blocked because Auto Run Python Scripts is not trusted → prefer `AVERAGE`/`SUM`/`MIN`/`MAX` or native simple expressions, verify variable names/targets, and enable/trust Python scripts for complex expressions.
- **Viewport crawls with many drivers** — drivers re-evaluate every frame and complex expressions are expensive → simplify expressions, remove unused drivers, or bake driven results into keys before delivery.
- **Retargeted motion arrives twisted or sliding even though `max_error_deg` is tiny** — T-pose vs A-pose rest mismatch, wrong forward/ground orientation, or an incomplete map (`unmapped_key_parts` non-empty); `max_error_deg` only measures rotation math → match rest poses/orientation first, inspect `--show-map`, fix the map in target-to-source order, and check feet/wrists/toes in motion.
- **Custom retarget map maps nothing (or the wrong bone)** — the JSON is `{target_bone: source_bone}` and entries whose bones do not exist are filtered out silently → write the map target-to-source and verify `mapped` and `unmapped_key_parts` in the result.
- **Retargeted or baked keys do not show in playback** — live IK/constraints on the target override the written channels → mute/disable those controls on the target or bake from the constrained target; for `bake_action --follow` remember it unmutes constraints and clears the active action on purpose.
- **Baked clip missing, wrong length, or root motion skipped** — default selection only includes non-empty actions owned by the source (assigned, NLA-stashed, or source-named object slot; fake user alone does not count), `--actions` was omitted on a multi-clip rig, or root motion had no usable root/hips pair → pass `--actions` explicitly after `--list`; ensure the target is a separate skeleton (`root` bone with a hips child, root != hips) for `--root-motion`; re-bake or rename an existing target action that `bake_action` refuses to overwrite.
- **Self-baking destroys rig controls** — `--source X --target X` clears constraint and IK setups on the rig → self-bake only on a throwaway copy; bind and bake from separate files.
- **Loop check fails with `loops: true` but `hitches` non-empty** — matching endpoint poses hide a velocity kink or speed dip at the seam → match tangents (cyclic/auto-clamped handles) or re-pose the frames adjacent to the seam; don't rely on `pass` alone from `loops`.
- **`--fix` leaves the cycle wrong** — it only copies the first frame's evaluated value to the end key, cannot repair timing, foot slide, or tangent kinks, and skips the root's horizontal travel axes → use it only for endpoint pops, then re-run without `--fix` and visually review frames around the seam; remember frames 1–24 are one cycle when 1 and 25 match.
- **Shape-key sculpt edits vanish or new channels do nothing** — sculpting was never committed (left Edit Mode), or `--create` only added zero-value channels that appear under `unsculpted` → exit Edit Mode to commit sculpt changes, populate keys from geometry, and verify `max_offset` with `shapekeys.py --report` ([rigging-guide.md](rigging-guide.md)).
- **Shape-key animation does not play or plays on the wrong object** — channels were keyed on the object's action instead of the `Key` datablock → use `key_blocks[name].keyframe_insert("value", frame=f)` / `driver_add("value")` and inspect `mesh.data.shape_keys.animation_data` (slot `id_type="KEY"`).
- **Texture states flicker, ghost, or pop** — whole-image crossfades between unregistered crops, or swapping textures while silhouette/crop/scale also changes → register all states to one canvas/bbox, transition per semantic layer (masked dissolve, opacity fade, emission pulse), and flag bbox drift with a `texture_transition_plan.v1` manifest.
- **Texture-state animation vanishes in GLB/FBX** — it was driven by Blender Python frame handlers instead of keyed channels → move the effect to keyed material sockets, shape keys, UV transforms, or object transforms; document any runtime-only behavior.
- **Orbital HUD looks cheap or overwhelms the mascot** — all rings spin the same way, oversized markers, random full circles instead of reference-derived broken arcs, or HUD animation built from the base avatar mesh → separate `HUD_CONTEXT`, derive radii/arc breaks/markers from a manifest, use slow counter-rotating rings with opacity/emission pulses, lock the avatar baseline first, and keep rings out of the avatar export.
- **Animation accepted but plays badly in review or on import** — no contact sheet, only a hero frame checked, or a render-to-scratch path assumed → render explicit PNG frame samples (seam neighbors plus beats, subject-only and with-HUD), build the contact-sheet report, reject on hard gates, and verify exported clips after re-import ([export-optimization-guide.md](export-optimization-guide.md)); screenshot return-value/1 MiB limits follow [core-workflow-guide.md](core-workflow-guide.md), and MCP render-to-path scratch directories follow [rendering-guide.md](rendering-guide.md).
- **Long animation render crashes and all frames are lost** — rendering straight to a movie file → render a PNG sequence (`bpy.ops.render.render(animation=True)` with PNG output) and encode afterward; the first EEVEE render is slow (shader compile), not hung ([rendering-guide.md](rendering-guide.md)).
