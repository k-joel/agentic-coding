# Multi-View Reference Modeling Reference Guide

Scope: build one mesh from front, side, back, and top orthographic references — register every view into a shared coordinate contract, construct a silhouette-first contour mesh, solve view-constraint conflicts, and run the render → compare → adjust fit loop (Blender 5.3+). The upstream image-analysis helpers for this workflow are not bundled; this guide carries their contracts, thresholds, and pure `bpy`/`numpy` replacements inline.

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract and scene conventions. Multi-view modeling hands its fit report to [reference-validation-guide.md](reference-validation-guide.md) for the validation gate ladder, repair queue, and fail-before-export checks; single-reference reconstruction (part segmentation, wireframes, mascots) lives in [reference-reconstruction-guide.md](reference-reconstruction-guide.md). Geometry edits follow [modeling-guide.md](modeling-guide.md), camera details [cameras-guide.md](cameras-guide.md), and texture/UV handoff [uv-texturing-guide.md](uv-texturing-guide.md).

Each `execute_blender_code` call runs a fresh top-level scope: paste the helper blocks you need together in one call, or save them to a project module (for example `ref_multiview.py`) and import that module in later calls.

## Contents

- [When to Use](#when-to-use)
- [Pipeline at a Glance](#pipeline-at-a-glance)
- [Orthographic Registration](#orthographic-registration)
- [View Roles and Coordinate Contract](#view-roles-and-coordinate-contract)
- [Registered Canvas and Pixel-to-World Mapping](#registered-canvas-and-pixel-to-world-mapping)
- [Shared-Scale Cameras and Reference Empties](#shared-scale-cameras-and-reference-empties)
- [Registration Verification Checks](#registration-verification-checks)
- [Contour-to-Mesh (Silhouette-First)](#contour-to-mesh-silhouette-first)
- [Mask Loading Without OpenCV](#mask-loading-without-opencv)
- [Trace the Contour and Build the Mesh](#trace-the-contour-and-build-the-mesh)
- [Depth, Holes, and Part Handoff](#depth-holes-and-part-handoff)
- [Source-Locked Front Skin](#source-locked-front-skin)
- [View Constraints](#view-constraints)
- [Shared-Axis Contract](#shared-axis-contract)
- [Canonical Policies](#canonical-policies)
- [Constraint Report Helper](#constraint-report-helper)
- [Multi-View Fit Loop](#multi-view-fit-loop)
- [Loop Steps and Hard Gates](#loop-steps-and-hard-gates)
- [Silhouette Render](#silhouette-render)
- [Compare and Write the Fit Report](#compare-and-write-the-fit-report)
- [Adjustment Rules and Stop Criteria](#adjustment-rules-and-stop-criteria)
- [Scripts and Tools](#scripts-and-tools)
- [Unvendored Helpers and External Dependencies](#unvendored-helpers-and-external-dependencies)
- [Fail-Before-Export Handoff](#fail-before-export-handoff)
- [Common Pitfalls](#common-pitfalls)

## When to Use

| Situation | Route |
|---|---|
| Two or more orthographic views of one subject (front/side/back/top turned-around sheet, blueprint, mascot sheet) must agree in 3D | This guide |
| Single reference image, wireframe sheet, texture atlas, or logo without a consistent turnaround | [reference-reconstruction-guide.md](reference-reconstruction-guide.md) |
| Generic hard-surface, prop, or character modeling with no reference contract | [modeling-guide.md](modeling-guide.md) |
| Geometry exists; you need overlay metrics, landmarks, repair queue, look calibration, or export gates | [reference-validation-guide.md](reference-validation-guide.md) |
| Templates contradict each other on a shared axis | [View Constraints](#view-constraints) before rebuilding |

This guide owns view naming and the coordinate contract, registered cameras and reference planes, silhouette-first contour meshes, shared-axis constraint reports, and the multi-view fit loop. Validation thresholds beyond the fit loop (IoU/SSIM floors, centroid/landmark gates, look calibration, fail-before-export) belong to [reference-validation-guide.md](reference-validation-guide.md).

Blender calls go through `execute_blender_code` (top-level code assigns `result`; see [core-workflow-guide.md](core-workflow-guide.md)). Vendored tools run from MCP via `sys.path.insert(0, r"<skill-dir>/scripts"); import <name>; result = <name>.run(**kwargs)`, or headless via `python ../scripts/run_in_blender.py --tool <name> -- ...`. Offline stdlib helpers in `../scripts/analysis/` run with host `python` — never through the runner catalog and never imported inside Blender.

## Pipeline at a Glance

```text
front / side / back / top sheets
  → register: roles, masks, body bboxes, common square canvas + shared scale, coordinate contract
  → view constraints: shared-axis deltas → pass_all_views or a canonical policy (stop if conflict)
  → contour mesh per structural part: mask → ordered boundary → tessellate GEO_<part> + UVs
  → depth from side/top envelopes: Y-only modifiers, boundary X/Z locked
  → fit loop: Workbench silhouette per view → mask compare → adjust → re-render
  → stop: all hard gates pass, or conflict documented with canonical policy / variants
  → hand off to reference-validation-guide.md (gate ladder → repair queue → look → export gate)
```

## Orthographic Registration

Registration prevents the common failure where the front view looks plausible but side, back, or top are wrong. Do it before adding depth, and never let a later pass rewrite the front silhouette.

### View Roles and Coordinate Contract

| View | Role | Camera position (aimed at origin) | Image right (`+col`) | Image up (`+row up`) | World plane | `rotation_euler` (XYZ, degrees) |
|---|---|---|---|---|---|---|
| `front` | Primary brand read; defines the X/Z silhouette | `(0, -D, 0)` | `+X` | `+Z` | `X/Z` | `(90, 0, 0)` |
| `side` | Depth envelope; right-side view | `(+D, 0, 0)` | `+Y` | `+Z` | `Y/Z` | `(90, 0, 90)` |
| `back` | Rear silhouette and material only; must not rewrite the front silhouette | `(0, +D, 0)` | `-X` | `+Z` | `X/Z` | `(90, 0, 180)` |
| `top` | Footprint and spread | `(0, 0, +D)` | `+X` | `+Y` | `X/Y` | `(0, 0, 0)` |

- **Side convention:** `side` is the right-side view (camera on `+X`, image right `+Y`). For a left-side sheet, use camera `(-D, 0, 0)` with `rotation_euler = (90°, 0, -90°)` and image right `-Y`, or mirror the sheet to the right-side convention. Keep one convention per task.
- **Role detection:** the upstream registration helper labels files case-insensitively by name: `front` matches `front|avatar|master|hero`, `side` matches `side`, `back` matches `back`, `top` matches `top`; anything else is `unknown`. Treat filename roles as a first guess and confirm them by viewing the sheets.
- **Failure policy:** if views disagree, the front brand read wins; record the conflict in `registration_report.json`.
- **Front-plane rotation rule:** the front silhouette lives in the X/Z plane, so 2D rotation inside the front view is rotation around the **Y axis**: `rotation_euler = (0, angle, 0)`. Z rotation spins an X/Z-plane component out of the front projection.

### Registered Canvas and Pixel-to-World Mapping

- Normalize every view onto the same square canvas `R × R` pixels (1024 × 1024 recommended) with one shared world width `S = ortho_scale`; then `u = S / R` is the world units per pixel for every view.
- Align body bbox centers to the canvas center along shared axes before modeling: front/back X center and Z center; side Y center and Z center; top X center and Y center. Each registered view's origin pixel `(R/2, R/2)` then maps to the shared world origin.
- Pixel-to-world mapping for pixel coordinates `(px, py)` with `py` measured down from the top: `right = (px - R/2) * u`, `up = (R/2 - py) * u`. Per view that is front `(X, Z)`, side `(Y, Z)`, top `(X, Y)`, and back `(-X, Z)` (back image right is `-X`).
- Subject extents: width `Wx = w_front_px * u`, height `Wz = h_front_px * u`, depth `Wy = w_side_px * u`. With bbox centers at the origin the subject spans `[-Wx/2, +Wx/2] × [-Wy/2, +Wy/2] × [-Wz/2, +Wz/2]`, so its bottom is at `Z = -Wz/2`. If the project needs ground at `Z = 0`, translate the model, cameras, and `REF_<view>` image empties together by `+Wz/2`; never move only one.
- Persist `S`, `R`, and `u` on the scene (for example `scene["ref_ortho_scale"] = S`, `scene["ref_resolution"] = R`) and reuse them for every registered render.

Registration steps:

1. Confirm each sheet is truly orthographic (parallel verticals, opposite edges equal, no vanishing point) and follows the facing convention above.
2. Extract the visible body mask, excluding labels, captions, guide colors, and background: `alpha > 8/255` for RGBA, otherwise Otsu on the minority foreground.
3. Measure the body bbox `[x, y, w, h]` in pixels, bbox center, centroid, and `bbox_ratio = [w/W, h/H]`. The upstream report schema `orthographic_registration.v1` stores per view: `path`, `role`, `image_size`, `bbox`, `center` (mask centroid), `bbox_center`, `bbox_ratio`; plus `coordinate_contract` (`front: X/Z`, `side: Y/Z`, `top: X/Y`, `back: rear X/Z`), `depth_hint` (`front_height_ratio`, `side_height_ratio`, `side_depth_ratio` = side width/height), and `notes`.
4. Rescale and translate sheets so shared axes agree: front/side/back heights match (Z), front/top widths match (X), side/top depths match (Y). If they disagree beyond tolerance, stop and resolve in [View Constraints](#view-constraints).
5. Recenter on the shared `R × R` canvas and persist the registered PNGs plus `registration_report.json` (this file also records any front-wins conflict).
6. Build the shared cameras and reference empties and keep `S`, `R`, and the origin fixed for the whole task.

### Shared-Scale Cameras and Reference Empties

```python
import bpy, math

VIEW_ROT = {
    "front": (math.radians(90), 0.0, 0.0),
    "back": (math.radians(90), 0.0, math.radians(180)),
    "side": (math.radians(90), 0.0, math.radians(90)),  # right-side view: camera on +X
    "top": (0.0, 0.0, 0.0),
}
VIEW_DIR = {"front": (0, -1, 0), "back": (0, 1, 0), "side": (1, 0, 0), "top": (0, 0, 1)}


def setup_ortho_views(ortho_scale, res):
    scene = bpy.context.scene
    scene.render.resolution_x = scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    dist = ortho_scale * 2.0
    for view, rot in VIEW_ROT.items():
        data = bpy.data.cameras.new(f"CAM_{view}")
        data.type = "ORTHO"
        data.ortho_scale = ortho_scale
        data.clip_start = 0.01
        data.clip_end = dist + ortho_scale * 2.0
        cam = bpy.data.objects.new(f"CAM_{view}", data)
        cam.location = tuple(a * dist for a in VIEW_DIR[view])
        cam.rotation_euler = rot
        scene.collection.objects.link(cam)


def add_reference_empty(view, image_path, ortho_scale):
    empty = bpy.data.objects.new(f"REF_{view}", None)
    empty.empty_display_type = "IMAGE"
    empty.data = bpy.data.images.load(image_path, check_existing=True)
    empty.empty_display_size = ortho_scale        # square registered sheet: width == height
    empty.rotation_euler = VIEW_ROT[view]
    empty.empty_image_depth = "BACK"              # draw behind geometry
    empty.show_empty_image_orthographic = True
    empty.show_empty_image_perspective = False
    empty.use_empty_image_alpha = True
    empty.hide_render = True
    empty["is_reference_plane"] = True            # validation renders tag/hide reference planes
    bpy.context.scene.collection.objects.link(empty)
    return empty


setup_ortho_views(ortho_scale=4.0, res=1024)      # shared S and R for the whole task
# add_reference_empty("front", r"D:\refs\front_registered.png", 4.0)   # repeat per view
```

- `ortho_scale` is the orthographic view width in world units on square renders (`sensor_fit` default `AUTO` spans the larger dimension; a square canvas removes the ambiguity). Keep it identical on all four cameras — that is what makes overlays comparable.
- `cam.location` along the view axis does not change an orthographic projection; it only needs to clear the subject for clipping (`clip_start`, `clip_end`).
- Image empties are viewport-only references: `is_reference_plane` tags them for validation passes, `hide_render = True` keeps them out of renders, `show_empty_image_perspective = False` keeps perspective views clean, and `empty_image_depth = "BACK"` draws them behind geometry. Every view uses the same square sheet size `S`.

### Registration Verification Checks

- [ ] All views have a confirmed role (`unknown` count is 0).
- [ ] Shared axes agree within tolerance: `h_front * u ≈ h_side * u` (Z), `w_front * u ≈ w_top * u` (X), `w_side * u ≈ h_top * u` (Y). The constraint helper's default tolerance is `0.12` relative delta.
- [ ] Registered bbox centers sit at canvas center `(R/2, R/2)` on their shared axes: front and back X centerlines coincide with the top X centerline, and the side Y centerline coincides with the top Y centerline.
- [ ] One `S`, one `R`, one `u` across views and cameras; every `CAM_*` camera reports the same `ortho_scale`.
- [ ] Every sheet is orthographic, not perspective; a perspective sheet cannot be registered by scaling alone.
- [ ] Every `REF_<view>` empty has `empty_display_size == S`, the matching view rotation, and `is_reference_plane = True`.

## Contour-to-Mesh (Silhouette-First)

Use this when the reference silhouette is the contract: the mesh starts as a filled 2D contour in front-view X/Z and receives shallow Y depth only after the front outline is locked. To fit an existing contour mesh's boundary to a new contour, use the contour-correspondence and boundary-fit recipes in [reference-reconstruction-guide.md](reference-reconstruction-guide.md).

Procedure:

1. Extract or select one clean contour/mask per structural part (filled part, not stroke linework).
2. Trace the ordered boundary and simplify it.
3. Build a named `GEO_<part_name>` mesh in the registered frame.
4. Assign front-projected UVs immediately.
5. Add depth only with modifiers or vertex displacement that preserves X/Z boundary coordinates.
6. Validate the front render against the source mask in the [Multi-View Fit Loop](#multi-view-fit-loop).

Hard rules:

- One structural source part becomes one named structural mesh (`GEO_<part_name>`), material `MAT_<part_name>`, and UV layer, matching the part-inventory handoff.
- Do not use radial duplication unless the manifest declares the source symmetric; do not substitute a generic ellipse when a contour exists.
- Boundary vertices keep their source X/Z coordinates. Depth deformation may move Y and interior vertices only. Bevel, Solidify, Subdivision Surface, Shrinkwrap, and sculpt passes are allowed only if they leave front-view X/Z boundary vertices unchanged; otherwise produce a new source mask first.
- Upstream defaults: source-locked skin `world_width = 7.2`, `epsilon_frac = 0.0018`; general contour recipe `world_width = 3.0`, `samples = 60`, contour epsilon `0.0025 × perimeter`. In the registered frame, `world_width` is the shared sheet width `S`.

### Mask Loading Without OpenCV

`load_mask` reads PNG pixels through Blender's image API and `numpy` (bundled with Blender), so the bpy path needs no `cv2` or `scipy`. The fit loop reuses the same loader for template and render masks.

```python
import bpy
import numpy as np


def morph(m, op):
    """3x3 morphological dilate/erode on a boolean mask (no cv2)."""
    h, w = m.shape
    pad = np.pad(m, 1, constant_values=False)
    stack = [pad[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
    return np.logical_or.reduce(stack) if op == "dilate" else np.logical_and.reduce(stack)


def largest_component(mask, min_area=50, reject_bottom=True):
    """Largest 8-connected component; drops bottom labels (y > 0.88h, height < 0.08h)."""
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    best, best_area = [], 0
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if seen[y0, x0]:
            continue
        stack, comp = [(y0, x0)], []
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop()
            comp.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        if len(comp) < min_area:
            continue
        top = min(p[0] for p in comp)
        bottom = max(p[0] for p in comp)
        if reject_bottom and top > 0.88 * h and (bottom - top + 1) < 0.08 * h:
            continue
        if len(comp) > best_area:
            best, best_area = comp, len(comp)
    out = np.zeros_like(mask)
    for y, x in best:
        out[y, x] = True
    return out


def load_mask(path, mode="auto"):
    """Load a PNG as a boolean mask. Modes: auto, alpha, wire_black, bright, dark_on_bright."""
    img = bpy.data.images.load(path, check_existing=False)
    img.colorspace_settings.name = "Non-Color"    # raw values; avoids sRGB/AgX distortion
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    px = px.reshape(h, w, 4)[::-1]               # row 0 = top, column = x
    rgb, alpha = px[..., :3], px[..., 3]
    if mode == "auto":
        mode = "alpha" if alpha.min() < 0.999 else "bright_on_dark"
    if mode == "alpha":
        return alpha > 8.0 / 255.0
    if mode == "wire_black":
        v = rgb.max(axis=2)
        s = np.where(v > 1e-6, (v - rgb.min(axis=2)) / np.maximum(v, 1e-6), 0.0)
        dark_lines = (v < 155.0 / 255.0) & (s < 100.0 / 255.0)
        return largest_component(morph(morph(dark_lines, "dilate"), "erode"))
    gray = rgb.mean(axis=2)
    if mode == "dark_on_bright":
        return gray < 0.5
    bright = gray > 24.0 / 255.0                 # white-on-black silhouette render
    return morph(morph(bright, "erode"), "dilate")
```

- Mode behavior is equivalent to the upstream image helpers on neutral masks, with small implementation differences: `alpha` uses `A > 8/255`; `wire_black` keeps dark, unsaturated construction lines (`V < 155/255` and `S < 100/255` on the 0–255 HSV scale), closes 3×3, keeps the largest 8-connected component with area ≥ 50 px, and drops bottom labels (top `y > 0.88h` with component height `< 0.08h`); `bright` keeps the RGB channel mean > 24/255 after a 3×3 open (not Rec.601 luma), and `auto`'s no-alpha fallback uses that same branch (internally labelled `bright_on_dark`); `dark_on_bright` thresholds the channel mean at a fixed 0.5 (not inverse Otsu). `auto` is `alpha` for images with transparency, otherwise the bright-on-dark branch. The upstream helpers fall back to Otsu for unlisted modes; here pick `bright` or `dark_on_bright` explicitly.
- Always set `colorspace_settings.name = "Non-Color"` before reading pixels; default color management distorts threshold comparisons.
- For an annotated wireframe template, confirm the selected component is the object line network, not a caption or guide frame. If guide colors survive, mask them out before loading or run the upstream helper with external OpenCV.

### Trace the Contour and Build the Mesh

```python
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon


def boundary_loops(mask):
    """Ordered closed pixel-corner loops (x right, y down) of all mask boundaries."""
    m = mask.astype(bool)
    h, w = m.shape
    pad = np.zeros((h + 2, w + 2), dtype=bool)
    pad[1:-1, 1:-1] = m
    c = pad[1:-1, 1:-1]
    edges = {}

    def add(a, b):
        edges.setdefault(a, []).append(b)

    for y, x in zip(*np.nonzero(c & ~pad[:-2, 1:-1])):
        add((int(x), int(y)), (int(x) + 1, int(y)))            # top side
    for y, x in zip(*np.nonzero(c & ~pad[1:-1, 2:])):
        add((int(x) + 1, int(y)), (int(x) + 1, int(y) + 1))    # right side
    for y, x in zip(*np.nonzero(c & ~pad[2:, 1:-1])):
        add((int(x) + 1, int(y) + 1), (int(x), int(y) + 1))    # bottom side
    for y, x in zip(*np.nonzero(c & ~pad[1:-1, :-2])):
        add((int(x), int(y) + 1), (int(x), int(y)))            # left side
    loops = []
    while edges:
        start = next(iter(edges))
        loop, cur = [start], start
        while True:
            nxts = edges.get(cur)
            if not nxts:
                break
            nxt = nxts.pop()
            if not nxts:
                del edges[cur]
            if nxt == start:
                break
            loop.append(nxt)
            cur = nxt
        if len(loop) >= 3:
            loops.append(np.array(loop, dtype=np.float64))
    return loops


def polygon_area(pts):
    x, y = pts[:, 0], pts[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def rdp(points, eps):
    """Ramer-Douglas-Peucker simplification of a closed loop (pixel units)."""
    if len(points) < 3:
        return points

    def _rdp(pts):
        if len(pts) < 3:
            return pts
        a, b = pts[0], pts[-1]
        ab = b - a
        denom = float(np.hypot(ab[0], ab[1]))
        rel = pts[1:-1] - a
        if denom < 1e-12:
            dist = np.hypot(rel[:, 0], rel[:, 1])
        else:
            dist = np.abs(ab[0] * rel[:, 1] - ab[1] * rel[:, 0]) / denom
        i = int(np.argmax(dist))
        if dist[i] > eps:
            return np.vstack([_rdp(pts[: i + 2])[:-1], _rdp(pts[i + 1:])])
        return np.vstack([a, b])

    k = int(np.argmax(np.sum((points - points[0]) ** 2, axis=1)))
    return np.vstack([_rdp(points[: k + 1])[:-1], _rdp(np.vstack([points[k:], points[:1]]))[:-1]])


def silhouette_to_mesh(name, loop_px, image_w, image_h, world_width, uv_mode="bbox"):
    """Filled X/Z contour mesh in the registered frame. uv_mode: 'bbox' or 'full_image'."""
    scale = world_width / image_w
    xy = np.column_stack([(loop_px[:, 0] - image_w / 2.0) * scale,
                          (image_h / 2.0 - loop_px[:, 1]) * scale])
    tris = tessellate_polygon([[Vector((float(x), 0.0, float(z))) for x, z in xy]])
    mesh = bpy.data.meshes.new(name + "_Mesh")
    mesh.from_pydata([(float(x), 0.0, float(z)) for x, z in xy], [], [tuple(t) for t in tris])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.y for f in bm.faces) > 0.0:   # front camera sits on -Y
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    uv = mesh.uv_layers.new(name="UV_front_projected")
    xs, zs = [v.co.x for v in mesh.vertices], [v.co.z for v in mesh.vertices]
    lo_x, hi_x, lo_z, hi_z = min(xs), max(xs), min(zs), max(zs)
    dx, dz = max(hi_x - lo_x, 1e-8), max(hi_z - lo_z, 1e-8)
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            if uv_mode == "full_image":           # source-locked skin: full-image UVs
                u = (co.x / scale + image_w / 2.0) / image_w
                v = 1.0 - (image_h / 2.0 - co.z / scale) / image_h
            else:                                 # bbox-normalized front projection
                u = (co.x - lo_x) / dx
                v = (co.z - lo_z) / dz
            uv.data[li].uv = (u, v)
    mesh.update()
    return obj
```

```python
mask = load_mask(r"D:\refs\front_registered.png", "alpha")
loops = boundary_loops(mask)
outer = max(loops, key=lambda pts: abs(polygon_area(pts)))    # outer boundary of largest part
perimeter = float(np.sum(np.hypot(*np.diff(np.vstack([outer, outer[:1]]), axis=0).T)))
body = silhouette_to_mesh("GEO_body", rdp(outer, 0.0018 * perimeter),
                          image_w=1024, image_h=1024, world_width=4.0, uv_mode="full_image")
```

- Pass the registered `image_w = image_h = R` and `world_width = S` so the mesh lands directly in the camera frame: re-rendered from `CAM_front`, its silhouette overlays the source mask.
- `rdp` epsilon is in pixel units: `0.0018 × perimeter` for the source-locked skin and `0.0025 × perimeter` for the general contour recipe (upstream `approxPolyDP`).
- `tessellate_polygon` fills simple loops. `boundary_loops` also returns hole loops (smaller area, opposite winding) and ignores diagonal pinch ambiguity; a single-loop fill does not preserve holes — see [Depth, Holes, and Part Handoff](#depth-holes-and-part-handoff). For multi-part sheets, mask one part at a time; per-part polys do not include other parts' regions.
- UV modes: `full_image` maps `u = px / W`, `v = 1 - py / H` (source-locked skin; the front render reproduces source pixels); `bbox` normalizes to the mesh's X/Z bounds (general contour recipe).
- The mesh is built at `Y = 0`, normals oriented toward the front camera (`-Y`), and its vertex order is the simplified boundary loop (record it for later correspondence and fitting). If you supply your own ordered contour instead of tracing, dedupe consecutive identical points before tessellation.

### Depth, Holes, and Part Handoff

- **Depth:** add Y thickness or crown with a Solidify modifier behind `Y = 0`, a Displace modifier restricted to a vertex group that excludes boundary-loop vertices, or Y-only offsets on interior vertices. Keep boundary X/Z pinned and re-run the fit loop after every depth change.
- **Holes and strokes:** filled structural masks become meshes. Wireframe strokes guide boundaries and landmarks; they are not structural meshes unless the manifest classifies them as decorative linework. Holes or negative regions that affect the silhouette become separate cut masks; otherwise implement them as decals or material masks (see [uv-texturing-guide.md](uv-texturing-guide.md) and [materials-guide.md](materials-guide.md)).
- **Part-inventory handoff:** when masks come from part segmentation (see [reference-reconstruction-guide.md](reference-reconstruction-guide.md)), keep `part_inventory.json` names in Blender: `GEO_<part_name>`, `MAT_<part_name>`, and UV layer names. Record per mesh: source image size, source mask path, contour boundary point count, boundary landmarks when detectable (`tip`, `base-left`, `base-right`, centroid/extrema), and atlas UV rectangle or projection mode.
- **Naming:** reference-locked pipelines keep the upstream underscore convention (`GEO_<part_name>`, `MAT_<part_name>`, `CAM_<view>`, `REF_<view>`); do not add hyphen-prefixed duplicates for the same asset.

### Source-Locked Front Skin

When a design sheet is painterly or stylized and the views are not CAD-consistent, run a front-skin pass before speculative sculpting:

1. Choose the canonical front/master source.
2. Extract the visible subject as a filled contour (largest foreground component; alpha or threshold mask).
3. Build a shallow 2.5D mesh whose X/Z boundary is that contour (code above with `world_width = S`, `uv_mode = "full_image"`).
4. Assign full-image front-projected UVs so the front render reproduces the source pixels.
5. Add depth only along Y and behind the front surface (Solidify or interior-only displacement).
6. Optionally add separate relief/backing parts for side plausibility, but keep the front skin as the visual acceptance gate.

Mark the result `front_locked_visual_skin`, not a solved turntable model. When views disagree, the front brand read wins and the conflict is recorded in `registration_report.json`.

## View Constraints

Run this before another rebuild when references disagree. A renderer cannot make one rigid mesh satisfy mutually incompatible orthographic dimensions unless view-specific cheats are allowed.

### Shared-Axis Contract

1. Normalize every view into the common axis contract: front (width `X`, height `Z`), side (depth `Y`, height `Z`), top (width `X`, depth `Y`), back (width `X`, height `Z`).
2. Measure visible body bboxes — not labels, background, glow, or aura unless the manifest makes them part of the model contract.
3. Compare shared axes: front width vs top width (`X`); front/back height vs side height (`Z`); side depth vs top depth (`Y`).
4. Relative delta is `|a - b| / max(a, b)`; a pair passes when the delta is ≤ tolerance (helper default `0.12`, i.e. 12%).
5. Record part-count disagreements separately from bbox disagreements.

Example: a side view implying total depth is `0.39` of height while a top view implies depth is `0.98` of width is a `Y` conflict to resolve, not a modeling error to average away.

### Canonical Policies

| Policy | Meaning | Helper suggestion that maps to it |
|---|---|---|
| `front_side_canonical` | Front brand read (X/Z) and side depth/height (Y/Z) are authoritative | `front_side_canonical_or_correct_top_template` (Y conflict only) |
| `front_top_canonical` | Front brand read (X/Z) and top footprint (X/Y) are authoritative | `choose_canonical_view_pair` (X-only conflict) when the top footprint is contractual |
| `corrected_templates_required` | Templates must be corrected; no rigid rebuild may claim final fit | `corrected_templates_required` (Z conflict) |
| `view_specific_cheats` | Separate camera/view variants are allowed; not one rigid asset | User waives rigidity after a conflict |
| `pass_all_views` | No shared-axis conflicts; rear-vs-front silhouette checks may still be needed | `pass_all_views` |

Hard gates:

- Do not restart modeling until a canonical policy exists.
- Do not treat top-view aura or context as body depth.
- Do not average contradictory dimensions unless the user explicitly asks for an approximate stylized compromise.
- Feed the chosen policy into the repair queue (`R0-source-conflict`) in [reference-validation-guide.md](reference-validation-guide.md) before any geometry, UV, or lighting work.

### Constraint Report Helper

`../scripts/analysis/view_constraint_report.py` is an offline Python 3 stdlib helper (host `python`, outside the `run_in_blender.py` catalog; never import it inside Blender). It compares same-axis dimensions across views and suggests a policy.

```powershell
python ../scripts/analysis/view_constraint_report.py --input registration/views.json --out validation/view_constraint_report.json --tolerance 0.12
```

Input JSON is a `views` mapping of view → record with a pixel body bbox:

```json
{"views": {"front": {"bbox": [40, 20, 180, 220]}, "side": {"bbox": [80, 20, 60, 220]},
           "top": {"bbox": [40, 70, 180, 60]}, "back": {"bbox": [40, 20, 180, 220]}}}
```

- `bbox` is `[x, y, w, h]` in pixels. Each record may also carry the bbox as `reference_bbox` or `body_bbox`; the helper additionally accepts top-level `front`/`side`/`top`/`back` dicts, `view_reports`/`reports` entries with `view` + `reference_bbox`/`ref_bbox`, and a `multiview_fit_report.v1` file directly (it reads `views.<view>.reference_bbox`).
- Output schema `multiview_constraint_report.v1`: `tolerance`, `views_present`, `dimensions_by_axis` (axis → `[{view, value}]`), `ratios` (`side_depth_height` = side Y/Z, `top_depth_width` = top Y/X), `comparisons` (`axis`, `a`, `b`, `relative_delta`, `pass`), `conflicts`, `all_pass`, `suggested_policy`.
- `suggested_policy` rules: no conflicts → `pass_all_views`; only `Y` conflicts → `front_side_canonical_or_correct_top_template`; any `Z` conflict → `corrected_templates_required`; otherwise (X-only) → `choose_canonical_view_pair`.
- The helper exits 0 even when conflicts exist; gate on `all_pass` and `conflicts`, not the exit code, and confirm `views_present`/`comparisons` are non-empty before trusting them — an empty or misspelled `views` mapping produces `all_pass: true` with zero comparisons and nothing checked. It only suggests a policy — record the chosen canonical policy yourself in the manifest or constraint report.

## Multi-View Fit Loop

Mandatory when the user says the model still does not fit the templates/originals, or when every view must pass measurable gates before export. It closes the missing loop: **render → compare → adjust → render again**.

### Loop Steps and Hard Gates

1. Render a flat, material-independent silhouette for every available template view (front, side, back, top) at the registered resolution `R`.
2. Extract the template object mask, excluding labels, guide colors, and background, and compare like modality with the render.
3. Compare template vs render per view: bbox center and size, centroid drift, silhouette IoU where modality is valid, and a visual overlay.
4. Convert measured deltas into model, camera, or recipe adjustments (see [Adjustment Rules and Stop Criteria](#adjustment-rules-and-stop-criteria)).
5. Rebuild or transform the model, then re-render from the live scene.
6. Repeat until all hard gates pass or the remaining conflict is documented.

| Gate | Threshold |
|---|---|
| View coverage | Every required view has a fit report record and a reviewed overlay image |
| Bbox center drift | ≤ 1.5% of image width (`abs(dx) ≤ 0.015·w` and `abs(dy) ≤ 0.015·h`) → `pass_bbox_center_1p5pct` |
| Bbox size drift | ≤ 3% front on both axes; ≤ 5% side/top/back first-pass depth. The upstream helper's automated flag `pass_bbox_size_5pct` applies 5% to every view, so the inline `compare_view`/`run_fit_loop` also emit `pass_bbox_size_front_3pct` for the front view and fold it into `all_views_pass_first_pass` |
| Structural part count | Exact match to the manifest-declared count (decorative/context objects excluded) |
| Texture UV regions | Still valid after geometry changes; re-check before UV or look work |

**View mask rule:** for annotated wireframes, isolate the intended construction/object lines and exclude guide colors, labels, captions, and background annotations (`wire_black` mode above). For Blender validation renders, use a flat white silhouette on black (`bright` mode), never a beauty render with glow or context elements. Compare like modalities; a large foreground-ratio mismatch is a modality error, not a near miss.

**Constraint inconsistency gate:** before forcing adjustments, confirm the supplied orthographic templates are mutually consistent (see [Constraint Report Helper](#constraint-report-helper)). If one axis disagrees across views (for example side depth `0.39` of height vs top depth `0.98` of width), stop claiming final fit, write the conflict report, and either ask which view is canonical or create separate view-specific variants.

### Silhouette Render

```python
import bpy


def render_silhouette(cam_name, out_path, res, only):
    """Flat white-on-black silhouette of `only` objects; restores scene render settings."""
    sc = bpy.context.scene
    r, im, sh = sc.render, sc.render.image_settings, sc.display.shading
    snap = (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent,
            r.filepath, r.use_compositing, r.use_sequencer, r.use_border,
            im.media_type, im.file_format, im.color_mode,
            sc.view_settings.view_transform, sc.camera, sc.display.render_aa,
            sh.light, sh.color_type, tuple(sh.single_color), sh.background_type,
            tuple(sh.background_color), sh.show_object_outline, sh.show_shadows,
            sh.show_cavity, sh.show_specular_highlight)
    hidden = {ob: ob.hide_render for ob in sc.objects}
    try:
        for ob in sc.objects:
            ob.hide_render = ob.name not in only
        sc.camera = bpy.data.objects[cam_name]
        r.engine = "BLENDER_WORKBENCH"
        r.resolution_x = r.resolution_y = res
        r.resolution_percentage = 100
        r.film_transparent = False
        r.use_compositing = r.use_sequencer = r.use_border = False
        im.media_type = "IMAGE"                  # always before file_format
        im.file_format, im.color_mode = "PNG", "RGB"
        sc.view_settings.view_transform = "Standard"
        sc.display.render_aa = "OFF"
        sh.light, sh.color_type, sh.single_color = "FLAT", "SINGLE", (1.0, 1.0, 1.0)
        sh.background_type, sh.background_color = "VIEWPORT", (0.0, 0.0, 0.0)
        sh.show_object_outline = sh.show_shadows = False
        sh.show_cavity = sh.show_specular_highlight = False
        r.filepath = out_path
        bpy.ops.render.render(write_still=True)
    finally:
        (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent,
         r.filepath, r.use_compositing, r.use_sequencer, r.use_border,
         im.media_type, im.file_format, im.color_mode,
         sc.view_settings.view_transform, sc.camera, sc.display.render_aa,
         sh.light, sh.color_type, sh.single_color, sh.background_type,
         sh.background_color, sh.show_object_outline, sh.show_shadows,
         sh.show_cavity, sh.show_specular_highlight) = snap
        for ob, state in hidden.items():
            ob.hide_render = state


render_silhouette("CAM_front", r"D:\work\validation\front_silhouette.png", res=1024, only={"GEO_body"})
# repeat for CAM_side / CAM_back / CAM_top on the same registered resolution
```

- `only` is the set of object names that make up the asset for this view; everything else (ground, environment, helpers) is hidden for the render only and restored afterwards. Reference empties never render.
- The function switches to Workbench flat single-color white on black with the `Standard` view transform and AA off; for the silhouette pass it forces `media_type = "IMAGE"` before `PNG` and turns off `use_compositing`, `use_sequencer`, and `use_border` so inherited grades, strips, or crops cannot corrupt the mask, then restores engine, resolution, format, view transform, shading, compositing/sequencer/border flags, camera, filepath, and visibility flags — your beauty setup survives the fit loop.
- Write renders to exact validation paths inside `execute_blender_code`; MCP viewport-render helpers write to a scratch directory instead (see [setup-guide.md](setup-guide.md)). Camera settings (`S`, `R`, origin) come from [Orthographic Registration](#orthographic-registration); never retune them to hide a geometry error.

### Compare and Write the Fit Report

```python
import json
import os

import bpy
import numpy as np


def mask_bbox(m):
    ys, xs = np.nonzero(m)
    if not len(xs):
        return None, None
    bbox = [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]
    return bbox, [float(xs.mean()), float(ys.mean())]


def save_overlay(ref, ren, path):
    rgba = np.ones((*ref.shape, 4), dtype=np.float32)
    rgba[..., :3] = 0.0
    rgba[np.logical_and(ref, ren), :3] = (0.0, 1.0, 0.0)   # green = overlap
    rgba[np.logical_xor(ref, ren), :3] = (1.0, 0.0, 0.0)   # red = mismatch
    img = bpy.data.images.new("fit_overlay", ref.shape[1], ref.shape[0], alpha=False)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(np.ascontiguousarray(rgba[::-1]).ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def compare_view(view, ref_path, ren_path, out_overlay, ref_mode="wire_black", ren_mode="bright"):
    ref = load_mask(ref_path, ref_mode)
    ren = load_mask(ren_path, ren_mode)
    h, w = ref.shape
    if ren.shape != ref.shape:
        raise ValueError(f"{view}: render {ren.shape} != template {ref.shape}")
    br, cr = mask_bbox(ref)
    bn, cn = mask_bbox(ren)
    inter = int(np.logical_and(ref, ren).sum())
    union = int(np.logical_or(ref, ren).sum())
    rep = {
        "reference": ref_path, "render": ren_path,
        "reference_mode": ref_mode, "render_mode": ren_mode,
        "image_size": [w, h],
        "reference_bbox": br, "render_bbox": bn,
        "reference_centroid": cr, "render_centroid": cn,
        "iou": float(inter / union) if union else 0.0,
        "reference_foreground_ratio": float(ref.mean()),
        "render_foreground_ratio": float(ren.mean()),
    }
    if br and bn:
        dx = (bn[0] + bn[2] / 2.0) - (br[0] + br[2] / 2.0)
        dy = (bn[1] + bn[3] / 2.0) - (br[1] + br[3] / 2.0)
        sx, sy = bn[2] / br[2], bn[3] / br[3]
        rep.update({
            "bbox_center_drift_px": [dx, dy],
            "bbox_size_ratio": [sx, sy],
            "bbox_size_error_ratio": [sx - 1.0, sy - 1.0],
            "pass_bbox_center_1p5pct": abs(dx) <= 0.015 * w and abs(dy) <= 0.015 * h,
            "pass_bbox_size_5pct": abs(sx - 1.0) <= 0.05 and abs(sy - 1.0) <= 0.05,
        })
        if view == "front":                      # front hard gate is 3% on both axes
            rep["pass_bbox_size_front_3pct"] = abs(sx - 1.0) <= 0.03 and abs(sy - 1.0) <= 0.03
    else:
        rep["pass_bbox_center_1p5pct"] = rep["pass_bbox_size_5pct"] = False
        if view == "front":
            rep["pass_bbox_size_front_3pct"] = False
    if cr and cn:
        rep["centroid_drift_px"] = [cn[0] - cr[0], cn[1] - cr[1]]
    save_overlay(ref, ren, out_overlay)
    return rep


def run_fit_loop(report_path, overlay_dir, pairs, ref_modes=None, ren_mode="bright"):
    """pairs: {view: (template_png, render_png)} -> multiview_fit_report.v1 JSON + overlays."""
    os.makedirs(overlay_dir, exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(report_path)), exist_ok=True)
    report = {"schema": "multiview_fit_report.v1", "views": {}, "summary": {}}
    centers, sizes, front_sizes = [], [], []
    for view, (tpl, ren) in pairs.items():
        rep = compare_view(view, tpl, ren, os.path.join(overlay_dir, f"{view}_fit_overlay.png"),
                           ref_mode=(ref_modes or {}).get(view, "wire_black"), ren_mode=ren_mode)
        report["views"][view] = rep
        centers.append(rep["pass_bbox_center_1p5pct"])
        sizes.append(rep["pass_bbox_size_5pct"])
        if view == "front":
            front_sizes.append(rep.get("pass_bbox_size_front_3pct", False))
    report["summary"] = {
        "all_bbox_centers_pass": bool(centers) and all(centers),
        "all_bbox_sizes_pass_5pct": bool(sizes) and all(sizes),
        "front_bbox_size_pass_3pct": bool(front_sizes) and all(front_sizes),
    }
    report["summary"]["all_views_pass_first_pass"] = (
        report["summary"]["all_bbox_centers_pass"] and report["summary"]["all_bbox_sizes_pass_5pct"]
        and report["summary"]["front_bbox_size_pass_3pct"])
    with open(report_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
    return report["summary"]


summary = run_fit_loop(
    r"D:\work\validation\multiview_fit_report.json", r"D:\work\validation\overlays",
    {"front": (r"D:\refs\template_front.png", r"D:\work\validation\front_silhouette.png"),
     "side": (r"D:\refs\template_side.png", r"D:\work\validation\side_silhouette.png")},
    ref_modes={"front": "alpha", "side": "alpha"}, ren_mode="bright")
```

- Output schema `multiview_fit_report.v1`: `views.<view>` records hold `reference`, `render`, `reference_mode`, `render_mode`, `image_size`, `reference_bbox`, `render_bbox`, `reference_centroid`, `render_centroid`, `iou`, foreground ratios, `bbox_center_drift_px`, `bbox_size_ratio`, `bbox_size_error_ratio`, `centroid_drift_px`, `pass_bbox_center_1p5pct`, `pass_bbox_size_5pct`, plus `pass_bbox_size_front_3pct` on the front view; `summary` holds `all_bbox_centers_pass`, `all_bbox_sizes_pass_5pct`, `front_bbox_size_pass_3pct`, `all_views_pass_first_pass`.
- Overlays are written to `<overlay_dir>/<view>_fit_overlay.png` with green = intersection and red = XOR mismatch on black (the upstream helper paints reference cyan and render yellow first, then green overlap and red XOR last, leaving the same two visible colors).
- Both masks must be the same pixel size; render at the registered `R × R` resolution instead of relying on nearest-neighbour rescaling. `compare_view` reuses `load_mask` from [Mask Loading Without OpenCV](#mask-loading-without-opencv) (same snippet or project module).
- This report is the input for `view_constraint_report.py --input` (it reads `views.<view>.reference_bbox`) and for `fit_repair_queue.py --fit-report` in [reference-validation-guide.md](reference-validation-guide.md). Write explicit `pass_*` booleans for every view — the repair queue treats missing flags as failures.
- The overlay is part of the gate: review it before accepting a numerical pass. Centroid, SSIM, landmark, and reference-behind-render overlay gates live in [reference-validation-guide.md](reference-validation-guide.md).

### Adjustment Rules and Stop Criteria

- **Prefer recipe parameters or source geometry over camera scale tricks.** Camera `ortho_scale`, crop, or location may be adjusted only after model dimensions are correct, and never inside the fit loop to make bbox drift pass.
- **Respect the repair order:** canonical policy → structural part count → front silhouette and landmarks → side/back/top depth and projection → UV/texture regions → material/lighting look. An earlier failing stage blocks finalizing later stages; the dependency-aware queue lives in [reference-validation-guide.md](reference-validation-guide.md).
- **Match the failing view to its axis:** front mismatch → front contour/mask (X/Z); side or top depth mismatch → Y thickness or displacement; back mismatch → rear silhouette/material without rewriting the front (X/Z).
- **Stop criteria:** stop and hand off when every required view has a report and reviewed overlay and the hard gates pass, **or** stop before claiming fit when the constraint inconsistency gate fires and the canonical policy or variants are recorded. Do not loop on the same failure: if the same defect recurs twice, capture evidence and route through the repair queue and repeated-failure rule in [reference-validation-guide.md](reference-validation-guide.md).

## Scripts and Tools

| Script | Type | Purpose | Invocation |
|---|---|---|---|
| `../scripts/analysis/view_constraint_report.py` | Offline stdlib helper (host `python`) | Shared-axis compatibility and suggested canonical policy | `python ../scripts/analysis/view_constraint_report.py --input <views.json> --out <report.json> [--tolerance 0.12]` |
| `../scripts/review_shots.py` | Blender `bpy` tool (`--tool review_shots`) | Fast Workbench contact sheet (`front`, `right`, `back`, `left`, `top`, `three_quarter`; `solid`/`random`/`wire`/`material`) to eyeball shape; auto-frames each view, so not a registered overlay comparison | MCP: `sys.path.insert(0, r"<skill-dir>/scripts"); import review_shots; result = review_shots.run(objects=["GEO_body"], out=r"D:\work\review.png", views=["front", "right", "back", "top"], mode="solid", res=512)` — headless: `python ../scripts/run_in_blender.py --blend work.blend --tool review_shots -- --objects GEO_body --views front right back top --mode solid --res 512 --out //review/sheet.png` |

- `view_constraint_report.py` is stdlib-only and never mutates the Blender scene; invoke it with host `python`, not through `run_in_blender.py --tool`, and do not import it inside `execute_blender_code`.
- `review_shots.run(...)` returns `{ok, sheet, views, layout, order}` and restores every render setting it touches. Use it for shape sanity checks between fit-loop iterations; the registered silhouette render and mask comparison stay in this guide's fit-loop snippet.

## Unvendored Helpers and External Dependencies

The upstream image-analysis helpers for this workflow are **not bundled** in this skill: they import `cv2`, `numpy`, and (for contour triangulation) `scipy`, which Blender's bundled Python does not provide (it ships `numpy` only). The bpy snippets above replace them for the manual path. Use an external host Python only if you need the upstream CLI outputs verbatim: create a separate venv and run `python -m pip install opencv-python numpy scipy Pillow` (Pillow is optional for your own image I/O; the upstream helpers do not require it). Never install packages into Blender's Python.

| Upstream helper (not bundled) | CLI contract | Contract details preserved |
|---|---|---|
| `register_views.py` | `python register_views.py front.png side.png back.png top.png --out registration_report.json` | Filename role regex (`front\|avatar\|master\|hero`, `side`, `back`, `top`, else `unknown`); mask = `alpha > 8` if RGBA, else Otsu choosing the polarity with fewer foreground pixels; emits `orthographic_registration.v1` (`views[]` metrics, `coordinate_contract`, `depth_hint`, `notes`). |
| `mask_to_mesh_recipe.py` | `python mask_to_mesh_recipe.py --image <png> --name <name> --out <recipe.json> [--blender-script <script.py>] [--world-width 3.0] [--samples 60] [--mode auto\|alpha\|edges\|bright_on_dark\|dark_on_bright]` | Mask modes: RGBA `alpha > 8`; `edges` = Canny(40, 120) on a 3×3 Gaussian blur; Otsu binary/inverse. Largest external contour with `approxPolyDP` `eps = 0.0025 × perimeter`; interior grid `step = max(4, int(min(w, h) / samples))`; points deduped at 3 decimals; Delaunay triangles kept when the centroid is inside the polygon (`scipy.spatial.Delaunay`); vertex `((x - w/2) * scale, 0, (h/2 - y) * scale)` with `scale = world_width / w`; bbox-normalized front UV; JSON records `image_size`, `world_width`, `vertices`, `faces`, `boundary_point_count`. |
| `source_locked_skin_recipe.py` | `python source_locked_skin_recipe.py --image <png> --out <recipe.json> --mask-out <mask.png> [--name GEO_source_locked_front_skin] [--world-width 7.2] [--samples 90] [--mode green_yellow\|bright\|non_dark\|otsu\|alpha] [--hue-min 15 --hue-max 95 --sat-min 35 --value-min 24] [--close-iters 2 --open-ksize 0 --dilate-iters 0] [--epsilon-frac 0.0018]` | Foreground modes (`green_yellow` uses OpenCV HSV H 15–95, S ≥ 35, V ≥ 24; `bright`/`non_dark` gray > 24; Otsu; alpha > 8), 5×5 morphological close (`close_iters = 2`) then largest connected component; largest external contour with `eps = epsilon_frac × perimeter`; grid `step = max(4, int(min(w, h) / samples))`; Delaunay centroid-inside filter; schema `source_locked_front_skin_recipe.v1` with full-image `uvs` (`x/w`, `1 - y/h`), `bbox_px`, `boundary_point_count`. |
| `multiview_fit_report.py` | `python multiview_fit_report.py --front-template <png> --front-render <png> --side-template <png> --side-render <png> --back-template <png> --back-render <png> --top-template <png> --top-render <png> --out <report.json> --overlay-dir <dir>` | Default modes `ref_mode=wire_black`, `ren_mode=bright`; mask thresholds and label rejection as in `load_mask`; nearest-resize of the render mask to the reference size when shapes differ; per-view metrics and pass flags plus `summary` booleans (schema `multiview_fit_report.v1`); overlay PNGs `<view>_fit_overlay.png` with cyan reference, yellow render, green overlap, red XOR. |

- None of these four upstream helpers exists under `../scripts/`; do not cite or import them as if vendored. `view_constraint_report.py` is the one helper from this workflow that is bundled.
- The bpy replacements in this guide emit the same JSON keys, so `view_constraint_report.py` and `fit_repair_queue.py` accept their reports unchanged.

## Fail-Before-Export Handoff

This guide ends when the multi-view fit loop passes or the template conflict is documented; it does not declare export readiness on its own.

- [ ] `registration_report.json` records the coordinate contract, per-view `image_size` (= `R`), and any front-wins conflict (`S` and `u` are persisted on scene custom properties, not in the upstream report schema); `view_constraint_report.json` has `all_pass: true` after confirming `views_present`/`comparisons` are non-empty, or a recorded canonical policy / `view_specific_cheats` decision.
- [ ] Every required view has a fit report record with explicit `pass_*` booleans and a reviewed overlay (`multiview_fit_report.json` plus `<view>_fit_overlay.png`); front bbox size within 3% (`pass_bbox_size_front_3pct` and `summary.front_bbox_size_pass_3pct`), center within 1.5%, part count exact, UV regions valid.
- [ ] Geometry is locked before UV/texture and look work; no open geometry item in the repair queue (`python ../scripts/analysis/fit_repair_queue.py --fit-report validation/multiview_fit_report.json --out ALIGNMENT_REPAIR_QUEUE.json`, contract in [reference-validation-guide.md](reference-validation-guide.md)), after confirming the fit report contains every required view with explicit `pass_*` booleans — views omitted from the report are never queued, so an empty queue alone does not prove coverage; the queue's `R2-*` check reads only `pass_bbox_center_1p5pct` and `pass_bbox_size_5pct`, so fix a front 3–5% miss even when no item is queued.
- [ ] Continue with the validation gate ladder, landmark gates, look calibration, and the fail-before-export checklist in [reference-validation-guide.md](reference-validation-guide.md); export checks and packaging follow [asset-qa-guide.md](asset-qa-guide.md) and [export-optimization-guide.md](export-optimization-guide.md).

## Common Pitfalls

- **Mismatched orthographic scales** — sheets registered or cameras created with different `ortho_scale`/resolution make one view systematically larger or smaller while the mesh is actually correct → use one `S`, one `R`, one `u = S / R` for all four cameras and re-render registered silhouettes at `R × R` before changing geometry.
- **Unregistered view origins** — the front looks right but side or top is shifted or flipped because bbox centers/centerlines were never aligned to the canvas center → align bbox centers on shared axes before modeling and verify every registered view's bbox center sits at `(R/2, R/2)`.
- **Silhouette-only approval** — bbox and IoU pass on the outer outline while holes, eyes, relief, or internal parts are wrong or missing → review the overlay plus a beauty/turntable view, keep the hole/cut policy, and add named landmarks through [reference-validation-guide.md](reference-validation-guide.md).
- **Perspective/ortho confusion** — a front render made with a perspective camera (or a sheet drawn with vanishing points) cannot overlay an orthographic template because scale varies with depth → use `type = 'ORTHO'` with the shared `ortho_scale` for all registered cameras; a perspective sheet is look reference only and must be redrawn for registration.
- **Stale renders** — comparing a silhouette or overlay from an earlier iteration makes a failed adjustment look like it passed → re-render from the live scene right before measuring to the exact validation path (`bpy.ops.render.render(write_still=True)` with an explicit `scene.render.filepath`), overwrite old files, and never use MCP viewport-render scratch paths for comparisons.
- **2D rotation around Z in the front view** — rotating a front-plane component with `rotation_euler = (0, 0, angle)` turns it out of the X/Z plane → front-view 2D rotation is around Y: `rotation_euler = (0, angle, 0)`.
- **Top-view aura, glow, or context treated as body depth** — the model gets a bloated Y envelope that no side view supports → measure visible body bboxes only and keep aura/context masks out of constraint bboxes and part counts.
- **Templates contradict each other but fitting continues** — a rigid 3D fit is impossible when one axis disagrees across views (for example side depth `0.39` of height vs top depth `0.98` of width) → run the constraint solver, record a canonical policy or view-specific variants, and never average dimensions or claim final fit.
- **Rebuilding geometry before the canonical policy exists** — every rebuild is invalidated by the next view comparison → resolve `R0-source-conflict` first and feed the policy into the repair queue before modeling.
- **Camera scale or crop tuned to make bbox pass** — hides geometry error and corrupts the coordinate contract and look calibration → fix recipe parameters or source geometry instead; camera framing is tuned only after model dimensions are correct.
- **Contour boundary moved by later passes** — Bevel, Solidify, Subdivision Surface, Shrinkwrap, or sculpt passes can shift X/Z boundary vertices and break the source mask contract → lock boundary vertices (creases, weights, vertex groups), deform Y and interior vertices only, or produce a new source mask.
- **Wireframe guides, labels, or guide colors included in the template mask** — bbox and IoU are wrong before modeling starts → use `wire_black` (`V < 155`, `S < 100`, 3×3 close, largest component, drop bottom labels) or pre-mask annotated sheets; for renders use the flat white-on-black Workbench silhouette, not a beauty render.
- **Silhouette rendered at a different resolution than the template** — the upstream helper nearest-resizes the render mask and edge differences distort bbox/IoU; small bboxes amplify 1-pixel errors (1 px on a 76 px-wide subject is 1.3%) → render at the exact registered `R × R` resolution and keep the subject large enough in the canvas that gate percentages are meaningful.
- **`load_mask` thresholds read wrong values** — Blender applies color management to image pixels and stores rows bottom-up, so linearized luma shifts `wire_black`/`bright` thresholds and an unflipped array inverts the contour vertically → set `colorspace_settings.name = "Non-Color"` before reading pixels and flip rows (`[::-1]`) so row 0 is the top.
- **Left-side sheet mixed with the right-side convention** — depth (Y) comes out mirrored because the side camera at `+X` has image right `+Y` → use camera `(-D, 0, 0)` with `rotation_euler = (90°, 0, -90°)` (image right `-Y`) or mirror the sheet, and keep one convention per task.
- **Unvendored helper missing or `ModuleNotFoundError: cv2` / `scipy`** — `register_views.py`, `multiview_fit_report.py`, `mask_to_mesh_recipe.py`, and `source_locked_skin_recipe.py` are intentionally not bundled, and Blender's Python has no OpenCV or SciPy → use the inline bpy/numpy recipes, or install `opencv-python numpy scipy Pillow` in a separate host Python venv; never install them into Blender's Python.
- **`view_constraint_report.py` invoked via `run_in_blender.py --tool` or inside Blender** — analysis helpers under `scripts/analysis/` are outside the runner catalog and are stdlib-only offline tools → run them directly with host `python ../scripts/analysis/view_constraint_report.py ...`; also read `all_pass` and confirm `views_present`/`comparisons` are non-empty, because conflicts still exit 0 and an empty `views` mapping passes vacuously.
- **Holes in a contour mask silently filled** — `tessellate_polygon` fills the single outer loop, so negative regions vanish from the silhouette → keep holes as separate cut masks when they affect the silhouette, or implement them as decal/material masks; never assume single-loop tessellation preserved them.
