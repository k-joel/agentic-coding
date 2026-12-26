# UV and Texturing Reference Guide

Scope: unwrap, pack, and measure texel density on a retopologized mesh; project textures, map atlas regions, and place decals; and audit closed-surface coverage so every visible surface is textured or intentionally declared (Blender 5.3+ only).

Pairs with [sculpting-retopology-guide.md](sculpting-retopology-guide.md) for the low mesh before unwrap, [texture-baking-guide.md](texture-baking-guide.md) for high-to-low bakes after UVs exist, [materials-guide.md](materials-guide.md) for node wiring and PBR values, [asset-qa-guide.md](asset-qa-guide.md) for final checks, and [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract.

## Contents

- [Scripts](#scripts)
- [Decision Tree](#decision-tree)
- [Non-Negotiable Rules](#non-negotiable-rules)
- [Unwrap and Pack with uv_pack](#unwrap-and-pack-with-uv_pack)
- [Seam Placement](#seam-placement)
- [Texel Density with texel_density](#texel-density-with-texel_density)
- [Projection and Atlas Mapping](#projection-and-atlas-mapping)
- [Decals and Alpha Materials](#decals-and-alpha-materials)
- [Closed-Surface Coverage Audit](#closed-surface-coverage-audit)
- [UV Checks Before Bake or Export](#uv-checks-before-bake-or-export)
- [Common Pitfalls](#common-pitfalls)

## Scripts

Runner tools (`../scripts/<name>.py`) are also importable from MCP: add `<skill-dir>/scripts` to `sys.path`, `import <name>`, call `<name>.run(**kwargs)`. Headless runs go through `run_in_blender.py` (resolves Blender 5.3+, prints only the JSON result, adds `"saved"` with `--save`). Offline helpers live in `../scripts/analysis/` and are not discovered by the runner's tool catalog.

| Script | Kind | MCP / direct run | Headless run |
|---|---|---|---|
| `../scripts/uv_pack.py` | runner tool | `import uv_pack; uv_pack.run(objects=["SM_Crate_low"], method="seams", seams_from_sharp=60, res=2048, margin_px=12)` | `python ../scripts/run_in_blender.py --blend low.blend --tool uv_pack -- --objects SM_Crate_low --method seams --seams-from-sharp 60 --res 2048 --margin-px 12 --save uv.blend` |
| `../scripts/texel_density.py` | runner tool | `import texel_density; texel_density.run(objects=["SM_Crate_low"], res=2048, set=512, margin_px=12)` | `python ../scripts/run_in_blender.py --blend uv.blend --tool texel_density -- --objects SM_Crate_low --res 2048 --set 512 --margin-px 12 --save scaled.blend` |
| `../scripts/decal.py` | runner tool | `import decal; decal.run(target="Wall", at=(0, -0.1, 1.5), image=r"C:\decals\logo.png", size=0.5)` | `python ../scripts/run_in_blender.py --blend model.blend --tool decal -- --target Wall --at 0 -0.1 1.5 --image //decals/logo.png --size 0.5 --save decal.blend` |
| `../scripts/analysis/atlas_region_mapper.py` | offline helper (system Python, stdlib only) | `python ../scripts/analysis/atlas_region_mapper.py --parts part_inventory.json --regions atlas_regions.json --out atlas_part_map_draft.json` | (same; no Blender needed) |
| `../scripts/analysis/surface_texture_coverage_audit.py` | inside-Blender helper (`bpy`) | run inside Blender via `runpy` with rewritten `sys.argv` (see [Closed-Surface Coverage Audit](#closed-surface-coverage-audit)) | not in the runner catalog; run inside Blender only |

Append `-- --help` to any runner tool to print its JSON option schema.

## Decision Tree

```text
What does the texture represent?
├── Whole object from front/reference → project-from-view UVs from the validation camera
├── Atlas with separate parts         → crop/map each part to its own UV island/rectangle
├── Repeating material                → generated/object coords or tiled UVs
├── Face/expression decal             → alpha material plane or projected UV island; no black background
├── Roughness/bump/normal map         → Non-Color data, correct node type
└── Lightmap                          → separate UV/lightmap channel; never emission
```

A material can be physically plausible and still wrong if its UVs do not match the supplied art. Decide the texture's role first, then choose the UV method and the validation gate.

## Non-Negotiable Rules

1. Image textures need a material node setup to render or export; viewport UV display alone is not enough.
2. Basecolor/albedo is `sRGB`. Roughness, metallic, bump, normal, AO, curvature, and lightmap images are `Non-Color`.
3. Atlas textures are mapped by region. Never apply the full atlas to every mesh part.
4. Alpha decals use alpha-connected material settings (in 5.3 EEVEE: `mat.surface_render_method = "DITHERED"`, or `"BLENDED"` when sorted transparency is needed) and a keyed PNG. Do not leave black planes behind the decal.
5. For GLB export keep to Principled BSDF with Image Texture inputs, UVs, normals, and tangents ([export-optimization-guide.md](export-optimization-guide.md)).
6. Validate with a checker texture or overlay render before final material tuning.

## Unwrap and Pack with uv_pack

`uv_pack.py` runs a production unwrap/pack pass per object group:

1. Copies shared mesh data (`ob.data.users > 1`) and creates a `UVMap` layer only when the mesh has none. Operators act on each mesh's **active** UV layer — set `mesh.uv_layers.active` before the call when a mesh has several maps.
2. Optional `--seams-from-sharp ANGLE`: marks seam edges whose face angle exceeds the angle, plus boundary edges (edges with one face). Records `seams_marked` per object.
3. With `seams` or `min_stretch`, warns when an object has no seam edges, because unwrapping a closed shell without seams produces one stretched or collapsed island.
4. Unwraps, then detects collapsed unwraps (more than 20% of faces with ~zero UV area) and falls back to Smart UV Project for those objects, recording `"fallback": "smart (unwrap collapsed: add seams for control)"`.
5. Runs `average_islands_scale`, then packs all named objects' islands into 0–1 with pixel margins and optional rotation.
6. With `--lightmap`, adds `UVMap_Lightmap` via `uv.lightmap_pack` and restores the first UV layer as active.

| `--method` | Algorithm | Use when | Watch |
|---|---|---|---|
| `smart` (default) | Smart UV Project at `--angle 66` | Hard-surface and flat-panel quick unwraps, rigid parts | More seams, less control; inspect island layout |
| `seams` | Angle-Based Unwrap on marked seams | Organic/character atlases with controlled cuts | Needs seams; pair with `--seams-from-sharp` or manual marks |
| `min_stretch` | SLIM (Minimum Stretch) on marked seams | Organic forms where stretch must be minimised | Needs seams; slower; check fallback |

| Option | Default | Meaning |
|---|---|---|
| `--objects A B` | selected, else visible meshes | Exact mesh names to process |
| `--angle` | `66` | Smart Project angle limit in degrees |
| `--seams-from-sharp` | off | Mark seams on edges above this angle (and boundary edges) before unwrapping |
| `--res` | `2048` | Target texture resolution that converts `--margin-px` to a UV fraction |
| `--margin-px` | `8` | Gap between islands in pixels at `--res` (`margin = margin_px / res`); use 12–16 px for bakes |
| `--shape` | `AABB` | Pack shape: `AABB` (fast), `CONVEX`, or `CONCAVE` (tightest fit, but 2–25 s even on small meshes headless; compare coverage and time) |
| `--lightmap` | off | Add a non-overlapping `UVMap_Lightmap` and keep the first UV map active |
| `--save` | none | CLI only: save the `.blend` after success |

MCP call:

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import uv_pack
result = uv_pack.run(objects=["SM_Crate_low"], method="seams", seams_from_sharp=60, res=2048, margin_px=12)
# {"ok": true, "method": "seams", "margin_fraction": 0.00586,
#  "objects": {"SM_Crate_low": {"seams_marked": <n>, "uv_maps": ["UVMap"]}}, "warnings": []}
```

- Result schema: `{"ok", "method", "margin_fraction", "objects": {<name>: {"uv_maps", "seams_marked"?, "fallback"?}}, "warnings"}`.
- Hard-surface tangent-space bakes: split UVs at intentional hard shading edges and add cuts on undersides and occluded sides. `--seams-from-sharp 60` only marks geometric splits — inspect softer shading splits separately.
- `min_stretch` and `seams` need sensible cuts, especially on closed shells. Read `warnings` and per-object `fallback`; `smart` is a quick alternative for rigid parts.
- For trim strips use Follow Active Quads and align rows to the trim texture.
- Subdivision Surface meshes: unwrap the base (low-poly) mesh before SubSurf — SubSurf interpolates UVs, so an unwrap done on the evaluated high-resolution mesh is wasted work.
- Margins are fractions of texture space (`--margin-px / --res`): leave room for bake dilation, lower mips, and filtering.
- Lightmaps need unique, padded coverage. Stacked mirrored shells and repeating trim strips can be intentional for surface textures; separate overlapping islands for unique bakes. For UDIMs check each tile and keep image sources tiled.
- In Blender 5.x UV selection state is shared across maps — confirm the active layer and selected faces before invoking an Edit Mode UV operator.
- `CONCAVE` packing is slow headless; iterate with `AABB`, then compare coverage and packing time against `CONVEX`/`CONCAVE`.

### Live Unwrap

To straighten rows of vertices or align an island to a grid: pin UV vertices in the UV Editor, enable `scene.tool_settings.use_uv_select_sync = True`, and toggle Live Unwrap (`UV` menu). Editing the 3D mesh then updates the pinned UV layout in real time.

## Seam Placement

Place more seams rather than fewer: stretching and uneven texel density hurt more than the seams themselves.

- **Good seam positions:** hidden areas (back of the head, inside legs, underside of objects); edges that already break (box corners); where colour or material changes (leather vs metal on a holster); where high curvature meets low curvature.
- **Avoid:** across smooth surfaces visible from key angles (forehead, car hood); on silhouettes (visible cracks); in high-detail areas (eyes, mouth, intricate trim).

## Texel Density with texel_density

Texel density is pixels per world metre. For a square texture: `density = resolution × sqrt(UV area / physical area in m²)`. The measurement uses the active UV layer, the world transform, and `scene.unit_settings.scale_length`.

- **Measure only** (no `--set`): per object reports `px_per_m` (area-weighted mean), `island_min`, `island_max`, `islands`, and `spread` (`island_max / island_min`). A good mean can conceal a collapsed island — inspect `island_min` and `spread`, not only `px_per_m`.
- **Set** (`--set PX_PER_M`): scales every island to the target density about its UV centre, then packs **all named objects together** into one shared 0–1 tile (`pack_islands(scale=False, rotate=True, shape_method="AABB")`) because per-object packing would stack their islands. It re-measures into `after: {"px_per_m", "fits_0_1", "hint"?}`. Unwrap before setting (otherwise it raises); a mesh with no UV map returns `{"error": "no UV map"}`.
- `pass` is true when every object has a UV map and no island collapsed (`island_min > 0`); in measure-only mode that is the whole check (no `after` field). With `--set`, `pass` also requires every `after.fits_0_1` to be true — if false, reduce density, raise `--res`, or split into more texture sets/UDIMs.
- Options: `--res` (default 2048), `--set` (target px/m; omit to only measure), `--margin-px` (default 8, used when repacking after `--set`), `--save` (CLI only).

| Asset type | Texel density | Texture sizing |
|---|---|---|
| Hero character (close-up) | 1024–2048 px/m | 4K body, 2K accessories |
| NPC | 512–1024 px/m | 2K |
| Environment props | 256–512 px/m | 1K–2K |
| Background scenery | 128–256 px/m | 512–1K |
| Mobile / lightweight | 64–128 px/m | 512 |

Choose the density from camera distance and platform memory. For intuition: 512 px/m uses a quarter of a 2K tile along a one-metre span. Verified example on a default 2 m cube: Smart Project at 2048 px measures 333.3 px/m; setting 512 px/m repacks to 512 px/m but needs more than one tile, so `fits_0_1` is false and `pass` is false with the split/raise-resolution hint.

Measure, then set:

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import texel_density
measured = texel_density.run(objects=["SM_Crate_low"], res=2048)
# {"ok": true, "pass": true, "objects": {"SM_Crate_low": {"px_per_m": <mean>, "island_min": <min>, "island_max": <max>, "islands": <n>, "spread": <max/min>}}}
scaled = texel_density.run(objects=["SM_Crate_low"], res=2048, set=512, margin_px=12)
# {"ok": true, "pass": <fits_0_1 and island_min > 0>, "objects": {"SM_Crate_low": {..., "after": {"px_per_m": <actual>, "fits_0_1": <bool>, "hint"?: ...}}}}
```

Checker verification — swap the active material slot for a checker and look for equal square size across the surface:

```python
import bpy
obj = bpy.data.objects["GEO_character"]
if obj.data.users > 1:
    obj.data = obj.data.copy()
mat = bpy.data.materials.new("MAT_checker")  # 5.3: already has a Principled BSDF node tree
bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
checker = mat.node_tree.nodes.new("ShaderNodeTexChecker")
checker.inputs["Scale"].default_value = 50  # tune by eye
mat.node_tree.links.new(checker.outputs["Color"], bsdf.inputs["Base Color"])
i = obj.active_material_index
if i < len(obj.data.materials):
    obj.data.materials[i] = mat
else:
    obj.data.materials.append(mat)
```

Look up nodes by `type`, not by localized node names. The snippet copies shared mesh data and replaces only the active material slot; remove the checker material from the delivery copy afterwards.

## Projection and Atlas Mapping

### Project local X/Z to 0–1 UVs

```python
import bpy

def assign_front_projected_uv(obj_name, uv_name="UV_front_projected"):
    obj = bpy.data.objects[obj_name]
    mesh = obj.data
    uv = mesh.uv_layers.get(uv_name) or mesh.uv_layers.new(name=uv_name)
    mesh.uv_layers.active = uv
    xs = [v.co.x for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    minx, maxx, minz, maxz = min(xs), max(xs), min(zs), max(zs)
    dx, dz = max(maxx - minx, 1e-8), max(maxz - minz, 1e-8)
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv = ((co.x - minx) / dx, (co.z - minz) / dz)
    mesh.update()
```

This projects local object-space X/Z to 0–1 (front view). For a world-space front view, transform `co` with `obj.matrix_world` before normalising. A flat projection stretches sidewalls; use it for front-facing hero surfaces and give back caps and sidewalls their own treatment (see [Closed-Surface Coverage Audit](#closed-surface-coverage-audit)).

### Remap local UVs into an atlas rectangle

Atlas rectangles are `[u0, v0, u1, v1]` in normalized UV coordinates. Use after creating local 0–1 UVs for the part:

```python
def remap_uv_rect(obj_name, rect, uv_name=None):
    obj = bpy.data.objects[obj_name]
    layer = obj.data.uv_layers.get(uv_name) if uv_name else obj.data.uv_layers.active
    u0, v0, u1, v1 = rect
    for item in layer.data:
        u, v = item.uv
        item.uv = (u0 + u * (u1 - u0), v0 + v * (v1 - v0))
    obj.data.update()
```

### Map parts to atlas regions with atlas_region_mapper

The upstream pixel-space region detector is not bundled because it imports OpenCV (`cv2`), which Blender's bundled Python does not provide. Extract bounding boxes offline with any image tool or by inspection, then use the stdlib mapper for part-to-region candidates:

1. Write `atlas_regions.json` — `{"regions": [...]}` in the upstream `atlas_regions.v1` shape, one entry per candidate region with `index`, `area`, `bbox_px` (`[x, y, width, height]` in pixels from the image's top-left), `uv_rect` (`[u0, v0, u1, v1]` in Blender's bottom-left UV origin: `u0 = x / w`, `u1 = (x + width) / w`, `v1 = 1 - y / h`, `v0 = 1 - (y + height) / h`), and `role_hint` (start with `"unclassified"`, sort largest area first).
2. Write `part_inventory.json` — `{"parts": [{"name": "petal_a", "bbox_px": [10, 10, 80, 120], "class": "structural"}]}`.
3. Run the mapper (system Python, no Blender):

```powershell
python ../scripts/analysis/atlas_region_mapper.py --parts part_inventory.json --regions atlas_regions.json --out atlas_part_map_draft.json --max-candidates 5
```

4. Read the draft (`schema: "atlas_part_map_draft.v1"`). Each mapping lists `part`, `part_class`, `part_bbox_px`, ranked `candidates` (`region_index`, `region_bbox_px`, `region_uv_rect`, `score`, `role_hint`), `selected_region_index: null`, and `status: "needs_semantic_review"`.
5. Semantics win. Reject decorative/aura/composite-preview regions unless the target is context or aura; match parts by role, aspect ratio, and relative size; rename ambiguous regions by hand; then lock `selected_region_index` per part (or declare `procedural/no_texture`). Do not map a full rosette/composite atlas region onto individual petals unless the mesh is a single rosette sheet.
6. For each mapped part, create/activate its UV layer, build local 0–1 UVs, and remap into the chosen `uv_rect` with `remap_uv_rect`.
7. Supplemental map sanity check: verify roughness/bump/emission/lightmap shares the same UV layout and semantic region as basecolor. If a supplemental map contains aura dots, guide marks, lightmap blobs, or decoration outside the part, leave it disconnected for that mesh and use constant roughness/bump plus explicit edge/glow geometry.

Candidate scoring (lower is better): aspect cost `|ln(part aspect / region aspect)|` + `0.15 × |ln(part area / region area)|` + `0.75` composite penalty when the region is larger than 35% of the largest region. The draft is a starting point, never an automatic assignment.

Source-locked reconstruction pairing: [reference-reconstruction-guide.md](reference-reconstruction-guide.md), [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md), and [reference-validation-guide.md](reference-validation-guide.md).

## Decals and Alpha Materials

- Alpha decals must connect the image's `Alpha` output to Principled `Alpha`, use a keyed PNG, and set an alpha-aware render method. In Blender 5.3 EEVEE that is `mat.surface_render_method = "DITHERED"` (as `decal.py` does) plus `mat.use_backface_culling = True`. No black backing planes.
- `decal.py` builds a conforming decal mesh: closest surface point to a world point on the target, subdivided UV grid sized by `--size` (height follows the image aspect, or solid `--color` in linear RGB without an image), +Z aligned to the surface normal with `--rotation` degrees about it, lifted by `--offset` (default `0.002` = 2 mm, above the 1 mm z-fight QA threshold and below visible floating), shrinkwrapped `PROJECT`/`ABOVE_SURFACE` with `project_limit = max(w, h)`, parented to the target, no shadow casting. It doubles subdivision (up to 128) until the minimum measured gap is at least 0.6 × offset.
- Options: `--target` (required), `--at X Y Z` (required, world point near the surface), `--image`, `--color R G B` (linear, default `0.8 0.8 0.8`), `--size` (width in metres, default `0.5`), `--rotation` (degrees, default `0`), `--offset` (default `0.002`), `--subdiv` (default `16`), `--name` (default `DC_<image stem>` or `DC_Decal`), `--save` (CLI only).
- Result: `{"ok": true, "decal", "target", "size_m", "offset_m", "subdiv", "gap_min_m", "gap_max_m"}` plus `warning` when it lifts off (max gap > 3 × offset → smaller size or split the decal) or dips (min gap < 0.6 × offset → raise `--offset` or move it off the sharp crease).
- Keep HUD/aura/rim-only overlays as curves or planes in a separate overlay collection — they are accents, not surface coverage.

## Closed-Surface Coverage Audit

A model can look textured from the front because of a projected front image or curve overlays while its back cap and sidewalls are plain in a spin/turntable. Run this gate after geometry is locked and before final material/look/animation acceptance.

Surface taxonomy for extruded/logo-like assets:

1. `front_cap` — canonical front texture/decal mapped onto real mesh faces.
2. `back_cap` — back texture, back linework, or baked/procedural fill mapped to the real back cap.
3. `sidewall` — depth surface connecting front and back, with its own UV parameterisation or material coordinates.
4. `overlay_context` — HUD/aura/circles; never counted as surface coverage.

Failure modes the audit and review must catch:

- Back detail exists only as a floating plane or curve overlay, not a material/UV on the back surface.
- Sidewalls have procedural colour only, with no side UV island, generated/object coordinate material, or baked strip.
- A back projection covers only a centre shape and leaves the silhouette/back mesh plain.
- Side/back QA uses front-biased frames only.
- Decorative HUD/aura is mistaken for surface coverage.

Workflow:

1. **Audit current coverage** with `surface_texture_coverage_audit.py` (below): per-object UV layers, material slots, image texture nodes, face counts per material index, warnings. Default scope is objects named with the `AVATAR_BASE__` or `SIDE_BACK__` prefix — pass `--objects` explicitly for other assets.
2. **Reject overlay-only fixes.** Curves and planes may add rim accents, but do not satisfy back/side fill unless the mesh surface beneath is also textured/materialized.
3. **Create per-surface UVs.** Front/back caps: project local X/Z to 0–1 or map into a front/back atlas rectangle. Sidewall: map perimeter arc length to U and depth/front-back coordinate to V. If no clean side texture exists, use a procedural side material plus a baked glow/edge strip and document it.
4. **Assign true surface materials.** Back cap and sidewall faces need material nodes, active UVs, and/or generated coordinates; separate curves stay accents.
5. **Validate turntable frames:** front, 45°, side/edge-on, back-on, opposite 45°, and rest. Back and side frames must show surface fill, not outlines.

Run the audit inside the live Blender session through MCP `execute_blender_code` (the script parses `sys.argv`, so rewrite it before `runpy` and restore it afterwards):

```python
import runpy, sys
saved = sys.argv
sys.argv = ["surface_texture_coverage_audit.py", "--objects", "AVATAR_BASE__Logo", "SIDE_BACK__Logo",
            "--out", r"D:\work\coverage.json"]
try:
    runpy.run_path(r"<skill-dir>/scripts/analysis/surface_texture_coverage_audit.py", run_name="__main__")
finally:
    sys.argv = saved
result = {"audited": True}
```

Output schema `surface_texture_coverage_audit.v1`: `objects` (each with `name`, `type`, `parent`, `uv_layers`, `materials` entries `{slot, name, image_nodes, uses_nodes}`, `face_material_counts`, `warnings`) and `summary` (`objects`, `warnings`, `warning_items`). It writes `--out` if given and always prints the JSON.

- Non-mesh objects warn "Not a mesh surface; counts as overlay/accent unless converted/assigned to surface."
- A mesh with no UV layers warns "Mesh has no UV layers."
- A material slot used by faces but with no Image Texture node warns to verify procedural/generated coverage is intentional.
- Acceptance gates: back-cap and sidewall faces have a declared texture/procedural coordinate policy; overlay/context collections are excluded from coverage counts; the QA contact sheet includes back and edge-on frames; the report states which surfaces are image-textured, procedural, baked, or intentionally plain. Previews and topology checks live in [asset-qa-guide.md](asset-qa-guide.md).

## UV Checks Before Bake or Export

- [ ] UV layer exists and is active (`mesh.uv_layers.active`); for a second set pass `--uv-layer` to `bake_maps.py`.
- [ ] Checker grid shows no obvious stretching on front-facing parts.
- [ ] Atlas rectangles are per-part, never the full atlas on every mesh; supplemental maps share the same layout.
- [ ] Basecolor is `sRGB`; roughness, metallic, bump, normal, AO, curvature, and lightmap are `Non-Color`.
- [ ] Alpha decals have alpha-connected materials, an alpha-aware render method, and no black backing plane.
- [ ] Front overlay render confirms alignment with the source template.
- [ ] `qa_check` reports no missing UVs or zero-area UV faces (`--require-pass` gates those under the default `game` profile); overlap > 5% is an advisory warning only and never fails `pass`. Its raster is per object and can miss tiny or cross-object overlaps — review the full atlas in the UV Editor.
- [ ] Unique UVs for a unique bake: isolate mirrored/stacked copies, split UVs at intentional hard tangent breaks, and keep the same triangulation and tangent basis at export ([texture-baking-guide.md](texture-baking-guide.md), [export-optimization-guide.md](export-optimization-guide.md)).
- [ ] Base GLB embeds/exports expected images and excludes reference planes and overlays.
- [ ] Closed-surface assets pass the coverage audit for front, back, and sidewall.

## Common Pitfalls

- **Stretched textures on parts of the mesh** — thin or badly placed seams → add seams in hidden areas, then unwrap (`uv_pack --method seams` or `min_stretch`); `uv_pack` already runs Average Islands Scale before packing.
- **`uv_pack --method seams` or `min_stretch` unwraps a closed shell as one blob** — no seam edges marked (and on smooth organic shells `--seams-from-sharp 60` marks zero edges) → mark seams manually on hidden areas, or use `--method smart` for a quick layout; read `warnings`.
- **Visible seams as bright or dark lines** — insufficient bake dilation → raise `bake_maps --margin-px` (passed directly to `bake.margin` in pixels with `EXTEND`; see [texture-baking-guide.md](texture-baking-guide.md)), check normal consistency across the seam.
- **Wasted UV space / small islands floating** — packing without margins or shape control → pack with an appropriate `--margin-px` and compare `AABB`/`CONVEX`/`CONCAVE`; note `CONCAVE` is slow headless.
- **Texel density wildly uneven** — never equalised after unwrap → `uv_pack` runs Average Islands Scale; verify with `texel_density.run` and check `island_min`, `island_max`, and `spread` (a good mean hides a collapsed island).
- **`texel_density --set` returns `pass: false` with `fits_0_1: false`** — requested density needs more than one 0–1 tile → lower `--set`, raise `--res`, or split into texture sets/UDIMs.
- **`texel_density --set` raises "unwrap every target before setting density"** — one named mesh has no UV layer or no faces → unwrap first or remove it from the object list.
- **Objects you never wanted repacked moved together** — `--set` repacks all named objects into one shared tile so their islands do not stack → pass only the objects that share that texture set.
- **Subdivision Surface UVs look bad** — the mesh was unwrapped after SubSurf → unwrap the base mesh before SubSurf; SubSurf interpolates UVs.
- **Normal or roughness map looks inverted / bump wrong** — image left in `sRGB` → set `img.colorspace_settings.name = "Non-Color"` for data maps.
- **Texture looks like random atlas noise** — the full atlas was projected onto every part → crop or remap each part into its own atlas rectangle (`remap_uv_rect`), and lock `selected_region_index` from `atlas_region_mapper.py` instead of trusting ranked candidates.
- **A supplemental map adds aura dots or guide marks to a part** — its layout does not match the basecolor region semantically → leave it disconnected for that mesh and use constant values plus explicit geometry; the mapper draft is not a substitute for semantic review.
- **Black square behind an alpha decal** — alpha ignored or the source PNG is not keyed → connect texture Alpha to Principled Alpha, set `surface_render_method = "DITHERED"`, key the PNG, and drop the backing plane.
- **Decal floats or dips on a curved/creased surface** — offset or size is wrong for the curvature → read `gap_min_m`/`gap_max_m` and `warning`; lift-off (max gap > 3 × offset) → smaller `--size` or split the decal; dip (min gap < 0.6 × offset) → raise `--offset` or move it off the sharp crease. The default 2 mm offset sits above the 1 mm z-fight QA threshold.
- **Back and sides look plain in a turntable while the front looks textured** — a projected plane or curve overlays count as a false pass → audit with `surface_texture_coverage_audit.py`, give caps and sidewall real UVs/materials, and render back and edge-on frames.
- **`surface_texture_coverage_audit.py` actually ran but failed on `blender -b -P script -- ...`** — plain `argparse` sees Blender's own `-b -P ...` arguments in `sys.argv` → run it through MCP with the rewritten `sys.argv` + `runpy` pattern above (or any wrapper that sets `sys.argv` to just script + options).
- **Coverage audit reports zero objects** — the default scope only matches names with the `AVATAR_BASE__` or `SIDE_BACK__` prefix → pass `--objects` explicitly.
- **Lightmap glows unnaturally** — the lightmap is wired as emission → use it as a multiply/helper input or a separate channel, never emission.
- **Edit Mode UV operators hit the wrong map or subset** — Blender 5.x shares UV selection state across maps → confirm `uv_layers.active` and the selected faces before calling UV operators.
- **GLB exports without a texture** — material uses a non-exportable shader or an unconnected image → use Principled BSDF + Image Texture nodes with active UVs ([materials-guide.md](materials-guide.md), [export-optimization-guide.md](export-optimization-guide.md)).
