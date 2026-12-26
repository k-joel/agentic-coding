# Weather FX Reference Guide

Scope: light a Blender 5.3+ scene's sky, fog, precipitation, wet/snow surfaces, and lightning with measured values and reversible script layers, then hand engine-readable masks to real-time renderers. All presets assume meter-scale scenes.

Pairs with [core-workflow-guide.md](core-workflow-guide.md) for the `execute_blender_code` contract and runner rules, [lighting-guide.md](lighting-guide.md) for lamps, HDRI, and studio setups, [rendering-guide.md](rendering-guide.md) for engines, exposure, and AgX looks, and [compositing-guide.md](compositing-guide.md) for post-processing. Terrain, scatter, and modular assets live in [environment-kits-guide.md](environment-kits-guide.md).

## Contents

- [Preflight](#preflight)
- [Workflow Order](#workflow-order)
- [Scripts and Contracts](#scripts-and-contracts)
- [Sky and Time of Day](#sky-and-time-of-day)
- [Moods and Night Looks](#moods-and-night-looks)
- [Light Values](#light-values)
- [Fog and Volumetrics](#fog-and-volumetrics)
- [Precipitation](#precipitation)
- [Surface Weather](#surface-weather)
- [Lightning](#lightning)
- [Verification and Loop Checks](#verification-and-loop-checks)
- [Real-Time Engine Handoff](#real-time-engine-handoff)
- [Weather Value Library](#weather-value-library)
- [Common Pitfalls](#common-pitfalls)

## Preflight

1. **Connection:** if the `blender` MCP namespace is missing or failing, run [setup-guide.md](setup-guide.md) first. Wrap Python sent to `tools.blender.execute_blender_code` in `String.raw`, and assign `result` at top level (no `return`).
2. **Read the scene first:** `env_report` reports `camera`, `units.scale_length`, `engine`, `frame_range`/`fps`, view transform/look, and `objects`. Weather presets assume meter-scale units and use the active scene camera.
3. **Decide the key side before touching exposure:** know which side of the subject gets the key and where the viewer must still read detail. Check the active camera, horizon, world, existing practical lamps, color management, and compositor.
4. **Preserve the original:** work on a copy so the original world and color settings stay available. If the sky is already approved, keep it and start with the precipitation or surface layer. Never reset a user's live scene.
5. **Camera clip distance:** default camera `clip_end` is 1000 m, which clips large ground planes and distant strikes/fog boundaries → raise it (see [cameras-guide.md](cameras-guide.md)) before evaluating wide scenes.

## Workflow Order

| Step | Action | Tool | Output to verify |
|---|---|---|---|
| 1 | Establish time of day and key direction | `scene_mood` | `time`, `heading`, `key`, `exposure`, `practical_scale` |
| 2 | Render a dry baseline with the same camera/view transform | rendering | Baseline plate for comparison |
| 3 | Add depth / fog | `scene_mood --fog-visibility` or manual volume | `fog.density`, horizon blend, visible shafts |
| 4 | Layer precipitation | `precipitation` | `count`, `box_m`, `speed_ms`, `life_s`, `loop_frames` |
| 5 | Add surface response | `surface_weather` | `materials`, `params`, `snow_geometry`, `vertex_mask` |
| 6 | Add storm flashes | `lightning` | `flash_frames`, `peak_strength`, `sky_flash` |
| 7 | Verify loops and render, then hand off masks | rendering + export | Frame equality, mask/export checks |

For a storm, establish the world before layering precipitation and lightning. Grade after lighting is approved. For studio/product lighting, use [lighting-guide.md](lighting-guide.md) instead.

## Scripts and Contracts

| Script | Purpose | `run(**kwargs)` keys (CLI flags) |
|---|---|---|
| `../scripts/scene_mood.py` | Sky + sun/moon rig, night dome, height fog, exposure balance, mood presets, generated grade | `time, mood, elevation, heading, overcast, fog_visibility, fog_height, fog_color, fog_anisotropy, grade, use_exposure, keep_view, moon_elevation, city_glow, stars` (`--no-grade` sets `grade=False`) |
| `../scripts/precipitation.py` | Looping Geometry Nodes rain/snow/dust/ash/embers with ground collision and rain splashes | `type, intensity, density, wind, ground, distance, loop_frames, seed, splash, max_count` (`--no-splash`) |
| `../scripts/surface_weather.py` | Reversible material weather group (wet, puddles, ripples, streaks, snow), snow shell, vertex mask | `objects, wetness, puddles, ripples, streaks, snow, snow_depth, porosity, scale, vertex_mask, remove` |
| `../scripts/lightning.py` | Keyed multi-stroke sun flash, branching emissive bolt, optional world sky flash | `flashes, frames, strokes, at, distance, height, strength, bolt, sky, seed` (`--no-bolt`, `--no-sky`) |
| `../scripts/env_report.py` | Read-only version/units/camera/fps/settings | `limit, match` |

- **MCP pattern:** `sys.path.insert(0, r"<skill-dir>/scripts"); import scene_mood; result = scene_mood.run(time="golden", fog_visibility=300)` (`<skill-dir>` is the installed `blender-uber-guide` skill directory). Each `run()` returns a JSON-serializable dict with `ok: true` and raises `ValueError`/`KeyError` on invalid input.
- **Headless pattern:** `python ../scripts/run_in_blender.py [--empty | --blend IN.blend] --tool <name> -- <flags> [--save out.blend]`. `--tool NAME -- --help` prints the option schema. Chain saved outputs: each command reads the previous `.blend` and saves the next.
- **`--save` is CLI-only:** `bx.cli` pops `save` and calls `bpy.ops.wm.save_as_mainfile` only when `ok` is true. From MCP, `save=` is ignored; save explicitly with `bpy.ops.wm.save_as_mainfile(filepath=r"C:\out\night.blend", check_existing=False)`.
- **Path convention:** `//name` is blend-relative; other relative paths resolve from the process working directory. `--objects` omitted means selected meshes, else all visible meshes — pass explicit names.
- **Ownership:** re-runs replace only owned generated data: `scene_mood` → `ENV_Mood` collection, `ENV_World`, `ENV_Grade`; `precipitation` → `ENV_Weather_<Type>`, its material, `<Type>_Ground`; `lightning` → `ENV_Storm_*`. `surface_weather` records originals on materials (`env_weather`) and `--remove` restores them. Non-owned blocks with reserved names cause errors or are preserved.

## Sky and Time of Day

### Time presets and starting points

`scene_mood --time <preset>` sets sun elevation, a target grey-card brightness relative to noon, and the matching sky/light rig:

| Preset | Sun elevation | Brightness target | Adjust and check |
|---|---|---|---|
| `noon` | 60° | 1.0 | Look at shadow direction first. |
| `morning` | 20° | 1.0 | Increase `--overcast` toward 1 to reduce direct light. |
| `afternoon` | 35° | 1.0 | Same as noon/morning; check shadow length. |
| `golden` | 6° | 0.85 | Set `--heading` to distinguish opposite horizons; watch long shadows and reflected highlights. |
| `sunrise` / `sunset` | 1° | 0.7 | Opposite horizons differ only by `--heading`. |
| `blue_hour` | −4° | 0.35 | Sun below horizon (no direct sun); balance cool ambient fill against practical lights. |
| `night` | none (moon via `--moon-elevation`, default 35°) | 0.2 | Preserve a readable silhouette; adjust `--stars` and `--city-glow`. |
| `moonless` | none (no key light) | 0.1 | Usually needs local practical lights; returns a warning without accents. |

- `--elevation DEG` overrides the preset's sun elevation. An elevation below −12° or `time` `night`/`moonless` switches to the night dome; `night`/`moonless` force night even if an elevation is passed.
- **Heading:** `0°` points toward +Y, `90°` toward +X. Default heading = camera yaw + 135° (side/back light reads form; front light flattens). The sky rotation and the Sun lamp share the heading; the night moon's azimuth is heading + 40°.
- **Daytime rig:** a `MULTIPLE_SCATTERING` sky texture with `sun_disc=False`, plus a separate Sun lamp (`ENV_Mood_Sun`, angular size 0.545° clear → up to ≈ 25.5° at `overcast=1`) for crisp shadows in both engines. Sky strength is `0.0285 × mult`; Sun strength comes from the measured table in [Light Values](#light-values).
- **Night rig:** procedural night dome (zenith `(0.0040, 0.0065, 0.0140) × mult` blending to a horizon city glow), stars only on camera rays, and a cool moon lamp `ENV_Mood_Moon` (strength `0.3 × mult`, default color `(0.72, 0.82, 1.0)`). Autogenerated city glow is 0.3 for `night` and 0.6 for `moonless` when no explicit value or mood is given.
- **Overcast:** `--overcast 0..1` mixes the sky color toward a grey overcast value, scales direct sun by `(1 − overcast)^1.5`, widens the Sun lamp angle, and lowers preset brightness by 15% × overcast. At `1` there is no direct sun lamp.
- **Moods:** `--mood cyberpunk|horror|desert|underwater` supplies defaults (see [Moods and Night Looks](#moods-and-night-looks)). Explicit options override mood defaults. Check the effect on skin, neutrals, and emissive signs.
- **Report keys:** `ok`, `time`, `mood`, `heading`, `key: {light, strength, color, elevation}` (absent when no key lamp is created, such as `moonless`), `accents` (count, when the mood creates accent lights), `exposure` (computed correction in EV), `practical_scale`, `ambient`, `fog: {object, density, visibility_m, height_m}` (when fog is on), `grade` (generated name or kept-existing message, when grading applies), and `warnings` (when present).

### Baseline renders and examples

Render the same camera before and after each change, using a copy so the original world and color settings remain available. These are separate alternatives:

```powershell
python ../scripts/run_in_blender.py --blend street.blend --tool scene_mood -- --time golden --heading 95 --no-grade --save evening.blend
python ../scripts/run_in_blender.py --blend street.blend --tool scene_mood -- --time night --moon-elevation 30 --fog-visibility 250 --no-grade --save night.blend
python ../scripts/run_in_blender.py --blend street.blend --tool scene_mood -- --time morning --fog-visibility 120 --fog-height 4 --save mist.blend
```

Inspect existing lamps and disable competing keys in the working copy if appropriate; rebuilding the rig replaces its own lights and fog. Inspect the brightest practical and the shadow side of the subject, and compare contrast at two known distances before adding more fog.

### Exposure balance before grading

- By default `scene_mood` scales the world and its own lamp energies so a grey card reads the preset brightness relative to noon, and sets **view exposure to 0**. `exposure` in the report is the computed correction in EV.
- With `--use-exposure`, that EV is put on the view exposure instead of scaling the generated light rig. Practical lights you add yourself must then be multiplied by the returned `practical_scale` before comparing brightness.
- `--keep-view` preserves the existing view transform and look, but exposure is still set by the run (EV with `--use-exposure`, otherwise 0). Record the actual view exposure separately.
- `--no-grade` removes a previously generated `ENV_Grade` grade. Review any existing compositor effects and warnings; for a layered grade after lighting is approved use [compositing-guide.md](compositing-guide.md).
- **Depth starting points:** visibility ≈ 1000 m for distant haze, 250 m for a foggy street, 35 m for dense fog. Use a lit opening and an occluder so shafts are visible. If fine detail bands or disappears, check camera clip distances, EEVEE volume resolution, sample noise, and the fog box before raising light energy.

### Manual sky texture tuning

For a world with a `ShaderNodeTexSky` (for example `ENV_World` after a daytime `scene_mood` run):

```python
import bpy
import math

nt = bpy.context.scene.world.node_tree
sky = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeTexSky")
sky.sky_type = "MULTIPLE_SCATTERING"
sky.sun_disc = False
sky.sun_elevation = math.radians(6.0)
sky.sun_rotation = math.radians(95.0)
sky.altitude = 100.0
sky.air_density = 1.0
sky.aerosol_density = 1.0
sky.ozone_density = 1.0
result = {"sky": sky.sky_type, "sun_elevation_deg": round(math.degrees(sky.sun_elevation), 2)}
```

Parameter ranges and tuning values are in [Sky texture parameters](#sky-texture-parameters). Never crank a physical sky strength to 1 and leave it; it is very bright by default.

## Moods and Night Looks

| `--mood` | Time and key | Atmosphere / fog | Grade and look | Finishing |
|---|---|---|---|---|
| `cyberpunk` | `moonless` + magenta/cyan area rim pair (`ENV_Mood_NeonA/B`) | Fog 150 m, height 10 m, color `(0.85, 0.8, 1.0)`, anisotropy 0.5; city glow 1.0 with glow color `(0.9, 0.2, 0.6)` | `AgX - Punchy`, saturation 1.1, bloom 0.6, white point 6500 K | Wet streets (half the look), emissive neon 10–30, light-linked spill, rain |
| `horror` | `night`, moon elevation 12°, moon color `(0.6, 0.8, 0.85)` | Fog 35 m, height 1.5 m hugging the ground, color `(0.7, 0.78, 0.8)` | `AgX - High Contrast`, saturation 0.55, bloom 0.15, brightness 0.1, white point 7500 K | One motivated flickering source, deep vignettes, fog between camera and subject, desaturated green-cyan cast, threat in silhouette |
| `underwater` | `noon`, sun elevation 70° | Uniform volume 30 m (height 0), color `(0.25, 0.7, 0.75)`, absorption `(0.1, 0.55, 0.6)`, anisotropy 0.85; solid tinted world (no sky texture) | `AgX - Base Contrast`, saturation 0.9, bloom 0.2, brightness 0.4 | Caustics fake or Cycles caustics, floating dust, surface god rays, blurred background |
| `desert` | `afternoon`, sun elevation 45° | Warm haze 3000 m (height 0), color `(1.0, 0.82, 0.6)` | `AgX - Medium High Contrast`, saturation 1.05, bloom 0.1, white point 5800 K | High sun / short shadows, heat shimmer, dust in air, high-albedo sand 0.4–0.6 sRGB |

Finishing recipes per mood:

- **cyberpunk:** wet streets are half the look — `surface_weather.py --wetness 0.7 --puddles 0.5`. Add emissive neon signs (emission strength 10–30) with light-linked spill, and rain for drama.
- **horror:** one motivated source (for example a flickering bulb: keyframe its energy with noise), deep vignettes, fog between camera and subject, a desaturated green-cyan cast; hide the threat in silhouette.
- **underwater:** caustics need either a gobo/projected texture or Cycles caustics (slow). The fast fake is an animated Voronoi caustic pattern (Texture Coordinate `W`/`Object` or Mapping driven by `frame`) added as brightness in the ground shader, or on a gobo plane in front of a spot light. Add floating particles (`precipitation.py --type dust`), god rays from the surface (anisotropy 0.85), and blur the background.
- **desert:** high sun, short shadows, bleached highlights. Add heat shimmer in the compositor (`CompositorNodeDisplace` driven by a small animated noise) and dust particles in the air. Use high-albedo sand (0.4–0.6 sRGB).

### Night that reads as night

1. **Contrast, not darkness:** one hard key (moon, high Sun lamp with angle ≈ 0.5°, crisp shadows) plus pools of warm practicals, with backgrounds falling to silhouette. A uniformly dim blue image reads as underexposed day.
2. **Color split:** cool ambient/moon (`[0.72, 0.82, 1.0]` or 7000–9000 K) against warm practicals (2000–3000 K). The complementary contrast sells it.
3. **Lower saturation:** compositor Hue/Saturation 0.7–0.85. The eye loses color vision at night (Purkinje shift).
4. **Night sky:** night HDRIs often contain light pollution that ruins rural scenes → use the procedural dome (`--city-glow 0` for wilderness). The moon disc is not rendered: put a textured plane far away, or use an HDRI with a moon, if it must be visible.
5. **Practicals first in a moonless scene:** windows, street lamps, and signs carry the image. Add a little fog (`--fog-visibility 200–500`) so lights bloom and cast visible cones.
6. **Camera:** a real night exposure implies a longer shutter (more motion blur), wider aperture (shallower depth of field), and grain. Keep `render.motion_blur_shutter` at 0.5 or above for moving elements.
7. **Workflow:** turn lights on one at a time; a night scene with ten lights often works with three. Use light groups and light linking ([lighting-guide.md](lighting-guide.md)) to balance them without moving them.

### Blue hour and golden hour

- **Blue hour** (sun about 4–6° below the horizon): sky-only lighting, soft and deep blue, no shadows. The best moment is when practicals balance the sky, not overpower it (the balance keeps 50 W lamps visible but not blown out). Turn windows and street lights on, keep a warm/cool split, aim for a long-exposure look (smooth water, light trails).
- **Golden hour / sunset** (sun 0–8°): warm key (`[1, 0.55, 0.16]` measured at 6°), long shadows, blue shadow fill from the sky. Backlight or rim the subject and let the sun flare (`Glare` `Fog Glow` or `Streaks`, threshold 1). Haze adds depth: `--fog-visibility 2000–5000` with `--fog-color 1 0.85 0.7`.

### Generated grade and compositor order

When bloom, saturation, or white point differ from neutral, `scene_mood` builds an `ENV_Grade` compositor node group (in 5.3 registered in `scene.compositor_effects`), sets `scene.render.use_compositing = True`, and returns its name in `grade`. It refuses to replace an existing tree/stack it does not own and reports `kept existing compositor tree`/`stack` instead.

- **Grade order:** Render Layers → Glare (`Type` `"Bloom"` or `"Fog Glow"`, `Threshold` 1 display-white, `Strength`, `Size` 0.6) → Color Balance (`Type` `"White Point"`, `Input Temperature`) → Hue/Saturation (`Saturation`) → optional Lens Distortion (`Dispersion` 0.01–0.03 for a stylized look) → Group Output. Compositor node options are input sockets.
- Look names use the `AgX - …` form (`AgX - Punchy`, `AgX - High Contrast`, `AgX - Base Contrast`, `AgX - Medium High Contrast` in the presets); see [rendering-guide.md](rendering-guide.md) for valid look strings and color-management details.
- A neutral day with `--no-grade` (or no grade options) removes a previously generated `ENV_Grade`, so a prior mood's grade does not leak into a clean scene.

## Light Values

Measured with the Multiple Scattering sky (altitude 100 m, default densities), meter-scale scene, grey card ≈ 0.18 at exposure 0.

### Sun by elevation

Sun color = normalized direct-normal irradiance. "Sun W/m²" is the lamp strength `scene_mood` uses before exposure balancing (sky strength 0.0285). "Sky share" = horizontal sky irradiance ÷ horizontal direct irradiance.

| Elevation | Name | Sun color (RGB) | Sun W/m² | Sky share |
|---|---|---|---|---|
| 60° | `noon` | 1.00 0.86 0.68 | 4.0 | 0.12 |
| 35° | `afternoon` | 1.00 0.83 0.61 | 3.7 | 0.16 |
| 20° | `morning` | 1.00 0.78 0.49 | 3.2 | 0.26 |
| 6° | `golden` | 1.00 0.55 0.16 | 1.4 | 0.98 |
| 1° | sunrise / sunset | 1.00 0.22 0.00 | 0.19 | 17 |
| −4° | `blue_hour` | no direct sun | 0 | sky only, strongly blue |
| < −12° | night | sky ≈ black | 0 | use night dome + moon |

At noon the sky is about 12% of the light; near the horizon it dominates. That is why golden-hour shadows read blue and noon shadows read deep.

### Lamp units and grey card

| Lamp | Irradiance at distance `r` (white Lambert plane, Cycles) |
|---|---|
| Sun, strength `S` | `E = S` W/m² |
| Point / spot, power `P` | `E = P / (4π r²)` |
| Area (small, on axis), power `P` | `E = P / (π r²)` |

A grey card reads 0.18 when `E ≈ π` (≈ 3.14) at exposure 0.

### Color temperature of real sources

| Source | Kelvin |
|---|---|
| Candle / fire | 1800–1900 |
| High-pressure sodium street lamp | 2000–2200 |
| Tungsten bulb | 2700 |
| Warm LED / halogen | 3000 |
| Neutral LED street lamp / fluorescent | 4000–4500 |
| Moonlight (physical) | ≈ 4100 (render it cooler: Purkinje shift) |
| Noon sun | 5500–5800 |
| Overcast sky | 6500–7500 |
| Blue-hour sky | 9000–12000 |

Set lamp temperature with `light.use_temperature = True; light.temperature = 2700`; `light.color` still multiplies the temperature color.

### Practical wattages (exposure 0, `scene_mood` balance)

| Source | Blender light |
|---|---|
| Table lamp / 60 W bulb | Point 30–60 W, radius 0.05 m |
| Street lamp | Spot 200–600 W, 2000–4000 K, spot size 100–140° |
| Window glow (interior lit) | Area light in the window, or emission 2–10 |
| Neon tube | Emission strength 5–30 on the tube mesh + a weak area light for spill |
| Car headlight | Spot 300–800 W, blend 0.3, 5000 K |

With `--use-exposure`, multiply these by the returned `practical_scale`.

```python
import bpy
import math

ld = bpy.data.lights.new("Practical_Street", "SPOT")
ld.energy = 400.0
ld.use_temperature = True
ld.temperature = 2700.0
ld.color = (1.0, 1.0, 1.0)
ld.spot_size = math.radians(120.0)
ld.spot_blend = 0.3
ob = bpy.data.objects.new("Practical_Street", ld)
bpy.context.scene.collection.objects.link(ob)
result = {"light": ob.name, "kelvin": ld.temperature, "power_w": ld.energy}
```

### Sky texture parameters

- `altitude` (m): higher = darker, bluer sky with less haze. `air_density` scales Rayleigh scattering (blue). `aerosol_density` scales Mie scattering (haze, whiter sky, bigger glow around the sun). `ozone_density` deepens twilight blue.
- Hazy or polluted day: `aerosol_density` 2–5. Crisp mountain air: `altitude` 2000+, `aerosol_density` 0.3.
- Both scattering models are very bright by default (physical units): keep them balanced with a Sun lamp or exposure; never crank strength to 1 and leave it.

## Fog and Volumetrics

### Density from visibility

Meteorological visibility `V` (m) is where contrast drops to 2%; extinction `σ = 3.912 / V` (1/m). For a Principled Volume with white `Color`, set `Density ≈ σ`:

| V (m) | σ (Density) | Look |
|---|---|---|
| 10000 | 0.0004 | Clear air, distant mountains fade |
| 2000 | 0.002 | Haze |
| 500 | 0.008 | Mist |
| 150 | 0.026 | Fog |
| 40 | 0.098 | Dense fog |
| 15 | 0.26 | Can't see across the street |

**Height fog:** `density(z) = σ · exp(−(z − ground) / H)`, with `H = 1–3 m` for ground fog or `5–20 m` for valley/city fog. `scene_mood.py --fog-height H` builds the falloff with Geometry Position → Math nodes.

### Phase function (forward scattering = glow around lights and god rays)

- Principled Volume `Anisotropy`: 0.5–0.7 for fog and haze, 0.85 for water; 0 is isotropic and looks flat.
- Volume Scatter in Blender 5.3 has `phase`: `HENYEY_GREENSTEIN`, `FOURNIER_FORAND`, `DRAINE`, `RAYLEIGH`, `MIE`. `MIE` + `Diameter` (µm; fog droplets ≈ 10–20) is the most physical fog choice in Cycles; `RAYLEIGH` suits clear-air blue scattering. Principled Volume `Anisotropy` is the safe choice when the file must render in both engines.

### Cycles

- Null scattering is the default (unbiased, handles mixed dense/thin volumes, no step size). `cycles.volume_biased = True` restores ray marching (`cycles.volume_step_rate`, `cycles.volume_max_steps`), sometimes faster for simple homogeneous fog.
- `cycles.volume_bounces`: 0 = single scattering (fast, darker); 1–2 for dense, bright fog.
- Noise: volumes converge slowly. Use 256+ samples with adaptive sampling and the OIDN denoiser, and render a **separate fog pass**: put the fog box in its own view layer, set other objects to holdout, and composite. Fog denoises much better alone.
- `cycles.use_volume_guiding` (path guiding, CPU) helps dense lit fog.

### EEVEE

- Froxel grid: `eevee.volumetric_tile_size` `"2"`/`"4"`/`"8"`, `eevee.volumetric_samples` 64–128, and `eevee.volumetric_start` / `volumetric_end`: the range must enclose the fog, and a tight range gives more precision.
- `eevee.use_volumetric_shadows` (+ `volumetric_shadow_samples`) is required for god rays.
- `eevee.volumetric_ray_depth` raises how many overlapping volume surfaces can stack before artifacts.
- World volumes are infinite in EEVEE; use a box for local fog. Thin slabs and very dense fog bands are unreliable — use cards or Cycles for those.

### `scene_mood` fog box

When `fog_visibility` is set, `scene_mood` builds `ENV_Mood_Fog` (a padded world box around scene bounds + camera, pad = max(25% of diagonal, 2 m)) with Principled Volume density `σ = 3.912 / V`, `--fog-color`, `--fog-anisotropy`, optional absorption (moods), and optional `--fog-height H` falloff `exp(−(z − lo_z)/H)` from the scene-bounds minimum Z. It also mixes the world's camera-visible far background toward the fog color by `1 − exp(−σ × fog_far)` (`fog_far = max(4 × scene extent, 200 m)`), sets EEVEE `use_volumetric_shadows = True`, tile `"4"`, samples ≥ 96, `volumetric_end` ≥ fog-box size, and `cycles.volume_bounces` ≥ 1. It warns when EEVEE is used with `--fog-visibility < 15`.

Report key: `fog: {object, density, visibility_m, height_m}` (`height_m: null` for uniform fog).

```python
import bpy

def principled_volume_material(name, visibility_m, color=(1.0, 1.0, 1.0), anisotropy=0.6):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = mat.node_tree
    vol = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeVolumePrincipled"), None)
    if vol is None:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        vol = nt.nodes.new("ShaderNodeVolumePrincipled")
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])
    vol.inputs["Color"].default_value = (*color, 1.0)
    vol.inputs["Density"].default_value = 3.912 / visibility_m
    vol.inputs["Anisotropy"].default_value = anisotropy
    return mat

result = {"material": principled_volume_material("Fog_250m", 250.0).name, "sigma": round(3.912 / 250.0, 5)}
```

### God rays checklist

1. Strong directional key (Sun or bright area/spot) aimed toward the camera side.
2. An occluder with gaps: window frame, trees, slatted blinds, roofline.
3. Fog `σ` 0.01–0.05 with anisotropy 0.6–0.8.
4. Camera looking toward the light.

Cycles gives crisp shafts. In EEVEE enable volumetric shadows and use tile size `"2"`. For hard-to-see shafts, verify with a larger `Visibility` (thinner fog) before raising lamp energy.

### Cheap alternatives

- **Mist pass:** `view_layer.use_pass_mist = True`, configure `world.mist_settings` (`start`, `depth`, `falloff`), and mix the fog color in the compositor using the mist pass as the factor. No volume cost, but no light shafts.
- **Fog cards:** camera-facing planes with a soft alpha-noise emission/transparent material for background layers. They intersect geometry visibly, so keep them clear of objects.

## Precipitation

### Types and visible densities

`precipitation.py` builds a deterministic, headless-safe looping Geometry Nodes system (no simulation cache; any frame renders on its own). Particles live in a world-fixed box covering what the camera sees (sampled over the frame range), fall at real speeds along the wind, stop on `--ground` objects, and rain spawns splash crowns at impact.

| `--type` | Fall speed | Particle size | Sway | Gravity sign | Target life | Visible density /m³: light / moderate / heavy / storm |
|---|---|---|---|---|---|---|
| `rain` | 7.0 m/s (× 1.25 for heavy/storm) | 1.2 mm (streak cone radius) | 0 | −1 | 1.0 s | 5 / 15 / 40 / 80 |
| `snow` | 1.0 m/s | 6 mm | 0.25 | −1 | 4.0 s | 10 / 30 / 80 / 160 |
| `dust` | 0.15 m/s | 0.8 mm | 0.6 | −1 | 6.0 s | 10 / 30 / 80 / 150 |
| `ash` | 0.6 m/s | 4 mm | 0.4 | −1 | 4.0 s | 5 / 15 / 40 / 80 |
| `embers` | 1.5 m/s | 4 mm | 0.5 | +1 | 3.0 s | 1 / 3 / 8 / 15 |

- `--intensity light|moderate|heavy|storm` selects the density column (default `moderate`); `--density` overrides with an explicit visible particles/m³ value. Visible density is far lower than physical drop density.
- `--ground Obj1 Obj2 ...` links ground objects into the generated `<Name>_Ground` collection used for raycast collision; the box floor is the lowest ground top. Without `--ground`, particles stop at the box floor and no splashes occur.
- `--distance` (default 18 m) sets the camera-frustum depth covered by the box; box top is clamped to `lo_z + 6` … `lo_z + 15` m (where `lo_z` is the lowest ground top, or 0 without `--ground`) because rain above ≈ 15 m reads as haze. Without a camera the box is `distance × distance × 10 m` around the origin.
- `--loop-frames` defaults to the scene frame range length (`frame_end − frame_start + 1`). Effective fps is `render.fps / render.fps_base`. Run `precipitation` for a 96-frame shot with `--loop-frames 96` and save the output for the next step.

### Loop mechanics and streak math

- Each particle lives `Lives = clamp(round(loop / fps / target_life), 1, 64)` times per loop; frame `Start Frame` and `Start Frame + Loop Frames` are identical, so the layer loops seamlessly.
- Particle count = box volume × visible density (the preset column unless `--density` overrides); if it exceeds `--max-count` (default 400,000) it is capped and the report carries a `warning`.
- Rain streak length = effective speed × shutter, where the script's 180° shutter is `0.5 / fps`; minimum 0.02 m. At 24 fps, 7 m/s × 1/48 s ≈ 15 cm. Streak length is stored in the `Streak Length` modifier input.
- Rain drops are thin 3-sided cones aligned to travel direction; snow/dust/embers are icospheres; ash is flat 2×2 grids. All particles fade in/out over the first/last 10% of a life (no popping) and stay outside `Near Clear` (1.5 m) of the camera so drops do not render as huge blobs.
- Viewport shows only `Viewport Fraction` (0.1) of `Count`; renders and dependency-graph evaluation use the full count. Judge the full result in rendered frames.

### Modifier inputs (editable on `ENV_Weather_<Type>`)

`Count`, `Size` (box dimensions), `Speed`, `Wind` (vector, horizontal X/Y), `Gravity Sign` (−1 fall, +1 rise), `Lives`, `Loop Frames`, `Start Frame`, `FPS`, `Particle Size`, `Streak Length`, `Sway`, `Seed`, `Ground` (collection), `Splash` (bool), `Splash Time` (0.08 s), `Material`, `Camera`, `Near Clear` (1.5 m), `Viewport Fraction` (0.1).

### Materials and rain splashes

| Type | Material `ENV_Weather_M_<Type>` settings |
|---|---|
| `rain` | Principled: Base Color `(0.8, 0.85, 0.9)`, Roughness 0.05, IOR 1.33, Transmission Weight 0.8, Alpha 0.35 |
| `snow` | Base Color `(0.9, 0.92, 0.95)`, Roughness 0.6, Subsurface Weight 0.3 |
| `dust` | Base Color `(0.55, 0.47, 0.38)`, Roughness 1.0, Alpha 0.6 |
| `ash` | Base Color `(0.08, 0.08, 0.08)`, Roughness 1.0 |
| `embers` | Base Color `(0.05, 0.02, 0.0)`, Emission Color `(1.0, 0.32, 0.04)`, Emission Strength 25 |

- **Rain splashes** are included for `rain` when `Splash` is enabled (`--no-splash` disables): a small crown cone (radii 0.03 → 0.006 m, depth 0.02 m) grows at the raycast hit point for `Splash Time` (0.08 s) along the hit normal. Use `--no-splash` where ground contact is out of frame.
- **Report keys:** `ok`, `type`, `object`, `count`, `box_m`, `speed_ms`, `life_s`, `loop_frames`, `ground`; for rain also `streak_m` and a backlight `note`; `warning` when capped.
- **Rain lighting:** rain is lit by what is behind it. Rim and backlight it with street lamps, headlights, or a bright sky; against a bright sky it reads dark, against a dark background it reads bright. Start at `moderate` and adjust `--distance` before raising `--density`. Wind tilts rain: 2–5 m/s for a slant, 10+ for a storm; gusts can keyframe the modifier's `Wind` input.
- **Ground contact:** give the tool the surfaces that should interrupt precipitation (it links them into its own ground collection). Inspect roof edges, sheltered areas, and splash placement.
- **Existing names:** generated names are `ENV_Weather_Rain`, `ENV_Weather_Snow`, `ENV_Weather_Dust`, `ENV_Weather_Ash`, `ENV_Weather_Embers`, with collection `ENV_Weather` and material `ENV_Weather_M_<Type>`. A non-owned datablock with one of these names raises `is not a generated weather asset. Rename it before creating precipitation`.

### Chains for a rainy street and a snow pass

```powershell
python ../scripts/run_in_blender.py --blend street.blend --tool scene_mood -- --time night --moon-elevation 30 --fog-visibility 250 --no-grade --save night.blend
python ../scripts/run_in_blender.py --blend night.blend --tool precipitation -- --type rain --intensity heavy --ground Street Roofs --wind 2 0 --loop-frames 96 --seed 13 --save rain.blend
python ../scripts/run_in_blender.py --blend rain.blend --tool surface_weather -- --objects Street Walls --wetness 0.7 --puddles 0.4 --ripples 0.7 --streaks 0.5 --save wet.blend
python ../scripts/run_in_blender.py --blend wet.blend --tool lightning -- --frames 24 72 --strokes 3 --no-sky --save storm.blend
```

```powershell
python ../scripts/run_in_blender.py --blend morning.blend --tool precipitation -- --type snow --intensity moderate --ground Terrain Roofs --seed 27 --save snowfall.blend
python ../scripts/run_in_blender.py --blend snowfall.blend --tool surface_weather -- --objects Terrain Roofs --snow 0.8 --snow-depth 0.06 --vertex-mask --save winter.blend
```

- Rain needs side or back light against a darker background. If the cap warning appears, reduce `--distance` or `--density`; check `box_m`, `count`, and `streak_m`. Watch streak length at delivery resolution and avoid adding a second long motion smear.
- Omit lightning for a seamless loop unless its timing is matched across the cut: a flash straddling the loop boundary breaks the loop.
- For snow, dust, ash, or embers, start at `moderate` (snow) or lighter intensities; `dust` and `ash` are suspended particles and `embers` rise (`Gravity Sign = +1`).

## Surface Weather

`surface_weather.py` inserts one `ENV_Weather` shader group node in front of **every Principled BSDF** on the target objects' materials; it wraps `Base Color`, `Roughness`, `Normal`, `Coat Weight`, `Coat Roughness`, and `Coat Normal`. Original links and values are recorded on each material as JSON in the `env_weather` custom property, so `--remove` restores them exactly. Masks are world-space, so puddles and snow line up across objects; works in Cycles and EEVEE. Shared mesh/material data used by unselected objects is separated (copied) before wrapping.

| Parameter | Default | Shader effect |
|---|---|---|
| `wetness` | 0.0 | Porous darkening (`1 − 0.55 × porosity × wet`), roughness × `(1 − 0.6 × wet)`, water film coat (`0.6 × wetness` coat weight, coat roughness ≈ 0.12) |
| `puddles` | 0.0 | Domain-warped noise puddle mask on up-facing, world-XY flat areas; wetness = `Wetness + Puddle` clamped; coat roughness 0.02 (mirror); base normal replaced by geometric normal inside puddles (cracks filled); ripples only appear inside puddles |
| `ripples` | 0.0 | Expanding rings, one per 2D Voronoi cell (scale 6 ≈ 17 cm cells; cell-random phase; time from a `frame / fps` driver), bump strength 0.6 / distance 0.002 m; multiplied by puddle mask |
| `streaks` | 0.0 | Vertically stretched noise on walls (`side = 1 − n.z²`), Mapping scale `(14, 14, 0.7)`; adds to coat weight |
| `snow` | 0.0 | Up-facing noisy snow cover: overrides Base Color to `(0.88, 0.9, 0.94)`, roughness 0.6, adds noise bump, removes coat where covered; coverage threshold `1 − 0.8 × snow` |
| `porosity` | 0.6 | 0.6 default porous darkening; use 0 for metal, glass, plastic, car paint (non-porous materials gain only a water film) |
| `scale` | 3.0 | World-space feature scale (meters) for puddle noise and the snow-cover geometry/vertex mask; must be > 0 |

- **Snow geometry (`--snow-depth > 0`):** adds Geometry Nodes modifier `ENV_SnowCover` to each object. It selects up-facing faces (normal Z > `1 − 0.8 × coverage`, coverage = `snow or 0.7`), subdivides to level 2, extrudes by `(noise × 0.8 + 0.6) × depth` (never zero, so no z-fighting), sets smooth shading, and assigns material `ENV_M_Snow` (Base Color `(0.88, 0.9, 0.94)`, Roughness 0.6, Subsurface Weight 0.6, Subsurface Radius `(0.6, 0.8, 1.0)`, Subsurface Scale 0.03). Pass `--snow` together with `--snow-depth`; without `--snow` the shell still builds at 0.7 coverage while the shader shows no snow. Thin dustings stay shader-only; real thickness matters on roofs, ledges, and ground.
- **Vertex mask (`--vertex-mask`):** writes a FLOAT_COLOR point attribute `ENV_Weather` per object: **R** puddles, **G** snow, **B** wall exposure (`1 − n.z²`), **A** 1. It uses the same world-space noise thresholds as the shader (puddle threshold `0.62 − 0.24 × puddles`, up-facing factor 0.9–0.97; snow threshold `1 − 0.8 × snow` with a 0.15 normal-Z window). It sets the attribute active (`active_color_name = "ENV_Weather"`) so exporters write it. `--remove` deletes the attribute and restores the previously active color attribute.
- **Return keys:** `ok`, `materials` (sorted), `objects`, `params` (non-zero params only), optional `snow_geometry: {modifier, depth_m}`, optional `vertex_mask: [name]` (first object's attribute name), `warning` when some objects have no material (skipped), `note` when ripples are set without puddles. With `--remove`: `ok`, `removed` (sorted materials), `objects`.
- **Validation:** `scale <= 0` or `snow_depth < 0` raises. An unowned `ENV_SnowCover` modifier raises `ENV_SnowCover is already in use`; an unowned existing `ENV_Weather` attribute raises (preserve it under another name). `check_layer_links` raises if a recorded Principled/group was rewired or edited after wrapping — remove newer layers first.
- **Removal order:** remove stacked effects in reverse order with `--remove` on the same objects. `--remove` also deletes `ENV_SnowCover` and the `ENV_Weather` vertex attribute and restores the prior active color.
- **Look checks:** check roughness, coat, puddle reflections, and wall streaks under a practical light. Ensure the intended Principled shader is actually on the output path (non-Principled shaders are not wrapped). Ripples require `--puddles > 0`. Check snow shell thin edges, intersections, drainage, and triangle cost with [asset-qa-guide.md](asset-qa-guide.md) and [export-optimization-guide.md](export-optimization-guide.md).

## Lightning

`lightning.py` keys multi-stroke storm flashes: a cloud-lit Sun flash, an optional branching emissive bolt, and an optional sky flash on the world background. Everything is `ENV_Storm_*` in the `ENV_Weather` collection; re-running replaces it.

| Option | Default | Effect |
|---|---|---|
| `flashes` | 2 | Number of flash events when `--frames` is not given; auto-placed starting at `frame_start + 4` inside the frame range with seed jitter |
| `frames` | None | Explicit flash start frames (list of ints); overrides `flashes` placement |
| `strokes` | 3 | Return strokes per event; first stroke peaks at 1.0, later strokes 0.5–0.9 |
| `at` | None | Explicit strike ground position `X Y` (Z = 0) |
| `distance` | 300 m | Strike distance behind the subject along camera forward |
| `height` | 450 m | Cloud-top height for the bolt origin |
| `strength` | 1.0 | Multiplies flash light base, bolt emission (400), and sky flash increment (3×) |
| `bolt` | True | `--no-bolt` omits the bolt mesh for off-screen illumination |
| `sky` | True | `--no-sky` leaves the world/animation untouched |
| `seed` | 0 | Bolt branch/start jitter |

- **Envelope:** each stroke peaks on its frame, drops to 20% the next frame, 5% two frames later, then off; the envelope also keys zero on `start − 1` and after the final stroke. Stroke gap = `max(2, round(0.05 × fps))` frames plus 0..gap random jitter (≈ 50 ms at 24 fps). Keyframes are inserted with `LINEAR` interpolation (the user's keyframe preference is restored).
- **Flash light:** Sun lamp `ENV_Storm_Flash`, color `(0.78, 0.84, 1.0)`, angular angle 12°, energy = `base × envelope`. When an owned `scene_mood` SUN-type key lamp exists (the daytime Sun or the night Moon lamp both qualify), `base = max(key_energy × 2.5, 1.0) × strength`; with no key lamp, `base = 2.0 × strength`. A low-energy Sun still counts as a key (for example under heavy overcast), so the `1.0` floor applies whenever that lamp exists. It aims from the strike direction toward `strike + height × 0.6`. Establish the `scene_mood` key before running lightning so the flash is scaled relative to it.
- **Bolt:** curve object `ENV_Storm_Bolt` + emission material `ENV_Storm_Bolt` (color `(0.8, 0.86, 1.0)`), emission strength keyed `400 × envelope × strength`. Geometry: main channel from cloud top (strike ± 20% height in XY, + height) to the strike using midpoint displacement (depth 7, jag 0.12), 4 downward branches, bevel radius `height × 0.0012` tapering 60% toward the ground, `visible_shadow = False`.
- **Sky flash:** if `sky` is enabled and the world's Background node `Strength` input is not linked, it keys `Strength = s0 × (1 + 3 × envelope × strength)` and restores `s0` after. If `Strength` is linked, the sky flash is skipped. Keep `--no-sky` when an existing world or its animation must remain untouched.
- **Strike placement:** `--at X Y` uses that ground point; otherwise in view behind the subject: `camera_forward × distance + camera_right × distance × 0.25`, Z = 0; with no camera, `(0, distance, 0)`.
- **Return keys:** `ok`, `flash_frames`, `keys`, `light`, `peak_strength`, `strike`, plus `bolt` and `sky_flash` when created.
- **Review:** inspect the frame before the hit, the peak, and the decay. Use 1–3 flashes per shot; constant flashing reads as a strobe, not a storm. Real strikes are 3–4 return strokes 40–60 ms apart, 0.2–0.5 s total, with cloud-to-ground bolts starting 1–3 km up; default `height` 450 m and `distance` 300 m are a storm-scale starting point for typical scenes.

## Verification and Loop Checks

- **Sky/lighting:** render the delivery camera and inspect shadow direction, horizon seams, star visibility, color clipping, and the brightest practical. Report the chosen preset, heading, key strength, actual view exposure, fog values, and any warnings returned (`moonless`, `no scene camera`, EEVEE dense-fog).
- **Precipitation loop:** compare frame `Start Frame` with `Start Frame + Loop Frames` (identical state expected), then inspect the last delivered frame to catch a duplicated endpoint. Check evaluated instances through the dependency graph; viewport and background evaluation can show a reduced count (`Viewport Fraction`). Judge the full result in rendered frames.
- **Loop timing:** `Loop Frames`, `Start Frame`, and `FPS` are baked into the modifier inputs at run time; if you change the frame range or fps afterward, re-run `precipitation` or edit those inputs. Re-run when the camera moves outside the built box.
- **Surfaces:** render under a practical light; check puddle edges and wet halos, snow shell intersections, and triangle cost (snow shell subdivides covered faces twice). Remove weather in reverse order with `--remove`.
- **Storm:** verify the frame before the hit, the peak, and the decay; run without `--no-sky` only when keying the world is acceptable.
- **Save chain files:** keep each stage (`night.blend`, `rain.blend`, `wet.blend`, `storm.blend`) so earlier states remain available for comparison.

## Real-Time Engine Handoff

In engines, weather is a runtime system (particles, post-processing, material parameters). Blender's job is to deliver **meshes and masks** that engine shaders read. **Never export rain or snow instances as geometry.**

| Asset | How to deliver from Blender |
|---|---|
| Wetness / puddle / snow mask per vertex | `surface_weather.py --vertex-mask` → color attribute `ENV_Weather` (R puddles, G snow, B wall exposure). Make it active: `mesh.color_attributes.active_color_name = "ENV_Weather"` |
| Mask textures | Bake the wet material with `bake_maps.py` ([texture-baking-guide.md](texture-baking-guide.md)) — self-bake Base Color/Roughness — or bake the mask into one channel of a packed texture |
| Snow cover mesh | Apply `ENV_SnowCover` (or export it as a separate LOD-able mesh), then [asset-qa-guide.md](asset-qa-guide.md) + [export-optimization-guide.md](export-optimization-guide.md) |
| Puddle decals | Planes with a water material slightly above the ground (≥ 2 mm; never coplanar — z-fighting) |
| Rain splash / ripple flipbooks | Render a top-down ripple with `surface_weather` on a plane (orthographic camera), then pack frames into an atlas |

**Exporter flags (Blender 5.3+):** glTF `export_vertex_color="ACTIVE"` (or `"NAME"` + `export_vertex_color_name="ENV_Weather"`); FBX `colors_type="LINEAR"` for masks (sRGB would gamma-shift values) with `prioritize_active_color=True`. See [export-optimization-guide.md](export-optimization-guide.md) for full export recipes.

Check vertex-color interpolation on coarse surfaces: large faces smear puddle/snow masks between vertices, so subdivide or bake a mask texture where edges must stay sharp. Recreate precipitation in the destination engine.

**Engine side (what reads the masks):**

- **Unreal:** a wetness material function (darken albedo, lower roughness, flatten puddle normal) driven by a Material Parameter Collection `Wetness` × vertex color R. Rain = Niagara GPU sprites with depth-buffer collision plus ripple decals.
- **Unity (URP/HDRP):** a Shader Graph wet layer using vertex color, or HDRP decals for puddles. Rain = VFX Graph (GPU) with depth collision. Snow = a vertex color G blend to a snow layer.
- **Godot 4:** a `ShaderMaterial` reading `COLOR`, with `GPUParticles3D` plus a particle collision heightfield.
- **Roblox:** no custom shaders. Use `MaterialVariant` / `SurfaceAppearance` swaps for wet and snowy versions, `ParticleEmitter` (`Speed`, `Acceleration`, `Drag`) for rain and snow, and `Atmosphere` (`Density`, `Haze`, `Glare`) for fog. Keep particle `Rate` low on mobile.

**Budgets:**

- Rain on mobile: around a few hundred camera-attached sprites. PC/console: thousands of GPU particles. Never use per-drop geometry.
- Masks: vertex colors cost nothing extra if the mesh already has colors. A mask texture can share an existing packed channel (for example the alpha of ORM).
- Fog: use engine height fog (Unreal Exponential Height Fog, Unity Fog, Roblox Atmosphere). Match its density to `scene_mood` visibility: extinction ≈ `3.912 / visibility (m)`.

## Weather Value Library

### Rain (Gunn & Kinzer terminal velocities, AMS rain classes)

| Quantity | Value |
|---|---|
| Terminal velocity by drop diameter | 0.5 mm ≈ 2 m/s · 1 mm ≈ 4 m/s · 2 mm ≈ 6.5 m/s · 5 mm ≈ 9 m/s |
| Rain rate classes | light < 2.5 mm/h · moderate 2.5–7.6 mm/h · heavy > 7.6 mm/h |
| On-camera streak | speed × exposure time: 7 m/s × 1/48 s ≈ 15 cm at 24 fps with 180° shutter |
| Splash | crown 2–4 cm, lives ≈ 50–100 ms; secondary droplets bounce 5–10 cm |
| Water | IOR 1.33; roughness 0–0.05 still, 0.05–0.15 rippled |

- Visible density is far lower than physical density (thousands of tiny drops per m³). `precipitation.py` uses 5–80 visible streaks per m³; storms read better with fog and wind than with more particles.
- Wind tilts rain: 2–5 m/s for a slant, 10+ m/s for a storm. Gusts: keyframe the modifier's `Wind` input.
- Rain is lit by what is behind it. Rim and backlight it (street lamps, headlights, a bright sky). Against a bright sky it reads dark; against a dark background it reads bright.

### Wet surfaces (after Lagarde, "Water drop" series)

- Porous materials (asphalt, concrete, brick, wood, fabric) darken by 20–50% as water fills pores. Non-porous ones (metal, glass, plastic, car paint) do not darken; they only gain a water film (`--porosity 0`).
- Wet roughness drops sharply. Puddles are mirrors (water film roughness ≈ 0.02) and hide underlying normal detail — `surface_weather.py` flattens the base normal under puddles.
- Puddles collect in low, flat areas: up-facing faces and cavities. To place them manually, paint a vertex color or mask and feed it to the group's `Puddles` input.
- Drying edges: a thin darker rim around puddles (the wet halo) sells the effect. Widen the mask edge if needed.

### Snow

| Quantity | Value |
|---|---|
| Fall speed | Flakes 0.5–1.5 m/s, graupel 1–3 m/s |
| Flake size | 2–10 mm (big wet flakes up to 2–5 cm in calm air) |
| Albedo | Fresh 0.8–0.9 · old/settled 0.6–0.8 · melting/dirty 0.4–0.6 |
| Look | Strong subsurface (blue-shifted radius), roughness 0.5–0.7, sparkle = tiny glossy flakes |

- Snow settles on up-facing surfaces, thins at edges, and is absent under overhangs. The shader handles facing; occlusion needs a painted mask or a raycast/AO bake.
- Real thickness (`--snow-depth`) matters on roofs, ledges, and the ground; thin dustings stay shader-only.

### Dust, ash, embers

- **Dust:** tiny (0.5–1 mm), slow, floating (sway). Visible only in beams of light, so pair it with fog and god rays.
- **Ash:** flat flakes, slow tumbling fall, dark grey; post-fire or volcanic mood.
- **Embers:** emissive orange (strength 10–50), rising and swaying, short-lived. Pair with bloom (`scene_mood` grade) and a warm point light near the fire.

### Lightning

- A flash is 3–4 return strokes ≈ 40–60 ms apart, 0.2–0.5 s total; the bolt channel shows a bright core with glow.
- Cloud-to-ground bolts start at the cloud base (1–3 km up). Branches fork downward.
- The flash lights the scene from the strike direction with cool white light (≈ 8000 K), stronger than the moon.
- Use 1–3 flashes per shot. Constant flashing reads as a strobe, not a storm.

## Common Pitfalls

- **Night renders as underexposed blue day** — a uniformly dim blue image lacks contrast → use one hard key (moon or ≈ 0.5° Sun angle) plus warm practical pools against cool ambient (2000–3000 K vs 7000–9000 K) and lower saturation to 0.7–0.85.
- **Rural night sky looks washed out or wrong** — night HDRIs often carry light pollution → use the procedural night dome with `--city-glow 0`; the moon disc is not rendered, so add a distant textured plane or an HDRI with a moon if it must show.
- **Sun or moon shadows point the wrong way** — heading 0 = +Y, 90 = +X; default is camera yaw + 135°; the moon adds +40° azimuth → set `--heading` explicitly, render, and inspect shadow direction; check `heading` in the report.
- **Double highlights or missing shadows in daytime** — the sky disc and an extra user Sun both light the scene → `scene_mood` sets `sun_disc=False` and adds its own Sun; inspect existing lamps and disable competing keys in the working copy; rebuilding replaces its own lights and fog.
- **Brightness jumps or practicals look wrong after `--use-exposure`** — default run keeps view exposure at 0 and scales the generated rig, while `--use-exposure` moves the EV onto the view → multiply your practical powers by the returned `practical_scale` and record the actual view exposure.
- **`--keep-view` still changes exposure** — it preserves only the view transform and look → view exposure is still written to the run's EV (or 0); account for that or check `keep_view` behavior in the report.
- **No grade appears or `scene_mood` reports `kept existing compositor tree/stack`** — an existing compositor stack/tree it does not own blocks replacement; neutral days do not create a grade and remove only the owned `ENV_Grade` → clear or retain the existing compositor deliberately, or run `--no-grade` and grade with [compositing-guide.md](compositing-guide.md).
- **Fog looks flat grey or no light shafts appear** — wrong density or isotropic scattering, or no occluder/key toward camera → use `σ = 3.912 / V`, anisotropy 0.5–0.7 (0.85 water), fog `σ` 0.01–0.05 for god rays with a gap occluder and camera facing the light; EEVEE needs `use_volumetric_shadows = True` and tile size `"2"`.
- **EEVEE shows banded or blocky dense fog** — froxel tile size `"4"` from `scene_mood` is too coarse below 15 m visibility (script warns) and thin/dense slabs break → switch to tile size `"2"` or Cycles; use fog cards or Cycles for thin slabs and very dense fog bands; remember world volumes are infinite in EEVEE, so use a box for local fog.
- **Distant fog or geometry vanishes / fog box cut** — EEVEE `volumetric_start`/`volumetric_end` does not enclose the fog, or camera `clip_end` (default 1000 m) is too small → set a tight range that encloses the fog and raise camera `clip_end` for wide terrain; `scene_mood` sizes `volumetric_end` from the fog box.
- **Cycles volumetric fog is noisy or slow** — volumes converge slowly and dense/thin mixes are expensive → 256+ samples with adaptive sampling + OIDN, render a separate fog pass (own view layer, others holdout), try `cycles.volume_biased = True` for simple homogeneous fog, set `volume_bounces` 0 for single scattering or 1–2 for bright dense fog, and enable `use_volume_guiding` for dense lit fog.
- **Sky looks blown out when raising strength** — physical sky models are bright by default → keep sky strength balanced with the Sun lamp/exposure and tune haze with `aerosol_density` (2–5 hazy, 0.3 crisp) and `altitude` (2000+ crisp mountain) instead.
- **Rain is invisible or reads wrong against the sky** — rain is lit by what is behind it, and defaults start unlit → add backlight/rim light against a darkness background; against a bright sky rain reads dark. Start `moderate` and tune `--distance` before `--density`.
- **Precipitation count is capped or frame rate drops** — count = camera box volume × visible density, capped at 400,000 with a `warning` → reduce `--distance` (default 18 m) or `--density`; the box top is clamped at `lo_z + 15` m, so extra distance cannot raise the rain column above that cap.
- **Rain passes through roofs, or splashes appear where they should not** — no ground objects were supplied, or sheltered/off-screen surfaces are included → pass `--ground` objects that should interrupt precipitation (linked into `<Name>_Ground`) and inspect roof edges and sheltered areas; use `--no-splash` where contact is out of frame.
- **Rain streak length changes with frame rate or looks smeared** — streak = effective speed × `0.5 / fps` (180° shutter), heavy/storm rain is 1.25× faster, and a second long motion blur smear compounds it → judge `streak_m` at delivery resolution and avoid double motion smear.
- **Loop seams pop or the last frame duplicates the first** — lightning or another layer straddles the loop boundary, or the frame range/fps changed after creation → keep lightning out of seamless loops unless timing matches across the cut; compare `Start Frame` and `Start Frame + Loop Frames`; re-run if `Loop Frames`/`FPS`/`Start Frame` no longer match the scene.
- **Precipitation looks sparse in viewport, dense in render** — viewport draws only `Viewport Fraction` (0.1) of `Count` → judge full results in rendered frames and evaluated dependency graph; keep `Near Clear` (1.5 m) so particles near the lens do not become huge blobs.
- **`precipitation` refuses a name or replaces an existing object** — names `ENV_Weather_<Type>` are reserved for owned generated assets → rename any user asset using that name; re-running replaces the owned layer, and a camera/range change needs a re-run.
- **`surface_weather` reports `no material (skipped)` or has no visible effect** — only materials with a Principled BSDF on the output path get wrapped, and objects with no material are skipped → assign a Principled-based material and verify the shader group sits before the Principled node.
- **Ripples do not show** — ripples multiply the puddle mask → set `--puddles > 0` (the report returns a `note` when ripples are set without puddles) and ensure up-facing surfaces exist; ripple time is a `frame / fps` driver fixed at run time.
- **Snow looks flat, or z-fighting appears on snow shells** — shader `snow` is surface-only, and geometry needs `--snow-depth`; shells extrude at least 0.6 × depth so they avoid coplanar z-fighting → add `--snow-depth` for roofs/ledges/ground, and pass `--snow` with it (otherwise coverage defaults to 0.7 while the shader has no snow).
- **Snow shell explodes triangle counts or intersects thin trim** — `ENV_SnowCover` selects up-facing faces, subdivides level 2, and extrudes on all covered faces, and an unowned modifier with that name raises `is already in use` → inspect thin edges/intersections and measure cost (QA/LOD), remove existing `ENV_SnowCover` or rename, and use shader-only snow for thin dustings.
- **Wet look darkens metal/glass or looks uniform** — `--porosity` defaults to 0.6 and darkens porous albedo up to 45% at full wetness → use `--porosity 0` for non-porous materials; rely on coat/roughness/puddles for their water film; check puddle normals and roughness under a practical light.
- **`surface_weather --remove` raises "was rewired" / "is not a recorded layer"** — links or nodes were edited after wrapping, or another layer was applied on top → remove stacked effects in reverse order with `--remove` on the same objects before editing the material; unowned `ENV_Weather` attributes or `ENV_SnowCover` modifiers also block clean application.
- **Exported `ENV_Weather` mask is missing or gamma-shifted** — the color attribute is not active, or FBX exported it through an sRGB path → `--vertex-mask` activates `ENV_Weather`, re-check `mesh.color_attributes.active_color_name`; use glTF `export_vertex_color="ACTIVE"` (or `"NAME"` + `export_vertex_color_name="ENV_Weather"`) and FBX `colors_type="LINEAR"` + `prioritize_active_color=True`.
- **Exported rain/snow geometry bloats the engine asset** — precipitation is runtime particle work → never export the particle objects as geometry; export masks, vertex colors, snow shells, or flipbook atlases and recreate particles in the engine.
- **Lightning breaks an existing world animation or sky flash is missing** — `lightning` keys Background `Strength` only when it is unlinked and skips linked inputs; without `--no-sky` it can key the world when unlinked → pass `--no-sky` whenever the world or its animation must stay untouched; re-check `sky_flash` in the report.
- **Lightning flash is too weak, too strong, or reads as a strobe** — with an owned `scene_mood` SUN-type key (Sun or Moon), flash base = `max(key_energy × 2.5, 1.0) × strength`; with no key it is `2.0 × strength` (a low-energy Sun under heavy overcast still counts as a key and uses the `1.0` floor); more than 1–3 flashes reads as a strobe → establish `scene_mood` first, tune `--strength`, keep 1–3 flashes per shot with 3–4 strokes 40–60 ms apart, and review the frame before, at, and after the hit.
- **MCP edits vanish after a tool run** — `--save` is CLI-only and `save=` in `run()` is ignored → call `bpy.ops.wm.save_as_mainfile(filepath=..., check_existing=False)` explicitly after MCP runs on a copy.
