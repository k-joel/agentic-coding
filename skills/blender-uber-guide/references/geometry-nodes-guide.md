# Geometry Nodes Reference Guide

Scope: build, apply, inspect, and debug procedural Geometry Nodes modifiers in Blender 5.3+ from `bpy` or compact JSON specs using the bundled `gn_builder.py` script. Shader node trees belong to [materials-guide.md](./materials-guide.md), compositor trees to [compositing-guide.md](./compositing-guide.md), and both are out of scope here.

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract, read-only scene inspection, and save discipline. Run [setup-guide.md](./setup-guide.md) first when the MCP connection is not known to be live.

## Contents

- [Choose Geometry Nodes or Another Tool](#choose-geometry-nodes-or-another-tool)
- [Architecture: Node Groups, Interfaces, Modifiers](#architecture-node-groups-interfaces-modifiers)
- [Build With gn_builder.py](#build-with-gn_builderpy)
- [Invocation: MCP and Headless CLI](#invocation-mcp-and-headless-cli)
- [Spec Format](#spec-format)
- [Recipes](#recipes)
- [Inspect and Verify](#inspect-and-verify)
- [Stable Identifier Rules](#stable-identifier-rules)
- [Fields, Zones, and Performance](#fields-zones-and-performance)
- [Common Pitfalls](#common-pitfalls)

## Choose Geometry Nodes or Another Tool

Geometry Nodes is a visual field-and-attribute system attached to objects as modifiers. Use the cheapest tool that satisfies the requirement:

| Requirement | Use |
|---|---|
| Scatter or instance repeated parts on surfaces, vary instances | Geometry Nodes with instances (see [Scatter instances on a surface](#scatter-instances-on-a-surface)) |
| Parametric deformation, terrain-like displacement, time-driven motion | Geometry Nodes fields (`Set Position`, noise, `Scene Time`) |
| One-off Boolean cut | Boolean modifier — faster and simpler than mesh-to-volume Boolean in Geometry Nodes |
| Hard-surface modeling from scratch | Mesh edit mode ([modeling-guide.md](./modeling-guide.md)) |
| Character rigging / skinning | Armatures ([rigging-guide.md](./rigging-guide.md)) |
| Cloth, rigid-body, or fluid simulation | Physics modifiers ([simulation-guide.md](./simulation-guide.md)) |
| Preset terrain, biome layer, scatter prototype | Environment kits ([environment-kits-guide.md](./environment-kits-guide.md)) |
| Gaussian-splat point clouds | [splats-guide.md](./splats-guide.md) |
| Shader-node tree | [materials-guide.md](./materials-guide.md) |
| Compositor-node tree | [compositing-guide.md](./compositing-guide.md) |

Four concepts carry almost every graph:

- **Geometry** is a bag of attributes attached to domains: `POINT`, `EDGE`, `FACE`, `CORNER`, plus `CURVE` for curves, `INSTANCE` for instances, and `LAYER` where supported.
- **Attributes** are named data per element: built-ins such as `position`, `normal`, `uv_map`, and `material_index`, plus custom names such as `_height`.
- **Fields** are lazy expressions evaluated per element in the context of the node that consumes them — they are not computed once and stored.
- **Instances** are lightweight references (one source geometry plus per-instance transforms). 10,000 instanced trees cost far less than 10,000 realized copies.

## Architecture: Node Groups, Interfaces, Modifiers

A Geometry Nodes modifier is an object modifier of type `NODES` pointing to a `GeometryNodeTree` node group with `is_modifier = True`:

```text
Object mesh data ──▶ Modifier stack (top to bottom)
                       ... preceding modifiers ...
                       NODES modifier ──▶ GeometryNodeTree
                                           NodeGroupInput ─▶ nodes ─▶ NodeGroupOutput
                       ... following modifiers ...
                     ──▶ evaluated object (depsgraph) ──▶ render / screenshot / to_mesh()
```

- **Node group** (`bpy.data.node_groups`, type `GeometryNodeTree`) holds nodes, links, and the group interface. The interface defines the sockets shown on the modifier: geometry sockets pass the stream in and out; non-geometry sockets become editable modifier inputs.
- **Interface items** live in `tree.interface.items_tree`; each item has `.name` (display label), `.identifier` (stable `Socket_N`), `.in_out` (`"INPUT"` or `"OUTPUT"`), and `.socket_type` (`NodeSocketGeometry`, `NodeSocketFloat`, `NodeSocketInt`, …). Iteration order is not guaranteed to list inputs before outputs.
- **Modifier instance** stores the per-object values. Read and write them through `mod.properties.inputs.<socket.identifier>`: non-geometry inputs expose `.value`; field-capable inputs also expose `.type` (`"VALUE"` or `"ATTRIBUTE"`) and `.attribute_name`.
- **Evaluation order** follows the modifier stack. A GN modifier consumes geometry produced by modifiers above it; the source mesh datablock is never overwritten. Read the result from the evaluated depsgraph.

To build an editable modifier with plain `bpy` instead of `gn_builder.py`:

1. Create the tree and mark it as a modifier: `tree = bpy.data.node_groups.new("GN_Manual", "GeometryNodeTree"); tree.is_modifier = True`.
2. Add interface sockets; keep one `NodeSocketGeometry` input and one `NodeSocketGeometry` output.
3. Add `NodeGroupInput` and `NodeGroupOutput`, wire the nodes, then create and assign the modifier.
4. Set values through the interface identifier, then update the view layer before evaluating.

```python
import bpy

ob = bpy.data.objects["Panel"]
tree = bpy.data.node_groups.new("GN_Manual", "GeometryNodeTree")
tree.is_modifier = True
tree.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
steps = tree.interface.new_socket("Steps", in_out="INPUT", socket_type="NodeSocketInt")
steps.default_value, steps.min_value, steps.max_value = 1, 0, 4
tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

gin, gout = tree.nodes.new("NodeGroupInput"), tree.nodes.new("NodeGroupOutput")
sub = tree.nodes.new("GeometryNodeSubdivideMesh")
tree.links.new(gin.outputs["Geometry"], sub.inputs["Mesh"])
tree.links.new(gin.outputs["Steps"], sub.inputs["Level"])
tree.links.new(sub.outputs["Mesh"], gout.inputs["Geometry"])

mod = ob.modifiers.new("GN_Manual", "NODES")
mod.node_group = tree
getattr(mod.properties.inputs, steps.identifier).value = 2
```

Use `gn_builder.py` for anything beyond a trivial tree: it creates interface sockets, lays out nodes, applies modifier inputs, and stages rebuilds safely.

## Build With gn_builder.py

`gn_builder.py` builds a node tree from a compact spec, validates it in a staged candidate before replacing a previously generated tree, attaches it as an editable `NODES` modifier, sets exposed inputs, and reports evaluated mesh counts. It also describes node types' sockets and properties from the installed Blender build.

| Script | Role | From MCP | Headless |
|---|---|---|---|
| `../scripts/gn_builder.py` | Build/rebuild trees from specs, apply modifiers, set inputs, describe node types | `sys.path.insert(0, r"<skill-dir>/scripts"); import gn_builder as g; g.run(**kwargs)` | `python ../scripts/run_in_blender.py --tool gn_builder -- --spec ...` |
| `../scripts/run_in_blender.py` | Host-side headless launcher (system Python 3.9+, locates Blender, prints JSON results) | — | `python ../scripts/run_in_blender.py --list`, `--which`, `--blend FILE`, `--empty` |

`g.run()` and the CLI share four options, plus CLI-only `--save`:

| `g.run()` keyword | CLI flag | Meaning |
|---|---|---|
| `spec` | `--spec FILE.json` | Spec as a Python `dict` from MCP, or a JSON file path string. A string passed to `g.run(spec=...)` is opened as a file path. |
| `apply_to` | `--apply OBJECT` | Target object name. Adds a `NODES` modifier, or reuses the existing modifier when rebuilding the same generated tree. Geometry trees only. |
| `set` | `--set Key=Value ...` | List of `"Key=Value"` strings from MCP; zero or more assignments after `--set` on the CLI (`nargs="*"`). Non-empty input requires `apply_to`; an empty `--set` is a no-op. |
| `describe_types` | `--describe TYPE ...` | One or more node type identifiers; returns sockets and properties instead of building. |
| — | `--save FILE.blend` | CLI only: save after a run whose result is not `ok: false`; adds `"saved"` with the absolute path. |

CLI details verified from `--help`: `--set` and `--describe` consume values until the next flag, so quote assignments containing spaces (`--set "Label=hello world"`). `--save` requires a `.blend` filename. Execution errors print `{"ok": false, "error": "TypeName: message"}` and exit `1` in background; a completed build returns `ok: true` on exit `0`.

### Describe node types before building

Call `g.run(describe_types=[...])` / `--describe` against the installed build instead of trusting tutorial socket names. Result schema:

```json
{"ok": true,
 "nodes": {
   "GeometryNodeSubdivideMesh": {
     "inputs": [["Mesh", "GEOMETRY"], ["Level", "INT", 1]],
     "outputs": [["Mesh", "GEOMETRY"]],
     "props": {}},
   "GeometryNodeDistributePointsOnFaces": {
     "inputs": [["Mesh", "GEOMETRY"], ["Selection", "BOOLEAN", true], ["Density", "VALUE", 10.0], ["Seed", "INT", 0]],
     "outputs": [["Points", "GEOMETRY"], ["Normal", "VECTOR", [0.0, 0.0, 0.0]], ["Rotation", "ROTATION", [0.0, 0.0, 0.0]]],
     "props": {"distribute_method": ["RANDOM", "POISSON"], "use_legacy_normal": "BOOLEAN"}}}}
```

- `inputs` and `outputs` are `[name, type]` or `[name, type, default]`; names are the display names of the installed build.
- `props` lists writable non-`Node` properties: enum properties show their valid identifiers (use those in a spec's `props`), other properties show their RNA type (`"BOOLEAN"`, `"INT"`, …). Read-only properties are omitted.
- An unknown type yields `{"error": "Error: Node type ... undefined"}` under that node and top-level `"ok": false`.
- Only **enabled** sockets of the node's default mode/data type are listed. Dynamic sockets change when a prop such as `distribute_method` or `data_type` changes; see [Dynamic socket inspection](#dynamic-socket-inspection).

### `run()` return schema

| Call | Result |
|---|---|
| `describe_types=[...]` | `{"ok": bool, "nodes": {type: {"inputs": [...], "outputs": [...], "props": {...}} or {"error": str}}}` |
| `spec=...`, no `apply_to` | `{"ok": true, "tree": str, "nodes": int, "links": int}` — an unused built tree gets a fake user so it survives save |
| `spec=...`, `apply_to="Panel"` | Above plus `"modifier": mod.name`, `"evaluated": {"verts": int, "faces": int}` or `None`, and `"node_warnings": [str, ...]` only when warnings exist (max 10) |

- `evaluated` counts realized mesh geometry from the evaluated object's `to_mesh()` after `bpy.context.view_layer.update()`. Instance-only and curve outputs can legitimately report 0 verts/faces. The source mesh datablock stays intact: a one-quad `Panel` at `Steps=2` returns `{"verts": 25, "faces": 16}` while the base mesh still has 4 verts and 1 face.
- `node_warnings` forwards `mod.node_warnings` messages and adds a Blender 5.3.0 Image Texture notice when the tree contains `GeometryNodeImageTexture`: 5.3.0 can sample sRGB as raw data (#166995) — recheck the graph on 5.3.1.
- The tool also accepts `tree` kinds `shader` and `compositor`; those trees are covered in [materials-guide.md](./materials-guide.md) and [compositing-guide.md](./compositing-guide.md). `--apply` rejects them (`--apply requires a geometry tree`).

### Managed trees and safe rebuilds

- **Ownership tag.** Every tree `gn_builder` creates is tagged `_bas_created_by = "gn_builder:<tree name>"`. A spec cannot overwrite an existing datablock without that exact tag: `ValueError: 'ArtistTree' is an existing artist datablock. Give the spec a new name`. This protects hand-built artist node groups.
- **New graph → new name.** Give every new spec a unique tree name. Renaming or duplicating a generated tree breaks the tag match (the marker keeps the old name), so the renamed tree is treated as an artist datablock afterwards.
- **Same name → staged replace.** Re-running a spec with the name of a previously generated tree populates a candidate first, then swaps it in: an existing modifier on the target pointing at the old tree is reused (no duplicate stacks), other users are remapped, and the old tree is removed. If anything fails (bad socket, bad input, bad link), the candidate and trial modifier are deleted and the previous tree stays attached unchanged.
- **Stale references.** A successful rebuild removes the old tree datablock, so a Python variable holding `mod.node_group` from before the rebuild raises `ReferenceError: StructRNA of type GeometryNodeTree has been removed`. Re-read `mod.node_group` after each `run()`.

## Invocation: MCP and Headless CLI

### From MCP (`execute_blender_code`)

Discover the tool with `search({ namespace: "blender", query: "execute_blender_code" })`, then run Python that assigns `result` (no top-level `return`; see [core-workflow-guide.md](./core-workflow-guide.md)). Replace `<skill-dir>` with the absolute path of this skill folder.

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import gn_builder as g

spec = {
    "name": "GN_PanelResolution",
    "inputs": [["Geometry", "GEOMETRY"], ["Steps", "INT", 1, {"min": 0, "max": 4}]],
    "outputs": [["Geometry", "GEOMETRY"]],
    "nodes": {"sub": ["GeometryNodeSubdivideMesh"]},
    "links": [["in.Geometry", "sub.Mesh"], ["in.Steps", "sub.Level"], ["sub.Mesh", "out.Geometry"]],
}
result = g.run(spec=spec, apply_to="Panel", set=["Steps=2"])
```

Keep specs as dicts in MCP; passing a string makes `run()` open it as a JSON file. `set` is a list of `"Key=Value"` strings, not a dict.

### From the headless runner (system Python → background Blender)

Commands use `../scripts/` relative to this guide's directory (`references/`); from the workspace root use `skills/blender-uber-guide/scripts/run_in_blender.py` instead.

```powershell
# Option schema as JSON (prints the schema without building a scene)
python ../scripts/run_in_blender.py --tool gn_builder -- --help

# Describe sockets and properties from the installed Blender build
python ../scripts/run_in_blender.py --empty --tool gn_builder -- --describe GeometryNodeSubdivideMesh GeometryNodeSetShadeSmooth

# Build a spec on Panel in an existing blend, set exposed inputs, save a working copy
python ../scripts/run_in_blender.py --blend panel.blend --tool gn_builder -- --spec subdivide.json --apply Panel --set Steps=2 --save procedural.blend
```

- `--tool gn_builder` selects the installed tool; `python ../scripts/run_in_blender.py --list` lists tools and `--which` prints the Blender executable it will use.
- Always save to a working copy (`--save procedural.blend`) and check the JSON result; `--save` writes only when the run succeeds and reports the absolute path in `"saved"`.
- A headless run evaluates the current frame only; it does not step the timeline. Frame-dependent zones need a GUI bake (see [Fields, Zones, and Performance](#fields-zones-and-performance)).

## Spec Format

A geometry spec is a JSON object. `name` is required; everything else is optional as the graph requires.

| Key | Shape | Notes |
|---|---|---|
| `name` | string | Node group name, unique for a new graph. |
| `tree` | `"geometry"` | Default `"geometry"`. Only geometry trees can be attached with `apply_to` / `--apply`. |
| `inputs`, `outputs` | list of `[Name, TYPE, default?, constraints?]` | Interface sockets. `TYPE` is one of `GEOMETRY`, `FLOAT`, `INT`, `BOOLEAN`/`BOOL`, `VECTOR`, `COLOR`/`RGBA`, `STRING`, `OBJECT`, `COLLECTION`, `MATERIAL`, `IMAGE`, `ROTATION`, `MATRIX`, `MENU`, `BUNDLE`, `CLOSURE`. `default` is applied when the socket has a default value. `constraints` is an optional dict: `min` → `min_value`, `max` → `max_value`; other keys are set verbatim on the socket (for example `description`, `subtype`). |
| `nodes` | dict `key → type` or `[type, props?, input_defaults?, item_collections?]` | `key` becomes `node.name` and `node.label`; keep keys dot-free. `props` sets writable node properties (`data_type` is special-cased; enum identifiers come from `--describe`). `input_defaults` sets socket defaults by name/identifier after nodes exist. `item_collections` maps a collection property to a list of constructor arg lists, for example `{"repeat_items": [["GEOMETRY", "Geometry"], ["FLOAT", "Value"]]}`; each declared collection is cleared before items are added, replacing defaults, so include `["GEOMETRY", "Geometry"]` to keep a Repeat/Simulation output's geometry passthrough. |
| `pairs` | list of `[in_key, out_key]` | Pairs zone input/output nodes via `pair_with_output`. Applied after node creation and before defaults and links, so zone sockets exist by link time. |
| `links` | list of `[from_ref, to_ref]` | Refs are `node.Socket`, `node.<index>`, or `in`/`out` for group input/output. Resolution checks the enabled socket `identifier` first, then the enabled display `name`; an unresolved ref raises `KeyError` listing the enabled socket names. Single-input targets reject a second link (`... has more than one incoming link`); multi-input sockets such as `Join Geometry` accept several. |

- The builder creates `NodeGroupInput` and `NodeGroupOutput` automatically as `in` and `out`; do not list them in `nodes`. Geometry trees get `is_modifier = True`.
- Typed socket defaults (`OBJECT`, `COLLECTION`, `MATERIAL`, `IMAGE`) and typed node props are datablock names resolved against `bpy.data.objects`, `bpy.data.collections`, `bpy.data.materials`, or `bpy.data.images`; a missing name raises `ValueError: object 'Nope' not found`.
- Link resolution prefers identifiers over display names, so `smooth.Geometry` finds Set Shade Smooth's socket whose display name is `Mesh`. Positional refs (`math.0`, `math.1`) are the practical choice when two enabled sockets share one display name.

### Setting modifier inputs (`set` / `--set`)

- Keys are non-geometry **interface input names** (`.name`). Non-empty `set` / `--set` values require `apply_to` / `--apply`; otherwise `--set needs --apply OBJECT` is raised (an empty `--set` list is a no-op and bypasses the guard).
- Value parsing: `int`, then `float`; comma-separated numbers become a tuple of floats (`Offset=1,2,3`); `true`/`false` become booleans; other text stays a string (`Label=hello world`, quote it on the CLI). `OBJECT`, `COLLECTION`, `MATERIAL`, `IMAGE` values resolve by datablock name.
- Prefix a value with `@` on a field-capable numeric, vector, or boolean socket to switch that input to attribute mode: `Density=@paint_mask` sets `.type = "ATTRIBUTE"` and `.attribute_name = "paint_mask"`. String sockets keep the literal text including `@`; typed `OBJECT`, `COLLECTION`, `MATERIAL`, and `IMAGE` inputs need a datablock name instead (for example `Instance=Tree`).
- Duplicate keys in one list collapse to the last value. An unknown key raises `ValueError: unknown modifier input 'Nope'. Available: ['Steps']`. Geometry sockets are filtered out and cannot be set with `set`.

```python
result = g.run(spec=scatter_spec, apply_to="Ground",
               set=["Density=20", "Seed=3", "Instance=Tree", "Scale Min=0.8", "Scale Max=1.2"])
# Field-driven input: switches Density to ATTRIBUTE "paint_mask"
result = g.run(spec=scatter_spec, apply_to="Ground", set=["Density=@paint_mask"])
```

## Recipes

Every spec below was executed on Blender 5.3.0 through `gn_builder.run()` (describe, apply, `set`, evaluated check).

### Subdivide a mesh

```json
{"name": "GN_PanelResolution",
 "inputs": [["Geometry","GEOMETRY"], ["Steps","INT",1,{"min":0,"max":4}]],
 "outputs": [["Geometry","GEOMETRY"]],
 "nodes": {"sub": ["GeometryNodeSubdivideMesh"]},
 "links": [["in.Geometry","sub.Mesh"], ["in.Steps","sub.Level"], ["sub.Mesh","out.Geometry"]]}
```

On a one-quad `Panel`, `apply_to="Panel", set=["Steps=2"]` returns `{"ok": true, "tree": "GN_PanelResolution", "nodes": 3, "links": 3, "modifier": "GN_PanelResolution", "evaluated": {"verts": 25, "faces": 16}}`. `Steps=4` gives 289 verts / 256 faces; the source mesh stays at 4 verts / 1 face.

### Scatter instances on a surface

```json
{"name": "GN_Scatter",
 "inputs": [["Geometry","GEOMETRY"], ["Density","FLOAT",10,{"min":0}], ["Seed","INT",0],
            ["Instance","OBJECT"], ["Scale Min","FLOAT",0.8], ["Scale Max","FLOAT",1.2]],
 "outputs": [["Geometry","GEOMETRY"]],
 "nodes": {
   "dist": ["GeometryNodeDistributePointsOnFaces", {"distribute_method":"RANDOM"}],
   "obj":  ["GeometryNodeObjectInfo", {"transform_space":"RELATIVE"}],
   "rnd":  ["FunctionNodeRandomValue", {"data_type":"FLOAT"}],
   "inst": ["GeometryNodeInstanceOnPoints"],
   "join": ["GeometryNodeJoinGeometry"]},
 "links": [["in.Geometry","dist.Mesh"], ["in.Density","dist.Density"], ["in.Seed","dist.Seed"],
           ["in.Instance","obj.Object"], ["dist.Points","inst.Points"], ["obj.Geometry","inst.Instance"],
           ["dist.Rotation","inst.Rotation"],
           ["in.Scale Min","rnd.Min"], ["in.Scale Max","rnd.Max"], ["in.Seed","rnd.Seed"], ["rnd.Value","inst.Scale"],
           ["inst.Instances","join.Geometry"], ["in.Geometry","join.Geometry"], ["join.Geometry","out.Geometry"]]}
```

```powershell
python ../scripts/run_in_blender.py --blend scene.blend --tool gn_builder -- --spec scatter.json --apply Ground --set Density=20 Seed=3 Instance=Tree "Scale Min=0.8" "Scale Max=1.2"
```

- Apply to the scatter surface (`Ground`); `Instance=Tree` resolves to the prototype object. `Distribute Points on Faces` (RANDOM) outputs `Points` and a surface-aligned `Rotation`; `Random Value` (FLOAT) drives uniform scale; `Join Geometry` keeps the original surface alongside the instances.
- `evaluated` for the scatter counts the realized surface only (a one-quad ground reports 4 verts / 1 face regardless of instance count) — verify the instances visually or realize them before exporting.
- To vary prototypes per point, enable `Pick Instance` on `Instance on Points` and drive `Instance Index` from an integer `Random Value`; feed the prototype set from a `Collection Info` node.

### Pipe or cable along a curve

```json
{"name": "GN_Pipe",
 "inputs": [["Geometry","GEOMETRY"], ["Radius","FLOAT",0.05], ["Resolution","INT",12]],
 "outputs": [["Geometry","GEOMETRY"]],
 "nodes": {"circle": ["GeometryNodeCurvePrimitiveCircle"],
           "c2m": ["GeometryNodeCurveToMesh", {}, {"Fill Caps": true}],
           "smooth": ["GeometryNodeSetShadeSmooth"]},
 "links": [["in.Resolution","circle.Resolution"], ["in.Radius","circle.Radius"],
           ["in.Geometry","c2m.Curve"], ["circle.Curve","c2m.Profile Curve"],
           ["c2m.Mesh","smooth.Geometry"], ["smooth.Geometry","out.Geometry"]]}
```

- Apply to a curve object (`bpy.data.curves.new("Path", "CURVE")` with a spline): the curve feeds `Curve to Mesh`, the circle is the profile, and `{"Fill Caps": true}` is an input default on the node's `Fill Caps` socket. Add a `Resample Curve` node for even segment spacing.
- `smooth.Geometry` is the socket identifier; `--describe` prints Set Shade Smooth's sockets as `Mesh` because that is their display name.

### Repeat zone

```json
{"name": "GN_Repeat", "inputs": [["Geometry","GEOMETRY"], ["Count","INT",3]], "outputs": [["Geometry","GEOMETRY"]],
 "nodes": {"rin": ["GeometryNodeRepeatInput"], "rout": ["GeometryNodeRepeatOutput"],
           "sub": ["GeometryNodeSubdivideMesh", {}, {"Level": 1}]},
 "pairs": [["rin","rout"]],
 "links": [["in.Count","rin.Iterations"], ["in.Geometry","rin.Geometry"], ["rin.Geometry","sub.Mesh"],
           ["sub.Mesh","rout.Geometry"], ["rout.Geometry","out.Geometry"]]}
```

- `pairs: [["rin","rout"]]` pairs the zone input/output; `Count=3` on one quad returns 81 verts / 64 faces.
- The repeat output starts with one `Geometry` item. Add evolving values with the fourth node field on the output, for example `["GeometryNodeRepeatOutput", {}, {}, {"repeat_items": [["GEOMETRY", "Geometry"], ["FLOAT", "Value"]]}]`; the matching `Geometry` and `Value` sockets then exist on both `rin` and `rout`, and you can accumulate with a `ShaderNodeMath` (for example `rin.Value → math.0`, `math.Value → rout.Value`). Declare simulation state the same way with `state_items`; both replace the collection's defaults, so keep `["GEOMETRY", "Geometry"]` in the list to retain geometry passthrough.

### Terrain-style deformation

```json
{"name": "GN_TerrainPatch",
 "inputs": [["Geometry","GEOMETRY"], ["Scale","FLOAT",0.5], ["Height","FLOAT",1.0]],
 "outputs": [["Geometry","GEOMETRY"]],
 "nodes": {"pos": ["GeometryNodeInputPosition"],
           "noise": ["ShaderNodeTexNoise", {"noise_dimensions":"3D"}],
           "mul": ["ShaderNodeMath", {"operation":"MULTIPLY"}],
           "xyz": ["ShaderNodeCombineXYZ"],
           "set": ["GeometryNodeSetPosition"]},
 "links": [["in.Geometry","set.Geometry"], ["pos.Position","noise.Vector"], ["in.Scale","noise.Scale"],
           ["noise.Factor","mul.0"], ["in.Height","mul.1"], ["mul.Value","xyz.Z"],
           ["xyz.Vector","set.Offset"], ["set.Geometry","out.Geometry"]]}
```

- Any mesh (for example a subdivided grid) works; `Patch` with 81 verts / 64 faces keeps those counts while Z offsets become non-zero. `Set Position` reads `Offset` as Combine XYZ of `Noise Factor × Height` sampled at each vertex `Position`.
- 5.3 socket names: Noise Texture outputs `Factor` and `Color` (not `Fac`). Shared texture/math nodes such as `ShaderNodeTexNoise`, `ShaderNodeMath`, and `ShaderNodeCombineXYZ` are valid inside geometry trees; `ShaderNodeMath` exposes two `Value` inputs, so link by position (`mul.0`, `mul.1`) or identifier.

### Store a height attribute

```json
{"name": "GN_HeightMask", "inputs": [["Geometry","GEOMETRY"]], "outputs": [["Geometry","GEOMETRY"]],
 "nodes": {"pos": ["GeometryNodeInputPosition"], "sep": ["ShaderNodeSeparateXYZ"],
           "store": ["GeometryNodeStoreNamedAttribute", {"data_type":"FLOAT","domain":"POINT"}, {"Name":"_height"}]},
 "links": [["in.Geometry","store.Geometry"], ["pos.Position","sep.Vector"], ["sep.Z","store.Value"],
           ["store.Geometry","out.Geometry"]]}
```

- Stores Position Z as a `FLOAT` attribute named `_height` on the `POINT` domain; the evaluated mesh lists `("_height", "POINT", "FLOAT")` in `me.attributes`.
- Read it in a material with an Attribute node (`attribute_name="_height"`) — see [materials-guide.md](./materials-guide.md). glTF exports `_`-prefixed attributes with `export_attributes=True`.

## Inspect and Verify

1. **Read the `run()` result.** Confirm `ok`, `tree`, `nodes`, `links`, `evaluated`, and that `node_warnings` is absent or explained. A bad input or socket raises before the existing tree is replaced.
2. **Inspect the live modifier and evaluated mesh** with one `execute_blender_code` call:

```python
import bpy

def plain(value):
    """JSON-safe value: ID datablocks become names; vectors/matrices become nested lists."""
    if isinstance(value, bpy.types.ID):
        return value.name
    if hasattr(value, "__len__") and not isinstance(value, str):
        return [plain(v) for v in value]
    return value

ob = bpy.data.objects["Panel"]
mod = next(m for m in ob.modifiers if m.type == "NODES" and m.node_group and m.node_group.name == "GN_PanelResolution")
tree = mod.node_group

inputs = []
for item in tree.interface.items_tree:
    if getattr(item, "in_out", "") != "INPUT":
        continue
    entry = {"name": item.name, "identifier": item.identifier, "socket_type": item.socket_type}
    if item.socket_type != "NodeSocketGeometry":
        prop = getattr(mod.properties.inputs, item.identifier)
        entry["value"] = plain(prop.value)
        entry["mode"] = getattr(prop, "type", None)          # VALUE or ATTRIBUTE
        entry["attribute_name"] = getattr(prop, "attribute_name", None)
    inputs.append(entry)

bpy.context.view_layer.update()
eo = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
me = eo.to_mesh()
try:
    evaluated = {"verts": len(me.vertices), "faces": len(me.polygons),
                 "attributes": [(a.name, a.domain, a.data_type) for a in me.attributes if not a.name.startswith(".")]}
finally:
    eo.to_mesh_clear()

result = {"inputs": inputs, "evaluated": evaluated,
          "source_mesh": {"verts": len(getattr(ob.data, "vertices", ())),
                          "faces": len(getattr(ob.data, "polygons", ()))},
          "modifier_order": [(m.name, m.type) for m in ob.modifiers],
          "warnings": [w.message for w in getattr(mod, "node_warnings", [])]}
```

`plain()` keeps `result` JSON-serialisable for `execute_blender_code`: `OBJECT`, `COLLECTION`, `MATERIAL`, and `IMAGE` inputs are reported as datablock names (for example `"Instance": "Tree"`), and vectors/matrices become lists. `source_mesh` reports 0/0 for curve objects (such as the Pipe recipe), which have no `vertices` or `polygons`.

3. **Exercise a second value.** On a one-quad `Panel`, `Steps=0` should return 4 verts / 1 face and `Steps=2` 25 verts / 16 faces; the source mesh counts must not change.
4. **Check warnings and order.** `warnings` should be empty; `modifier_order` should show the GN modifier in the intended stack position.
5. **Verify visually.** Take a viewport screenshot or render; see [setup-guide.md](./setup-guide.md) for screenshot tools and [rendering-guide.md](./rendering-guide.md) for renders. Never claim visual success without an image.
6. **Finish with QA and export checks.** Topology and UV checks live in [asset-qa-guide.md](./asset-qa-guide.md); apply or realize Geometry Nodes before export per [export-optimization-guide.md](./export-optimization-guide.md).

| Check | Expected evidence |
|---|---|
| Result dict | `ok: true`, expected `nodes` / `links`, `evaluated` counts match expected growth |
| Interface | non-geometry inputs show JSON-safe `value` (ID inputs as datablock names) / `mode` / `attribute_name`; the geometry input has no `.value` |
| Evaluated mesh | Vert counts, custom attributes on the expected domain/type, source mesh counts unchanged |
| Warnings | `warnings` empty, or the 5.3.0 Image Texture notice acknowledged |
| Second value | Counts or geometry change as the exposed input changes |
| Visual | Screenshot or render shows the expected result |

### Dynamic socket inspection

`--describe` reports only the default mode's enabled sockets. Set the mode or `data_type` property first, then read the enabled sockets inside Blender:

```python
import bpy

ng = bpy.data.node_groups.new("__probe__", "GeometryNodeTree")
try:
    node = ng.nodes.new("GeometryNodeDistributePointsOnFaces")
    node.distribute_method = "POISSON"
    result = {"inputs": [[s.name, s.identifier, s.type] for s in node.inputs if s.enabled],
              "outputs": [[s.name, s.identifier, s.type] for s in node.outputs if s.enabled]}
finally:
    bpy.data.node_groups.remove(ng)
```

- `RANDOM` enables `Mesh`, `Selection`, `Density`, `Seed`; `POISSON` instead enables `Mesh`, `Selection`, `Distance Min`, `Density Max`, `Density Factor`, `Seed` and disables `Density`.
- The same applies to `FunctionNodeRandomValue` (`data_type` switches socket types; FLOAT and INT both use `Min`, `Max`, `ID`, `Seed`, `Value`), `Compare`, and similar dynamic nodes. When a spec link fails, the `KeyError` message lists the enabled display names after props were applied.

## Stable Identifier Rules

| Target | Stable handle | Avoid |
|---|---|---|
| Node type | `bl_idname` such as `GeometryNodeSubdivideMesh`, `FunctionNodeRandomValue`, or shared `ShaderNodeTexNoise` | Display labels (`bl_label`) and localized node names in `tree.nodes[...]` |
| Node in a spec | Spec key (`n.name = n.label = key`), dot-free | Auto-suffixed or renamed node names |
| Socket in a link | Enabled socket `identifier` first, then enabled display `name`; positional `node.<index>` only when names collide | Stale indices after changing mode/`data_type`; relying on a translated display name |
| Interface socket | `.identifier` (`Socket_N`) for `mod.properties.inputs.<id>`; `.name` for `--set` keys and the UI label | Guessed modifier keys such as `mod["Socket_2"]` — can silently leave the real value unchanged |
| Attribute | Explicit name + `data_type` + `domain` (e.g. `_height`, `FLOAT`, `POINT`) | Implicit names or wrong domains (UVs and colors belong on `CORNER`) |
| Zone state item | `[TYPE, Name]` entries in `repeat_items` / `state_items` on the output node | Assuming only `Geometry` exists in the zone |

- In `bpy`, find nodes by `n.bl_idname` or by the recorded spec key, for example `next((n for n in tree.nodes if n.bl_idname == "GeometryNodeSubdivideMesh"), None)`; never look up by a display label, which changes with UI language.
- `--describe` prints display names (`s.name`), not identifiers. For `GeometryNodeSetShadeSmooth` both sockets are displayed as `Mesh` while their identifier is `Geometry`; the recipe links `smooth.Geometry` because the builder resolves the identifier first and falls back to the display name, which only matches in an English UI.
- Interface socket numbering (`Socket_0`, `Socket_1`, …) is assigned by Blender; always read `.identifier` from `tree.interface.items_tree` instead of assuming which index a socket received. Geometry sockets have no `.value`: `mod.properties.inputs.<geometry_id>` returns a bare socket object.
- Attribute names are case-sensitive and domain-specific: `uv_map` lives on `CORNER`, `position` on `POINT`, `material_index` on `FACE`. Write explicit `Store Named Attribute` nodes with `data_type` and `domain` props, then confirm the attribute in the evaluated mesh.
- Interface item names double as `--set` keys; renaming a socket in the spec changes the key. Modifier values themselves are addressed by `.identifier`, so inspecting by identifier keeps working across renames.

## Fields, Zones, and Performance

- **Field context.** A field evaluates in the context of the node that consumes it. If a mask must survive a topology change (subdivision, join, realized instances), capture it first with `Capture Attribute` or evaluate it on the original domain. `Sample Index` and `Sample Nearest` fetch field values at specific elements.
- **Common field inputs.** `Position` (POINT), `Normal`, `Index` (all domains), `Random Value`, and `ID` (stable per element/instance when density changes, unlike `Index`). `Scene Time` supplies seconds for animated procedural effects such as scrolling noise or traveling pulses.

| Zone | Nodes and pairing | Use for | Caution |
|---|---|---|---|
| Repeat | `GeometryNodeRepeatInput` ↔ `GeometryNodeRepeatOutput` paired in `pairs`; `Iterations` | Bounded iteration (subdivide N times, stack N copies) | Each iteration multiplies topology; bound `Iterations` and inspect evaluated counts |
| Simulation | `GeometryNodeSimulationInput` ↔ `GeometryNodeSimulationOutput` paired in `pairs`; state items via `state_items` | Previous-frame state (accumulation, particles, growth) | Temporal state must be baked and the cache reopened before trusting frames; a headless single run evaluates only the current frame, and a `gn_builder` rebuild swaps in a fresh candidate tree — re-bake after rebuilds |
| For Each / Closure | Paired zone/closure nodes in `pairs` | Explicit per-element loops and reusable closures | Verify exact node types and sockets with `--describe`; prefer field math when possible |

- Use lists for explicit collections of values, bundles for grouped data, and SDF grids for volume operations when their resolution cost is justified. Confirm unfamiliar node types with `--describe` before composing a graph.
- **Performance:** prefer instances over realized geometry; call `Realize Instances` only when booleans, sculpting, or export require one mesh; use Poisson Disk distribution for natural spacing; keep field math instead of per-element loops; put expensive texture nodes early; estimate generated element counts before realization, bound repeat counts, crop grids, and isolate one branch at a time when memory grows.
- **Export:** glTF/FBX do not carry the Geometry Nodes graph — apply the modifier (realizing instances first) before export; USD supports instances only partially, and Alembic is a per-frame cache with no procedural recovery. Keep the procedural recipe in the `.blend` and follow [export-optimization-guide.md](./export-optimization-guide.md).

## Common Pitfalls

- **A mask changes after subdivision or joining** — a field evaluates in the consuming node's context, so topology changes remap or drop it → capture the field with `Capture Attribute` before changing topology, or evaluate it explicitly on the original domain.
- **UVs or vertex colors disappear after a Geometry Nodes modifier** — the attribute was stored under the wrong name or domain, or the destination ignores it → store the intended attribute with an explicit name, `data_type`, and `domain` (UVs belong on face corners), verify it on the evaluated mesh, and confirm importer/exporter support.
- **Instances jump to new positions or swap prototypes when density changes** — selection or variation driven by `Index` reorders when elements change → drive selection by stable `ID` values and an exposed seed; reserve `Index` for fixed topology.
- **The graph consumes too much memory or hangs** — instances were realized too early, or repeat counts and grids are unbounded → estimate generated elements before `Realize Instances`, bound repeat iterations, crop grids, and isolate one branch at a time.
- **A node input appears missing in `--describe` or a link fails** — only enabled sockets of the current mode/`data_type` exist, and dynamic nodes swap sockets → set the node's props first, rerun `--describe` or the dynamic probe, and read the enabled names from the `KeyError`'s `have [...]` list; for example Distribute Points under POISSON replaces `Density` with `Distance Min`, `Density Max`, and `Density Factor`.
- **Sampled image values differ between builds or sRGB reads as raw data** — Blender 5.3.0 has a Geometry Nodes Image Texture color-space issue (#166995) → check the image color space and recheck the graph on Blender 5.3.1; `gn_builder` reports this in `node_warnings`.
- **`--set` fails with `unknown modifier input 'X'. Available: [...]`** — the socket is not exposed on the group interface, is a geometry socket (always excluded), or the name is misspelled → add `["X", "FLOAT", ...]` to the spec's `inputs` and pass the exact socket name (case and spaces matter).
- **`--set` or `set=` without a target is rejected** — `--set needs --apply OBJECT` is raised for non-empty values because modifier inputs only exist on an attached modifier (an empty `--set` is a no-op) → pass `apply_to="Panel"` / `--apply Panel` together with the values.
- **A modifier value appears unchanged after `mod["Socket_2"] = ...` or indexing a guessed key** — guessed RNA keys do not address the real input property → resolve the interface item and use `getattr(mod.properties.inputs, socket.identifier).value` (or `.type = "ATTRIBUTE"` plus `.attribute_name` for field inputs).
- **Modifier input has the wrong type or value after `--set`** — comma lists become float tuples, `true`/`false` become booleans, other text stays a string, and `@name` switches field-capable numeric/vector/boolean inputs to attribute mode (typed `OBJECT`/`COLLECTION`/`MATERIAL`/`IMAGE` inputs still need a datablock name) → match the syntax to the socket type and pass each key once in the `set` list; string inputs keep a literal leading `@`.
- **Spec rejected with `'Name' is an existing artist datablock. Give the spec a new name`** — the name belongs to a tree `gn_builder` does not own, including a generated tree that was renamed or duplicated (the ownership marker keeps the original name) → choose a unique spec name for new graphs, never target artist node groups, and rebuild only under the original generated name.
- **`ReferenceError: StructRNA of type GeometryNodeTree has been removed` after a rebuild** — a successful rebuild removes the old tree and remaps users, invalidating cached Python references → re-read `mod.node_group` after every `gn_builder.run()` that replaces a tree.
- **Calling `g.run(spec="...")` with an inline JSON string fails** — a string `spec` is opened as a file path → pass a Python `dict` in MCP; use strings only for saved `.json` spec files.
- **Node link error lists `have [...]`** — a socket name or identifier is wrong for the current node mode, or a node key contains a dot (refs split at the first dot) → fix the socket from the listed names and keep node keys dot-free; names collide on nodes like Math, so use `node.0` / `node.1`.
- **`--apply` fails with `--apply requires a geometry tree`, or `spec needs a name`** — only geometry specs attach modifiers and geometry specs require `name` → keep `tree` at `"geometry"` (or omit it), give the spec a `name`, and leave shader/compositor trees to their own guides.
- **The result looks wrong or counts change unexpectedly when other modifiers exist** — modifiers evaluate top to bottom and the GN modifier consumes the stack above it → inspect `[(m.name, m.type) for m in ob.modifiers]`, move the GN modifier to the intended position, and re-check the evaluated mesh; a GN modifier appended after an instance-only generator passes instances through, so `to_mesh()` can report 0 verts.
- **`evaluated` reports `{"verts": 0, "faces": 0}` or only the base surface counts for an instance-only graph** — `to_mesh()` counts realized mesh geometry only; curves and instances are validly absent → verify instances visually with a screenshot or render, or realize instances when real counts are required.
- **Link call fails with `... has more than one incoming link`** — a single-input socket was linked twice (for example `sub.Level`), even with identical sources → keep one link per single-input socket; multi-input sockets like `Join Geometry` accept several links.
- **Node or socket lookups break in a non-English UI** — display labels are localized, so `tree.nodes["Subdivide Mesh"]` and name-only socket lookups fail → use `bl_idname`, node keys, and socket `identifier`; `GeometryNodeSetShadeSmooth` displays `Mesh` while its identifier is `Geometry`.
- **A headless `--save` run finishes without writing the file or a build fails with exit code 1** — `--save` writes only for an `ok` result and requires a `.blend` filename, and background errors emit `{"ok": false, "error": ...}` → read the JSON result for the error, pass a `.blend` path, and save working copies rather than user files.
