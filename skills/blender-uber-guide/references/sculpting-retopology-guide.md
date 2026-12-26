# Sculpting and Retopology Reference Guide

Scope: shape organic and hard-surface forms in Blender 5.3+, manage voxel remesh, Dyntopo, and Multires detail, and retopologize a dense sculpt or scan into a clean low-poly mesh ready for UV unwrap and high-to-low baking.

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract and scene audits, [modeling-guide.md](modeling-guide.md) for polygon base meshes, [uv-texturing-guide.md](uv-texturing-guide.md) for unwrap, packing, and texel density, [texture-baking-guide.md](texture-baking-guide.md) for high-to-low maps, [materials-guide.md](materials-guide.md) for wiring the baked result, and [asset-qa-guide.md](asset-qa-guide.md) for topology and coverage checks.

## Contents

- [Scripts](#scripts)
- [Choose the Surface](#choose-the-surface)
- [Forms and Proportions](#forms-and-proportions)
- [Sculpt Ops with sculpt_ops](#sculpt-ops-with-sculpt_ops)
- [Direct a Live Sculpt](#direct-a-live-sculpt)
- [Voxel Remesh and Dyntopo](#voxel-remesh-and-dyntopo)
- [Retopology with auto_retopo](#retopology-with-auto_retopo)
- [Manual Retopology and Edge Flow](#manual-retopology-and-edge-flow)
- [Polycount Targets](#polycount-targets)
- [Prepare the High-Poly Bake Source](#prepare-the-high-poly-bake-source)
- [Verify Before Handoff](#verify-before-handoff)
- [Common Pitfalls](#common-pitfalls)

## Scripts

Run a tool from MCP inside `execute_blender_code` by adding the skill's `scripts` directory to `sys.path`, importing the module, and calling `run(**kwargs)`; each call returns a JSON-serialisable dict. Headless runs go through `run_in_blender.py`, which finds Blender 5.3+, prints only the JSON result, and adds `"saved"` to the result when `--save` is passed.

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")   # <skill-dir> = installed blender-uber-guide folder
import sculpt_ops
result = sculpt_ops.run(objects=["Rock"], ops=["remesh=0.02", "smooth=2"])
```

| Script | MCP call (inside `execute_blender_code`) | Headless equivalent |
|---|---|---|
| `../scripts/sculpt_ops.py` | `import sculpt_ops; sculpt_ops.run(objects=["Blob"], ops=["remesh=0.02", "smooth=2", "apply"])` | `python ../scripts/run_in_blender.py --blend blockout.blend --tool sculpt_ops -- --objects Rock --ops remesh=0.02 smooth=2 apply detail=0.003,0.08 --save rock_detail.blend` |
| `../scripts/auto_retopo.py` | `import auto_retopo; auto_retopo.run(objects=["Sculpt"], method="quadriflow", tris=8000)` | `python ../scripts/run_in_blender.py --blend scan.blend --tool auto_retopo -- --objects Sculpt --method quadriflow --tris 8000 --save low.blend` |

Append `-- --help` to any runner tool to print its JSON option schema. Both scripts accept explicit `objects=[...]` names; with no names they act on the selected meshes, else all visible meshes.

## Choose the Surface

Work from the largest readable volume down to the smallest feature visible in the final shot. Compare silhouette, balance, and negative space from several viewpoints before increasing density.

| Goal | Use | Main risk |
|---|---|---|
| Fuse a rough blockout | Voxel remesh on a disposable joined mesh | Thin details disappear; nearby parts fuse |
| Move a local form while exploring | Dyntopo or a localized procedural displacement | Changing topology breaks vertex correspondence |
| Preserve a clean deforming base | Multires on a retopologized mesh | Editing base topology invalidates higher levels |
| Add pores or small textile detail | Normal or displacement maps | Excess geometry and aliasing at delivery distance |

Two execution paths:

- **Geometry / modifier path** (headless-safe, reproducible): Voxel remesh, Multires subdivision, Displace detail, smoothing, and symmetric mirroring through `sculpt_ops.py`. Use this for anything scripted through MCP.
- **Sculpt Mode path** (live interactive brushes): freeform form building, masks, face sets, Dyntopo, and hard-surface trim gestures. It needs a live 3D View and intentional stroke coordinates; viewport brush operators do not work headlessly.

Working order for a character or creature: block out primary volumes at coarse density → voxel remesh to fuse them → lock primary and secondary forms (lower Multires levels or mask-isolated regions) → add tertiary detail with Multires, or Dyntopo only for a static concept that will never be rigged → retopologize to the delivery budget → unwrap and bake.

Before any topology change, take a working copy and check whether the mesh data is shared (`len(obj.data.users)`), rigged (armature modifier or parent), keyed (shape keys), or already subdivided. `sculpt_ops.py` mutates the named objects in place; copy first when the source must survive.

## Forms and Proportions

- **Form order.** 1. Gesture and primary masses (ribcage, pelvis, skull as boxes or eggs), tilts and rhythm — they should read at 5% of screen. 2. Secondary forms: muscle groups, fat pads, bony landmarks (clavicle, iliac crest, kneecap, elbow), cloth folds. Work from planes, not blobs: flatten with `PLANE`, then soften. 3. Tertiary detail: pores, wrinkles, scratches, weave — Multires level 4–6, or normal/displacement maps from alphas for games.
- **Reference check.** Check proportions in an orthographic front/side view against a 1.75 m reference before any detail; bad primary forms cannot be saved by tertiary detail. Look at the sculpt every few minutes in a flat matcap from several angles, and turn the model upside down or mirrored to see errors fresh.

Human proportions (art canon, real scale in metres):

| Measure | Value |
|---|---|
| Height | adult ~1.75 m (male) / ~1.62 m (female); model at real scale |
| Heads tall | realistic 7.5 · heroic 8–8.5 · stylized 5–7 · anime teen 6.5–7 · chibi 2–4. Head ≈ 0.22–0.23 m |
| Vertical landmarks | half height = pubis/greater trochanter; nipples ≈ 2 heads from the top, navel ≈ 3, crotch ≈ 4; knee ≈ halfway hip → sole |
| Arms | span ≈ height; elbow at the waist, wrist at the crotch, fingertips mid-thigh (arms down) |
| Widths | shoulders ≈ 2 heads (male), 1.75 (female); hips ≈ 1.5 (male), 1.75–2 (female) |
| Hand / foot | hand ≈ face height (chin → hairline); foot ≈ forearm length (~0.26 m) |
| Face | eyes at half the head height, one eye-width apart; nose base halfway brow → chin; ears from brow to nose base; mouth corners under the pupils |

## Sculpt Ops with sculpt_ops

`sculpt_ops.py` applies a list of mesh/modifier operations left to right on each named object separately (`--objects` / `objects=[...]`). Distances use local mesh units. No Sculpt Mode or viewport context is needed, so it is the headless-safe path.

| Op | Effect | Check |
|---|---|---|
| `remesh=SIZE` | Applies the existing modifier stack **including Multires**, sets `remesh_voxel_size` and `use_remesh_preserve_volume=True`, runs `voxel_remesh` | Thin details vanish; neighbours fuse. Join only pieces that should become one volume |
| `symmetrize=+X` | Edit-mode Symmetrize across the local object axis (`+X\|-X\|+Y\|-Y\|+Z\|-Z`, default `+X`) | Check the source side and mirror plane first; restore asymmetry near the end |
| `multires=N` | Adds (or reuses) a Multires modifier and subdivides Catmull-Clark N times; sets viewport, sculpt and render levels to the total | Each level ≈ ×4 faces. Start low; read `base_faces`, `evaluated_tris`, `multires_levels`, `stack` |
| `inflate=DIST` | Displace modifier along normals (`mid_level=0`, strength `DIST`) | Scale drift, self-intersection |
| `detail=STRENGTH,SCALE` | Clouds-texture Displace (`noise_scale=SCALE`, `noise_depth=4`, local coordinates) | Visible repetition, collapsed concave edges |
| `smooth=ITER` | Volume-preserving Laplacian smooth (`lambda_factor=0.5`) | Over-smoothing flattens planes |
| `apply` | Applies all modifiers except Multires | Permanent; keep a copy while iterating |

Example run, continuing the stack with a non-destructive detail modifier left on top:

```python
result = sculpt_ops.run(
    objects=["Rock"],
    ops=["remesh=0.02", "smooth=2", "apply", "detail=0.003,0.08"],
)
result["objects"]["Rock"]
# {"ops": [...], "base_faces": ..., "evaluated_tris": ..., "multires_levels": 0, "stack": ["Detail"]}
```

Headless equivalent:

```powershell
python ../scripts/run_in_blender.py --blend blockout.blend --tool sculpt_ops -- --objects Rock --ops remesh=0.02 smooth=2 apply detail=0.003,0.08 --save rock_detail.blend
```

- Result schema: `{"ok": true, "objects": {<name>: {"ops": [...], "base_faces", "evaluated_tris", "multires_levels", "stack"}}}`. `base_faces` counts base-mesh polygons; `evaluated_tris` includes modifiers; `multires_levels` is the Multires total level or `0`; `stack` lists the remaining modifier names.
- Unknown ops raise `ValueError`; the runner reports that as `{"ok": false, "error": ...}` and exits non-zero.
- `remesh=SIZE` applies the whole stack including Multires first, while `apply` deliberately keeps Multires. Read `stack` and `multires_levels` after a run instead of assuming.

## Direct a Live Sculpt

Use Sculpt Mode through MCP for brush work the modifier path cannot express. Build plane changes first with Grab or Clay Strips, then sharpen selected transitions.

| Need | Brush assets / type ids |
|---|---|
| Mass and gesture | `GRAB`, `CLAY_STRIPS`, `SNAKE_HOOK`, `ELASTIC_DEFORM`, `POSE` |
| Planes and folds | `PLANE`, `MULTIPLANE_SCRAPE`, `CREASE`, `PINCH`, `DRAW_SHARP` |
| Cleanup and isolation | `SMOOTH`, `MASK`, `DRAW_FACE_SETS`, `sculpt.expand` |
| Subdivision detail | `DISPLACEMENT_ERASER` and the current Multires level |

Core Essentials brushes and their default keymap: Grab (`G`) for big shapes and posing, Draw (`X`) for push/pull, Clay Strips (`C`) for flat clay strokes, Smooth (`Shift`) for cleanup, Crease (`Shift+C`) for sharp folds and hair flow, Inflate (`I`) for mass, Pinch (`P`) for sharpening edges, Snake Hook (`K`) for pulling long shapes, Mask (`M`) for isolation.

- Load the matching Essentials brush asset before relying on brush settings. In Blender 5.3 inspect `brush.sculpt_brush_type`, `brush.stroke_method`, and `brush.mesh_automasking_settings` on the active brush.
- Use masks and face sets to isolate adjoining forms. Check the surface under broad light and rotate the light to reveal lumps instead of trusting cavity shading.
- Enable X symmetry while building paired forms, and restore asymmetry intentionally near the end (headless mirroring: `symmetrize=+X` in `sculpt_ops.py`).
- Verify the resulting surface after a short pass; never assume a brush stroke changed geometry.

### Multires levels

```python
import bpy
obj = bpy.data.objects["GEO_character"]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
mod = obj.modifiers.get("Multires") or obj.modifiers.new("Multires", "MULTIRES")
for _ in range(2):
    bpy.ops.object.multires_subdivide(modifier=mod.name, mode="CATMULL_CLARK")
mod.levels = mod.sculpt_levels = mod.render_levels = mod.total_levels
```

`mod.total_levels` is read after subdividing; headless or MCP code can instead call `sculpt_ops.run(objects=[obj.name], ops=["multires=2"])`, which adds/reuses the modifier and sets the levels in one step.

- **Workflow.** Clean retopologized base (quads, loops in the right places) → add Multires → subdivide 2–3 levels → sculpt at the highest level → switch to lower levels to fix big-shape mistakes (changes propagate upward) → bake the highest level to the lowest for realtime export ([texture-baking-guide.md](texture-baking-guide.md)).
- **Budget.** Each level roughly quadruples faces. For game characters keep the base ≤ 5K faces and Multires ≤ 4 levels; sculpting at level 5+ on a 10K base is 10M+ polygons and performance degrades fast.
- **Topology lock.** Editing the base topology after sculpting higher levels invalidates the stored detail. Finish retopo before sculpting high levels.
- **Recovery operators.** `object.multires_rebuild_subdiv` recovers subdivision levels from an imported dense mesh that came from a subdivided base; `object.multires_unsubdivide` finds a lower base from a dense uniform mesh; `object.multires_reshape` moves detail from one mesh onto another with the same base topology (for example after a retopo with identical base).

### Hard-surface sculpting concepts

- **Trim gestures** cut or extrude crisp shapes: `sculpt.trim_box_gesture`, `sculpt.trim_lasso_gesture`, `sculpt.trim_line_gesture` (`trim_mode` `DIFFERENCE`/`UNION`/`JOIN`, `trim_solver` `EXACT`/`FLOAT`/`MANIFOLD`). `sculpt.project_line_gesture` flattens to a line.
- **Masks to parts:** paint a mask (or `sculpt.mask_from_cavity`), then `mesh.paint_mask_extract` (new shell with thickness) or `mesh.paint_mask_slice` (split). `sculpt.face_set_extract` does the same per face set. Useful for armour plates on a body.
- **Panels:** initialise face sets (`sculpt.face_sets_init` by loose parts, normals, or UV seams) and grow clean borders with `sculpt.expand`; then `sculpt.mesh_filter(type="SHARPEN"|"RELAX_FACE_SETS"|"SURFACE_SMOOTH")` crisps or relaxes along them.
- **Remesh in between:** `object.voxel_remesh` fuses cuts; colour attributes interpolate during voxel remesh, which is less scrambled but slightly blurrier.
- For production game props, hard-surface work is usually polygon modelling ([modeling-guide.md](modeling-guide.md)); sculpt hard-surface for concepts and organic/mechanical blends.

## Voxel Remesh and Dyntopo

Voxel remesh rebuilds the mesh as a uniform grid, discarding original topology and producing triangle-uniform density everywhere. Use it to fuse a blockout, join sculpted volumes, or reset bad topology.

```python
import bpy
obj = bpy.data.objects["GEO_blockout"]
obj.data.remesh_voxel_size = 0.05  # 5 cm at 1 m scale; local units
obj.data.use_remesh_preserve_volume = True
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bpy.ops.object.voxel_remesh()
```

- Start big (voxel size 0.1 m at character scale) and decrease by no more than 1.5× per step; larger jumps cause faceting and a too-fine first remesh produces an unworkable mesh. Choose the size from the actual scale and the smallest feature.
- Join only pieces that should become one volume. Preserve separate eyelids, clothing layers, and nearby fingers when fusion would destroy a gap.
- Headless path: `sculpt_ops.run(objects=[...], ops=["remesh=0.05"])`.

**Dyntopo** subdivides geometry under the brush, creating new triangles only where you sculpt. It is a live Sculpt Mode tool (default toggle `D`).

| Setting | Default | Effect |
|---|---|---|
| Detail Mode | Subdivide-Collapse | Adds and removes geometry as you sculpt |
| Detail Type | Constant Detail | Triangle size relative to world scale (best for production) |
| Detail Size | 12 px (relative) | Lower = denser; ~5 px for fine detail |
| Refine Method | Subdivide Edges | What happens to existing edges under the brush |
| Smooth Shading | On | Smooth normals on new triangles |

- **Good for:** pores, scratches, wrinkles, scales; free-form blocking when the final topology is still unknown; quick concept sculpts not destined for animation.
- **Bad for:** base shapes that will be retopologized (use Voxel Remesh), Multires-style editing (incompatible with Multires), anything needing clean quads. Dyntopo produces triangle soup that cannot be rigged or animated directly; retopologize first.
- Keep Detail Size in the 5–12 px range; below 3 px performance collapses.

## Retopology with auto_retopo

Choose the reduction method from the mesh's final use, and keep the high-poly source until the low mesh passes deformation, texture, and silhouette checks. `auto_retopo.py` copies each source to `<name>_low` in the same collections, clears shape keys on the copy, applies copied modifiers, reduces, shrinkwraps back onto the source (except `planar`), then hides the source in viewport and render (`hide_set(True)`, `hide_render=True`).

| Method | Use when | Behaviour in `auto_retopo.py` | Check |
|---|---|---|---|
| `quadriflow` (default) | Organic scan or static prop | Targets `tris // 2` quads (minimum 4). Voxel-remeshes first (auto voxel size from target density, or `--voxel`), and retries Quadriflow on the unremeshed source if the voxel output is rejected; raises if both fail | Fingers, holes, thin walls for fusion; UVs are not kept — unwrap again |
| `decimate` | Background prop or proxy | Collapse Decimate at ratio `tris / tris_before`; honours `--symmetry`; keeps UVs | Boundary drift, silhouette loss, UV distortion |
| `planar` | Flat CAD panels and boolean results | Dissolve Decimate at 5°, delimiting sharp edges, seams, materials and UVs; skips shrinkwrap; `--tris` does not control this mode | Triangulation and lost relief |
| Manual | Faces and bending joints | Separate low mesh with surface snapping and Shrinkwrap | Projection to the opposite wall inside tight folds |

```powershell
python ../scripts/run_in_blender.py --blend scan.blend --tool auto_retopo -- --objects Sculpt --method quadriflow --tris 8000 --save low.blend
```

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import auto_retopo
result = auto_retopo.run(objects=["Sculpt"], method="quadriflow", tris=8000, symmetry=True)
low_name = result["objects"]["Sculpt"]["low"]      # actual new object name
```

- Options: `--method quadriflow|decimate|planar`, `--tris` triangle budget (default 10000), `--voxel` voxel size override for Quadriflow (default `0` = compute from target density), `--symmetry` (Quadriflow mesh symmetry / Decimate symmetry).
- Result: `{"ok": true, "method", "objects": {<source>: {"low", "faces_before", "faces_after", "tris_after", "uvs_kept", "shape_keys_dropped"?}}, "next"}`. `uvs_kept` is only true when a UV layer survived, i.e. `decimate`/`planar` with existing UVs.
- The source stays in the file, hidden in viewport and render. Reveal and select it explicitly before baking or exporting; read `objects.<name>.low` for the new name instead of assuming it.
- `auto_retopo.py` mutates only the new copy (mesh data copied); the shape-key-cleared copy is expected because new topology cannot carry old keys. Re-add keys or rig weights on the low mesh after retopo.

## Manual Retopology and Edge Flow

Manual retopo builds a clean low mesh over the sculpt. Keep the sculpt visible as reference:

```python
import bpy
low = bpy.data.objects["GEO_low"]
mod = low.modifiers.new("Shrinkwrap", "SHRINKWRAP")
mod.target = bpy.data.objects["GEO_sculpt"]
mod.wrap_method = "NEAREST_SURFACEPOINT"
```

1. Add a plane (or strip) as the start of the low mesh on the sculpt; add a Shrinkwrap modifier targeting the sculpt.
2. In Edit Mode extrude the plane outward — each new vertex snaps onto the sculpt surface.
3. Build edge loops following the natural muscle and feature flow.
4. Judge loops in stress poses before committing to a bake ([rigging-guide.md](rigging-guide.md), [clothing-hair-guide.md](clothing-hair-guide.md)); check inside tight folds that vertices do not project onto the opposite wall.

Edge-flow rules:

- **Quad-dominant:** triangles only where unavoidable, n-gons (>4 sides) banned.
- **Edge loops follow muscle and fold lines:** concentric rings around eyes and mouth; route the cheek loop around the mouth corner; support the bending crease at elbows and knees with enough loops on the stretching side.
- **Density matches deformation needs:** dense around joints and the face, sparse on flats. Keep spacing even — long thin quads stretch.
- **Poles** stay away from curvature peaks.
- In Blender 5.3 use `mesh.relax_edge_loops` or `mesh.space_edge_loops_evenly` on selected loops where appropriate.

Automated retopo (`auto_retopo.py`) gives the starting surface; use this manual pass when loops must deform, or when the automated result needs local fixes.

## Polycount Targets

Planning budgets by preset (the project budget wins when one exists; verify with `mesh_stats`/`qa_check` and see [export-optimization-guide.md](export-optimization-guide.md)):

| Preset | Prop triangles | Character triangles | Materials | Texture edge |
|---|---:|---:|---:|---:|
| mobile | 3,000 | 15,000 | 2 | 1024 |
| web | 10,000 | 30,000 | 2 | 2048 |
| vr | 10,000 | 40,000 | 3 | 2048 |
| console | 30,000 | 80,000 | 4 | 4096 |
| pc | 50,000 | 150,000 | 6 | 4096 |

Common cross-platform caps: mobile game assets ≤ 10k triangles, web hero glTF ≤ 30–60k, AR USDZ ≤ 50k. `auto_retopo.py --tris` is the triangle budget; Quadriflow targets roughly half that count in quads. A single aggregate number cannot validate an avatar or prop — check silhouette and UV/bake needs at the target density, then measure.

## Prepare the High-Poly Bake Source

Summary of the high-poly preparation needed before [texture-baking-guide.md](texture-baking-guide.md):

- **Watertight where rays land.** No holes, no inverted parts on the high mesh — run `qa_check --profile render` (the default `game` profile errors on missing UVs and unapplied scale) and review with [asset-qa-guide.md](asset-qa-guide.md). Overlapping floaters are fine (they bake as surface detail); interpenetrating thin shells are not (AO and normal leaks).
- **Density.** At least roughly one high-poly face per texel of the target map over the region: a 2K map on a 1 m prop needs about 2–4 M faces at the detail. Decimate the high (Collapse 0.2–0.4) before baking to cut memory — normals survive it.
- **Same silhouette.** The low must envelope the high within the cage distance (1–2% of the object size). Bevel or chamfer high-poly edges (0.5–2 mm on props) so normals have something to capture.
- **Naming and separation.** `Crate_high` / `Crate_low`, one pair per exploded part. Explode overlapping parts (move apart) before baking, or use bake groups, so one part's AO and normals do not project onto another.
- **Transforms.** Apply symmetry and scale before baking. Keep the high in its own collection, excluded from export.
- **External bakers** (Marmoset, Substance): export the high as `.ply`/`.fbx` with smooth normals and the low triangulated with tangents via [export-optimization-guide.md](export-optimization-guide.md).

Handoff order: low mesh → [uv-texturing-guide.md](uv-texturing-guide.md) (unwrap, pack, texel density) → [texture-baking-guide.md](texture-baking-guide.md) (maps) → [materials-guide.md](materials-guide.md) (wire baked maps into the delivery material).

## Verify Before Handoff

Run these checks on the low mesh before calling retopology done:

- [ ] `auto_retopo` result read: `low` name captured, `tris_after`/`faces_after` inside the target budget, `uvs_kept` checked (false → unwrap again), `shape_keys_dropped` noted.
- [ ] Low mesh is clean where it must bake/export: no leftover boolean debris and no accidental non-manifold edges from the source. Run `qa_check` (`--require-pass` in headless runs) and confirm zero-area faces and clean topology ([asset-qa-guide.md](asset-qa-guide.md)).
- [ ] Wireframe review confirms edge loops around eyes, mouth, and bending joints, even spacing, and no n-gons; poles sit away from curvature peaks.
- [ ] Stress-pose check (even a rough one) confirms shoulders, elbows, knees, and mouth corners deform without collapsing ([rigging-guide.md](rigging-guide.md)).
- [ ] `sculpt_ops` / Multires state recorded (`base_faces`, `evaluated_tris`, `multires_levels`, `stack`) and the high-poly source is still in the file, hidden and excluded from export.
- [ ] Next stage queued: `uv_pack.py` and `texel_density.py` per [uv-texturing-guide.md](uv-texturing-guide.md), then `bake_maps.py` per [texture-baking-guide.md](texture-baking-guide.md).

## Common Pitfalls

- **Sculpting directly on the final mesh then rigging** — Dyntopo/remesh triangle soup cannot deform or animate cleanly → retopologize first, or start from a clean quad base and use Multires; bake detail to maps.
- **Voxel remesh at a fine voxel size on the first attempt** — the mesh becomes unworkable and dense → start big (around 0.1 m at character scale) and decrease in ≤ 1.5× steps.
- **Constant Detail below 3 px** — extremely slow sculpting and huge geometry → keep Dyntopo detail size at 5–12 px; ~5 px for fine detail.
- **No symmetry while blocking a character** — asymmetry creeps in from the first stroke → enable X symmetry during the form pass and restore deliberate asymmetry near the end.
- **Multires level 5+ on a 10K base mesh** — 10M+ polygons and severe slowdown → keep game bases ≤ 5K faces and ≤ 4 Multires levels; bake the rest to maps.
- **Editing the base topology after sculpting Multires levels** — the stored higher-level detail is invalidated → finish retopo and topology edits before sculpting; use `multires_rebuild_subdiv` or `multires_reshape` only for the documented recovery cases.
- **Expecting `sculpt_ops.py remesh=` to keep Multires detail** — `remesh=` applies the existing stack including Multires before voxel-remeshing → duplicate the object/data first when the existing detail must survive, otherwise add Multires levels again after remeshing.
- **`sculpt_ops.py` or `auto_retopo.py` changing objects unexpectedly** — scripts mutate named objects in place (`auto_retopo` clears shape keys on the copy) → pass explicit names, copy shared data before a topology change, and re-add keys or weights after retopo.
- **Viewport brush operators called from MCP or background Blender** — sculpt brushes need a live 3D View, region, and view orientation, and Sculpt Mode crashes in background Blender → use the `sculpt_ops.py` modifier path for scripted work and keep brush strokes interactive.
- **`--seams-from-sharp 60` marks zero seams on a smooth organic retopo** — a closed smooth shell has no face angle above 60° and no boundary edges → mark seams manually or use `uv_pack --method smart` for a quick layout ([uv-texturing-guide.md](uv-texturing-guide.md)).
- **`auto_retopo.py` `uvs_kept: true` treated as good UVs** — decimate and planar only preserve existing UV data; Quadriflow discards UVs entirely → unwrap and pack the low mesh again with `uv_pack.py`.
- **Quadriflow fails on a non-manifold source** — the script already voxel-remeshed and retried on the source before raising `quadriflow failed ... (non-manifold?)` → repair holes/non-manifold geometry or use `--method decimate` for non-manifold props.
- **Bake target missing after auto-retopo** — the source object is hidden in viewport and render after `auto_retopo.py` runs → reveal and select it explicitly when preparing the bake pair.
- **Painted masks, face sets, or old shape keys missing after a topology change** — remesh/retopo replaces topology → plan to redo masks, face sets, and keyed shapes on the new mesh; `auto_retopo.py` drops shape keys on the copy by design.
