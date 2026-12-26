# Lighting Reference Guide

Scope: Build, tune, and validate studio, HDRI, practical, and outdoor lighting in Blender 5.3+ from `execute_blender_code`. Covers light types, aimed three-point rigs, subject-aware profiles, world shaders, light values and units, and the `turntable.py` look-dev rig.

Pairs with [core-workflow-guide.md](./core-workflow-guide.md) for the `execute_blender_code` contract and scene inspection. Framing lives in [cameras-guide.md](./cameras-guide.md), surface response in [materials-guide.md](./materials-guide.md), engine and view-transform settings in [rendering-guide.md](./rendering-guide.md), and sky/time-of-day looks in [weather-fx-guide.md](./weather-fx-guide.md).

## Contents

- [Light Types and Decision Table](#light-types-and-decision-table)
- [Look-Dev Workflow](#look-dev-workflow)
- [Three-Point Studio Rig](#three-point-studio-rig)
- [Subject-Aware Profiles](#subject-aware-profiles)
- [HDRI and World Shader](#hdri-and-world-shader)
- [Outdoor Ground and Orthographic Scenes](#outdoor-ground-and-orthographic-scenes)
- [Practical and Emission Lights](#practical-and-emission-lights)
- [Light Values and Units](#light-values-and-units)
- [Turntable Look-Dev Rig](#turntable-look-dev-rig)
- [Validation and Render Check](#validation-and-render-check)
- [Common Pitfalls](#common-pitfalls)

Snippets run at top level inside `execute_blender_code`: assign the final dict to `result` and never use `return`. Read-only scene discovery uses the official MCP summary tools; mutation goes through `execute_blender_code`.

## Light Types and Decision Table

| Type | Behavior | Softness control | Default use |
|---|---|---|---|
| `AREA` | Light emitted from a rectangular or disk surface; soft shadows automatic | `size` (and `size_y` when `shape` is `RECTANGLE`) | ~80% of cases: softboxes, windows, broad key, fill, reflection panels |
| `SUN` | Parallel rays from "infinity"; direction comes from object rotation | `angle` (radians) | Sunlight, moonlight, distant directional fill over large ground |
| `POINT` | Omnidirectional from a point | `shadow_soft_size` (radius) | Bulbs, candles, small practicals |
| `SPOT` | Cone with falloff | `spot_size`, `spot_blend`, `shadow_soft_size` | Stage lights, headlights, focused beams, dramatic single source |
| World / HDRI | 360° environment for ambient and reflections | Background strength or HDRI | Grounding, reflections, outdoor and product looks |

**Default rule:** use `AREA` lights for almost everything except the sun. Soft shadows come for free; physical correctness beats fiddling with shadow blur.

| Mood / scenario | First setup | Where to read details |
|---|---|---|
| Studio / commercial product | Three-point rig + HDRI fill at strength 0.3–0.5 | [Three-Point Studio Rig](#three-point-studio-rig), [HDRI and World Shader](#hdri-and-world-shader) |
| Outdoor / sunlit | `SUN` + sky or HDRI environment; disable sky `sun_disc` in 5.3 when the lamp is the sun | [Outdoor Ground and Orthographic Scenes](#outdoor-ground-and-orthographic-scenes) |
| Indoor cinematic | `SUN` through window + low HDRI + practical `POINT`/`SPOT` lamps | [Practical and Emission Lights](#practical-and-emission-lights) |
| Dramatic / noir | Single high-angle `SPOT`, minimal fill, low ambient | [Three-Point Studio Rig](#three-point-studio-rig), [Light Values and Units](#light-values-and-units) |
| Stylized / cartoon | High-contrast three-point, saturated key | [stylized-npr-guide.md](./stylized-npr-guide.md) |
| Subject is a light source (desk lamp, candle, neon, monitor) | Dim world + practical emission + subtle ambient fill | [Practical and Emission Lights](#practical-and-emission-lights) |
| Unsure | Three-point rig with HDRI grounding | [Three-Point Studio Rig](#three-point-studio-rig) |

### Light data properties worth setting

| Property | Scope | Notes |
|---|---|---|
| `type` | `bpy.data.lights.new(name, type)` | `"AREA"`, `"SUN"`, `"POINT"`, `"SPOT"`. |
| `energy` | all | Watts for `AREA`/`POINT`/`SPOT`; W/m² for `SUN`. See [Light Values and Units](#light-values-and-units). |
| `color` | all | Linear RGB multiplier. |
| `use_temperature`, `temperature` | all | Blackbody temperature in Kelvin (800–20000, default 6500) when `use_temperature = True`; `color` still multiplies the tint. |
| `size`, `size_y` | `AREA` | Emitter dimensions; `size_y` applies when `shape` is `"RECTANGLE"`. Larger = softer shadow and broader reflection. |
| `shape` | `AREA` | `"SQUARE"`, `"RECTANGLE"`, `"DISK"`, `"ELLIPSE"`. `turntable.py` uses `"DISK"`. |
| `spot_size`, `spot_blend` | `SPOT` | Cone angle in radians and edge softness. |
| `angle` | `SUN` | Angular diameter in radians; larger = softer shadows. |
| `light_linking.receiver_collection`, `light_linking.blocker_collection` | light object | Restrict which collections a light illuminates or shadows; inspect before re-lighting linked scenes. |

## Look-Dev Workflow

1. **Read the scene first.** Discover object names with `get_objects_summary({})` or through `execute_blender_code`. Include the product pieces that carry the shot; omit floors, construction meshes, and backdrops from the subject list.
2. **Fix delivery aspect ratio and resolution before lighting or framing.** Changing aspect after fitting invalidates camera framing (see [cameras-guide.md](./cameras-guide.md)).
3. **Measure the subject in evaluated world space.** Modifiers, parents, and shape keys must be included, so use evaluated vertices rather than raw mesh data.
4. **Place lights relative to the subject bounds and aim them at its center.** Fixed world coordinates only work for a ~1 m subject at the origin.
5. **Choose a rig:** three-point profile, practical setup, HDRI-only, or the complete `turntable.py` look-dev rig.
6. **Change one variable at a time.** Lock the camera, move or retune one light, and compare under a consistent view transform.
7. **Validate with a real render**, not only viewport shading. Save a working copy only when requested; never assume a live user scene should be overwritten.

Shared helpers used by the recipes below:

```python
import bpy
from mathutils import Vector

def subject_bounds(names):
    """World-space bbox center and largest extent of evaluated mesh objects."""
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    pts = []
    for name in names:
        ob = bpy.data.objects[name]
        eo = ob.evaluated_get(deps)
        me = eo.to_mesh()
        try:
            pts.extend(eo.matrix_world @ v.co for v in me.vertices)
        finally:
            eo.to_mesh_clear()
    if not pts:
        raise ValueError("no vertices in subject objects")
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return (lo + hi) / 2, max(hi - lo)

def aim_at(ob, target):
    """Point a light or camera (-Z local axis) at a world-space target."""
    direction = (Vector(target) - ob.location).normalized()
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
```

`aim_at` is for unparented lights; for a parented light compute its world position from `matrix_world` instead of `location`.

## Three-Point Studio Rig

Standard ratios for a key/fill/rim rig:

| Look | Key:Fill | Typical use |
|---|---|---|
| High-key (commercial, catalog) | 2:1 | Low contrast, clean and bright |
| Medium (portrait, product) | 4:1 | Balanced contrast |
| Low-key (dramatic, noir) | 8:1+ | Heavy shadows |
| Rim / back light | 50–100% of key | Enough edge separation without blowing out the silhouette |

1. Compute center and extent with `subject_bounds` and scale light distance and energy to the subject: `d = max(extent * 1.5, 1.0)`; `base = 100 * (d / 1.5) ** 2`. This reproduces reasonable wattages for a ~1 m subject at ~1.5 m.
2. Create the **key** warm and front-right, elevated (`(0.7, -0.7, 0.5)` × `d`), moderate size (`0.5`).
3. Create the **fill** cool, opposite the key, about 30% of key energy, larger and softer (`1.0`).
4. Create the **rim** behind the subject, cooler, 80% of key energy, tighter (`0.6`). Use a `SPOT` (`spot_size = math.radians(50)`) for a tighter rim or a large `AREA` for glass.
5. Aim all three at the subject center with `aim_at`.
6. Name lights by convention: `LGT-key`, `LGT-fill`, `LGT-rim`, `LGT-sun`, and `LGT-{name}` for practicals. `turntable.py` reserves the `LD_*` prefix.

```python
import bpy

GEO = ["GEO-hero"]                       # exact object names from the scene audit
center, extent = subject_bounds(GEO)
d = max(extent * 1.5, 1.0)
base = 100.0 * (d / 1.5) ** 2            # watts for a ~1 m subject at ~1.5 m

def add_area(name, loc, target, energy, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy, data.size, data.color, data.shape = energy, size, color, "DISK"
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    aim_at(ob, target)
    return ob

key = add_area("LGT-key",
               (center.x + 0.7 * d, center.y - 0.7 * d, center.z + 0.5 * d),
               center, base, 0.5, (1.0, 0.95, 0.85))
fill = add_area("LGT-fill",
                (center.x - 0.7 * d, center.y - 0.5 * d, center.z + 0.3 * d),
                center, base * 0.3, 1.0, (0.85, 0.9, 1.0))
rim = add_area("LGT-rim",
               (center.x, center.y + d, center.z + 0.5 * d),
               center, base * 0.8, 0.6, (0.7, 0.85, 1.0))
result = {"key": key.name, "fill": fill.name, "rim": rim.name, "distance": round(d, 2)}
```

For a hard dramatic rim, append this to the snippet above in the same code block (`center`, `base`, `aim_at`, and `result` are already defined):

```python
import math
import bpy

old = bpy.data.objects["LGT-rim"]
loc = old.location.copy()
old_data = old.data
bpy.data.objects.remove(old, do_unlink=True)
bpy.data.lights.remove(old_data)

data = bpy.data.lights.new("LGT-rim", "SPOT")
data.energy = base * 0.8
data.spot_size = math.radians(50)
data.color = (0.7, 0.85, 1.0)
spot = bpy.data.objects.new("LGT-rim", data)
bpy.context.collection.objects.link(spot)
spot.location = loc
aim_at(spot, center)
result["rim"] = spot.name
```

## Subject-Aware Profiles

Fixed ratios break for some materials: a strong rim washes out the volume tint of glass, and a cool key kills the warmth of wood. Tune the rig by subject class:

| `subject_class` | Key:Fill:Rim | Key color tint | Why |
|---|---|---|---|
| `metal` | 4:1:2 | `(1.0, 0.95, 0.85)` warm | Standard three-point reads metal; strong rim defines edges |
| `glass` | 3:1:1.2 | `(1.0, 0.98, 0.95)` neutral | Brighter fill shows transmission; soft `AREA` rim avoids washing out tint |
| `wood` | 4:1:1.5 | `(1.0, 0.92, 0.78)` warm | Warm key brings out wood tones; wood needs less rim |
| `fabric` | 3:1:0.5 | `(1.0, 0.97, 0.92)` neutral | Soft and balanced; sheen reads in the fill |
| `skin` | 4:1:1 | `(1.0, 0.93, 0.82)` warm | Warm key for healthy skin; subtle rim avoids harsh face edges |
| `product` | 5:1:1.5 | `(1.0, 0.98, 0.95)` neutral | Higher contrast, clean commercial look |

```python
import math
import bpy

PROFILES = {
    "metal":   {"ratio": (4.0, 1.0, 2.0), "key": (1.00, 0.95, 0.85), "fill": (0.85, 0.90, 1.00), "rim": (0.70, 0.85, 1.00), "rim_area": False},
    "glass":   {"ratio": (3.0, 1.0, 1.2), "key": (1.00, 0.98, 0.95), "fill": (0.95, 0.95, 1.00), "rim": (0.95, 0.95, 1.00), "rim_area": True},
    "wood":    {"ratio": (4.0, 1.0, 1.5), "key": (1.00, 0.92, 0.78), "fill": (0.95, 0.95, 1.00), "rim": (0.85, 0.92, 1.00), "rim_area": False},
    "fabric":  {"ratio": (3.0, 1.0, 0.5), "key": (1.00, 0.97, 0.92), "fill": (0.92, 0.95, 1.00), "rim": (0.95, 0.95, 1.00), "rim_area": False},
    "skin":    {"ratio": (4.0, 1.0, 1.0), "key": (1.00, 0.93, 0.82), "fill": (0.95, 0.96, 1.00), "rim": (0.92, 0.92, 1.00), "rim_area": False},
    "product": {"ratio": (5.0, 1.0, 1.5), "key": (1.00, 0.98, 0.95), "fill": (0.98, 0.98, 1.00), "rim": (0.98, 0.98, 1.00), "rim_area": False},
}
ROLES = ("key", "fill", "rim")
OFFSETS = {"key": (0.7, -0.7, 0.5), "fill": (-0.7, -0.5, 0.3), "rim": (0.0, 1.0, 0.5)}

def apply_profile(subject_class, names, prefix="LGT"):
    p = PROFILES[subject_class]
    center, extent = subject_bounds(names)
    d = max(extent * 1.5, 1.0)
    base = 100.0 * (d / 1.5) ** 2
    out = {}
    for index, role in enumerate(ROLES):
        name = f"{prefix}-{role}"
        old = bpy.data.objects.get(name)
        if old is not None:
            bpy.data.objects.remove(old, do_unlink=True)
        size = 1.5 if p["rim_area"] else {"key": 0.5, "fill": 1.0, "rim": 0.6}[role]
        if role == "rim" and not p["rim_area"]:
            data = bpy.data.lights.new(name, "SPOT")
            data.spot_size = math.radians(50)
        else:
            data = bpy.data.lights.new(name, "AREA")
            data.size, data.shape = size, "DISK"
        data.energy = base * p["ratio"][index]
        data.color = p[role]
        ob = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(ob)
        offset = OFFSETS[role]
        ob.location = (center.x + offset[0] * d, center.y + offset[1] * d, center.z + offset[2] * d)
        aim_at(ob, center)
        out[role] = ob.name
    return {"profile": subject_class, "distance": round(d, 2), **out}

result = apply_profile("glass", ["GEO-bottle"])
```

If the class is unknown, start from the generic [Three-Point Studio Rig](#three-point-studio-rig) or `product`.

## HDRI and World Shader

The world supplies ambient fill and everything glossy reflects. A scene with no world environment makes even good materials look matte. Build one of three worlds: HDRI, neutral studio reset, or the procedural sky gradient in [Outdoor Ground and Orthographic Scenes](#outdoor-ground-and-orthographic-scenes).

### HDRI environment

1. Supply a local `.hdr` or `.exr` file (the user downloads assets; scripts here never fetch them).
2. Wire `Texture Coordinate (Generated)` → `Mapping` → `Environment Texture` → `Background` → `World Output`.
3. Set Background `Strength` to `1.0` when the HDRI is the main source, or `0.3–0.5` when layering area-light key/fill on top ("HDRI-grounded three-point").
4. Rotate the environment with the Mapping node's `Rotation` input in radians (`math.radians(deg)`); rotating through a Mapping node also keeps the World Surface link intact.
5. If the scene's world is shared (`world.users > 1`), create a fresh world so other scenes are unaffected.

```python
import math
import bpy

def hdri_world(path, strength=1.0, rotation_z_deg=0.0):
    scene = bpy.context.scene
    world = scene.world
    if world is None or world.users > 1:
        world = bpy.data.worlds.new("WORLD_hdri")
        scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(path, check_existing=True)
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(rotation_z_deg))
    coord = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(coord.outputs["Generated"], mapping.inputs["Vector"])
    nt.links.new(mapping.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world

result = {"world": hdri_world(r"D:\assets\studio.hdr", strength=0.4, rotation_z_deg=90).name}
```

### Reset the world to a neutral studio background

Clearing and rebuilding the node tree removes any previous HDRI, sky, or gradient with no dangling links. In 5.3 world node trees exist by default (`use_nodes` is deprecated); access `world.node_tree` directly.

```python
import bpy

def reset_world(color=(0.05, 0.05, 0.05), strength=0.5, name="WORLD_studio"):
    scene = bpy.context.scene
    world = scene.world
    if world is None or world.users > 1:
        world = bpy.data.worlds.new(name)
        scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (*color, 1.0)
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world

result = {"world": reset_world().name}
```

## Outdoor Ground and Orthographic Scenes

### Add a soft sun for large ground planes

Area lights alone leave a huge ground plane dark blue at the horizon: their falloff stops lighting the distant plane, which is then lit only by dim blue world ambient. A soft `SUN` lights the whole field evenly.

```python
import bpy

def add_soft_sun(energy=1.7, color=(0.86, 0.91, 1.0), angle=0.14):
    old = bpy.data.objects.get("LGT-sun")
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    data = bpy.data.lights.new("LGT-sun", "SUN")
    data.energy = energy          # verified 1.5-1.9 range for a soft snowfield fill
    data.color = color            # cool fill, not golden
    data.angle = angle            # radians; ~0.14 rad gives soft shadows
    ob = bpy.data.objects.new("LGT-sun", data)
    bpy.context.collection.objects.link(ob)
    ob.rotation_euler = (0.0, 0.0, 0.0)   # straight down; rotate to match your sky
    return ob

result = {"sun": add_soft_sun().name}
```

When pairing a `SUN` lamp with a sky texture in 5.3, set `sky.sun_disc = False`: the sky's sun disc now also lights the scene, so leaving it on gives doubled shadows and washed-out contrast. Set `sky.sky_type = "MULTIPLE_SCATTERING"` directly (dynamic enum introspection is incomplete under MCP); wrap the assignment in `try/except TypeError` if you want to tolerate another sky model. Full time-of-day sky recipes live in [weather-fx-guide.md](./weather-fx-guide.md).

### Sky gradient world with compressed horizon stops

In a World shader, `Texture Coordinate.Generated` is the view ray direction. Driving a ColorRamp from the ray's Z component gives a sky gradient that responds to camera pitch. Compression stops near the horizon keep the gradient visible in a hero frame instead of a flat band.

```python
import bpy

def gradient_world():
    scene = bpy.context.scene
    world = scene.world
    if world is None or world.users > 1:
        world = bpy.data.worlds.new("WORLD_gradient")
        scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    half = nt.nodes.new("ShaderNodeMath")
    half.operation = "MULTIPLY"
    half.inputs[1].default_value = 0.5
    bias = nt.nodes.new("ShaderNodeMath")
    bias.operation = "ADD"
    bias.inputs[1].default_value = 0.5
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    stops = [
        (0.000, (0.10, 0.16, 0.26, 1.0)),
        (0.495, (0.22, 0.34, 0.50, 1.0)),
        (0.515, (0.30, 0.44, 0.62, 1.0)),
        (0.560, (0.24, 0.40, 0.62, 1.0)),
        (0.650, (0.12, 0.26, 0.50, 1.0)),
        (1.000, (0.03, 0.08, 0.20, 1.0)),
    ]
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = stops[0]
    els[1].position, els[1].color = stops[-1]
    for pos, col in stops[1:-1]:
        el = els.new(pos)
        el.color = col
    nt.links.new(coord.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], half.inputs[0])
    nt.links.new(half.outputs[0], bias.inputs[0])
    nt.links.new(bias.outputs[0], ramp.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return world

result = {"world": gradient_world().name}
```

- **Orthographic views see a flat world.** Horizontal ortho camera rays all have Z ≈ 0, so `×0.5 + 0.5` lands at 0.5 and the ramp emits one slate-blue color (around the 0.495–0.515 stops). That flat background is expected and gives strong silhouette contrast; judge the gradient from perspective cameras.
- **Color-ramp stop positions matter.** The verified horizon-compressed positions are `0.00, 0.495, 0.515, 0.560, 0.650, 1.00`. Without stops clustered around 0.5, the visible sky above the horizon falls into a single band.
- **Hide ground and `Environment` helpers for ortho renders.** Orthographic cameras see flat ground/backdrop helpers edge-on as odd mounds or strips. Hide them for ortho stills and restore for other cameras:

```python
import bpy

for name in ("Environment", "GEO-ground"):   # replace with your scene's helper names
    ob = bpy.data.objects.get(name)
    if ob is not None:
        ob.hide_render = True
result = {"hidden": [n for n in ("Environment", "GEO-ground")
                     if bpy.data.objects.get(n) and bpy.data.objects[n].hide_render]}
```

## Practical and Emission Lights

When the subject is or contains its own light source (desk lamp bulb, candle flame, neon sign, monitor glow), let the practical dominate instead of burying it under a bright world:

1. **Dim the world background** so the bulb contribution is not drowned out (color around `(0.02, 0.02, 0.03)`, Strength `0.10–0.20`).
2. **Reduce or remove the standard three-point fill and rim.** A subtle ambient fill only keeps the lamp body readable.
3. **Keep a weak camera-direction fill** (8–15 W `AREA`) so the lamp body does not silhouette into a black shape.
4. **Raise emission strength on small emitters.** A bulb sphere needs Emission Strength roughly `800–3000`; neon tubes `5–30` plus a weak area light for spill. See [materials-guide.md](./materials-guide.md) for Principled `Emission Color`/`Strength`.
5. **Give the light a path to bounce.** For Cycles set `scene.cycles.max_bounces = 16` for interior shade bounce; echo the idea with EEVEE raytracing/fast GI settings covered in [rendering-guide.md](./rendering-guide.md).

This recipe uses `subject_bounds`, `aim_at`, and `reset_world` from the sections above:

```python
import bpy

center = subject_bounds(["GEO-lamp"])[0]
world = reset_world(color=(0.02, 0.02, 0.03), strength=0.15, name="WORLD_practical")

fill_data = bpy.data.lights.new("LGT-ambient_fill", "AREA")
fill_data.energy, fill_data.size, fill_data.shape = 10.0, 1.0, "DISK"
fill_data.color = (0.85, 0.9, 1.0)
fill = bpy.data.objects.new("LGT-ambient_fill", fill_data)
bpy.context.collection.objects.link(fill)
fill.location = (center.x + 0.5, center.y - 0.8, center.z + 0.5)
aim_at(fill, center)

bpy.context.scene.cycles.max_bounces = 16
result = {"world": world.name, "fill": fill.name}
```

Practical wattages that read at exposure 0 with real-world scene scale:

| Practical | Light setup | Values |
|---|---|---|
| Table lamp / 60 W bulb | `POINT` | 30–60 W, radius `shadow_soft_size = 0.05 m` |
| Street lamp | `SPOT` | 200–600 W, 2000–4000 K, `spot_size` 100–140° |
| Window glow from a lit interior | `AREA` or emissive mesh | Area at the window or emission strength 2–10 |
| Neon tube | Emissive mesh + weak `AREA` spill | Emission strength 5–30 |
| Car headlight | `SPOT` | 300–800 W, `spot_blend = 0.3`, ~5000 K |

Use `light.use_temperature = True` and `light.temperature = 2700` (Kelvin) for blackbody-consistent practicals in Blender 5.3; `light.color` multiplies the temperature tint.

## Light Values and Units

Blender lamp `energy` is not interchangeable across types. Start from physical units and calibrate by render:

| Lamp | Irradiance at distance r (on-axis) | Notes |
|---|---|---|
| `SUN`, strength S | `E = S` W/m² | Independent of distance |
| `POINT` / `SPOT`, power P | `E = P / (4πr²)` | Point-light approximation |
| `AREA`, power P | `E = P / (πr²)` | Small on-axis emitter |
| Grey card reference | Reads 0.18 when `E ≈ π` (≈ 3.14) at exposure 0 | Measured on a white Lambertian plane in Cycles |

Sun reference values by elevation (with sky strength balanced around 0.0285):

| Elevation | Name | Sun color (RGB) | Lamp energy (W/m²) | Sky share |
|---|---|---|---|---|
| 60° | Noon | `(1.00, 0.86, 0.68)` | 4.0 | 0.12 |
| 35° | Afternoon | `(1.00, 0.83, 0.61)` | 3.7 | 0.16 |
| 20° | Morning | `(1.00, 0.78, 0.49)` | 3.2 | 0.26 |
| 6° | Golden hour | `(1.00, 0.55, 0.16)` | 1.4 | 0.98 |
| 1° | Sunrise / sunset | `(1.00, 0.22, 0.00)` | 0.19 | 17 |
| −4° | Blue hour | no direct sun | 0 | Sky only, strongly blue |
| < −12° | Night | no direct sun | 0 | Use night dome + moon |

Sky share (sky irradiance ÷ direct irradiance on a horizontal plane) explains why golden-hour shadows are blue and noon shadows are deep.

Color temperature reference for direct RGB or `use_temperature`:

| Source | Kelvin | Rough RGB |
|---|---|---|
| Candle / fire | 1800–1900 | `(1.0, 0.6, 0.3)` |
| Tungsten bulb | 2700–3200 | `(1.0, 0.85, 0.6)` |
| Warm LED / halogen | 3000–3400 | `(1.0, 0.8, 0.6)` |
| Sunset / golden hour | 3500 | `(1.0, 0.85, 0.65)` |
| Neutral LED / fluorescent | 4000–4500 | `(1.0, 0.95, 0.85)` |
| Noon daylight | 5500–5800 | `(1.0, 1.0, 1.0)` |
| Overcast sky | 6500–7500 | `(0.95, 0.95, 1.0)` |
| Blue-hour sky | 9000–12000 | `(0.8, 0.9, 1.0)` |

- **Pro mix:** warm key (3200 K) + cool fill (5500 K) creates the golden/teal look.
- **Softness:** `AREA.size` controls shadow softness (larger = softer). For `SUN`, `angle` is in radians: ~0.5° is a realistic sun, ~5° reads as overcast softness. For `POINT`/`SPOT`, `shadow_soft_size` is the emitter radius.
- **Exposure before energy:** if a scene reads too dark or too bright across the board, first confirm the scene is modelled at real scale and adjust exposure/view settings (see [rendering-guide.md](./rendering-guide.md)); do not equate a bulb's electrical wattage with Blender's emitted radiant power.

## Turntable Look-Dev Rig

| Script | Inputs | What it does | Returns |
|---|---|---|---|
| [`../scripts/turntable.py`](../scripts/turntable.py) | `objects` (names), `rig` (`studio`\|`hdri`\|`both`, default `studio`), `hdri` (path for `hdri`/`both`), `hdri_strength`, `frames` (default 120), `lens` (default 85), `backdrop`, `elevation` (default 15); CLI adds `--save` | Fits a camera to the subject bounding sphere, builds a light rig and optional HDRI world, optional beveled backdrop, and orbits camera/lights/backdrop on a pivot around the fixed asset | `ok`, `camera`, `lens`, `distance`, `lights`, `frames`, `pivot`, `collection`, `note`, plus `saved` when CLI `--save` is used |

- **MCP** (inside `execute_blender_code`; replace `<skill-dir>` with the installed `blender-uber-guide` folder):

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import turntable
result = turntable.run(objects=["Hero"], rig="studio", backdrop=True, frames=120, lens=85)
```

- **Headless** (run from this `references/` directory, or prefix `../scripts/` with the installed skill path):

```powershell
python ../scripts/run_in_blender.py --blend product.blend --tool turntable -- --objects Hero --rig studio --backdrop --frames 120 --lens 85 --save studio.blend
python ../scripts/run_in_blender.py --blend product.blend --tool turntable -- --objects Hero --rig both --hdri studio.hdr --hdri-strength 0.4 --frames 120 --save studio.blend
python ../scripts/run_in_blender.py --tool turntable -- --help
```

What the rig creates (`PREFIX = "LD_"`, all linked into collection `LD_Lookdev`):

| Output | Behavior |
|---|---|
| `LD_Cam` | Camera at `lens` mm, elevated by `elevation` degrees, fitted to the subject bounding sphere through `view_frame`; `clip_start = dist / 100`, `clip_end = dist * 20`; set as `scene.camera`. |
| `LD_Key`, `LD_Fill`, `LD_Rim` | `rig="studio"` or `"both"`: `DISK` `AREA` lights at `60 × d²` W × key/fill/rim factors `1.0 / 0.35 / 0.8`, sizes = subject radius × `1.0 / 1.5 / 0.6`; `d = 0.8 × camera distance`. |
| HDRI world | `rig="hdri"` or `"both"`: loads an existing `--hdri` file into an `Environment Texture` linked to `Background`, strength `hdri_strength`. `rig="hdri"` has no area lights. `--rig hdri`/`both` requires an existing `--hdri` file: headless CLI returns `ok: false`; MCP `turntable.run(...)` raises `ValueError`. |
| `LD_Backdrop` | `backdrop=True`: beveled 18% grey cyclorama (`width = 6 × largest extent`, height `0.6 × width`, bevel width `0.25 × width`, 16 segments, `limit_method="ANGLE"`, smooth shaded). |
| `LD_Pivot` | At the bounding-box center; camera, lights, and backdrop are parented to it with preserved transforms. Pivot Z spins 0 → 2π over frames `1 .. frames+1` with linear interpolation; the asset stays fixed. Frame `frames+1` equals frame 1, so rendering `1..frames` loops seamlessly. |
| World background | Studio rig resets the world Background to neutral `(0.05, 0.05, 0.05)` at strength 0.5; HDRI rigs use the loaded environment at `hdri_strength`. |

- **Reruns are safe for its own objects:** `turntable.py` removes previously tagged `LD_*` objects and materials before rebuilding. Existing scene lights are **not** removed and still contribute — inspect scene lights before judging the result.
- **Asset vs camera motion:** in this rig the camera, lights, and backdrop orbit the stationary asset. To rotate the asset under fixed lights, parent the asset to a separate empty and spin that instead; keep camera and lights independent. For a single view use `frames=1`.
- **Inspect the returned dict:** check `camera`, `lens`, `distance`, `lights` (studio = 3, hdri = 1 for the environment, both = 4), `frames`, `pivot`, `collection`, and `note`. Preview frames across the loop (e.g. 1, N/4, N/2, 3N/4) with the render tools in [rendering-guide.md](./rendering-guide.md) — for example from a saved `studio.blend`: `python ../scripts/run_in_blender.py --blend studio.blend --tool render_batch -- --preset preview --frames 1,31,61,91 --out //review/angle_####`.
- **Look-dev review loop:** keep camera and scale fixed between comparisons; change one light source at a time (start with the largest reflective surface, slide/rotate an emitter or add a dark card, then change fill).

## Validation and Render Check

Evaluate lighting against a delivered render, not viewport shading alone:

| Objective | Setup to inspect | Evidence that passes |
|---|---|---|
| Neutral material approval | Broad soft key above and to one side, weaker fill, narrow backlight | Read the material under a moving highlight, including seams and roughness |
| Polished metal or glass | Large reflection panels and dark cards, then a soft environment | Deliberate bright/dark contours describe curvature; no black "holes" or clipped strips |
| Interior | Start from openings and practical positions; add deliberate bounce | Contact shadows, corner brightness, and color spill hold at matched exposure |
| Exterior | Align Sun and sky direction; in 5.3 set sky `sun_disc = False` when a Sun lamp supplies direct light | No doubled shadows or washed-out contrast |
| Character | Broad key, gentle fill, hair separation, eye catchlight | Eyes, hairline, skin, and shadow softness read against the background |

- Lock the camera and move one source at a time. Read the largest reflective surface first. Keep the display transform consistent across variants, and add a neutral grey and reflective reference when comparing material response. Review a dark and a bright environment for assets that must work in both.
- Keep the subject distinct from the background along both contours; a second broad frontal light erases that separation. If lettering disappears under glare, change the reflected panel angle before increasing contrast. If a glossy part reads as a solid black hole, give it something bright to reflect and check for intersecting surfaces.
- Inspect the final view at thumbnail size, then check the most important small feature at 100%. Keep contact shadows attached to the support and leave scale and camera unchanged between comparisons.
- `get_screenshot_of_area_as_image({ area_ui_type: "VIEW_3D" })` shows the viewport only in an interactive GUI session (see [setup-guide.md](./setup-guide.md)). For a delivered still, render and verify the file exists — `render_viewport_to_path` and `render_thumbnail_to_path` write into the MCP scratch directory, so either read their returned path or render directly:

```python
import os
import bpy

scene = bpy.context.scene
scene.render.filepath = r"D:\renders\lookdev_check.png"
bpy.ops.render.render(write_still=True)
result = {"exists": os.path.isfile(scene.render.filepath), "frame": scene.frame_current}
```

- Engine selection, view transform and AgX looks, EEVEE 5.3 properties, output formats, and first-render shader compilation timing belong to [rendering-guide.md](./rendering-guide.md). Do not double-set them inside lighting recipes.

## Common Pitfalls

- **Huge ground plane turns dark blue at the horizon with area lights only** — area-light falloff leaves the distant ground lit only by dim blue world ambient → add a soft `SUN` light (`energy` ~1.5–1.9, cool color `(0.86, 0.91, 1.0)`, `angle` ≈ 0.14 rad) so the whole ground field is lit evenly to the horizon.
- **World gradient looks completely flat in orthographic views** — the sky gradient is driven by ray-direction Z (`Texture Coordinate.Generated` → `SeparateXYZ.Z` → `×0.5 + 0.5` → `ColorRamp` → `Background`), which is constant for horizontal ortho cameras → expected: ortho background is one slate-blue color (good silhouette contrast); judge the gradient from perspective cameras or tilt the view.
- **Hero frame shows a flat band or hard horizon line instead of a sky gradient** — ColorRamp stops are spread linearly over 0–1 → compress stops near the horizon (verified positions `0.00, 0.495, 0.515, 0.560, 0.650, 1.00`) so the visible sky above the horizon gets a blue gradient.
- **Ground or `Environment` helper appears as odd mounds/strips in orthographic renders** — ortho rays see flat ground/helper geometry edge-on → hide them for the ortho render (`bpy.data.objects["Environment"].hide_render = True`, likewise the ground mesh) and restore for other cameras.
- **Sun and sky both cast the sun, doubling shadows** — in 5.3 the sky's sun disc also lights the scene → set `sky.sun_disc = False` whenever a separate `SUN` lamp supplies direct light.
- **Sky texture enum assignment fails or reports only one option** — dynamic enum introspection is unreliable under MCP → assign `sky.sky_type = "MULTIPLE_SCATTERING"` directly in `try/except TypeError`, and set `sun_elevation`/`sun_rotation` in radians.
- **Half the model is in pitch black** — a single `SUN` or key with no fill → add a fill `AREA` light or an HDRI/world environment.
- **Render looks flat with no contrast** — all lights at similar energy → use ratios (`Key:Fill` 2:1 high-key, 4:1 portrait/product, 8:1+ low-key; rim 50–100% of key).
- **Shadows everywhere are hard and artificial** — tiny `AREA` size, zero `POINT`/`SPOT` radius, or tiny `SUN` angle → increase `AREA.size`, `shadow_soft_size`, or `SUN.angle` (realistic sun ~0.5°, overcast softness up to ~5°).
- **Materials look matte and dull with no reflections** — the scene has no world environment → build an HDRI or gradient world; every glossy surface needs something to reflect.
- **Backlight blows out the subject silhouette** — rim energy exceeds key energy → keep the rim at 50–100% of key and aim it at the subject center.
- **"Why is everything dark?" even though lights exist** — a light is inside geometry or not visible from the subject, or world ambient is zero → place lights outside the subject bounds and aim with `aim_at`; if the scene uses light linking, inspect `light_linking.receiver_collection` and `blocker_collection`.
- **Practicals are drowned out by ambient** — bright world or full three-point fill/rim → dim the world background (strength 0.10–0.20), remove fill/rim, keep only a subtle 8–15 W camera-direction `AREA` fill, and raise small mesh emitter strength.
- **Small emissive bulbs or neon don't read as light sources** — emission strength is too low for the small emitter area → raise mesh Emission Strength (bulb spheres ~800–3000, neon ~5–30) and add a weak `AREA` light for spill; see [materials-guide.md](./materials-guide.md) for 5.3 socket names.
- **Haze/volumetrics wash out the frame and render time explodes** — Volume Scatter overused → keep volumetric density/strength very low (~0.05–0.1 max) and use [weather-fx-guide.md](./weather-fx-guide.md) for fog recipes.
- **`size_y` has no visible effect on an `AREA` light** — `shape` is not `"RECTANGLE"` → set `data.shape = "RECTANGLE"` before setting `size_y`.
- **Rewiring the world changes every scene using it** — the world datablock is shared (`world.users > 1`) → assign a fresh `bpy.data.worlds.new(...)` to `scene.world` before clearing or rebuilding nodes.
- **`world.use_nodes` is deprecated or setting it does nothing** — since 5.0 setting `use_nodes` is a no-op and raises no warning, and world node trees already exist in 5.3 → use `world.node_tree` directly, clear nodes, then rebuild `Background` → `World Output`.
- **Lights aimed by hand miss off-origin or differently scaled subjects** — fixed world rotations only work for a ~1 m subject at the origin → compute world-space bounds with evaluated vertices and aim via `to_track_quat("-Z", "Y")`.
- **Area-light reflection is a tiny hard dot or the key shadow is too crisp** — small distant `AREA` light or a `SPOT`/`POINT` used for broad reflections → move a larger `AREA` emitter closer to the subject; size controls both highlight breadth and shadow softness.
- **Copied tutorial wattages produce a black or blown-out render** — electrical bulb ratings are not emitted radiant power, and scene scale/exposure differ → model in real-world metres, start from the unit formulas and reference tables above, and calibrate against a grey card at exposure 0.
- **Turntable render looks wrong on a rerun** — existing user lights still contribute; `turntable.py` only replaces its own tagged `LD_*` objects → inspect and disable/remove other scene lights first. To spin the asset under fixed lights, parent the asset to its own empty instead of using the `LD_Pivot` orbit.
- **`turntable --rig hdri` or `--rig both` fails** — `--hdri` missing or not an existing file → pass a real `.hdr`/`.exr` path; the headless CLI reports `ok: false`, while an MCP `turntable.run(...)` call raises `ValueError`.
- **Turntable loop stutters at the seam** — the orbit completes at frame `frames + 1` (identical to frame 1) and the scene frame range is set to `1..frames` → render frames `1..frames` without including `frames+1`, and keep interpolation linear for constant-speed orbit.
- **Large exterior ground clipped by the camera** — camera `clip_end` defaults to 1000 m → raise `cam.data.clip_end` (for example 6000 for a 3000 m ground plane); details and camera pitfalls live in [cameras-guide.md](./cameras-guide.md).
