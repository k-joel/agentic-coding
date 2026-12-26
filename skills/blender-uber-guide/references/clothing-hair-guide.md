# Clothing and Hair Reference Guide

Scope: fit clothing to a rigged character (shell extraction, weight transfer, cloth drape, shape-key morphs, body masking, pose penetration checks) and build hair or fur as editable native curves or as game hair cards with a strand atlas. Blender 5.3+ only.

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract, scene inspection and tool invocation. Rig creation and weight repair live in [rigging-guide.md](rigging-guide.md); animated cloth, hair dynamics and caches live in [simulation-guide.md](simulation-guide.md); delivery budgets and export checks live in [export-optimization-guide.md](export-optimization-guide.md).

## Contents

- [Decision Tables](#decision-tables)
- [Bundled Tools](#bundled-tools)
- [Garment Fit Workflow](#garment-fit-workflow)
- [Pose Penetration Checks](#pose-penetration-checks)
- [Hair and Fur Grooming](#hair-and-fur-grooming)
- [Hair Cards for Games](#hair-cards-for-games)
- [Budgets and Validation](#budgets-and-validation)
- [Common Pitfalls](#common-pitfalls)

## Decision Tables

### Garment approach

| Need | Approach |
|---|---|
| Fitted shirt, pants, sleeve or layered fitted piece | Extract a shell from the body region with `garment.py` (offset + thickness), transfer skin weights and armature |
| Coat, skirt, oversized sleeve or draped silhouette | Model/sew panels or drape from cloth, then retopologize; a shell copy alone keeps the body silhouette |
| Garment must follow body shape keys | `morphs=True` copies every body shape key as a same-named garment key |
| Hide skin under the garment | `hide_body=True` adds `Hidden_<name>` vertex group + inverted Mask modifier on the body |
| Garment must move with wind or animation | Classic Cloth with a pin group in [simulation-guide.md](simulation-guide.md), or bake cloth and key the result |

### Deliverable for hair and fur

| Deliverable | Strengths | Costs |
|---|---|---|
| Native hair curves (`groom.py` groom mode) | Editable guides, interpolated children, live Generate/Clump/Curl/Noise stages, Principled Hair shading | Strand count drives render memory; target engines need Alembic/USD curve support |
| Game hair cards (`groom.py` cards mode) | One mesh + atlas, cheap real-time rendering, alpha-tested silhouette | Loses true strand depth up close; needs two-sided shading, alpha test and mip validation |

### Region selection for garment extraction

| Selector | Behavior | Use when |
|---|---|---|
| `group="Torso"` | Body vertices with weight > 0.5 in the named group; faces are kept only if every vertex is in the region | Sleeves, or when a height band would also catch fingers, hands or legs |
| `zmin` + `zmax` | World-space Z band in scene units (metres at scale 1) | Torso/pants bands on a proportioned body where a clean group does not exist |

## Bundled Tools

| Script | Mode | What it does |
|---|---|---|
| `../scripts/garment.py` | Build: `--body` + region (`--group` or `--zmin/--zmax`) | Shell from body region, weight transfer, optional drape, morph keys, Solidify thickness, Armature binding, body Mask, penetration report |
| `../scripts/garment.py` | Check: `--body` + `--check GARMENT` (`--frames` optional) | Ray-based body poke-through check in the current pose or across sampled frames |
| `../scripts/groom.py` | Groom: `--surface` | Empty hair curves on a UV surface plus live procedural hair modifier stack and Principled Hair material |
| `../scripts/groom.py` | Cards: `--cards HAIR_OBJECT` | Tapered ribbon cards sampled from the evaluated groom plus rendered BC / RootTip / ID atlas and card material |
| `../scripts/stress_poses.py` | Supporting | Creates the `QA_Stress` action (rest, raised arms, bent elbows, knee lift, crouch, spine twist) for deformation and penetration checks |
| `../scripts/mesh_stats.py`, `../scripts/qa_check.py`, `../scripts/review_shots.py` | Supporting | Budget measurement, mesh QA and multi-angle review (see [asset-qa-guide.md](asset-qa-guide.md)) |

Call from MCP inside `execute` with `execute_blender_code`. `run(**kwargs)` returns a JSON-serialisable dict; it never saves or quits the `.blend` (cards mode writes its atlas PNGs to `out`). Save explicitly with `bpy.ops.wm.save_as_mainfile(filepath=..., check_existing=False)` on a working copy, never over the user's file. `--save` is CLI-only.

```js
const code = String.raw`
import sys, bpy
sys.path.insert(0, r"<skill-dir>/scripts")
import garment
result = garment.run(
    body="Body", group="Torso", name="Shirt",
    offset=0.008, thickness=0.003,
    morphs=True, hide_body=True,
)
`;
return await tools.blender.execute_blender_code({ code });
```

`<skill-dir>` is the absolute path of the installed `blender-uber-guide` skill directory (the folder that contains `scripts/`). Headless commands below use `../scripts/run_in_blender.py`, so run them from this guide's folder (`references/`). Each invocation prints one JSON object and exits; for example:

```powershell
python ../scripts/run_in_blender.py --blend head.blend --tool groom -- --help
```

The garment build command is in [Build the shell](#2-build-the-shell).

## Garment Fit Workflow

Start from the unposed body: confirm the bind, scene scale (metric 1 for millimetre-scale offsets), layer order, UVs and outward normals. A shell copies the body's topology for the region, so its quality can only be as good as the body there.

### 1. Prepare the body and region

- **UVs and material:** the body needs a UV map; UVs carry over to the garment, but the new shell starts with no material, so assign one and check distortion and grain direction.
- **Skin weights:** the body needs vertex groups named after deform bones when it has an armature. After transfer the helper deletes groups that do not match a deform bone; a body whose only groups are selection masks ends with zero transferred groups and fails in weight cleanup (see Common Pitfalls).
- **Region group:** paint a region selector group (for example `Torso`) with weight 1.0 inside the garment area and 0 outside. The selector is only used to choose vertices; it is not transferred as a skin weight.
- **Scale:** at metric scale 1, defaults `offset=0.008` and `thickness=0.003` are 8 mm ease and 3 mm cloth thickness. Scale both with the character.
- **Name:** `name` must be new; an existing object with that name raises an error.

### 2. Build the shell

```powershell
python ../scripts/run_in_blender.py --blend skinned.blend --tool garment -- --body Body --group Torso --name Shirt --offset 0.008 --thickness 0.003 --morphs --hide-body --save dressed.blend
```

Build result keys: `ok`, `garment`, `region_verts`, `offset_m`, `thickness_m`, `vertex_groups` (when the body has groups), `armature` (when the body has an armature), `morphs` (list of transferred shape keys when `--morphs`), `hidden_group` and `hidden_verts` (when `--hide-body`), `draped_frames` (when `--drape`), plus `covered_verts`, `poke_verts`, `poke_max_m` and `warning` from the final penetration check.

- Every copied face must have all vertices inside the region, otherwise it is dropped; a region with no complete face raises `ValueError: the selected region contains no complete faces`.
- Offset pushes every shell vertex along its surface normal. Increasing the offset everywhere is not a fix for creases: it causes self-intersection in concavities such as armpits, the crotch and the neck. Use a clean region and smooth the body there instead.

### 3. Know the resulting modifier stack

The helper builds the garment in this order:

1. **Skin weights** (when the body has vertex groups): Data Transfer with nearest-face interpolation, all groups matched by name, applied at the top of the stack; non-deform groups are removed if an armature is present, then weights are cleaned at 0.001, limited to `max_influences` (default 4) and normalized.
2. **Subdiv** subsurf modifier when `subdiv > 0`.
3. **Drape** (when `drape > 0`): temporary classic Cloth modifier, applied and removed afterwards.
4. **Morphs** (when `morphs=True`): temporary Surface Deform bound at rest, applied as shape keys, removed afterwards.
5. **Thickness**: outward Solidify modifier when `thickness > 0`.
6. **Armature**: Armature modifier pointing at the body's armature, with the garment parented to that armature (parent-inverse preserves its world placement).
7. **Hidden mask** on the body (when `hide_body=True`).

Final garment modifiers are typically `Thickness` then `Armature` (plus `Subdiv` if requested); the body gains `Hidden_<name>`. Verify `vertex_groups`, `armature` and actual paired motion on a posed joint.

### 4. Drape a pinned garment (optional)

`--drape N` settles the shell for `N` cloth frames starting at the current scene frame:

- Pins the top 8% height band of the garment in a temporary `Pin` vertex group.
- Adds a cotton-ish Cloth modifier (quality 8, mass 0.15, tension 15, bending 0.5, collision `distance_min` 0.003, self-collision off).
- Adds a temporary Collision modifier to the body (`thickness_outer` 0.003), applies the cloth result, then removes the temporary Collision modifier and `Pin` group.
- Returns `draped_frames`.

Inspect the very first frame for intersections before trusting the result. This is for static folding only; animated cloth, wind, other pinning or fabric presets belong to [simulation-guide.md](simulation-guide.md).

### 5. Transfer body shape keys (optional)

`morphs=True` calls Surface Deform at rest for each body shape key (excluding Basis), creating a same-named garment shape key with value 0. The armature is switched to REST during binding and restored, as are the body key values.

- Drive matching body and garment keys with the same value or driver.
- The Surface Deform modifier is removed after transfer on purpose. If you add your own live Surface Deform after the Armature, deformation is applied twice.

### 6. Hide covered skin (optional)

`hide_body=True` creates `Hidden_<name>` on the body containing the region vertices shrunk inward by one boundary ring, plus a Mask modifier using that group with inverted influence.

- The kept boundary ring prevents gaps at cuffs, collars and hems; inspect them anyway.
- Check how the target exporter and engine treat the Mask modifier before hiding skin permanently; for games, delete hidden body faces on an export copy instead of shipping a mask.
- Because the mask removes covered faces from the evaluated body, it also changes what the penetration check can sample (see below).

## Pose Penetration Checks

`garment.py` checks body poke-through by casting rays along evaluated body vertex normals in both directions (reach 0.1 local units):

- A body vertex is **covered** when at least one ray hits the garment within reach.
- It **pokes** when the garment is hit inward (behind the skin) before outward, or when outward clearance is less than 0.0005 m.
- Vertices that hit nothing within reach (head, hands, legs, uncovered areas, open garment rims) are ignored.
- The approximation can miss large gaps, grazing intersections and edges between vertices. Inspect the worst and neighbouring frames plus the back silhouette visually.

### Single pose

```js
const code = String.raw`
import sys, bpy
sys.path.insert(0, r"<skill-dir>/scripts")
import garment
result = garment.run(body="Body", check="Shirt")
`;
return await tools.blender.execute_blender_code({ code });
```

Returns `{ok, pass, garment, covered_verts, poke_verts, poke_max_m}` for the current evaluated pose. Pose the rig first, then check.

### Frame range

```powershell
python ../scripts/run_in_blender.py --blend stress.blend --tool garment --require-pass -- --body Body --check Shirt --frames 1-50:5
```

- `frames` accepts comma lists (`1,10,20,30,40,50`) and inclusive ranges with optional stride (`1-50:5`); a stride range always also samples its end frame.
- Returns `{ok, pass, garment, samples, failed_count, failures (first 20), worst}`.
- A sample fails when `poke_verts > 0` **or** `covered_verts == 0` (an uncovered sample is inconclusive and fails).
- The original current frame and subframe are restored afterwards.
- `--frames` without `--check` raises an error. `--require-pass` makes the runner exit with code 3 unless `pass` is true.

### Mask interaction with `--hide-body`

With `hide_body=True` the inverted Mask removes covered body faces from the evaluated mesh, so the check samples fewer vertices — often only the rim ring, which rays can miss. A well-fitting garment can then report `covered_verts: 0` and `pass: false`. Disable the mask for measurement (`bpy.data.objects["Body"].modifiers["Hidden_Shirt"].show_viewport = False`) or run the check before hiding the body.

### Revisions by observation

| Observation | Revision |
|---|---|
| Pokes through even at rest | Inspect flipped normals and local shell offset; correct the pattern before smoothing weights |
| Only fails when bending | Compare deformation weights with the body on both sides of the joint; check modifiers and bind transforms |
| Fails only on a body shape | Check the matching garment key, value and active driver |
| Layers slide against one another | Use a shared deformation reference; check adjacent layers as well as skin |

## Hair and Fur Grooming

Start with the scalp. The emitter needs usable UVs (hair attaches by UV) and ideally a soft-edged density mask vertex group (`Scalp`, beard, brow). Check non-overlap, head scale and normals, and finish the emitter topology before attaching guides — changing the emitter after grooming can detach roots.

### 1. Create the groom

```js
const code = String.raw`
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import groom
result = groom.run(
    surface="Head", mask="Scalp", name="Hair",
    length=0.15, density=2000, children=150000,
    viewport=0.15, clump=0.5, seed=7,
)
`;
return await tools.blender.execute_blender_code({ code });
```

Headless equivalent:

```powershell
python ../scripts/run_in_blender.py --blend head.blend --tool groom -- --surface Head --mask Scalp --name Hair --length 0.15 --density 2000 --children 150000 --viewport 0.15 --clump 0.5 --seed 7 --save groom.blend
```

The helper adds an empty hair object on the surface (it arrives with a `Hair Dynamics` modifier, and the surface receives a `Capture Rest Geometry` modifier), then appends Blender's bundled procedural hair node assets and builds a live modifier stack. Nothing is applied; every stage stays editable.

### 2. Stage by stage

| Modifier (default parameter) | Key inputs | Purpose |
|---|---|---|
| Generate Hair Curves | `length` 0.12, `density` 2000/m², `points` 12, `seed`, `mask` density attribute | Guide/strand generation from the surface UVs; carries the Hair Material input |
| Interpolate Hair Curves (when `children` > 0; 100000/m²) | `children` density, `viewport` 0.2, Interpolation Guides 4, `seed`, mask attribute | Children from guides; `viewport` is the evaluated fraction used for interactive counts |
| Clump Hair Curves (`clump` 0.5) | Factor, Shape 0.5, Guide Distance `max(0.004, length × 0.1)`, Seed | Clumps neighbouring strands |
| Curl Hair Curves (when `curl` > 0; default 0) | Radius `curl`, Factor 1.0, Frequency 3.0, Guide Distance, Seed | Curls/waves |
| Displace + Shrinkwrap Hair Curves (when `droop` > 0; default 0.8) | Displace Z `-droop × length`, Shape 0.35; Shrinkwrap to surface, Offset 0.002, Lock Roots | Gravity droop, then keeps tips off/above the scalp |
| Hair Curves Noise (`noise` 0.003) | Distance, Seed | Per-strand frizz |
| Set Hair Curve Profile | Radius 0.00005, Shape 0.5 | Strand thickness |

Shorter hair needs fewer points and a smaller droop; a starter for short fur is `length=0.025, droop=0.3, clump=0.3`.

### 3. Material

The helper creates `M_<name>` using Principled Hair BSDF with model `CHIANG` and parametrization `MELANIN`: inputs `Melanin` (`melanin` 0.65), `Melanin Redness` (`redness` 0.1), `Roughness` (`roughness` 0.3), Radial Roughness 0.3. It assigns the material to the curves and also sets the Generate Hair Curves `Hair Material` input. Higher melanin darkens the hair; vary roughness to widen or tighten highlights. Judge the result under a rim light and the actual key light, and scrub a head turn to catch floating roots.

### 4. Read the result

Returned schema: `ok`, `hair`, `surface`, `modifiers`, `surface_modifiers`, `material`, `curves`, plus `points`, `length_mean_m`, `root_gap_max_m`, `tip_z_mean` when strands exist (`curves: 0` omits those four stats).

- `curves` reflects the evaluated **viewport** amount (`viewport=0.15` evaluates roughly 15% of render strands). With `children=150000` per m² on a 0.1 m-radius head (area ≈ 0.126 m²) expect roughly 19k render children and roughly 2.8k at `viewport=0.15`.
- `length_mean_m` is measured along evaluated curves after clump/curl/droop; `root_gap_max_m` is the worst sampled root distance to the emitter surface; `tip_z_mean` helps compare droop settings.
- `curves: 0` means no strands were produced — check the mask, surface, UV map, density and head scale.

### 5. Direct the shape

1. Set the silhouette with a few broad guide masses. `density` and `children` are densities per area, not total counts: check the real head size before scaling either. Vary density by growth region and keep strands off eyelids and ears.
2. Style guides with Curves Sculpt (Comb, Puff, Slide, Grow/Shrink, Smooth) in a live 3D Viewport. Groom roots along the growth direction; a uniform procedural droop cannot produce a part, a curl break or a swept fringe on its own.
3. Inspect the editable Generate, Interpolate, Clump, Curl, Displace, Shrinkwrap, Noise and Profile stages. Toggle one at a time to locate a kink. The helper uses a guide distance near 10% of hair length (0.004 minimum); a clump radius/guide distance too large for the emitter collapses hair into sparse bundles.
4. Tune `radius` against actual pixel coverage. At scale 1, `0.00005` m gives a fine strand. Balance fewer children with thicker strands and check the silhouette against both light and dark backgrounds.
5. Inspect a final-density patch before estimating render memory.

For hair dynamics, particle hair, or rendering curves through a cache, continue in [simulation-guide.md](simulation-guide.md). For strand export (Alembic/USD), confirm the target's curve representation, attributes and guide requirements by re-importing; see [export-optimization-guide.md](export-optimization-guide.md).

## Hair Cards for Games

```js
const code = String.raw`
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import groom
result = groom.run(
    cards="Hair", card_count=150, card_width=0.012,
    atlas_columns=8, atlas_res=2048, out="//textures", seed=7,
)
`;
return await tools.blender.execute_blender_code({ code });
```

Headless:

```powershell
python ../scripts/run_in_blender.py --blend groom.blend --tool groom -- --cards Hair --card-count 150 --card-width 0.012 --atlas-columns 8 --atlas-res 2048 --out //textures --save cards.blend
```

### What the converter builds

- **Cards:** `card_count` strands sampled with farthest-point spacing from the evaluated groom (respects `viewport`, density and mask). Each strand becomes a tapered ribbon lying flat on the head (side vector = curve tangent × surface normal), width 100% at root to 30% at tip. UV `V` runs root 0 → tip 1; `U` spans one atlas column per card (`column = index % atlas_columns`).
- **Geometry cost:** with the default 12 control points each card has 11 quads = **22 tris**; `tris = card_count × 2 × (points − 1)` (verified: 12 cards → 264 tris).
- **Atlas:** rendered in a temporary Cycles scene (CPU, 16 samples, orthographic, RGBA PNG) into `out` (`//textures` resolves relative to the blend file):
  - `T_<cards>Card_BC.png` — color + coverage alpha (root-darkened color, Standard view transform).
  - `T_<cards>Card_RootTip.png` — linear root→tip gradient (Raw view transform).
  - `T_<cards>Card_ID.png` — linear per-strand random value (Raw view transform).

  For `cards="Hair"` the files are `T_HairCard_BC.png`, `T_HairCard_RootTip.png`, `T_HairCard_ID.png`.
- **Material:** `M_<cards>Card`, a Principled BSDF fed by `BC` Color and Alpha, Roughness 0.45, `surface_render_method = 'DITHERED'`, `use_backface_culling = False` (two-sided).
- **Parenting:** cards inherit the hair object's parent if it has one.

Returned schema: `ok`, `cards`, `card_count`, `tris`, `atlas` (`BC`, `RootTip`, `ID` absolute paths), `material`. Use `card_count`, `tris` and the written paths to verify the result; `card_count` can be less than requested when the groom has fewer evaluated strands.

### Card authoring and validation

1. Inspect the actual atlas images before matching color to the groom; `BC` already contains alpha, and `RootTip`/`ID` are linear data for shading and variation.
2. Build coverage first with broad underlayers, then break the outline with finer locks. Inspect lateral views for edge-on gaps, flips, alpha fringes and excessive overlap.
3. Parenting alone does not reproduce every scalp deformation. Transfer skin weights and bind the cards with an Armature like a garment (see [rigging-guide.md](rigging-guide.md)), then check them in motion.
4. Validate the target's alpha test/clip threshold, two-sided shading and texture mips; alpha fringes typically appear at distance mip levels.
5. `cards` must name a CURVES object; `card_width <= 0`, `atlas_columns < 1` or `atlas_res < 4` raise `ValueError`. `no card roots` means no strands were sampled — fix guide density/mask first.

## Budgets and Validation

### Budget anchors

`mesh_stats` ships planning presets (character triangle targets, material slots, texture edge). Treat them as starting gates, then use the project's own budget contract:

| Preset | Character tris | Materials | Texture edge |
|---|---:|---:|---:|
| mobile | 15,000 | 2 | 1024 |
| roblox | 10,742 | 1 | 1024 |
| web | 30,000 | 2 | 2048 |
| vr | 40,000 | 3 | 2048 |
| console | 80,000 | 4 | 4096 |
| pc | 150,000 | 6 | 4096 |

```powershell
python ../scripts/run_in_blender.py --blend dressed.blend --tool mesh_stats -- --objects Shirt Hair_Cards --budget pc
```

Read `total_tris`, `draw_calls_est`, `unique_materials`, `texture_vram_mb_uncompressed` and `budget.over` (`pass` reflects the preset only). RGBA8 with mipmaps costs about 5.3 MiB at 1024², 21.3 MiB at 2048² and 85.3 MiB at 4096².

### Hair budgets

- **Cards:** cost is `card_count × 2 × (points − 1)` tris plus one BC atlas. Heuristic starting points for a hero head (not sourced presets): 40–80 cards with a 1024² atlas for mobile/stylized targets; 120–250 cards with a 2048² atlas for desktop hero shots. Reuse fewer shared cards with layered placement before raising count.
- **Native curves:** cost is evaluated strands × control points plus render memory. Render count ≈ render child density per m² × masked scalp area; keep `viewport` low (0.1–0.2) while styling and raise it only to inspect a final-density patch.
- **Garment:** the shell copies body faces for the region (`region_verts` reports the vertex count). If the body is dense, decimate or retopologize the garment after drape; preserve weights and shape keys (Decimate cannot be applied to a mesh with shape keys — decimate before transferring morphs, or retopologize and retransfer).

### Final validation checklist

- [ ] Build returns `vertex_groups` > 0, the expected `armature`, and all expected `morphs` keys; no `warning`/`poke_verts` at rest.
- [ ] Pose checks pass across the stress frames (`stress_poses.py`), with `covered_verts` > 0 (mask disabled or before hiding the body) and `failed_count == 0`.
- [ ] Visual review of the worst frame, its neighbours and the back silhouette.
- [ ] `--hide-body` cuffs/collars have no gaps; export copy handles hidden faces.
- [ ] Groom: `curves` > 0, small `root_gap_max_m`, intended `length_mean_m`, clean silhouette on light and dark backgrounds, no floating roots in a head turn.
- [ ] Cards: atlas `BC`/`RootTip`/`ID` inspected, `tris` within budget, weights and Armature verified in motion, alpha test/two-sided/mips checked in the target renderer or export check.
- [ ] `qa_check` via the runner with `--require-pass` and `review_shots` clean for the final asset (see [asset-qa-guide.md](asset-qa-guide.md)).

## Common Pitfalls

- **Build fails with `ValueError: 'Shirt' exists`** — an object with the requested `--name` already exists → choose a new `--name`, or run `--check Shirt` to measure the existing garment instead.
- **Body pokes through even at rest** — flipped normals, a local shell offset mismatch, or a crease the offset could not clear → inspect normals and shell offset; correct the body pattern or smooth the body at the concavity before raising `--offset` everywhere (a larger uniform offset self-intersects in armpits, crotch and neck).
- **Penetration only fails when bending** — deformation weights differ from the body on one side of the joint, or modifiers/bind transforms differ → compare weights on both sides of the joint and check the modifier stack and bind transforms.
- **Penetration fails only on a body shape key** — the garment key is missing, has the wrong value, or has no active driver → check the matching key name, value and driver; compare with the `morphs` list returned at build time.
- **Layers slide against one another** — adjacent garments do not share a deformation reference → check adjacent layers as well as skin; drive them from the same rig and checked weights.
- **Weight transfer fails with `vertex_group_clean.poll() Object has no vertex groups`** — the body has an armature but its only vertex groups are selection masks, so all non-deform groups were discarded after transfer → keep skin weights in groups named after deform bones; use separate groups for region selection.
- **Check reports `covered_verts: 0` and fails even though the garment fits** — with `--hide-body` the inverted Mask removes covered body faces from the evaluated mesh, and rays miss open garment rim vertices → disable `Hidden_<name>` for the measurement (`show_viewport = False`) or check before hiding the body.
- **`--frames` is rejected or samples unexpected frames** — `--frames` is only valid with `--check`, and ranges are inclusive (`1-50:5` adds the final frame even when the stride skips it) → fix the frame spec; the helper restores the original frame afterwards.
- **Draped garment intersects the body on its first frame** — the pinned cloth started from an already intersecting shell or a body collider too thin → inspect frame 1 first; fix the rest shape/offset, and use [simulation-guide.md](simulation-guide.md) for animated cloth, wind or other pinning.
- **Garment deforms twice when using body shape keys** — a live Surface Deform left after the Armature stacks both deformations → the helper removes it after converting keys; do not add another live Surface Deform on top of the Armature.
- **Gaps at cuffs/collars after hiding the body, or exporter ignores the mask** — the inverted Mask keeps one boundary ring by design, and exporters may bake or ignore modifiers → inspect the gaps; for games delete hidden faces on an export copy and verify with the export check.
- **Groom returns `curves: 0`** — empty mask, wrong surface object, missing attachment UVs, or density too low for the real head size → check the UV layer and mask group on the correct object; scale density to actual surface area.
- **Hair detaches from the head after editing the emitter** — the emitter changed after grooming (topology/UV/rest capture) → finalize emitter topology and UVs before grooming; rebuild the groom after geometry changes.
- **Clump collapses hair into sparse bundles** — clump guide distance/radius is too large for the emitter size (the asset default 0.1 m is huge on a small head; the helper clamps to `max(0.004, 0.1 × length)`) → lower `clump`, keep guide distance near 10% of hair length, and vary density by growth region.
- **Uniform droop cannot make a part, curl break or swept fringe** — procedural stages alone are too uniform → style guides with Curves Sculpt (Comb, Puff, Slide, Grow/Shrink, Smooth) and toggle stages one at a time to locate kinks.
- **Strands read too thin/thick or vanish at render distance** — radius chosen blindly instead of against pixel coverage → at scale 1 start from `radius=0.00005`, balance fewer children against thickness, and check on both light and dark backgrounds.
- **Hair color looks flat or highlights are wrong** — judged under the wrong light or parameters left at defaults → adjust `melanin` (darker with higher values) and `roughness` (wider highlights), and judge under a rim light plus the real key light while scrubbing a head turn.
- **`no card roots` error in cards mode** — the evaluated groom has no strands to sample (bad mask/density or the wrong object) → fix the groom first; confirm `--cards` names a CURVES object and `card_width`, `atlas_columns`, `atlas_res` are valid.
- **Cards show edge-on gaps, flips or alpha fringes** — too few wide cards, wrong alpha test or mip handling in the target → inspect lateral views, add broad underlayers before finer locks, and validate the target's alpha test, two-sided shading and mips.
- **Cards stay behind when the head turns or animates** — cards were only parented and do not share the scalp deformation → transfer skin weights and add an Armature like a garment, then check in motion.
- **Card color does not match the groom, or data maps look washed out** — the atlas is generated from clump shaders, not rendered from the groom; `RootTip` and `ID` are linear data → inspect the actual atlas before matching color, and keep `RootTip`/`ID` non-color data when wiring card shading.
- **Viewport is smooth but final render stalls or runs out of memory** — `curves` reflects the viewport amount (`viewport` 0.15), not render density → inspect a final-density patch before estimating memory; lower density/children or switch to cards for real-time targets.
- **Dynamic hair is reviewed from a live viewport and looks wrong** — dynamic hair must be baked and the cache reopened before judging → bake and reopen the cache, then review the animation per [simulation-guide.md](simulation-guide.md).
