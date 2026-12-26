# Asset QA Reference Guide

Scope: inspect one coherent mesh asset with `qa_check.py` for geometry, transform, UV, weight, material, and missing-texture defects, render multi-angle review sheets with `review_shots.py`, and report accepted or rejected results grounded in measured evidence (Blender 5.3+).

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract, live scene inspection, and screenshots. Related guides: [export-optimization-guide.md](export-optimization-guide.md) for post-export `check_export` verification, [uv-texturing-guide.md](uv-texturing-guide.md) for UV repair, [materials-guide.md](materials-guide.md) for shader fixes, [rigging-guide.md](rigging-guide.md) for weight repair and `rig_check.py`, [texture-baking-guide.md](texture-baking-guide.md) for color-space and packaged maps, and [rendering-guide.md](rendering-guide.md) for evaluating final shading.

## Contents

- [Script Map](#script-map)
- [Scope One Asset Per Check](#scope-one-asset-per-check)
- [Run qa_check](#run-qa_check)
- [Profiles](#profiles)
- [What Each Check Measures](#what-each-check-measures)
- [Interpreting and Prioritizing Findings](#interpreting-and-prioritizing-findings)
- [Multi-Angle Review Shots](#multi-angle-review-shots)
- [Accepted and Rejected Reporting Format](#accepted-and-rejected-reporting-format)
- [Coverage and Limits](#coverage-and-limits)
- [Common Pitfalls](#common-pitfalls)

## Script Map

| Script | Purpose | Runner catalog |
|---|---|---|
| `../scripts/qa_check.py` | Profile-driven quality checks on one coherent asset | Yes (`--tool qa_check`) |
| `../scripts/review_shots.py` | Headless Workbench contact sheet of multi-angle views | Yes (`--tool review_shots`) |

**MCP pattern (inside `execute_blender_code`):** add the skill's scripts directory to `sys.path`, import the module, and assign the returned dict to `result` (top-level code must assign `result`, not `return`; see [core-workflow-guide.md](core-workflow-guide.md)).

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import qa_check
result = qa_check.run(objects=["Body", "Handle"], profile="game")
```

**Headless pattern:**

```bash
python ../scripts/run_in_blender.py --blend asset.blend --tool qa_check --require-pass -- --objects Body Handle --profile game
python ../scripts/run_in_blender.py --blend asset.blend --tool review_shots -- --objects Body Handle --mode material --res 512 --out //review/material.png
python ../scripts/run_in_blender.py --blend asset.blend --tool review_shots -- --objects Body Handle --mode wire --views front right three_quarter --out //review/wire.png
```

`run_in_blender.py --require-pass` exits 3 when the final check does not return `pass: true`.

## Scope One Asset Per Check

- Check one coherent asset at a time, including the parts whose contacts matter (a book and its cover can be checked together). Exclude unused high-poly sources, cages, cutters, and alternate LODs. A row of unrelated props produces meaningless separation, z-fighting, and contact reports.
- Pass exact mesh object names that exist in the **active view layer** (`--objects`). If omitted, the tool resolves selected meshes, else all visible mesh objects in the active view layer (hidden objects must be named explicitly). Armatures, empties, non-mesh objects, and objects in excluded collections or other scenes raise an error instead of being silently ignored.
- When asked only to audit, return findings without editing the asset. When repair is requested, apply fixes, save, and rerun the check on the **saved** result. For an exported or delivered file, also run `check_export.py` from [export-optimization-guide.md](export-optimization-guide.md).
- `qa_check` switches the active mode to Object mode and takes no `--save` flag. It does not modify geometry or materials.

## Run qa_check

`run(objects=None, profile="game", eps=0.001, tol=0.002, no_modifiers=False, max_tris=300000, uv=True)` → `{ok, pass, errors, warnings, skipped, ground_z, zfighting, floating, back_to_back, enclosed, objects}`.

| CLI flag / kwarg | Default | Meaning |
|---|---|---|
| `--objects A B` | selected meshes, else visible meshes in the active view layer | Exact mesh names in the active view layer, checked together as one asset |
| `--profile` | `game` | `game`, `render`, `print`, or `roblox` (see [Profiles](#profiles)) |
| `--eps` | `0.001` | Near-coplanar distance in scene units for z-fighting / contact detection |
| `--tol` | `0.002` | Contact and attachment tolerance in scene units for floating-part detection |
| `--no-modifiers` | off | Check source mesh geometry instead of evaluated geometry (UV, material, and weight diagnostics always use source data) |
| `--max-tris` | `300000` | Above this total triangle count, z-fighting and floating checks are skipped (`skipped` lists them and `pass` becomes false) |
| `--no-uv` (`uv=False`) | off | Skip UV statistics entirely |
| `--require-pass` | runner flag | Headless runner exits 3 unless `pass` is true; not a script option |

- `ok` reports execution; **`pass = not errors and not skipped`**. A completed but rejected or partially skipped review returns `ok: true, pass: false`.
- In the live MCP session, read `result["pass"]`, `errors`, `warnings`, and `skipped` directly. Headless, use `--require-pass` to make rejection machine-detectable.
- Per-object metrics live in `objects[name]`: `verts, faces, tris, ngons, boundary_edges, nonmanifold_edges, wire_edges, loose_verts, degenerate_faces, zero_length_edges, inconsistent_normals_edges, duplicate_verts, islands, inside_out_islands, scale, materials`, optional `unweighted_verts, verts_over_4_influences`, and UV metrics `uv_maps, uv_oob_pct, uv_zero_area_faces, uv_overlap_pct, uv_coverage_pct` (UV metrics are absent with `--no-uv`).

**Standard review sequence:**

1. Scope one coherent asset and set the destination profile; match `--eps` and `--tol` to the asset's physical scale.
2. Run `qa_check.py` (with `--require-pass` headless) and read `pass`, `errors`, `warnings`, `skipped`, and per-object metrics.
3. Render `review_shots.py` modes that match the suspected problems (`solid`, `random`, `wire`, `material`).
4. Inspect the sheet and individual views; cross-check warnings that may be intentional (enclosed eyes, mirrored UV overlap).
5. Report using the [accepted/rejected template](#accepted-and-rejected-reporting-format); if repair was requested, fix, save, and rerun on the saved result.

## Profiles

Each profile maps the same check to **E** (error), **W** (warning), or **—** (skipped). Choose the profile that matches the destination, not the most permissive one.

| Key | Finding | `game` | `render` | `print` | `roblox` |
|---|---|---|---|---|---|
| `zf` | Z-fighting: overlapping same-facing coplanar faces | E | E | E | E |
| `fl` | Floating / detached part not touching the asset | E | E | E | E |
| `inv` | Closed islands with inward-facing normals | E | W | E | E |
| `inc` | Edges with inconsistent face winding | E | W | E | E |
| `nm` | Non-manifold edges (> 2 faces) or wire edges (0 faces) | W | — | E | E |
| `bd` | Open boundary edges (not watertight) | — | — | E | E |
| `dg` | Degenerate faces / zero-length edges | E | W | E | E |
| `dup` | Duplicate vertices / loose vertices | W | W | E | W |
| `ng` | N-gons (> 4 vertices) | W | — | — | E |
| `sc` | Unapplied object scale | E | W | W | E |
| `uv` | No UV map / zero-area UV faces / (Roblox) UV sets and 0–1 range | E | W | — | E |
| `wt` | Unweighted verts or > 4 bone influences (skinned meshes only) | E | W | — | E |
| `mt` | Empty/missing material slots, missing texture files, wrong color space | E | E | — | E |

How to interpret the profiles:

- **`game`** — Engine asset review: evaluated topology and geometric contact, source UVs, deform weights, applied scale, and materials. Open boundaries are allowed (intentional sheets), non-manifold edges and n-gons are warnings, and duplicate verts are warnings.
- **`render`** — Visual-problem review: z-fighting, floating parts, and missing materials remain errors; normals, winding, degenerate geometry, scale, UVs, and weights are warnings; non-manifold edges and n-gons are not flagged. Tolerates topology an engine or printer cannot use.
- **`print`** — Printable solid: closed, consistently wound single shells with no boundary, non-manifold, wire, or degenerate geometry; n-gons allowed; UV/weight/material severity checks are skipped (UV metrics and the overlap >5% and material warnings may still appear), and unapplied scale is only a warning. Still check wall thickness, clearances, and slicer output separately.
- **`roblox`** — Roblox MeshPart rules: per-mesh triangle limit **20,000** (error), closed watertight topology, no n-gons, exactly one UV set with UVs inside 0–1, no zero-area UV faces, applied scale, materials/textures, and ≤ 4 influences. Avatar, accessory, and layered-clothing cage rules must be checked separately in Studio.

Rules that apply in **every** profile: a mesh with no faces is an error; negative scale (any axis product < 0) is always an error because it flips normals on export; the 20,000-triangle limit applies only to `roblox`. Always warnings: hidden back-to-back (opposite-facing) faces, fully enclosed detached parts (eyes/internals), estimated UV overlap above 5%, lowest point not on the ground plane (`|ground_z| > max(tol, 0.001)`), unused material slots, an image node with no image whose Color/Alpha outputs are linked, a Non-Color image driving Base Color, and the skipped-checks notice when `--max-tris` is exceeded.

## What Each Check Measures

**Z-fighting and contact (`zf`, `back_to_back`)** — World-space evaluated triangles are tested for parallel faces whose areas overlap within `--eps`. Same-facing pairs (`n1·n2 > 0.999`) are z-fighting; opposite-facing pairs are reported as `back_to_back` hidden faces. Pairs sharing a vertex are ignored as adjacent. `zfighting` and `back_to_back` aggregate up to 20 entries as `{where: "ObjA<->ObjB" or "Obj", tri_pairs}`.

**Floating and enclosed (`fl`, `enclosed`)** — Connected mesh islands are found per object. When an asset has more than one island, the largest is treated as the body; every other island must touch another island within `--tol` (sampled vertices plus BVH overlap). A non-touching island is ray-tested for containment: enclosed inside another closed island (`enclosed`, warning) or floating (`floating`, error). Entries are `{object, island_verts, center}`.

**Normals (`inv`, `inc`)** — `inside_out_islands` counts closed islands with negative signed volume (computed about an island-local reference point for numerical stability). `inconsistent_normals_edges` counts directed edge traversals repeated in the same direction (inconsistent winding). Negative object scale is always an error independently of profile.

**Topology (`nm`, `bd`, `dg`, `dup`, `ng`)** — Faces/verts/tris, n-gons (> 4 verts), `boundary_edges` (1 face), `nonmanifold_edges` (> 2 faces), `wire_edges` (0 faces), `loose_verts`, `degenerate_faces` (area < 1e-10), `zero_length_edges` (< 1e-7), `duplicate_verts` (vertices with another vertex within KD-tree radius 1e-5, count halved), and island count. Geometry is the evaluated mesh unless `--no-modifiers`.

**Transforms (`sc`)** — Any mesh scale axis differing from 1 by more than 1e-4 is flagged. Negative scale is always an error. Rotation, location, pivot, and origin placement are not checked here; verify pivots against the target convention (for exported assets use `check_export --center` in [export-optimization-guide.md](export-optimization-guide.md)).

**UVs (`uv`)** — Computed from source mesh data: the active UV layer is sampled per face loop, and `uv_maps` counts all UV layers. Reports `uv_maps`, `uv_oob_pct` (corners outside 0–1 with 1e-4 slack), `uv_zero_area_faces` (near-zero UV polygon area, shoelace < 1e-12), `uv_overlap_pct`, and `uv_coverage_pct` from a fixed 128×128 raster (faces sampled on huge meshes). `uv_maps == 0` and zero-area faces use the profile `uv` severity; out-of-0–1 and multiple UV sets are flagged only for `roblox`; overlap above 5% is always a warning. It does not check seams, padding, distortion, texel density, or certify a shared atlas — use [uv-texturing-guide.md](uv-texturing-guide.md).

**Weights (`wt`)** — Only for meshes with an Armature modifier pointing at an object, with `use_vertex_groups` enabled and `use_bone_envelopes` disabled. Counts vertices with no deform-bone group weight above 1e-4 (`unweighted_verts`) and vertices with more than 4 deform influences (`verts_over_4_influences`). It does not check normalization, left/right symmetry, weights on the root bone, or non-deform groups — use `rig_check.py --armature RIG --meshes Body --profile game|roblox|unity|unreal` ([rigging-guide.md](rigging-guide.md)).

**Materials and textures (`mt`)** — Errors/warnings per profile: faces assigned to an empty or missing material slot; missing external image file (packed images pass); linked image node with no image; image feeding a data input while not `Non-Color`; data nodes `NORMAL_MAP`, `BUMP`, `DISPLACEMENT`, `VECTOR_DISPLACEMENT` and Principled inputs `Roughness, Metallic, Normal, Alpha, Specular IOR Level, Coat Weight, Coat Roughness, Transmission Weight, Subsurface Weight, Anisotropic, Sheen Weight, IOR` are traced through up to 4 nodes; a `Non-Color` image driving Base Color is a warning. Unused material slots warn about extra draw calls. The check does not judge shader look or verify which image is wired to which channel beyond these lineage checks.

## Interpreting and Prioritizing Findings

| Finding | What to check before editing |
|---|---|
| `zfighting` | Locate same-facing overlapping planes (`where` and `tri_pairs`). Remove duplicates, change panel construction, or give decals deliberate clearance. |
| `back_to_back` | Opposite faces can be a valid contact. Delete only hidden surfaces whose removal will not open a required closed shell. |
| `floating` or `enclosed` | Check intended attachment, origin, parent, and gap at the reported `center` from several angles. Separate eyes, buttons, or internal parts can be valid. |
| `inside_out_islands` or `inconsistent_normals_edges` | Inspect winding, face orientation, and internal walls. Fix the affected region, then recheck shading and tangents. |
| Boundary, non-manifold, or wire edges | Distinguish an intentional open sheet from a hole or duplicate interior face. Inspect caps before filling. |
| Duplicate verts, loose geometry, or zero-area faces | Find the smallest intentional gap before choosing a merge distance. Preserve authored seams, split normals, and shape keys. |
| Unapplied or negative scale | Check parent and armature transforms before baking scale into mesh data. Mirrored/negative transforms change winding downstream. |
| Zero-area, out-of-range, or overlapping UVs | Check the active layer and whether the UV set is unique, tiled, mirrored, or a lightmap. See [uv-texturing-guide.md](uv-texturing-guide.md). |
| Empty material slot, missing image, or wrong color space | Check face assignments, packed images, and library-relative paths. Scalar/normal maps must be Non-Color; Base Color must be color data. |
| Unweighted verts or > 4 influences | Inspect deform groups and the Armature modifier with `rig_check.py`; confirm weights in extreme poses. |

Report concrete defects by object with measured counts or sizes, supported exceptions, and residual uncertainty. If repair was requested, rerun on the **saved** result. If only an audit was requested, make no edits.

## Multi-Angle Review Shots

`review_shots.py` renders a Workbench contact sheet of named view directions and writes one PNG per view plus the tiled sheet. `run(objects=None, out="", views=None, mode="solid", res=512)` → `{ok, sheet, views, layout, order}`.

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import review_shots
result = review_shots.run(objects=["Body", "Handle"], mode="material", res=512,
                          out=r"D:\renders\review\material.png")
```

| Option | Default | Notes |
|---|---|---|
| `--objects A B` | selected geometry, else matching visible geometry in the active view layer | Exact names in the active view layer; accepts MESH, CURVE, FONT, SURFACE, CURVES, VOLUME |
| `--out PATH` | `<blend dir or tempdir>/review_sheet.png` | Must end in `.png`; missing parent directories are created; per-view files are `<stem>_<view>.png` and listed in `views`. `//` resolves against the saved `.blend`; pass an absolute path for an unsaved scene |
| `--views ...` | `front right top three_quarter` | Named views: `front`, `back`, `right`, `left`, `top`, `bottom`, `three_quarter` |
| `--mode` | `solid` | `solid`, `random`, `wire`, or `material` |
| `--res` | `512` | Integer ≥ 4 pixels per view; sheet layout uses up to 3 columns (`layout` reports `colsxrows`) |

| Mode | What it renders | Use for |
|---|---|---|
| `solid` | Uniform material color, studio light, cavity, object outline | Silhouette and overall form |
| `random` | Random color per object with outline | Spotting detached parts and part boundaries |
| `wire` | Black wireframe overlay (Wireframe modifier copies, thickness ≈ 0.6% of the view radius, world-scale compensated, `use_even_offset=False`) over gray solid | Topology inspection; requires at least one mesh |
| `material` | Material viewport colors; switches to `TEXTURE` colors with `FLAT` light when any material has an image texture | Checking texture placement and image slots |

- It temporarily switches the scene to `BLENDER_WORKBENCH`, hides all other scene objects from render, adds a temporary 50 mm camera and (in wire mode) temporary wire copies, then restores engine, resolution, camera, shading settings, hidden flags, object colors, and image settings and removes temporary objects. `bpy.ops.render.render(write_still=True)` writes each view; a failed render raises.
- Prefer live viewport screenshots when the GUI is available: `get_screenshot_of_area_as_image({ area_ui_type: "VIEW_3D" })` or `get_screenshot_of_window_as_image({})` from the official Lab MCP (images may be downscaled and the awaited value may be null; judge the attached image, see [setup-guide.md](setup-guide.md)). Screenshots require an interactive GUI; `review_shots` works headless.
- Workbench previews do not evaluate full shaders. Confirm final materials, lighting, and color management in a real render ([rendering-guide.md](rendering-guide.md)).
- Inspect returned `sheet` and individual `views`; use `random` for part boundaries, `wire` for topology, `solid` for silhouette, `material` for image placement. In `material` mode with mixed textured/untextured materials, untextured parts show their viewport color — check material slots and missing textures too. Wire previews limit thickness at acute corners and under parent scaling; inspect thin parts with uneven scale in a close-up.

## Accepted and Rejected Reporting Format

Use a consistent report so partial checks are never mistaken for full acceptance:

```text
Verdict: ACCEPTED | ACCEPTED WITH EXCEPTIONS | REJECTED | PARTIAL (checks skipped)
Asset: <blend path> — objects checked: Body, Handle
Checks run: qa_check --profile game --eps 0.001 --tol 0.002 (evaluated meshes)
Errors (N): <object — finding — measured count/size>
Warnings (N): <object — finding — disposition>
Skipped: none | <checks> (reason / triangle count vs --max-tris)
Visual review: <sheet path> — views [..], modes [..], what was inspected
Not covered / uncertainty: <e.g. UV seams, channel wiring, workbench look>
Next action: <specific repair and rerun command> | None
```

- **ACCEPTED** requires `pass: true`, `errors` empty, `skipped` empty, every warning reviewed and either fixed or documented as an intentional exception (for example enclosed eyes, mirrored UV overlap, or a pivot intentionally off the ground), and a visual review at the intended viewing context. For `print` also confirm wall thickness, clearances, and slicer output; for `roblox` confirm avatar/accessory rules in Studio; for an exported delivery also pass `check_export`.
- **ACCEPTED WITH EXCEPTIONS** names each accepted warning with its justification and residual uncertainty (for example coarse UV overlap estimate or sampled proximity tests). **REJECTED** lists concrete defects by object with measured values and the exact rerun command after repair. **PARTIAL** is required whenever `skipped` is non-empty (`pass` is false), `--no-uv` was used, or the visual review could not be completed — never claim full coverage from a partial check.
- When only Blender checks were performed, say so; engine import, final shader look, and slicer behavior remain destination-side checks until actually run.

## Coverage and Limits

- Geometry checks (z-fighting, floating, normals, topology, scale) use **evaluated** meshes unless `--no-modifiers` is set; UV, material, and vertex-group diagnostics use source data. Check both when modifiers change topology or generate geometry.
- UV overlap is a coarse per-mesh 128×128 raster estimate and cannot certify a shared atlas or exact nesting. Proximity tests sample vertices and BVH island overlap, so inspect near-tangent details manually.
- `--eps` and `--tol` are in scene units; the defaults (0.001 m and 0.002 m) assume meter-scale assets. Match them to the asset's physical scale.
- Above `--max-tris` (300,000 by default) the z-fighting and floating checks are skipped, `skipped` lists them, and `pass` is false. Inspect parts individually or raise the threshold deliberately with enough memory.
- Weight checks only run for Armature-modifier meshes using vertex groups (not envelopes); material checks validate slot assignment, file existence, and color-space lineage, not shader appearance.
- `review_shots` previews use Workbench shading, not the final render engine. `qa_check` does not validate print wall thickness/clearances, Roblox Studio avatar/accessory/cage rules, or engine-side collision.

## Common Pitfalls

- **Floating or z-fighting report is full of unrelated hits** — several unrelated props or the whole scene were passed in one call, so islands and contacts are tested against each other → check one coherent asset at a time (include parts whose contacts matter; exclude high-poly sources, cages, cutters, and alternate LODs).
- **`qa_check` raises "expected meshes in the active view layer"** — a name is misspelled, refers to an armature/empty/non-mesh, or the object lives in an excluded collection or another scene → pass exact mesh names from the active view layer, and enable the collection in the view layer.
- **Review "passes" in code (`ok: true`) but should be rejected, or `--require-pass` exits 3** — `ok` only means execution completed; `pass` requires no errors and no skipped checks → read `pass`, `errors`, `warnings`, and `skipped` before accepting; use `--require-pass` headless to fail the run.
- **Large asset reports `pass: false` with `skipped: ["zfighting", "floating"]`** — triangle count exceeds `--max-tris` (default 300,000) → split the asset or deliberately raise `--max-tris` with enough memory; state partial coverage rather than claiming full QA.
- **Tiny or huge assets get spurious contact/z-fight results** — `--eps` and `--tol` default to 0.001 and 0.002 in scene units and do not scale with the asset → set them to physical tolerances for the asset (e.g. larger contact tolerance for architecture, smaller for jewelry) and document the values used.
- **Valid separate parts are flagged as floating or enclosed** — eyes, buttons, and internal parts are separate islands that only need to touch within tolerance; a gap larger than `--tol` becomes "floating", an interior island becomes an "enclosed" warning → inspect the reported `center` and part from multiple angles, tighten the design gap or `--tol`, and document intentional exceptions.
- **Back-to-back opposite faces flagged as hidden geometry** — overlapping opposite faces can be valid contact geometry → delete only hidden surfaces whose removal will not open a required closed shell; use the warning count to decide.
- **Coplanar decals, panels, or duplicate shells trigger z-fighting** — same-facing faces overlap within `--eps` → remove duplicates or offset the decal/panel by a deliberate clearance larger than `--eps`; don't just shrink `--eps` to hide a real defect.
- **Inside-out islands or inconsistent winding, or negative scale slips through** — face orientation errors or mirrored transforms → fix the affected region and recalculate face orientation, bake positive scale into mesh data; negative scale is always an error in every profile.
- **Open boundaries or non-manifold edges are missed in `game`/`render`** — `game` ignores open boundary edges entirely and only warns on non-manifold edges; `render` ignores both boundary and non-manifold edges → pick the profile matching the destination (`print`/`roblox` require closed topology); distinguish intentional open sheets from holes before filling caps.
- **Merging or cleanup destroys authored detail** — duplicate-vertex warnings tempt aggressive merging across seams, split normals, or shape keys; `make_lods --cleanup` refuses shape-key meshes for this reason → find the smallest intentional gap before choosing a merge distance and preserve seams/morphs.
- **UV defects are over- or under-reported** — `uv_oob_pct` only errors in `roblox`; UV overlap above 5% is always a warning from a coarse raster that cannot certify a shared atlas, and mirrored/stacked overlaps are intentional only when no bake/unique-atlas workflow is planned → inspect seams/placement in [uv-texturing-guide.md](uv-texturing-guide.md) and use `check_export --require uv01` for single-tile deliveries.
- **Material warnings appear: missing texture, unused or empty slots, wrong color space** — faces point at empty/missing slots, image file paths do not resolve (pack them or fix relative/library paths), or data maps are sRGB / Base Color is Non-Color → assign real materials, pack or fix paths, set data maps to Non-Color and color maps to sRGB; unused slots add draw calls.
- **Weight defects are missed entirely** — `qa_check` only checks vertex-group skinning through an Armature modifier; envelope binding, missing armatures, normalization, symmetry, and root-bone weights are not covered → run `rig_check.py --armature RIG --profile ...` and pose-test joints ([rigging-guide.md](rigging-guide.md)).
- **`render` profile misses topology problems or `print` misses UV/weights/materials** — profile severities intentionally skip those checks → do not treat a `render` pass as printable/engine-ready; run the destination profile or the dedicated checks (slicer/wall thickness for print, Studio for Roblox).
- **Roblox review passes in Blender but Studio rejects the asset** — `qa_check --profile roblox` enforces per-mesh 20k tris, closed topology, one UV set in 0–1, no n-gons, and ≤ 4 influences, but not avatar/accessory/cage assembly rules → validate the assembled asset in Studio and use template cages for layered clothing.
- **`review_shots` shows wrong colors in `material` mode or "all good" workbench previews** — mixed textured/untextured materials fall back to viewport color for untextured parts, and Workbench does not evaluate full shaders → check material slots/textures and judge final materials and lighting in a real render.
- **`review_shots` raises on output, resolution, selection, or mode** — `--out` does not end in `.png`, `--res` is below 4, no geometry resolved in the active view layer, or `wire` mode was requested for non-mesh geometry → pass a `.png` path, integer `res >= 4`, mesh objects in the active view layer, and at least one mesh for `wire`. Wire thickness is bounded against parent scale, but inspect thin/uneven-scaled parts close-up.
- **Report claims full coverage while warnings or skips remain** — "no errors" alone is not acceptance → use the accepted/rejected template, list skipped checks, accepted exceptions, and residual uncertainty, and state which visual/engine checks were not performed.
