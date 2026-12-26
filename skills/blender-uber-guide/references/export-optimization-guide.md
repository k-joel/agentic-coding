# Export and Optimization Reference Guide

Scope: choose an export format, apply target-specific presets, measure geometry and texture budgets, build LODs, preflight Unreal collision cages, bake Multires detail to a low-poly cage, and verify the delivered file by re-import (Blender 5.3+). Covers FBX, GLB/glTF, USD and direct OBJ/STL exports.

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract, scene inspection, and transform baking. For mesh/UV/material/rig QA before export see [asset-qa-guide.md](asset-qa-guide.md), [uv-texturing-guide.md](uv-texturing-guide.md), [texture-baking-guide.md](texture-baking-guide.md), [materials-guide.md](materials-guide.md), [rigging-guide.md](rigging-guide.md), [animation-guide.md](animation-guide.md), and [rendering-guide.md](rendering-guide.md). For folder-scale conversion use [pipeline-automation-guide.md](pipeline-automation-guide.md).

## Contents

- [Format Selection](#format-selection)
- [Script Map](#script-map)
- [Export with export_asset.py](#export-with-export_assetpy)
- [Target Rules](#target-rules)
  - [Unity](#unity)
  - [Unreal Engine](#unreal-engine)
  - [Godot and Web](#godot-and-web)
  - [Roblox](#roblox)
  - [USD, OBJ and STL](#usd-obj-and-stl)
- [Unreal Collision Preflight](#unreal-collision-preflight)
- [Multires Bake and Cage Export](#multires-bake-and-cage-export)
- [Budgets with mesh_stats.py](#budgets-with-mesh_statspy)
- [LODs with make_lods.py](#lods-with-make_lodspy)
- [Verify the Delivery with check_export.py](#verify-the-delivery-with-check_exportpy)
- [Handoff Checklist](#handoff-checklist)
- [Common Pitfalls](#common-pitfalls)

## Format Selection

Identify the receiving application, importer, format, intended unit, pivot, clip policy, and exact object scope before exporting. Test a representative import before converting a library.

| Destination | Choose | Notes |
|---|---|---|
| Unity (static or skinned) | FBX (`unity`, `unity_skeletal`) | glTF needs the glTFast package; FBX stays the default |
| Unreal Engine 5 | FBX (`unreal`, `unreal_skeletal`) | Interchange also imports glTF/USD; FBX is the battle-tested skeletal path |
| Godot 4 | GLB (`godot`) | Also imports `.blend` when Godot's Blender path is configured |
| Web / three.js / Babylon / model-viewer | GLB (`web` or `gltf`) | Binary single file; plain `.gltf` JSON for debugging only |
| Roblox | FBX (`roblox`) or GLB (`roblox_gltf`) | glTF needs no scale tricks; one animation per file |
| VFX / DCC interchange / Apple AR | USD (`usd`) | `.usdc` binary compact default, `.usda` ASCII, `.usdz` zipped AR bundle |
| DCC roundtrip / generic exchange | FBX or `.blend` | FBX is the industry standard; `.blend` is best for Blender-to-Blender |
| Simple geometry exchange | OBJ (`wm.obj_export`) | No rig/animation, basic MTL material; use ASCII filenames |
| 3D printing | STL (`wm.stl_export`) | Geometry only: no units, no color; mesh must be watertight |

**Unknown target:** default to GLB, or to FBX when a skeleton is involved.

## Script Map

Bundled scripts follow one contract: `run(**kwargs)` returns a JSON-safe dict, and headless runs print one `@@JSON@@` record. Call from the live MCP session inside `execute_blender_code`, or run headless through the runner (`--require-pass` exits 3 unless the result has `pass: true`).

| Script | Purpose | Runner catalog |
|---|---|---|
| `../scripts/export_asset.py` | Preset-driven FBX/GLB/USD export with scope control and GLB summary | Yes (`--tool export_asset`) |
| `../scripts/check_export.py` | Re-import a delivered file in a disposable background Blender and compare it to spec/source | Yes (`--tool check_export`) |
| `../scripts/mesh_stats.py` | Triangle/vertex/material/texture/bone budget report | Yes (`--tool mesh_stats`) |
| `../scripts/make_lods.py` | Decimate LOD chain (`_LOD1..N`) with cleanup | Yes (`--tool make_lods`) |
| `../scripts/analysis/collision_preflight.py` | Unreal collider validation and selection-scoped static FBX export | No — load inside Blender |
| `../scripts/analysis/multires_bake_export.py` | Bake Multires to a normal map and export the level-0 cage | No — load inside Blender |

**MCP pattern (inside `execute_blender_code`):**

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import export_asset
result = export_asset.run(preset="godot", objects=["Hero"], out="//export/Hero.glb")
```

In the official Lab MCP, wrap this as top-level code that assigns `result` (see [core-workflow-guide.md](core-workflow-guide.md)).

**Headless pattern (from a shell):**

```bash
python ../scripts/run_in_blender.py --blend delivery.blend --tool export_asset -- --preset godot --objects SM_Crate --out //export/Crate.glb
```

The two analysis helpers live in `../scripts/analysis/` (outside the runner's non-recursive catalog). Load them inside Blender with `runpy.run_path(r"<skill-dir>/scripts/analysis/collision_preflight.py")` or `sys.path.insert(0, r"<skill-dir>/scripts/analysis")` and import the module.

## Export with export_asset.py

`run(preset="gltf", objects=None, collection=None, out="", batch=False, no_anim=False, draco=False, set=None)` → `{ok, preset, format, files: [{file, ok, kb, objects, summary?}], warnings}`.

| CLI flag | Default | Behavior |
|---|---|---|
| `--preset` | `gltf` | `roblox`, `roblox_gltf`, `unity`, `unity_skeletal`, `unreal`, `unreal_skeletal`, `godot`, `web`, `gltf`, `usd` |
| `--objects A B` | — | Exact names (looked up in `bpy.data.objects`); adds recursive MESH/ARMATURE/EMPTY children and a mesh's ARMATURE parent |
| `--collection NAME` | — | All MESH/ARMATURE/EMPTY/CURVE objects in the collection and its nested contents |
| `--out PATH` | `<blend dir>/export/<first>.<ext>` | Relative `//` resolves against the `.blend`; a directory path or trailing separator appends the default name; USD gets `.usdz` if no USD extension is given |
| `--batch` | off | One file per top-level root, each temporarily moved to the world origin (location restored); duplicate output names raise |
| `--no-anim` | off | Disables animation export for the chosen format |
| `--draco` | off | glTF only: enables Draco and turns meshopt off |
| `--set k=v ...` | — | Extra exporter kwargs; values coerced to int/float/`true`/`false`; `use_selection=false` / `selected_objects_only=false` are rejected so a full-scene export can never be misreported |
| `--save` | — | Not accepted (`save=False`) |

Use exactly one of `objects` or `collection`; omitting both exports the selected meshes/armatures/empties, else all visible matching objects in the active view layer (hidden objects must be named explicitly). Explicitly named or `--collection` members that are hidden, viewport-disabled, or unselectable (such as `make_lods` output) are revealed for the export and restored afterward; objects outside the active view layer (excluded collection, other scene) are dropped and listed in `warnings`. Read each `files[].objects` entry — it is the real exported membership. A mesh with non-unit scale triggers an unapplied-scale warning.

**Standard workflow:**

1. Confirm target, importer, unit scale, pivot, clip policy, and exact object scope; fix transforms and mesh QA first ([asset-qa-guide.md](asset-qa-guide.md)).
2. Export with the matching preset and scope (`export_asset.py`), reading `warnings` and `files[].objects`.
3. Measure budgets with `mesh_stats.py`; if over budget, reduce geometry/materials/textures and generate LODs (`make_lods.py`).
4. Verify the delivered file independently in a disposable background Blender (`check_export.py --require-pass`), including `--frames` motion sampling for rigs.
5. Complete the [Handoff Checklist](#handoff-checklist) and report exactly which Blender and engine checks were run.

**Built-in bases (why presets differ):**

- FBX base: `use_selection=True`, object types `MESH`/`ARMATURE`/`EMPTY`, modifiers applied, `mesh_smooth_type="FACE"`, leaf bones off, deform bones only, `armature_nodetype="NULL"`, triangulate + tangents on, custom props off, `bake_anim=True`, all-actions/NLA strips off, start/end keying forced, simplify factor `0.0`, `path_mode="AUTO"`.
- GLB base: `use_selection=True`, binary GLB, Y-up, modifiers applied, UVs/normals on, tangents off, materials `EXPORT`, image format `AUTO`, animations on in `ACTIONS` mode, skins + morphs on, 4 influences, deform bones only, no leaf bone, extras/cameras/lights off.

| Preset | Format | Distinguishing settings |
|---|---|---|
| `roblox` | FBX | `apply_scale_options="FBX_SCALE_UNITS"`, `path_mode="COPY"`, `embed_textures=True`, `use_tspace=False` |
| `roblox_gltf` | GLB | glTF base with 4 influences |
| `unity` | FBX | `apply_scale_options="FBX_SCALE_ALL"`, `bake_space_transform=True`, `axis_forward="-Z"`, `axis_up="Y"` |
| `unity_skeletal` | FBX | Same scaling/axes with `bake_space_transform=False` |
| `unreal` | FBX | `apply_scale_options="FBX_SCALE_UNITS"`, `-Z`/Y axes |
| `unreal_skeletal` | FBX | `unreal` plus `primary_bone_axis="Y"`, `secondary_bone_axis="X"` |
| `godot` | GLB | glTF base plus `export_extras=True` (custom properties → metadata) |
| `web` | GLB | glTF base plus WebP quality 85 and meshopt compression enabled |
| `gltf` | GLB | Plain glTF base — use first when diagnosing a missing mesh in `web` |
| `usd` | USDZ | `selected_objects_only=True`, preview surface materials, deform-only armatures, shape keys, `export_textures_mode="NEW"`, relative paths, `convert_orientation=False` |

**Animation notes:**

- FBX presets export the active action only by default (all-actions and NLA strips are off). For multiple clips pass `--set bake_anim_use_all_actions=true` or bake clips into NLA strips (`bake_action` adds strips). Static objects (no armature, constraints, action/NLA/drivers, or shape-key animation) automatically export with `bake_anim=False`; pass `--no-anim` to force animation off for static exports that still contain an armature.
- When other actions animate non-exported objects and `export_anim_single_armature` is not set explicitly, glTF presets set `export_anim_single_armature=False` and warn, restricting export to the exported objects' active action and NLA strips. Inspect `summary.animation_names` and `summary.skins`.
- Run `rig_check.py` before exporting a character (`--armature RIG [--meshes Body] [--profile game|roblox|unity|unreal]`) and bake constrained motion with `bake_action.py` (`--source RIG --target GAME_RIG [--actions Walk Run] [--root-motion xy|xyz]`).
- GLB output includes `summary`: `nodes, meshes, materials, images, animations, skins, tris, extensions, animation_names` parsed from the GLB JSON chunk (header magic/version/length and chunk bounds validated).

## Target Rules

### Unity

- `unity` (static): Apply Scalings **FBX All**, Forward **-Z**, Up **Y**, `bake_space_transform=True` — removes the -90° X rotation and 100× root scale on import. Never use `bake_space_transform` with armatures.
- `unity_skeletal`: Apply Transform off; enable **Bake Axis Conversion** in Unity's Model importer if the root shows a -90° X rotation.
- Unity Model importer: Scale Factor 1, Convert Units on, Normals Import, Tangents Import (or Calculate Mikktspace). Smoothing Face, triangulate on, leaf bones off, deform bones only.
- Humanoid (Mecanim): minimum 15 bones (Hips, Spine, Head, Upper/Lower legs, Feet, Upper/Lower arms, Hands); bind pose T-pose; Hips roots the deform hierarchy (an extra `root` bone is fine for root motion); clean names (`.L`/`.R` or Rigify `DEF-*` with deform-only export); avoid twist bones parented out of chain.
- Clips: one FBX per clip (`Hero@Run.fbx` shares the avatar) or all actions in one FBX (`--set bake_anim_use_all_actions=true`); loop by matching first/last frames and enabling Loop Time. Blendshapes come in as FBX shape keys.
- Materials: recreate PBR in Unity or remap. URP Lit: BaseMap (sRGB), NormalMap (OpenGL), Metallic map **R = Metallic, A = Smoothness** (= 1 − roughness), AO separate. HDRP Lit MaskMap: **R = Metallic, G = AO, B = Detail Mask, A = Smoothness**. Pack channels in Blender ([texture-baking-guide.md](texture-baking-guide.md)).
- Lightmap UV2: ship one (`uv_pack.py --lightmap`) or tick Generate Lightmap UVs. Name LODs `X_LOD0/1/2`; Unity auto-builds a LOD Group from the suffixes. glTF needs glTFast.

### Unreal Engine

- `unreal` / `unreal_skeletal`: `FBX_SCALE_UNITS` puts the unit in the FBX header so UE converts to cm without a 100× root-bone scale. A root bone importing at scale 100 means the wrong apply-scale mode was used.
- Forward -Z / Up Y, smoothing Face (avoids the no-smoothing-groups warning), triangulate on, tangents on. Skeletal: leaf bones off, deform bones only, armature node type Null. If the armature object is named `Armature`, UE drops it and the first bone becomes root; any other object name becomes an extra root bone, so name it `root` if that is intended.
- Mannequin (UE5 Manny/Quinn) hierarchy: `root > pelvis > spine_01..05 > neck_01..02 > head`, `clavicle_l/r > upperarm > lowerarm > hand`, `thigh > calf > foot > ball`, plus twist/IK bones. Matching names and orientation lets the IK Retargeter auto-map. UE mannequin faces **+Y** in asset space; if your mesh differs, rotate the armature ±90° about Z, apply, and re-export. For UE-style X-along bones use `--set primary_bone_axis=X secondary_bone_axis=-Y`.
- Collision: `UCX_<MeshName>_00` convex hulls (≤ 255 verts, not overlapping), `UBX_` boxes, `USP_` spheres, `UCP_` capsules, in the same FBX as the mesh. Preflight with [collision_preflight](#unreal-collision-preflight).
- LOD suffix helps organization; check the importer saw the expected LOD group and screen sizes. UE can generate lightmap UVs; ship UV2 only for hand-made lightmaps. Name sockets `SOCKET_<RenderMeshName>_00` and export one render mesh with its sockets per FBX.
- Nanite (static): dense geometry directly, no LODs, no normal-map bake needed; keep UV seams sensible; opaque/masked supported, translucency not; thin/foliage needs Preserve Area. Enable Build Nanite on import.
- Materials: BaseColor sRGB, Normal **DirectX** (`bake_maps.py --directx` or flip green in the target), **ORM** (`R=AO, G=Roughness, B=Metallic`, sRGB off, Masks compression). Naming `T_<Asset>_BC/_N/_ORM`, `M_` materials, `MI_` instances.
- Animation: one action per clip; import the animation FBX against the existing Skeleton asset; animate the `root` bone for root motion; enable Root Motion on the sequence. Morph targets come from shape keys — enable Import Morph Targets. For Blender-side acceptance use [verify-delivery](#verify-the-delivery-with-check_exportpy); engine-side collision, root motion, and material channels remain a destination-side check.

### Godot and Web

- glTF basics (`godot`, `web`, `gltf`): `.glb` for delivery, `.gltf` + bin + images for debugging. Y-up, meters, right-handed; the exporter converts Blender Z-up.
- Supported material: Principled BSDF → `pbrMetallicRoughness` (G = roughness, B = metallic; occlusion in R via the glTF Material Output group → ORM in one texture), OpenGL normal, emissive (`KHR_materials_emissive_strength`), alpha OPAQUE/MASK/BLEND. Extensions the exporter can write include `KHR_materials_transmission`, `_volume`, `_ior`, `_specular`, `_clearcoat`, `_sheen`, `_iridescence`, `_anisotropy`, `_dispersion`, `_emissive_strength`, `KHR_texture_transform`, `KHR_lights_punctual`, `KHR_mesh_quantization`, `EXT_mesh_gpu_instancing`, `EXT_texture_webp`, `KHR_draco_mesh_compression`, `EXT/KHR_meshopt_compression`.
- Godot 4 import: drop `.glb` into the project. Object-name import hints: `-col` (mesh + static collision), `-colonly` (collision only), `-convcolonly` (convex), `-rigid`, `-navmesh`, `-noimp`, and `-loop`/`-cycle` on animation names. Each action becomes an AnimationPlayer clip; humans retarget via SkeletonProfileHumanoid Bone Map. Godot generates mesh LODs on import (`meshes/generate_lods`), so do not ship manual LODs. Static lightmaps can auto-unwrap UV2 or use a supplied UV2.
- Web preset (`web`): GLB + meshopt compression (`EXT_meshopt_compression`; `--set export_meshopt_extension=KHR_meshopt_compression` for the KHR name) + WebP quality 85. `--draco` swaps meshopt for Draco (smaller static files, slower decode, needs DRACOLoader). Confirm your runtime loads the decoders; use plain `gltf` first when a mesh disappears.
- KTX2/Basis (Blender 5.3 compressed-image controls): `--preset web --set export_image_add_compressed_images=true export_compressed_images_type=KTX2` writes `KHR_texture_basisu`; add `export_compressed_images_fallback=true` for a PNG fallback. Supported image controls are `export_image_add_compressed_images`, `export_compressed_images_type`, and `export_compressed_images_fallback`; confirm the installed exporter exposes them before adding overrides.
- Further compression outside Blender: `gltf-transform optimize in.glb out.glb --texture-compress ktx2`, `gltfpack -cc -tc` (the exporter can invoke gltfpack via `export_use_gltfpack`).
- Web budgets: hero GLB ≤ 2–5 MB, total scene ≤ 10–20 MB, textures 1–2k, ≤ 50–100 draw calls on mobile web. three.js: `GLTFLoader` + `MeshoptDecoder`/`DRACOLoader`/`KTX2Loader`, `renderer.outputColorSpace = SRGBColorSpace`, AgX/Neutral tone mapping (Khronos PBR Neutral ↔ `NeutralToneMapping`). Validate with the Khronos glTF Validator and the real runtime loader.

### Roblox

Choose the category (MeshPart, accessory, layered clothing, segmented R15 avatar) before applying limits; Studio validates the assembled asset separately.

- Units: 1 stud ≈ 0.28 m; default R15 character ≈ 5 studs tall. `roblox` FBX: `FBX_SCALE_UNITS`, `path_mode="COPY"` + `embed_textures=True`, leaf bones off, `use_tspace=False`, **one animation per exported file**. Documented alternatives (Transform Scale 0.01 or scene Unit Scale 0.01) are not needed with the presets; `roblox_gltf` avoids scale tricks entirely. Metric units stay fine; Unit System None + Rotation Degrees is optional per Roblox docs.
- MeshParts: ≤ **20,000 triangles per mesh**; watertight, no holes/backfaces, no zero thickness; quads preferred, no n-gons. **One UV set**, all UVs inside 0–1 (overlaps allowed). Run `qa_check.py --profile roblox` and `rig_check.py --armature RIG --profile roblox`.
- `RenderFidelity=Automatic` creates LODs: do not ship LOD meshes. Set `CollisionFidelity` (Box/Hull/Default/PreciseConvexDecomposition) on simple parts.
- SurfaceAppearance maps: `ColorMap` (RGB + alpha), `NormalMap` (OpenGL tangent space; flat = 127,127,255), `MetalnessMap`/`RoughnessMap`/`EmissiveMaskContent` as separate 8-bit grayscale maps (no packed ORM) with `EmissiveTint`/`EmissiveStrength`. Max 4096²; PBR maps commonly 1024²; sizing guide: 5×5 studs → 256², 10×10 → 512², 20×20 → 1024²; marketplace max 2048². `AlphaMode`: Overlay, Transparency, TintMask, Opaque.
- Rigging: bones frozen (scale 1, rotation 0), root bone at origin, **≤ 4 influences per vertex**, no weights on Root, symmetric weights.
- R15 body: 15 meshes named `<Part>_Geo` (Head, UpperTorso, LowerTorso, Left/Right UpperArm, LowerArm, Hand, UpperLeg, LowerLeg, Foot), watertight and capped at joints; face +Z, up +Y in Roblox space (front = -Y in Blender); I/A/T pose; pivots at 0,0,0. Triangle budgets: DynamicHead 4,000, Torso 1,750, each arm/leg 1,248, total **10,742**. Body scale (studs X/Y/Z): min 1.35/3.6/0.7; max Normal 8.6/9.5/2.25, Slender 6/9.5/2, Classic 8/9.1/2. Skeleton `Root > HumanoidRootNode > LowerTorso > UpperTorso > (Head, arms)`, legs from LowerTorso; up to 37 optional bones need `HumanoidRigDescription`. `_Att` empties: FaceCenter, FaceFront, Hat, Hair (head); Left/RightCollar, Neck, BodyBack, BodyFront (UpperTorso); Root (0,0,0), WaistFront/Back/Center (LowerTorso); Left/RightShoulder, Left/RightGrip; Left/RightFoot. Each part needs an `<Part>_OuterCage` (keep cage verts and UVs). Marketplace body parts: opaque, ≥ 50% bounding-box fill, Material Plastic, VertexColor 1,1,1, skin-tone areas transparent in ColorMap. Dynamic heads: FACS poses as animation/shape data.
- Accessories/layered clothing: rigid accessories ~4,000 tris max; layered clothing 4,000 tris max, texture ≤ 1024² recommended. Layered clothing needs `<Name>_InnerCage` + `<Name>_OuterCage` built from the Roblox template cages (same vertex count/order/UVs), inner hugging the body and outer hugging the clothing surface; skin to the R15 rig with matching bone names. Validate in Studio with the Accessory Fitting Tool.

### USD, OBJ and STL

- **USD (preset `usd`):** `.usdc` binary is the compact default; `.usda`/`.usd` text for debugging; `.usdz` zips all assets for AR. Material translation is lossy — use PBR/MaterialX-friendly materials and verify in the receiving app. Pass an explicit USD extension such as `--out //export/scene.usdc` for binary output; extensionless output becomes `.usdz`.
- **OBJ (no preset; call the operator directly):**

  ```python
  import bpy
  bpy.ops.wm.obj_export(
      filepath=r"D:\exports\prop.obj", export_selected_objects=True,
      apply_modifiers=True, export_uv=True, export_normals=True,
      export_materials=True, export_triangulated_mesh=False,
      forward_axis="NEGATIVE_Z", up_axis="Y")
  ```

  No rig/animation; material support is basic; keep filenames ASCII.
- **STL (no preset; call the operator directly):**

  ```python
  import bpy
  bpy.ops.wm.stl_export(filepath=r"D:\exports\print.stl", ascii_format=False, apply_modifiers=True)
  ```

  STL carries no units (most slicers assume mm) and no color/material. The mesh must be watertight: manifold, outward normals, no internal faces. Verify with `qa_check.py --profile print` before exporting ([asset-qa-guide.md](asset-qa-guide.md)).

## Unreal Collision Preflight

`../scripts/analysis/collision_preflight.py` is a read-only validator plus selection-scoped static FBX exporter. It rejects invalid geometry rather than repairing it and restores selection, active object, and mode.

| Function | Purpose |
|---|---|
| `validate_collider(obj)` | Evaluated-mesh collider report `{name, passed, errors, vertices, faces, volume, tolerance}` |
| `collision_report(render_obj, colliders)` | Validates a distinct, non-empty collider list and exact name matching against the render mesh |
| `export_collision_fbx(render_obj, colliders, filepath, **options)` | Re-runs the report, raises `ValueError` on failure, exports one render mesh + colliders to a new absolute `.fbx`, returns the report |

Checks enforced per collider:

- Prefix must be `UCX_`, `UBX_`, `USP_`, or `UCP_`; name must fullmatch `(UCX|UBX|USP|UCP)_<RenderMeshName>(?:_\d+)?`; collider must be a separate object from the render mesh.
- `UBX_`: exactly 8 local-axis box corners. `USP_`: vertices on a true sphere (not an ellipsoid). `UCP_`: local-axis capsule with hemispherical ends. Primitive colliders need uniform, non-sheared, nonzero world scale; `UBX_`/`USP_` are rejected when the render object is non-uniformly scaled — use `UCX_` instead.
- Evaluated **world-space** surface: closed manifold with consistent winding, exactly one connected component, nonzero signed volume with outward winding, no degenerate faces, all faces planar (triangulate explicitly if not), and convex (no vertex outside any face plane).

```python
import bpy, runpy
helpers = runpy.run_path(r"<skill-dir>/scripts/analysis/collision_preflight.py")
mesh = bpy.data.objects["SM_Chair"]            # colliders derive from the actual name, e.g. GEO- names
colliders = [bpy.data.objects["UCX_SM_Chair_00"], bpy.data.objects["UCX_SM_Chair_01"]]
report = helpers["export_collision_fbx"](mesh, colliders, r"D:\exports\SM_Chair_collision.fbx")
```

- Use several simple convex hulls for concave props: one hull around a table blocks the space underneath.
- Output rules: absolute `.fbx` path, existing parent directory, file must not already exist (`FileExistsError`). Render object and colliders must be in the active view layer, visible, and selectable. One render mesh plus its colliders per call. The helper defaults to `apply_unit_scale=True`, `apply_scale_options="FBX_SCALE_ALL"`, `bake_space_transform=True`, `mesh_smooth_type="FACE"`, `bake_anim=False`, embedded textures, `-Z`/Y axes; override via keyword options (except `filepath`, `use_selection`, `object_types`). `export_asset --preset unreal` uses `FBX_SCALE_UNITS`, so pass `apply_scale_options="FBX_SCALE_UNITS"` if you need the helper to match the preset — verify scale after import either way.
- A face-plane convexity test alone accepts open or empty meshes; that is why this helper checks closedness, component count, volume, and planarity first.

## Multires Bake and Cage Export

A live Multires modifier can export every evaluated subdivided face or omit sculpt geometry depending on settings; viewport `levels` drives what is exported, not `total_levels`. A 30-face cage at level 8 is roughly 2 million faces. Bake the detail to a normal map and export the level-0 cage instead.

`bake_export_cage(obj, normal_path, fbx_path, export_fbx=None)` preconditions:

- Target mesh has UVs and is selectable in the active view layer; exactly one Multires modifier total (even a disabled one counts), last in the stack, enabled with non-zero sculpt levels.
- Exactly one used material and one active Image Texture node (the bake target) with a **Non-Color** image; material and image must be single-user (`users == 1`).
- A Principled BSDF with an **unlinked** Normal input (existing normal setups are never overwritten).
- Absolute paths: `normal_path` ends in `.png`, `fbx_path` ends in `.fbx`, both parent directories exist, neither file exists yet.

It sets viewport level 0 (kept through export), `render_levels = total_levels`, Cycles, the resolved Multires bake type (`NORMALS`/`NORMAL` via the installed property layout), margin 16, bakes via `bpy.ops.object.bake_image()`, saves the PNG, connects Image → Normal Map → Principled Normal, then exports the cage with static FBX defaults and restores selection, active object, mode, engine, bake settings, and subdivision levels. Returns `{object, bake_level: 0, export_level: 0, sculpt_levels, normal_path, fbx_path}`. On failure it removes its new normal node and restores image path/format, but keeps any generated files as failure evidence; use new paths to retry.

```python
import bpy, runpy
bake = runpy.run_path(r"<skill-dir>/scripts/analysis/multires_bake_export.py")
collision = runpy.run_path(r"<skill-dir>/scripts/analysis/collision_preflight.py")
target = bpy.data.objects["GEO-target"]
colliders = [bpy.data.objects["UCX_GEO-target_00"]]
result = bake["bake_export_cage"](
    target, r"D:\exports\target_normal.png", r"D:\exports\target_cage.fbx",
    export_fbx=lambda path: collision["export_collision_fbx"](target, colliders, path))
```

- The `export_fbx` callback runs while the target is still at level 0 and selection is scoped to the target — the only supported way to include colliders in the cage FBX. Do not re-export after levels are restored, and do not add ordinary meshes to the bake selection.
- For multi-material meshes, split the bakes explicitly; normal maps preserve surface shading, not silhouette changes.

## Budgets with mesh_stats.py

`run(objects=None, budget=None, include_extras=False)` → per-object metrics plus totals. Identify the limiting resource before cutting topology: a fill-rate hog, material switches, or texture memory can dominate a low-triangle mesh.

```bash
python ../scripts/run_in_blender.py --blend prop.blend --tool mesh_stats -- --objects SM_Case --budget mobile
```

| Preset | Prop tris | Character tris | Materials | Texture edge | Bones |
|---|---:|---:|---:|---:|---:|
| `mobile` | 3,000 | 15,000 | 2 | 1024 | 75 |
| `roblox` | 20,000 | 10,742 | 1 | 1024 | — |
| `web` | 10,000 | 30,000 | 2 | 2048 | 100 |
| `vr` | 10,000 | 40,000 | 3 | 2048 | 100 |
| `console` | 30,000 | 80,000 | 4 | 4096 | 250 |
| `pc` | 50,000 | 150,000 | 6 | 4096 | 300 |

Options: `--objects A B` (default: selected meshes, else visible mesh objects in the active view layer), `--budget NAME` (optional), `--include-extras` (count LOD1+ and collision meshes too). There is no `--save` flag (`add_common(..., save=False)`). Tool defaults are planning guidance, not hard engine limits — for Roblox distinguish MeshPart, accessory, and R15 body limits.

- Role by name: `_LOD1`+ (case-insensitive) → `lod`; `^(UCX|UBX|UCP|USP)_` or `[-_](colonly|convcolonly|collision|collider)` suffix → `collision`; else `render`. By default `lod`/`collision` are listed with `counted: false` and excluded from totals, draw calls, materials, textures, and bones; their triangles appear in `excluded_tris`. If every requested object is a LOD/collision mesh, all are counted with a note.
- `kind` is `character` when any counted mesh has an Armature modifier with an object, else `prop`; the triangle limit picks `char_tris` or `prop_tris`, and `bones` is the max bone count across counted armatures.
- Textures are `TEX_IMAGE` nodes on materials in used slots; `texture_vram_mb_uncompressed` uses `w * h * bpp * 4/3` (16 bpp for float images, else 4 bpp; plus mip chain).
- `pass` is only set when `--budget` is given; it reflects the preset checks only (`budget.over` lists breaches of tris, materials, texture edge, bones) and is the value `--require-pass` tests. Read `total_tris`, `total_verts`, `draw_calls_est`, `unique_materials`, `textures`, `texture_vram_mb_uncompressed`, `bones`, `excluded_tris`.
- Estimates ignore Geometry Nodes instances, renderer batching, shadows, passes, compression, and screen coverage. RGBA8 + mipmaps costs ≈ 5.3 MiB at 1024², 21.3 MiB at 2048², 85.3 MiB at 4096² before target compression.

## LODs with make_lods.py

`run(objects=None, ratios=None, symmetry=False, do_cleanup=False, rename=False, collection=None, mode="collapse", angles=None)` → `{ok, mode, lods: {source: {cleanup_removed_verts?, LOD0, LOD1..}}, warnings, screen_size_hint, note}`.

```bash
python ../scripts/run_in_blender.py --blend prop.blend --tool make_lods -- --objects SM_Case --mode planar --angles 3 8 15 --rename --save lods.blend
python ../scripts/run_in_blender.py --blend lods.blend --tool mesh_stats -- --objects SM_Case_LOD0 SM_Case_LOD1 --budget mobile
```

| Flag | Default | Behavior |
|---|---|---|
| `--objects` | selected meshes, else visible mesh objects in the active view layer | Source objects; rejects meshes named `_LOD1`+ (use the original or LOD0 as source) and duplicate bases |
| `--mode` | `collapse` | `collapse` (organic/scans, uses `--ratios`), `planar` (hard-surface dissolve, uses `--angles`), `unsubdiv` (removes N subdivision levels; regular subdivided grids only) |
| `--ratios` | `0.5 0.25 0.125` | Collapse ratios in `(0, 1]`, one LOD per ratio; also sets the planar level count when `--angles` is omitted |
| `--angles` | `5 10 20` (for 3 levels; doubles up to 60) | Planar mode only: dissolve angle in degrees per LOD, values in `[0, 180]` |
| `--symmetry` | off | Collapse `use_symmetry` |
| `--cleanup` | off | Merge by distance `1e-4`, dissolve degenerate, delete loose verts on the **source**; refuses meshes with shape keys |
| `--rename` | off | Renames the source to `<base>_LOD0`; LODs are `<base>_LOD1..N` |
| `--collection NAME` | — | Links LOD copies into that collection (created and linked to the scene root if missing) |
| `--save` | — | CLI only: saves the `.blend` after a successful run |

Behavior and constraints:

- Existing LODs are replaced only when the tool owns them (`make_lods` tag), they have no children, they are used in exactly one scene, and they are in the current scene. An existing `<base>_LOD0` is never overwritten (it must be the source itself). Any other collision raises — rename the conflicting user mesh or choose another base name.
- Copies are evaluated static snapshots: modifiers are applied into the copy before Decimate; `collapse` uses triangulated collapse, `planar` uses `DISSOLVE` with `SEAM`, `SHARP`, `MATERIAL`, `UV` delimiters (may produce n-gons), `unsubdiv` uses `UNSUBDIV`.
- LOD1+ are hidden in viewport and render. List them explicitly with `export_asset --objects` (it reveals hidden members temporarily); use `mesh_stats --include-extras` — or request only LOD/collision meshes — for LOD triangles to enter `total_tris` and budget checks (LODs named alongside render meshes stay `counted: false`).
- A LOD whose triangle count did not drop is kept and reported in `warnings`. `screen_size_hint` maps `LOD1` → 0.5, `LOD2` → 0.25, `LOD3` → 0.125.
- For characters, keep bind pose, vertex groups, armature, and morph targets in a separate skeletal LOD workflow — these copies are not skinned.
- Inspect each level with `review_shots` or the target engine at its planned screen size; watch silhouette, pivot, highlight, and texture-alignment pops; rerun `qa_check` and compare counts with the baseline. Do not ship LODs to Roblox (`RenderFidelity=Automatic`), Nanite assets, or Godot (auto-generated LODs).

## Verify the Delivery with check_export.py

`check_export.py` imports the delivered file into a cleaned background Blender and measures it independently of the source scene. It **only runs in a disposable background process** (`bpy.app.background` required — it calls `read_factory_settings` before importing and never saves). Keep the file under test intact; never call it inside the live GUI MCP session.

```bash
# Known specification: 0.6 x 0.5 x 0.9 m, budgeted, UVs + materials assigned
python ../scripts/run_in_blender.py --tool check_export --require-pass -- --file Chair.glb --dimensions 0.6 0.5 0.9 --tolerance 0.01 --max-tris 10000 --max-materials 3 --require uv materials --names Chair

# Same asset before and after transfer (pass the saved source .blend and exact mesh names)
python ../scripts/run_in_blender.py --blend rig.blend --tool check_export --require-pass -- --file //export/Hero.glb --source-objects Body Shirt --frame 1 --require uv skin morphs animation

# Motion comparison across sampled frames
python ../scripts/run_in_blender.py --blend rig.blend --tool check_export --require-pass -- --file //export/Hero.glb --source-objects Body --require skin animation --frames 1-25 --track-vertices --position-tol 0.0001
```

| Option | Default | Meaning |
|---|---|---|
| `--file PATH` | required | Delivered file to read in a fresh scene; extension must be in `.fbx .glb .gltf .obj .stl .ply .abc .usd .usda .usdc .usdz` |
| `--source-objects A B` | — | Exact source **mesh** names from the `--blend` input (not the armature; names must exist in the active view layer). Compares evaluated tris, skinned count, non-Basis morph count, and dimensions |
| `--dimensions X Y Z` | source or unset | Expected world sizes in meters (overrides source-derived dimensions) |
| `--tolerance` | `0.01` | Relative per-axis size tolerance in `[0, 1)` (`0.01` = 1%); absolute floor `1e-5` m |
| `--center X Y Z` / `--center-tol T` | — / `0.0001` when `--center` is given | World bounding-box center target in meters and max allowed distance in meters. `--center-tol` needs `--center` or `--source-objects`; with `--source-objects` and no `--center`, the source center is the target |
| `--max-tris N` | — | Reject if imported triangles exceed N |
| `--max-materials N` | — | Reject if distinct materials used by faces exceed N (unused slots do not count) |
| `--require ...` | — | Any of `uv`, `uv01`, `materials`, `textures`, `skin`, `morphs`, `animation` |
| `--names A B` | — | Exact object names that must exist after import |
| `--frame N` | current frame (with `--source-objects`, the source/first sampled frame) | Measure static properties on this frame |
| `--frames SPEC` | — | Sample source motion at `1,12,24` or `1-48:3`; needs `--source-objects`, cannot combine with `--frame`; counts/dimensions refer to the first sample; source fps is applied before import |
| `--position-tol M` | `0.0001` | Max nearest-vertex distance in meters, finite and ≥ 0 |
| `--track-vertices` | off | Keep the first frame's unique one-to-one vertex mapping; needs `--frames` starting at a matching rest pose and stable vertex order over time |

**Requirements semantics:**

| Requirement | Passes when | Limits |
|---|---|---|
| `uv` | No imported mesh lacks UV layers | Presence only; seams/placement not checked |
| `uv01` | Active UV set finite, inside 0–1 (±1e-6), no collapsed triangles; at most 20 meshes listed in `imported.uv_issues` | Single tile only; overlaps, padding, distortion need separate inspection; use `uv` for tiled/UDIM |
| `materials` | No imported faces use empty/missing material slots | Does not prove textures are wired correctly |
| `textures` | At least one file-backed image imported; missing external image files are always an error | Does not prove the right image drives the right channel |
| `skin` | At least one skinned mesh (armature + deform-bone group with weight > 0) | Check influence limits/normalization in the target |
| `morphs` | At least one non-Basis shape key | `morph_names` lists up to 60 |
| `animation` | At least one action with F-curves | Check `clips`, `clip_ranges`, `fps`, root motion in the target |

**Result interpretation:** `ok: true` means the import and measurements completed; `pass` is the acceptance decision. Errors include vertex-position failures, no triangles, empty meshes, missing external images, budget/center/size breaches, source `tris`/`skinned`/`morphs` mismatches, missing `--names`, and failed requirements. Read `imported` (`meshes, tris, materials, skinned, morphs, morph_names, dimensions_m, center_m, uv_issues, empty_meshes, missing_uv, missing_material, images, missing_images, armatures, bones, actions, clips, clip_ranges, fps`) and `positions` (`method`, `samples`, `tolerance_m`, `worst_frame`, `max_error_m`, `failed_count`, first 20 `failures`). `--require-pass` exits 3 for a rejected check; a passing rest pose can hide swapped weights, so include bent joints and facial expressions.

| Symptom | Next check |
|---|---|
| All axes differ by 100× | Compare scene unit scale with exporter unit metadata and importer settings before applying any scale |
| X/Y swap or height becomes depth | Check forward/up conversion (`-Z`/Y for FBX, `export_yup` for glTF) and the reference frame |
| Extra or missing geometry | Compare `files[].objects`, explicit source list, children, hidden LODs, collection visibility, modifiers, instances |
| Rest pose passes, motion drifts | Check clip selection, fps, key offsets, root transforms, deform weights at `worst_frame`; use single take with aligned start times |
| Missing skin or morph | Inspect deform groups and Armature modifier; check whether applying other modifiers discarded shape keys |
| Correct Blender re-import, wrong engine result | Reproduce in the target importer; check its version, compression/loader support, material conventions, retargeting |

**Motion comparison:** by default each sampled frame compares world-space vertex sets bidirectionally (largest nearest-vertex distance must stay within `--position-tol`), tolerating UV splits and vertex reordering but hiding correspondence errors for symmetric motion. `--track-vertices` enforces a unique source per imported vertex and full coverage, requires stable vertex order per scene, and fails on coincident source vertices (use the per-frame check there). Source samples use temporary disk space of roughly 24 bytes per vertex per sample; for long clips start with `1-240:10`.

## Handoff Checklist

- [ ] Target, importer, format, unit scale, pivot, clip policy, and exported object set recorded; editable source `.blend` kept separate from export geometry.
- [ ] Export preset matches target; `warnings` read; `files[].objects` matches the intended inventory; test a known-length edge after import.
- [ ] `mesh_stats` budget run (`--budget`) and over-budget items resolved or accepted with a reason; post-export vertex splits checked.
- [ ] LOD levels measured, silhouettes reviewed, and only intended LODs listed for export.
- [ ] `check_export --require-pass` passes with dimensions/center, budgets, and required channels; report the file, byte count, counts, tolerance, actual dimensions, failed requirements, and importer used.
- [ ] Animation sampled at bends/expressions with `--frames`; clip names, fps, ranges, and root motion verified in the target importer.
- [ ] Unreal collision/Cage exports: `collision_report` passed, engine import verified (hull count, openings, scale, collision, normal map/material), or explicitly left open.
- [ ] Report which Blender re-import and target-engine checks were performed; when only Blender was tested, state that engine acceptance remains open (overlaps, atlas placement, and channel wiring are not certified by `check_export`).

## Common Pitfalls

- **Model imports 100× too large, or an Unreal root bone imports at scale 100** — wrong FBX apply-scale mode or scene unit scale mismatch → use preset `unity`/`unity_skeletal` (`FBX_SCALE_ALL`), `unreal`/`unreal_skeletal` or `roblox` (`FBX_SCALE_UNITS`), keep scene unit scale 1.0, and don't stack manual object scaling on top.
- **Model rotated 90° or height becomes depth in the engine** — Z-up vs Y-up axis conversion not matching the importer → use the presets (`axis_forward="-Z"`, `axis_up="Y"` on FBX; `export_yup=True` on glTF); for Unity skeletal enable Bake Axis Conversion instead of `bake_space_transform`.
- **Unity static mesh keeps a -90° X rotation or 100 scale; rig breaks after Apply Transform** — `bake_space_transform` was off for static, or was enabled for a rig → use `unity` for static and `unity_skeletal` (Apply Transform off) for armatures; never use `bake_space_transform` on rigs or animated hierarchies.
- **Textures missing in the delivered FBX** — Unity/Unreal presets keep `path_mode="AUTO"` and do not embed textures (Roblox does) → pass `--set embed_textures=true path_mode=COPY` or deliver textures alongside and verify copies; keep image chains to supported image textures.
- **Only one animation clip exports, or a bogus clip appears** — FBX exports the active action only by default; glTF single-armature mode can pull actions driving non-exported objects → pass `--set bake_anim_use_all_actions=true` or bake clips to NLA strips with `bake_action`; read the foreign-action warning and inspect `summary.animation_names`.
- **Roblox import rejects a clip, scale, or mesh** — multiple animations per file, wrong scale mode, n-gons, multiple UV sets, or >20,000 tris → export one animation per file, use `roblox`/`roblox_gltf`, run `qa_check --profile roblox`, and don't ship manual LODs or packed ORM maps.
- **glTF material looks flat or grey after export** — procedural shaders and non-Principled setups do not export → bake to image textures feeding Principled BSDF first, confirm textures are packed/exported, and make sure normal maps use the right green-channel convention for the target.
- **Web model renders nothing or fails in the runtime** — meshopt/Draco/WebP/KTX2 decoders are missing in the loader → try preset `gltf` to isolate, add `MeshoptDecoder`/`DRACOLoader`/`KTX2Loader` and WebP/KTX2 support to the runtime, and validate with the Khronos glTF Validator; use `export_image_add_compressed_images`/`export_compressed_images_type`/`export_compressed_images_fallback` for KTX2.
- **`export_asset` warning about unapplied scale or an object not exported** — mesh scale is not 1, or the object is outside the active view layer (excluded collection/other scene) → bake scale into mesh data (`Matrix.Diagonal` transform, see [core-workflow-guide.md](core-workflow-guide.md)) and move objects into a collection that is enabled in the active view layer.
- **`--batch` puts every prop at the origin or collides filenames** — batch temporarily moves each root to the origin and names files from root names → use one combined export for world-arranged scenes, or rename roots so output names are unique; check the world bounding-box center after import with `--center`.
- **`check_export` fails with "replaces the scene" / `bpy.app.background` error** — it was called in the live GUI/MCP session → always run it through `run_in_blender.py --tool check_export` (or `blender -b`), never inside the interactive Blender MCP bridge.
- **Rest-pose check passes but deformation is wrong; `--track-vertices` fails at frame 1** — swapped weights, offset keys/root transforms, or coincident/split vertices break one-to-one tracking → compare sampled poses (`--frames`) with `--position-tol`, check `fps`/`clip_ranges`, inspect the worst frame, and fall back to the bidirectional per-frame check for coincident rest vertices.
- **`--source-objects` comparison fails on a LOD or merged export** — the tool compares exact source tris/skinned/morphs; an optimized LOD no longer matches → compare against a specification instead (`--dimensions`, `--center`, `--max-tris`, `--max-materials`) and pass skinned mesh names, not the armature name.
- **Unreal custom collision is ignored, blocks a table's underside, or is missing after import** — colliders were open/non-convex, misnamed, not in the same FBX, or exported as one oversized hull → run `collision_preflight` (`validate_collider`/`collision_report`), name colliders `(UCX|UBX|USP|UCP)_<RenderName>(?:_\d+)?`, use several simple convex hulls, and verify hull count/openings/scale in Unreal (engine import is not validated by Blender-side checks).
- **A `UCX_` collider passes a face-plane check but is still accepted/rejected wrongly** — plane testing alone accepts open, multi-part, inverted, or degenerate meshes → rely on `validate_collider`'s evaluated world-space checks (closed manifold, one component, outward winding, planar triangulated faces, convexity) and its primitive shape/scale checks for `UBX_`/`USP_`/`UCP_`.
- **Multires export contains millions of faces or baked normals do not match the cage** — viewport `levels` drives evaluated export and the bake surface, and a non-last Multires or level restore before export mismatches the cage → use `bake_export_cage` (keeps level 0 through the bake and export, requires one last Multires, one single-user material/image, Non-Color target, unlinked Principled Normal) and never re-export after it restores levels.
- **Multires or collision helper raises "choose new output paths"** — accepted outputs are never overwritten and failure evidence files are kept → supply fresh absolute paths (existing parent directories) for every retry; fix the cause instead of deleting/overwriting accepted files.
- **LOD generation raises "already exists outside this LOD chain" or refuses cleanup on a shape-key mesh** — a non-owned mesh already uses the `_LODn` name, or topology cleanup would invalidate shape keys → rename the conflicting mesh or choose another base name; skip `--cleanup` (and use a separate morph-safe workflow) for shape-key meshes.
- **LODs missing from export or silently unchanged** — LOD1+ are hidden by default and only exported when listed explicitly; planar or collapse mode can make no reduction → pass LOD names in `--objects` (or export the collection), check `warnings`, and switch mode/angles when a level does not shrink.
- **STL prints fail or come out the wrong size** — open/non-manifold geometry, flipped normals, or assumed units → run `qa_check --profile print` (closed, consistent shells, no wire/degenerate geometry), make the mesh manifold, and export with the scene modeled in millimeters since STL carries no units.
