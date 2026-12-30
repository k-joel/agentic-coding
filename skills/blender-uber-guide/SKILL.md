---
name: blender-uber-guide
description: "Use for any 3D work in Blender 5.3+ through the official Blender Lab MCP: modeling, sculpting/retopology, UV/texturing, materials, texture baking, geometry nodes, lighting, cameras, rendering, compositing, animation, rigging, clothing/hair, simulation, environment kits, weather FX, export/optimization, asset QA, multi-view reference modeling, reference reconstruction/validation, Gaussian splats, video editing, stylized NPR, add-on development, and pipeline automation - and whenever the Blender MCP connection is missing, misconfigured, or broken. Trigger whenever the user asks to build, fix, render, rig, light, bake, export, or QA a Blender scene or asset, even if they do not say \"Blender\" or name the workflow. Do not use for non-Blender 3D/CAD tools, other Blender versions, or other MCP backends."
---

# Blender Uber Guide — Official Blender Lab MCP (Blender 5.3+)

A lean router to 28 on-demand reference guides for Blender 5.3+ work over the official Blender Lab MCP (`blender` server). Load only the guides the task needs, in the order below.

## Variables

- `<skill-dir>` = The absolute path of the installed `blender-uber-guide` skill folder (the directory containing `SKILL.md`, `scripts/`, and `references/`).
- `<mcp-clone>` = The local path where the official Blender Lab MCP repository is cloned; used only by [references/setup-guide.md](references/setup-guide.md).
- `<official-repo-url>` = The clone URL of the official Blender Lab MCP repository, taken from the official source link in the setup guide.

## Step 1: Verify the MCP connection first (preflight)

If the user's Blender MCP connection is **not already verified in this session** — first Blender request, newly configured or restarted Blender, missing `blender` MCP server or tools, unexplained tool errors — read [references/setup-guide.md](references/setup-guide.md) and run its preflight **before** opening any other guide or touching the scene. Preflight covers tool discovery, read-only blend/scene summary calls, an `execute_blender_code` smoke test, and a screenshot smoke test. Do not mutate the scene, guess MCP tool names or signatures (discover them through your MCP client), or attempt setup fixes from memory.

## Step 2: Load the core workflow rules

Once preflight passes, read [references/core-workflow-guide.md](references/core-workflow-guide.md) before the first scene edit. It owns the `execute_blender_code` contract, read-only scene audit, `bpy` patterns, naming/handoff rules, production workflow order, visual validation, and Blender 5.3 API notes every domain guide assumes.

## Routing table

Read the matching guide before working in that domain; setup and core workflow come first, the rest are alphabetical.

| Workflow | Use when | Guide | Primary tools / scripts |
|---|---|---|---|
| Setup and preflight | MCP connection is unknown, new, or failing; register or repair the official Blender Lab MCP | [setup-guide.md](references/setup-guide.md) | Preflight; `execute_blender_code` discovery |
| Core workflow | Always after preflight: execution model, tool contract, scene audit, bpy patterns, naming, orchestration, visual validation, 5.3 API notes | [core-workflow-guide.md](references/core-workflow-guide.md) | [scene_audit.py](scripts/scene_audit.py), [env_report.py](scripts/env_report.py), [run_in_blender.py](scripts/run_in_blender.py), [_bpyx.py](scripts/_bpyx.py) |
| Add-on development | Create, validate, package, or debug a Blender 5.3+ extension add-on from the bundled template | [addon-development-guide.md](references/addon-development-guide.md) | [check_addon.py](scripts/check_addon.py), [assets/addon_template](assets/addon_template/blender_manifest.toml) |
| Animation | Keyframes, F-curves, layered actions, NLA and drivers, retargeting, clip baking, loop checks, shape-key and orbital motion | [animation-guide.md](references/animation-guide.md) | [bake_action.py](scripts/bake_action.py), [retarget.py](scripts/retarget.py), [loop_check.py](scripts/loop_check.py), [shapekeys.py](scripts/shapekeys.py), [orbit_layout_manifest.py](scripts/analysis/orbit_layout_manifest.py) |
| Asset QA | Measure geometry, UV, weight, material, and texture defects; render multi-angle review sheets; report accepted or rejected results | [asset-qa-guide.md](references/asset-qa-guide.md) | [qa_check.py](scripts/qa_check.py), [review_shots.py](scripts/review_shots.py), [rig_check.py](scripts/rig_check.py) |
| Cameras | Create, reuse, frame, fit, animate, and validate cameras; focal length and sensor, composition, depth of field, turntable shots | [cameras-guide.md](references/cameras-guide.md) | [camera_frame.py](scripts/camera_frame.py), [turntable.py](scripts/turntable.py) |
| Clothing and hair | Fit garments to rigged characters, check poke-through, groom hair/fur curves, build game hair cards | [clothing-hair-guide.md](references/clothing-hair-guide.md) | [garment.py](scripts/garment.py), [groom.py](scripts/groom.py), [stress_poses.py](scripts/stress_poses.py) |
| Compositing | Grade, bloom, vignette, lens and plate effects, AOV/pass compositing, EXR handoff in the Blender 5.3 compositor | [compositing-guide.md](references/compositing-guide.md) | [composite.py](scripts/composite.py) |
| Environment kits | Terrain generation, biome scatter, modular kit pieces, units, pivots, seams, and game-ready handoff | [environment-kits-guide.md](references/environment-kits-guide.md) | [terrain.py](scripts/terrain.py), [scatter.py](scripts/scatter.py), [kit_check.py](scripts/kit_check.py), [env_report.py](scripts/env_report.py) |
| Export and optimization | Choose export format/preset, measure budgets, build LODs, Unreal collision preflight, multires cage bake, verify the delivered file | [export-optimization-guide.md](references/export-optimization-guide.md) | [export_asset.py](scripts/export_asset.py), [check_export.py](scripts/check_export.py), [mesh_stats.py](scripts/mesh_stats.py), [make_lods.py](scripts/make_lods.py), [collision_preflight.py](scripts/analysis/collision_preflight.py), [multires_bake_export.py](scripts/analysis/multires_bake_export.py) |
| Gaussian splats | Inspect, import, audit, filter, and validate Gaussian splat captures (PLY/SPZ) | [splats-guide.md](references/splats-guide.md) | [splat.py](scripts/splat.py) |
| Geometry nodes | Build, apply, inspect, and debug procedural Geometry Nodes modifiers from bpy or JSON specs | [geometry-nodes-guide.md](references/geometry-nodes-guide.md) | [gn_builder.py](scripts/gn_builder.py) |
| Lighting | Three-point, HDRI, practical, and outdoor light rigs; light values and units; studio look-dev | [lighting-guide.md](references/lighting-guide.md) | [turntable.py](scripts/turntable.py) |
| Materials | Build, assign, and validate PBR materials; measured presets, procedural patterns, wear layers, decals | [materials-guide.md](references/materials-guide.md) | [build_pbr_material.py](scripts/build_pbr_material.py), [smart_material.py](scripts/smart_material.py), [decal.py](scripts/decal.py) |
| Modeling | Block-out, hard-surface modifier stacks, bmesh and Edit Mode edits, curves and surfaces, real-world proportions | [modeling-guide.md](references/modeling-guide.md) | [apply_stack.py](scripts/apply_stack.py) |
| Multi-view reference modeling | Build one mesh from front, side, back, and top orthographic references: registration, contour-to-mesh, view constraints, fit loop | [multiview-reference-modeling-guide.md](references/multiview-reference-modeling-guide.md) | [view_constraint_report.py](scripts/analysis/view_constraint_report.py), [review_shots.py](scripts/review_shots.py), [fit_repair_queue.py](scripts/analysis/fit_repair_queue.py) |
| Pipeline automation | Repeatable headless batch jobs over folders or file lists: report, convert, or script per file with summaries and sharding | [pipeline-automation-guide.md](references/pipeline-automation-guide.md) | [batch_process.py](scripts/batch_process.py), [check_export.py](scripts/check_export.py) |
| Reference reconstruction | Source-locked builds from reference sheets, wireframes, texture atlases, decals, mascot/logo art | [reference-reconstruction-guide.md](references/reference-reconstruction-guide.md) | [scene_audit.py](scripts/scene_audit.py), [export_asset.py](scripts/export_asset.py), [check_export.py](scripts/check_export.py), [qa_check.py](scripts/qa_check.py) |
| Reference validation | Validation gates, fit and landmark repair queues, look calibration, fail-before-export decisions | [reference-validation-guide.md](references/reference-validation-guide.md) | [fit_repair_queue.py](scripts/analysis/fit_repair_queue.py), [landmark_fit_report.py](scripts/analysis/landmark_fit_report.py) |
| Rendering | Engine selection, 5.3 EEVEE/Cycles settings, sampling and denoising, AgX color, still/sequence/video output, render vs screenshot checks | [rendering-guide.md](references/rendering-guide.md) | [render_batch.py](scripts/render_batch.py), [review_shots.py](scripts/review_shots.py) |
| Rigging | Rigify and custom armatures, skinning weights, stress poses, skeleton/skin checks, facial shape keys and drivers | [rigging-guide.md](references/rigging-guide.md) | [rigify_build.py](scripts/rigify_build.py), [bind_mesh.py](scripts/bind_mesh.py), [stress_poses.py](scripts/stress_poses.py), [rig_check.py](scripts/rig_check.py), [shapekeys.py](scripts/shapekeys.py) |
| Sculpting and retopology | Sculpt forms, voxel remesh, Dyntopo and Multires, retopologize to clean low-poly, prepare the bake source | [sculpting-retopology-guide.md](references/sculpting-retopology-guide.md) | [sculpt_ops.py](scripts/sculpt_ops.py), [auto_retopo.py](scripts/auto_retopo.py), [uv_pack.py](scripts/uv_pack.py), [bake_maps.py](scripts/bake_maps.py) |
| Simulation | Rigid bodies, classic cloth, node-based cloth, hair dynamics, Mantaflow fluids, particles and force fields, cache checks | [simulation-guide.md](references/simulation-guide.md) | [sim_setup.py](scripts/sim_setup.py), [groom.py](scripts/groom.py) |
| Stylized NPR | Cel/toon bands, rim and specular, inverted-hull outlines, Grease Pencil Line Art, reversible NPR removal | [stylized-npr-guide.md](references/stylized-npr-guide.md) | [toon_setup.py](scripts/toon_setup.py) |
| Texture baking | Bake high-to-low projection maps or flatten procedural materials to images in Cycles and hand maps to a material | [texture-baking-guide.md](references/texture-baking-guide.md) | [bake_maps.py](scripts/bake_maps.py), [multires_bake_export.py](scripts/analysis/multires_bake_export.py) |
| UV and texturing | Unwrap and pack, texel density, texture projection, atlas mapping, decals, closed-surface coverage audit | [uv-texturing-guide.md](references/uv-texturing-guide.md) | [uv_pack.py](scripts/uv_pack.py), [texel_density.py](scripts/texel_density.py), [decal.py](scripts/decal.py), [atlas_region_mapper.py](scripts/analysis/atlas_region_mapper.py), [surface_texture_coverage_audit.py](scripts/analysis/surface_texture_coverage_audit.py) |
| Video editing | Assemble sequencer edits (strips, dissolves, titles, audio, H.264/PNG output) and feature-track or camera-solve live footage | [video-editing-guide.md](references/video-editing-guide.md) | [vse_edit.py](scripts/vse_edit.py), [track_camera.py](scripts/track_camera.py) |
| Weather FX | Sky and time of day, mood/night looks, fog and volumetrics, precipitation, surface weather, lightning, engine masks | [weather-fx-guide.md](references/weather-fx-guide.md) | [scene_mood.py](scripts/scene_mood.py), [precipitation.py](scripts/precipitation.py), [surface_weather.py](scripts/surface_weather.py), [lightning.py](scripts/lightning.py) |

## Bundled scripts and assets

- **`scripts/`** — 45 headless-catalog tools plus live-only [track_camera.py](scripts/track_camera.py), the host launcher [run_in_blender.py](scripts/run_in_blender.py), and the shared [_bpyx.py](scripts/_bpyx.py) helper. Each tool exposes `run(**kwargs)` returning a JSON-safe dict.
- **From MCP (inside `execute_blender_code`)** — add the scripts folder to `sys.path`, import the module (fresh namespace every call), and call `run(**kwargs)`:

  ```python
  import sys
  sys.path.insert(0, r"<skill-dir>/scripts")
  import qa_check

  result = {"qa": qa_check.run(objects=["GEO-hero"], profile="game")}
  ```

  Read `ok` (the script ran) separately from the verdict fields (`pass`, `errors`, `warnings`, `skipped`; `saved` appears only when the tool was run with `--save`) and domain metrics. `track_camera.py` needs a live Clip Editor, so import it in the MCP GUI session only; the headless catalog intentionally skips it.
- **Headless via host Python** — run `python <skill-dir>/scripts/run_in_blender.py --list` to list catalog tools, `--which` to resolve Blender, and `--tool <name> -- --help` for a tool's exact options. Run a job with `python <skill-dir>/scripts/run_in_blender.py [--empty | --blend IN.blend] --tool <name> [--require-pass] -- <args> [--save OUT.blend]`; paths starting with `//` resolve beside the input file.
- **`scripts/analysis/`** — 8 helpers outside the runner catalog. Host-Python stdlib helpers (`atlas_region_mapper.py`, `fit_repair_queue.py`, `landmark_fit_report.py`, `orbit_layout_manifest.py`, `view_constraint_report.py`) run directly with system `python`; Blender-dependent helpers (`collision_preflight.py`, `multires_bake_export.py`, `surface_texture_coverage_audit.py`) are loaded inside Blender via `runpy` or `sys.path`. Never invoke `scripts/analysis/*.py` through `run_in_blender.py --tool`.
- **`assets/addon_template/`** — four-file extension scaffold (`__init__.py`, `blender_manifest.toml`, `operators.py`, `ui.py`) used by the add-on development guide.
- **Runtime dependencies** — Blender's bundled Python has `numpy` plus `bpy`, `bmesh`, `mathutils`, and `bpy_extras`, but not OpenCV (`cv2`), Pillow (`PIL`), SciPy (`scipy`), or `skimage`. Bundled tools stick to stdlib/numpy; image-analysis workflows that need those libraries are documented inline in the relevant guides.

## Golden rules

- **Route, then read.** Read only the guide(s) the task needs and follow the one owning that workflow instead of improvising recipes or mixing overlapping instructions.
- **Preflight before everything** when the connection is unverified or broken; never mutate the scene or guess MCP tool signatures — follow [references/setup-guide.md](references/setup-guide.md) for connection repair and registration.
- **Inspect before editing.** Confirm the open scene, active object, mode, and exact datablock names with read-only summary tools or read-only `bpy` queries. Never reset, clear, or reload a user's live scene; preserve unsaved state.
- **Respect the `execute_blender_code` contract.** Follow the contract in [references/core-workflow-guide.md](references/core-workflow-guide.md): top-level Python that assigns `result` (no `return`), a fresh namespace each call, status/result verification, and no blind retry after a timeout.
- **Prefer data APIs over operators**, and copy Blender 5.3 socket/property names and material assignments from the actual guide for the task.
- **Save explicitly.** Write outputs to paths the user named (or a new `copy=True` file); never overwrite user files by default.
- **Verify visually before reporting success.** Inspect the screenshot or rendered image itself for visible subject, proportions, composition, and materials, and confirm the output file exists on disk. A numeric pass without a correct image is not done.
- **Pitfalls live at the end of each guide.** Check the target guide's `## Common Pitfalls` before improvising, and append newly discovered gotchas there.

## Attribution

Bundled scripts, the add-on template, and distilled guide content derive from MIT-licensed upstream projects; copyright and license notices are in [ATTRIBUTION.md](ATTRIBUTION.md).
