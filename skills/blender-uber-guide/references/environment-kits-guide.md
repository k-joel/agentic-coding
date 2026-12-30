# Environment Kits Reference Guide

Scope: build game-ready terrain, biome scatter layers, and modular kit pieces in Blender 5.3+, then validate units, pivots, grids, and seams before handoff. Length inputs are in meters unless noted, and the tools are deterministic (no simulation cache).

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract, headless runner, and save rules, and with [asset-qa-guide.md](asset-qa-guide.md) and [export-optimization-guide.md](export-optimization-guide.md) for final delivery. Weather and wet/snow layers on the same terrain live in [weather-fx-guide.md](weather-fx-guide.md); sky lighting lives in [lighting-guide.md](lighting-guide.md).

## Contents

- [Preflight](#preflight)
- [Workflow Decision Table](#workflow-decision-table)
- [Scripts and Contracts](#scripts-and-contracts)
- [Terrain Generation](#terrain-generation)
- [Biome Scatter](#biome-scatter)
- [Modular Kit Checks](#modular-kit-checks)
- [Scale and Seam Validation](#scale-and-seam-validation)
- [Procedural vs Baked Handoff](#procedural-vs-baked-handoff)
- [Common Pitfalls](#common-pitfalls)

## Preflight

1. **Connection:** if the `blender` MCP server or its tools are missing or failing, run [setup-guide.md](setup-guide.md) first. Send Python to the `execute_blender_code` MCP tool with `result` assigned at top level (no `return`); see [core-workflow-guide.md](core-workflow-guide.md#tool-contract).
2. **Read the scene before mutating it:** run `env_report` (for example `python ../scripts/run_in_blender.py --blend IN.blend --tool env_report`, or `env_report.run()` from MCP) and record `blender`, `units.scale_length`, `engine`, `camera`, `objects`, and `frame_range`. The generators below interpret length flags in meters and convert with `units.scale_length`.
3. **Work on a copy:** generators reuse or replace owned datablocks (`terrain`, `scatter`, `kit_check`) and `--fix` mutates pieces in place. Save a working copy first. Do not restructure a user's live scene to run a tool.
4. **Pick the destination first:** decide the target importer or engine, traversal scale, camera distance, and grid convention before generating geometry. Build a small test patch or a pair of adjacent kit modules first.

## Workflow Decision Table

| Goal | Tool | Decide before running | Proof to check |
|---|---|---|---|
| Terrain from procedural noise | `terrain.py` (`--type fbm\|ridged\|hills`) | `size`, `res`, `height`, feature `scale` | `tris`, `cell_m`, `height_range_m`, rendered silhouette |
| Terrain from an existing heightmap | `terrain.py --heightmap` | Source image path and a separate output path | Orientation and two known elevations in render/import |
| Engine terrain handoff | `terrain.py --export-heightmap --export-splat` | 16-bit PNG for UE-style, `.raw` for Unity-style; splat PNG | Weights sum to 1; orientation verified after import |
| Instanced trees, rocks, cover | `scatter.py` | Prototype collection, density, slope/height band, mask | `instances`, `by_source`, `samples`, rendered cliffs/overlaps |
| Engine foliage/instancing data | `scatter.py --export-points` | Export before realizing | JSON `instances[]`, Z-up meters, WXYZ quaternions |
| Real merged scatter mesh | `scatter.py --realize` on a delivery copy | Triangle budget for the realized layer | `tris_total`, `qa_check` / LODs (`asset-qa-guide.md`) |
| Modular walls, floors, trims | `kit_check.py` | One pivot convention and one grid for the whole kit | `pass: true`, warnings reviewed, snap render |
| Scene units/version sanity | `env_report.py` | — | `units.scale_length`, `engine`, `objects` |

## Scripts and Contracts

| Script | Purpose | `run(**kwargs)` keys | CLI-only |
|---|---|---|---|
| `../scripts/terrain.py` | Grid terrain from noise/heightmap; sculpt passes, attributes, auto material, height/splat export | `size, res, height, type, scale, octaves, seed, heightmap, erosion, terrace, flatten, material, export_heightmap, export_splat, name` | `--save` |
| `../scripts/scatter.py` | Geometry Nodes Poisson scatter from a prototype collection with slope/height/mask filters | `target, collection, density, min_distance, max_slope, height_min, height_max, mask, scale, align, seed, realize, name, export_points` | `--save` |
| `../scripts/kit_check.py` | Validate/fix modular pieces: transforms, footprint, pivot, seams, texel density, prefix | `objects, grid, pivot, texture, tol, prefix, fix` | `--save` |
| `../scripts/env_report.py` | Read-only version, engine, units, render/color, object inventory | `limit, match` | — |

- **MCP pattern:** `sys.path.insert(0, r"<skill-dir>/scripts"); import <name>; result = <name>.run(**kwargs)`. Each tool returns a JSON-serializable dict (`ok: true` on success) and raises `ValueError`/`KeyError` on invalid input. `kit_check.run` is the only report carrying `pass`.
- **Headless pattern:** `python ../scripts/run_in_blender.py [--empty | --blend IN.blend] --tool <name> [--require-pass] -- <flags>`, with `--save out.blend` appended to save. `--tool NAME -- --help` prints the option schema. `--empty` starts without the factory cube/camera/light. `--require-pass` exits 3 unless the final result has `pass: true`.
- **Saving from MCP:** `--save` is CLI-only and `save=` must not be passed to `run()` ([core-workflow-guide.md](core-workflow-guide.md#runner-flags-and-exit-codes)); call `bpy.ops.wm.save_as_mainfile(filepath=..., check_existing=False)` explicitly (this changes the open file path).
- **Paths:** `//name` is blend-relative; other relative paths resolve from the process working directory. Missing parent directories are created for exports and `--save`.
- **Scope flags:** `kit_check` and other `--objects` tools resolve explicit names first; omitted/`None` means selected meshes, else all visible meshes. Pass `--objects` explicitly in production scenes.

## Terrain Generation

### 1. Choose the grid and noise type

A terrain is a regular grid: `res²` vertices, `2 × (res − 1)²` triangles, cell size `size / (res − 1)`. Use `2^n + 1` resolutions (`129, 257, 513, 1025`) so heightmaps import 1:1 into Unity Terrain / UE Landscape. For `size=400, res=513` the spacing is `400/512 ≈ 0.781 m`. Choose resolution for the target importer and tile large worlds before adding fine detail.

| `--type` | Use for | Noise basis in script |
|---|---|---|
| `fbm` | Rolling ground, meadows, seabed | Fractal Perlin |
| `ridged` | Peaks, crags, mountain ranges | Ridged multifractal |
| `hills` | Varied relief, eroded uplands | Heterogeneous terrain |

### 2. Generate

Headless example (writes a new file; no existing scene mutated):

```powershell
python ../scripts/run_in_blender.py --empty --tool terrain -- --size 400 --res 513 --height 60 --type ridged --erosion 30 --flatten 0 0 40 --material --seed 7 --export-heightmap Height.png --export-splat Layers.png --save valley.blend
```

MCP example:

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import terrain

report = terrain.run(size=200, res=257, height=30, type="ridged", scale=80,
                     octaves=6, seed=7, erosion=20, flatten=(0, 0, 15),
                     material=True, export_heightmap=r"C:\out\Height.png",
                     export_splat=r"C:\out\Splat.png", name="Terrain_Valley")
result = report
```

| Option | Default | Rule / effect |
|---|---|---|
| `size` | `200.0` m | Square edge length; must be > 0. |
| `res` | `257` | Vertices per side; must be ≥ 2; `> 1025` returns a warning to tile/chunk for engines and LODs. |
| `height` | `30.0` m | Relief after noise/heightmap normalization (min → 0, max → height), before erosion/terrace/flatten. Must be ≥ 0. |
| `type` | `fbm` | `fbm`, `ridged`, or `hills`. |
| `scale` | `80.0` | Feature size; must be > 0. Larger = broader landforms. |
| `octaves` | `6` | Noise detail octaves; must be ≥ 1 (`hills` caps internally at 4). |
| `seed` | `0` | Repeatable noise offset. |
| `heightmap` | `None` | Image replaces noise: nearest-resampled to `res × res`, R channel used, normalized to `height`. Image is removed from the blend after read — preserve the source at its own path. |
| `erosion` | `0` | Integer thermal-erosion passes: 33° talus, rate 0.25, 4-neighbourhood, no wrap at borders. Must be ≥ 0. |
| `terrace` | `0.0` m | > 0 adds flats with short risers at that step height. Must be ≥ 0. |
| `flatten` | `None` | `(X, Y, RADIUS)` in meters; averages height inside the disk and smoothstep-blends back out to 1.6 × radius. Radius must be > 0. |
| `material` | `False` | Creates and assigns auto material `M_<name>`. |
| `name` | `Terrain` | Object/mesh name. Re-running rebuilds the owned mesh; a non-owned, multi-scene, shape-keyed, or multi-user object with that name raises `in use`. |
| `export_heightmap` | `None` | `.png` (16-bit grayscale) or `.raw` (unsigned little-endian 16-bit). |
| `export_splat` | `None` | `.png` only; RGBA 16-bit. |

Validation raises before work for: `res < 2`, non-positive `size`/`scale`/flatten radius, negative `height`/`erosion`/`terrace`, `octaves < 1`, the same real path used for source heightmap and either export, or wrong export extensions.

### 3. Check the generated terrain

Return keys: `ok`, `object`, `size_m`, `res`, `cell_m`, `tris`, `height_range_m` (`[min, max]`), `slope_mean_deg`, `rock_pct`; plus `material` (when requested), `heightmap` with `heightmap_z_scale_m` (max − min, when exported), `splat` (when exported), and `warning` when `res > 1025`.

Inspect the live mesh attributes the material and scatter depend on:

```python
import bpy

ob = bpy.data.objects["Terrain_Valley"]
me = ob.data
slope = me.attributes["ENV_Slope"].data
height = me.attributes["ENV_Height"].data
result = {
    "verts": len(me.vertices),
    "tris": sum(len(p.vertices) - 2 for p in me.polygons),
    "attrs": [a.name for a in me.attributes],
    "slope_max_deg": round(max(d.value for d in slope) * 90.0, 1),
    "height_min_max": [round(min(d.value for d in height), 3), round(max(d.value for d in height), 3)],
}
```

- `ENV_Slope` (POINT, FLOAT) stores slope in degrees ÷ 90; `ENV_Height` stores normalized 0–1 height. The auto material `M_<name>` reads both attributes plus Object-coordinate noise (`Scale` 0.15, `Detail` 6) added with weight 0.12 to nudge the edges.
- Auto look: rock above ≈ 35° (`ROCK_DEG`), snow above ≈ 75% height (`SNOW_H`) on slopes below ≈ 40°, grass elsewhere. Albedo ranges: grass `(0.045, 0.075, 0.02)`–`(0.08, 0.10, 0.03)`, rock `(0.2, 0.18, 0.16)`, snow `(0.8, 0.82, 0.86)`. Roughness is 0.85 (grass/snow) to 0.7 (rock).
- A `UVMap` layer is created with `(X + size/2)/size, (Y + size/2)/size`.
- Re-check `height_range_m`, `cell_m`, `slope_mean_deg`, and walkable routes after erosion, terracing, and flattening — flattening levels the disk but leaves the surrounding transition.

### 4. Export heightmap and splat

- **Heightmap:** values are `round(hn × 65535)` where `hn = (h − h.min()) / (h.max() − h.min())`. `.raw` writes little-endian unsigned 16-bit; `.png` writes 16-bit grayscale. Row 0 is the −Y (south) edge. Reconstruct engine height as `min_height + normalized_height × heightmap_z_scale_m` using `height_range_m[0]` and `heightmap_z_scale_m`. Verify orientation with an asymmetric feature and compare two known elevations after import.
- **Splat PNG:** RGBA 16-bit data (R grass, G rock, B snow, A = 1) computed analytically, not from the node tree: rock ramps 33–37°, snow ramps 72–78% height and fades out between 36° and 40° slope, grass is the remainder. Sample as data (linear/raw), and check R + G + B = 1 in the importer.
- Both export writers temporarily switch the scene to PNG and Raw view transform and restore render/view settings in `finally`; running them does not change your saved view transform.

## Biome Scatter

### 1. Prepare the prototype collection

- Create a separate collection per layer (for example `Trees`, `Shrubs`, `Rocks`) with **one prototype per child object**, each origin at its ground contact.
- Keep the terrain object **outside** that collection. The scatter source collection must not contain the target.
- Bake object scale and keep each prototype's local +Z up. On terrain, bake rotation and scale before scattering: the filters read the target's **object-space** Position and Normal Z.
- The run excludes the prototype collection in the active view layer (`layer_collection.exclude = True`) so prototypes do not render at the origin. A re-linked/new collection must be excluded again or re-run.

### 2. Scatter a layer

```powershell
python ../scripts/run_in_blender.py --blend valley-with-trees.blend --tool scatter -- --target Terrain --collection Trees --density 0.02 --min-distance 5 --max-slope 25 --height-max 45 --seed 7 --export-points //trees.json --save forest.blend
```

MCP:

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import scatter

result = scatter.run(target="Terrain_Valley", collection="Trees", density=0.02,
                     min_distance=5.0, max_slope=25.0, height_max=45.0, seed=7,
                     name="ENV_Trees", export_points=r"C:\out\trees.json")
```

| Keyword | Default | Rule / effect |
|---|---|---|
| `target` | required | Editable MESH in the active view layer, not a library link, not in the prototype collection. |
| `collection` | required | Non-empty prototype collection; linked objects are instanced per child with their own origins. |
| `density` | `0.1` | Max points per m² before Poisson spacing, filters, and mask. Must be ≥ 0. |
| `min_distance` | `1.0` m | Poisson spacing. Must be ≥ 0. |
| `max_slope` | `30.0`° | Keep points whose surface normal is within this angle of +Z (0–180). |
| `height_min` / `height_max` | ±1e9 m | Keep points inside this target-local-Z band; `height_min ≤ height_max`. |
| `mask` | `None` | Vertex group or float attribute on the target; scaled into Distribute Points' Density Factor — it thins density, it is not a hard boolean cut. Missing name raises. |
| `scale` | `(0.8, 1.2)` | Uniform random per-instance scale range; `0 < min ≤ max`. |
| `align` | `0.0` | 0–1 rotation of local +Z toward the surface normal. Use 0 for upright trees, ≈ 0.8 for rocks. |
| `seed` | `0` | Repeatable random stream for points, selection, rotation, scale. |
| `realize` | `False` | Merges instances into real geometry. Work on a delivery copy. |
| `name` | `ENV_<collection>` | Modifier name. A name owned by a different node group raises `belongs to another modifier`. |
| `export_points` | `None` | JSON world transforms; rejected together with `realize=True`. |

Invalid input raises for: missing target/collection, target not editable/active, empty collection, target inside collection, out-of-range align/slope/density/spacing/height/scale, missing mask, or `realize` + `export_points`.

### 3. Read the report and layer

Return keys without `realize`: `ok`, `target`, `modifier`, `collection`, `instances`, `by_source` (per prototype), `samples` (≤ 500 placements sampled with a stride), `slope_max_deg`, `height_range`, `per_m2`; `warning` when nothing matches; `points_file` only when points were written. With `realize=True` the report returns early with `ok`, `target`, `modifier`, `collection`, `tris_total`.

- Zero instances means density too low, or the slope/height/mask filters excluded everything. Check `warning` and relax `--max-slope`, `--height-max`, or drop `--min-distance` before raising density.
- Verify `samples > 0`, `slope_max_deg ≤ max_slope`, and `height_range` inside the requested band. Then inspect cliffs, prototype overlaps, paths and sheltered spots in a render.
- Layer in order with a **distinct `--name` and collection per layer**: canopy trees → shrubs → rocks → foreground ground cover limited to visible patches. `--density` caps points/m² before spacing and filters; `--mask` is the way to restrict ground cover to painted patches.
- `--export-points` JSON schema: `{"up": "Z", "units": "m", "instances": [{"source", "location", "rotation_quat_wxyz", "scale"}]}` — world-space meters, Z-up, quaternion order WXYZ. No file is written when `instances` is 0.
- Export points **before** realizing; `--realize` with `--export-points` is rejected. Realize only on a delivery copy when an engine or export truly needs mesh geometry, then measure `tris_total` and review with [asset-qa-guide.md](asset-qa-guide.md).

## Modular Kit Checks

### 1. Fix one convention for the whole kit

| Pivot (`--pivot`) | Origin target | Use |
|---|---|---|
| `corner` | Bounding-box minimum `(x, y, z)` | Default; usual kit / Roblox convention |
| `bottom-center` | Center of the bottom face | Centered props, pillars |
| `center` | Bounding-box center | Symmetric props, decals |

Defaults: `grid=0.5` m, `tol=0.001` m (must be `0 ≤ tol < grid/2`), `texture=2048` px, `prefix="SM_"`. Choose one pivot and one grid and keep every piece in the kit consistent.

### 2. Run the check

```powershell
python ../scripts/run_in_blender.py --blend kit.blend --tool kit_check --require-pass -- --objects SM_Wall_4m SM_Floor_4m --grid 0.5 --pivot corner --texture 2048
```

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import kit_check

result = kit_check.run(objects=["SM_Wall_4m", "SM_Floor_4m"], grid=0.5,
                       pivot="corner", texture=2048, prefix="SM_")
```

Return shape: `ok`, `pass`, `grid_m`, `pivot`, `fixed`, `pieces` — each piece has `dims_m` (x, y, z in meters), `tris`, `texel_px_per_m` (or `None`), `errors`, and `warnings`. `pass` is true only when no piece has errors; warnings never fail the check.

| Severity | Finding | Cause / fix |
|---|---|---|
| Error | `unapplied scale` / `unapplied rotation` | Rotation > 1e-4 rad or scale ≠ 1 beyond 1e-4 → apply transforms (or `--fix` on a copy). |
| Error | `footprint ... not a multiple of the <grid> m grid` | X or Y dimension ≥ `grid − tol` and off-grid → resize or snap the piece. Dimensions thinner than a cell are treated as trim thickness and skipped. |
| Error | `pivot is not at the <pivot>: offset ... m (--fix)` | Origin is more than `tol` from the chosen pivot target → move origin / `--fix`. |
| Error | `N open-edge verts inside the piece (holes; seams must lie on its outer faces)` | Boundary edges on interior geometry → close holes; open seams belong only on outer faces. |
| Warning | `height ... off-grid (fine for props, not for walls)` | Z size not a grid multiple → confirm the piece type. |
| Warning | `placed off-grid at ...` | Object location X/Y off-grid → snap to grid. |
| Warning | `seam verts off the grid: neighbours won't weld` | Open boundary vertices at interior coordinates off-grid → move seams to grid lines. |
| Warning | `name lacks 'SM_' prefix` | Rename or pass `--prefix` for your convention (empty string disables). |
| Warning | `no UVs` / `texel density ... px/m vs kit median ... (>25% off)` | Missing UV layer, or texel density more than 25% from the kit median → unwrap/repack or set the real `--texture` size. |

Texel density is `sqrt(UV area / world area) × texture / unit_scale` summed over loop triangles, in pixels per meter. It is only computed for pieces with a UV layer and compares against the kit median when more than one piece has UVs.

### 3. Fix and recheck on a copy

`--fix` applies rotation and scale into the mesh, copies shared mesh data, and moves each origin to the target pivot without moving the geometry. It requires independent static pieces: any parent, child, shape keys, animation data, library link, constraint, or modifier raises before changes. Save a copy, run `--fix`, then re-run without `--fix` and confirm `pass: true` and clean warnings.

### 4. Snap test

Place two copies side by side, rotate one 90°, and render. Inspect normals, trim continuity, and light leaks across the seam (see [Scale and Seam Validation](#scale-and-seam-validation) for a boundary-edge report). Finish the kit with [asset-qa-guide.md](asset-qa-guide.md) and [export-optimization-guide.md](export-optimization-guide.md).

## Scale and Seam Validation

Run these checks in order before declaring an environment kit done:

1. **Units:** `env_report.run()` → confirm `units.scale_length` and `engine`. Tools convert metric flags with the scene unit scale; non-1 unit scales change how values land in the mesh.
2. **Terrain:** verify `cell_m`, `tris`, `height_range_m`, `slope_mean_deg`, `rock_pct`, and that `ENV_Slope`/`ENV_Height` exist and span the expected ranges. Render a low-angle view to check flattened play areas and walkable routes.
3. **Scatter:** verify `instances > 0`, `by_source` matches the intended prototypes, `samples > 0`, `slope_max_deg ≤ max_slope`, `height_range` inside the band, and `per_m2` is plausible. Check cliff edges, prototype intersections, and whether paths stay clear.
4. **Kit:** `kit_check` returns `pass: true`, then review every warning. Confirm pieces sit at grid intersections, share the pivot convention, and have texel density within 25% of the kit median.
5. **Seam boundary report:** count boundary edges and compare world bounds/dimensions without operators:

```python
import bpy
import bmesh
from mathutils import Vector

def seam_report(name):
    ob = bpy.data.objects[name]
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    boundary = sum(1 for e in bm.edges if e.is_boundary)
    bm.free()
    pts = [ob.matrix_world @ v.co for v in ob.data.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return {"object": name, "boundary_edges": boundary,
            "lo_m": [round(c, 4) for c in lo], "size_m": [round(c, 4) for c in (hi - lo)]}

result = seam_report("SM_Wall_4m")
```

6. **Visual seam pass:** snap copies, rotate one 90°, and inspect in a rendered view, not only in the viewport. Check normal continuity, trim alignment, z-fighting, and light leaks.

## Procedural vs Baked Handoff

| Deliverable | Keep procedural in Blender | Bake / export to engine |
|---|---|---|
| Terrain shape | `terrain.run` + `ENV_Slope`/`ENV_Height` for preview, scatter, and lookdev | 16-bit heightmap (`.png` gray or `.raw`) for terrain import; rebuild heights with `min + normalized × scale` |
| Terrain surface | `--material` auto material; attributes for masks | Splat PNG (R grass, G rock, B snow) + engine material, or bake the Blender material |
| Foliage and rocks | `scatter.py` Geometry Nodes instances stay lightweight and GPU-instanced in glTF | Points JSON for engine foliage tools, or `--realize` only when merged mesh geometry is required |
| Modular kit | `kit_check` validation and fix in Blender | Applied transforms/pivots, UVs, texel density, then FBX/GLB/USD via [export-optimization-guide.md](export-optimization-guide.md) |

- **Procedural attributes are Blender-side:** `ENV_Slope` and `ENV_Height` are float point attributes; generic FBX/glTF export does not carry them as custom float attributes. Hand off the splat PNG or bake the material (see [texture-baking-guide.md](texture-baking-guide.md) and [materials-guide.md](materials-guide.md)).
- **Preview vs splat edges:** the auto material adds up to 0.12 Object-coordinate noise to the slope/height thresholds; the splat PNG uses clean analytic ramps. Expect slightly different edges — use the splat PNG as the engine source of truth, and bake the material if you need an identical preview.
- **Heightmap fidelity:** keep the source heightmap at its own path (it is not embedded); tile large worlds and export per-tile heightmaps when `res > 1025` warns; always verify orientation and two known elevations after engine import.
- **LODs and QA:** after realizing scatter or adding snow/weather shells (see [weather-fx-guide.md](weather-fx-guide.md)), re-measure triangle cost with `mesh_stats.py` / `qa_check.py` and build LODs with `make_lods.py`; follow [asset-qa-guide.md](asset-qa-guide.md) and [export-optimization-guide.md](export-optimization-guide.md).

## Common Pitfalls

- **Re-running terrain raises `in use` or unexpectedly replaces geometry** — the tool reuses an owned object with the same `--name` and rebuilds its mesh, while non-owned, shape-keyed, multi-user, or multi-scene objects with that name are rejected → use a distinct `--name` per patch and run on a working copy.
- **Terrain triangle count is far higher than expected** — `res` is vertices per side, not segments: `res=513` is 512 cells and `2 × 512²` triangles → pick a `2^n + 1` resolution for the target importer and check `tris`/`cell_m` before adding detail.
- **Huge terrain returns a warning and slows engines** — `res > 1025` triggers the tiling warning → split the world into tiles/chunks and build LODs instead of raising resolution.
- **Export fails on paths or extensions** — heightmap and splat paths must be distinct real paths from the source heightmap; height accepts only `.png` or `.raw`, splat only `.png` → rename outputs; `//` paths are blend-relative.
- **Heightmap arrives vertically flipped or shifted in the target engine** — row 0 is the −Y (south) edge and some importers flip rows → verify with an asymmetric feature and two known elevations using `min_height + normalized × heightmap_z_scale_m`.
- **Exported splat looks brighter or gamma-shifted** — splat weights are 16-bit data, not color → import as linear/data; confirm R + G + B = 1 per texel; 16-bit PNG needs a data colorspace.
- **Splat edges differ from the Blender preview material** — the auto material adds up to 0.12 noise to the thresholds, the splat uses pure slope/height ramps → treat the splat as the engine truth or bake the material.
- **Heightmap source image disappears from the blend** — `--heightmap` loads the image only to sample it and removes it afterwards → keep the source image file at its own path; it is not packed.
- **Auto terrain material loses its rock/snow variation or turns flat grey after replacing the mesh** — `M_<name>` reads the point attributes `ENV_Slope` and `ENV_Height` → regenerate with `terrain.py` or recreate both attributes on the replacement mesh.
- **Scatter produces zero instances** — density too low, Poisson spacing too large, or slope/height/mask filters exclude everything (a `warning` is returned) → inspect `samples`, relax `--max-slope`/`--height-max`/`--min-distance`, and verify the mask is non-zero.
- **Scatter slope or height bands land in the wrong place** — filters read target object-space Z and Normal Z, so a rotated or scaled terrain breaks them → bake rotation/scale into the terrain mesh before scattering and keep prototypes local +Z up.
- **Scatter prototypes render at the world origin** — the source collection is excluded only in the active view layer by the run → do not re-link or replace that collection without excluding it again or re-running.
- **`scatter.run(..., realize=True, export_points=...)` raises** — points cannot be exported after instances are merged → export points first, then realize only on a delivery copy; realize returns only `tris_total`.
- **No points JSON file is written** — `--export-points` writes only when at least one instance exists → fix the zero-instance cause first; points are world-space meters, Z-up, WXYZ quaternions.
- **Scatter raises `belongs to another modifier`** — the `--name` already names a modifier with a different node group → use a distinct `--name` per layer (default `ENV_<collection>`).
- **`--mask` still scatters everywhere** — the mask feeds Density Factor (a multiplier), not a boolean cut → paint zero weights where nothing should grow and keep positive weights partial.
- **`kit_check --require-pass` succeeds but the kit still looks wrong** — warnings do not affect `pass`, including off-grid placement, off-grid seams, off-grid heights, missing prefix, missing UVs, and texel density > 25% off median → review every warning on a passing check.
- **`kit_check --fix` refuses or corrupts layout** — it only accepts independent static pieces (no parents/children, shape keys, animation, constraints, modifiers, library links) and copies shared mesh data → unparent/apply modifiers first or fix only free static pieces on a copy, then re-check.
- **Texel density is `None` or misreported** — the piece has no UVs, or `--texture` does not match the real texture resolution → add a UV map and pass the actual texture size; density is compared to the kit median at a 25% threshold.
- **Thin trims pass off-grid checks but gaps show in the snap render** — dimensions thinner than one grid cell are treated as trim thickness, not footprint → visually verify seams after snapping and rotating a copy 90°.
- **MCP edits are not saved after `run()`** — saving is separate and `--save` is CLI-only → call `bpy.ops.wm.save_as_mainfile(filepath=..., check_existing=False)` explicitly after MCP runs (see [core-workflow-guide.md](core-workflow-guide.md#runner-flags-and-exit-codes)).
