# Simulation Reference Guide

Scope: set up, bake and validate rigid bodies, classic cloth, bundled node-based Cloth Dynamics, hair dynamics, Mantaflow liquids/smoke/fire, particle systems and force fields in Blender 5.3+. Covers solver selection, domain and cache settings, determinism and cache verification.

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract, scene inspection and tool invocation. Character-driven cloth and hair belong to [clothing-hair-guide.md](clothing-hair-guide.md); custom node graphs to [geometry-nodes-guide.md](geometry-nodes-guide.md); baked motion to keys to [animation-guide.md](animation-guide.md); volume shading to [lighting-guide.md](lighting-guide.md) and [rendering-guide.md](rendering-guide.md); wind and weather effects to [weather-fx-guide.md](weather-fx-guide.md).

## Contents

- [Choose a Solver](#choose-a-solver)
- [Bundled Tool](#bundled-tool)
- [Rigid Bodies](#rigid-bodies)
- [Classic Cloth](#classic-cloth)
- [Node-Based Cloth Dynamics](#node-based-cloth-dynamics)
- [Hair Dynamics](#hair-dynamics)
- [Mantaflow Fluids](#mantaflow-fluids)
- [Particles and Force Fields](#particles-and-force-fields)
- [Caches and Validation](#caches-and-validation)
- [Common Pitfalls](#common-pitfalls)

## Choose a Solver

Establish the frame rate, scale, gravity direction, collision thickness and intended delivery before tuning. Check the starting geometry first: intersections, zero-area faces and rapidly moving thin colliders dominate results in every solver.

| Need | System | Solver | Bake path |
|---|---|---|---|
| Falling rigid props, stacks, debris | Rigid Body | Bullet | Point cache (`bpy.ops.ptcache.bake_all(bake=True)`) or `sim_setup --bake`; `--to-keys` for export |
| Flag, fabric, drape | Classic Cloth | Mass-spring + collision | Cloth point cache |
| Editable procedural cloth | Bundled `Cloth Dynamics` node asset + `Collider` assets | Geometry Nodes simulation zone | Node group bake / sequential evaluation |
| Hair, fur, grass (procedural) | Hair curves with bundled node assets | Strand-based | Node group bake / hair cache |
| Liquids, smoke, fire | Mantaflow domain + flows + effectors | FLIP (liquid) / Eulerian (gas) | `bpy.ops.fluid.bake_all()` with domain active |
| Sparks, rain, snow, debris bursts | Particle system (`EMITTER`) | Per-particle physics (Newton, etc.) | Particle point cache |
| Squishy deformable props | Soft Body | Mass-spring | Point cache |
| Growth, trails, custom state | Geometry Nodes simulation zone | Explicit state | Simulation bake with fixed start frame |
| Wind, vortices, turbulence, drag | Force fields / effectors | Field math | Evaluated each frame with the simulation |

## Bundled Tool

`../scripts/sim_setup.py` configures and optionally bakes the common cases:

| Mode | Flags |
|---|---|
| Rigid bodies | `--rigid --active NAME ... --passive NAME ... [--shape CONVEX_HULL\|MESH\|BOX\|SPHERE\|CAPSULE\|CYLINDER\|CONE\|COMPOUND] [--density 500] [--friction 0.5] [--bounce 0.1] [--to-keys]` |
| Classic cloth | `--cloth NAME [--preset cotton\|denim\|leather\|rubber\|silk] [--pin GROUP] [--colliders NAME ...]` |
| Node cloth | `--gn-cloth NAME [--set Name=value ...] [--pin GROUP] [--colliders NAME ...]` |
| Common | `--frames START END --bake --save out.blend` |

```js
const code = String.raw`
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import sim_setup
result = sim_setup.run(
    rigid=True, active=["Crate"], passive=["Floor"],
    density=500, frames=[1, 60], bake=True,
)
`;
return await tools.blender.execute_blender_code({ code });
```

`<skill-dir>` is the absolute path of the installed `blender-uber-guide` skill directory (the folder that contains `scripts/`). Headless commands below use `../scripts/run_in_blender.py`, so run them from this guide's folder (`references/`); from the workspace root prefix `skills/blender-uber-guide/`. Query flags with `--tool sim_setup -- --help`:

```powershell
python ../scripts/run_in_blender.py --blend props.blend --tool sim_setup -- --rigid --active Crate --passive Floor --density 500 --frames 1 60 --bake --to-keys --save drop.blend
python ../scripts/run_in_blender.py --blend fabric.blend --tool sim_setup -- --cloth Flag --preset cotton --pin Pin --colliders Pole --frames 1 80 --bake --save cloth.blend
python ../scripts/run_in_blender.py --blend fabric.blend --tool sim_setup -- --gn-cloth Sheet --colliders Table --set Bendiness=0.5 Stretchiness=0.1 --frames 1 40 --bake --save dynamics.blend
```

### Result schema

| Key | Meaning |
|---|---|
| `ok` | Execution succeeded (exceptions return `ok: false` with `error`, and the CLI exits 1 in background mode) |
| `rigid` | Per object: `type`, `shape`, `mass` (estimated for active bodies) |
| `cloth` | `object`, `preset`, `pin` |
| `gn_cloth` | `object`, node `group` name, `inputs` applied |
| `colliders` | Collider object names |
| `baked_to_keyframes` | Active rigid bodies converted by `--to-keys` |
| `final_frame` | Last frame evaluated by `--bake` |
| `evaluation` | `"sequential"` — frames were stepped in order in the current process |
| `disk_cache_written` | Always `false` for `--bake` |
| `result` | Per simulated object at `final_frame`: `loc` (world translation) and `min_z` (evaluated mesh minimum world Z; 0 for non-mesh) |

Input validation raises before changing anything: `--frames` start must not exceed end; `--rigid` needs at least one active or passive object; an object cannot be both active and passive; `--to-keys` requires `--rigid`, `--active` and `--bake`; `--pin` must exist as a vertex group on the cloth/node-cloth mesh.

> **Critical:** `--bake` in this helper **evaluates frames sequentially in the current process**. It reports final positions and minimum Z; it does **not** write a durable disk cache for cloth, node cloth or simulation zones. `--save` stores the scene setup (and keyframes from `--to-keys`), not a cloth cache. From MCP, `--save` does not apply: call `bpy.ops.wm.save_as_mainfile(...)` yourself. For independent frame jobs or render-farm delivery, write an appropriate cache or baked geometry and verify it after reopening.

## Rigid Bodies

```python
import bpy

scene = bpy.context.scene
if scene.rigidbody_world is None:
    bpy.ops.rigidbody.world_add()
rbw = scene.rigidbody_world
if rbw.collection is None:
    rbw.collection = bpy.data.collections.new("RigidBodyWorld")
rbw.point_cache.frame_start, rbw.point_cache.frame_end = 1, 120
rbw.substeps_per_frame, rbw.solver_iterations = 10, 10

crate = bpy.data.objects["Crate"]
bpy.context.view_layer.objects.active = crate
bpy.ops.rigidbody.object_add(type="ACTIVE")
rb = crate.rigid_body
rb.type = "ACTIVE"              # "PASSIVE" for a collider that never moves
rb.mass = 10.0                  # kg
rb.friction = 0.5
rb.restitution = 0.1            # 0 = no bounce, 1 = full bounce
rb.collision_shape = "CONVEX_HULL"
rb.use_margin, rb.collision_margin = True, 0.001

floor = bpy.data.objects["Floor"]
bpy.context.view_layer.objects.active = floor
bpy.ops.rigidbody.object_add(type="PASSIVE")
floor.rigid_body.type = "PASSIVE"
```

### Collision shapes

| Shape | Cost | Use |
|---|---|---|
| `BOX`, `SPHERE`, `CAPSULE`, `CYLINDER`, `CONE` | Fastest primitives | Simple props, walls, floors, proxies |
| `CONVEX_HULL` | Fast, good default | Active rigid bodies of any convex-ish mesh |
| `MESH` | Slow (10–100×) | Static ground/walls/concave surfaces only — never active bodies |
| `COMPOUND` | Multiple primitives | Vehicles and complex assemblies |

- Separate active bodies from passive colliders. `sim_setup` requests `CONVEX_HULL` by default and automatically switches passive objects with more than 6 polygons to `MESH`; pass an explicit `--shape` (for example `BOX`) to override. Confirm the shape chosen for each object in the returned `rigid` dict.
- `sim_setup` estimates mass as evaluated volume × `scale_length³` × `density` (default 500 kg/m³; wood 500, concrete 2400, steel 7850), with a 0.01 kg floor. Check for open surfaces/normals, unit scale and a plausible mass ratio.
- It also assigns a `RigidBodyWorld` collection when the world has none, syncs the point cache range to the scene range, and uses 10 substeps and 10 solver iterations.

### Bake and validation

- `bpy.ops.ptcache.bake_all(bake=True)` bakes all physics point caches in the scene. Without baking, Cycles re-simulates every frame — slow and inconsistent.
- Start with a low-speed drop or stack. Compare `result.<object>.min_z` from `sim_setup --bake` with the actual floor height, then inspect the first contact, rebound and rest.
- **Tunneling:** compare travel per substep with wall thickness → thicken the proxy or raise substeps.
- **Jitter:** check collision margins, initial interpenetration, solver iterations and scene scale.
- **`--to-keys`:** samples active world matrices per frame, removes the rigid body from those active objects, sets `rotation_mode = "QUATERNION"` and keys `location` + `rotation_quaternion` on every frame (this manual path avoids `rigidbody.bake_to_keyframes`, which needs a UI context). Work on an export copy; check parent motion, constraints and the reopened animation before delivery, then continue with [animation-guide.md](animation-guide.md) and [export-optimization-guide.md](export-optimization-guide.md).

## Classic Cloth

```powershell
python ../scripts/run_in_blender.py --blend fabric.blend --tool sim_setup -- --cloth Flag --preset cotton --pin Pin --colliders Pole --frames 1 80 --bake --save cloth.blend
```

`--cloth` gets or creates the object's `Cloth` modifier, applies the preset, enables collisions and self-collision (`distance_min = 0.005`), assigns `--pin` to the cloth pin vertex group, sets the point cache to the scene frame range, and adds a `COLLISION` modifier to every `--colliders` object that lacks one.

### Presets

Values applied by `sim_setup` (from Blender's built-in cloth presets):

| Preset | Quality | Mass (kg) | Tension / Compression / Shear | Bending | Tension damping | Air damping |
|---|---:|---:|---|---:|---:|---:|
| `cotton` | 5 | 0.3 | 15 / 15 / 15 | 0.5 | 5 | 1 |
| `denim` | 12 | 1.0 | 40 / 40 / 40 | 10 | 25 | 1 |
| `leather` | 15 | 0.4 | 80 / 80 / 80 | 150 | 25 | 1 |
| `rubber` | 7 | 3.0 | 15 / 15 / 15 | 25 | 25 | 1 |
| `silk` | 5 | 0.15 | 5 / 5 / 5 | 0.05 | 0 | 1 |

### Manual setup

```python
import bpy

obj = bpy.data.objects["Flag"]
cloth = obj.modifiers.new("Cloth", "CLOTH")
s = cloth.settings
s.quality = 5
s.mass = 0.3                    # kg/m²
s.tension_stiffness = 15
s.compression_stiffness = 15
s.shear_stiffness = 15
s.bending_stiffness = 0.5
s.tension_damping = 5
s.air_damping = 1
s.vertex_group_mass = "Pin"     # pinned vertices = weight 1 in this group

c = cloth.collision_settings
c.use_collision = True
c.use_self_collision = True
c.distance_min = 0.005
c.self_distance_min = 0.005
c.collision_quality = 5

cloth.point_cache.frame_start = 1
cloth.point_cache.frame_end = 60

pole = bpy.data.objects["Pole"]
if not any(m.type == "COLLISION" for m in pole.modifiers):
    pole.modifiers.new("Collision", "COLLISION")
```

### Pin groups and geometry

- Create the pin vertex group (weight 1.0 on pinned vertices, for example a top edge or pole attachment) before running; `--pin` raises if the group is missing.
- Verify the group is populated and that hooks or an armature move the pinned vertices before the Cloth modifier in the stack; pinned vertices follow the deformed positions.
- Use roughly even face sizes with enough resolution for the desired fold wavelength. Test a low-resolution proxy first.
- Compare presets under the same timestep. Inspect frame 1 for initial intersections/explosions before tuning stiffness.
- Validation: scan `result.<cloth>.min_z` and positions per preview frames, render a short range, and inspect folds, stretching and collisions. Disable self-collision when the shot does not need it (big speedup).

## Node-Based Cloth Dynamics

```powershell
python ../scripts/run_in_blender.py --blend fabric.blend --tool sim_setup -- --gn-cloth Sheet --colliders Table --set Bendiness=0.5 Stretchiness=0.1 --frames 1 40 --bake --save dynamics.blend
```

What the helper does:

1. Loads the bundled `Cloth Dynamics` node group from Blender's bundled dynamics asset library (matched by name prefix; the installed group is named `Cloth Dynamics (Experimental)`, reported in `gn_cloth.group`) and adds a `Cloth Dynamics` geometry nodes modifier to `--gn-cloth`.
2. Parses `--set Name=value` values as int → float → `true`/`false` → string and writes them to the modifier's inputs; `--pin GROUP` sets `Pin Group` to attribute `@GROUP`.
3. With `--colliders`, loads the bundled `Collider` node group, adds a `Collider` modifier to each collider, creates/uses an `Effectors` collection linked into the scene, links the colliders into it, and assigns it to the cloth modifier's `Effectors Collection` input.

Installed inputs in Blender 5.3 (inspect them after appending before assigning anything):

| Modifier | Inputs |
|---|---|
| `Cloth Dynamics (Experimental)` | `Pin Group`, `Invert Pin Group`, `Stretchiness`, `Bendiness`, `Substeps` (5), `Constraint Steps` (15), `Simulation to World`, `Mass` (1.0), `Friction` (0.5), `Collision Radius` (0.01), `Linear Damping` (1.0), `Gravity` (bool) + `Gravity` (vector, -9.81 Z), `Tearing`, `Tearing Mode`, `Tearing Edge Group`, `Tearing Threshold` (1.2), `Tearing Voronoi Scale` (0.5), `Effectors Collection`, `Cloth Tags`, `Extra Sim Attributes`, `Effectors` |
| `Collider` | `Geometry`, `Deforming`, `Boundary`, `Edge Contacts`, `Margin`, `Friction` (0.2), `Softness`, `Filter`, `Error Threshold` (0.001) |

- Test stretch (`Stretchiness`/`Bendiness`), collision radius, damping and constraint steps one at a time from a known-good setup.
- `Gravity` appears twice (a bool toggle and a vector); the helper's name lookup keeps one entry, so do not drive `Gravity` through `--set` — set the intended socket on the modifier in Python instead.
- Verify self-collision and boundary/edge-contact behavior on your target build; self-collision is not an input on this asset, so use collider `Boundary`/`Edge Contacts` and thickness where needed.
- `--bake` steps frames sequentially in the current process (works headless, including GN simulation zones). It is a preview validation, not a durable bake: for independent frame jobs, use the asset's own bake/cache operator or bake geometry to keys/mesh and verify after reopening.

## Hair Dynamics

- `groom.py` creates an empty hair object that already carries a `Hair Dynamics` modifier, and the emitter surface receives a `Capture Rest Geometry` modifier. The dynamics asset library also ships a standalone `Hair Dynamics` node group for custom setups.
- Confirm the emitter's rest geometry and root attachment before simulating (see [clothing-hair-guide.md](clothing-hair-guide.md)): changing emitter topology/UVs or moving the surface after rest capture detaches roots or resets the rest state.
- For particle hair, use a `HAIR` particle system (see [Particles and Force Fields](#particles-and-force-fields)). For game-ready hair prefer cards from `groom.py` over simulated particle hair.
- Bake hair dynamics and reopen the cache before judging the animation; do not review from a live viewport that is still evaluating.

## Mantaflow Fluids

### Liquid recipe

```python
import bpy

scene = bpy.context.scene
scene.frame_start, scene.frame_end = 1, 120

# 1. Domain (a box containing the whole simulation)
bpy.ops.mesh.primitive_cube_add(size=4, location=(0, 0, 0))
domain = bpy.context.object
domain.name = "GEO-fluid-domain"
md = domain.modifiers.new("Fluid", "FLUID")
md.fluid_type = "DOMAIN"
ds = md.domain_settings
ds.domain_type = "LIQUID"
ds.resolution_max = 64                      # preview; raise for final
ds.cache_type = "ALL"
ds.cache_directory = "//cache/fluid_liquid_01"
ds.cache_frame_start, ds.cache_frame_end = scene.frame_start, scene.frame_end

# 2. Inflow (where liquid enters)
bpy.ops.mesh.primitive_cube_add(size=0.5, location=(0, 0, 1.5))
inflow = bpy.context.object
inflow.name = "GEO-fluid-inflow"
fm = inflow.modifiers.new("Fluid", "FLUID")
fm.fluid_type = "FLOW"
fs = fm.flow_settings
fs.flow_type = "LIQUID"
fs.flow_behavior = "INFLOW"

# 3. Obstacle (for example a cup mesh)
# obs.modifiers.new("Fluid", "FLUID").fluid_type = "EFFECTOR"

# 4. Bake with the domain active
bpy.context.view_layer.objects.active = domain
domain.select_set(True)
bpy.ops.fluid.bake_all()
```

- A new `FLUID` modifier starts with `fluid_type = 'NONE'`; always set `DOMAIN`, `FLOW` or `EFFECTOR` explicitly.
- `cache_type` is `REPLAY` (default timeline replay), `MODULAR` (stage-by-stage) or `ALL` (everything at once). Use `ALL` with a dedicated cache directory for portable bakes. Blender writes `config/`, `data/` and `mesh/` files there per frame.
- `bpy.ops.fluid.bake_all()` with the domain active returns an operator status; check it and confirm files exist in `cache_directory` before trusting the bake. Stage bakes also exist (`bake_data`, `bake_mesh`, `bake_noise`, ...).
- Domain bounds define the voxel grid: keep the domain tight around the effect, apply scale before baking, and use a unique cache directory per variant.

### Resolution guide

| `resolution_max` | Use |
|---:|---|
| 64 | Preview / iteration |
| 128 | Typical production |
| 256 | High detail — long bake, large disk |
| 512 | Hero shots only — potentially hours, out-of-memory risk |

Each doubling of resolution is roughly 8× the compute and memory.

### Smoke and fire

Same setup with a gas domain:

```python
ds.domain_type = "GAS"
fs.flow_type = "FIRE"       # or "SMOKE" or "BOTH"
fs.density = 1.0
fs.fuel_amount = 1.0
```

### Rendering volumes

The baked domain renders as a volume. Build a volume material (clear the default surface nodes, then link into `Material Output` → `Volume`):

```python
import bpy

domain = bpy.data.objects["GEO-fluid-domain"]
mat = bpy.data.materials.new("MAT_smoke")
nt = mat.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
vol = nt.nodes.new("ShaderNodeVolumeScatter")   # or ShaderNodeVolumePrincipled
nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
domain.data.materials.clear()
domain.data.materials.append(mat)
```

- `Volume Scatter` inputs: `Color`, `Density`, `Anisotropy`, ...
- `Principled Volume` adds `Emission Strength`, `Emission Color`, `Blackbody Intensity`, `Temperature`, ... and handles fire temperature → emission; use it for fire and smoke with emission.
- Volume shading quality lives in [materials-guide.md](materials-guide.md) and [lighting-guide.md](lighting-guide.md); EEVEE settings are in [rendering-guide.md](rendering-guide.md).

## Particles and Force Fields

### Emitter particles

```python
import bpy

obj = bpy.data.objects["GEO-emitter"]
obj.modifiers.new("Particles", "PARTICLE_SYSTEM")
psys = obj.particle_systems[-1]
ps = psys.settings
ps.type = "EMITTER"
ps.count = 1000
ps.frame_start, ps.frame_end, ps.lifetime = 1, 20, 50
ps.normal_factor = 5.0          # initial velocity along surface normals
ps.factor_random = 2.0          # random direction component
ps.physics_type = "NEWTON"
ps.mass = 0.01
ps.effector_weights.gravity = 1.0
ps.use_size_deflect = True
ps.use_die_on_collision = True
ps.render_type = "OBJECT"
ps.instance_object = bpy.data.objects["GEO-spark"]
ps.particle_size = 0.05
psys.seed = 7                   # seed lives on the ParticleSystem
```

- Adding a `PARTICLE_SYSTEM` modifier creates the particle system on the object; `obj.particle_systems[-1]` is the new entry.
- `render_type` choices: `NONE`, `HALO`, `LINE`, `PATH`, `OBJECT`, `COLLECTION`. Emitters usually render as `OBJECT` (instance object + `particle_size`) or `COLLECTION`; hair uses `PATH`.
- `physics_type` choices: `NO`, `NEWTON`, `KEYED`, `BOIDS`, `FLUID`.

### Particle hair

```python
import bpy

head = bpy.data.objects["Head"]
head.modifiers.new("Hair", "PARTICLE_SYSTEM")
psys = head.particle_systems[-1]
ps = psys.settings
ps.type = "HAIR"
ps.count = 5000
ps.hair_step = 5
ps.hair_length = 0.1
ps.child_type = "INTERPOLATED"
ps.child_percent = 10           # display children amount
ps.rendered_child_count = 50    # render children
ps.render_type = "PATH"
ps.material_slot = "M_Hair"     # material must exist in the object's slots
```

- The correct child-amount property is `ParticleSettings.child_percent` (render count: `rendered_child_count`); `child_nbr` does not exist.
- The random seed is `ParticleSystem.seed` (plus `child_seed`); `ParticleSettings` has no `seed`.

### Force fields

Force fields affect all physics systems. Add one with `bpy.ops.object.effector_add(type=...)`:

| Type | Effect | Use |
|---|---|---|
| Force | Push/pull | Gravity replacement, attraction/repulsion |
| Wind | Directional force | Cloth flapping, particle drift |
| Vortex | Spinning force | Tornadoes, drains, swirls |
| Magnetic | Charge-based attraction/repulsion | Charged particles |
| Harmonic | Spring-like return | Bouncy attraction |
| Charge | Coulomb force | Plasma, electrical arcs |
| Lennard-Jones | Atomic-like potential | Molecular dynamics |
| Texture | Force from a texture | Custom turbulence |
| Curve Guide | Particles follow a curve | Channeled flow |
| Boid | Flocking | Birds, fish |
| Turbulence | Noise-based force | Realistic randomness |
| Drag | Air friction | Slowing particles |
| Smoke Flow | Follow smoke velocity | Layered effects |

```python
import bpy

bpy.ops.object.effector_add(type="WIND", location=(0, 0, 2))
wind = bpy.context.object
wind.field.strength = 5.0
wind.field.flow = 1.0
wind.field.noise = 0.5
wind.field.seed = 0
```

- Effector weights are per-system (`ps.effector_weights.gravity = 1.0`, and each system has an `effector_weights` block); a field with zero weight, wrong direction, or outside the domain radius has no effect.
- Cloth, rigid bodies, fluids and particles all respond to fields; check each system's `effector_weights` and the field's falloff/radius.

### Performance rules

| Rule | Why |
|---|---|
| Bake everything before rendering | Real-time re-simulation during render is slow and inconsistent |
| Lower resolution during preview, raise for final | Resolution doubling ≈ 8× compute |
| Use convex hulls for active rigid bodies | Mesh collision is 10–100× slower |
| Disable cloth self-collision when not needed | Large speedup |
| Limit particle counts (10k is already a lot) | Render/sim time scales with count |
| Cache to disk, not memory | Long simulations survive crashes |

## Caches and Validation

### Cache rules

- **One cache directory per variant** (fluids, node sims): change resolution, frame range or inputs → write to a new directory (or clear the old one). Never bake two variants into the same folder.
- **Disk caches survive crashes and enable random access:** fluid `cache_type = "ALL"` + `cache_directory`; point-cache systems expose `point_cache.use_disk_cache` and `point_cache.filepath`.
- **Set every frame range before baking:** `scene.frame_start` / `scene.frame_end`, the modifier's `point_cache.frame_start` / `frame_end`, fluid `cache_frame_start` / `cache_frame_end`, and GN simulation zone start frames.
- **Rebuild after any change** to topology, simulation inputs, frame rate or frame range. A cached result from older settings is invalid even if the viewport shows it.
- **Determinism:** fix seeds for reproducible previews (`ParticleSystem.seed`, per-stage hair seeds such as `seed` in `groom.py`, GN random inputs) and vary them only deliberately for alternate takes. The same scene, inputs, frame range and Blender version reproduce the same result.

### Validation protocol

1. Record frame rate, scale, gravity direction, collision thickness, frame range and cache path before changing anything.
2. Preview a short interval at low resolution/first frame: inspect the first frame, first contact/collapse and a mid frame.
3. Bake the durable cache (Mantaflow `bake_all`, point caches, node-sim bake) or convert to keys (`--to-keys` for rigid bodies).
4. Reopen a **copy** in a fresh process (or the next headless runner invocation); jump directly to a middle frame and compare it with sequential playback from the start.
5. Report the cache location, the actual baked interval, and whether random-access playback was verified. State which checks were actually performed.

### Live MCP session vs headless

- The MCP server drives the single running Blender GUI; there is no second session. Bake on a saved copy, never reset or overwrite the user's live scene.
- `execute_blender_code` has a 300 s client timeout: long fluid/cloth bakes can hit it and block the GUI. Preview on tiny ranges/domains or run headless with the bundled runner (`blender -b`) for long bakes, then reopen the result for visual checks.
- Headless runs (`-b`) have no interactive viewport or screenshots (screenshots require the interactive GUI — see [setup-guide.md](setup-guide.md)); validate with `min_z`/`loc`, rendered frames, `review_shots` or `render` tools instead.
- Some Blender operators require UI context (for example `rigidbody.bake_to_keyframes`); the helper avoids them where possible, and headless MCP-parity checks should call `sim_setup.run(...)` or their own wrapped code.

## Common Pitfalls

- **`--bake` succeeds but reopening the file shows no cloth motion and no cache files exist** — `--bake` only steps frames sequentially in the current process (`disk_cache_written: false`) and `--save` stores scene setup, not a cache → for independent frame jobs write a real cache or bake geometry/keys, then reopen and verify.
- **`sim_setup` raises "the simulation end must follow the start"** — `--frames START END` was given descending or equal-bad order → pass an ascending `[start, end]` pair.
- **`sim_setup` raises that an object cannot be both active and passive** — the same name appears in `--active` and `--passive` → keep active props and passive colliders disjoint.
- **`--to-keys` errors or produces nothing** — it requires `--rigid`, `--active` and `--bake` together, and only converts active rigid bodies → pass all four (or `to_keys=True, bake=True, rigid=True, active=[...]`); use an export copy because the rigid body is removed from those objects.
- **Baked rigid animation ignores parent motion or constraints** — keys store sampled world matrices while the rigid sim ignored parents → check parent motion/constraints and the reopened animation before delivery.
- **Rigid body falls through the floor** — the floor is not a passive rigid body, or the body tunnels through a thin collider → add a passive rigid body to the floor; if tunneling, compare travel per substep with wall thickness and thicken the proxy or raise substeps.
- **Rigid bodies jitter, drift or explode on contact** — collision margins, initial interpenetration, too few solver iterations or wrong scene scale → separate starting overlaps, keep `use_margin`/`collision_margin` small, raise `solver_iterations`/`substeps_per_frame`, and check scale.
- **Cloth explodes or flies away** — stiffness too high, mass too low, or bad starting geometry (intersections, zero-area faces) → use a preset, reduce stiffness 10–50×, fix colliders and zero-area faces, and inspect frame 1.
- **Pinned cloth ignores the pin group or `sim_setup` raises "pin group not found"** — the group name is wrong or empty, or hooks/armature never move the pinned vertices → create the group with weight 1.0 on visible vertices and ensure hooks/armature precede Cloth in the stack.
- **Cloth simulation becomes very slow or unstable with self-collision** — self-collision is enabled by default by `sim_setup` (`distance_min = 0.005`) → disable `use_self_collision` when the shot does not need it.
- **Fluid looks blocky or wrong after resizing the domain** — resolution is relative to domain bounds; an oversized domain or unapplied scale wastes or distorts voxels, and the old cache is stale → fit the domain tightly, apply scale, preview at `resolution_max = 64`, then raise it, and bake into a new cache directory.
- **`resolution_max = 512` runs out of memory or bakes for hours** — voxel count grows cubically → drop to 128–256, preview first, and reserve high resolution for hero shots.
- **Fluid simulation is empty or nothing is visible** — the domain was never baked, or it was baked without the domain active → make the domain active, call `bpy.ops.fluid.bake_all()`, check the operator status and confirm files under `cache_directory` (`config/`, `data/`, `mesh/`).
- **Baked fluid/smoke renders as a white block** — no volume shader on the domain material, or the default surface shader still drives output → clear the node tree and link `Volume Scatter` or `Principled Volume` into `Material Output` → `Volume`.
- **Fire does not emit light or glow** — using `Volume Scatter` for fire → use `Principled Volume` (Temperature/Blackbody/Emission inputs) for fire and emissive smoke.
- **Stale simulation frames after changing inputs, topology, frame rate or frame range** — the old cache is still being read → clear/rebuild the affected cache in a fresh directory and re-verify random access.
- **Changing the frame range does not change the simulated interval** — scene range, point-cache range, fluid cache frames and GN start frames were not all updated before baking → set every range explicitly, then rebake.
- **Particles render as black dots or are invisible** — render type or material is unset → set `render_type = "OBJECT"` with `instance_object` and `particle_size`, or `PATH` with a valid `material_slot` that exists on the object, and assign the material.
- **`'ParticleSettings' object has no attribute 'seed'` or `'child_nbr'`** — the seed is on the particle system and the child amount property is named differently → use `obj.particle_systems[0].seed` and `ps.child_percent` (`rendered_child_count` for render children).
- **Every run produces a different simulation (or every preview looks identical)** — seeds are uncontrolled or fixed → set `ParticleSystem.seed` and node-stage seeds deliberately; keep them fixed for reproducible previews and vary them only for alternate takes.
- **A force field seems to do nothing** — field strength is zero, effector weights are zero, or the field is out of range → set `field.strength`, check each system's `effector_weights` (for example `ps.effector_weights.gravity`), and verify radius/falloff.
- **`--set` values on `--gn-cloth` fail or are ignored** — input names must match the installed `Cloth Dynamics (Experimental)` inputs, `Gravity` is duplicated (bool + vector) and cannot be targeted by name, and `--colliders` is required for `Effectors Collection` to be wired → inspect `gn_cloth.inputs` in the result, set ambiguous sockets directly on the modifier, and pass `--colliders`.
- **`--gn-cloth` fails to find its asset** — the bundled dynamics asset library is missing from this Blender install → verify the Blender installation/resources (the helper raises listing the asset file); use classic Cloth as fallback.
- **Long simulation blocks or times out the MCP call** — the live GUI runs synchronously inside `execute_blender_code` (300 s timeout) → work on a saved copy, preview tiny intervals, or bake headless with the bundled runner, then reopen for visual review.
- **Reviewing dynamic hair from a live viewport gives wrong or jittery motion** — the dynamics cache was not baked/reopened → bake the hair cache, reopen it, then review the animation.
- **Headless run reports plausible numbers but the shot is still wrong** — headless mode has no viewport/screenshots and some operators need UI context → validate with rendered frames or `review_shots`, and reserve screenshot checks for the interactive GUI session.
