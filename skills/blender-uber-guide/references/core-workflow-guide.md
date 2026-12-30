# Core Workflow Reference Guide

Scope: the shared execution model, MCP tool contract, scene audit, bpy patterns, naming and handoff rules, production workflow order, quality refinement loop, and Blender 5.3 API notes that every other guide builds on.

Pairs with [setup-guide.md](setup-guide.md): run that preflight first whenever the Blender MCP connection is unknown, new, or failing. Domain recipes live in the sibling `*-guide.md` files linked throughout; this guide owns the rules they share.

## Contents

- [Execution Model](#execution-model) — [Tool Contract](#tool-contract) · [Visual Validation Checkpoint](#visual-validation-checkpoint) · [Viewport to Material Preview](#viewport-to-material-preview) · [World Reset Helper](#world-reset-helper)
- [Scene Audit and Setup](#scene-audit-and-setup) — [Inspect Before Imposing](#inspect-before-imposing) · [Units, Origins and Transforms](#units-origins-and-transforms) · [Collections, Naming and Organization](#collections-naming-and-organization) · [Libraries and Dependencies](#libraries-and-dependencies)
- [bpy Patterns](#bpy-patterns) — [Create a Mesh from Data](#create-a-mesh-from-data) · [bmesh Edit and Write-back](#bmesh-edit-and-write-back) · [Bulk Coordinates and Attributes](#bulk-coordinates-and-attributes) · [Operator Context Overrides](#operator-context-overrides) · [Evaluated Meshes and Depsgraph](#evaluated-meshes-and-depsgraph) · [Bake Transforms into Mesh Data](#bake-transforms-into-mesh-data) · [Nodes, Modifiers and Animation](#nodes-modifiers-and-animation) · [Save Checkpoints](#save-checkpoints)
- [Naming and Handoffs](#naming-and-handoffs) — [Naming Conventions](#naming-conventions) · [Assembly Order](#assembly-order) · [Multi-Skill Precedence](#multi-skill-precedence) · [Conflict Rules](#conflict-rules) · [Handoff Artifacts and Contracts](#handoff-artifacts-and-contracts)
- [Pro Workflow](#pro-workflow) — [The 11-Step Canonical Order](#the-11-step-canonical-order) · [Move-On Triggers](#move-on-triggers) · [Sub-Skill Chain by Request](#sub-skill-chain-by-request) · [Time Budget (Hero Still)](#time-budget-hero-still) · [Critique Protocol](#critique-protocol) · [Recovery Patterns](#recovery-patterns) · [Pro Habits](#pro-habits)
- [Quality Refinement Loop](#quality-refinement-loop)
- [Blender 5.3 API Notes](#blender-53-api-notes) — [5.3.1 Corrective Release Checks](#531-corrective-release-checks) · [Core and Properties](#core-and-properties) · [Mesh and Modeling](#mesh-and-modeling) · [Nodes and Compositing](#nodes-and-compositing) · [Materials and Rendering](#materials-and-rendering) · [Animation and Rigging](#animation-and-rigging) · [Add-ons, UI and VSE](#add-ons-ui-and-vse) · [5.3 Additions](#53-additions)
- [Scripts](#scripts) — [Runner Discovery and Catalog](#runner-discovery-and-catalog) · [Runner Flags and Exit Codes](#runner-flags-and-exit-codes) · [Tool Output Contract](#tool-output-contract)
- [Common Pitfalls](#common-pitfalls)

## Execution Model

Interactive work runs through the official Blender Lab MCP (`blender` server) against a running Blender 5.3+ GUI; reproducible scripted jobs can instead run headless through `run_in_blender.py` (see [Scripts](#scripts)). Pick one execution path per task. If the `blender` server or its tools are missing or a call cannot reach Blender, stop and run [setup-guide.md](setup-guide.md); never guess a connection fix or mutate the scene blind.

### Tool Contract

Discover exact tool names and argument schemas with your MCP client's tool listing/discovery before calling; never guess tool names or argument shapes.

| Tool | Kind | Use |
|---|---|---|
| `execute_blender_code` | mutating / arbitrary | Run Python with `bpy` inside the live Blender GUI; assign `result`. |
| `get_blendfile_summary_path_info` | read-only | Open `.blend` path info; returns an envelope even for an unsaved file. |
| `get_blendfile_summary_datablocks` | read-only | Datablock inventory summary. |
| `get_objects_summary` | read-only | Collection/object tree summary; entries expose dimensions, not mesh counts. |
| `get_object_detail_summary` | read-only | One object's detail by `name`; dimensions, not vertex/face counts. |
| `get_screenshot_of_window_as_image` | screenshot (GUI only) | Full window including UI, panels, overlays. |
| `get_screenshot_of_area_as_image` | screenshot (GUI only) | One area, e.g. `{ area_ui_type: "VIEW_3D" }`; uses the context area when it matches, else the largest matching area; in Quad View captures all quadrants. |
| `get_screenshot_of_window_as_json` | read-only | Layout, areas, and active-object description. |
| `render_viewport_to_path` / `render_thumbnail_to_path` | render | Perform a normal render into the MCP scratch directory; read the returned `result.filepath`. Details → [rendering-guide.md](rendering-guide.md). |
| `search_api_docs` | docs | Query the bundled Blender API/manual RST docs. |

`execute_blender_code` contract:

- **Fresh namespace every call.** Only datablocks in `bpy.data` and saved files persist between calls — never Python variables. Re-import `bpy`, `math`, `bmesh`, `numpy`, and skill scripts in every call.
- **Top-level exec, no `return`.** Assign a JSON-serialisable dict to `result`; a top-level `return` is a `SyntaxError`.
- **Preserve backslashes across the MCP transport.** Python source passes through a string/JSON layer that can interpret `\n`, `\t`, and similar escapes; escape backslashes or use a raw string/transport encoding so Python escapes and raw Windows paths reach Blender intact.
- **Envelope:** `{"status": "ok", "result": ...}` or `{"status": "error", "message": "<traceback>"}`. Check the outer `status` and any inner `result.status`; a call that returns without throwing is not proof of success.
- **Timeout: 300 s.** Chunk work into small calls. After a timeout, inspect the scene before retrying; never replay a mutation or resubmit a running render blindly.
- **`print()` output is captured** when present, but a structured `result` is the reliable channel.

Example Python source for `execute_blender_code`:

```python
import bpy
ob = bpy.data.objects.get("GEO-crate")
result = {
    "objects": [o.name for o in bpy.data.objects],
    "verts": len(ob.data.vertices) if ob and ob.type == "MESH" else None,
}
```

Before editing, confirm the open scene, frame, mode, and exact object names (read-only summary tools, plus `env_report.run()` or a small read-only `execute_blender_code` query where needed). Work on the user's live scene as-is: preserve unsaved state and never reset the scene just to get a clean context.

### Visual Validation Checkpoint

Numeric checks can pass while the picture is wrong. After every render or screenshot, inspect the image itself (for render tools, read the returned `filepath`):

- Subject is visible and recognisable — not a thin streak, not magenta-flooded, not buried in shadow.
- Proportions match the reference or real-world dimensions.
- Composition is sensible — subject in frame, not clipped at the edges, not microscopic in a corner.
- Materials show surface variation; flat colour or missing textures fail the check.
- Expected objects exist, names match, counts are sane, and the file actually exists on disk.

If the image is obviously wrong, do not report success. Identify the specific defect, fix it, re-render, and re-check. Rendering settings and look-dev recipes live in [rendering-guide.md](rendering-guide.md), [lighting-guide.md](lighting-guide.md), and [cameras-guide.md](cameras-guide.md).

### Viewport to Material Preview

Blender defaults the viewport to Solid shading, which ignores materials and shows flat grey. As the last step before reporting, switch every 3D viewport to Material Preview (live GUI only; guard `bpy.context.screen`, which is `None` in background):

```python
import bpy

screen = bpy.context.screen
if screen:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            for space in area.spaces:
                if space.type == "VIEW_3D":
                    space.shading.type = "MATERIAL"   # or "RENDERED" for full quality
                    space.shading.use_scene_lights = True
                    space.shading.use_scene_world = True
```

Skip only when the user explicitly asked to leave the viewport alone.

### World Reset Helper

Previous runs can leave a broken world — especially an `Environment Texture` node with `image=None` cascading into Background, which floods renders magenta. For a new scene build, reset the world to a neutral baseline before composition. In Blender 5.3 worlds use their node tree directly (`world.use_nodes` is deprecated), and a new world already has a tree:

```python
import bpy

def reset_world(scene, color=(0.04, 0.04, 0.05, 1.0), strength=0.4):
    """Clear broken world nodes and rebuild a neutral Background -> Output World."""
    world = scene.world or bpy.data.worlds.new("World")
    if world.users > 1:
        world = world.copy()   # leave shared worlds untouched
    scene.world = world
    nodes = world.node_tree.nodes
    for node in list(nodes):
        nodes.remove(node)
    output = nodes.new("ShaderNodeOutputWorld")
    bg = nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = color
    bg.inputs["Strength"].default_value = strength
    world.node_tree.links.new(bg.outputs["Background"], output.inputs["Surface"])
    return world
```

If the user wants HDRI lighting, override this afterwards with a loaded `.hdr` image and verify the Environment Texture node's `image` is not `None`; lighting recipes live in [lighting-guide.md](lighting-guide.md). Do not reset a world the user deliberately authored.

## Scene Audit and Setup

### Inspect Before Imposing

Inspect the file before imposing a collection scheme. Preserve the project's naming, unit convention, and library boundaries. Ask for a physical reference only when scale affects the result and the file gives no reliable anchor.

- **[`env_report.py`](../scripts/env_report.py)** — Blender build, scene, camera, full-frame render size after scaling, pixel aspect, effective fps, engines, GPU, enabled add-ons, units, colour management, object kinds, datablock counts, and optional bounded inventory (`--limit N`, `--match "Hero*"`).
- **[`scene_audit.py`](../scripts/scene_audit.py)** — units, transform/naming/collection/material issues, images, orphans, linked libraries, optional fixes (`--fix scale|paths|purge`). It exits Edit Mode first. Object checks scope to explicit `--objects`, else selected, else visible objects; images, libraries, and orphan counts are file-wide.

```powershell
python ../scripts/run_in_blender.py --blend asset.blend --tool env_report -- --limit 25
python ../scripts/run_in_blender.py --blend asset.blend --tool scene_audit -- --objects GEO-crate GEO-lid
```

Live MCP import (re-import in each call; `run()` edits the session, saving is separate):

```python
import sys
scripts = r"<skill-dir>/scripts"
if scripts not in sys.path:
    sys.path.insert(0, scripts)
import env_report, scene_audit

result = {
    "env": env_report.run(limit=10),
    "audit": scene_audit.run(objects=["GEO-crate"]),
}
```

A numbered duplicate or an off-centre pivot can be intentional; read `issues` as findings, not automatic errors.

### Units, Origins and Transforms

- A new real-world scene starts at metric scale `1.0`. An existing unit scale changes the conversion from scene distances to metres; changing unit settings alone never resizes geometry. Validate dimensions against a known feature (product spec, measured doorway).
- Keep origins meaningful: a door at its hinge, modular pieces at a shared snap point, a standing character between the feet, a freestanding prop on its contact plane — unless the destination engine requires another pivot.
- Inspect non-uniform and negative scale before beveling, simulating, rigging, baking, or exporting. Applying transforms changes local coordinates, animation, distances, and sometimes face winding. Check parents, constraints, linked data, shape keys, and modifiers first.
- `--fix scale` bakes **rotation and scale** on eligible static single-user meshes only; inspect `skipped_scale` for the rest. `--fix paths` makes image/file paths relative. `--fix purge` recursively deletes unused data including unassigned actions and materials — use only for an approved cleanup on a copy.
- After any fix, reopen the saved file from a clean session and verify dimensions, child transforms, shading, and alignment.

```powershell
python ../scripts/run_in_blender.py --blend asset.blend --tool scene_audit -- --objects GEO-crate --fix scale --save adjusted.blend
python ../scripts/run_in_blender.py --blend adjusted.blend --tool scene_audit -- --objects GEO-crate
```

### Collections, Naming and Organization

Organize for reuse by separating source, delivery, helpers, and references. Example layout for a self-contained prop:

```text
ASSET_Crate
├── Source       Crate_high and construction cutters
├── Delivery     SM_Crate_LOD0, SM_Crate_LOD1
├── Collision    UCX_SM_Crate_00
├── Bake         cages and matching helpers
└── Reference    scale proxy, reference planes
```

- Use collections (not parenting) for grouping; an object can live in several collections. Helpers stay out of export and render targets.
- Keep stable names across reimports. For a new collection exporter, reuse the existing exporter on reruns and resolve the destination explicitly:

```python
with bpy.context.temp_override(collection=col):
    assert bpy.ops.collection.exporter_add(name="IO_FH_gltf2") == {"FINISHED"}
    ex = col.exporters[-1]
    ex.export_properties.filepath = bpy.path.abspath("//export/Crate.glb")
    assert bpy.ops.collection.exporter_export(index=len(col.exporters) - 1) == {"FINISHED"}
```

- `export_asset` includes children and may temporarily reveal explicitly requested objects; check which collection owns the actual delivery. See [export-optimization-guide.md](export-optimization-guide.md).
- Asset marking: `ob.asset_mark()` then `ob.asset_generate_preview()`; set description, license, author, tags, and catalog UUID on `ob.asset_data`. Preserve existing UUIDs in `blender_assets.cats.txt` at the library root (`UUID:Path/Sub:Simple Name` records). Register a library in preferences only when requested.

### Libraries and Dependencies

- **Append** (`link=False`) for an independent local copy; **link** (`link=True`) for source-update workflows. Linked data needs a library override to edit poses or permitted properties: `ob.override_hierarchy_create(scene, view_layer)`.
- Append/link from another `.blend`:

```python
import bpy
with bpy.data.libraries.load(src_blend, link=False) as (data_from, data_to):
    data_to.materials = [n for n in data_from.materials if n == "MAT-steel"]
```

- Resolve linked image paths with `bpy.path.abspath(image.filepath, library=image.library)`. Check tiled images, image sequences, external caches, and missing libraries separately; packing images alone does not guarantee portability.
- Reopen the handoff from a clean session and verify the intended scene, active camera or asset collection, linked paths, and any exported file. Geometry checks → [asset-qa-guide.md](asset-qa-guide.md); exported file checks → [export-optimization-guide.md](export-optimization-guide.md).

## bpy Patterns

Core rules that apply to every snippet in this skill:

- **Prefer data APIs** (`bpy.data`, `bpy.context`) over operators — no selection juggling, works headless and live. When an operator is unavoidable, give it an explicit context override.
- **Check operators:** call `op.poll()` when context is uncertain and assert the return is `{'FINISHED'}`.
- **Re-acquire references** after edits, modifier changes, or ID removal (`bpy.data.*.remove`); a stale reference raises `ReferenceError` or reads old geometry. Refresh with `bpy.context.view_layer.update()` and a fresh evaluated depsgraph.
- **Use stable identifiers, not localized display names.** Nodes: match `node.type` / `node.bl_idname` (e.g. `BSDF_PRINCIPLED`). Sockets: look up by identifier or `inputs.get(name)` and raise a clear error if missing; Mix nodes expose duplicate display names. Introspect unknown RNA with `dir(obj)`, `T.bl_rna.properties.keys()`, `T.bl_rna.functions.keys()`, or `op.get_rna_type().properties`.
- **Mode matters.** Most data API work and operators expect Object Mode; only Edit Mode exposes `bmesh.from_edit_mesh`.

### Create a Mesh from Data

Fastest path, no operators or selection state:

```python
import bpy
verts = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
me = bpy.data.meshes.new("GEO-quad")
me.from_pydata(verts, [], [(0, 1, 2, 3)])
me.validate()
me.update()
ob = bpy.data.objects.new("GEO-quad", me)
bpy.context.scene.collection.objects.link(ob)
```

### bmesh Edit and Write-back

Object-mode bmesh (build or regenerate geometry, then write to the mesh and free):

```python
import bmesh, bpy
me = bpy.data.meshes.new("GEO-block")
bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1.0)
bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.05, segments=2, affect="EDGES", profile=0.5)
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
bm.to_mesh(me)
bm.free()
```

Edit Mode uses the mesh's live bmesh — do **not** free it, and flush changes:

```python
bm = bmesh.from_edit_mesh(me)
bmesh.ops.translate(bm, verts=bm.verts[:], vec=(0.0, 0.0, 0.1))
bmesh.update_edit_mesh(me)
```

If a bmesh edit appears stale, update the mesh (`me.update()`) and refresh the depsgraph before reading evaluated data. Copying/swapping mesh data is a last resort; never remove a mesh still used by other objects.

### Bulk Coordinates and Attributes

Use `foreach_get` / `foreach_set` with typed NumPy arrays instead of per-vertex Python loops. `mathutils` buffers are float32, so match the dtype; views may be non-contiguous.

```python
import bpy, numpy as np
me = bpy.data.meshes["GEO-quad"]
co = np.empty(len(me.vertices) * 3, dtype=np.float32)
me.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
co[:, 2] += 0.5
me.vertices.foreach_set("co", co.ravel())
me.update()
```

Generic attributes work on any domain; colour attributes are separate:

```python
attr = me.attributes.get("mask") or me.attributes.new("mask", "FLOAT", "POINT")
attr.data.foreach_set("value", [0.0, 0.5, 1.0, 1.0])  # one per vertex; GEO-quad has 4
col = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
me.color_attributes.active_color = col
```

### Operator Context Overrides

Operators that need selection or an active object work headless/live when wrapped in `temp_override`, provided the operator's `poll()` passes:

```python
with bpy.context.temp_override(object=ob, active_object=ob,
                               selected_objects=[ob], selected_editable_objects=[ob]):
    assert bpy.ops.object.modifier_apply(modifier="Weld") == {"FINISHED"}
```

If an operator still fails, check mode (Object Mode), `op.poll()`, required object type, and whether the data is linked or multi-user.

### Evaluated Meshes and Depsgraph

Read modifier results without modifying the object:

```python
dg = bpy.context.evaluated_depsgraph_get()
eo = ob.evaluated_get(dg)
tmp = eo.to_mesh()
n_faces = len(tmp.polygons)          # read evaluated geometry
eo.to_mesh_clear()
baked = bpy.data.meshes.new_from_object(eo)  # persistent copy if needed
```

Always call `to_mesh_clear()` after `to_mesh()`. Re-fetch the depsgraph after any scene change instead of reusing an old one.

### Bake Transforms into Mesh Data

Prefer direct mesh transforms over `bpy.ops.object.transform_apply`, which is operator-context-sensitive inside MCP-run code. Bake scale with `Matrix.Diagonal`:

```python
import bpy
from mathutils import Matrix

ob = bpy.data.objects["GEO-crate"]
if ob.data.users > 1:
    ob.data = ob.data.copy()            # never transform shared mesh data
sx, sy, sz = ob.scale
ob.data.transform(Matrix.Diagonal((sx, sy, sz, 1.0)))
ob.data.update()
ob.scale = (1.0, 1.0, 1.0)
bpy.context.view_layer.update()
```

For rotation plus scale in one pass, decompose `matrix_basis` and use `Matrix.LocRotScale(None, rot, sca)` then reset `ob.matrix_basis = Matrix.Translation(loc)`. Check for negative scale first: a negative determinant flips face winding, so recalculate normals afterwards.

### Nodes, Modifiers and Animation

- **Materials:** `bpy.data.materials.new("MAT-x")` already contains Principled BSDF + Material Output in 5.3. Find nodes by `node.type` (e.g. `BSDF_PRINCIPLED`) and fetch sockets with `.inputs.get(name)`. Shader socket names and node recipes → [materials-guide.md](materials-guide.md).
- **Geometry Nodes modifier inputs:** `getattr(mod.properties.inputs, sock.identifier).value = 2.0` (the old `mod["Socket_2"]` dictionary form is gone). `sock` comes from `ng.interface.new_socket(...)`. Details → [geometry-nodes-guide.md](geometry-nodes-guide.md).
- **Keyframes:** the simple route `ob.keyframe_insert("location", frame=1)` creates action + slot. For explicit F-curves use the slotted API:

```python
from bpy_extras import anim_utils
act = bpy.data.actions.new("GEO-crate_Move")
ob.animation_data_create()
ob.animation_data.action = act
slot = ob.animation_data.action_slot or act.slots.new(id_type="OBJECT", name=ob.name)
ob.animation_data.action_slot = slot
cb = anim_utils.action_ensure_channelbag_for_slot(act, slot)
fc = cb.fcurves.ensure("location", index=0, group_name="Object Transforms")
fc.keyframe_points.insert(1, 0.0)
fc.keyframe_points.insert(24, 2.0)
```

Details → [animation-guide.md](animation-guide.md). **Drivers:** prefer simple expressions (`var`, `x * 0.5`, `max(a, b)`) that evaluate without Python auto-execution, and `SUM`/`AVERAGE` driver types when they suffice. **Handlers/timers** (live sessions and add-ons): register on `bpy.app.handlers.frame_change_post` and remove when done; `bpy.app.timers.register(fn, first_interval=0.5)` repeats while `fn` returns a float and stops on `None`.

### Save Checkpoints

- Save with `bpy.ops.wm.save_as_mainfile(filepath=absolute_path, check_existing=False, copy=True)` for a checkpoint copy that leaves the current open file unchanged. Without `copy=True` the operator saves the open file and updates `bpy.data.filepath` to the saved `.blend` — both forms work from MCP code.
- Save a copy before irreversible edits; never overwrite a user file without instruction. Prefer incremental names (`scene_v01.blend`, `scene_v02.blend`).
- `batch_process` and `check_export` run in disposable background processes because they replace the open file; see [pipeline-automation-guide.md](pipeline-automation-guide.md) and [export-optimization-guide.md](export-optimization-guide.md).
- In-session script runs: `run()` edits the current session where applicable; saving is separate (runner scripts handle `--save` for you; from MCP call `save_as_mainfile` explicitly).

## Naming and Handoffs

### Naming Conventions

Inspect the file first; preserve an existing consistent convention. For new scenes use Blender Studio style prefixes:

| Prefix | Meaning | Example |
|---|---|---|
| `GEO-` | Geometry / mesh objects | `GEO-sword_blade` |
| `MAT-` | Materials | `MAT-steel_brushed` |
| `LGT-` | Lights | `LGT-key` |
| `CAM-` | Cameras | `CAM-hero` |
| `ARM-` | Armatures / rigs | `ARM-character` |
| `COL-` | Collections | `COL-Delivery` |
| `WGT-` | Custom bone shapes / widgets | `WGT-foot_ik` |

- Side suffixes `.L` / `.R` for paired parts; never leave default names (`Cube.027`) — `scene_audit` flags default names and `.001`-style duplicate suffixes.
- Engine-bound handoffs commonly use `SM_` (static mesh), `SK_` (skeletal mesh), `M_` (material), `UCX_` (collision), and `T_<Name>_BC` / `_N` / `_ORM` (textures), with `.L` / `.R` preserved on bones. Pick one scheme per project, keep names stable across reimports, and export below by exact name.
- Helpers stay out of export and render targets; the `Delivery` collection owns the actual delivery object.

### Assembly Order

Follow the 11-step canonical order in [Pro Workflow](#pro-workflow) for generic scene builds. Reference-locked work (source templates, orthographic references, brand mascots, fit validation) overrides that order with the precedence below.

### Multi-Skill Precedence

When a task spans several guides, one guide orchestrates and each following stage consumes the previous stage's artifact. For reference/template/brand work the reference-locked order wins over the generic production order:

1. **Pipeline and conflict policy** — this guide; if output is rejected or the issue recurs, run the [Quality Refinement Loop](#quality-refinement-loop) before further product edits.
2. **Source manifest and source-of-truth classification** — [reference-validation-guide.md](reference-validation-guide.md) (reference analysis / validator).
3. **View consistency and coordinate contract** (orthographic registration) — [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md).
4. **Rigid feasibility and canonical view policy** (multiview constraint solver) — [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md).
5. **Fit-repair queue** when validation fails (fit repair optimizer) — [reference-validation-guide.md](reference-validation-guide.md).
6. **Part segmentation** — split structural vs decorative masks → [reference-reconstruction-guide.md](reference-reconstruction-guide.md).
7. **Geometry generation** — contour mesh, wireframe, or generic modeling → [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md), [reference-reconstruction-guide.md](reference-reconstruction-guide.md), [modeling-guide.md](modeling-guide.md).
8. **Boundary and landmark fitting** — [reference-reconstruction-guide.md](reference-reconstruction-guide.md) and [reference-validation-guide.md](reference-validation-guide.md) (landmark fit repair).
9. **UV and texture fit** — geometry must be locked before final UV writes → [uv-texturing-guide.md](uv-texturing-guide.md).
10. **Render / compare / adjust loop** (multiview fit loop) — [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md).
11. **Look calibration** — only after geometry and UV gates → [reference-validation-guide.md](reference-validation-guide.md) with [materials-guide.md](materials-guide.md), [lighting-guide.md](lighting-guide.md), and [rendering-guide.md](rendering-guide.md).
12. **Export, then animation** — export only after validation gates → [export-optimization-guide.md](export-optimization-guide.md); animate only after static fit acceptance → [animation-guide.md](animation-guide.md).

### Conflict Rules

- **Source conflict beats implementation.** If templates disagree, stop claiming final fit and write a conflict report.
- **Front-view brand read beats side/back/top** unless the canonical view policy says otherwise.
- **Reference-locked geometry beats generic modeling.** Do not primitive-first rebuild after a contour/source mask exists.
- **UV/texture fit waits for geometry lock.** Texture audit may run in parallel, but final UV assignment waits.
- **Lighting/look waits for material and camera lock.** Never tune lights to compensate for wrong geometry or UVs.
- **Export waits for validation.** No final `.glb` without pass/fail reports.

Parallel lanes allowed after blockers clear: atlas region classification while geometry is repaired; lighting reference statistics while UVs are prepared; export target checks while visual validation is pending; validation tooling improvements anytime (must not mutate product geometry). Sequential gates run in order: source conflict / multiview rigidity → structural part count → front geometry → multiview geometry → UV/material texture fit → lighting/look → export/animation.

### Handoff Artifacts and Contracts

Keep these artifacts in the pipeline output folder for any non-trivial multi-skill task:

- `reference_manifest.json` — source roles, expected parts, validation thresholds.
- `registration_report.json` — canonical view policy, scale/axis contract, per-view transformation.
- `atlas_regions.json` — named UV/atlas regions and mappings.
- `validation/multiview_fit_report.json` and `validation/*_overlay.png` — measured fit results and visual overlays.
- `ALIGNMENT_REPAIR_QUEUE.json` (or equivalent) — emitted when gates fail.
- `BUILD_NOTES.md` — decisions, unresolved conflicts, handoff status.

| Handoff | Input | Output | Gate / rule |
|---|---|---|---|
| Reference analysis → registration | source image folders | `reference_manifest.json` with roles, expected parts, thresholds | Registration must not invent part counts; it consumes the manifest. |
| Registration → contour/mesh generation | `registration_report.json`, canonical view policy, scale/axis contract | geometry recipe parameters, reference planes/cameras | Honor coordinate contract: front = X/Z, side = Y/Z, top = X/Y. |
| Contour/mesh → UV fitting | locked structural mesh names, source masks/contours, atlas regions | active UV maps, material assignments | UV fitting may analyse atlas regions early; final UV writes wait for stable topology or stable projected bounds. |
| UV/material → lighting/look | texture-fit report, material node graph, target look images | calibrated material values, emission strengths, aura/HUD colour, lights, render settings | Lighting must not hide geometry or UV errors. |
| Validation → repair optimizer | multiview fit reports, texture/look reports | dependency-ordered repair queue | Repair optimizer owns sequential/parallel scheduling after failures. |
| Repair optimizer → export | all gates passed or documented conflict policy | final `.blend`, base `.glb`, optional context/aura `.glb`, build notes | Export refuses final export when validation gates are missing. |

## Pro Workflow

Use this order as the planner for any multi-step scene request; load the specific guide for each stage when the task reaches it. Reference-locked tasks defer ordering to the precedence in [Naming and Handoffs](#naming-and-handoffs).

### The 11-Step Canonical Order

```text
1.  Reference + plan          → State the goal; gather visual references
2.  Block-out                 → Primitives only, at correct scale; validate composition
3.  Camera + composition lock → Pick focal length; frame the shot
4.  Light pass v1             → Three-point lighting; no colour yet
5.  Refine geometry           → Replace primitives with real models
6.  Materials v1              → Flat colours; values before colour
7.  Light pass v2             → Add colour; tune ratios
8.  Detail pass               → Sculpting, fine textures, polish
9.  Final render              → Production samples + denoising
10. Composite                 → Colour grade, glare, vignette
11. Export / output           → Target platform format
```

Why this order:

- **Blockout before detail:** a 30-minute primitive blockout exposes composition and camera flaws before expensive modeling.
- **Lighting before materials:** materials read correctly only under real lighting; matching materials in flat lighting guarantees rework.
- **Values before colour:** grayscale value structure carries the image; colour is decoration on top.
- **Detail last:** detail is the most expensive work per visual impact; invest only after silhouette, lighting, and materials are validated.
- **Composite last:** non-destructive 10% polish; it cannot fix bad lighting or wrong composition.

Deviations: existing-scene iteration skips to step 5+ on affected parts only; animation inserts blocking at step 5 and refines animation at step 8; asset-library dressing can start at lighting (step 4); tutorial/reference recreation may follow the original order. When in doubt, follow the order.

### Move-On Triggers

| Stage | Move on when… |
|---|---|
| Block-out | Camera framing reads from a thumbnail; silhouette tells the story. |
| Forms refinement | Forms read clearly at the rendered resolution; no "guess what this is" parts. |
| Light v1 | Subject pops from the background; shadows describe form. |
| Materials v1 | Grayscale values match the reference; recognisable without colour. |
| Light v2 | Colour mood matches the reference; the eye is led to the subject. |
| Detail | Within ~30% time budget; value-add ratio is dropping. |
| Composite | Image holds at thumbnail size and at 100% zoom. |

### Sub-Skill Chain by Request

| Request type | Chain (in order) |
|---|---|
| Hero shot of a prop or object | this guide → [modeling-guide.md](modeling-guide.md) → [materials-guide.md](materials-guide.md) → [lighting-guide.md](lighting-guide.md) → [cameras-guide.md](cameras-guide.md) → [rendering-guide.md](rendering-guide.md) → [compositing-guide.md](compositing-guide.md) |
| Render an existing scene cinematically | this guide → [cameras-guide.md](cameras-guide.md) → [lighting-guide.md](lighting-guide.md) → [rendering-guide.md](rendering-guide.md) → [compositing-guide.md](compositing-guide.md) |
| Make a 3D logo for the web | this guide → [modeling-guide.md](modeling-guide.md) → [materials-guide.md](materials-guide.md) → [lighting-guide.md](lighting-guide.md) → [rendering-guide.md](rendering-guide.md) → [export-optimization-guide.md](export-optimization-guide.md) |
| Animate a turntable | this guide → [modeling-guide.md](modeling-guide.md) → [materials-guide.md](materials-guide.md) → [cameras-guide.md](cameras-guide.md) → [animation-guide.md](animation-guide.md) → [rendering-guide.md](rendering-guide.md) |
| Set up a studio scene | this guide → [cameras-guide.md](cameras-guide.md) → [lighting-guide.md](lighting-guide.md) → (then the user adds models) |
| Full production pipeline | this guide → [modeling-guide.md](modeling-guide.md) → [materials-guide.md](materials-guide.md) → [lighting-guide.md](lighting-guide.md) → [cameras-guide.md](cameras-guide.md) → [rendering-guide.md](rendering-guide.md) → [export-optimization-guide.md](export-optimization-guide.md) |
| Game-ready / real-time asset | this guide → [modeling-guide.md](modeling-guide.md) → [uv-texturing-guide.md](uv-texturing-guide.md) → [texture-baking-guide.md](texture-baking-guide.md) → [materials-guide.md](materials-guide.md) → [export-optimization-guide.md](export-optimization-guide.md) → [asset-qa-guide.md](asset-qa-guide.md) |
| Match a template, reference, or brand asset | this guide → [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md) / [reference-reconstruction-guide.md](reference-reconstruction-guide.md) → [reference-validation-guide.md](reference-validation-guide.md) — reference-locked precedence overrides the generic order |
| Output is sub-par or the issue keeps recurring | [Quality Refinement Loop](#quality-refinement-loop) first, then retry with the responsible guide |

### Time Budget (Hero Still)

| Stage | % of total time |
|---|---|
| Reference + planning | 5–10% |
| Block-out + camera | 10–15% |
| Lighting setup | 10–20% |
| Modeling refinement | 30–40% |
| Materials + textures | 15–20% |
| Final render + composite | 5–10% |

Anti-pattern: 90% modeling, 10% lighting. Lighting and materials are what make a model look good; great geometry under bad lighting renders worse than mediocre geometry under great lighting.

### Critique Protocol

Run this every couple of hours, not only at the end:

1. **Squint** — blur the eyes or view a thumbnail. Is the composition still readable?
2. **Greyscale** — do the values work independently of colour?
3. **Flip horizontal** — catches asymmetry and blind spots.
4. **Compare to reference** — side by side at the same size.
5. **Walk away** — 30 minutes, then come back fresh.

### Recovery Patterns

| Symptom | First check | Fix |
|---|---|---|
| Render looks "flat" | Lighting variety | Add a rim light; increase the fill ratio difference. |
| Render looks "too dark" | Exposure or HDRI strength | Raise exposure about +0.5, or raise world/HDRI strength. |
| Render looks "too bright" | View transform | Use AgX instead of Standard. |
| Materials look "plastic-y" | Roughness uniform | Add procedural roughness variation. |
| Render looks "videogame-y" | Hard shadows + sharp geometry | Soft area lights + bevel edges. |
| Anatomy / proportions wrong | Reference closed or skipped | Reopen the reference; compare landmarks. |
| Render takes hours | Sample count / bounces | 256 samples + denoise; lower light-path bounces. |
| Animation jitters | Sub-frame mismatch | Bake simulations; check `frame_step`. |

### Pro Habits

Name things immediately; save incremental versions; use collections for grouping; apply rotation + scale before export; test renders at low quality first; critique harshly and often; reuse asset libraries; pack textures for sharing; delete unused data periodically. Avoid tweaking individual vertices where a modifier achieves the same result, and avoid adding more lights when fixing one bad light would solve the problem.

## Quality Refinement Loop

Use when output is rejected, sub-par, fails validation, or the same issue repeats. Do not keep tweaking blindly — convert failure into evidence and, only when explicitly in scope, a reusable generic lesson.

| Phase | Do | Exit criterion |
|---|---|---|
| 1. **Freeze** | Stop product mutations. Preserve the last accepted baseline and the failed artifact; name the failed version honestly; never overwrite accepted outputs. | Baseline and failure preserved. |
| 2. **Diagnose** | Capture the smallest evidence set: user feedback, source/reference files, current output path/version, relevant render/overlay/audit report, and scene/material/object inventory. Classify one primary dimension: geometry/silhouette/landmarks, multiview/depth consistency, UV/atlas/texture fit, closed-surface coverage, look/lighting calibration, animation/export truth, orchestration/handoff, or missing validator/helper. | One primary failure dimension named with evidence. |
| 3. **Decide** | Does the existing guide stack already cover this failure generically? Yes → repair the artifact with that guide. No → add/refine a generic method first, then repair. Repeated inter-guide failures → fix the handoff/precedence rule here, not just a leaf guide. | Gap decision recorded (e.g. `skill_gap_decision.json`). |
| 4. **Sanitize** | Strip project/client/asset names, secrets, raw logs, private paths, personal data, and copyrighted source content. Keep only reusable method, gates, scripts, and failure patterns; prefer deterministic checks for fragile audits. | Generic text only; no project specifics. |
| 5. **Validate** | Re-run the failing check against the failed artifact, compile any scripts, verify guide links/paths resolve, and record measurements. | `validation_report.json` with measured results. |
| 6. **Repair** | Rebuild or repair from the correct baseline using the improved method. Do not reuse rejected outputs except as labelled evidence. Re-render and visually re-check before claiming success. | New output passes checks + visual review. |

Hard rules:

- Do not bake task-specific examples into shared guides.
- Do not call overlay curves or planes "texture coverage" unless the real mesh surface also passes coverage gates.
- Do not tune lighting or materials to hide geometry or UV failures.
- Do not claim export support for effects that exist only in Blender Python or a render sequence.
- Patch shared guides only on explicit user request; artifact repair stays with the project files.
- Recommended artifacts near the project output: `RALPH_OR_QUALITY_LOOP_REPORT.md`, `failure_evidence/`, `skill_gap_decision.json`, `sanitization_report.json`, `validation_report.json`.

## Blender 5.3 API Notes

These are the current Blender 5.3 identifiers; the left column lists names and assumptions that no longer apply (they raise errors or are silently ignored). When unsure, inspect the running build (`dir(obj)`, `T.bl_rna.properties.keys()`, `op.get_rna_type().properties`) or query `search_api_docs`.

### 5.3.1 Corrective Release Checks

The 5.3.1 corrective release changed no API needed by these tools, but it fixed regressions whose outputs should be re-checked when upgrading or validating a project:

| Area | Re-check |
|---|---|
| Geometry Nodes | Inspect Image Texture colour space and compare field values or displacement against the source map. Use `Non-Color` for masks, heights, and numeric data; remove any 5.3.0 sRGB workaround only after comparing an evaluated sample (reading `image.pixels` alone does not measure what the graph consumed). Re-profile Sample Nearest Surface. |
| Shading and rendering | Check lighting node links after reopening; compare consecutive Cycles frames with persistent data and light contribution inside volumes. |
| Animation and faces | Prefer 5.3.1 before converting rotations on an empty action or applying driven shape keys to Basis; preserve a copy and compare poses or morphs. |
| Export and editorial | Repeat FBX re-import checks; re-evaluate tracked footage after changing tracking settings; check scene-strip view-layer bindings. |

### Core and Properties

| Avoid | Use in Blender 5.3+ |
|---|---|
| Dict access for RNA properties (`scene["cycles"]`) | Attribute access (`scene.cycles`); RNA props and ID-properties are separate. |
| `bpy.props` get-without-set or set-without-get | `options={'READ_ONLY'}` for read-only; a `set` callback without `get` is an error; callbacks keep default storage (no `get_transform`/`set_transform`). |
| Auto-loaded user site-packages | Not loaded by default; bundled Python is 3.13. |
| Uninitialised `gpu` in `--background` | Call `gpu.init()` first. |
| Deeply nested IDProperties | Capped at 1024 levels. |
| float64 mathutils buffers | Buffers are float32; NumPy views may be non-contiguous. |
| Relying on `bpy.data.all_ids` order | `bpy.data.all_ids` exists, but its iteration order is undocumented. |

### Mesh and Modeling

| Avoid | Use in Blender 5.3+ |
|---|---|
| `mesh.use_auto_smooth`, `auto_smooth_angle` | `bpy.ops.object.shade_smooth_by_angle(angle=...)` or the Smooth by Angle modifier asset. |
| `mesh.calc_normals_split()`, `loop.normal` | `mesh.corner_normals` (read-only) with `mesh.normals_domain`; `mesh.normals_split_custom_set(...)` works directly. |
| Face maps | Boolean face attribute. |
| Boolean solver `FAST` | Solvers `EXACT` (default), `FLOAT`, `MANIFOLD`. |
| Per-UV-map selection, `BMLoopUV.select*` | Shared `.uv_select_*` attributes with `bm.uv_select_flush()` etc.; UV pinning uses `*_ensure()` functions. |
| `brush.sculpt_tool`, `brush.use_airbrush`/`use_anchor`/`use_space`, `brush.use_automasking_*` | `brush.sculpt_brush_type` (brushes are assets), `brush.stroke_method`, `brush.mesh_automasking_settings.*`. |
| `tool_settings.unified_paint_settings`, tool-settings radial symmetry | `tool_settings.sculpt.unified_paint_settings`, `mesh.radial_symmetry`. |
| LoopTools add-on | Built in: `mesh.relax_edge_loops`, `mesh.curve_edge_loops_between_selected`, `mesh.fit_edge_loops_to_annotation`, `mesh.space_edge_loops_evenly`. |
| — | `mesh.primitive_quad_sphere_add(segments=4, method="EVEN_AREA")`. |

### Nodes and Compositing

| Avoid | Use in Blender 5.3+ |
|---|---|
| `ng.inputs.new()` / `ng.outputs.new()` | `ng.interface.new_socket(name, in_out="INPUT", socket_type="NodeSocketFloat")`. |
| `mod["Socket_2"] = 1.0`, `mod["Socket_2_use_attribute"]` | `getattr(mod.properties.inputs, sock.identifier).value = 1.0`; `.type = "ATTRIBUTE"`; `.attribute_name`. |
| Assuming Compare / Random Value socket identifiers | Look sockets up by name. |
| `scene.node_tree`, `scene.use_nodes = True` | 5.3 effect stack: `fx = scene.compositor_effects.new("Grade"); fx.node_group = group` (Group Input consumes the previous effect); `scene.compositing_node_group` is deprecated and replaces only the active effect's group. |
| `CompositorNodeMixRGB` | `ShaderNodeMix` with `data_type = "RGBA"`; re-check enabled inputs and output after changing type. |
| Color node output `"RGBA"` | `"Color"`. |
| `material.use_nodes = True`, `world.use_nodes = True` | Deprecated; new materials already have Principled + Output, and worlds use their node tree directly. |
| File Output `base_path`, `file_slots`, `layer_slots` | `directory`, `file_name`, `file_output_items`. |
| `SpaceNodeEditor.geometry_nodes_type` | `node_tree_sub_type`. |
| Point Density texture node | Removed; use current node equivalents. |
| Principled inputs `Subsurface`, `Specular`, `Transmission`, `Coat`/`Clearcoat`, `Sheen`, `Emission` | Weight-style names: `Subsurface Weight`, `Specular IOR Level`, `Transmission Weight`, `Coat Weight`, `Sheen Weight`, `Emission Color`; plus `Thin Wall`, `Diffuse Roughness`, `Thin Film Thickness/IOR`. Full socket list → [materials-guide.md](materials-guide.md). |

### Materials and Rendering

| Avoid | Use in Blender 5.3+ |
|---|---|
| Render engine `BLENDER_EEVEE_NEXT` | `BLENDER_EEVEE` (EEVEE is the default real-time engine; Cycles and Workbench remain `CYCLES`, `BLENDER_WORKBENCH`). |
| `material.blend_method`, `shadow_method` | `material.surface_render_method = "DITHERED"` or `"BLENDED"`; per-object `visible_shadow`. |
| `scene.eevee.use_gtao`, `gtao_distance` | `view_layer.eevee.ambient_occlusion_distance`. |
| Render pass names `DiffCol`, `Z`, … | Display names `Diffuse Color`, `Depth`, … |
| `image_settings.file_format = "FFMPEG"` alone | Set `image_settings.media_type = "VIDEO"` **before** `file_format = "FFMPEG"`; stills use `media_type = "IMAGE"` before `file_format = "PNG"`. |
| Filmic as the default view | AgX is the default view transform (Standard, AgX, Khronos PBR Neutral, ACES, Filmic, … remain available). Recipes → [rendering-guide.md](rendering-guide.md). |
| Assuming Cycles texture cache is off | `scene.render.use_texture_cache`, `use_auto_generate_texture_cache` (.tx). |
| `bgl`, `Image.bindcode`, GLSL-source shaders | `gpu` module, `gpu.texture.from_image()`. |
| Regex-parsing render progress logs | Log output format changed; parse files/results instead. |

### Animation and Rigging

| Avoid | Use in Blender 5.3+ |
|---|---|
| `action.fcurves`, `action.groups`, `action.id_root` | Slotted/layered actions: `cb = anim_utils.action_ensure_channelbag_for_slot(action, slot)` then `cb.fcurves.new/ensure/find`, `cb.groups`; slot uses `slot.target_id_type`. |
| `fcurves.new(path, index, action_group)` | `cb.fcurves.new(path, index=0, group_name="")`. |
| Setting `animation_data.action` alone | Also set/check `animation_data.action_slot` (auto-picked on assignment when suitable). |
| Legacy action conversion operator | Removed; all actions are layered. |
| `armature.layers`, `bone.layers`, bone groups | Bone collections: `arm.collections.new("FK")`, `bcoll.assign(bone)`, `bone.color.palette`, `pose_bone.color`. |
| `bone.select`, `select_head/tail` | `pose_bone.select`, `edit_bone.select_head/tail`. |
| `context.space_data.action` | Removed. |
| `con = constraints.new(type); con.name = n` | `constraints.new(type, name=n)`. |
| Rigify `pose.convert_rotation` | Pose Mode operator on selected bones: `bpy.ops.anim.rotation_mode_convert(mode=, bake=)`; per-bone/object `convert_rotation_mode` methods do not exist in Blender 5.3.0. Details → [animation-guide.md](animation-guide.md). |
| Weight Paint assuming auto-normalise off | `tool_settings.use_auto_normalize`, `use_multipaint`, `mesh.use_mirror_vertex_groups` default **on**; default brush weight action is "Add Weight". |
| Grease Pencil `insert_blank_frame(duration=)` timing | Frame duration disabled; the `duration=` argument is ignored. |

### Add-ons, UI and VSE

| Avoid | Use in Blender 5.3+ |
|---|---|
| `bl_info` dict add-on | Extension with `blender_manifest.toml`; see [addon-development-guide.md](addon-development-guide.md). |
| `UILayout.template_list(columns=)` | No effect (accepted but ignored). |
| `UIList.layout_type = "GRID"` | Removed. |
| `AssetHandle`, `context.active_file` | `AssetRepresentation`, `context.asset`. |
| `GPencilStroke`, `scene.grease_pencil` for annotations | `AnnotationStroke`, `scene.annotation`. |
| `GreasePencilv3`, `bpy.data.grease_pencils_v3` | `GreasePencil`, `bpy.data.grease_pencils`. |
| VSE `frame_final_start/end/duration` | `left_handle`, `right_handle`, `duration`. |
| VSE using `context.scene` | `context.sequencer_scene`. |
| VSE `overlap_mode="EXPAND"` | `"RIPPLE"` (`"OVERWRITE"`, `"SHUFFLE"` unchanged); strips are no longer clamped to content by default (`preferences.edit.clamp_strips_by_default`); `sequencer.update_scene_frame_range` is deprecated (scene strips follow their scene range). Details → [video-editing-guide.md](video-editing-guide.md). |
| USD export `export_textures`, `visible_objects_only` | Removed. |
| Asset library index assuming 0 = first library | List starts with "All Libraries", "Essentials" — index is offset. |
| glTF `export_image_add_webp`, `export_image_webp_fallback` | `export_image_add_compressed_images`, `export_compressed_images_type` (`"WEBP"` / `"KTX2"`), `export_compressed_images_fallback`. |
| glTF `at_collection_center` | `collection_center_mode` (`"WORLD_ORIGIN"`, `"CENTER_MASS"`, `"OBJECT_POSITION"`, `"INSTANCE_OFFSET"`). |

### 5.3 Additions

- **GPU backend:** Vulkan is the default on Windows/Linux; query `gpu.capabilities.ray_query_support_get()`.
- **Sky:** `sun_disc` now also lights the scene — keep `sun_disc=False` when a Sun lamp is the sun (see [lighting-guide.md](lighting-guide.md)).
- **Gaussian splats:** GN Import PLY output is `Geometry` (point cloud for Gaussian-splat PLYs, mesh otherwise); new `GeometryNodeImportSPZ` and `bpy.ops.wm.spz_import`; `PointCloud.type` is `POINTS` or `GAUSSIAN_SPLAT` with attributes `scale`, `rotation`, `radiance:base`, `radiance:sh_N`. Details → [splats-guide.md](splats-guide.md).
- **Collection importers (USD only):** `collection.importer` plus `bpy.ops.collection.importer_add` / `importer_import`.
- **Misc new API:** `colorspace_settings.interop_id` (names remain valid), `KDTree(n, dimensions=2)`, `UILayout.label_multiline()`, `window_manager.undo_stack`, `context.markers` / `selected_markers`, built-in `OpenEXR` and `opentimelineio` Python modules.

## Scripts

This skill bundles 47 scripts in `scripts/` — 45 catalog tools, live-only `track_camera.py`, and the host-side `run_in_blender.py` — plus the shared `_bpyx.py` helper; offline pure-`bpy`/stdlib helpers live in `scripts/analysis/`. Commands below use paths relative to this guide's folder (`references/`); from elsewhere use `<skill-dir>/scripts/run_in_blender.py`.

| Script | Purpose | Headless runner invocation |
|---|---|---|
| [`../scripts/env_report.py`](../scripts/env_report.py) | Blender build, engines, GPU, add-ons, units, render size, colour settings, scene stats, optional inventory | `python ../scripts/run_in_blender.py --blend file.blend --tool env_report -- --limit 20 --match "Hero*"` |
| [`../scripts/scene_audit.py`](../scripts/scene_audit.py) | Audit units, transforms, naming, collections, materials, images, libraries, orphans; optional `purge`/`scale`/`paths` fixes | `python ../scripts/run_in_blender.py --blend file.blend --tool scene_audit -- --objects GEO-crate --fix scale --save adjusted.blend` |
| [`../scripts/run_in_blender.py`](../scripts/run_in_blender.py) | Host-side headless launcher (system Python 3.9+, no `bpy`); finds Blender, runs one tool, prints JSON | `python ../scripts/run_in_blender.py --which` |

### Runner Discovery and Catalog

- `run_in_blender.py` resolves its catalog root as `Path(__file__).parents[2]` (the `skills/` directory), then globs `blender-*/scripts/*.py` for sibling skills that contain `SKILL.md`. This skill's directory name (`blender-uber-guide`) matches `blender-*`, so its scripts are discovered with no runner changes.
- Skipped by the catalog: `_`-prefixed helpers (`_bpyx.py`), `run_in_blender.py` itself, and `track_camera.py` (live-only, because Clip Editor operators need a real window — import it in the live MCP/GUI session and call `track_camera.run(clip=...)`; see [video-editing-guide.md](video-editing-guide.md)).
- `scripts/analysis/*.py` are offline pure-`bpy`/stdlib helpers; the glob is non-recursive, so they are never exposed as headless `--tool` entries, and their plain JSON/path stdout does not satisfy the runner's `@@JSON@@` contract — do not launch them through `run_in_blender.py` (positional `SCRIPT.py` mode exits 1 with "Script emitted no @@JSON@@ result"). Run the pure-stdlib helpers (`atlas_region_mapper.py`, `fit_repair_queue.py`, `landmark_fit_report.py`, `orbit_layout_manifest.py`, `view_constraint_report.py`) with system Python directly, e.g. `python ../scripts/analysis/orbit_layout_manifest.py --out manifest.json`; their workflows are documented in [uv-texturing-guide.md](uv-texturing-guide.md) (`atlas_region_mapper.py`), [animation-guide.md](animation-guide.md) (`orbit_layout_manifest.py`), and [reference-validation-guide.md](reference-validation-guide.md) / [multiview-reference-modeling-guide.md](multiview-reference-modeling-guide.md) (`fit_repair_queue.py`, `landmark_fit_report.py`, `view_constraint_report.py`). Inside Blender/MCP, load the Blender-dependent helpers with `runpy.run_path(r"<skill-dir>/scripts/analysis/<helper>.py")` (or add `scripts/analysis` to `sys.path` and import the module, re-importing each call): `collision_preflight.py` exposes `validate_collider`, `collision_report`, and `export_collision_fbx` (documented in [export-optimization-guide.md](export-optimization-guide.md)); `multires_bake_export.py` exposes `bake_export_cage` (documented in [texture-baking-guide.md](texture-baking-guide.md)); `surface_texture_coverage_audit.py` has no callable `run()` and executes `main()` from `__main__`, parsing `sys.argv` — run it via `runpy.run_path(..., run_name="__main__")` with `sys.argv` rewritten to script + options (documented in [uv-texturing-guide.md](uv-texturing-guide.md)).
- Blender resolution order: `BLENDER_EXE` environment variable → `PATH` → standard install directories (newest version wins, including WSL2 + Windows Blender). `--which` prints the resolved executable.

### Runner Flags and Exit Codes

Runner flags come before `--`; tool arguments follow it. The positional `SCRIPT.py` path runs one runner-contract script (one that emits `@@JSON@@`) instead of `--tool NAME`.

| Flag | Meaning |
|---|---|
| `--list` | Print JSON `{"ok": true, "tools": {name: skill}}` for installed headless tools without launching Blender. |
| `--which` | Print the resolved Blender executable path. |
| `--tool NAME -- --help` | Print JSON option schema from the real parser: `dest`, `default`, `sets`, `type`, `nargs`, `required`, `choices`, `help`. |
| `--blend FILE` | Open an existing `.blend` as the input (mutually exclusive with `--empty`). |
| `--empty` | Start from factory empty scene (no cube, camera, or light); cannot combine with `--blend` or `--user-prefs`. |
| `--user-prefs` | Load user preferences and add-ons when they are part of the task (default is `--factory-startup`). |
| `--require-pass` | Exit 3 unless the last result has `pass=true`. |
| `--expr "..."` | Run a Python expression headlessly (for quick checks such as the Blender version). |
| `SCRIPT.py` | Run a single runner-contract script by path instead of `--tool NAME` (must print one `@@JSON@@` record via `_bpyx.cli`; not for `scripts/analysis/*.py`). |

Tool arguments after `--`:

- `--save NAME.blend` is CLI-only: `_bpyx.cli` pops `save`, calls `bpy.ops.wm.save_as_mainfile` only when the result has no `ok: false` (a missing `ok` counts as success), rejects non-`.blend` names, and adds `"saved": "<absolute path>"` to the result. Do not pass `save=` to `run()`: tools with `**_` silently ignore it and the rest raise `TypeError`. From MCP, saving is separate — call `bpy.ops.wm.save_as_mainfile(filepath=..., check_existing=False)` on a working copy. Feed the returned `saved` path to the next invocation.
- `--out PATH` is the conventional flag for file-producing tools (render sequences, exports, review shots, bake maps). A path beginning with `//` resolves beside the **input** `.blend`; for an unsaved scene use an absolute output path.
- `--objects A B ...` is the shared scope flag: exact object names, else selected, else visible objects depending on the tool.

Exit codes: `0` ran, `1` execution failed, `2` invalid request or Blender unavailable, `3` `--require-pass` was set and the last result did not have `pass=true`.

### Tool Output Contract

- Every tool follows one contract via `_bpyx.py`: `run(**kwargs) -> dict` for MCP/Python calls, and the CLI emits one compact `@@JSON@@{...}` line that the runner forwards as JSON. Execution failures return `{"ok": false, "error": "..."}`.
- `ok` reports execution; `pass` reports a check result. A completed check can return `ok: true` with `pass: false`, so always read `pass`, `warnings`, `skipped`, and domain fields such as `loops` or `solved` — not just exit status.
- Call from MCP by adding the scripts folder to `sys.path`, importing the module, and calling `run(**kwargs)` (re-import in each call):

```python
import sys
scripts = r"<skill-dir>/scripts"
if scripts not in sys.path:
    sys.path.insert(0, scripts)
import scene_audit

result = {"audit": scene_audit.run(objects=["GEO-crate"], fix=["paths"])}
```

- Headless: `python ../scripts/run_in_blender.py --tool <name> -- <tool args>` (one job per process; each invocation exits after its job). For an existing file read `--blend`; for a new asset use `--empty`.
- Workflow: run the stage tool, read `ok`/`pass`/warnings/`saved`, feed the saved path to the next tool, and inspect returned files. If a command fails after writing a file, check the last diagnostic and exact command first (`Blender` treats a stray path after `-P script.py` as another project); reopen the output to see which step actually failed.
- Finish geometry work with `qa_check` plus multi-angle visual inspection (`review_shots` or a viewport screenshot), and verify deliveries by reopening the scene or importing the export. Report measured numbers, paths, and any outstanding checks. See [asset-qa-guide.md](asset-qa-guide.md) and [export-optimization-guide.md](export-optimization-guide.md).

## Common Pitfalls

- **A Blender tool name is unknown or arguments are guessed** — official Lab MCP signatures are not reliable from memory → list the `blender` MCP server's tools and argument schemas through your MCP client first, then call the tool with its exact name and arguments.
- **`execute_blender_code` fails with a `SyntaxError` about `return`** — the tool executes top-level code, not a function body → assign a JSON-serialisable dict to `result` and do not use `return`.
- **Python backslashes vanish or Windows paths break inside `execute_blender_code`** — a JS template literal or JSON string layer interprets `\n`, `\t`, and similar escapes → use a raw/escaped transport encoding so the Python source reaches Blender with its backslashes intact.
- **A variable or import from a previous call is missing, or an object created in one call is not found in the next** — every `execute_blender_code` call starts a fresh Python namespace; only `bpy.data` persists → re-import all modules each call and identify objects by stable `bpy.data` name, never by a Python variable.
- **A call returns without an exception but the operation did not happen** — the official envelope can carry a Python traceback or an inner failure → check the outer `status` and any inner `result.status`; `isError=false` alone does not prove success.
- **A long call times out at 300 s** — the MCP client timeout is 300 s and a render or heavy operation may still be running → chunk work into smaller calls; after a timeout inspect the scene before retrying and never replay a mutation or resubmit a render blindly.
- **Summary tools show dimensions but no vertex/face counts** — official object summaries report dimensions and hierarchy, not mesh statistics → run bpy (`len(ob.data.vertices)`, `len(ob.data.polygons)`, evaluated `to_mesh()` counts) or `qa_check` for counts and geometry validation.
- **Screenshot return value is `null`/empty, yet an image is attached** — images are auto-downscaled to fit the 1 MiB MCP message limit (~768 KB raw PNG) and the tool's return value may be `null` → judge by the attached image, not the return value; for exact files render to disk instead.
- **`get_screenshot_*` fails or is rejected** — screenshots require an interactive Blender GUI and are rejected in background mode (`bpy.app.background`) → render instead in headless runs; never treat an unavailable screenshot as a successful visual check.
- **Quad View screenshot shows all four quadrants when one view is expected** — `get_screenshot_of_area_as_image({ area_ui_type: "VIEW_3D" })` captures the whole area including every quadrant → toggle Quad View off for single-view captures, or render through the camera instead.
- **`bpy.ops.screen.region_quadview()` fails from code** — the operator needs window/area/region context → call it with `bpy.context.temp_override(window=win, area=area, region=window_region)`; a successful toggle returns `{'FINISHED'}`.
- **Quad View layout or view flags are misunderstood** — after toggling, `space.region_quadviews` has 4 entries: `[0]` Top, `[1]` Front, `[2]` Right, `[3]` user perspective (same as `space.region_3d`) → set quad settings on index 2 (`q[2].lock_rotation = True`, `q[2].show_sync_view = True`); readback mirrors those flags on `q[0]`, `q[1]`, `q[2]`, while `q[3]`/`region_3d` stays the independent user view.
- **Quad View quadrants are off-centre or at different zoom** — each region has its own view state → set `view_location = (0.0, 0.0, 0.0)` and the same `view_distance` on `q[0..3]` and `region_3d`, then call `.update()` on each.
- **Viewport changes from code do not appear in the screenshot** — Blender buffers viewport redraws → force a redraw before capture: `with bpy.context.temp_override(window=win, area=area): bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)`.
- **Left/Bottom/Back views cannot be shown as locked quadrants** — `lock_rotation` restricts side quadrants to Top/Front/Right → temporarily set the user view (`region_3d`) to orthographic with quaternion `(w, x, y, z) = (0.5, -0.5, -0.5, -0.5)` for Left; other axis quaternions are Top `(0.7071, 0.7071, 0, 0)`, Front `(1, 0, 0, 0)`, Right `(0.5, 0.5, 0.5, 0.5)`; restore the saved perspective quaternion afterwards.
- **Quad View pan/zoom sync cannot be tested from code** — `bpy.ops.view3d.view_pan(...)` invoked via `temp_override` returns `{'PASS_THROUGH'}` and changes nothing → trust the documented `lock_rotation` / `show_sync_view` flags rather than trying to drive pan/zoom operators.
- **`bpy.ops.object.transform_apply` fails or behaves inconsistently inside MCP code** — operator context is unreliable in live `execute_blender_code` calls → bake scale directly with `obj.data.transform(Matrix.Diagonal((sx, sy, sz, 1.0))); obj.data.update()` (use `Matrix.LocRotScale` for rotation), and copy multi-user mesh data first.
- **`save_as_mainfile` does not behave as expected from MCP code** — the operator works from MCP code and changes `bpy.data.filepath` to the saved `.blend` → pass `check_existing=False`; use `copy=True` for a checkpoint copy that leaves the current open file unchanged, and never overwrite user files without instruction.
- **A Python reference is stale after edits or ID removal (`ReferenceError`, old geometry)** — removed datablocks or changed mesh/modifier data invalidate held references and evaluated data → re-acquire objects/data after edits and removals; call `bpy.context.view_layer.update()` and fetch a fresh evaluated depsgraph before reading.
- **An operator silently does nothing or raises a context error** — wrong mode, selection, or active object makes `poll()` fail → switch to Object Mode, wrap with `bpy.context.temp_override(...)`, check `op.poll()`, and assert the result is `{'FINISHED'}`.
- **A `bmesh` edit from Edit Mode reads back stale** — Edit Mode requires the live bmesh and a flush → use `bm = bmesh.from_edit_mesh(me)` and `bmesh.update_edit_mesh(me)` (do not free `bm` in Edit Mode); in object mode use `bm.to_mesh(me); bm.free()`; update the mesh and depsgraph if data still looks stale.
- **Node, socket, or property lookups fail on non-English Blender** — display names are localized → look up nodes by `node.type` / `bl_idname` and sockets by identifier or `inputs.get(name)`; introspect RNA with `bl_rna` rather than relying on UI labels.
- **Viewport still shows flat grey after materials are assigned** — default Solid shading ignores materials → switch 3D viewports to `shading.type = 'MATERIAL'` with `use_scene_lights = True` and `use_scene_world = True` before reporting.
- **Render is flooded magenta or the world looks broken** — a leftover world `Environment Texture` node with `image=None` cascades into Background → run the `reset_world` helper before building a new scene, and after loading an HDRI verify its image is not `None`.
