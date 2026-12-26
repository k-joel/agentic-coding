# Texture Baking Reference Guide

Scope: bake high-to-low projection maps and flatten procedural materials into image textures with Cycles in Blender 5.3+, then hand the maps to a material.

Pairs with [uv-texturing-guide.md](uv-texturing-guide.md) for UVs, margins, and texel density before baking, [materials-guide.md](materials-guide.md) for wiring baked maps and PBR values, [sculpting-retopology-guide.md](sculpting-retopology-guide.md) for high/low sources and Multires, [asset-qa-guide.md](asset-qa-guide.md) for topology and coverage checks, and [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract.

## Contents

- [Scripts](#scripts)
- [Decide What to Bake](#decide-what-to-bake)
- [Check the Pair Before Baking](#check-the-pair-before-baking)
- [Run bake_maps](#run-bake_maps)
- [Map Outputs and Signal Checks](#map-outputs-and-signal-checks)
- [Color Space, Cycles, and Engine Notes](#color-space-cycles-and-engine-notes)
- [Diagnose Bake Artifacts](#diagnose-bake-artifacts)
- [Multires and Cage Bake Export](#multires-and-cage-bake-export)
- [Hand Off to Materials](#hand-off-to-materials)
- [Common Pitfalls](#common-pitfalls)

## Scripts

`../scripts/bake_maps.py` is a runner tool: call it from MCP by adding `<skill-dir>/scripts` to `sys.path`, importing `bake_maps`, and calling `bake_maps.run(**kwargs)`; run it headless through `run_in_blender.py` (resolves Blender 5.3+, prints only the JSON result, adds `"saved"` with `--save`). `../scripts/analysis/multires_bake_export.py` is an inside-Blender helper that is not in the runner catalog and has no `run()` — load it with `runpy` inside `execute_blender_code` and call `bake_export_cage`.

| Script | Kind | Invoke | Returns |
|---|---|---|---|
| `../scripts/bake_maps.py` | runner tool | MCP: `import bake_maps; bake_maps.run(low="SM_Crate", high=["Crate_high"], maps=["normal", "ao"])` · headless: `python ../scripts/run_in_blender.py --blend matched.blend --tool bake_maps -- --low SM_Crate --high Crate_high --maps normal ao --save baked.blend` | `ok`, `device`, `extrusion`, `res`, `maps`, `ao_ignored_objects`, `orm_defaults`, `warnings` |
| `../scripts/analysis/multires_bake_export.py` | inside-Blender helper | run inside Blender: `runpy.run_path(r"<skill-dir>/scripts/analysis/multires_bake_export.py")`, then call its `bake_export_cage(obj, normal_png, cage_fbx, export_fbx=None)` | `object`, `bake_level`, `export_level`, `sculpt_levels`, `normal_path`, `fbx_path` |

Append `-- --help` to `bake_maps` for the full JSON option schema.

## Decide What to Bake

Decide which surface carries the information and which UV layout receives it:

| Goal | Setup | Notes |
|---|---|---|
| Transfer sculpt detail to the game/realtime mesh | High→low: pass low as `--low`, one or more sources as `--high` | Bakes geometry relief (normal, AO, thickness, curvature, position), source-material maps, and IDs |
| Flatten a procedural/layered material | Self-bake: `--low` only, omit `--high` | Bakes the target's own materials into textures; curvature is derived from the baked normal map |
| Lightmap / second UV set | Unwrap with `uv_pack --lightmap`, pass `--uv-layer UVMap_Lightmap` | Target the intended UV layer; never bake a lightmap onto overlapping UVs |

For a layered procedural material, isolate a small representative area and test the signals before committing a full-resolution set.

### Lightmap bake

1. Unwrap and pack the low mesh with a second, non-overlapping UV set: `uv_pack.run(objects=[...], method="smart", lightmap=True)` adds `UVMap_Lightmap` and restores the first UV map as active ([uv-texturing-guide.md](uv-texturing-guide.md)).
2. Bake with `--uv-layer UVMap_Lightmap`, choosing the pass you need: `combined` (final lighting, `sRGB`, includes shadows/indirect — depends on the scene lighting you bake with), `ao`, `emit`, or `roughness`/`metallic` data maps (`Non-Color`).
3. Keep the lightmap on its own UV layer and image files; never reuse tiling texture UVs with overlapping islands for a lightmap. Store the lightmap as a separate channel or multiply/helper input — never emission.

| Map | Source in `bake_maps.py` | Output suffix | Colour space / notes |
|---|---|---|---|
| `normal` | Cycles `NORMAL`, tangent space | `_N` | `Non-Color`; +Y (OpenGL) by default, `--directx` writes −Y |
| `ao` | Cycles `AO` | `_AO` | `Non-Color` scalar; only the bake set occludes |
| `thickness` | Inside-facing Ambient Occlusion node routed through Emission | `_TH` | `Non-Color`; inward occlusion with distance = 10% of low diagonal |
| `curvature` | High mesh Pointiness via Emission, or divergence of the baked normal | `_CURV` | `Non-Color`; with `--high` uses Pointiness; flat high falls back with a warning |
| `basecolor` | Principled `Base Color` (link or value) routed through Emission | `_BC` | `sRGB` colour |
| `metallic` | Principled `Metallic` routed through Emission | `_M` | `Non-Color` scalar |
| `opacity` | Principled `Alpha` routed through Emission | `_A` | `Non-Color` scalar |
| `roughness` | Cycles `ROUGHNESS` | `_R` | `Non-Color` scalar |
| `id` | Flat colour per source material (`md5` of material name) routed through Emission | `_ID` | `sRGB` colour |
| `emit` | Cycles `EMIT` | `_E` | `sRGB`; native pass |
| `combined` | Cycles `COMBINED` | `_C` | `sRGB`; includes lighting |
| `position` | Cycles `POSITION` | `_POS.exr` | Float EXR, `Non-Color`; signed and high-range coordinates |
| `orm` | Opt-in `--pack-orm` pack of AO/Roughness/Metallic from this run | `_ORM` | `Non-Color`; R=AO, G=Roughness, B=Metallic |

- Default `maps` when omitted: `["normal", "ao"]` with `--high`; `["basecolor", "roughness", "metallic", "normal"]` without `--high`.
- Material-derived maps (`basecolor`, `metallic`, `opacity`) read the source objects' materials — the `--high` meshes when given, otherwise the low mesh — through the Principled BSDF. `id` and `thickness` are also per material of those source objects.
- `normal` and `ao` are the diagnostic defaults for a high→low pair; add `curvature` and `id` when the material pipeline wants wear masks or per-part selection masks.

## Check the Pair Before Baking

- Identify the actual low mesh, the matching high objects, and the active UV layer. Check normals, scale, and UV coverage separately on each side with `qa_check` and [asset-qa-guide.md](asset-qa-guide.md). Overlapping high and low surfaces are expected during projection.
- Keep the low mesh's UVs unique for a unique bake. Isolate mirrored or stacked copies. Split UVs at intentional hard tangent breaks and use the same triangulation and tangent basis at export ([uv-texturing-guide.md](uv-texturing-guide.md), [export-optimization-guide.md](export-optimization-guide.md)).
- Compare high/low separation in the same coordinate system. Default extrusion is 2% of the low mesh's bounding-box diagonal; the maximum ray distance is twice the extrusion. Pick the smallest distance that covers the required relief without sampling neighbouring parts.
- A custom `--cage` object must have matching low topology with locally adjusted positions. For close assemblies bake one matching pair at a time, or offset each high/low pair together in a construction copy.
- Naming and separation: `Crate_high` / `Crate_low`, one pair per exploded part. Explode overlapping parts or bake separately so one part's AO/normal does not project onto another ([sculpting-retopology-guide.md](sculpting-retopology-guide.md#prepare-the-high-poly-bake-source)).
- Apply symmetry and scale to the pair; keep the high in its own collection, excluded from export.
- The script temporarily reveals named targets that are hidden or render-disabled, but objects in an excluded collection or another scene are not in the active view layer and cannot be selected — the run raises `one or more bake targets cannot be selected in this view layer`. Keep the bake set in the active view layer.

## Run bake_maps

Workflow:

1. Unwrap, pack, and measure the low mesh ([uv-texturing-guide.md](uv-texturing-guide.md)); keep UVs unique for a unique bake.
2. Check the high/low pair and naming ([Check the Pair Before Baking](#check-the-pair-before-baking)).
3. Run a cheap diagnostic bake (512 px, 8 samples, 4 px margin) on a copy and inspect the images.
4. Fix projection, silhouette, extrusion, or cage issues before committing to delivery resolution.
5. Run the delivery-resolution bake, inspect every output, then wire the maps onto the delivery material ([Hand Off to Materials](#hand-off-to-materials)).

Pick the final `--res` from the target texel density ([uv-texturing-guide.md](uv-texturing-guide.md#texel-density-with-texel_density)): for example 2048 px at 512 px/m covers about a 4 m span of surface at that density. `--res` is both the image resolution and the effective bake density.

Diagnostic high→low bake (fast, small, 8 samples):

```powershell
python ../scripts/run_in_blender.py --blend matched.blend --tool bake_maps -- --low SM_Crate --high Crate_high Bolts --maps normal ao curvature --res 512 --samples 8 --margin-px 4 --out //test_maps
```

Self-bake with ORM packing at delivery resolution:

```powershell
python ../scripts/run_in_blender.py --blend textured.blend --tool bake_maps -- --low SM_Crate --maps basecolor normal ao roughness metallic opacity --res 2048 --margin-px 16 --pack-orm --out //textures
```

Same call from MCP:

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import bake_maps
result = bake_maps.run(
    low="SM_Crate", high=["Crate_high", "Bolts"], maps=["normal", "ao", "curvature"],
    res=512, samples=8, margin_px=4, out="//test_maps",
)
# {"ok": true, "device": "OPTIX", "extrusion": <2% of low diagonal>, "res": 512,
#  "maps": {"normal": "...T_Crate_N.png", "ao": "...T_Crate_AO.png", "curvature": "...T_Crate_CURV.png"},
#  "ao_ignored_objects": [...]}
```

Read `device`, `extrusion`, `maps`, `warnings`, and `ao_ignored_objects` (plus `orm_defaults` when packing). The returned `maps` paths are relative to the `.blend` once the file is saved, absolute otherwise.

Smoke-tested shape on Blender 5.3.0 (headless, 64 px, 1 sample, 2 px margin, cube pair): `ok: true`, `device: "OPTIX"`, `extrusion` about 0.07 m (2% of the 2 m cube diagonal), three `T_<name>_*.png` files written, and unrelated scene meshes listed in `ao_ignored_objects`.

| Option | Default | Meaning |
|---|---|---|
| `--low` | required | Low/target mesh name; must carry a UV map and a polygon mesh |
| `--high` | none | High/source mesh names; omit for self-bake; must be distinct from `--low` |
| `--maps` | `normal ao` (with high) / `basecolor roughness metallic normal` (self-bake) | Maps to bake, in the order processed |
| `--res` | `2048` | Square image resolution in pixels (≥ 1) |
| `--samples` | `64` | Cycles samples; denoising is disabled during the bake (≥ 1) |
| `--margin-px` | `16` | Edge dilation margin in pixels (`margin_type="EXTEND"`, ≥ 0) |
| `--extrusion` | 2% of low diagonal | Cage extrusion; max ray distance is 2 × extrusion with `--high` |
| `--cage` | none | Custom cage object name; needs matching low topology |
| `--directx` | off | Write −Y in the normal green channel (`POS_X`, `NEG_Y`, `POS_Z`) instead of +Y |
| `--out` | `//textures` | Output directory; created if missing; `//` is relative to the saved `.blend` |
| `--name` | low name minus `SM_` | Output base name: `T_<name>_<suffix>.png` (position `_POS.exr`) |
| `--pack-orm` | off | Also write `T_<name>_ORM.png`: R=AO, G=Roughness, B=Metallic from maps baked in this run |
| `--uv-layer` | active UV layer | UV layer used for the bake (for example `UVMap_Lightmap`); the previous active layer is restored |
| `--device` | `GPU` | Preferred Cycles backend (OPTIX, CUDA, HIP, METAL, ONEAPI); falls back to `CPU`; reported in `device` |
| `--save` | none | CLI only: save the `.blend` after a successful run |

What the script handles so you do not have to:

- Saves and restores engine, Cycles samples/denoise, bake settings, the low's active UV index, selection, visibility flags, and Cycles device preferences.
- Switches the engine to `CYCLES`, sets `use_selected_to_active` when `--high` is given, `cage_extrusion`, `max_ray_distance`, tangent normal space, `target="IMAGE_TEXTURES"`, and `use_clear=True`.
- Selects the high meshes plus the low mesh as active. Before each map it adds an Image Texture node labelled `BAKE_TARGET` to every low material slot (creating a material where a slot is empty or missing), marks it active, and removes the node afterwards. Other temporary shader overrides are removed after each map.
- `maps` with **no** `--high` default to flattening the low's own materials; with `--high` they default to geometry passes.
- Errors: missing/empty low, missing UV layer, non-mesh or identical high/low, out-of-range `res`/`samples`/`margin-px`, or unselectable targets raise with the cause; from MCP `execute_blender_code` this returns `status: "error"` with the traceback.
- It does not unwrap or pack UVs, decimate the high mesh, wire maps into delivery materials, tile UDIM sets (one square image per map), separate output directories per variant (all files go into `--out` and same-named files overwrite), or save the `.blend`.

### AO and thickness isolation

During `ao` and `thickness`, every other occluder-type object in the scene (mesh, curve, surface, font, metaball, curves, point cloud, volume) is hidden from render for that pass, and with `--high` the low mesh is hidden from rays so it cannot cast shadows/AO onto the high. Objects that were already hidden from render stay hidden. Previously visible objects hidden by this isolation are listed in `ao_ignored_objects` — review the list if an expected occluder is missing from the AO.

### Curvature and fallback

- With `--high`, curvature is baked as an Emission pass of the high mesh's Cycles Pointiness: flat is `0.5`, convex `> 0.5`, concave `< 0.5`, centred and boosted ×4. If the covered pixels' standard deviation is below `0.01`, the high mesh is too coarse for Pointiness: the script removes that image, adds a warning, adds `normal` to the bake list if missing, and derives curvature from the normal map instead.
- Without `--high`, curvature is always derived from the baked tangent-normal field's divergence. Seam lines can appear because geometric edges are not in a normal map.

### ORM packing

`--pack-orm` packs only maps produced **in this run**: AO → red, roughness → green, metallic → blue. Missing channels use defaults AO `1.0`, roughness `0.5`, metallic `0.0`, listed in `orm_defaults` in the result. When high-poly AO and low-poly roughness come from separate runs, combine the corresponding images explicitly (for example a compositor or image tool) instead of expecting one run's pack to include the other.

## Map Outputs and Signal Checks

| Map | Interpretation and failure checks |
|---|---|
| `normal` | Tangent-space `Non-Color`, +Y by default; `--directx` writes −Y. If dents look raised, inspect the green convention before changing geometry. |
| `ao`, `thickness` | Scalar data. Thickness approximates inward occlusion. Inspect cavities for unintended blocking or rays reaching another shell. |
| `curvature` | Dense high geometry uses Cycles Pointiness. A flat signal falls back to divergence of tangent normals. Check the warning and UV seam artifacts. |
| `basecolor`, `metallic`, `opacity` | Principled input values or links routed through emission. Check the selected BSDF in mixed shaders. Opacity is written as `_A`. |
| `id` | Flat colour per source material. Check palette boundaries without display grading. |
| `roughness`, `emit`, `combined` | Native passes. `combined` includes lighting. Use `--uv-layer UVMap_Lightmap` for an intended second UV set. |
| `position` | Floating-point EXR retains signed and high-range coordinates. Verify representative pixels against the geometry. |
| `orm` | R=AO, G=Roughness, B=Metallic; only the maps from this run. Check `orm_defaults` for substituted channels. |

A non-empty file can still be a blank bake: open the written PNGs/EXR and inspect flat areas and edges as well as the curvature and AO gradients.

## Color Space, Cycles, and Engine Notes

- **Cycles only.** Baking is a Cycles feature; EEVEE (`BLENDER_EEVEE`) has no bake pass. `bake_maps.py` switches `scene.render.engine` to `CYCLES` for the run and restores the previous engine afterwards, so a delivery scene configured for EEVEE work is fine. Do not call `bpy.ops.object.bake` or `bake_image` directly while the engine is EEVEE.
- **Set enum properties directly.** In Blender 5.3 dynamic enum introspection (`bl_rna.properties[...].enum_items`) can under-report valid values (for example render engine or view transform). Assign values in `try/except TypeError` and do not build version branches from introspected enums.
- **Output colour spaces.** The script creates colour maps (`basecolor`, `emit`, `combined`, `id`) as `sRGB` and data maps (`normal`, `ao`, `roughness`, `metallic`, `opacity`, `thickness`, `curvature`, `position`, `orm`) as `Non-Color`. When you load a baked data map in a material, keep it `Non-Color`; keep basecolor images `sRGB` ([materials-guide.md](materials-guide.md)).
- **Input colour spaces.** Any normal, roughness, metallic, AO, bump, or displacement image feeding a bake source must already be `Non-Color`. A normal map left in sRGB bakes inverted or flattened detail.
- **Device.** `--device GPU` probes OPTIX, CUDA, HIP, METAL, and ONEAPI and uses the first backend with an active device that meets driver requirements; otherwise it falls back to `CPU`. Read the reported `device` (a verified Blender 5.3.0 test bake returned `OPTIX`; on a machine without an eligible GPU it reports `CPU`). Original device preferences are restored afterwards.
- **Normal convention and tangent basis.** Default is OpenGL +Y; pass `--directx` for engines that expect DirectX −Y. Keep the same triangulation and UV splits between bake and export so the tangent basis matches.
- **Result paths.** `maps` values are made `.blend`-relative only when the file has been saved; otherwise they are absolute. `bake_maps.py` never saves the `.blend` itself — pass `--save` on the CLI when a scene change should persist.

## Diagnose Bake Artifacts

| Evidence | Likely intervention |
|---|---|
| Black holes or missing edges | Verify winding, ray reach, selected sources, and cage coverage. |
| Slanted fasteners or wavy cylindrical detail | Refine the low silhouette and local projection direction; split the bake when nearby surfaces compete. |
| Clean bake with seams only at distance | Compare mip padding and bake dilation at final resolution; inspect tangent splits and triangle diagonals after re-import. |
| Uniform data or unexpected tint | Verify the correct shader socket, source materials, and `Non-Color` treatment; check actual channel ranges before increasing samples. |
| Curvature flat or thin lines along seams | High mesh too coarse for Pointiness (fallback warning) or normal-derived curvature → raise high density/subdivide, or bake with `--high` so Pointiness is used. |
| AO darkens from props or ground | Isolation list unexpected → read `ao_ignored_objects`; objects hidden from render already were not listed, and the bake set must be selectable in the active view layer. |

Compare the baked low mesh under a rotating area light and at final viewing distance. Record which maps survived export and any projection errors left to fix.

## Multires and Cage Bake Export

A live Multires modifier may export every evaluated subdivided face or omit sculpt geometry, depending on exporter settings. For a low-poly asset, bake the detailed surface to a normal map and export level 0. A 30-face cage at Multires level 8 is roughly 2 million faces.

`../scripts/analysis/multires_bake_export.py` provides `bake_export_cage(obj, normal_path, fbx_path, export_fbx=None)`:

**Preconditions** (the helper validates and raises with the reason otherwise):

- `obj` is a mesh with UVs, in the active view layer, not hidden, and not `hide_select`.
- Exactly one `MULTIRES` modifier, enabled, **last** in the stack, with sculpt levels (`total_levels > 0`).
- A single used material (one material index across all faces); its active node is an Image Texture holding the bake image; the image's colour space is `Non-Color`.
- A Principled BSDF whose `Normal` input is unlinked; the material and image are single-user (`users == 1`).
- Absolute `.png` and `.fbx` output paths; parent directories already exist; neither output file exists yet.

**What it does:**

1. Sets the Multires viewport level to 0 (the bake target must equal the exported cage) while rendering at `total_levels`, switches to Cycles, enables Multires baking, sets the normal bake type and margin 16.
2. Bakes the active image, saves the PNG, adds a tangent-space Normal Map node (`space="TANGENT"`), and connects Image → Normal Map → Principled `Normal`.
3. Exports only the target as FBX while the viewport is still at level 0: `use_selection=True`, `object_types={"MESH"}`, `apply_unit_scale=True`, `apply_scale_options="FBX_SCALE_ALL"`, `bake_space_transform=True`, `use_mesh_modifiers=True`, `mesh_smooth_type="FACE"`, `bake_anim=False`, `embed_textures=True`, `path_mode="COPY"`, `axis_forward="-Z"`, `axis_up="Y"`. Pass `export_fbx=callable(path)` to run your own export (for example collision proxies or a custom preset) inside that level-0 context instead.
4. Restores selection, active object, mode, engine, bake settings, margin, and subdivision levels in `finally`. On failure it removes the new normal connection, restores the image filepath/format, and re-raises; generated files remain as failure evidence, so use new paths for a retry.

**Result:** `{"object", "bake_level": 0, "export_level": 0, "sculpt_levels", "normal_path", "fbx_path"}`.

```python
import bpy, runpy
obj = bpy.data.objects["GEO_target"]
# Prepare first: one used material, its active node is an Image Texture holding a new
# single-user Non-Color image, Principled Normal input unlinked, Multires last in the stack.
img = bpy.data.images.new("GEO_target_normal", 2048, 2048, is_data=True)
img.colorspace_settings.name = "Non-Color"
mat = obj.data.materials[obj.data.polygons[0].material_index]
tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = img
mat.node_tree.nodes.active = tex
helper = runpy.run_path(r"<skill-dir>/scripts/analysis/multires_bake_export.py")
baked = helper["bake_export_cage"](
    obj, r"D:\work\out\GEO_target_normal.png", r"D:\work\out\GEO_target_cage.fbx",
)
result = {"baked": baked}
```

- Do not re-export after subdivision levels are restored, do not export the restored high-resolution target against the cage's normal map, and do not add ordinary meshes to the bake selection.
- Normal maps preserve surface shading, not silhouette changes — keep the low silhouette correct before export ([sculpting-retopology-guide.md](sculpting-retopology-guide.md)).
- Multires setup (`sculpt_ops.py multires=N` or the live recipe) lives in [sculpting-retopology-guide.md](sculpting-retopology-guide.md#direct-a-live-sculpt). For high→low bakes without Multires, use `bake_maps.py`.

## Hand Off to Materials

`bake_maps.py` writes maps only; after each map it removes its temporary `BAKE_TARGET` nodes and overrides, restoring existing materials. Placeholder `M_<low>` materials created for missing or empty low slots are kept. Wire the baked maps on the delivery copy in [materials-guide.md](materials-guide.md) (full node recipes live there):

- `basecolor` (`sRGB`) → Principled `Base Color`.
- `normal` (`Non-Color`) → Normal Map node (tangent space) → Principled `Normal`.
- `roughness` and `metallic` (`Non-Color`) → Principled `Roughness` / `Metallic`; split `ORM` with Separate Color (R=AO, G=Roughness, B=Metallic) and treat AO as occlusion/multiply helper, not emission.
- `id` and `curvature` are masks for wear, dirt, or material-variation blends — not direct PBR inputs.
- `thickness` (`Non-Color`) suits subsurface/translucency masks or inverse AO.
- Keep raw map files and baked output directories with the project; record the resolution, name, convention (+Y/−Y), and which maps came from which run.

Bake acceptance checklist:

- [ ] Low mesh has active UVs, unique where the bake must be unique; UV cuts at hard tangent breaks.
- [ ] High mesh is watertight where rays land and shares the low silhouette within cage distance.
- [ ] `device`, `extrusion`, `maps`, `warnings`, `ao_ignored_objects`, and `orm_defaults` reviewed.
- [ ] Each written image opened and inspected (flat, edges, gradients); non-empty file is not proof of a valid bake.
- [ ] Normal green convention matches the target engine; triangulation and tangents kept through export.
- [ ] Colour maps are `sRGB` and data maps are `Non-Color` in both the bake inputs and the delivery material.
- [ ] Multires assets export level 0 with the baked normal map; the high mesh is excluded from export.
- [ ] Final look compared under a rotating light and at delivery distance, and re-checked after re-import ([asset-qa-guide.md](asset-qa-guide.md), [export-optimization-guide.md](export-optimization-guide.md)).

## Common Pitfalls

- **`bake_maps.py` raises "has no UVs"** — the low mesh has no UV layer → unwrap and pack first ([uv-texturing-guide.md](uv-texturing-guide.md)); pass `--uv-layer` only for a layer that exists.
- **Bake fails with "no active image"** — a direct `bpy.ops.object.bake` call had no active Image Texture target → use `bake_maps.py` (it adds and removes `BAKE_TARGET` nodes per slot), or add an Image Texture node, assign the target image, and set it active manually.
- **Normal map dents look raised or inverted** — green-channel convention mismatch (default +Y OpenGL; `--directx` writes −Y) → confirm the target engine's convention and pass `--directx` only when needed before changing geometry.
- **Normal/roughness map looks wrong when wired back into a material** — image left in `sRGB` → set `img.colorspace_settings.name = "Non-Color"` for every data map.
- **Cage artifacts on a high→low bake (black holes, missing edges, skewed projections)** — extrusion too small, low silhouette off, or nearby parts competing → raise `--extrusion` (max ray distance is 2× extrusion), refine the low silhouette, or bake competing parts separately / use a topology-matched `--cage`.
- **Default extrusion wrong for tiny or thin features** — default is 2% of the low mesh diagonal, too coarse for small props or too small for large relief → set `--extrusion` to the smallest distance that covers the relief without sampling neighbours.
- **AO darkened by unrelated props or ground** — `ao_ignored_objects` lists what the script hid for the AO/thickness pass; objects already hidden from render were not listed → verify the isolation list, and keep the bake set selectable in the active view layer (objects in excluded collections cannot be revealed).
- **AO/normals bleed between overlapping parts** — both parts are in the same bake set at the same location → explode parts (move apart) before baking, or bake one pair at a time with one matching `--high` per run.
- **`--pack-orm` output is missing channels** — only maps baked in the same run are packed; missing channels are filled with AO `1.0`, roughness `0.5`, metallic `0.0` and reported in `orm_defaults` → bake AO/roughness/metallic together, or combine separate images explicitly.
- **Combined map looks baked with lighting that changes later** — `combined` includes scene lighting; `basecolor`/`roughness`/`metallic` do not → use the native passes or flattened `basecolor`/`roughness`/`metallic` for PBR delivery; keep `emit`/`combined` for lightmaps only where intended.
- **Curvature map flat or falls back to normal-derived with seam lines** — high mesh too coarse for Pointiness (covered-pixel std < 0.01) or no `--high` → subdivide/increase the high mesh and bake with `--high`; without high, expect thin seam lines.
- **Self-bake material values are blank or default** — material-derived maps read the Principled BSDF's `Base Color`/`Metallic`/`Alpha` (linked sockets are followed) → make sure the material uses a Principled BSDF and check mixed/non-Principled shaders, then inspect channel ranges before raising samples.
- **ID map colours change between runs or after renaming** — each material's ID colour is an `md5` hash of its name → rename/assign materials before the final ID bake; inspect boundaries without display grading.
- **Output files overwrite an earlier variant** — same `--out` directory and same `--name` reuse `T_<name>_<suffix>` filenames → use a distinct output directory per variant and record `name`.
- **Result paths look absolute or relative inconsistently** — `maps` paths are `.blend`-relative only when the file has been saved → save the `.blend` (CLI `--save`) before comparing paths, and never assume the bake saved the scene.
- **Calling an EEVEE bake fails or produces nothing** — baking requires Cycles and the scene was in `BLENDER_EEVEE` → let `bake_maps.py` switch engines, or set the engine to `CYCLES` directly before calling `bpy.ops.object.bake`.
- **`--device GPU` ran slower than expected** — no qualifying GPU backend/device was found (falling back to CPU), or the GPU path is slower than CPU for this scene → read `device` in the result (`CPU` means fallback); pass `--device CPU` explicitly to force CPU.
- **`--uv-layer UVMap_Lightmap` bakes onto the wrong/overlapping layout** — the named layer was not the lightmap pack or UVs overlap → create it with `uv_pack --lightmap` (non-overlapping, padded) and re-check with a checker.
- **`multires_bake_export.bake_export_cage` raises "one used material" / "active node must be an Image Texture" / "Non-Color" / existing path** — the helper requires one used material, an active Image Texture with a non-color bake image, a single-user material and image, an unlinked Principled Normal input, and new absolute `.png`/`.fbx` paths → fix the setup and retry with new output paths; left-over files are failure evidence and must not be reused.
- **Multires asset exports millions of faces or comes out missing sculpt detail** — exporting the live subdivided modifier depends on exporter settings → use `bake_export_cage` (bakes at level 0 and exports the level-0 cage with the normal map), never re-export the high target against the cage's normal map.
- **Multires helper fails after connecting the normal map or exporting wrong levels** — on error it removes the normal connection and restores levels/state, but generated files remain → inspect the traceback, fix the precondition, and retry with fresh paths; normal maps carry shading, not silhouette changes.
