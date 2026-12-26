# Modeling Reference Guide

Scope: build and refine geometry in Blender 5.3+ through the official Blender Lab MCP — block-out, hard-surface modifier stacks, bmesh and Edit Mode edits, curves and surfaces, and real-world proportions. Reference-tracing workflows live in [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md) and [reference-reconstruction-guide.md](reference-reconstruction-guide.md).

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract, `GEO-` naming, and scale baking. Continue with [materials-guide.md](materials-guide.md) for look-dev, [uv-texturing-guide.md](uv-texturing-guide.md) for seams and unwraps, [sculpting-retopology-guide.md](sculpting-retopology-guide.md) for organic finish, and [asset-qa-guide.md](asset-qa-guide.md) for final checks.

Python snippets below are payloads for `execute_blender_code`: top-level code that assigns `result` and never uses `return` (see [core-workflow-guide.md](core-workflow-guide.md)). Work in metres, rename every object immediately (`GEO-` for subjects, `CUT-` for Boolean cutters, `PRO-` for helper profiles), and never leave names like `Cube.027`.

## Contents

- [Decision Tree](#decision-tree)
- [Primitives and Block-Out](#primitives-and-block-out)
- [Axis Orientation for Elongated Subjects](#axis-orientation-for-elongated-subjects)
- [Joins and Overlaps](#joins-and-overlaps)
- [Hard-Surface Stack](#hard-surface-stack)
- [Hard-Surface Control](#hard-surface-control)
- [bmesh and Edit-Mode Patterns](#bmesh-and-edit-mode-patterns)
- [Curves and Surfaces](#curves-and-surfaces)
- [Real-World Dimensions](#real-world-dimensions)
- [Scripts](#scripts)
- [Validation](#validation)
- [Common Pitfalls](#common-pitfalls)

## Decision Tree

```text
What geometry are you making?
├── Hard-surface prop, weapon, vehicle, furniture, mechanical part
│   → cube/box block-out → Boolean cutters → apply_stack (midpoly | render)
│   → real-time props with crisp edge highlights: Boolean + angle-limited Bevel + Weighted Normal
│   → limited triangle budget with detailed close-up: separate high/low meshes + tangent bake
│   → Hard-Surface Stack
├── Curved product with a close camera (smooth shells, rings, lenses)
│   → support bevel + Subdivision (apply_stack preset subd) and clean support loops
├── Cylindrical or swept (pipes, cables, frames, trim, glasses arms)
│   → cylinder primitive, or curve path + bevel_object / bevel_depth
│   → Curves and Surfaces
├── Axisymmetric / lathe (vase, lens, lampshade, column, bottle)
│   → 3D profile curve in the XZ plane → convert → Screw modifier (or Spin)
├── Repeating along a line or path (fences, chains, beads, tiles)
│   → Array + Curve modifier for simple repeats; Geometry Nodes for variable lofts
├── Holes, cuts, or fused parts in existing geometry
│   → Boolean modifier (EXACT default; MANIFOLD on closed manifold operands)
├── Organic block-out (character, creature, plant)
│   → UV/Ico sphere base, then sculpt + retopology (sculpting-retopology-guide.md)
│   → primitives alone give stand-in silhouettes, not finished characters
├── Quick composition or scale test
│   → named primitives sized from Real-World Dimensions
└── Reference tracing / wireframe / orthographic reconstruction
    → multiview-reference-modeling-guide.md, reference-reconstruction-guide.md
```

Pick the lightest construction that meets the destination — editable booleans/bevels/weighted normals for real-time props, separate high/low meshes plus tangent bake for limited budgets ([texture-baking-guide.md](texture-baking-guide.md)), or subdivision with deliberate support loops for curved products.

## Primitives and Block-Out

- Start in metres (1 Blender unit = 1 m) and record at least one known dimension from [Real-World Dimensions](#real-world-dimensions) before adding geometry.
- Establish the dominant shapes from front, side, and three-quarter views at the intended viewing distance. Resolve proportions and contact points before cutting panels or adding fasteners.
- Rename each created object right after its add operator (`bpy.context.active_object` is the new object), then continue from the named reference.
- Smooth-shade rounded parts immediately (`bpy.ops.object.shade_smooth()`); keep hard-surface parts flat or pair them with Bevel + Weighted Normal (see [Hard-Surface Stack](#hard-surface-stack)).

| Primitive | Operator call | Use for |
|---|---|---|
| Cube | `primitive_cube_add(size=2.0, location=(0, 0, 1))` | Hard-surface base: boxes, housings, panels, weapon blocks |
| Plane | `primitive_plane_add(size=10)` | Ground, walls, decals, flat panels (add Solidify for thickness) |
| UV Sphere | `primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.11)` | Rounded objects with good default UVs; head and avatar blocks |
| Ico Sphere | `primitive_ico_sphere_add(subdivisions=2, radius=0.11)` | Organic and sculpt bases (uniform triangles) |
| Cylinder | `primitive_cylinder_add(vertices=32, radius=0.03, depth=0.13)` | Pipes, posts, grips, fasteners, bottle bodies |
| Cone | `primitive_cone_add(vertices=32, radius1=0.05, radius2=0.03, depth=0.12)` | Spikes, hats, lampshades, tapered legs |
| Torus | `primitive_torus_add(major_radius=0.1, minor_radius=0.02, major_segments=48, minor_segments=12)` | Rings, tires, handles |
| Bezier circle / curve | `curve.primitive_bezier_circle_add(radius=0.01)`, `curve.primitive_bezier_curve_add()` | Sweep profiles and paths → [Curves and Surfaces](#curves-and-surfaces) |

Rapid block-out with named, correctly scaled primitives:

```python
import bpy

bpy.ops.mesh.primitive_plane_add(size=10)
floor = bpy.context.active_object
floor.name = "GEO-floor"
bpy.ops.mesh.primitive_cube_add(size=1.5, location=(0, 0, 0.75))
hero = bpy.context.active_object
hero.name = "GEO-subject"
bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=2.0, location=(2.0, 1.5, 1.0))
prop = bpy.context.active_object
prop.name = "GEO-prop_pillar"
result = {"objects": [o.name for o in (floor, hero, prop)]}
```

**Object scale vs modifier distances.** Bevel width and displacement strength are local-unit distances, so non-uniform object scale distorts them. Bake scale into the mesh data before stacking, and avoid `bpy.ops.object.transform_apply` inside MCP-run code (operator-context issues):

```python
import bpy
from mathutils import Matrix

obj = bpy.data.objects["GEO-subject"]
sx, sy, sz = obj.scale
obj.data.transform(Matrix.Diagonal((sx, sy, sz, 1.0)))
obj.scale = (1.0, 1.0, 1.0)
obj.data.update()
bpy.context.view_layer.update()   # refresh cached obj.dimensions after the edit
result = {"dims": [round(d, 4) for d in obj.dimensions]}
```

## Axis Orientation for Elongated Subjects

For an elongated or asymmetric subject (sword blade, knife, bottle, plank, bone, screwdriver tip), the three axes mean different things:

- **Long axis** — the length of the object (78 cm for a sword blade).
- **Broad axis** — the wider face axis, the side visible from the useful viewing angle (4.5 cm for a blade; the flat side you would lay on a table).
- **Thin axis** — the narrower cross-section axis (0.8 cm for a blade; the cutting-edge axis).

Always orient elongated objects so the **broad axis faces the camera** in hero shots. A sword viewed edge-on (camera looking down the thin axis) renders as a thin pole rather than a sword.

| Convention | Local X | Local Y | Local Z |
|---|---|---|---|
| Sword blade | thin (0.8 cm) | broad (4.5 cm) | long (78 cm), vertical |
| Knife blade | thin | broad | long, horizontal |
| Plank | thin | broad | long |
| Bottle | symmetric (radius) | symmetric (radius) | long (height) |

After building, rotate the object so the broad axis points toward the camera. For an upright sword with the camera in front (camera on −Y looking toward +Y), rotate 90° around Z so local Y (broad) maps onto world X:

```python
import bpy
import math

blade = bpy.data.objects["GEO-blade"]
blade.rotation_euler[2] = math.radians(90.0)
result = {"rotation_z_deg": 90.0}
```

Frame the result with [cameras-guide.md](cameras-guide.md) and verify the silhouette in a viewport screenshot or render before adding detail.

## Joins and Overlaps

Separate primitives that abut at exactly aligned face boundaries leave visible seams even though the math says they touch. Worse, different shapes meeting (a cylinder grip into a cube guard) produce an obvious cylinder-on-rectangle boundary. Apply two fixes together:

1. **Overlap parts deeply at every join.** Make adjacent primitives interpenetrate by 5–15 mm at every connection; the hidden volume disappears inside the larger part, so the visible transition is just the outer surface.
2. **Smooth-shade rounded parts** (`bpy.ops.object.shade_smooth()`), so cylinders and spheres do not show every facet boundary. Cubes and bevelled hard-surface parts can stay flat or use Bevel + Weighted Normal. `Mesh.use_auto_smooth` no longer exists in Blender 5.3 — use `bpy.ops.object.shade_auto_smooth(angle=...)` (adds a Smooth by Angle modifier) or per-face `sharp_face` / per-edge `sharp_edge` attributes.

```python
# Sword assembly: grip extends into the guard above and the pommel below
GRIP_VISIBLE_LEN = 0.13
GRIP_OVERLAP_INTO_GUARD = 0.015
GRIP_OVERLAP_INTO_POMMEL = 0.010
grip_total_len = GRIP_VISIBLE_LEN + GRIP_OVERLAP_INTO_GUARD + GRIP_OVERLAP_INTO_POMMEL

POMMEL_R = 0.028
GUARD_H = 0.025
pommel_z = -grip_total_len / 2 - POMMEL_R + 0.010   # pushed 1 cm up into the grip
guard_z = grip_total_len / 2 + GUARD_H / 2 - 0.015  # pulled 1.5 cm down over the grip top
result = {"grip_total_len": round(grip_total_len, 4), "pommel_z": round(pommel_z, 4), "guard_z": round(guard_z, 4)}
```

Anti-pattern: `pommel_z = -GRIP_LEN / 2 - POMMEL_R` and `guard_z = GRIP_LEN / 2 + GUARD_H / 2` put faces exactly edge to edge and leave a clear seam. When both parts share the same material and a truly seamless join is required, Boolean `UNION` them into one mesh (for example `apply_stack(..., cutters=["GEO-cap"], operation="UNION")`); keep separate parts when they need different materials.

## Hard-Surface Stack

Resolve silhouette and contact points before cutting panels or adding fasteners. For a close product shot, give the viewer a construction detail to follow: seat each control on a collar with a visible gap, give openings a rim and a recessed interior, and let a real edge catch light at material transitions. Check the visible side as carefully as the front, align repeating grooves with the mechanism, and keep spacing readable at delivery size. A feature that disappears in the preview needs a full-scale check before you add more geometry.

### Stack Order

Canonical order from bottom to top of the stack (construction modifiers first; `apply_stack` appends its `HS_` modifiers after them):

| Order | Modifier | Purpose | Key settings |
|---|---|---|---|
| 1 | Mirror | Model one half | `use_axis[0]=True`, `use_clip=True`, `use_mirror_merge=True`, `merge_threshold=0.001` |
| 2 | Array | Linear or path repetition | Before Curve/Bevel; `FIXED_COUNT`/`FIT_LENGTH`/`FIT_CURVE` |
| 3 | Solidify | Thickness for planes and shells | Before Bevel so rim edges bevel |
| 4 | Boolean (`HS_Bool_*`) | Cut or fuse closed cutters | Before Bevel so cut edges catch light; before Subdivision |
| 5 | Bevel (`HS_Bevel`) | Angle-limited edge rounds | `limit_method='ANGLE'`, `angle_limit=radians(30)`, `segments` 3 (midpoly) / 4 (render) / 1 (subd support), `profile=0.5`, `harden_normals=True`, `use_clamp_overlap=True`, `miter_outer='MITER_ARC'` |
| 6 | Weighted Normal (`HS_WeightedNormal`) or Subdivision | Clean flat caps, or smooth curved shells | Weighted Normal: `mode='FACE_AREA'`, `weight=50`, `keep_sharp=True`; Subdivision: `levels=2`, `render_levels=2`, never before Bevel |
| 7 | Triangulate / Decimate | Export copy only | After everything; `apply_stack(triangulate=True)` keeps custom normals |

Rules that prevent most artifacts:

- **Mirror first**, before Bevel or Subdivision; never duplicate-and-flip to fake symmetry.
- **Boolean before Bevel** when cut edges should catch light; a Boolean placed after Bevel leaves freshly cut edges sharp and un-bevelled.
- **Bevel before Subdivision** — reversing them pinches; **Boolean before Subdivision** — Boolean n-gons under Subdivision pinch and Boolean on a dense mesh is slow.
- **Construction modifiers stay in front of `apply_stack`.** It only replaces the `HS_*` modifiers it recorded and appends its own after existing ones, so add Mirror/Array/Solidify first.

### apply_stack Presets

`../scripts/apply_stack.py` builds the hard-surface stack, sets cutters up for display only, smooths target faces so hardened normals work, makes shared mesh data single-user, and reports what it built.

| Preset | Modifiers built, in order | Use for |
|---|---|---|
| `midpoly` (default) | Boolean (per cutter, `DIFFERENCE`) → `BEVEL` (angle 30°, 3 segments, profile 0.5, hardened normals, clamp overlap, arc miter) → `WEIGHTED_NORMAL` (`FACE_AREA`, `weight=50`, `keep_sharp=True`) | Real-time props, broad planes, crisp edge highlights |
| `render` | Same as `midpoly`, Bevel defaults to 4 segments | Close product renders with flat faces and crisp highlights |
| `subd` | Boolean (per cutter, `DIFFERENCE`) → `BEVEL` (1-segment support edge) → `SUBSURF` (levels 2 viewport and render) → `Smooth by Angle` modifier | Curved products, close camera, clean reflection lines |

- **Bevel width:** omitting `width` uses 1% of the target's largest local dimension (a 1 m cube gets 0.01 m), which is excessive for thin parts. Pass an explicit `width` in metres/local units; measure the narrowest gap and visible edge radius, and match the light-catching radius across parts made by the same process.
- **Cutter handling:** each cutter in `cutters` is excluded from targets and set to wire display with `hide_render=True` and `visible_shadow=False`. Cutters must be separate closed meshes.
- **Re-running:** calling `apply_stack` again on the same object replaces only its recorded `HS_*` modifiers; use it to iterate on width, segments, or solver without rebuilding the model.
- **Applying:** `apply=True` applies the generated stack in order. Meshes with shape keys are skipped and the reason is recorded in `applied` (`"SKIPPED: mesh has shape keys ..."`), leaving the stack live. Keep the live construction file and apply on a copy for bake or export.
- **Report:** returns `{"ok": True, "preset": ..., "objects": {name: {"bevel_width", "tris_base", "tris_final", "stack", "applied"}}}`. Check `ok`, compare `tris_base` with `tris_final`, and read `stack`/`applied` rather than assuming what remains editable.

### Manual Stack

Build the same hard-surface stack inline when you need non-default parameters or no script import:

```python
import math
import bpy

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.5))
target = bpy.context.active_object
target.name = "GEO-housing"

bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.1, depth=0.6, location=(0, 0, 0.85))  # spans z 0.55-1.15: pierces the top face
cutter = bpy.context.active_object
cutter.name = "CUT-vent"
cutter.display_type = "WIRE"
cutter.hide_render = True
cutter.visible_shadow = False

boolean = target.modifiers.new("HS_Bool_CUT-vent", "BOOLEAN")
boolean.operation = "DIFFERENCE"   # DIFFERENCE | UNION | INTERSECT
boolean.object = cutter
boolean.solver = "EXACT"           # EXACT | MANIFOLD | FLOAT

bevel = target.modifiers.new("HS_Bevel", "BEVEL")
bevel.width = 0.003
bevel.segments = 3
bevel.profile = 0.5
bevel.limit_method = "ANGLE"
bevel.angle_limit = math.radians(30.0)
bevel.use_clamp_overlap = True
bevel.harden_normals = True
bevel.miter_outer = "MITER_ARC"

weighted = target.modifiers.new("HS_WeightedNormal", "WEIGHTED_NORMAL")
weighted.mode = "FACE_AREA"
weighted.weight = 50
weighted.keep_sharp = True

me = target.data
sharp_face = me.attributes.get("sharp_face")
if sharp_face:
    me.attributes.remove(sharp_face)   # smooth faces so hardened normals act

result = {"object": target.name, "modifiers": [m.name for m in target.modifiers], "cutter": cutter.name}
```

### Selective Bevels and Creases

For a selective bevel, set the Bevel modifier's `limit_method` to `'WEIGHT'` and mark only the edges that should round. Edge attributes in Object Mode:

```python
import bpy
me = bpy.data.objects["GEO-housing"].data; edge_index = 0  # target edge (0..len(me.edges)-1), e.g. bmesh e.index
bw = me.attributes.get("bevel_weight_edge") or me.attributes.new("bevel_weight_edge", "FLOAT", "EDGE")
bw.data[edge_index].value = 1.0
sharp = me.attributes.get("sharp_edge") or me.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
sharp.data[edge_index].value = True
me.edges[edge_index].use_seam = True
me.update()
```

Use the `crease_edge` attribute (FLOAT, EDGE) for subdivision crease weights. Blender 5.3 adds the Edit Mode operators `bpy.ops.mesh.relax_edge_loops` and `bpy.ops.mesh.space_edge_loops_evenly` for loop spacing; they are context-sensitive, so test their effect before relying on them.

### Displacement

Add lumpy surface relief with the Displace modifier after the mesh has enough vertices (Bevel and Subdivision first):

```python
import bpy

ob = bpy.data.objects["GEO-snowcap"]
sub = ob.modifiers.new("HS_Subd", "SUBSURF")
sub.levels = 2
sub.render_levels = 2

texture = bpy.data.textures.new("GEO-snow_noise", "CLOUDS")
displace = ob.modifiers.new("HS_Displace", "DISPLACE")
displace.texture = texture
displace.texture_coords = "LOCAL"   # pattern moves with the object, local units
displace.mid_level = 0.5           # displace around the original surface
displace.strength = 0.02           # local-unit offset; keep small

result = {"modifiers": [m.name for m in ob.modifiers], "texture": texture.type}
```

Use `texture_coords='LOCAL'` so the pattern travels with the object, `mid_level=0.5` so half the noise pushes out and half pulls in, and a small `strength`. Displacement needs vertex density, so put Subdivision before Displace; keep hard-surface `midpoly`/`render` parts undisplaced.

## Hard-Surface Control

| Symptom | Inspect and correct |
|---|---|
| Cut disappears or leaves slivers | Cutter must intersect the surface decisively; avoid tangent and coplanar faces; verify winding; keep `EXACT`. Use `MANIFOLD` on closed manifold operands. `FLOAT` is sensitive to coplanar faces. |
| Bevel vanishes near a notch | Find the shortest neighboring edge and the clamp-overlap limit. Move the cut, simplify the corner, or reduce the bevel radius. |
| Flat panel shows a gradient | Inspect smooth faces, sharp boundaries, weighted normals, and the triangulated diagonal; mark sharp edges or split a non-planar n-gon deliberately. |
| Pinching under subdivision | Move poles off the highlight path; space support loops evenly; transition density on flat sections. |
| Round edges look faceted | Increase segments where the silhouette is visible. For a projected radius `r` pixels, radial error is `r × (1 − cos(π/n))` for an inscribed n-gon; choose `n` at delivery size. |

For a mid-poly unwrap, mark seams on the base mesh before bevels remove the large edge angles, and recheck new Boolean faces after evaluation; cutter UVs are often unsuitable for a unique bake ([uv-texturing-guide.md](uv-texturing-guide.md)). Judge the shaded result under a broad moving reflection and inspect the wire overlay for thin triangles; verify reveals, parallel panels, pivots, clearance, and contact shadows.

## bmesh and Edit-Mode Patterns

### Two APIs

| API | Use | Best for |
|---|---|---|
| `bpy.ops.mesh` | Edit Mode operators (the toolbox) | Driving Blender as a user would: extrude, inset, bevel, subdivide, bridge, cleanup |
| `bmesh` | Direct mesh data manipulation | Precision (knowing exactly which face, edge, or vertex you affect), batch operations, performance-critical code, object-mode edits without mode switching |

Reach for `bmesh` when you need precision or performance; reach for `bpy.ops.mesh` when the operation matches a user-facing tool. Operators depend on mode, active object, and selection — set all three explicitly before each group (`bpy.context.view_layer.objects.active = obj`; `obj.select_set(True)`) and never assume an earlier operator left the selection you expect. If any operator returns `{'CANCELLED'}` instead of `{'FINISHED'}`, treat it as a failure and inspect the precondition rather than trusting the scene.

### Edit-Mode Operators

Useful operators (prerequisite: a mesh object named `GEO-base` in the scene):

```python
import bpy

obj = bpy.data.objects["GEO-base"]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")

bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.extrude_region_move(TRANSFORM_OT_translate={"value": (0, 0, 1.0)})
bpy.ops.mesh.inset(thickness=0.05, depth=-0.02)   # inset + push down = recessed panel
bpy.ops.mesh.bevel(offset_type="OFFSET", offset=0.02, segments=3, profile=0.5, affect="EDGES")

bpy.ops.object.mode_set(mode="OBJECT")
result = {"verts": len(obj.data.vertices), "faces": len(obj.data.polygons)}
```

Also worth knowing: `extrude_faces_indiv`, `extrude_edges_indiv`, `extrude_repeat`, `inset_individual`, `subdivide`, `bridge_edge_loops`, `bisect`, `knife_project`, `remove_doubles`, `merge`, `normals_make_consistent(inside=False)`, `flip_normals`, `mark_seam`, `mark_sharp`, `dissolve_edges`, `dissolve_faces`, `delete`, `fill`, `fill_grid`, `screw`, `spin`. Knife tools are interactive; use `knife_project` or `bisect` from code.

### Object-Mode bmesh

For batch edits and precise element targeting, work on a `bmesh` copy of the mesh in Object Mode — no mode switching and no selection state to manage:

```python
import bpy
import bmesh

obj = bpy.data.objects["GEO-panel"]
me = obj.data
bm = bmesh.new()
bm.from_mesh(me)

top = [f for f in bm.faces if f.normal.z > 0.9]
bmesh.ops.inset_region(bm, faces=top, thickness=0.1, depth=-0.05)

bm.to_mesh(me)
bm.free()
me.update()
result = {"verts": len(me.vertices), "faces": len(me.polygons)}
```

Common `bmesh.ops`: `bevel`, `extrude_face_region`, `subdivide_edges`, `inset_region`, `inset_individual`, `remove_doubles`, `dissolve_edges`, `dissolve_faces`, `delete`, `contextual_create`, `spin`, `bridge_loops`. In Edit Mode, get the live mesh with `bm = bmesh.from_edit_mesh(obj.data)` and flush with `bmesh.update_edit_mesh(obj.data)`; forgetting the flush silently discards every edit. Re-fetch `bm` after any mesh edit; never cache element references across operations.

### Scripted Loop Cuts

`bpy.ops.mesh.loopcut_slide` is interactive and returns `{'CANCELLED'}` when called from MCP code or headless Blender. Script edge loops with `bmesh.ops.subdivide_edges` instead (prerequisite: `GEO-base` cube):

```python
import bpy
import bmesh

obj = bpy.data.objects["GEO-base"]
me = obj.data
bm = bmesh.new()
bm.from_mesh(me)

ring = [e for e in bm.edges
        if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6
        and abs(e.verts[0].co.x - e.verts[1].co.x) > 0.5]
bmesh.ops.subdivide_edges(bm, edges=ring, cuts=1, use_grid_fill=True)

bm.to_mesh(me)
bm.free()
me.update()
result = {"cut_edges": len(ring), "verts": len(me.vertices), "faces": len(me.polygons)}
```

### Taper to a Point

Do not scale the top vertices toward zero — that produces a chiseled flat tip. Collapse the top vertices onto the centerline and merge them into one point (prerequisite: mesh `GEO-blade`):

```python
import bpy
import bmesh

obj = bpy.data.objects["GEO-blade"]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")

bm = bmesh.from_edit_mesh(obj.data)
top_z = max(v.co.z for v in bm.verts)
top_verts = [v for v in bm.verts if abs(v.co.z - top_z) < 1e-4]
for v in top_verts:
    v.co.x = 0.0
    v.co.y = 0.0
bmesh.ops.remove_doubles(bm, verts=top_verts, dist=1e-3)

bmesh.update_edit_mesh(obj.data)
bpy.ops.object.mode_set(mode="OBJECT")
result = {"collapsed": len(top_verts), "verts": len(obj.data.vertices)}
```

Without the merge, the collapsed vertices stay coincident as distinct points: visually pointed but degenerate topology.

### Cleanup After Boolean or Curve Conversion

```python
import bpy

obj = bpy.data.objects["GEO-target"]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.shade_smooth()
result = {"verts": len(obj.data.vertices)}
```

## Curves and Surfaces

### Curves vs Meshes

Use curves for smooth sweepable shapes (cables, frames, pipes, lenses, glasses arms) and animated paths; use meshes for faceted hard-surface work, booleans, sculpting, and engine export (convert curves first). Use curves to **define** the shape and convert to mesh for **production**: curves are the design tool, meshes are the asset.

### Spline Types and Handles

- **Bezier** (default) — control points plus handles; conics are approximations, so almost every sweep and loft uses it. **NURBS** — mathematically exact conics (a NURBS circle is a true circle), control points only.
- **Poly** — straight segments, used here for clean rectangular profiles and hard paths. **Path** (`curve.primitive_nurbs_path_add()`) — NURBS path for animated motion guides.

| Bezier handle type | Behavior | Continuity | Use for |
|---|---|---|---|
| Aligned (default) | Handles collinear, scaled independently | C¹ | General smooth curves |
| Auto | Blender computes handles for smoothness | C² | Organic shapes without kinks |
| Vector | Handle points at the next control point | Sharp corner | Polyline-style straight sections; adds no tessellation between segments |
| Free | Handles fully independent | C⁰ | Deliberate kinks and custom flow |

### Sweep Along a Path

Sweeps cover cables, ropes, pipes, frames, trim, glasses arms, and ornamental brackets. Create a closed profile, point the path at it, then convert.

```python
import bpy

# 1. Closed profile: the cross-section around the path
bpy.ops.curve.primitive_bezier_circle_add(radius=0.01, location=(0, 0, 0))
profile = bpy.context.active_object
profile.name = "PRO-cable_profile"
profile.data.resolution_u = 6       # ring density around the tube
# 2. Sweep path
path_cu = bpy.data.curves.new("GEO-cable_path", "CURVE")
path_cu.dimensions = "3D"
path_cu.resolution_u = 8            # samples per path segment
path_cu.bevel_mode = "OBJECT"
path_cu.bevel_object = profile
path_cu.use_fill_caps = True        # close the tube ends
spline = path_cu.splines.new("BEZIER")
spline.bezier_points.add(2)
for point, co in zip(spline.bezier_points, [(0, 0, 0), (0.2, 0.1, 0.1), (0.4, 0, 0.3)]):
    point.co = co
    point.handle_left_type = "AUTO"
    point.handle_right_type = "AUTO"
path = bpy.data.objects.new("GEO-cable_path", path_cu)
bpy.context.collection.objects.link(path)
# 3. Convert to mesh for production (bevel is baked into the mesh)
bpy.ops.object.select_all(action="DESELECT")
path.select_set(True)
bpy.context.view_layer.objects.active = path
bpy.ops.object.convert(target="MESH")
result = {"object": path.name, "verts": len(path.data.vertices), "polys": len(path.data.polygons)}
```

- **Built-in round bevel:** for a plain circular tube without a profile object, set `path_cu.bevel_depth = 0.01` and `path_cu.bevel_resolution = 4` (plus `use_fill_caps = True`).
- **Rectangular or trim profile:** create a closed cyclic `POLY` spline (`dimensions = "2D"`, 4 corner points, `use_cyclic_u = True`) and assign it as `bevel_object`; the sweep becomes a quad tube with that section.
- **Taper:** assign a second curve to `path_cu.taper_object`; the taper curve's Y extent at each point scales the profile along the path.
- **Resolution budget:** profile `resolution_u` and path `resolution_u` multiply. The 4-point profile and 3-point path above at default 12 give 1296 verts (1244 polys); at 6 and 8 they give 456 verts (428 polys). Tune before converting; set `render_resolution_u` higher only if you need extra render-time detail (0 means same as `resolution_u`).
- **Cleanup:** `bpy.ops.object.convert(target="MESH")` bakes the bevel and curve modifiers into the mesh and clears the modifier stack. Converted curves often leave doubled vertices and inconsistent normals: run the cleanup pass under [Cleanup After Boolean or Curve Conversion](#cleanup-after-boolean-or-curve-conversion) (remove doubles `0.0001`, recalc normals, shade smooth). Hide or delete `PRO-*` profile and taper curves afterward; they otherwise linger in the scene.

### Lathe with Screw

For axisymmetric shapes (vases, lenses, lampshades, columns), model the half-profile as a 3D curve in the XZ plane — X is radius, Z is height — convert it to a mesh, and revolve it with a Screw modifier:

```python
import bpy

# Profile in the XZ plane: radius along X, height along Z, kept off the axis
profile_cu = bpy.data.curves.new("GEO-shade_profile", "CURVE")
profile_cu.dimensions = "3D"
spline = profile_cu.splines.new("POLY")
spline.points.add(2)
for point, co in zip(spline.points, [(0.05, 0.0, 0.0, 1), (0.09, 0.0, 0.05, 1), (0.05, 0.0, 0.12, 1)]):
    point.co = co
profile = bpy.data.objects.new("GEO-shade_profile", profile_cu)
bpy.context.collection.objects.link(profile)
bpy.ops.object.select_all(action="DESELECT")
profile.select_set(True)
bpy.context.view_layer.objects.active = profile
bpy.ops.object.convert(target="MESH")
shade = bpy.context.active_object
screw = shade.modifiers.new("Revolve", "SCREW")
screw.axis = "Z"
screw.angle = 6.283185             # full revolution, 2π
screw.steps = 32
screw.use_smooth_shade = True
screw.use_merge_vertices = True    # weld the seam of a full revolution
result = {"object": shade.name, "axis": screw.axis, "steps": screw.steps}
```

A 2D curve converted from the XY plane revolved around Z collapses into a flat disc — keep the profile 3D or rotate it upright first. The Edit Mode `bpy.ops.mesh.spin(steps=32, angle=6.283185, axis=(0, 0, 1))` operator is a quick alternative on selected profile geometry, but it edits the mesh in place — only the Screw modifier stays non-destructive.

### Lofting

Blender 5.3 has no dedicated Loft operator. Use Geometry Nodes **Curve to Mesh** for non-destructive lofts and variable cross-sections along a path ([geometry-nodes-guide.md](geometry-nodes-guide.md)), or convert each profile to a mesh loop, join them into one object, select the loops in Edit Mode, and run `bpy.ops.mesh.bridge_edge_loops()`.

### Array Along a Curve

For repeats that follow a path (chains, fences, beads, tracks) stack Array → Curve on the repeating unit:

```python
import bpy

bpy.ops.mesh.primitive_cube_add(size=0.1, location=(0, 0, 0))
unit = bpy.context.active_object
unit.name = "GEO-bead"

bpy.ops.curve.primitive_bezier_curve_add(location=(0, 0, 0))
path = bpy.context.active_object
path.name = "GEO-bead_path"

array = unit.modifiers.new("Array", "ARRAY")
array.fit_type = "FIT_CURVE"        # FIXED_COUNT | FIT_LENGTH | FIT_CURVE
array.curve = path
array.relative_offset_displace = (1.0, 0.0, 0.0)

curve_mod = unit.modifiers.new("Curve", "CURVE")
curve_mod.object = path
curve_mod.deform_axis = "POS_X"     # must match the array's X offset axis

result = {"object": unit.name, "modifiers": [m.type for m in unit.modifiers]}
```

- Put the unit's origin at the path start and keep the array offset axis aligned with `deform_axis` (`POS_X` with an X offset).
- Rigid beads can stay low-poly; continuous pieces that must bend (rails, tracks) need subdivisions along X, because the Curve modifier only moves existing vertices.
- The Curve modifier is also the "snake" pattern: give any mesh enough vertices along the deform axis, add the modifier aimed at a path, and translate the mesh along that axis to slide it along the curve.

## Real-World Dimensions

Check this table before sizing any subject; guessing produces broken proportions (a 50 cm "blade" looks nothing like a sword). Values are in metres where marked `m`, otherwise centimetres unless noted. Convert to metres in code and keep each value as a named constant (`BLADE_LEN = 0.78`, `BLADE_BROAD = 0.045`, `BLADE_THIN = 0.008`). For a subject not listed, look up a credible source (manufacturer specs, dimensions.com, Wikipedia) before generating code, and anchor it against the human-scale row.

| Subject | Key dimensions | Build notes |
|---|---|---|
| Arming sword (one-handed, medieval) | Total 95–100 cm; blade 78 cm long × 4.5 cm broad × 0.8 cm thick; cross-guard 20 × 2.5 × 1.5 cm; grip 13 cm × 2.8 cm dia; pommel 5.6 cm sphere | Broad face toward camera; pinch the tip to a point; optional fuller 1 mm deep over ~50% of blade length; guard long axis horizontal |
| Dagger | Total 30–40 cm; blade 22 × 2.5 × 0.5 cm | Same broad/thin conventions as the sword |
| Greatsword | Total 150–180 cm; blade 110 × 5 × 0.9 cm; two-handed grip 30 cm | Same as arming sword, larger grip |
| Katana | Total 100–110 cm; blade 70 × 3 × 0.7 cm curved; tsuka 25–30 cm | Curved blade: sweep along a Bezier path or bend a dense blade mesh |
| Dining chair (Mission / Shaker baseline) | Seat 45 × 45 × 4 cm, top 45 cm above floor; 4 legs 4 × 4 × 45 cm inset 2.5 cm, bottom 70% tapered; 4 stretchers 1.8 × 2.5 cm at ~10 cm above floor (cross-axis 4 cm higher); 4–6 back slats 2.5 × 2 × 41 cm across 40 cm; top rail 40 × 2.5 × 4 cm | Six boxes read as plastic-wrapped rectangles: include stretchers, slatted back, top rail overlapping slat tops, and tapered legs; seat bevel 5 mm, 3 segments |
| Office chair (basic, no wheels) | Seat 50 × 50 cm; total height 90 cm | Simple block-out |
| Coffee table | Top 120 × 60 × 4 cm; height 45 cm; legs 5 × 5 × 41 cm; optional shelf at 15 cm above floor | Edge bevel ~5 mm |
| Dining table (4-person) | Top 150 × 90 × 3.5 cm; height 75 cm; legs 7 × 7 × 71.5 cm inset 8–12 cm | Optional aprons 2 cm thick × 8 cm tall between legs; edge bevel ~4 mm |
| Desk lamp (articulated arm) | Base ø14 × 3 cm; lower arm 30 × 2 × 2 cm; upper arm 25 × 2 × 2 cm; shade cone ø10 cm at opening, ø6 cm top, 12 cm tall | Add visible pivot screws at joints; shade interior glossy white |
| Floor lamp | Base ø35 × 2 cm; pole 150 cm × 3 cm dia; drum shade ø45 × 35 cm tall | Small ring or harp fitting at the top |
| Wine bottle | Height 28–32 cm; body ø7.5 cm × 22 cm; neck ø2.5 cm × 8 cm | Lathe or cylinder plus shoulder transition |
| Beer bottle | Height 23–25 cm; body ø6 cm | Lathe or cylinder plus shoulder transition |
| Coffee mug | Outer ø8 × 9 cm tall; wall 5 mm; inner ø7 × 8.5 cm deep; handle D-loop 8 × 2 × 1 cm attached 1 cm from top and bottom | Keep the bottom solid; Boolean Difference inner cylinder or Solidify a hollow shell; base bevel ~3 mm |
| Aviator sunglasses | Lenses 58 × 50 mm teardrop; bridge gap 14 mm with double-bar bridge; frame wire 0.6–1.0 mm dia; nose pads 3 mm spheres scaled (1.0, 1.5, 2.5); temple arms 135 mm with last 5 cm drooping | 8–10-point Bezier lens outline, lower point pulled ~10% extra; frame wire with `bevel_depth` 0.0003–0.0005 (radius; 0.6–1.0 mm dia); thin arms catch side light as streaks → softbox above/front or crop arms |
| Human-scale anchors | Adult height 1.70 m; eye level 1.60 m; shoulder width 45 cm; hip width 35 cm; head 22 × 18 cm; hand 18 × 8 cm | Anchor unlisted subjects against these |
| Stylized broadcaster avatar (primitives only) | Head UV sphere ø20 cm scaled (1.0, 0.95, 1.15); neck cylinder ø10 × 10 cm; blazer body tapered cube (top vertices scaled 0.85); hair top half of UV sphere scaled 0.55 in Z; tie cube proud of body front; glasses from the eyewear row | Concept-stage silhouette only: no realistic facial features, visemes, believable hair, anatomy, or rigging; production characters need sculpting + retopology ([sculpting-retopology-guide.md](sculpting-retopology-guide.md)) |
| Vehicle and architecture anchors | Compact car 4.2 × 1.7 × 1.5 m; bicycle 1.7 m long, wheels ø70 cm, saddle 90 cm; interior door 80 × 200 × 4 cm; window 120 × 150 cm; wall 12 cm interior / 25 cm exterior | Rough silhouettes and room-scale checks |

## Scripts

Call from MCP via `sys.path.insert(0, r"<skill-dir>/scripts"); import <name>; <name>.run(**kwargs)` — it returns a schema dict. Headless: `python ../scripts/run_in_blender.py --tool <name> -- ...` (add `--blend FILE` or `--empty` before `--tool`). Offline helpers live in `../scripts/analysis/` and are not part of the `--tool` catalog.

| Script | What it does | MCP call | Headless |
|---|---|---|---|
| `../scripts/apply_stack.py` | Builds or replaces the hard-surface stack: optional Booleans (all presets, including `subd`) → Bevel → Weighted Normal (`midpoly`/`render`) or support Bevel → Subdivision → Smooth by Angle (`subd`), optional Triangulate, optional apply; reports `bevel_width`, `tris_base`, `tris_final`, `stack`, `applied` per object | `apply_stack.run(objects=[...], cutters=[...], preset="midpoly", width=0.003, segments=3, angle=30.0, solver="EXACT", operation="DIFFERENCE", triangulate=False, apply=False)` | `python ../scripts/run_in_blender.py --blend blockout.blend --tool apply_stack -- --objects GEO-housing --preset midpoly --width 0.003 --segments 3 --cutters CUT-vent --solver EXACT --save detailed.blend` |

**MCP call** (wrap in `String.raw` and pass as `code` to `tools.blender.execute_blender_code`; see [setup-guide.md](setup-guide.md)):

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import apply_stack

result = apply_stack.run(
    objects=["GEO-housing"],
    cutters=["CUT-vent"],
    preset="midpoly",        # midpoly | render | subd
    width=0.003,             # omit for 1% of the largest dimension (local units)
    segments=3,
    angle=30.0,              # angle_limit in degrees
    solver="EXACT",          # EXACT | MANIFOLD | FLOAT
    operation="DIFFERENCE",  # DIFFERENCE | UNION | INTERSECT
)
```

**Headless call:**

```powershell
python ../scripts/run_in_blender.py --blend blockout.blend --tool apply_stack -- --objects GEO-housing --preset midpoly --width 0.003 --segments 3 --cutters CUT-vent --solver EXACT --save detailed.blend
```

Add `--triangulate` for a bake/export copy and `--apply` to bake the generated stack into the mesh (pass every cutter and setting again; include all targets). `objects`/`--objects` takes exact mesh names (omitting it resolves the selection, else all visible meshes); `cutters`/`--cutters` takes separate closed meshes and is excluded from targets; `angle` is in degrees (default 30); `solver` is `EXACT` (default), `MANIFOLD`, or `FLOAT`.

## Validation

- **Geometry QA:** run [asset-qa-guide.md](asset-qa-guide.md) checks on the evaluated delivery mesh and keep cutters out of the target list. Budgets and LODs live in [export-optimization-guide.md](export-optimization-guide.md).
- **Stack evidence:** compare `tris_base` and `tris_final` from `apply_stack`, inspect the wire overlay for thin triangles, and judge shading under a broad moving reflection. Verify reveals, parallel panels, pivots, clearance, and contact shadows.
- **Unwrap before bevel hides angles:** mark seams on the base mesh and recheck new Boolean faces ([uv-texturing-guide.md](uv-texturing-guide.md)); for high/low detail use [texture-baking-guide.md](texture-baking-guide.md).
- **Visual proof:** confirm proportions and the broad-axis orientation in a viewport screenshot (`get_screenshot_of_area_as_image`) or a render; never claim visual success without an image ([setup-guide.md](setup-guide.md), [core-workflow-guide.md](core-workflow-guide.md)).
- **Next steps:** look-dev in [materials-guide.md](materials-guide.md), organic finish in [sculpting-retopology-guide.md](sculpting-retopology-guide.md), framing in [cameras-guide.md](cameras-guide.md).

## Common Pitfalls

- **Bevel modifier ignores edges, bevels everything, or does nothing** — `limit_method` is not angle-based or the angle limit does not match the model → use `BEVEL` with `limit_method='ANGLE'` and `angle_limit=math.radians(30)`; switch to `limit_method='WEIGHT'` with `bevel_weight_edge` values for selective bevels, and keep `width` positive and below the shortest neighboring edge.
- **Cylinder or box caps shade curved or dented after bevel + smooth shading** — weighted normals are missing, or sharp edges are being averaged → add `WEIGHTED_NORMAL` after `BEVEL` with `keep_sharp=True` and `weight=50` (`mode='FACE_AREA'`, `apply_stack` adds this in `midpoly`/`render`); it works on smooth-shaded faces, which `apply_stack` sets by removing `sharp_face`.
- **Lumpy snow/displaced surface stays flat, slides across the object, or inflates** — `DISPLACE` has no texture, the wrong coordinates, or too much strength → add a `CLOUDS` texture, set `texture_coords='LOCAL'`, `mid_level=0.5`, a small `strength`, and enough vertex density (Subdivision before Displace).
- **Bevel width is wrong on scaled objects and `transform_apply` fails in MCP-run code** — bevel width is a local modifier distance, and `bpy.ops.object.transform_apply` hits operator-context issues → bake scale with `obj.data.transform(Matrix.Diagonal((sx, sy, sz, 1.0)))` then `obj.data.update()`; see [core-workflow-guide.md](core-workflow-guide.md).
- **Visible seam where two primitives meet** — parts abut at exactly aligned faces, and cylinder-against-cube joins read as a hard boundary → overlap parts 5–15 mm at every join, smooth-shade rounded parts, or Boolean UNION same-material parts into one mesh.
- **Elongated subject renders as a thin pole** — the object or camera is oriented so the view looks down the thin axis → orient the broad axis toward the camera (for a front camera on −Y, rotate a local-Y-broad blade 90° around Z) and verify framing with [cameras-guide.md](cameras-guide.md).
- **Pinching or blobby shading after adding Subdivision** — Subdivision placed before Bevel, Boolean n-gons left in place, or poles on the highlight path → keep Bevel before Subdivision, clean Boolean n-gons to quads or use Bevel + Weighted Normal, move poles off highlights, and space support loops evenly.
- **Boolean cut disappears, leaves slivers, or produces garbage** — cutter is open/non-manifold, coplanar or tangent with the surface, or uses an unsuitable solver → use a closed manifold cutter with outward normals, intersect decisively, avoid coplanar faces, keep `solver='EXACT'` as default, use `'MANIFOLD'` on closed manifold operands, and avoid `'FLOAT'` on coplanar input (valid solvers are only `EXACT`, `MANIFOLD`, `FLOAT`).
- **Boolean is slow or wrecks topology on a dense mesh** — Boolean is placed after Subdivision or on a highly subdivided target → keep Boolean before Bevel and Subdivision, use simpler cutter geometry, and remember cutter UVs are often unusable for a unique bake.
- **Bevel vanishes near a notch or corner** — clamp overlap stops the bevel at the shortest neighboring edge → move the cut, simplify the corner, or reduce the bevel width/segments; keep `use_clamp_overlap=True`.
- **Flat panel shows a diagonal gradient** — smooth faces, weighted normals, and a triangulated non-planar n-gon → mark sharp boundaries (`sharp_edge`), split the non-planar n-gon deliberately, or keep the panel flat-shaded.
- **Round edges look faceted** — too few segments where the silhouette is visible → for projected radius `r` pixels, radial error is `r × (1 − cos(π/n))` for `n` segments; pick `n` at delivery size (3–4 on general hard-surface, more on hero close-ups).
- **Scene reads as "default cube" hard 90° edges** — raw unbevelled edges look unrealistic → add an angle-limited Bevel (0.02 m, 3 segments is a safe start for 1 m props; smaller for thin parts).
- **Mirror symmetry mismatches or leaves cracks** — symmetry done by duplicate-and-flip, or Mirror placed after Bevel/Subdivision → put the Mirror modifier first with `use_axis[0]=True`, `use_clip=True`, `use_mirror_merge=True`, `merge_threshold=0.001`.
- **`Mesh.use_auto_smooth` attribute is missing** — it no longer exists in Blender 5.3 → use `bpy.ops.object.shade_auto_smooth(angle=...)` (adds a Smooth by Angle modifier; run with `temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob])`) or set `sharp_edge`/`sharp_face` attributes directly.
- **`apply_stack` reports "SKIPPED: mesh has shape keys"** — topology-changing modifiers cannot be applied to a shape-keyed mesh → bake or remove shape keys first, or leave the stack live (`apply=False`); always read `applied` and keep the live construction file.
- **`apply_stack` leaves modifiers out of order or drops your setup** — it only replaces its recorded `HS_*` modifiers and appends after existing ones → add Mirror/Array/Solidify before calling it, pass every cutter and setting again on `--apply`, and pass explicit `objects` (omitting them resolves the selection or all visible meshes).
- **Converted curves or Booleans leave doubled vertices, flipped normals, or black faces** — conversions and Booleans introduce seams and inconsistent winding → run `remove_doubles(threshold=0.0001)` and `normals_make_consistent(inside=False)` in Edit Mode, then `shade_smooth()`.
- **Loop-cut operator returns `{'CANCELLED'}` or does nothing from MCP code** — `bpy.ops.mesh.loopcut_slide` depends on an interactive viewport context and fails headless → script edge loops with `bmesh.ops.subdivide_edges(bm, edges=..., cuts=1, use_grid_fill=True)` or `bpy.ops.mesh.subdivide`, and reserve Loop Cut for interactive use.
- **bmesh edits vanish after the snippet returns** — `bmesh.from_edit_mesh` edits were never flushed → call `bmesh.update_edit_mesh(obj.data)` before leaving Edit Mode; for `bmesh.new()` + `from_mesh` call `bm.to_mesh(me)`, `bm.free()`, then `me.update()`.
- **Blade tip looks chisel-flat or leaves stacked coincident vertices** — tip made by scaling top vertices toward zero → collapse top vertices onto the centerline and merge them (`bmesh.ops.remove_doubles` or Edit Mode Remove Doubles) into a single point.
- **Chair reads as plastic-wrapped rectangles** — only seat, four legs, and a back panel were modeled → add tapered legs, four stretchers (cross-axis 4 cm higher), 4–6 back slats, and a top rail overlapping the slat tops; see [Real-World Dimensions](#real-world-dimensions).
- **Character built from primitives looks nothing like the request** — primitives cannot recess eye sockets or carve facial planes, so a sphere with cube nose and ears stays an abstract stand-in → treat primitives-only as a concept silhouette and use sculpting + retopology ([sculpting-retopology-guide.md](sculpting-retopology-guide.md)) or reference reconstruction for production characters.
- **Curve object is invisible or has no thickness** — no bevel is set → set `curve.bevel_depth > 0` for a round tube or assign a `bevel_object`, and set `use_fill_caps=True` to close tube ends.
- **Bevel object sweeps a flat ribbon or twisted shape** — the bevel profile curve is not closed → use the closed Bezier circle primitive or set `use_cyclic_u=True` on the profile spline; for rectangular trim use a closed `POLY` spline with `dimensions='2D'`.
- **Tiny sweep produces far more polygons than expected** — profile and path `resolution_u` multiply (default 12 on a 4-point circle profile + 3-point path gives 1296 verts) → lower profile `resolution_u` to ~6 and path `resolution_u` to ~8 (456 verts), or convert and decimate for export.
- **Swept object slides backward or bends on the wrong axis** — path direction is reversed or `deform_axis` does not match the array offset axis → reverse the path spline (Edit Mode Switch Direction or rebuild the points in reverse) and pair `relative_offset_displace=(1, 0, 0)` with `deform_axis='POS_X'`.
- **Array-along-curve units pile up or distort into blocks** — unit origin is not at the curve start, or continuous geometry lacks subdivisions along the deform axis → align the unit at the path start, keep Array before Curve, and add segments along X when the piece must bend (rigid beads can stay low-poly).
- **Curve profile or taper helper remains visible in the render** — `PRO-*` helper curves were not cleaned up after converting the sweep → hide or delete profile and taper curves once the mesh is converted.
- **Screw modifier yields a flat disc or a sideways lathe** — the profile curve does not lie in the plane containing the screw axis (a 2D curve in XY revolved around Z is flat), or it sits on the axis → build a 3D profile in the XZ plane for `axis='Z'` (X = radius > 0, Z = height), and set `use_merge_vertices=True` for full revolutions.
