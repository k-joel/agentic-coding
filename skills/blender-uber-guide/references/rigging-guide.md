# Rigging and Skinning Reference Guide

Scope: build and fit Rigify or custom armatures, skin meshes with clean weights, stress-test deformation, validate skeletons against engine profiles, and set up facial shape keys, visemes, and corrective drivers in Blender 5.3+ over the official Blender Lab MCP. Retargeting, clip baking, and loop checks live in [animation-guide.md](animation-guide.md).

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract, scene inspection, and saving, and with [animation-guide.md](animation-guide.md) for retargeting, baking clips, and loop verification. Cloth fitting, weight transfer for garments, and hair grooming are in [clothing-hair-guide.md](clothing-hair-guide.md); format selection, export presets, and re-import checks are in [export-optimization-guide.md](export-optimization-guide.md); mesh QA profiles are in [asset-qa-guide.md](asset-qa-guide.md).

## Contents

- [Pick the Rigging Path](#pick-the-rigging-path)
- [Tooling and Invocation](#tooling-and-invocation)
- [Build a Rigify Rig](#build-a-rigify-rig)
- [Custom Armatures, IK/FK, and Controls](#custom-armatures-ikfk-and-controls)
- [Bind Meshes and Repair Weights](#bind-meshes-and-repair-weights)
- [Stress-Pose Deformation Review](#stress-pose-deformation-review)
- [Rig and Skin Checks](#rig-and-skin-checks)
- [Facial Shape Keys, Visemes, and Correctives](#facial-shape-keys-visemes-and-correctives)
- [Deformation Validation and Export Handoff](#deformation-validation-and-export-handoff)
- [Common Pitfalls](#common-pitfalls)

## Pick the Rigging Path

Identify the working skeleton, the deform skeleton, the rest pose, and the target profile before changing anything. Reuse an existing rig when the job is weight repair or animation; generating a new skeleton changes how meshes, constraints, and actions refer to bones.

| Situation | Path | Tool |
|---|---|---|
| New humanoid biped needing IK/FK, stretchy limbs, face controls, and an engine skeleton | Rigify metarig → fit → generate → optional game skeleton | `../scripts/rigify_build.py` |
| Mechanical prop, vehicle, or creature outside the metarig set | Custom armature with direct bone data and constraints | [Custom Armatures, IK/FK, and Controls](#custom-armatures-ikfk-and-controls) |
| Fresh mesh needs weights or auto-weights left vertices behind | Bind/rebind with automatic or proxy weights + cleanup | `../scripts/bind_mesh.py` |
| Prove joints survive extremes (elbows, knees, shoulders, hips, spine, neck) | Stress-pose action + rendered review | `../scripts/stress_poses.py` |
| Engine delivery audit (generic, Roblox R15, Unity humanoid, Unreal mannequin) and safe auto-fix | Skeleton + skin check | `../scripts/rig_check.py` |
| Facial expressions, lip-sync visemes, ARKit morphs, mirrored/split keys, controller drivers | Shape-key toolkit | `../scripts/shapekeys.py` |
| Control rig is animated and needs baked FK on the export skeleton | Bake + loop check | [animation-guide.md](animation-guide.md) |
| Exported FBX/GLB/USD must be verified | Export presets + re-import | [export-optimization-guide.md](export-optimization-guide.md) |

## Tooling and Invocation

| Script | Purpose | MCP inside `execute_blender_code` | Headless |
|---|---|---|---|
| `../scripts/rigify_build.py` | Add/fit a Rigify metarig, generate the control rig, build `GAME_<rig>` | `rigify_build.run(add="basic_human", fit="Body")` | `python ../scripts/run_in_blender.py --blend body.blend --tool rigify_build -- --help` |
| `../scripts/bind_mesh.py` | Robust automatic / proxy / envelope / empty weights + cleanup | `bind_mesh.run(armature="rig", meshes=["Body"])` | `python ../scripts/run_in_blender.py --blend control.blend --tool bind_mesh -- --armature rig --meshes Body --limit 4 --save skinned.blend` |
| `../scripts/stress_poses.py` | Create or clear a `QA_Stress` action with extreme deformation test poses | `stress_poses.run(armature="rig")` | `python ../scripts/run_in_blender.py --blend skinned.blend --tool stress_poses -- --armature rig --save stress.blend` |
| `../scripts/rig_check.py` | Skeleton/skin validation with profiles and optional safe fixes | `rig_check.run(armature="rig", meshes=["Body"], profile="game")` | `python ../scripts/run_in_blender.py --blend skinned.blend --tool rig_check --require-pass -- --armature rig --meshes Body --profile game` |
| `../scripts/shapekeys.py` | ARKit/viseme channels, split, mirror, report, controller drivers | `shapekeys.run(mesh="Head", report=True)` | `python ../scripts/run_in_blender.py --blend actor.blend --tool shapekeys -- --mesh Head --report` |

Invocation contract:

- **From MCP:** prepend the skill scripts directory (`<skill-dir>` is the absolute path of the installed `blender-uber-guide` folder that contains `scripts/`), import by module name, and call `run(**kwargs)`; every call returns a JSON-safe dict. `ok: true` only means the script executed — check `pass`, `errors`, `warnings`, `missing_roles`, `unweighted_verts`, and `unsculpted` for the verdict. Scripts under `../scripts/` are vendored from EL4CTEO/blender-skills (see [ATTRIBUTION.md](../ATTRIBUTION.md)).

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import rigify_build, bind_mesh, rig_check, shapekeys

print(rigify_build.run(add="basic_human", fit="Body"))
```

- **Headless:** query the real option schema with `python ../scripts/run_in_blender.py --blend FILE --tool NAME -- --help`. The runner uses factory startup unless `--user-prefs` is passed; `rigify_build` enables the bundled Rigify add-on for the session when missing. `--require-pass` (before `--`) exits 3 unless the result has `pass: true` — use it for `rig_check` and `qa_check`. `--save FILE.blend` is handled by the shared CLI after a successful run; from MCP save with `bpy.ops.wm.save_as_mainfile` ([core-workflow-guide.md](core-workflow-guide.md)). Work on copies or pass `--save out.blend`; never overwrite production files.
- **CLI save is not a `run()` kwarg:** `--save` is stripped by the shared CLI; MCP callers save explicitly after checking the returned dict.

## Build a Rigify Rig

Rigify is bundled with Blender. Use it for humanoid bipeds (and metarigs for quadrupeds and creatures); the generated rig provides IK/FK limb switches, stretchy limbs, spine bend/twist controls, and custom bone shapes (the `human` metarig adds face controls).

Pipeline: `body.blend` → add + fit → `fitted.blend` → place joints → `generate` → `control.blend` → optional `--game-skeleton` → `game_rig.blend` → bake ([animation-guide.md](animation-guide.md)) → export ([export-optimization-guide.md](export-optimization-guide.md)).

### 1. Add and fit a metarig

```bash
python ../scripts/run_in_blender.py --blend body.blend --tool rigify_build -- \
  --add basic_human --fit Body --save fitted.blend
```

- `--add` choices: `basic_human` (game-friendly; pair with separate facial shape keys), `human` (detailed face rig; add `--no-face` to strip face bones for games), `basic_quadruped`, `horse`, `wolf`, `cat`, `bird`, `shark`.
- `--fit Body` scales the metarig uniformly to the mesh height and aligns its XY center and lowest point to the mesh bounding box; result field `fit_scale`. It **cannot infer anatomical pivots** — you still place joints. With `--fit`, the metarig object is named `META_<fit>` (here `META_Body`); without it, `metarig`. Read the returned `metarig` name.
- `--no-face` removes the `face` bone hierarchy from the metarig and returns `face_bones_removed`; use it when the face will be driven by shape keys instead of Rigify face controls.
- Do not chain `--generate` onto this first run: place the joints first, save as `fitted.blend`, then generate.

### 2. Place joints in X-ray orthographic views

Check feet, knees, femoral heads, pelvis, shoulders, elbows, and wrists in orthogonal X-ray views (front/side/top). Joints sit inside the volume, elbows and knees keep a slight bend in the desired IK plane, and the rest pose matches the intended retargeter (A or T).

```python
import bpy

meta = bpy.data.objects["META_Body"]
bpy.context.view_layer.objects.active = meta
meta.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
eb = meta.data.edit_bones
eb["upper_arm.L"].head = (0.16, 0.0, 1.42)
eb["upper_arm.L"].tail = (0.42, 0.02, 1.40)
eb["forearm.L"].head = eb["upper_arm.L"].tail
bpy.ops.object.mode_set(mode="OBJECT")
```

- In Blender 5.x, bone selection uses `pose_bone.select` / `edit_bone.select` and bone collections; prefer data-level `head` / `tail` / `roll` edits inside Edit Mode.
- Keep a mild pre-bend at elbows and knees along the IK bend direction; perfectly straight chains make IK flip.
- Save the fitted result as `fitted.blend` before generating.

### 3. Generate the control rig

```bash
python ../scripts/run_in_blender.py --blend fitted.blend --tool rigify_build -- \
  --metarig META_Body --generate --save control.blend
```

- The script selects only the metarig, enables Rigify if needed, and calls `bpy.ops.pose.rigify_generate()`. Failure raises `rigify_generate failed (check metarig bone types / Rigify messages)`.
- Result fields: `rig` (the generated rig object name; examples below assume `rig` — substitute the returned name), `bones`, and `deform_bones`. When `--fit` is passed alongside `--generate`, the rig is renamed `RIG_<fit>`.
- The metarig is hidden in the viewport (`meta.hide_set(True)`) but kept in the file so you can regenerate after edits.
- Bone prefixes: control bones (what animators select), `DEF-` deform bones (weight meshes to these), `ORG-` original bones, `MCH-` mechanism bones. Animate controls, weight to `DEF-` / game bones, and never key `ORG-` or `MCH-` directly.

### 4. Build an engine-ready game skeleton (`--game-skeleton`)

The generated Rigify rig is a control rig (IK/FK, `ORG-`, `MCH-`); engines need a clean deform hierarchy. Use a copy of the validated bind and pass `--rig` (or combine with `--generate`):

```bash
python ../scripts/run_in_blender.py --blend control.blend --tool rigify_build -- \
  --rig rig --game-skeleton --save game_rig.blend
```

What `game_skeleton()` builds (result under `game_skeleton: {name, bones, retargeted_meshes}`):

- Creates armature object `GAME_<rig>` at the rig's world matrix with a non-deform `root` bone at the origin plus one deform bone per `use_deform` bone of the control rig, copying `head` / `tail` / rest matrix (`bones` counts deform bones + root).
- Parents each game bone to its nearest deform ancestor, collapsing through `ORG-` / `MCH-` helpers with `DEF-` name correspondence; `use_connect = False`.
- Adds a `COPY_TRANSFORMS` constraint on every game bone targeting the matching control-rig bone (and `root` targeting the rig's `root` if present), so the game skeleton follows the control rig live until baking.
- Re-targets every mesh whose `ARMATURE` modifier points at the rig: `modifier.object` becomes the game skeleton, `DEF-` prefixes are stripped from vertex groups (and from bone names) unless `--keep-prefix` (`strip_prefix=False`), and meshes parented to the rig are re-parented to the game skeleton with world matrix preserved (`retargeted_meshes`).
- Refuses to overwrite an existing `GAME_<rig>` and raises if the rig is not an armature or has no deform bones.

The constrained game skeleton is an intermediate: bake animation onto it with `bake_action.py` (which mutes its constraints so exporters see baked FK) and validate it with `rig_check.py` + `check_export` before delivery ([animation-guide.md](animation-guide.md), [export-optimization-guide.md](export-optimization-guide.md)).

## Custom Armatures, IK/FK, and Controls

Use direct `bpy` armature data when Rigify's metarigs do not fit (props, mechanical rigs, unusual creatures).

```python
import bpy

arm_data = bpy.data.armatures.new("ARM-prop")
arm_obj = bpy.data.objects.new("ARM-prop", arm_data)
bpy.context.collection.objects.link(arm_obj)
bpy.context.view_layer.objects.active = arm_obj

bpy.ops.object.mode_set(mode="EDIT")
root = arm_data.edit_bones.new("Root")
root.head, root.tail = (0.0, 0.0, 0.0), (0.0, 0.0, 0.2)
lid = arm_data.edit_bones.new("Hinge")
lid.head, lid.tail = (0.0, 0.0, 0.2), (0.3, 0.0, 0.2)
lid.parent = root
lid.use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")
```

Armature rules:

- Bones point along local **Y**; `roll` controls local X/Z orientation. Recalculate roll after mirroring or use a symmetrize workflow.
- Keep one hierarchy root at the world origin, apply armature object transforms (scale 1, rotation 0) before binding, and avoid zero-length bones; `rig_check.py` checks all of these.
- Build deform and control layers separately (control bones, deform bones, mechanism bones) so animators select clean controls; custom bone shapes come from a hidden `WGT-*` widget collection:

```python
import bpy

rig = bpy.data.objects["ARM-prop"]
pose_bone = rig.pose.bones["Hinge"]
pose_bone.custom_shape = bpy.data.objects["WGT-circle"]
pose_bone.custom_shape_scale_xyz = (1.5, 1.5, 1.5)
```

Keep widget meshes in a dedicated hidden `WGT-*` collection and hide them from render; create each widget once and reuse it across bones.

IK/FK and constraint reference:

| Need | Setup |
|---|---|
| FK chains (arcs, waving, secondary, pose-to-pose) | Rotate parents; children follow. FK is the default. |
| IK targets (planted feet/hands, reach) | Add an `IK` constraint on the last bone in the chain with `target`, `subtarget`, `chain_count`, and a `pole_target` / `pole_subtarget` so elbows/knees bend in a predictable plane. |
| IK/FK switching per shot | Rigify provides it built in. Custom rigs need separate FK and IK chains plus a mechanism chain that copies from one or the other based on a custom property, with deform bones following the mechanism chain. |
| Limits and ground contact | `LIMIT_ROTATION`, `LIMIT_LOCATION`, `LIMIT_SCALE`, `FLOOR`. |
| Aiming / tracking (eyes, heads) | `DAMPED_TRACK` or `TRACK_TO`. |
| Attach / detach props | `CHILD_OF` constraint or bone parenting. |
| Stretchy limbs | `STRETCH_TO`, or IK stretch. |

```python
rig = bpy.data.objects["ARM-prop"]
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="POSE")

hand = rig.pose.bones["Hand"]
ik = hand.constraints.new("IK")
ik.target = rig
ik.subtarget = "Hand_IK_Target"     # bone on the rig (or point target at an empty and omit subtarget)
ik.chain_count = 2
ik.pole_target = rig
ik.pole_subtarget = "Elbow_Pole"   # optional, prevents elbow flips
bpy.ops.object.mode_set(mode="OBJECT")
```

Constraints stay live on the control rig; baked clips on the export skeleton come from [animation-guide.md](animation-guide.md).

## Bind Meshes and Repair Weights

`bind_mesh.run(armature=None, meshes=None, method="auto", limit=4, clean=0.01)` binds named meshes to an armature and cleans deform weights.

```bash
python ../scripts/run_in_blender.py --blend control.blend --tool bind_mesh -- \
  --armature rig --meshes Body --limit 4 --save skinned.blend
```

1. **Preserve existing paint before rebinding.** `bind_mesh` removes every existing `ARMATURE` modifier on the named meshes before binding. If weights were hand-painted, keep a copy of the mesh/vertex groups or bind into a new file.
2. **Pick the method.**

| `--method` | Behavior | Use when |
|---|---|---|
| `auto` (default) | Bone heat (`ARMATURE_AUTO`); if more than 2% of vertices end up unweighted, falls back to the voxel-proxy transfer per mesh | Normal manifold body, clothing, props |
| `proxy` | Duplicates the mesh, voxel-remeshes the copy (`voxel_size = max_dimension / 150`), binds the proxy with bone heat, transfers weights back with a `DATA_TRANSFER` modifier (`VGROUP_WEIGHTS`, `POLYINTERP_NEAREST`), then removes the proxy | Non-manifold, kitbashed, or AI-generated meshes, or when heat weighting fails |
| `envelope` | `ARMATURE_ENVELOPE` using bone envelopes | Quick blockout with tuned envelopes |
| `empty` | `ARMATURE_NAME`: parent + vertex groups by bone name only, no weights, no cleanup | Manual weight painting from scratch |

3. **Let the scale guard work.** Bone heat silently fails on very small or very large rigs (for example FBX/Mixamo rigs at 0.01 object scale put every vertex 100% on the root). When mesh height is outside 0.5–20 m, `bind_mesh` scales the rig/meshes to ~1.8 m, binds, then restores world transforms and adds a `note` to the result. Do not pre-scale manually; verify the report instead.
4. **Cleanup is automatic** for every method except `empty`, and only touches deform bone groups: removes weights below `--clean` (default `0.01`, threshold must be in `[0, 1)`), limits each vertex to `--limit` influences (default 4, must be ≥1, via `vertex_group_limit_total`), and normalizes deform groups (`vertex_group_normalize_all`, `lock_active=False`).
5. **Read the report per mesh:** `method` (`proxy` shows the fallback ran), `groups`, `unweighted_verts`, `max_influences`. Require `unweighted_verts == 0` and `max_influences <= limit`; `ok: true` alone does not mean the bind is usable.
6. **Prove deformation** with [Stress-Pose Deformation Review](#stress-pose-deformation-review) and [Rig and Skin Checks](#rig-and-skin-checks).

Weighting standards:

- Every vertex must be influenced by at least one deform bone; deform weights sum to 1.0 per vertex.
- Games expect at most **4 influences per vertex**; `rig_check.py` reports `over_<limit>` per mesh.
- Add 2–3 support edge loops around bending joints; paint smooth falloffs at shoulders, elbows, hips, and knees instead of relying on auto-weights alone.
- Mirror weights (`X-Mirror` weight paint) on symmetric characters; keep rigid accessories on a single bone so they do not shear.
- Remove weights from the root and non-deform bones before export (Roblox forbids root weights; `rig_check` reports these counts for every profile).

MCP equivalent: `bind_mesh.run(armature="rig", meshes=["Body"], method="auto", limit=4)`. The `bind_mesh.cleanup(ob, limit=4, clean=0.01)` helper is reused by `rig_check --fix`.

## Stress-Pose Deformation Review

`stress_poses.run(armature=None, clear=False)` creates a `QA_Stress` action containing five extreme test poses plus rest, so deformation can be judged in renders instead of trusting auto-weights. It works on Rigify control rigs (poses FK controls and sets `IK_FK` custom properties to 1.0 so FK drives limbs) and on plain/game skeletons (Rigify `DEF-`, Mixamo, UE, Roblox R15 names). The character must face **-Y** with **Z up** (left side is +X when facing -Y).

```bash
python ../scripts/run_in_blender.py --blend skinned.blend --tool stress_poses -- \
  --armature rig --save stress.blend
python ../scripts/run_in_blender.py --blend stress.blend --tool stress_poses -- \
  --armature rig --clear
```

| Frame | Pose keyed | Inspect for | Typical correction |
|---|---|---|---|
| 1 | Rest | Double transforms or detached clothing | Check parent inverse, object scale, Armature modifier order (one Armature modifier) |
| 10 | Arms raised (upper arms ±70°) | Shoulder collapse, chest pulled along | Spread clavicle and upper-arm influence across support loops |
| 20 | Arms forward, elbows bent 130° | Creasing, forearm twist | Adjust outer bend falloff, twist distribution, or add a corrective |
| 30 | Left hip flex + knee 120° | Pinched knee, lost hip volume, foot drag | Move the knee pivot, refine thigh-to-pelvis transition |
| 40 | Both legs crouch (thigh −100°, shin 130°) | Knee/hip pinching on both sides, symmetry | Same as frame 30 on both sides; compare L/R |
| 50 | Spine twist 45° + head turn 70° | Neck shear, sliding accessories | Check spine roll and rigid attachment weights |

Behavior and result fields:

- Each test rotation is applied about a **world axis through the bone head** (rig-agnostic: bone roll does not skew the test). Role regexes find limb/spine/head bones across Rigify (`*_fk` controls preferred over `DEF-`), Mixamo, UE, Roblox R15, and `.L`/`.R` or Left/Right names; `MCH-`/`ORG-` bones are skipped.
- Keys `location`, `rotation_quaternion`, `rotation_euler`, and `scale` on all pose bones at frames `[1, 10, 20, 30, 40, 50]`, sets scene range to 1–50, stores previous action, slot identifier, frame range, and `IK_FK` values as custom properties on the armature, and returns `{"ok": true, "action": "QA_Stress", "frames": [1, 10, 20, 30, 40, 50], "bones_used": {...}, "missing_roles": [...]}`.
- **Read `missing_roles`:** any missing role means that motion was never tested — rename bones to a recognized pattern or pose manually. If no roles are recognized at all, the script restores the armature and raises an error.
- **Review in renders or screenshots:** set the frame, then render stills (or take an MCP viewport screenshot of the posed frame; screenshots require an interactive GUI and may return `null` in JS while the image is still attached — see [setup-guide.md](setup-guide.md) and [core-workflow-guide.md](core-workflow-guide.md)):

```python
import os
import bpy

scene = bpy.context.scene
out_dir = r"D:\work\rig_qa"
os.makedirs(out_dir, exist_ok=True)
for frame in [1, 10, 20, 30, 40, 50]:
    scene.frame_set(frame)
    scene.render.filepath = os.path.join(out_dir, f"stress_{frame:03d}.png")
    bpy.ops.render.render(write_still=True)
```

- **`--clear` restores the previous state:** if the active action is the stored `QA_Stress` action, it resets pose matrices, re-assigns the previous action and matching slot, restores `IK_FK` values and the original frame range if the range is still 1–50, removes the action if no users remain and it is owned by `stress_poses`, and returns `{"ok": true, "cleared": true}` (or `false` when there was nothing to restore).
- **Keep stress work in a separate file** (`stress.blend`); do production animation and export from `skinned.blend` so `QA_Stress` never ships.

## Rig and Skin Checks

`rig_check.run(armature=None, meshes=None, profile="game", fix=False, limit=4)` validates skeleton structure and skin weights, and can clean weights in place. Without `--meshes`, it checks every mesh with an Armature modifier pointing at the armature.

```bash
python ../scripts/run_in_blender.py --blend skinned.blend --tool rig_check --require-pass -- \
  --armature rig --meshes Body --profile game
python ../scripts/run_in_blender.py --blend skinned.blend --tool rig_check -- \
  --armature rig --meshes Body --profile roblox --fix --save skinned_fixed.blend
```

What it reports (result keys `ok`, `pass`, `errors`, `warnings`, `bones`, `deform_bones`, `profile`, `skin`, `fixed`):

| Area | Errors (`pass: false`) | Warnings / reported metrics |
|---|---|---|
| Armature transforms | Object scale not 1 or `rotation_euler` non-zero | — |
| Hierarchy | Zero-length bones (`b.length < 1e-5`) | More than one root/deform root; root bone not at world origin; more than 300 deform bones; L/R bones without a mirror partner; bone roll asymmetric versus mirror |
| Constraints | — | Deform bones with enabled (unmuted) constraints — bake before export |
| `profile="roblox"` | Missing any of the 15 R15 bones (`profile.r15_missing`); unweighted or >limit vertices; weights on root bones | — |
| `profile="unity"` | — | `profile.humanoid_map` slots that failed name-pattern mapping (map manually in Unity Avatar) |
| `profile="unreal"` | — | `profile.mannequin_missing`: UE mannequin bone names absent (IK Retargeter needs manual chains) |
| Skin per mesh (`skin[mesh]`) | `unweighted` vertices; `over_<limit>` vertices with more than `--limit` deform influences | `not_normalized` (sum differs from 1 by > 0.01), `weights_on_root`, `weights_on_nondeform`, `groups_without_bone` (non-bone groups such as masks are preserved), `asymmetric_verts_sampled`, `deform_bones_without_group`, `verts` |

- **`pass = not errors`.** Warnings never fail `pass`, but triage every one; `--require-pass` exits 3 when `pass` is false.
- **`--fix`** runs the shared `cleanup(ob, limit=limit, clean=0.001)` on every checked mesh: removes tiny deform weights, limits total deform influences to `--limit`, and normalizes deform groups. It returns `"fixed": true` and recomputed skin metrics. Verify you passed the right armature/meshes before applying it; a sampled symmetry warning can reflect an intentional asymmetry, and non-bone mask groups are left untouched. Re-run without `--fix` after fixing.
- **Muted constraints are ignored:** after `bake_action.py` mutes the game skeleton's `COPY_TRANSFORMS` constraints on the export copy, they no longer raise the "constraints on deform bones" warning.
- **Profile limits:** a generic generated hierarchy does not establish engine compliance. For Unity inspect `humanoid_map`; for Unreal verify retarget chains and root motion; for Roblox R15 start from the engine's target template and follow the Roblox export notes ([export-optimization-guide.md](export-optimization-guide.md)). Roblox dynamic heads have their own pose specification separate from generic morph targets.
- **MCP:** `rig_check.run(armature="rig", meshes=["Body"], profile="game")`.

## Facial Shape Keys, Visemes, and Correctives

Decide the facial control contract first: tracked expression shape set, lip-sync viseme set, bones for rotations such as jaw and gaze, or a hybrid where the destination supports both. Confirm the neutral pose and the left/right convention before authoring keys. **Local +X is treated as character left.** Preserve vertex count and vertex order once keys exist; keep separate eyes, teeth, and tongue aligned with jaw and eye controls; avoid driving jaw motion with both a bone and a morph.

`shapekeys.run(mesh=None, create=None, split=None, mirror=None, report=False, drivers=None, falloff=0.02, style="arkit")` operates on one mesh object.

| Task | CLI (`--tool shapekeys -- ...`) | MCP `shapekeys.run(...)` | Key result fields |
|---|---|---|---|
| Inspect keys / sculpt status | `--mesh Head --report` | `mesh="Head", report=True` | `keys`, `unsculpted`, `max_offset`, `arkit_missing` |
| Create missing ARKit-52 channels | `--mesh Head --create arkit --report --save channels.blend` | `mesh="Head", create="arkit", report=True` | `created`, `arkit_missing` |
| Create missing 15 viseme channels | `--mesh Head --create visemes --report` | `mesh="Head", create="visemes", report=True` | `created` |
| Split a symmetric key into L/R | `--mesh Head --split eyeBlink --falloff 0.015 --report --save split.blend` | `mesh="Head", split="eyeBlink", falloff=0.015` | `split` |
| Mirror one side to the other | `--mesh Head --mirror browDownLeft` | `mesh="Head", mirror="browDownLeft"` | `mirrored` |
| Wire a 0–1 driver controller | `--mesh Head --drivers FaceCtrl` | `mesh="Head", drivers="FaceCtrl"` | `drivers` |

What each operation does (verified in source):

- **`--report`:** on a mesh with no shape keys and no other action, returns `keys: 0` and creates nothing. With keys, measures each key block's maximum per-vertex displacement from `Basis` (index 0): `unsculpted` lists keys with max displacement below `1e-6` (empty channels that look created but deform nothing), `max_offset` lists the others, and `arkit_missing` lists missing ARKit channels when `--create arkit` ran or any ARKit name is present.
- **`--create arkit` / `--create visemes`:** creates a `Basis` key if needed, then adds every missing name at `value = 0.0` with `from_mix = False` (zero deformation until sculpted or populated from corresponding geometry). The ARKit set is the 52-channel naming (`browDownLeft`, `browDownRight`, `cheekPuff`, `eyeBlinkLeft`, … `jawOpen`, `mouthSmileLeft`, … `tongueOut`); the viseme set is 15 keys: `viseme_sil`, `viseme_PP`, `viseme_FF`, `viseme_TH`, `viseme_DD`, `viseme_kk`, `viseme_CH`, `viseme_SS`, `viseme_nn`, `viseme_RR`, `viseme_aa`, `viseme_E`, `viseme_I`, `viseme_O`, `viseme_U`.
- **`--split NAME [--falloff F] [--style arkit|dot]`:** divides the source key's delta from `Basis` across local **X = 0** with smooth weight `clip(0.5 + x / (2 * falloff), 0, 1)` (positive X = character left). Creates or updates `<NAME>Left` / `<NAME>Right` for `style="arkit"` (default) or `<NAME>.L` / `<NAME>.R` for `style="dot"`. Use a sculpted, symmetric source; verify the two deltas sum back to the source, and leave the unsplit key's `value` at 0 so it does not double the expression.
- **`--mirror NAME`:** derives the target by swapping `Left` ↔ `Right` or `.L` ↔ `.R`, creates it if missing, copies source coordinates, makes it active, and calls `bpy.ops.object.shape_key_mirror(use_topology=False)` with an object context override, then restores the active key index. **Existing target coordinates are replaced** — back up the target first; inspect center-line vertices and asymmetric regions manually; use an explicit correspondence map for meshes whose sides do not match.
- **`--drivers CTRL`:** creates an empty controller object named `CTRL` if absent (and links it into the scene), adds missing custom properties (`min 0.0`, `max 1.0`, soft range 0–1, default `0.0`), and adds an `AVERAGE` driver on each non-Basis key block's `value` with one `SINGLE_PROP` variable reading `CTRL["<key name>"]`. Already-driven keys are skipped and reported in `already_driven`; `count` is the number wired. Because the driver is `AVERAGE` (not a Python expression), it evaluates without script permission.
- **Authoring shapes in `bpy`:** work on one expression at a time with the rest neutral. `mesh.shape_key_add(name="Smile", from_mix=False)` starts from the reference shape; `from_mix=True` captures the current mix. Set new values explicitly (`kb.value = 0.0`). A blink should follow the eyeball surface and close at the lid margin (test gaze extremes); lip closure needs contact in profile plus clean corners at a moderate jaw opening.

Corrective keys and drivers:

```python
import bpy

face = bpy.data.objects["Head"]
kbs = face.data.shape_keys.key_blocks
corr = kbs["mouthSmile_jawOpen"]          # corrective key to drive
drv = corr.driver_add("value").driver
drv.type = "SCRIPTED"

a = drv.variables.new()
a.name = "smile"
a.type = "SINGLE_PROP"
a.targets[0].id_type = "KEY"
a.targets[0].id = face.data.shape_keys
a.targets[0].data_path = 'key_blocks["mouthSmileLeft"].value'

b = drv.variables.new()
b.name = "jaw"
b.type = "SINGLE_PROP"
b.targets[0].id_type = "KEY"
b.targets[0].id = face.data.shape_keys
b.targets[0].data_path = 'key_blocks["jawOpen"].value'

drv.expression = "smile * jaw"             # activates only where both contribute
assert drv.is_valid
```

- Drive correctives from local joint rotation or from contributing shape-key values; verify zero influence at rest, full influence at the extreme, smooth interpolation between, and no effect in unrelated regions.
- Drivers do not travel reliably to every engine; recreate them in the destination or bake supported channels into keys on the export copy.
- **Verify the expression set:** preview neutral, 50%, full influence, opposing sides, and combinations such as blink + squint or jaw open + smile. A nonzero `max_offset` can still be a stray vertex — inspect unaffected regions and silhouettes.
- **Blender 5.3.0 caveat:** avoid applying driven keys to `Basis`; prefer 5.3.1+ for that operation.
- **Delivery:** export morph targets (glTF/FBX shape keys) and re-open the delivered file headless with `check_export.py --require morphs`; verify names, directions, normals, and runtime driver behavior ([export-optimization-guide.md](export-optimization-guide.md)). Mapping ARKit names alone does not produce a Roblox dynamic head — that rig has its own pose specification.

## Deformation Validation and Export Handoff

Run this gate before any engine delivery:

1. **Skeleton clean:** `rig_check --require-pass` returns no errors; triage warnings (roll, mirror pairing, root, constraints).
2. **Bind clean:** `bind_mesh` report shows `unweighted_verts == 0` and `max_influences <= 4`; `rig_check --fix` applied only if needed, then re-checked without `--fix`.
3. **Deformation reviewed:** all six stress poses rendered and inspected; joint corrections re-tested; `QA_Stress` is not in the production file.
4. **Motion baked and loop-checked:** control-rig clips baked onto the export skeleton with `bake_action.py`, verified with `loop_check` through the runner using `--require-pass`, with root motion compared before and after ([animation-guide.md](animation-guide.md)).
5. **Game skeleton clean:** target constraints muted/cleaned after baking; re-run `rig_check` on the export skeleton with the destination profile (`game`, `roblox`, `unity`, `unreal`).
6. **Export and re-import:** export with the destination preset (`export_asset.py`) and re-import-verify the delivered file headless with `run_in_blender.py --tool check_export --require-pass -- --require skin animation` (add `morphs` for faces) — format rules, presets, and verification details live in [export-optimization-guide.md](export-optimization-guide.md). Mesh-level QA (z-fighting, floating parts, UVs, missing textures) follows [asset-qa-guide.md](asset-qa-guide.md).
7. **Report what was actually verified:** name the poses, frames, profiles, and checks that ran; a check skipped is a gap, not a pass.

Engine export rules for rigs:

- **One armature per character** with a single hierarchy root; applied transforms; consistent bone names (ASCII, no spaces) and side suffixes; mirrored bone roll.
- **Max 4 bone influences per vertex**, normalized, on deform bones only; no weights on root or non-deform bones (Roblox forbids root weights).
- **Bake constraints and drivers** on deform bones before export; engines ignore Blender constraint stacks. `bake_action.py` mutes target constraints and writes keyed actions; `--follow` restores live constraints on the control copy.
- **Preserve the source rig:** keep the Rigify control rig and metarig in the source `.blend`; export the cleaned game skeleton and skinned meshes.
- **Verify each delivered file by re-import**, comparing geometry, skinning, morph names, and motion at sampled frames; do not assume an NLA track or driver survived export.

## Common Pitfalls

- **Rigify generation fails or produces nothing** — the add-on is not enabled, the metarig is not selected/active, or metarig bone types are invalid → `rigify_build` enables Rigify and selects the metarig for you; run `--generate` from the returned metarig name and read Rigify's report if `rigify_generate failed` is raised.
- **`--fit` ran but joints still deform badly / IK flips** — fitting only scales and grounds the metarig; it cannot infer anatomical pivots → place feet, knees, femoral heads, pelvis, shoulders, elbows, and wrists in X-ray orthographic views, keep a slight pre-bend in the IK plane, and regenerate.
- **Examples reference `rig` but the generated rig has a different name** — Rigify names the generated object itself, and `--fit` alongside `--generate` renames it `RIG_<fit>` → read the returned `rig` string and substitute it in every later command. Keep the metarig; it is only hidden in the viewport for regeneration.
- **`--game-skeleton` errors on rerun or on the wrong object** — `GAME_<rig>` already exists, the rig has no deform bones, or the object is not an armature → reuse or rename the existing skeleton; build the game skeleton once from a validated bind copy.
- **Game skeleton never moves or exports without animation** — its `COPY_TRANSFORMS` constraints are only live links to the control rig → animate on the control rig, bake onto `GAME_<rig>` with `bake_action.py` (which mutes the constraints), then export and re-import check ([animation-guide.md](animation-guide.md), [export-optimization-guide.md](export-optimization-guide.md)).
- **Armature transforms or zero-length bones break binding/export** — unapplied scale/rotation and zero-length bones are hard errors in `rig_check` → apply armature transforms, delete or fix zero-length bones, keep one root at the origin, and re-run `rig_check --require-pass`.
- **IK elbow or knee flips unpredictably** — IK chain has no pole target or the rest chain is perfectly straight → add a pole target bone/empty (`pole_target`, `pole_subtarget`) in the bend direction and keep a slight bend in the rest pose.
- **Limbs twist when posed** — asymmetric bone roll on mirrored bones → recalculate roll or symmetrize L/R bones; `rig_check` warns when mirrored `z_axis` values are asymmetric.
- **Weights collapse to the root or joints barely move after binding** — bone heat failed on a tiny/huge rig (for example 0.01-scale Mixamo/FBX rig) or on a non-manifold/kitbashed mesh → let `bind_mesh` bind at ~1.8 m and restore transforms (check the result `note`), and use `--method proxy` for non-manifold or AI/kitbashed geometry; inspect `max_influences` and joint motion instead of trusting `ok`.
- **`bind_mesh` returns `ok` but some vertices stay unweighted** — the auto→proxy fallback triggers only when more than 2% of vertices are unweighted → always read `unweighted_verts` and `method` per mesh; `rig_check` turns any unweighted vertex into an error. Rebinding strips existing Armature modifiers, so back up hand-painted weights first.
- **Mesh detaches, doubles, or stretches at the rest pose** — missing or duplicate Armature modifiers, wrong parent inverse, or unapplied mesh/armature scale → check stress frame 1, keep exactly one Armature modifier per skinned mesh, align parent inverse and scale, and keep the armature above the modifier order.
- **Joints crease or pinch at elbows, knees, hips, or shoulders** — auto-weights alone are rarely enough at bends → paint/smooth falloffs, spread clavicle/upper-arm influence across support loops, add 2–3 loops at joints, and use corrective shape keys where rotation extremes demand it.
- **`rig_check --fix` changed weights you wanted to keep** — `--fix` rewrites deform weights (clean < 0.001, limit, normalize) on every checked mesh; symmetry warnings can be intentional, and masks/non-bone groups stay → confirm the armature and mesh list first, save to a new file, and inspect a copy before overwriting anything.
- **Rig passes `game` profile but fails the destination engine** — profiles are pattern heuristics, not compliance certificates → for Unity inspect `profile.humanoid_map`; for Unreal verify mannequin names, retarget chains, and root motion; for Roblox R15 start from the target template and verify weights on root are zero.
- **Stress poses leave `missing_roles` or look skewed** — bone names are not recognized, the character does not face -Y with Z up, or a custom rig lacks the expected `IK_FK` property → rename bones to recognized patterns or pose manually; fix orientation; remember `stress_poses` only sets `IK_FK = 1.0` on bones that already have that property.
- **Stress-pose review pollutes production work** — `QA_Stress` was left active or edited in place → review from a separate `stress.blend`, clear with `stress_poses --clear` to restore the previous action/slot/range/`IK_FK` values, and keep `skinned.blend` clean. Missing a role means that motion was never tested.
- **Created facial keys show `unsculpted` / expression does nothing** — `--create arkit` or `--create visemes` only adds zero-value channels → sculpt or populate each key from reference geometry and confirm `max_offset > 0` with `--report`.
- **Shape key sculpt loses edits or morph targets break** — sculpting was not committed (left Edit Mode) or vertex count/order changed after keys existed → exit Edit Mode to commit, never add/remove/reorder vertices once keys exist, and keep sheets/eyes/teeth on aligned, separately keyed meshes.
- **`--split` result does not reproduce the source key** — source was not symmetric/sculpted or `--falloff` is too narrow/wide, or the unsplit key's value was left non-zero (for example 1.0, double-driving the expression) → use a sculpted symmetric source, tune `falloff` in local units, verify the two deltas sum to the source, and leave the unsplit key's value at 0. Positive local X is character left.
- **`--mirror` overwrote good keys or mirrored asymmetrically** — existing target coordinates are replaced and `shape_key_mirror` uses positional symmetry → save the source, inspect center-line vertices and asymmetric regions manually, and use an explicit correspondence map for non-matching sides.
- **Drivers don't reach the game engine or crash on export** — controller drivers (`--drivers`), corrective drivers, and custom properties are Blender-side; engines ignore or mishandle them → recreate drivers in the destination or bake supported channels to keys; re-import and test runtime driver behavior. Verify zero rest influence, full extreme influence, and interpolation between.
- **Applying driven keys to `Basis` misbehaves** — known issue on 5.3.0, addressed in 5.3.1 → avoid applying driven keys to `Basis` on 5.3.0 or work on 5.3.1+.
- **Facial export looks flat or names mismatch** — morph targets were not exported, or ARKit names were assumed to satisfy a Roblox dynamic head → export morph targets, verify with `check_export.py --require morphs`, and treat Roblox dynamic heads as a separate pose specification.
- **Stale preview hides deformation defects** — checking weights only in the rest pose or in a cached viewport → render stress frames 10–50, compare L/R, re-check after every weight fix, and retest the same frames after export.
