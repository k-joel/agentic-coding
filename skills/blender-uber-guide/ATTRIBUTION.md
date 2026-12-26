# Attribution

`blender-uber-guide` is a unified Blender 5.3+ reference guide built for the official Blender Lab MCP. Its guides distill knowledge from two MIT-licensed upstream skill packs, and its bundled Blender-side scripts and add-on scaffold are copied verbatim from them.

| Upstream | What was reused here |
|---|---|
| [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) (`@el4cteo/blender-skills` v2.1.2) | All 47 tool scripts and the shared `_bpyx.py` helper copied to `scripts/` (`scripts/_bpyx.py`); the 4-file `assets/addon_template/` scaffold; reference/guide prose distilled into `references/`. |
| [RobLe3/cc-blender-skill](https://github.com/RobLe3/cc-blender-skill) (v1.4.0) | 8 pure-`bpy`/stdlib helper scripts copied to `scripts/analysis/`; workflow and knowledge prose distilled into `references/`. |

Guide text was rewritten and merged for Blender 5.3+ and the official Blender Lab MCP. The bundled Python files are unmodified copies of their upstream sources, with one exception: `scripts/_bpyx.py` line 1 (the module docstring version note) was reworded from an older dual-version note to `Blender 5.3+` to keep the skill's scope consistent. Helper scripts from cc-blender-skill that require OpenCV (`cv2`) or other non-stdlib imaging dependencies were intentionally not vendored; their workflows are described inline in the guides.

## EL4CTEO/blender-skills — MIT License

Copyright (c) 2026 EL4CTEO

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## RobLe3/cc-blender-skill — MIT License

Copyright (c) 2026 RobLe3

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
