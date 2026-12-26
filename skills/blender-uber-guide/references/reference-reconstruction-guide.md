# Reference Reconstruction Reference Guide

Scope: build a **source-locked** Blender model when a supplied reference sheet, wireframe, texture atlas, decal, or mascot/logo art is the contract — measure the source first, then build geometry to those measurements instead of generating a plausible object and decorating it. Covers the source manifest, part segmentation, wireframe/contour construction, texture-driven mesh fitting, mascot/logo orchestration, and the contour-correspondence report contract.

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract, scene inspection, and Blender 5.3 API conventions. Multi-view orthographic registration, view constraints, contour-to-mesh multi-view loops, and fit loops live in [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md); overlay metrics, repair queues, landmark gates, look calibration, and export thresholds live in [reference-validation-guide.md](reference-validation-guide.md).

## Contents

- [When to Use This Guide](#when-to-use-this-guide)
- [Pipeline at a Glance](#pipeline-at-a-glance)
- [Source Manifest Contract](#source-manifest-contract)
- [Part Segmentation Contract](#part-segmentation-contract)
- [Wireframe-to-3D Workflow](#wireframe-to-3d-workflow)
- [Texture-Driven Mesh Fitting](#texture-driven-mesh-fitting)
- [Mascot and Logo Reconstruction](#mascot-and-logo-reconstruction)
- [Contour Correspondence Report](#contour-correspondence-report)
- [Bundled Scripts and External Dependencies](#bundled-scripts-and-external-dependencies)
- [Fail-Before-Export Gate Handoff](#fail-before-export-gate-handoff)
- [Common Pitfalls](#common-pitfalls)

## When to Use This Guide

Use this guide when the reference asset is the contract and visual fidelity beats a plausible generated object.

| Situation | Go to |
|---|---|
| User supplies a template, wireframe, texture atlas, character/mascot sheet, or brand logo and says "must match the template", "fit the texture 1:1", "wrong number of visible parts", "does not look like the reference", or "compare against the template" | This guide |
| Generic object from a text description; no supplied reference is authoritative | [modeling-guide.md](modeling-guide.md) |
| Several orthographic views need registration, a shared coordinate contract, view-constraint solving, or a multi-view fit loop | [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md) |
| Model already exists; you need overlay metrics, repair queues, landmark repair, look calibration, or export gates | [reference-validation-guide.md](reference-validation-guide.md) |
| Atlas region detection and per-part UV rectangle remapping | [uv-texturing-guide.md](uv-texturing-guide.md) |

**Triggered failure mode.** When the user says the output does not match the templates/textures/wireframes, stop regular generation and enter this workflow. Repeated plausible-but-wrong renders usually mean the missing step is **reference analysis**, not another modeling iteration.

**Source-of-truth hierarchy** (higher wins):

1. **Front template / front wireframe** — primary silhouette, visible part count, face/feature positions, brand read.
2. **Texture atlas** — exact part shapes, color/material boundaries, decals, lightmap/aura intent.
3. **Side / back / top views** — depth, stacking order, thickness, backside forms. They must not change the locked front projection.
4. **User feedback** — hard constraints; promote it into validation gates.

**Canonical coordinate convention.**

- Blender's front orthographic camera looks along +Y, so the front silhouette lives in the **X/Z plane** and **Y is depth**. Convert pixel coordinates with the mapping in [Wireframe-to-3D Workflow](#wireframe-to-3d-workflow); do not mix in CAD-style XY/depth-Z conventions.
- Lock front X/Z first. Side view controls the Y/Z depth envelope only; top controls X/Y spread only; back view validates hidden/backside geometry, not the front silhouette.
- If views disagree, keep the front brand read and document the conflict. Coordinate registration and constraint solving for multiple views belong to [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md).
- A 2D rotation of a front-plane component is a rotation around **Y**: `obj.rotation_euler = (0, angle, 0)`. Rotating around Z spins an X/Z-plane mesh out of screen space.

**Source classification** (record every supplied file in the manifest):

| Class | Role |
|---|---|
| `front_template` | Hero brand image or front wireframe; canonical silhouette and part count |
| `side_view`, `back_view`, `top_view` | Orthographic depth, thickness, stacking references |
| `texture_atlas` | Basecolor/albedo atlas containing part pieces |
| `decal` | Transparent face/expression/detail layer |
| `emissive`, `roughness`, `bump`, `normal`, `lightmap` | Material maps; supplemental, not structural geometry |
| `aura` / `background` | Optional visual context, never structural body geometry unless the manifest promotes it |

## Pipeline at a Glance

```text
classify sources → reference_manifest.json → segment parts → [register multi-view]
→ front-locked contour / wireframe meshes → texture-driven boundary fit
→ per-part atlas UV fit → overlay validation (hard gates) → export → animation
```

Static reference fidelity comes before animation and beauty rendering. The 1:1 upgrade chain, in order:

| Step | Upstream cc-blender-skill skill(s) | Documented in |
|---|---|---|
| Inventory sources, write manifest and thresholds | `reference-to-3d`, `reference-analysis-validator` | This guide + [reference-validation-guide.md](reference-validation-guide.md) |
| Segment overlapping/touching parts into named masks | `source-part-segmentation` | [Part Segmentation Contract](#part-segmentation-contract) |
| Register front/side/back/top, solve view constraints, run multi-view fit loop | `orthographic-registration`, `multiview-constraint-solver`, `multiview-fit-loop`, `contour-to-mesh` | [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md) |
| Build wireframe/contour geometry in Blender | `wireframe-to-3d`, `reference-to-3d` | [Wireframe-to-3D Workflow](#wireframe-to-3d-workflow) |
| Reshape mesh boundary to match texture/atlas contours | `texture-driven-mesh-fitting` | [Texture-Driven Mesh Fitting](#texture-driven-mesh-fitting) |
| Map parts to atlas regions and UVs | `atlas-uv-fitting` | [uv-texturing-guide.md](uv-texturing-guide.md) |
| Orchestrate mascot/logo work with stop/go gates | `mascot-logo-reconstruction` | [Mascot and Logo Reconstruction](#mascot-and-logo-reconstruction) |
| Measure, repair, and gate before export | `reference-analysis-validator`, `fit-repair-optimizer`, `landmark-fit-repair`, `reference-look-calibration` | [reference-validation-guide.md](reference-validation-guide.md) |

Do not export a final asset until the validation JSON and overlay render pass the manifest thresholds.

## Source Manifest Contract

Before any Blender modeling, write `reference_manifest.json` in the asset folder:

```json
{
  "source_files": ["front.png", "atlas.png", "side.png"],
  "primary_view": "front",
  "expected_primary_parts": {"count": null, "labels": []},
  "structural_parts": [],
  "decorative_parts": [],
  "texture_regions": [],
  "validation_thresholds": {
    "front_mask_iou_min": 0.90,
    "bbox_center_tolerance_px": 12,
    "part_count_exact": true
  }
}
```

Rules:

- **Derive uncertain part counts from the source, never from guesses.** If the expected part count is unclear, run the analyzer/segmentation, show the measured candidates and the ambiguity to the user, and record the accepted count in `expected_primary_parts`.
- **Structural part invariant.** Create exactly the structural parts declared by the manifest. Background arcs, glow, aura, shadows, guide marks, and decorative rings are context/decor unless the manifest explicitly promotes them to structural geometry.
- **Promote user feedback into gates.** Every "it must have N leaves", "face slightly left", or "no glow in the GLB" becomes a threshold or expected count in the manifest.
- **Set thresholds before modeling.** The schema above follows `reference-to-3d` (example values: `front_mask_iou_min` 0.90, `bbox_center_tolerance_px` 12, `part_count_exact` true). The authoritative metric definitions and gate values live in [reference-validation-guide.md](reference-validation-guide.md#metrics-and-thresholds); record whichever values you adopt in `reference_manifest.json` so validation, repair, and look reports use the same numbers.
- **Enrich `source_files` when using the manifest compiler.** The validation guide's `reference_manifest.v1` contract adds per-file role/image records (`role_guess`, size, channels, mask mode, component counts); keep those fields alongside the manifest fields above.
- **Keep the manifest in sync.** When segmentation finds a different structure, stop and resolve the conflict in the manifest (and report it) before building geometry.

Ask for human input only after generating evidence (an overlay or a JSON ambiguity report), for example: "The analyzer finds N prominent structural components plus M faint background/decorative shapes. Should the GLB include only the structural components?"

## Part Segmentation Contract

Use segmentation before mesh construction whenever the source image contains overlapping or touching designed parts. The output is not "nice masks"; it is a **source-of-truth part inventory** that all downstream geometry must obey.

**Inputs:** source image/wireframe/decal/atlas; optional seed manifest with named parts (polygons, bboxes, seed points, HSV/color ranges); source manifest with structural/decorative/context classes and expected part count.

**Workflow:**

1. Choose the cleanest modality: `alpha`, edge, dark-line, bright-on-dark, color-band, or atlas region.
2. Extract contours and hierarchy to find candidate objects, holes, nested details, and strokes.
3. If components touch, run a distance-transform marker watershed first.
4. If watershed over- or under-splits, switch to **seeded segmentation**: create named seeds (`bbox`, `polygon`, or `seed_point` plus optional flood/HSV tolerance), save one mask per named structural part, and mark ambiguous overlaps explicitly instead of merging them.
5. Classify each mask: `structural`, `decorative`, `face_feature`, `aura_context`, or `validation_only`.
6. Route outputs: structural masks → contour mesh build (this guide; multi-view `contour-to-mesh` in [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md)); feature masks/landmarks → landmark repair in [reference-validation-guide.md](reference-validation-guide.md); atlas regions → [uv-texturing-guide.md](uv-texturing-guide.md).

**Seed manifest schema** (`source_part_seed_manifest.v1`):

```json
{
  "schema": "source_part_seed_manifest.v1",
  "image": "source.png",
  "parts": [
    {"name": "leaf_top", "class": "structural", "bbox": [120, 80, 640, 720], "mode": "non_background"},
    {"name": "face_shell", "class": "structural", "polygon": [[120, 80], [760, 80], [760, 800], [120, 800]], "mode": "polygon"}
  ]
}
```

Coordinates are placeholder pixel values; replace them with measured values.

| `mode` | Mask rule inside the part's polygon/bbox |
|---|---|
| `polygon` / `bbox` | Explicit geometry only (no thresholding) |
| `non_background` | Pixels differing from the corner-sampled background (`threshold`, default 18) |
| `dark_lines` | Dark, low-saturation pixels (`value_max` 180, `sat_max` 160) |
| `bright_on_dark` | Brighter, colored pixels (`value_min` 35, `sat_min` 25) |
| `hsv_range` | OpenCV HSV in `[hsv_min, hsv_max]` (`H` 0–179, `S`/`V` 0–255) |
| `alpha` | Alpha above `alpha_min` (default 8), when the image has an alpha channel |

Optional per-part keys from the upstream seeded-part helper: `close`, `open`, `min_area`. Relative `"image"` paths resolve against the manifest's folder.

**Output contract** (upstream cc-blender-skill schemas, not bundled):

Automatic components / watershed (`source_part_segmentation.v1`):

```json
{
  "schema": "source_part_segmentation.v1",
  "image": "source.png",
  "mode": "auto",
  "watershed": false,
  "components": [
    {"id": 0, "label": 1, "area": 1234, "bbox_px": [120, 80, 640, 720], "mask": "part_000_mask.png"}
  ]
}
```

Named seeded masks (`source_part_inventory.v1`):

```json
{
  "schema": "source_part_inventory.v1",
  "image": "source.png",
  "parts": [
    {"name": "leaf_top", "class": "structural", "mode": "non_background",
     "area_px": 1234, "bbox_px": [120, 80, 640, 720], "mask": "leaf_top_mask.png"}
  ]
}
```

`bbox_px` is `[x, y, width, height]` in pixels with inclusive `+1` width/height. Named part masks are `png` files next to the JSON report.

**Hard rules:**

- Do not infer repeated parts from symmetry; segment what the source shows.
- Do not merge overlapping components if the manifest expects separate structural meshes.
- Do not proceed to final modeling when part counts differ between source images; write a conflict report or a canonical policy and resolve it in the manifest.
- If automatic segmentation is ambiguous, write an ambiguity report and require or create manual seed rectangles/points.
- Keep stroke/line masks separate from filled-part masks; wireframe strokes are guides unless explicitly used as the contour boundary.

## Wireframe-to-3D Workflow

Converts 2D orthographic wireframe PNG line art into parametric Bezier curves and mesh geometry through `execute_blender_code`, exported as GLB. You are the orchestrator: analyze the image (optional external helper or manual measurement), emit small `bpy` chunks, then validate. Upstream analyzers are not bundled; see [Bundled Scripts and External Dependencies](#bundled-scripts-and-external-dependencies).

If you reproduce the upstream wireframe analyzer, its JSON carries `metadata.image_size`, `contours` (closed pixel polylines), and `bezier_curves` (per-contour lists of cubic segments `[P0, P1, P2, P3]` in pixels). Convert pixel points to front X/Z with `px_to_front_xz` before creating curves; never pass huge analyzer JSON blobs into `execute_blender_code` — extract the coordinate lists first.

**Prerequisites:**

1. Blender Lab MCP reachable — run the [setup-guide.md](setup-guide.md) preflight if the connection is unknown; use summary tools from [core-workflow-guide.md](core-workflow-guide.md).
2. Image input: at least one PNG, roughly ≥ 400×400 px, black-on-white or white-on-black line art. Confirm what the user actually supplied.
3. External Python deps (`opencv-python`, `numpy`, `scipy`, `Pillow`) are needed only if you reproduce the upstream image analyzers in a separate system Python.

**Decision flow:**

| Question | Options and defaults |
|---|---|
| How many views? | **Single view** → flat single-plane outline only; warn that depth must be supplied or assumed. **Front + side** → full 3D (silhouette × depth profile). **Front + side + back** → use back view for symmetry validation. Multi-view registration → [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md). |
| Detail level? | `preview`: RDP epsilon 4.0, ~1–2k tris, < 1 MB GLB. `production` (**default**): RDP epsilon 2.0, ~5–8k tris, 2–4 MB GLB. `high`: RDP epsilon 1.0, ~10–20k tris, may need Decimate to stay ≤ 15 MB. |
| Geometry type? | `wires` (frames, arms, hinges) → `bevel_depth` on curves. `surfaces` (lenses, domes) → lofted profiles or filled caps. `hybrid` (**default** for glasses-like objects) → both. |
| Real-world scale? | Use the user's dimensions if given; otherwise infer from the wireframe aspect ratio and a sensible default (for example 140 mm width for glasses, 180 mm for helmets) and confirm if not obvious. Build in metres. |

If the user just says "convert this wireframe", default to single-view auto-detect, `production`, `hybrid`, auto width; ask only when multiple interpretations are plausible.

**Line-art extraction limits.** Wireframe-to-3D produces **2D outline tracing extruded to thin curves** — a flat single-plane representation of the drawing. It does **not** produce filled surfaces between rim outlines, true 3D depth from one view, volumetric multi-view reconstruction, sub-features absent from the input lines (nose pads, articulated hinges), or production-quality materials. Plan the chain from the start:

| Step | Guide | What it adds |
|---|---|---|
| 1. Wireframe outline | This guide | Curves/meshes from traced contours — foundation, not the deliverable |
| 2. Filled surfaces and 3D detail | [modeling-guide.md](modeling-guide.md) | Filled lens discs, temple arms, depth not in the wireframe |
| 3. Materials | [materials-guide.md](materials-guide.md) | Production PBR materials, decals, textures |
| 4. Lighting | [lighting-guide.md](lighting-guide.md) | Product-shot lighting setup |
| 5. Cameras | [cameras-guide.md](cameras-guide.md) | Lens/framing for the hero view |
| 6. Rendering | [rendering-guide.md](rendering-guide.md) | Final render settings |
| 7. Export | [export-optimization-guide.md](export-optimization-guide.md) | Engine budgets and export presets |

### Correction Mode (Reference/Texture-Driven Subjects)

When feedback says the model does not match the reference/texture, stop the primitive-generation loop and enforce this order:

1. **Count visible design parts first** from the texture/wireframe and write the count into notes/`result` before modeling. Never infer a radial or repeated count from symmetry; the source manifest count is the contract.
2. **Front view is canonical.** Create a reference plane or image empty in the same front orthographic camera used for validation. Align scale, centerline, and bounding circle before adding depth.
3. **Trace 2D silhouettes in front-view X/Z first** and build mesh surfaces from those silhouettes. Do not place generic ellipses and then try to texture them.
4. **Lock the front projection.** Add depth only along Y after the front silhouette matches. Side/back views refine thickness and stacking but must not alter the front outline.
5. **Use Project-from-View-style UVs** for any texture meant to match the front drawing; one front-facing surface maps 1:1 to its texture crop.
6. **Render overlay validation**: reference behind/over the model plus a checklist of expected count, actual object count, face position, outer silhouette bounds, and side/back depth.
7. If an iteration repeats the same error twice, write a short durable note about the failure before trying again.

For repeated motif subjects, create exactly the primary structural components declared by the manifest, name them by source-visible position or semantic role, and validate the count before export.

### bpy Build Patterns (Blender 5.3)

**Pixel → front X/Z conversion** (uniform scale around the measured object bbox; image Y points down, world Z points up):

```python
def px_to_front_xz(px, py, bbox_cx, bbox_cy, bbox_width_px, world_width_m, y_depth=0.0):
    """Top-left image pixel -> front-view X/Z world metres (Y is depth)."""
    scale = world_width_m / bbox_width_px
    return ((px - bbox_cx) * scale, y_depth, (bbox_cy - py) * scale)
```

Use the measured object's mask bbox center/width rather than the raw image size when the sheet has margins. Aspect ratio stays uniform.

**Front reference plane** (image/texture plane locked to the front camera; prefix `REF-` and keep it out of export and normal renders):

```python
import bpy

def create_reference_plane(name, image_path, width, height, y=0.2, opacity=0.35):
    img = bpy.data.images.load(image_path, check_existing=True)
    mat = bpy.data.materials.new("MAT-" + name)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        raise RuntimeError("Principled BSDF node not found")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = img
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    mul = nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = opacity
    links.new(tex.outputs["Alpha"], mul.inputs[0])
    links.new(mul.outputs[0], bsdf.inputs["Alpha"])
    mat.surface_render_method = "BLENDED"      # EEVEE 5.3 alpha blending
    verts = [(-width / 2, y, -height / 2), (width / 2, y, -height / 2),
             (width / 2, y, height / 2), (-width / 2, y, height / 2)]
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.update()
    uv = mesh.uv_layers.new(name="UV")
    for li, uvco in zip(mesh.polygons[0].loop_indices, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[li].uv = uvco
    obj = bpy.data.objects.new("REF-" + name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    obj.hide_render = True                     # unhide only for overlay renders
    return obj
```

Blender's built-in Image Empty (`empty_display_type = 'IMAGE'`) is an alternative blueprint object; a `REF-` plane gives explicit size and UV control.

**Filled front-locked contour mesh** from an ordered closed contour (front X/Z, front-projected UVs, recorded boundary loop for later fitting):

```python
import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

def make_contour_mesh(name, points_xz, y_depth=0.0):
    """Planar filled silhouette in X/Z from an ordered closed contour."""
    pts = list(points_xz)
    tris = tessellate_polygon([[Vector((x, z)) for x, z in pts]])
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata([(x, y_depth, z) for x, z in pts], [], tris)
    mesh.update()
    u0, u1 = min(x for x, _ in pts), max(x for x, _ in pts)
    v0, v1 = min(z for _, z in pts), max(z for _, z in pts)
    uv = mesh.uv_layers.new(name="UV")
    for loop in mesh.loops:
        co = mesh.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = ((co.x - u0) / max(u1 - u0, 1e-9),
                                  (co.z - v0) / max(v1 - v0, 1e-9))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj["boundary_loop"] = list(range(len(pts)))   # ordered boundary vertex indices
    return obj
```

Do not radial-duplicate a mascot unless the reference is truly radial; dedupe consecutive identical contour points before tessellation. The recorded `boundary_loop` assumes that ordered, duplicate-free input; after any topology change (for example applying a Subdivision Surface), re-record it with `record_boundary_loop(obj)` before fitting — see [Texture-Driven Mesh Fitting](#texture-driven-mesh-fitting). Add shallow Y depth/crown only after the front silhouette is locked (Solidify or post-lock vertex offsets), never before.

**Wire curves from traced contours, then convert to mesh:**

```python
import bpy

def make_bezier_curve(name, points_xz, y_depth=0.0, bevel=0.0005, cyclic=False):
    curve = bpy.data.curves.new(name, type="CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 16
    curve.bevel_depth = bevel          # wire thickness in metres
    curve.use_fill_caps = True
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points_xz) - 1)
    for bp, (x, z) in zip(spline.bezier_points, points_xz):
        bp.co = (x, y_depth, z)        # Blender 5.3: 3-component control point
        bp.handle_left_type = "AUTO"
        bp.handle_right_type = "AUTO"
    spline.use_cyclic_u = cyclic
    return obj

def curve_to_mesh(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    mesh_obj = bpy.context.view_layer.objects.active
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0001)
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth()
    return {"object": mesh_obj.name, "verts": len(mesh_obj.data.vertices),
            "polys": len(mesh_obj.data.polygons)}
```

Curve tuning: `resolution_u` 12–24 (raise to 24–32 if the converted mesh has holes or faceting); handle types `AUTO` for smooth curves, `ALIGNED` when you supply explicit handle positions, `FREE` only for intentional sharp corners; `bevel_depth` 0.0005–0.001 m for thin wires; closed outlines need `use_cyclic_u = True`. Call from `execute_blender_code` in small chunks: each call gets a fresh Python namespace, while `bpy.data` persists, so re-import and look objects up by name.

**Principled PBR material, selection-scoped GLB export, and Decimate fallback:**

```python
import bpy, os

def make_principled_material(name, base_color, metallic=0.0, roughness=0.5, ior=1.5):
    mat = bpy.data.materials.new(name)     # 5.3: node tree exists; use_nodes is a no-op
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        raise RuntimeError("Principled BSDF node not found in " + name)
    for socket, value in (("Base Color", base_color), ("Metallic", metallic),
                          ("Roughness", roughness), ("IOR", ior)):
        inp = bsdf.inputs.get(socket)
        if inp is None:
            raise RuntimeError("Missing Principled input: " + socket)
        inp.default_value = value
    return mat

def assign_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)

def export_glb(filepath, objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_animations=False,
        export_cameras=False,
        export_lights=False,
    )
    size_mb = os.path.getsize(filepath) / (1024 * 1024)
    return {"filepath": filepath, "size_mb": round(size_mb, 2), "under_15mb": size_mb <= 15.0}
```

Default material presets unless the user specifies: `MAT-frame_metal` `(0.08, 0.08, 0.10, 1.0)`, metallic 1.0, roughness 0.25; `MAT-lens_mirror` `(0.05, 0.08, 0.15, 1.0)`, metallic 0.8, roughness 0.05, IOR 1.5; `MAT-pad_silicone` `(0.65, 0.63, 0.60, 1.0)`, metallic 0.0, roughness 0.7. Only Principled BSDF nodes export cleanly to glTF; no procedural nodes. Export constraints: GLB embedded only (single file, no sidecar `.bin` or external texture URIs), PNG textures ≤ 1024×1024, no Draco or KTX2 compression, no bone animations, file ≤ 15 MB hard cap (≤ 8 MB ideal), per-part triangle cap 30,000 with the detail-level targets above.

If the GLB exceeds 15 MB, apply Decimate and re-export:

```python
import bpy

obj = bpy.data.objects["GEO-frame"]
mod = obj.modifiers.new(name="Decimate", type="DECIMATE")
mod.ratio = 0.7
bpy.context.view_layer.objects.active = obj
bpy.ops.object.modifier_apply(modifier=mod.name)
result = {"object": obj.name, "verts": len(obj.data.vertices)}
```

**Error recovery:**

| Symptom | Likely cause | Fix |
|---|---|---|
| `execute_blender_code` returns `status: "error"` | Bad Python in the chunk, or a top-level `return` | Read the traceback; re-emit smaller chunks; assign `result` (never `return`) |
| Variables undefined in the next call | Each call gets a fresh namespace | Re-import modules and look up objects via `bpy.data.objects["name"]` |
| Analyzer outputs 0 contours | Low-contrast image | Raise Gaussian smoothing and lower Canny thresholds in the analyzer's `process()` call (`gaussian_kernel`, `canny_threshold1`/`canny_threshold2`), or preprocess a cleaner mask |
| Asymmetric paired parts | Drawing is asymmetric, or contour detection differed | Warn the user; do not auto-mirror unless asked |
| GLB too large | High poly count or embedded textures | Apply Decimate (ratio 0.6–0.8); reduce texture size; re-export |
| Mesh has holes / faceting | Curve tessellation too low | Raise `resolution_u` to 24–32 and re-convert |
| Material missing in GLB | Non-Principled nodes used | Rebuild with Principled BSDF only |
| Decimate modifier throws on an option | A stale tutorial keyword was used | In 5.3 set `ratio` (plus `decimate_type` if needed); `use_collapse_degenerate` is not a 5.3 Decimate property |

## Texture-Driven Mesh Fitting

This fixes the common failure where a texture is mapped correctly but the mesh silhouette underneath is wrong. **The mesh adapts to the source contour; the texture is not stretched to hide a wrong mesh.**

**Preconditions:**

- Structural parts are segmented ([Part Segmentation Contract](#part-segmentation-contract)).
- Each part has a contour/mask and, if textured, an atlas region ([uv-texturing-guide.md](uv-texturing-guide.md)).
- The object is source-locked in front X/Z before depth is added.
- Canonical view policy is resolved ([multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md)) if views conflict.

**Workflow:**

1. Extract the source contour from the texture/wireframe/mask region (ordered points in front X/Z).
2. Extract the current mesh boundary in the same projected X/Z space.
3. Build ordered contour correspondence by arc length, named landmarks, or seam/control points.
4. Move boundary vertices to the source contour positions.
5. Move interior vertices by smooth interpolation, piecewise-affine warp, or thin-plate-spline deformation.
6. Preserve UV parameterization by keeping loop UVs untouched and optionally remapping local 0–1 coordinates into the atlas rectangle.
7. Re-render the overlay; do not proceed to look-dev until the texture-region silhouette passes.

**bpy recipe** — boundary fit + harmonic interior relaxation, UVs preserved:

```python
import bpy
from mathutils import Vector

def resample_closed(points_xz, n):
    """Resample a closed 2D polyline to n points at equal arc length."""
    pts = [Vector((x, z)) for x, z in points_xz]
    seg = [(pts[(i + 1) % len(pts)] - pts[i]).length for i in range(len(pts))]
    total = sum(seg)
    if total <= 1e-9:
        raise RuntimeError("degenerate contour")
    out, acc, i = [], 0.0, 0
    for k in range(n):
        target = total * k / n
        while i < len(seg) - 1 and acc + seg[i] < target:
            acc += seg[i]
            i += 1
        t = (target - acc) / max(seg[i], 1e-9)
        out.append(pts[i].lerp(pts[(i + 1) % len(pts)], t))
    return out

def boundary_loop_from_edges(obj):
    """Return the mesh's single closed boundary loop as ordered vertex indices."""
    edge_faces = {}
    for poly in obj.data.polygons:
        vs = list(poly.vertices)
        for a, b in zip(vs, vs[1:] + vs[:1]):
            key = (min(a, b), max(a, b))
            edge_faces[key] = edge_faces.get(key, 0) + 1
    boundary = [key for key, count in edge_faces.items() if count == 1]
    if not boundary:
        raise RuntimeError(f"{obj.name}: no boundary edges")
    adj = {}
    for a, b in boundary:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    if any(len(ns) != 2 for ns in adj.values()):
        raise RuntimeError(f"{obj.name}: boundary is not one simple closed loop")
    start = min(adj)
    loop, prev, cur = [start], None, start
    while True:
        nxt = [v for v in adj[cur] if v != prev][0]
        if nxt == start:
            break
        loop.append(nxt)
        prev, cur = cur, nxt
        if len(loop) > len(adj):
            raise RuntimeError(f"{obj.name}: boundary loop does not close")
    if len(loop) != len(adj):
        raise RuntimeError(f"{obj.name}: multiple boundary loops; split the part first")
    return loop

def record_boundary_loop(obj):
    """Store the current true boundary loop on the object (call after topology changes)."""
    obj["boundary_loop"] = boundary_loop_from_edges(obj)
    return list(obj["boundary_loop"])

def _is_cyclic_order(a, b):
    return len(a) == len(b) and any(a[i:] + a[:i] == b for i in range(len(a)))

def validate_boundary_loop(obj, loop):
    """Refuse stale, mis-ordered, or non-boundary index lists before fitting."""
    actual = boundary_loop_from_edges(obj)
    if len(loop) != len(actual) or set(loop) != set(actual):
        raise RuntimeError(
            f"{obj.name}: boundary_loop is stale ({len(loop)} recorded vs {len(actual)} actual); "
            "call record_boundary_loop(obj) after topology changes")
    if not (_is_cyclic_order(loop, actual) or _is_cyclic_order(loop, actual[::-1])):
        raise RuntimeError(f"{obj.name}: boundary_loop order does not follow the mesh boundary; "
                           "call record_boundary_loop(obj)")

def fit_boundary_to_contour(obj, source_xz, iterations=50):
    """Fit the recorded boundary loop to source_xz (X/Z); relax interior; keep UVs."""
    if "boundary_loop" not in obj:
        raise RuntimeError(f"{obj.name}: no boundary_loop recorded; call record_boundary_loop(obj)")
    loop = list(obj["boundary_loop"])
    validate_boundary_loop(obj, loop)
    src = resample_closed(source_xz, len(loop))
    mesh = obj.data
    for vi, p in zip(loop, src):
        co = mesh.vertices[vi].co.copy()
        co.x, co.z = p.x, p.y       # front silhouette is X/Z; Y depth untouched
        mesh.vertices[vi].co = co
    neighbors = {i: set() for i in range(len(mesh.vertices))}
    for poly in mesh.polygons:
        vs = list(poly.vertices)
        for a, b in zip(vs, vs[1:] + vs[:1]):
            neighbors[a].add(b)
            neighbors[b].add(a)
    pinned = set(loop)
    for _ in range(iterations):
        moved = {}
        for i, ns in neighbors.items():
            if i in pinned or not ns:
                continue
            moved[i] = sum((mesh.vertices[j].co for j in ns), Vector()) / len(ns)
        for i, co in moved.items():
            mesh.vertices[i].co = co
    mesh.update()
    return {"object": obj.name, "boundary_verts": len(loop), "samples": len(src)}
```

- **Correspondence start point matters.** `resample_closed` starts at `source_xz[0]` and `fit_boundary_to_contour` maps it to the first vertex of `boundary_loop`. Rotate the source list so index 0 is the same landmark as the loop's first vertex (for example the topmost point or a named seam point) before fitting. After `record_boundary_loop(obj)`, re-check the loop's start vertex and direction against the source contour (the recorded loop starts at the lowest boundary vertex index). If the source contour winds opposite to the mesh boundary loop, reverse `source_xz` (for example `source_xz = source_xz[::-1]`) before fitting — opposite winding twists the boundary through `resample_closed`.
- **Interior vertices and topology changes:** `make_contour_mesh` produces a triangulated polygon with boundary vertices only; the relaxation loop is a no-op there and boundary motion simply reshapes the flat part. For smooth interior deformation, give the part interior topology first (for example apply a level-1 Subdivision Surface to the flat part or add a grid fill), then call `record_boundary_loop(obj)` so `obj["boundary_loop"]` is re-derived from the actual mesh boundary edges. Subdivision splits boundary edges and adds boundary vertices (the 4-point square's true boundary vertex set becomes `{0, 1, 2, 3, 5, 6, 7, 8}`, recorded in mesh-edge traversal order), so the original `list(range(4))` is stale; `fit_boundary_to_contour` validates the recorded loop's length, vertex set, and cyclic order against the live mesh and refuses to move vertices on a mismatch. Every actual boundary vertex stays pinned while interior vertices relax.
- **UV retention:** loop UVs are never rewritten here, so the original front-projected local coordinates still map the same crop to the reshaped surface. Remapping local UVs into an atlas rectangle is a separate step in [uv-texturing-guide.md](uv-texturing-guide.md).
- **Depth comes last:** boundary fitting happens before side-depth/crown deformation. Depth may move Y and inner vertices but must not alter the front silhouette.

**Acceptance gates** (evaluated with the overlay pipeline in [reference-validation-guide.md](reference-validation-guide.md)):

- Per-part source vs product bbox center and size within tolerance.
- Boundary maximum sample error below tolerance after normalization (use the contour-correspondence report below).
- Texture atlas region does not visibly bleed outside the fitted mesh in front view.
- Named landmarks (`leaf_tip`, `base_left`, `base_right`, `face_corner`, …) pass the landmark gates in [reference-validation-guide.md](reference-validation-guide.md).

**Hard rules:**

- If a texture crop has a different silhouette than the mesh, reshape the mesh first.
- Do not use global UV stretching to hide a geometry mismatch.
- Boundary fitting must happen before side-depth/crown deformation.
- Do not tune material or light to compensate for geometry/UV misfit.
- Supplemental maps (roughness, bump, normal, emission, lightmap) are not connected blindly: verify they share the basecolor UV layout and contain no aura dots/guide marks outside the part before wiring them; see [uv-texturing-guide.md](uv-texturing-guide.md).
- Front-facing hero surfaces use front-projected UVs from their bounds or exact atlas region; side/back surfaces use their own UV islands, procedural fill, or baked colors. Alpha decals need transparent (alpha-connected) materials with no black backing planes. Lightmaps are optional realtime helpers and are not connected as emission unless the user specifies it.

## Mascot and Logo Reconstruction

Top-level orchestrator for 1:1 brand mascot, logo, avatar, and stylized flat-character reconstruction. It chains the specialized stages and enforces stop/go gates.

**Canonical source policy first.** When multiple source types or repeated validation failures are present, resolve one canonical policy in the manifest before modeling — source-of-truth hierarchy, part counts, and thresholds — so reconstruction, UV, repair, lighting, export, and animation work against the same contract instead of conflicting.

**Skill chain (mapped to this skill):**

1. Source inventory, manifest, part counts, masks → [Source Manifest Contract](#source-manifest-contract) + [reference-validation-guide.md](reference-validation-guide.md).
2. Shared front/side/back/top coordinate contract → [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md).
3. Structural meshes from measured silhouettes → [Wireframe-to-3D Workflow](#wireframe-to-3d-workflow) and multi-view `contour-to-mesh` in [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md).
4. Per-part texture/UV fitting → [Texture-Driven Mesh Fitting](#texture-driven-mesh-fitting) + [uv-texturing-guide.md](uv-texturing-guide.md).
5. Materials/lighting only after geometry and UVs pass → [materials-guide.md](materials-guide.md), [lighting-guide.md](lighting-guide.md).
6. Overlay gates again before export → [reference-validation-guide.md](reference-validation-guide.md).
7. Export only after gates pass → [export-optimization-guide.md](export-optimization-guide.md).
8. Animation only after the static model is accepted → [animation-guide.md](animation-guide.md).

**Non-negotiable order:** `measure → manifest → contour meshes → depth registration → UV fit → overlay validation → export → animation`.

**Hard gates:**

- Expected structural part count equals Blender scene/export structural part count.
- Front silhouette overlay passes threshold.
- Face/feature landmarks pass tolerance.
- Side/back/top renders match their registered envelopes.
- Texture atlas regions are mapped per part.
- Optional aura/background is separated from the base structural GLB.

**Modeling guidance:**

- Treat mascots/logos as designed symbols, not natural objects. Symmetry is not guaranteed; do not infer hidden leaves/petals from radial math.
- Avoid primitive-first construction when a silhouette exists: build each visible structural part from measured front X/Z contours before adding Y depth and crown.
- For each structural part: convert the 2D contour to front X/Z, fill/grid the interior, assign Project-from-View-style UVs from front X/Z bounds (or the exact atlas region), then add only shallow Y-depth/crown/extrusion.
- Use semantic names: `GEO-` prefix, snake_case base name, `.L`/`.R`/`.C` suffix (for example `GEO-subject_face_shell.L`, `GEO-subject_leaf_top_003`, `MAT-frame_metal`). Put generated geometry in an isolated collection so the output can be undone or inspected as a unit.
- Do not map a whole composite/rosette atlas region onto every individual part unless the mesh is a single rosette sheet; see [uv-texturing-guide.md](uv-texturing-guide.md).

**Front-plane rotation rule:** 2D component orientation in the front view rotates around **Y** — `rotation_euler = (0, angle, 0)`. Z rotation spins X/Z-plane meshes out of screen space.

**Output contract** — every final reconstruction folder should contain:

- `reference_manifest.json`
- `source_analysis/*.json` (measured components, masks, landmarks)
- `registration_report.json` (when multi-view registration ran)
- `atlas_regions.json` (when textures were mapped)
- `validation/front_mask_validation.json` and `validation/front_overlay_reference.png`
- named `.blend`, base `.glb`, and optional aura/context `.glb`
- `BUILD_NOTES.md` with pass/fail gates

## Contour Correspondence Report

The upstream cc-blender-skill helper `contour_correspondence_report.py` compares one source mask and one product/render mask and reports both bboxes, the mean sampled contour delta, the maximum sample error, and per-sample deltas. **It is not bundled with this skill** because it imports `cv2` and `numpy`. Treat it as an external optional-dependency recipe: run it with a separate system Python that has those packages installed, never inside Blender's Python.

**CLI (external script; not a bundled path):**

```bash
python contour_correspondence_report.py \
  --source-mask source_mask.png \
  --product-mask render_mask.png \
  --out validation/contour_correspondence.json \
  --samples 64
```

| Flag | Required | Default | Meaning |
|---|---|---|---|
| `--source-mask` | yes | — | Source/reference silhouette mask image |
| `--product-mask` | yes | — | Product/render silhouette mask in the same projected space |
| `--out` | yes | — | Output JSON path (parent directories created) |
| `--samples` | no | 64 | Uniform arc-length samples per contour |

**Behavior:**

- Mask extraction: a 4-channel image uses `alpha > 8`; otherwise the image is converted to grayscale and Otsu-thresholded (`THRESH_BINARY + THRESH_OTSU`).
- Contour: external contours only (`RETR_EXTERNAL`), keeping the largest by contour area. Missing contours on either mask exit with `missing contour`.
- `bbox`: pixel `[x, y, w, h]` with `w = xmax - xmin + 1`, `h = ymax - ymin + 1`.
- Sampling: each closed contour is resampled to `--samples` points at equal arc length from the contour's first traced pixel (endpoint excluded). Each delta is `product - source`; `mean_delta_px` averages the x/y deltas and `max_sample_error_px` is the maximum Euclidean sample delta.
- Stdout prints a compact summary JSON `{"mean_delta_px": [dx, dy], "max_sample_error_px": ...}`.

**Output JSON schema (`contour_correspondence_report.v1`):**

```json
{
  "schema": "contour_correspondence_report.v1",
  "source_mask": "source_mask.png",
  "product_mask": "render_mask.png",
  "samples": 64,
  "source_bbox": [120, 80, 640, 720],
  "product_bbox": [122, 82, 638, 718],
  "mean_delta_px": [0.5, -0.25],
  "max_sample_error_px": 6.25,
  "sample_deltas_px": [[1.0, 0.0], [0.75, -0.5]]
}
```

`sample_deltas_px` has `--samples` entries (abbreviated in the example), each `[dx, dy]` in pixels.

**Contract and limits:**

- Feed it same-size, same-crop **flat silhouette masks** of matching modality. A wireframe edge mask compared against a shaded beauty render, or masks at different resolutions/crops, gives misleading deltas; render a flat matte/silhouette pass first.
- Correspondence is uniform arc length from each contour's first traced pixel, so matching orientation and start point are assumed. If `max_sample_error_px` is large while bboxes agree, check start-point/rotation mismatch before moving vertices; rotate the source list to a named landmark or use seam/control points for orientation-sensitive parts.
- Use `mean_delta_px` direction to move the boundary, but gate on `max_sample_error_px` and bbox deltas rather than mean delta alone. Map the tolerances through the manifest thresholds and [reference-validation-guide.md](reference-validation-guide.md).

## Bundled Scripts and External Dependencies

The reconstruction workflow itself is emitted as `bpy` code through `execute_blender_code`; no dedicated reconstruction script is bundled. These bundled helpers support the surrounding checks and export:

| Bundled script | Invocation | Use |
|---|---|---|
| `../scripts/scene_audit.py` | `scene_audit.run(objects=["GEO-hero_body"])`; headless `python ../scripts/run_in_blender.py --tool scene_audit -- --help` | Read-only audit of units, transforms, naming (`REF-` planes, default names), collections, materials, image paths. `fix=["purge"]` recursively deletes unused data — use only for an approved cleanup on a copy (see [core-workflow-guide.md](core-workflow-guide.md)) |
| `../scripts/export_asset.py` | `export_asset.run(preset="gltf", objects=["GEO-hero_body"], out="//export/hero.glb")` | Selection-scoped GLB export plus parsed GLB summary |
| `../scripts/check_export.py` | `python ../scripts/run_in_blender.py --tool check_export -- --file export/hero.glb --require uv materials --names GEO-hero_body --max-tris 30000` | **Background-only** re-import check of the delivered file; raises if called in the live GUI |
| `../scripts/qa_check.py` | `qa_check.run(objects=["GEO-hero_body"], profile="game")` | Mesh QA: z-fighting, floating parts, normals, topology, UVs, materials |
| `../scripts/mesh_stats.py` | `mesh_stats.run(objects=["GEO-hero_body"], budget="web")` | Triangle, material, and texture budgets versus a platform budget |

Call bundled scripts from MCP code as `sys.path.insert(0, r"<skill-dir>/scripts"); import <name>; result = <name>.run(**kwargs)` (each `run()` returns a schema dict), or headless as `python ../scripts/run_in_blender.py --tool <name> -- ...`. Offline helpers live in `../scripts/analysis/`: in this stack, `atlas_region_mapper.py` belongs to [uv-texturing-guide.md](uv-texturing-guide.md), `view_constraint_report.py` to [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md), and `fit_repair_queue.py` / `landmark_fit_report.py` to [reference-validation-guide.md](reference-validation-guide.md).

**Optional external Python dependencies.** Only if you reproduce the unvendored upstream image-analysis helpers (the template analyzer, wireframe analyzer, mask segmenters, silhouette validator, and the contour-correspondence report) do you need `opencv-python`, `numpy`, `scipy`, and `Pillow` — install them in a separate system Python (`python -m pip install opencv-python numpy scipy Pillow`). Do not install or import these inside Blender's Python: Blender 5.3 bundles `numpy` but not OpenCV, Pillow, or SciPy. Without them, the inline contracts, manual measurement, and bpy-side geometry checks in this guide remain fully usable. Upstream script filenames (`template_analyzer.py`, `wireframe_analyzer.py`, `segment_source_parts.py`, `seeded_part_masks.py`, `silhouette_validator.py`, `contour_correspondence_report.py`) are referenced for provenance only; none is vendored here.

## Fail-Before-Export Gate Handoff

Before exporting, hand off to [reference-validation-guide.md](reference-validation-guide.md) for the full gate ladder (manifest → masks/overlays → geometry metrics → landmark gates → look calibration) and the repair queue. Set `asset_dir` to the reconstruction folder and set `front_projection_locked = True` only after visually checking the front X/Z overlay against the reference. The snippet assumes structural parts carry the `GEO-` prefix while `REF-` reference planes, aura/context, and validation-only helpers use other prefixes; it derives `front_locked` from `front_projection_locked`, a front orthographic camera looking along +Y, and an existing `REF-` plate, derives `reference_overlay_rendered` and IoU from the validation files instead of assuming pass values, returns the checklist via `result`, and raises with every failed gate:

```python
import bpy, json, os
from mathutils import Vector

asset_dir = r"<asset-folder>"        # folder holding reference_manifest.json and validation/
front_projection_locked = False      # explicit input: set True only after checking the front X/Z overlay
with open(os.path.join(asset_dir, "reference_manifest.json"), encoding="utf-8") as fh:
    manifest = json.load(fh)
manifest_count = manifest["expected_primary_parts"]["count"]
iou_min = manifest["validation_thresholds"]["front_mask_iou_min"]
if not isinstance(manifest_count, int) or isinstance(manifest_count, bool):
    raise RuntimeError("Manifest expected_primary_parts.count is not set; refusing export")
scene = bpy.context.scene
structural = [o for o in scene.objects
              if o.type == "MESH" and o.name.startswith("GEO-")]
ref_objects = [o for o in scene.objects if o.name.startswith("REF-")]
ref_planes_in_render = [o.name for o in ref_objects if not o.hide_render]
def is_front_ortho(cam):
    if cam.type != "CAMERA" or cam.data.type != "ORTHO":
        return False
    view_dir = cam.matrix_world.to_quaternion() @ Vector((0.0, 0.0, -1.0))
    return view_dir.y > 0.999             # front camera looks along +Y
front_camera = next((o for o in scene.objects if is_front_ortho(o)), None)
front_locked = bool(front_projection_locked and front_camera is not None and ref_objects)
validation_dir = os.path.join(asset_dir, "validation")
overlay_path = os.path.join(validation_dir, "front_overlay_reference.png")
mask_report_path = os.path.join(validation_dir, "front_mask_validation.json")
missing_artifacts = [p for p in (overlay_path, mask_report_path)
                     if not os.path.isfile(p) or os.path.getsize(p) == 0]
reference_overlay_rendered = os.path.isfile(overlay_path) and os.path.getsize(overlay_path) > 0
front_iou = None
if os.path.isfile(mask_report_path) and os.path.getsize(mask_report_path) > 0:
    with open(mask_report_path, encoding="utf-8") as fh:
        front_iou = json.load(fh).get("iou")
front_iou_pass = (isinstance(front_iou, (int, float)) and not isinstance(front_iou, bool)
                  and front_iou >= iou_min)
result = {
    "expected_primary_parts": manifest_count,
    "actual_primary_parts": len(structural),
    "front_camera": front_camera.name if front_camera is not None else None,
    "front_locked": front_locked,
    "ref_objects": [o.name for o in ref_objects],
    "ref_planes_in_render": ref_planes_in_render,
    "missing_validation_artifacts": missing_artifacts,
    "reference_overlay_rendered": reference_overlay_rendered,
    "front_iou": front_iou,
    "front_iou_min": iou_min,
}
failures = []
if len(structural) != manifest_count:
    failures.append(f"part count {len(structural)} != manifest {manifest_count}")
if not front_locked:
    failures.append("front projection not locked (needs front_projection_locked=True, front ortho camera, REF- plate)")
if ref_planes_in_render:
    failures.append("REF- objects visible in render: " + ", ".join(ref_planes_in_render))
if missing_artifacts:
    failures.append("missing/empty validation artifacts: " + ", ".join(missing_artifacts))
if not front_iou_pass:
    failures.append(f"front mask IoU {front_iou!r} < {iou_min}")
if failures:
    raise RuntimeError("Refusing export: " + "; ".join(failures))
```

Refuse final export if any of these is true:

- primary structural part count differs from the manifest (`part_count_exact`);
- front-mask IoU is below `front_mask_iou_min`;
- face/feature centroid or landmark is outside tolerance;
- optional aura/decorations, `REF-` planes, or validation-only objects are in the base GLB;
- texture-region silhouette still bleeds or the overlay validation JSON is missing/stale.

Required evidence artifacts before export: `validation/front_mask_validation.json`, `validation/front_overlay_reference.png`, `front_preview.png`, `side_preview.png`, `back_preview.png`, `top_preview.png`, `reference_manifest.json`, and `BUILD_NOTES.md` with pass/fail gates. After gates pass, export via [export-optimization-guide.md](export-optimization-guide.md) or `export_asset.py`, then verify the delivered file with `check_export.py` (headless). Animation starts only after the static model is accepted ([animation-guide.md](animation-guide.md)).

## Common Pitfalls

- **Primitive-first rebuild keeps looking "close but wrong"** — generic ellipses/primitives are placed from memory and then decorated or textured without measuring the source → stop and write `reference_manifest.json`, count visible parts, trace front X/Z contours from the source, and gate on overlays.
- **Another modeling pass is attempted after "does not match the reference" feedback** — the missing step is reference analysis, not another plausible iteration → switch to this workflow; if an iteration repeats the same error twice, record a durable note before trying again.
- **Wrong silhouette assumptions (radial symmetry, assumed N petals, mirrored halves, inferred hidden parts)** — mascots and logos are designed symbols with intentional asymmetry, occlusion, and a fixed visible part count → segment and count only what the source shows; create exactly the manifest's structural parts; never infer repeated parts from symmetry.
- **Missing source lock** — modeling starts without a manifest, thresholds, or a locked front orthographic reference, leaving no canonical measurement → write the manifest first, place a `REF-` reference plane in the validation front camera, and lock X/Z before adding depth.
- **Overlay treated as surface** — reference planes, aura, glow, shadows, guide marks, decorative rings, or atlas preview sheets end up as geometry or inside the base GLB → name reference objects `REF-`, set `hide_render = True` outside overlay checks, keep aura/context in a separate `.glb`, and exclude both from the structural export.
- **Front-plane parts spin out of view** — a 2D rotation is applied around Z → the front camera looks along +Y and the silhouette lives in X/Z, so front-plane rotation is around Y: `rotation_euler = (0, angle, 0)`.
- **Wireframe extraction mistaken for the deliverable or a full 3D model** — the traced outline is flat in depth, with no filled surfaces, hidden sub-features, volumetric multi-view shape, or production materials → treat it as the foundation and chain modeling, materials, lighting, cameras, and rendering; supply depth from side-view reference.
- **Touching parts get merged or part counts disagree between source images** — connected components alone cannot preserve named part identity → classify masks, try distance-transform watershed then seeded masks, mark ambiguous overlaps explicitly, and write a conflict report instead of modeling when counts disagree.
- **Stroke/line masks are used as filled silhouettes** — wireframe strokes are guides, not boundaries → keep stroke masks separate from filled-part masks unless the stroke is explicitly the contour boundary.
- **Texture looks off because the mesh underneath is wrong** — the crop silhouette differs from the mesh → reshape the boundary to the source contour before look-dev; never stretch UVs globally or tune material/light to hide the mismatch.
- **Contour-correspondence deltas look terrible despite matching bboxes** — masks differ in crop, resolution, or modality, or arc-length sampling starts at a different traced pixel/orientation → compare same-size flat silhouette masks with matching orientation; check start point/registration before moving vertices; anchor orientation-sensitive parts with named landmarks.
- **A wireframe edge mask is compared against a shaded beauty render** — different modalities give misleading IoU/deltas → render a flat silhouette/matte pass or compare edge-to-edge; compare like with like.
- **Contour fill collapses or produces holes** — consecutive duplicate contour points (degenerate input to `tessellate_polygon`) or low curve tessellation / missing fill caps → dedupe consecutive points, raise `resolution_u` to 24–32, set `use_fill_caps = True` on beveled curves, and validate boundary order before filling.
- **Curve control-point code errors or warps shapes** — writing a 4-component homogeneous `co` or leaving fresh points with undefined handles → Blender 5.3 `co` is a 3-vector; set `AUTO` handles (or `ALIGNED` with explicit handles) after assigning `co`, and set `use_cyclic_u = True` for closed contours.
- **Material missing from the GLB or reference/alpha surfaces render opaque** — non-Principled nodes do not export, and old material transparency flags are not 5.3 conventions → use the existing node tree's Principled BSDF with explicit `.inputs.get(...)` checks, flat PBR colors or baked PNGs ≤ 1024, and `mat.surface_render_method = "BLENDED"` with image alpha for transparent reference planes/decals; assign via `materials.clear()` + `materials.append(mat)`.
- **GLB export rejects keywords or exceeds budget** — stale exporter option names or over-tessellated curves and large textures → use `export_texcoords`, `export_normals`, `export_materials="EXPORT"`, `export_animations=False` and `use_selection=True`; Decimate with `ratio` 0.6–0.8 (not the non-5.3 `use_collapse_degenerate` keyword); keep the GLB ≤ 15 MB (ideal ≤ 8 MB), textures PNG ≤ 1024, embedded only, no Draco/KTX2, no bone animations.
- **`check_export.py` fails when called from MCP** — the script replaces the scene and requires background mode → run it headless via `python ../scripts/run_in_blender.py --tool check_export -- --file ...`; use `execute_blender_code` with `result` for in-session checks.
- **External image-analysis helpers fail inside Blender** — they import `cv2`/`scipy`/`Pillow`, which Blender's bundled Python does not ship → run them in a separate system Python with the optional dependencies, or rely on the inline contracts and bpy-side geometry checks in this guide.
