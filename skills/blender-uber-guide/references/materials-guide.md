# Materials Reference Guide

Scope: build, assign, and validate Blender 5.3+ PBR materials around a single Principled BSDF, with correct 5.3 socket names, measured values, reusable recipes, procedural patterns, wear layers, and decals. Use this guide for any "make it look like metal / glass / wood / skin / cloth / glowing" request and for fixing material setup before export.

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for `execute_blender_code` and scene inspection, [texture-baking-guide.md](texture-baking-guide.md) for baking procedural layers to image maps, [uv-texturing-guide.md](uv-texturing-guide.md) for UVs, [lighting-guide.md](lighting-guide.md) for judging materials under real light, [export-optimization-guide.md](export-optimization-guide.md) for target channel conventions, and [asset-qa-guide.md](asset-qa-guide.md) for material QA.

## Contents

- [Principled-Only Export-Safe Rule](#principled-only-export-safe-rule)
- [Decision Tree and the Metallic Switch](#decision-tree-and-the-metallic-switch)
- [Socket Rules and Helpers](#socket-rules-and-helpers)
- [Material Recipes](#material-recipes)
  - [Metals](#metals)
  - [Glass and Volume Tints](#glass-and-volume-tints)
  - [Plastic, Lacquer, and Silicone](#plastic-lacquer-and-silicone)
  - [Skin, Wax, and Subsurface Scattering](#skin-wax-and-subsurface-scattering)
  - [Cloth and Sheen](#cloth-and-sheen)
  - [Emission and Practical Lights](#emission-and-practical-lights)
- [Procedural Materials](#procedural-materials)
  - [Procedural Wood](#procedural-wood)
  - [Procedural Marble](#procedural-marble)
  - [Procedural Fabric Weave](#procedural-fabric-weave)
- [Measured Value Tables](#measured-value-tables)
- [Surface Detail, Wear, and Decals](#surface-detail-wear-and-decals)
- [Scripts](#scripts)
- [Workflow Checklist](#workflow-checklist)
- [Common Pitfalls](#common-pitfalls)

## Principled-Only Export-Safe Rule

- **One Principled BSDF per material**, wired to Material Output `Surface`. It is the shader that exports cleanly to glTF/FBX/USD and matches OpenPBR / Disney / Standard Surface expectations, so values transfer between renderers and engines.
- **Creating a material in 5.3:** `mat = bpy.data.materials.new(name)` already returns a tree with a Principled BSDF and Material Output wired together. Do not set `mat.use_nodes` (deprecated in 5.3). Node names are localized, so find nodes by `n.type == 'BSDF_PRINCIPLED'` / `'OUTPUT_MATERIAL'`, never by `nodes['Principled BSDF']`.
- **Keep export graphs Principled-only:** only Principled inputs, Image Texture nodes, Normal Map, Mapping/TexCoord, ORM Separate Color, and the `glTF Material Output` group. Render-only constructs (procedural node chains, Volume Absorption, `ShaderNodeEmission`) do not export — bake them to image maps first with [texture-baking-guide.md](texture-baking-guide.md), then wire the baked maps with `build_pbr_material.py` or by hand.
- **Naming:** `MAT-{purpose}_{subtype}_{finish}` (for example `MAT-frame_steel_brushed`, `MAT-lens_glass_clear`, `MAT-wood_oak_varnished`). Rename immediately; never leave `Material.001` / `Material.027`.
- **Channel contract for texture maps:** Base Color / Emission = sRGB; Metallic, Roughness, AO, Alpha/opacity, Height, Normal = Non-Color; ORM/ARM = Non-Color with R=AO, G=Roughness, B=Metallic (an ORM file overrides separate AO/roughness/metallic maps); tangent normal = Normal Map node into `Normal`, Blender uses +Y (flip G for DirectX −Y sources via `--dx-normal`). `build_pbr_material.py` sets all of this automatically.
- **Color space is an image-datablock property** (`img.colorspace_settings.is_data = True` for data maps). If one file must serve as both color and data, load independent image datablocks (`bpy.data.images.load(path, check_existing=False)`); editing a shared image's colorspace changes every material that uses it. In 5.3 `image.colorspace_settings.interop_id` identifies the color/data role across OCIO configurations; confirm the rendered result under a custom config.
- **AO is not a Principled input:** wire AO into the `glTF Material Output` group's `Occlusion` socket (what `build_pbr_material.py` creates) and do not multiply AO into albedo that receives physical lighting. Details of the glTF/engine side live in [export-optimization-guide.md](export-optimization-guide.md) and [texture-baking-guide.md](texture-baking-guide.md).

## Decision Tree and the Metallic Switch

```text
What is the surface?
├── Mirror / chrome (polished metal)
│   → Metallic = 1.0, Base Color = chromium F0, Roughness 0.02–0.05
├── Raw metal (steel, gold, copper, aluminum, …)
│   → Metallic = 1.0, Base Color = linear F0 reflectance, Roughness = finish
├── Glass / water / clear refractive
│   → Metallic = 0.0, Transmission Weight = 1.0, IOR 1.33–1.52, Roughness 0.01–0.03 (0.3 frosted)
│   → Thick tinted glass: near-white surface + Volume Absorption on Material Output.Volume
├── Plastic / wood / stone / ceramic / painted metal (opaque dielectrics)
│   → Metallic = 0.0, IOR 1.45–1.5, Roughness per finish
│   → Lacquer / car paint / varnish: add Coat Weight 0.5–1.0, Coat Roughness 0.03–0.08
├── Skin / wax / marble / leaves (light scatters below the surface)
│   → Metallic = 0.0, Subsurface Weight = 1.0, Subsurface Radius (RGB), Subsurface Scale in metres
├── Cloth / velvet / fabric
│   → Metallic = 0.0, Roughness 0.6–1.0, Sheen Weight 0.1–0.5, Sheen Roughness 0.5
└── Emission / lamp / screen / neon
    → Exportable surface: Principled Emission Color + Emission Strength
    → Render-only practical light: ShaderNodeEmission
```

| Material class | Metallic | Deciding sockets | Recipe |
|---|---|---|---|
| Metal, mirror, chrome | 1.0 | Base Color (F0), Roughness | [Metals](#metals) |
| Glass, water, refractive | 0.0 | Transmission Weight, IOR, Roughness, Volume Absorption | [Glass and Volume Tints](#glass-and-volume-tints) |
| Plastic, lacquer, paint, silicone | 0.0 | Base Color, IOR, Roughness, Coat Weight/Roughness | [Plastic, Lacquer, and Silicone](#plastic-lacquer-and-silicone) |
| Skin, wax, translucent stone | 0.0 | Subsurface Weight/Radius/Scale/IOR, IOR | [Skin, Wax, and Subsurface Scattering](#skin-wax-and-subsurface-scattering) |
| Cloth, velvet, fabric | 0.0 | Roughness, Sheen Weight/Roughness/Tint | [Cloth and Sheen](#cloth-and-sheen) |
| Emissive surface, practical light | 0.0 | Emission Color/Strength or ShaderNodeEmission | [Emission and Practical Lights](#emission-and-practical-lights) |

**The metallic switch rule:** set Metallic to `0.0` (dielectrics: plastic, wood, stone, glass, skin, cloth, paint) or `1.0` (metals: steel, gold, copper). Values between 0.2 and 0.8 are energy-non-conservative and render "plasticky"; when a surface is a mixture (chipped paint over metal, rust, dirt), drive Metallic with a mask/texture or separate materials instead of using a uniform mid value. **Exception:** dark mirror lenses (sunglasses/visors) use Metallic ≈ 0.8 as a deliberate stylistic blend of strong reflection with a dark tint — not strict PBR.

- `Specular IOR Level` (default 0.5 ≈ IOR 1.5, ~4% F0) and `Specular Tint` only affect dielectrics; at Metallic 1.0 the specular reflection color comes from Base Color (F0). Keep Specular IOR Level near its physical default unless matching measured data.
- `Coat Weight` is a separate glossy top layer over the base (use for car paint, lacquer, varnish); `Sheen` is fuzz across fibers; `Subsurface` scatters light inside the volume; `Transmission` refracts through it.

## Socket Rules and Helpers

Blender 5.3 renamed several shader sockets. Use these names everywhere; never assume `Fac` or legacy Principled names:

| Node | 5.3 sockets | Rule |
|---|---|---|
| Noise Texture | outputs `Factor`, `Color` | Link the scalar output by `Factor` (not `Fac`). |
| Wave Texture | outputs `Color`, `Factor` | `Factor` for band masks, `Color` for color patterns. |
| ColorRamp (`ShaderNodeValToRGB`) | input `Factor`; outputs `Color`, `Alpha` | Edit stops via `ramp.color_ramp.elements[i]`. |
| `ShaderNodeMix` | FLOAT: input 0 = Factor, 2 = A, 3 = B; output 0 | RGBA: input 0 = Factor, 6 = A, 7 = B; output 2. Set `data_type` first and use index access. |

Principled BSDF inputs in 5.3: `Base Color`, `Metallic`, `Roughness`, `IOR`, `Alpha`, `Thin Wall`, `Normal`, `Weight`*, `Diffuse Roughness`, `Subsurface Weight`, `Subsurface Radius`, `Subsurface Scale`, `Subsurface IOR`*, `Subsurface Anisotropy`, `Specular IOR Level`, `Specular Tint`, `Anisotropic`, `Anisotropic Rotation`, `Tangent`, `Transmission Weight`, `Transmission Dispersion Scale`, `Transmission Dispersion Abbe Number`, `Coat Weight`, `Coat Roughness`, `Coat IOR`, `Coat Tint`, `Coat Normal`, `Sheen Weight`, `Sheen Roughness`, `Sheen Tint`, `Emission Color`, `Emission Strength`, `Thin Film Thickness`, `Thin Film IOR`.

- **Disabled inputs (`*`) need iteration:** `Weight` and `Subsurface IOR` are flagged `enabled=False` in the data API. `bsdf.inputs.get('Subsurface IOR')` returns `None` and `bsdf.inputs['Subsurface IOR']` raises `KeyError`, even though the value exists and is honoured at render time. Iterating `node.inputs` reaches them. Use the `set_input` helper below for named default assignments; multi-socket nodes such as `ShaderNodeMix` take positional index defaults (`mix.inputs[0].default_value = 0.5`).
- **Look up sockets by name and raise on a miss:** `_sock` tries `.get(name)`, falls back to iteration (for disabled sockets), and raises with the available socket names if truly absent. A misspelled socket otherwise silently fails or does nothing. Use `in_sock`/`out_sock` (or the unambiguous raw socket in a one-off link) for links and `set_input` for named defaults; for multi-socket nodes such as `ShaderNodeMix`, use documented positional index access (FLOAT inputs 0/2/3, RGBA 0/6/7; outputs 0/2).
- **Value types:** Color sockets take RGBA 4-tuples `(r, g, b, a)`; Vector sockets take 3-tuples; Value sockets floats; Boolean sockets `True`/`False`. Direct socket colors are scene-linear; sRGB is for textures/color pickers and `build_pbr_material --color` / `smart_material` color parameters (both convert sRGB 0–1 to linear internally). Use `srgb()` to convert sRGB 0–1 triples for sockets; the measured tables list 8-bit sRGB 0–255, so divide by 255 first.

```python
import bpy

def _sock(sockets, owner, name, kind="input"):
    s = sockets.get(name)
    if s is None:  # disabled sockets (enabled=False) are skipped by key lookup
        s = next((i for i in sockets if i.name == name), None)
    if s is None:
        raise KeyError(f"{owner}: no {kind} {name!r}; have {[i.name for i in sockets]}")
    return s

def in_sock(node, name):
    return _sock(node.inputs, node.name, name)

def out_sock(node, name):
    return _sock(node.outputs, node.name, name, "output")

def set_input(node, name, value):
    """Set an input by name, including disabled inputs such as 'Subsurface IOR'."""
    in_sock(node, name).default_value = value

def srgb(r, g, b):
    """sRGB 0-1 triple -> linear RGBA tuple for a Color socket."""
    def f(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), 1.0)

def set_coat(bsdf, weight=0.6, roughness=0.05, ior=1.5, tint=(1.0, 1.0, 1.0, 1.0)):
    """Add a glossy clear-coat layer (lacquer, car paint, varnish, polished stone)."""
    set_input(bsdf, 'Coat Weight', weight)
    set_input(bsdf, 'Coat Roughness', roughness)
    set_input(bsdf, 'Coat IOR', ior)
    set_input(bsdf, 'Coat Tint', tint)

def new_principled(name):
    """Create a 5.3 material with Principled wired to Material Output."""
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    out_node = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if out_node is None:
        out_node = nt.nodes.new("ShaderNodeOutputMaterial")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    if not out_node.inputs["Surface"].is_linked:
        nt.links.new(out_sock(bsdf, "BSDF"), out_node.inputs["Surface"])
    return mat, bsdf, out_node

def assign_material(obj, mat):
    """Replace all material slots so every face renders with mat (modifies shared mesh data)."""
    obj.data.materials.clear()
    obj.data.materials.append(mat)
```

- **Material assignment:** `obj.data.materials.clear(); obj.data.materials.append(mat)` is the reliable "use this material everywhere on the object" pattern. Material slots live on `obj.data`; faces store a slot index. On a multi-material mesh replace only the intended slot (`obj.data.materials[i] = mat`). To change one object's slot without editing shared mesh data, use `slot = obj.material_slots[i]; slot.link = 'OBJECT'; slot.material = mat`. Assigning to a shared mesh affects every object using that mesh.
- **Naming and lookup recap:** when building nodes manually, set `.name` on nodes you create and find existing nodes by `.type`; names are localized. `ShaderNodeMixRGB` is legacy — use `ShaderNodeMix` with `data_type` set.

## Material Recipes

Define the helpers above first in the same Python session. Every recipe begins with `obj = bpy.data.objects['GEO-target']`; replace that name with your object. Each recipe creates its materials and ends by assigning one to `obj` (re-running with the same name makes a suffixed duplicate; remove or rename the old material first). Color tuples are scene-linear; use `srgb()` for sRGB 0–1 numbers (divide 8-bit 0–255 values by 255 first).

### Metals

Metallic 1.0, Base Color = linear F0 reflectance from the [metals table](#metals-f0-reflectance), Roughness = finish (mirror 0.02–0.05, polished 0.05–0.15, brushed 0.25–0.4, weathered 0.5–0.8). Metals reflect 30–100%, so base color must stay bright: iron/steel is among the darkest common metals at 0.560 linear (sRGB 8-bit 196), and titanium runs even lower at 0.449–0.542 linear (sRGB 177–194).

```python
obj = bpy.data.objects['GEO-target']

def make_metal(name, f0, roughness):
    mat, bsdf, _ = new_principled(name)
    set_input(bsdf, 'Base Color', (*f0, 1.0))
    set_input(bsdf, 'Metallic', 1.0)
    set_input(bsdf, 'Roughness', roughness)
    return mat

steel = make_metal('MAT-frame_steel_brushed', (0.560, 0.570, 0.580), 0.25)
gold = make_metal('MAT-ring_gold_polished', (1.000, 0.766, 0.336), 0.05)
copper = make_metal('MAT-pipe_copper_polished', (0.955, 0.638, 0.538), 0.05)
chrome = make_metal('MAT-trim_chrome', (0.550, 0.556, 0.554), 0.02)
assign_material(obj, steel)
```

Brushed finishes can add `Anisotropic` ≈ 0.5 with a grain-aligned tangent; roughness alone is the export-safe default.

### Glass and Volume Tints

Glass is Metallic 0.0, Transmission Weight 1.0, near-white Base Color, low roughness. Use IOR 1.5 for generic glass, 1.52 for bottle glass, 1.33 for water. Keep Roughness ≥ 0.01 (0.0 renders artifacts); use 0.01–0.03 for clear glass and 0.3 for frosted. `build_pbr_material --preset glass` / `water` starts at Roughness 0.0 — raise it to 0.01 or higher after building. `Thin Wall` enables thin-walled mode for single-sheet surfaces such as window panes, leaves, and paper. Use a closed, manifold mesh for refractive volume; in Cycles raise `bpy.context.scene.cycles.transmission_bounces` (default 12) to 24 for thick or layered glass so rays do not terminate and render the interior black.

```python
obj = bpy.data.objects['GEO-target']

def make_glass(name, ior=1.5, roughness=0.02, thin_wall=False):
    mat, bsdf, _ = new_principled(name)
    set_input(bsdf, 'Base Color', (1.0, 1.0, 1.0, 1.0))
    set_input(bsdf, 'Metallic', 0.0)
    set_input(bsdf, 'Roughness', roughness)
    set_input(bsdf, 'IOR', ior)
    set_input(bsdf, 'Transmission Weight', 1.0)
    set_input(bsdf, 'Thin Wall', thin_wall)
    return mat

clear = make_glass('MAT-window_glass_clear', ior=1.5, roughness=0.02, thin_wall=True)
frosted = make_glass('MAT-lens_glass_frosted', ior=1.5, roughness=0.3)
assign_material(obj, clear)

def make_tinted_glass(name, volume_color, density, ior=1.52, roughness=0.025):
    mat, bsdf, out_node = new_principled(name)
    set_input(bsdf, 'Base Color', (0.97, 0.98, 0.97, 1.0))  # near-white: tint lives in the volume
    set_input(bsdf, 'Metallic', 0.0)
    set_input(bsdf, 'Roughness', roughness)
    set_input(bsdf, 'IOR', ior)
    set_input(bsdf, 'Transmission Weight', 1.0)
    vol = mat.node_tree.nodes.new("ShaderNodeVolumeAbsorption")
    set_input(vol, 'Color', (*volume_color, 1.0))
    set_input(vol, 'Density', density)
    mat.node_tree.links.new(out_sock(vol, 'Volume'), out_node.inputs['Volume'])
    return mat

wine = make_tinted_glass('MAT-bottle_glass_wine', (0.05, 0.32, 0.10), 80.0)
assign_material(obj, wine)
```

`Volume Absorption` color is the light **removed** over distance, so wine green uses a saturated green and amber uses yellow-orange. Density is per metre: scale it inversely with object size (a 10× smaller prop needs ~10× density for the same tint). Density bands: 5–15 subtle hint, 30–50 medium tint in thin parts, 60–100 hero bottle tint, 100+ nearly opaque.

| Glass type | Volume Color (linear RGB) | Density |
|---|---|---|
| Wine bottle (deep green) | `(0.05, 0.32, 0.10)` | 80 |
| Pale tinted clear vial | `(0.10, 0.45, 0.18)` | 15 |
| Champagne / pale gold | `(0.85, 0.65, 0.30)` | 25 |
| Cobalt blue medicine bottle | `(0.10, 0.20, 0.85)` | 80 |
| Amber / brown beer bottle | `(0.80, 0.40, 0.10)` | 70 |
| Ruby red | `(0.85, 0.10, 0.15)` | 100 |

Do not tint Base Color and add Volume Absorption: that double-tints and looks wrong.

### Plastic, Lacquer, and Silicone

Plastic is Metallic 0.0, IOR 1.45, roughness per finish (glossy 0.15, matte 0.3–0.6). `Coat Weight` 0.5–1.0 with `Coat Roughness` 0.03–0.08 and `Coat IOR` 1.5 adds a distinct glossy top layer for lacquer, car paint, and varnish; `Coat Tint` tints that clear layer. Varnished wood applies the same coat to its existing wood BSDF (`set_coat(bsdf, weight=0.6, roughness=0.08)`). Wood and stone dielectrics follow the same dielectric pattern with IOR 1.5 and measured albedo/roughness from the [dielectrics table](#dielectrics) (for example unfinished oak sRGB 160/120/80, roughness 0.6–0.8; varnished oak roughness 0.2 + Coat). Painted metal stays a dielectric (Metallic 0.0) with paint Base Color; expose bare metal only through chipped wear layers.

```python
obj = bpy.data.objects['GEO-target']

def make_plastic(name, base, roughness, ior=1.45, coat=0.0, coat_rough=0.05):
    mat, bsdf, _ = new_principled(name)
    set_input(bsdf, 'Base Color', base)
    set_input(bsdf, 'Metallic', 0.0)
    set_input(bsdf, 'Roughness', roughness)
    set_input(bsdf, 'IOR', ior)
    if coat > 0.0:
        set_coat(bsdf, coat, coat_rough)
    return mat

matte_red = make_plastic('MAT-plastic_matte_red', (0.8, 0.1, 0.05, 1.0), 0.6)
lacquer = make_plastic('MAT-plastic_lacquered', (0.8, 0.1, 0.05, 1.0), 0.15, coat=0.8)
car_paint = make_plastic('MAT-car_paint_red', (0.45, 0.02, 0.02, 1.0), 0.35, coat=1.0, coat_rough=0.03)
silicone = make_plastic('MAT-pad_silicone_warm_gray', (0.65, 0.63, 0.60, 1.0), 0.7, ior=1.4)
assign_material(obj, lacquer)
```

### Skin, Wax, and Subsurface Scattering

Skin and wax are Metallic 0.0 dielectrics with `Subsurface Weight` 1.0. `Subsurface Radius` gives the RGB scatter distances (red scatters deepest in skin); `Subsurface Scale` multiplies it in metres and must match object size (≈ 0.01 for a human-scale head; divide by ~10 for a miniature). `Subsurface IOR` is a disabled input, so it must be set through `set_input` / iteration. Thin sheets (leaves, paper) can use `Thin Wall = True`.

```python
obj = bpy.data.objects['GEO-target']

def make_skin(name, base, roughness, radius, sss_ior=1.4, sss_scale=0.01):
    mat, bsdf, _ = new_principled(name)
    set_input(bsdf, 'Base Color', base)
    set_input(bsdf, 'Metallic', 0.0)
    set_input(bsdf, 'Roughness', roughness)
    set_input(bsdf, 'IOR', sss_ior)
    set_input(bsdf, 'Subsurface Weight', 1.0)
    set_input(bsdf, 'Subsurface Radius', radius)
    set_input(bsdf, 'Subsurface Scale', sss_scale)
    set_input(bsdf, 'Subsurface IOR', sss_ior)  # disabled input: set_input iterates by name
    return mat

skin_light = make_skin('MAT-skin_light', (0.85, 0.65, 0.55, 1.0), 0.4, (1.0, 0.2, 0.1))
wax = make_skin('MAT-wax_candle', (0.90, 0.82, 0.68, 1.0), 0.35, (3.0, 3.0, 3.0), sss_ior=1.45, sss_scale=0.004)
assign_material(obj, skin_light)
```

| Material | Subsurface Weight | Radius (R, G, B) | IOR | Notes |
|---|---|---|---|---|
| Skin (light) | 1.0 | `(1.0, 0.2, 0.1)` | 1.4 | Red scatters deepest. |
| Skin (dark) | 1.0 | `(0.5, 0.15, 0.05)` | 1.4 | Less red scatter. |
| Wax | 1.0 | `(3.0, 3.0, 3.0)` | 1.45 | Uniform deep scatter. |
| Marble | 1.0 | `(5.0, 5.0, 5.0)` | 1.5 | Very deep scatter; scale to object size. |
| Milk | 1.0 | `(2.5, 2.5, 3.0)` | 1.35 | Slight blue tint. |
| Leaf | 1.0 | `(0.5, 1.0, 0.3)` | 1.4 | Green dominant; use Thin Wall for single planes. |

### Cloth and Sheen

Cloth is Metallic 0.0 with high roughness and Sheen for the fuzzy grazing-angle reflection: `Sheen Weight` ≈ 0.1 cotton, 0.3 velvet, 0.5+ plush; `Sheen Roughness` 0.5 typical; `Sheen Tint` a slightly desaturated base color, or white for plush.

```python
obj = bpy.data.objects['GEO-target']

def make_cloth(name, base, roughness=0.9, sheen=0.5, sheen_rough=0.5, tint=(0.8, 0.6, 0.6, 1.0)):
    mat, bsdf, _ = new_principled(name)
    set_input(bsdf, 'Base Color', base)
    set_input(bsdf, 'Metallic', 0.0)
    set_input(bsdf, 'Roughness', roughness)
    set_input(bsdf, 'Sheen Weight', sheen)
    set_input(bsdf, 'Sheen Roughness', sheen_rough)
    set_input(bsdf, 'Sheen Tint', tint)
    return mat

velvet = make_cloth('MAT-velvet_red', (0.6, 0.0, 0.1, 1.0), 0.9, sheen=0.5, tint=(0.8, 0.6, 0.6, 1.0))
cotton = make_cloth('MAT-cloth_cotton_white', (0.63, 0.60, 0.50, 1.0), 0.85, sheen=0.2, tint=(1.0, 1.0, 1.0, 1.0))
assign_material(obj, velvet)
```

### Emission and Practical Lights

For an emissive surface that must export, keep Principled and set `Emission Color` + `Emission Strength`. For a render-only practical light (bulb, LED panel, neon tube), replace the Principled BSDF with `ShaderNodeEmission`; it contributes scene illumination in Cycles and does not export to glTF, so exclude it from export selection.

```python
obj = bpy.data.objects['GEO-target']

mat, bsdf, _ = new_principled('MAT-bulb_glow_exportable')
set_input(bsdf, 'Base Color', (1.0, 0.92, 0.78, 1.0))
set_input(bsdf, 'Emission Color', (1.0, 0.85, 0.60, 1.0))  # ~3200K tungsten
set_input(bsdf, 'Emission Strength', 20.0)
assign_material(obj, mat)

mat, bsdf, out_node = new_principled('MAT-bulb_practical_cycles')
nt = mat.node_tree
nt.nodes.remove(bsdf)
em = nt.nodes.new("ShaderNodeEmission")
set_input(em, 'Color', (1.0, 0.92, 0.78, 1.0))
set_input(em, 'Strength', 1500.0)  # 1-2 cm bulb
nt.links.new(out_sock(em, 'Emission'), out_node.inputs['Surface'])
```

Mesh emission brightness scales with **surface area**, not just Strength: smaller area needs higher Strength. Doubling a sphere's radius reduces the required Strength by ~4×.

| Emitter size | Equivalent | Emission Strength |
|---|---|---|
| 1–2 cm sphere (Edison bulb) | 40 W warm bulb | 800–1500 |
| 3–5 cm sphere (LED globe) | 60–100 W bulb | 1500–3000 |
| 10 × 10 cm flat panel | Indoor LED panel | 100–300 |
| 100 × 30 cm strip | Neon sign tube | 50–150 |
| Large window plane | Daylight fill | 5–20 |

| Color temperature | Emission Color (linear) |
|---|---|
| Tungsten 3200 K | `(1.0, 0.85, 0.6)` |
| LED warm 3000 K | `(1.0, 0.8, 0.6)` |
| Daylight 5500 K | `(1.0, 1.0, 1.0)` |
| Cool fluorescent 4500 K | `(0.95, 0.95, 1.0)` |

For a lamp shade, a single mesh shows only its outside material: duplicate the shade, flip its normals, scale it to ~97%, and give it a bright matte white interior material (roughness ~0.5) so bulb light reflects inside. Pair mesh emitters with real lights and exposure per [lighting-guide.md](lighting-guide.md).

## Procedural Materials

Use procedural node graphs as authoring layers for wood, marble, stone, and fabric; they do not export to glTF/FBX/USD, so bake them to image maps before export ([texture-baking-guide.md](texture-baking-guide.md)). Standard skeleton: `Texture Coordinate → Mapping → [Noise / Wave / Voronoi] → ColorRamp or Mix → Principled input`. Choose coordinates by purpose:

| Texture Coordinate output | Space | Use for |
|---|---|---|
| `Generated` | Mesh local bounding box 0–1 before object transforms | Per-object bands/rings (for example carrot wave bands along local Z); stretches with the mesh. |
| `Object` | Object-space metres | Physically scaled noise/bump consistent across pieces; keep object scale applied (1 unit = 1 m). |
| `UV` | Per-loop UV map | Image textures and unwrap-dependent patterns (torus/box stripe wraps). |
| `Normal`, `Camera`, `Window`, `Reflection` | View/world dependent | Not for surface patterns. |

All procedural snippets use 5.3 socket names: Noise/Wave outputs `Factor`/`Color`, ColorRamp input `Factor`, and `ShaderNodeMix` with `data_type` + index access (`FLOAT`: inputs 0/2/3, output 0; `RGBA`: inputs 0/6/7, output 2).

### Procedural Wood

Wave bands for grain plus Noise for variation, multiplied as a float mask into a two-stop wood ColorRamp; Bump adds fine relief.

```python
obj = bpy.data.objects['GEO-target']

mat, bsdf, _ = new_principled('MAT-wood_oak_procedural')
nt, links = mat.node_tree, mat.node_tree.links
tc = nt.nodes.new("ShaderNodeTexCoord")
mapping = nt.nodes.new("ShaderNodeMapping")
set_input(mapping, 'Scale', (3.0, 3.0, 3.0))
links.new(out_sock(tc, 'Object'), mapping.inputs['Vector'])

wave = nt.nodes.new("ShaderNodeTexWave")
wave.wave_type, wave.bands_direction = 'BANDS', 'X'
set_input(wave, 'Scale', 5.0)
set_input(wave, 'Distortion', 4.0)
links.new(out_sock(mapping, 'Vector'), wave.inputs['Vector'])

noise = nt.nodes.new("ShaderNodeTexNoise")
set_input(noise, 'Scale', 8.0)
links.new(out_sock(mapping, 'Vector'), noise.inputs['Vector'])

mix = nt.nodes.new("ShaderNodeMix")
mix.data_type, mix.blend_type = 'FLOAT', 'MULTIPLY'
mix.inputs[0].default_value = 0.5
links.new(out_sock(wave, 'Factor'), mix.inputs[2])
links.new(out_sock(noise, 'Factor'), mix.inputs[3])

ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.25
ramp.color_ramp.elements[0].color = (0.15, 0.07, 0.03, 1.0)
ramp.color_ramp.elements[1].position = 0.75
ramp.color_ramp.elements[1].color = (0.60, 0.35, 0.18, 1.0)
links.new(mix.outputs[0], ramp.inputs['Factor'])
links.new(out_sock(ramp, 'Color'), bsdf.inputs['Base Color'])

bump = nt.nodes.new("ShaderNodeBump")
set_input(bump, 'Strength', 0.15)
set_input(bump, 'Distance', 0.002)
links.new(mix.outputs[0], bump.inputs['Height'])
links.new(out_sock(bump, 'Normal'), bsdf.inputs['Normal'])
set_input(bsdf, 'Roughness', 0.7)
assign_material(obj, mat)
```

For varnished oak, call `set_coat(bsdf, weight=0.6, roughness=0.08)` on this material's BSDF (or build it with Coat from the [plastics recipe](#plastic-lacquer-and-silicone)).

### Procedural Marble

Voronoi distance-to-edge draws veins; Noise offsets the mapping for organic waviness; a ColorRamp maps vein to stone. Polish with Coat.

```python
obj = bpy.data.objects['GEO-target']

mat, bsdf, _ = new_principled('MAT-marble_procedural')
nt, links = mat.node_tree, mat.node_tree.links
tc = nt.nodes.new("ShaderNodeTexCoord")

noise = nt.nodes.new("ShaderNodeTexNoise")
set_input(noise, 'Scale', 1.2)
links.new(out_sock(tc, 'Object'), noise.inputs['Vector'])

mapping = nt.nodes.new("ShaderNodeMapping")
set_input(mapping, 'Scale', (1.5, 1.5, 1.5))
links.new(out_sock(tc, 'Object'), mapping.inputs['Vector'])
links.new(out_sock(noise, 'Color'), mapping.inputs['Location'])

vor = nt.nodes.new("ShaderNodeTexVoronoi")
vor.feature = 'DISTANCE_TO_EDGE'
set_input(vor, 'Scale', 2.5)
set_input(vor, 'Randomness', 1.0)
links.new(out_sock(mapping, 'Vector'), vor.inputs['Vector'])

ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.28, 0.31, 0.29, 1.0)  # vein
ramp.color_ramp.elements[1].position = 0.09
ramp.color_ramp.elements[1].color = (0.82, 0.80, 0.75, 1.0)  # stone
links.new(out_sock(vor, 'Distance'), ramp.inputs['Factor'])
links.new(out_sock(ramp, 'Color'), bsdf.inputs['Base Color'])
set_input(bsdf, 'Roughness', 0.2)
set_coat(bsdf, weight=0.5, roughness=0.05)
assign_material(obj, mat)
```

### Procedural Fabric Weave

Two perpendicular Wave textures (warp X, weft Y) multiplied together make a woven crosshatch mask for color and Bump; Sheen gives the fuzzy fabric edge.

```python
obj = bpy.data.objects['GEO-target']

mat, bsdf, _ = new_principled('MAT-fabric_weave_procedural')
nt, links = mat.node_tree, mat.node_tree.links
tc = nt.nodes.new("ShaderNodeTexCoord")
mapping = nt.nodes.new("ShaderNodeMapping")
links.new(out_sock(tc, 'Object'), mapping.inputs['Vector'])

warp = nt.nodes.new("ShaderNodeTexWave")
warp.wave_type, warp.bands_direction = 'BANDS', 'X'
set_input(warp, 'Scale', 30.0)
set_input(warp, 'Distortion', 1.5)
links.new(out_sock(mapping, 'Vector'), warp.inputs['Vector'])

weft = nt.nodes.new("ShaderNodeTexWave")
weft.wave_type, weft.bands_direction = 'BANDS', 'Y'
set_input(weft, 'Scale', 30.0)
set_input(weft, 'Distortion', 1.5)
links.new(out_sock(mapping, 'Vector'), weft.inputs['Vector'])

mix = nt.nodes.new("ShaderNodeMix")
mix.data_type, mix.blend_type = 'FLOAT', 'MULTIPLY'
mix.inputs[0].default_value = 0.5
links.new(out_sock(warp, 'Factor'), mix.inputs[2])
links.new(out_sock(weft, 'Factor'), mix.inputs[3])

ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.15
ramp.color_ramp.elements[0].color = (0.12, 0.10, 0.09, 1.0)
ramp.color_ramp.elements[1].position = 0.85
ramp.color_ramp.elements[1].color = (0.45, 0.38, 0.32, 1.0)
links.new(mix.outputs[0], ramp.inputs['Factor'])
links.new(out_sock(ramp, 'Color'), bsdf.inputs['Base Color'])

bump = nt.nodes.new("ShaderNodeBump")
set_input(bump, 'Strength', 0.2)
set_input(bump, 'Distance', 0.001)
links.new(mix.outputs[0], bump.inputs['Height'])
links.new(out_sock(bump, 'Normal'), bsdf.inputs['Normal'])
set_input(bsdf, 'Roughness', 0.85)
set_input(bsdf, 'Sheen Weight', 0.3)
set_input(bsdf, 'Sheen Roughness', 0.5)
set_input(bsdf, 'Sheen Tint', (1.0, 1.0, 1.0, 1.0))
assign_material(obj, mat)
```

## Measured Value Tables

Linear values plug straight into color sockets; sRGB values are for textures, color pickers, and `build_pbr_material --color` (use `srgb()` on 0–1 values before assigning sRGB numbers to a socket; the tables' sRGB 8-bit columns are 0–255, so divide by 255 first). Sources: Unreal Engine physically-based materials docs, physicallybased.info, DONTNOD charts; look up exotic materials at physicallybased.info.

### Metals: F0 Reflectance

Metallic = 1.0, Base Color (linear RGB) = F0; Roughness controls polish.

| Metal | Linear RGB | sRGB 8-bit | Typical roughness |
|---|---|---|---|
| Silver | 0.972, 0.960, 0.915 | 252, 250, 245 | 0.1–0.3 |
| Aluminum | 0.913, 0.922, 0.924 | 245, 246, 246 | 0.2–0.5 |
| Gold | 1.000, 0.766, 0.336 | 255, 226, 155 | 0.1–0.35 |
| Copper | 0.955, 0.638, 0.538 | 250, 208, 192 | 0.2–0.45 |
| Brass | 0.910, 0.778, 0.423 | 244, 228, 173 | 0.2–0.4 |
| Iron / steel | 0.560, 0.570, 0.580 | 196, 199, 199 | 0.3–0.6 (brushed 0.25) |
| Chromium | 0.550, 0.556, 0.554 | 196, 197, 196 | 0.02–0.15 |
| Titanium | 0.542, 0.497, 0.449 | 194, 187, 177 | 0.3–0.5 |
| Nickel | 0.660, 0.609, 0.526 | 211, 203, 190 | 0.2–0.4 |
| Platinum | 0.672, 0.637, 0.585 | 213, 208, 200 | 0.15–0.35 |

### Dielectrics

Metallic = 0.0, IOR 1.5 unless noted; values are sRGB albedo (0–255) and roughness ranges.

| Material | sRGB albedo | Roughness / extras |
|---|---|---|
| Charcoal / black rubber | 50, 50, 50 | 0.8–0.95 |
| Asphalt (fresh / worn) | 60 / 90 | 0.8–0.95 |
| Car tire | 40 | 0.85 |
| Black plastic | 30–45 | 0.3–0.6 |
| White plastic | 220–230 | 0.2–0.5 |
| Concrete | 130–150 | 0.8–0.95 |
| Brick (red) | 150, 80, 60 | 0.8–0.9 |
| Wood (oak, unfinished) | 160, 120, 80 | 0.6–0.8; varnished 0.2 + Coat |
| Fabric (cotton) | color, ≤ 230 | 0.8–1.0 + Sheen 0.3–0.6 |
| Leather | color | 0.4–0.7 |
| Skin (light / dark) | 230, 180, 160 / 90, 60, 45 | 0.4–0.6, Subsurface 1, IOR 1.4 |
| Grass | 75, 110, 45 | 0.6–0.8 |
| Sand | 190, 170, 130 | 0.8–0.95 |
| Fresh snow | 240, 240, 240 | 0.6–0.8 |
| Water | 255 + Transmission 1 | 0.01–0.05, IOR 1.33 |
| Glass | 255 + Transmission 1 | 0.01–0.03, IOR 1.5 |
| Car paint | color | 0.3–0.5 base, Coat 1 rough 0.03 |
| Ceramic / porcelain | 230–240 | 0.05–0.2 |

### Index of Refraction

Normal-incidence dielectric reflectance is F0 = ((n − 1)/(n + 1))², so IOR 1.5 gives F0 ≈ 0.04. Change IOR rather than forcing non-default Specular IOR Level when matching measured dielectrics.

| Material | IOR | Material | IOR |
|---|---|---|---|
| Ice | 1.31 | Leaf | 1.40 |
| Water | 1.33 | Skin | 1.40 |
| Milk | 1.35 | Plastic | 1.45 |
| Wax | 1.45 | Glass (generic) | 1.50 |
| Marble | 1.50 | Bottle glass | 1.52 |
| Diamond | 2.42 | — | — |

### Roughness by Finish

| Finish | Roughness | Finish | Roughness |
|---|---|---|---|
| Mirror / polished metal | 0.02–0.15 | Brushed metal | 0.25–0.4 |
| Gloss / lacquer | 0.05–0.2 | Satin | 0.3–0.5 |
| Matte plastic | 0.3–0.6 | Weathered metal | 0.5–0.8 |
| Unfinished wood / stone | 0.6–0.9 | Rubber / asphalt | 0.8–0.95 |

### Texture Set Sanity Checks

- Average base color luminance for dielectrics should sit around sRGB 50–200 (mean ~120); pure black (0) or pure white (255) pixels on a dielectric are almost always wrong.
- Metal base color below ~sRGB 170: the metallic mask or albedo is wrong — that dark area is probably dirt and should be dielectric. Measured dark metals sit at sRGB 177–199 (titanium, chromium, iron/steel), so do not reject values from the table.
- Roughness map near-uniform (standard deviation < 0.02): add variation.
- Normal map average should be ≈ (128, 128, 255); if average blue < 200 or RGB is far off, the color space is wrong or it is a height map labelled as normal.
- Measure loaded images in Python with `img.pixels.foreach_get(arr)` plus numpy (`arr.reshape(-1, 4)[:, :3].mean(0)`).

## Surface Detail, Wear, and Decals

Start from an established base material. Decide where the object is touched, exposed to weather, assembled, or cleaned, and place a few places where surface history changes; preserve quiet areas and clean bands between worn edges so the wear reads. Rebuilding a working base can disconnect an artist's setup — edit the intended sockets instead.

- **Feature scale first:** start from a physical feature size. A 100 mm patch spanning 500 pixels makes a 0.4 mm grain only ~2 pixels wide; finer bumps turn into noise or disappear under denoising. Use `Object` coordinates for consistent scale across adjacent pieces, separate broad roughness variation from fine relief, keep high contrast out of Base Color unless it is visible in the real finish, and compare a smooth patch with the textured one under the same grazing light.
- **Controlled wear via `smart_material.py`:** inserts one reversible `TX_Layers` node group in front of each Principled BSDF (Base Color, Roughness, Metallic). Curvature comes from a `TX_Curvature` point attribute (mid-poly meshes) or baked curvature/AO maps (`--curvature-map`, `--ao-map`, `--uv`) for low-poly meshes. Inspect returned `objects`, `materials`, `curvature` (only when no `--curvature-map`), `warning`, `note`, `params`. `--edge-width` should match the intended band width and object scale; `--scale` controls object-space noise feature size. Recompute curvature after topology changes; a `note` about low vertex density means wear spreads over whole faces — bake a curvature map and pass `--curvature-map`. `--remove` restores original links/values and removes the generated curvature attribute; remove newer layers first and inspect a rewired shader before retrying.
- **Decals via `decal.py`:** creates a subdivided plane at the nearest surface point, aligned to the surface normal, projected with Shrinkwrap at a fixed offset (default 2 mm, above the 1 mm z-fight threshold), parented to the target, with a `DITHERED` alpha material, backface culling, and no shadow. Inspect returned `decal`, `gap_min_m`, `gap_max_m`, and any `warning`: corners lifting (> 3× offset) → split the label or reduce its footprint; dipping near creases → raise `--offset` or move off the edge. Keep a small positive clearance and check from grazing angles. A mesh decal needs its own export selection or must be projected/baked into the texture; verify the target's alpha handling and draw calls.
- **Texture sets via `build_pbr_material.py`:** one directory per texture set (or list exact files), because different resolutions or variants in one folder can make the first filename match win. Filenames decide roles (`basecolor/albedo/diffuse/_bc/_col`, `normal/_n/nor_gl/nor_dx`, `rough`, `metal`, `ao/occlusion`, `orm/arm`, `height/disp`, `emissive/emission`, `opacity/alpha`); a supplied ORM takes precedence over separate AO/roughness/metallic files, and the returned `maps` lists only the maps actually wired. Inspect returned `maps`, `material`, and `assigned`; check the faces use the intended slot.
- **Export handoff:** before delivering to glTF/Unity/Roblox-style targets, bake procedural channels and wear layers to portable image maps with [texture-baking-guide.md](texture-baking-guide.md), then wire the baked set with `build_pbr_material.py` (or a Principled-only graph). For glTF use the expected metallic-roughness channels; Unity pipelines often expect smoothness in alpha (invert roughness); Roblox SurfaceAppearance uses separate maps — confirm conventions in [export-optimization-guide.md](export-optimization-guide.md).

| Layer | Where it belongs | Signal to verify |
|---|---|---|
| Edge wear | Handling points and exposed corners | Correct substrate shows under damaged paint; `--under-metallic 0` for wood/primer. |
| Rust | Exposed ferrous surfaces with moisture | Oxidized areas become rougher and dielectric; avoid uniform orange noise. |
| Grime | Protected recesses and fastener bases | Cavities accumulate more dirt than contact surfaces. |
| Dust | Up-facing surfaces shielded from wiping | Change roughness as well as color; inspect underside leakage. |
| Breakup | Local changes in surface finish | Broad highlights reveal scale and repetition better than flat albedo. |

## Scripts

Call from MCP inside `execute_blender_code`: `sys.path.insert(0, r"<skill-dir>/scripts")`, import the module, call `<name>.run(**kwargs)` — it returns a schema dict (top-level code assigns `result`; no `return`; see [core-workflow-guide.md](core-workflow-guide.md)). Headless: `python ../scripts/run_in_blender.py --tool <name> -- ...` (`--blend file.blend` opens a saved scene; script flags such as `--save out.blend` go after the `--`). Offline helpers live in `../scripts/analysis/`; none are needed for materials.

| Script | What it does | Returns | Key parameters |
|---|---|---|---|
| `../scripts/build_pbr_material.py` | Builds a Principled material from a texture folder/files or measured preset; sets sRGB vs Non-Color, flips DX normals, wires ORM via Separate Color, AO via `glTF Material Output`. Preserves same-named artist materials by building independently; shared mesh data is preserved (object-linked slot or copied mesh). Without `objects` the material is kept standalone with a fake user. | `{ok, material, maps, assigned}` | `name`, `textures`, `preset` (`gold, silver, copper, iron, aluminum, chrome, titanium, brass, plastic, rubber, wood, concrete, glass, water, skin, fabric, paint, ceramic`), `color` (sRGB 0–1; implies `plastic` if no preset), `objects`, `tile`, `alpha="clip"\|"blend"`, `displacement="bump"\|"both"`, `dx_normal` |
| `../scripts/smart_material.py` | Reversible curvature-driven wear layers (edge wear, rust, grime, dust, roughness breakup) as one `TX_Layers` group before Principled inputs. | `{ok, objects, materials, curvature?, params, warning?, note?}` (`curvature` absent when `curvature_map` is passed) or `{ok, removed, objects}` | `objects`, `wear`, `grime`, `dust`, `rust`, `breakup`, `scale`, `edge_width`, `under_color`, `under_metallic`, `under_roughness`, `grime_color`, `dust_color`, `curvature_map`, `ao_map`, `uv`, `remove=True`; `under_color`/`grime_color`/`dust_color` are sRGB 0–1 and converted to linear internally |
| `../scripts/decal.py` | Conforming decal mesh with projected Shrinkwrap, alpha material (`DITHERED`), backface culling, no shadow, parented to target; reports measured surface gap. | `{ok, decal, target, size_m, offset_m, subdiv, gap_min_m, gap_max_m, warning?}` | `target`, `at` (world xyz point near surface), `image` or `color` (linear RGB), `size` (width m; height follows image aspect), `rotation` (degrees), `offset` (default 0.002), `subdiv`, `name` |

```python
import sys
sys.path.insert(0, r"<skill-dir>/scripts")
import build_pbr_material as bpm
import smart_material as sm
import decal

r_build = bpm.run(name="M_Crate", preset="wood", objects=["SM_Crate"])
r_wear = sm.run(objects=["SM_Crate"], wear=0.25, grime=0.15, edge_width=0.004)
r_decal = decal.run(target="SM_Crate", at=(0.0, -0.5, 0.4), image="C:/decals/label.png", size=0.2)
result = {"build": r_build, "wear": r_wear, "decal": r_decal}
```

```bash
python ../scripts/run_in_blender.py --blend crate.blend --tool build_pbr_material -- --name M_Crate --textures //textures/crate --objects SM_Crate --save material.blend
python ../scripts/run_in_blender.py --blend product.blend --tool build_pbr_material -- --name M_Paint --preset paint --color 0.13 0.32 0.52 --objects Housing --save painted.blend
python ../scripts/run_in_blender.py --blend painted.blend --tool smart_material -- --objects Housing --wear 0.2 --grime 0.1 --edge-width 0.002 --save worn.blend
python ../scripts/run_in_blender.py --blend low.blend --tool smart_material -- --objects SM_Crate --curvature-map //tex/T_Crate_CURV.png --ao-map //tex/T_Crate_AO.png --uv UVMap --wear 0.35 --grime 0.25 --save layered.blend
python ../scripts/run_in_blender.py --blend wall.blend --tool decal -- --target Wall --at 0 -0.1 1.5 --image //decals/label.png --size 0.4 --rotation 5 --save labeled.blend
```

Validate built or assigned materials with `../scripts/qa_check.py` (`{ok, pass, errors, warnings, ...}`). It flags faces on empty/missing slots, missing texture files, data maps left in sRGB, and Non-Color images driving Base Color; full options are in [asset-qa-guide.md](asset-qa-guide.md).

## Workflow Checklist

1. **Classify** the material with the [decision tree](#decision-tree-and-the-metallic-switch); write down Metallic (0 or 1), IOR, roughness, and any Coat/Sheen/Subsurface/Transmission values.
2. **Build** with the closest recipe or preset; keep one Principled BSDF per material and a `MAT-*` name.
3. **Wire maps** (if any) per the channel contract; verify color spaces (`qa_check`) and that Base Color/Emission are sRGB while data maps are Non-Color.
4. **Add surface history** only where the object is handled or exposed (`smart_material.py`, decals, procedural wear), preserving quiet areas; keep feature size visible at render resolution.
5. **Verify visually:** inspect under neutral light and a grazing highlight, rotate the light across embossed detail to catch inverted normals, inspect at actual size for sparkles, stretched grain at seams, and lost lettering, and test transparency over light and dark backgrounds.
6. **Prepare export:** bake procedural/wear/volume constructs to image maps ([texture-baking-guide.md](texture-baking-guide.md)), confirm alpha mode/cutoff and channel layout in the target, and run `qa_check`; target conventions are in [export-optimization-guide.md](export-optimization-guide.md).

## Common Pitfalls

- **Shader lookups use `Fac` and fail** — Blender 5.3 Noise Texture and Wave Texture outputs are named `Factor` (plus `Color`), and the ColorRamp input is `Factor`, not `Fac` → look up sockets through `out_sock`/`in_sock`/`set_input` with the 5.3 names in [Socket Rules and Helpers](#socket-rules-and-helpers).
- **Principled socket names differ from old tutorials** — 5.3 inputs are `Base Color`, `Metallic`, `Roughness`, `IOR`, `Alpha`, `Normal`, `Subsurface Weight/Radius/Scale/IOR/Anisotropy`, `Specular IOR Level`, `Specular Tint`, `Transmission Weight`, `Coat Weight/Roughness/IOR/Tint/Normal`, `Sheen Weight/Roughness/Tint`, `Emission Color/Strength`, `Thin Film Thickness/IOR`, etc.; legacy names such as `Subsurface`, `Specular`, `Clearcoat`, `Transmission`, `Sheen`, and `Emission` are not valid → use the 5.3 input list above.
- **`KeyError: 'Subsurface IOR'` or `inputs.get('Subsurface IOR')` returns `None`** — disabled inputs (`Weight`, `Subsurface IOR`) have `enabled=False` in the 5.3 data API and are skipped by string-key lookup but reachable by iteration, and their value is honoured at render time → always set defaults through the `set_input` helper, which iterates `node.inputs` by name.
- **A misspelled socket silently does nothing** — direct `node.inputs[...]` / `outputs[...]` name misses are not checked and can fail or skip without a clear message → look up via `.get(name)` plus iteration and raise a clear error listing available sockets (`_sock`, `in_sock`, `out_sock`); use positional indices only on multi-socket nodes such as `ShaderNodeMix`.
- **A node is missing when looked up as `nodes['Principled BSDF']`, or `use_nodes` warns** — node names are localized and new 5.3 materials already include a Principled BSDF + Material Output; `mat.use_nodes` is deprecated → find nodes by `n.type == 'BSDF_PRINCIPLED'` / `'OUTPUT_MATERIAL'` (or use `new_principled`) and never set `use_nodes`.
- **Textures look stretched, tiny, or inconsistent across pieces** — `Generated` follows the mesh's local bounding box 0–1 before object transforms, `Object` is in metres and consistent across pieces, and `UV` is required for unwrap-dependent patterns (torus/box stripes) → choose coordinates by the table in [Procedural Materials](#procedural-materials); use `Object` (with scale applied) for physical noise/bump and `UV` for texture maps.
- **A material is not visible on the faces you expected** — material slots live on `obj.data.materials` and faces reference a slot index; appending adds a slot without reassigning faces → use `obj.data.materials.clear(); obj.data.materials.append(mat)` to make mat slot 0 everywhere, replace only the intended slot on multi-material meshes, and remember shared mesh data changes for every user (use `slot.link = 'OBJECT'` for a per-object override).
- **Metal looks plasticky** — Metallic was set somewhere between 0.2 and 0.8, which is energy-non-conservative → set exactly 0.0 or 1.0; use a texture/mask (or Mix Shader for render-only partial coverage) when a surface is partly metal; reserve ~0.8 for dark mirror lenses as a stylistic exception.
- **Metal renders black or very dark** — metallic Base Color is too dark; real metals reflect 30–100% → use measured linear F0 values from [Metals: F0 Reflectance](#metals-f0-reflectance); the darkest table entries are titanium (sRGB 177–194, 0.449–0.542 linear) and chromium/iron/steel (sRGB 196–199), so channels well below those values (roughly below sRGB 170) are wrong, not measured F0.
- **Roughness 0 gives noisy artifacts or fireflies** — an exact mirror lobe aliases in renders, and `build_pbr_material --preset glass` / `water` leaves Roughness at 0.0 → use a minimum of 0.01–0.05 (polished metal 0.02–0.05, clear glass 0.01–0.03) and raise the glass/water preset roughness after building.
- **Changing Specular has no effect on a metal** — at Metallic 1.0 the specular color comes from Base Color (F0); `Specular IOR Level`/`Specular Tint` act on dielectrics → adjust Base Color and Roughness for metals.
- **Glass renders black inside or loses its tint** — Cycles transmission bounces (default 12) are too low for thick/layered glass, the mesh is not closed, or Base Color and Volume Absorption are both tinted → raise `bpy.context.scene.cycles.transmission_bounces` to 24, use a closed manifold mesh, keep the surface near-white, and let `Volume Absorption` carry the color.
- **Data maps are set to sRGB or normal shading looks wrong** — roughness, metallic, AO, height, alpha, and normal maps must be Non-Color; sRGB normal maps (and Non-Color images driving Base Color) cause wrong shading/washed-out color and are flagged by `qa_check` → set color spaces per the channel contract in [Principled-Only Export-Safe Rule](#principled-only-export-safe-rule); load independent image datablocks if one file serves as both color and data.
- **Materials render magenta/pink or show missing-image colors** — an Image Texture node points at a missing or unloaded image (`image=None` or a stale file path) → fix or pack the image path, check `bpy.data.images` and the `qa_check` missing-texture report, and re-verify the render.
- **Procedural material is missing or flat in glTF/FBX** — procedural nodes, Volume Absorption, and `ShaderNodeEmission` do not export; glTF carries Principled + image textures → bake procedural channels to image maps ([texture-baking-guide.md](texture-baking-guide.md)) and wire the baked result through a Principled-only graph.
- **Varnished, lacquered, or car-paint surfaces look single-layered** — Coat was ignored, losing the dual-layer reflection → add `Coat Weight` 0.5–1.0, `Coat Roughness` 0.03–0.08, `Coat IOR` 1.5.
- **A whole object looks flat and artificial** — one uniform material without roughness variation or wear → add breakup, edge wear, grime, or dust with `smart_material.py` or procedural masks and keep quiet areas between them.
- **Wear spreads across flat faces, or `--remove` leaves a broken material** — `smart_material.py` curvature comes from the `TX_Curvature` vertex attribute, which is too sparse on low-poly meshes, and `--remove` expects the recorded original links to still be present → bake curvature/AO maps and pass `--curvature-map` / `--ao-map` with `--uv`, match `--edge-width` to object scale, remove newer layers before `--remove`, and inspect a rewired shader before retrying.
- **Decal corners lift, float, or dip through the surface** — the decal plane spans a convex crease or is too large for its projected offset → inspect `gap_min_m`/`gap_max_m` and `warning`; reduce `--size`, move off the crease, raise `--offset`, or split the label.
- **The wrong texture map is picked from a folder** — varied resolutions or variants in one directory make the first filename-suffix match win → use one directory per texture set or list exact files, and inspect returned `maps`.
- **AO darkens physical lighting incorrectly** — Principled has no AO input; multiplying AO into albedo that receives direct/indirect light double-darkens it → keep AO out of albedo for physical renders and wire it into the `glTF Material Output` group's `Occlusion` socket for export.
- **Displacement looks like bump only or loses silhouette** — `--displacement both` needs adequate tessellation in Cycles; bump-only pipelines only change shading → tessellate before choosing `both`, set a source-specific Midlevel/Scale, and check whether the silhouette changes as intended.
- **Alpha mode differs in the target engine** — `--alpha clip` selects `DITHERED` and `--alpha blend` selects `BLENDED` for `surface_render_method`, but dithering alone does not establish engine cutoff → inspect the exported alpha mode and cutoff in the actual target importer.
- **Material colors look washed out or too dark** — direct socket values are scene-linear while sRGB numbers were pasted in (or vice versa; `build_pbr_material --color` and `smart_material` colors take sRGB 0–1) → use linear tuples/F0 tables for sockets and convert 0–1 sRGB values with `srgb()` (divide 8-bit 0–255 table values by 255 first).
- **Subsurface scattering is too strong or too weak on a rescaled object** — `Subsurface Scale` multiplies `Subsurface Radius` and depends on object/scene scale → set `Subsurface Scale` in metres to suit the object's real size (roughly 0.01 for a human-scale head; divide for miniatures) and keep Radius as RGB ratios.
- **Fine procedural grain turns into noise or vanishes** — feature size is below render resolution or denoising scale → pick a physical feature size first (a 0.4 mm grain in a 100 mm patch spanning 500 px is ~2 px wide), keep the pattern in `Object` coordinates, and judge it under a grazing highlight.
