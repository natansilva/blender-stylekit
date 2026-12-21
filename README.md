# blender-stylekit

Tools for building low-poly game assets **in code** with Blender 5.3 (`bpy`/`bmesh`) in two
styles, and taking them to Godot 4:

- **atlas**: flat shading and a palette texture of flat colour cells;
- **toon**: 3-band cel shading and an inverted-hull outline.

The Python package is called `stylekit`. It ships no colours, models or scenes: each project
passes its own palette, emissive table and shapes.

Version **0.x**: the API is still expected to change once the first game uses the package.

Tested with Blender 5.3.1 and Godot 4.8.

## Installing

Blender **ignores venvs and `PYTHONPATH`**, but it puts the `scripts/modules` folder of the
user's Blender config on `sys.path`. Install the package there with `pip` or
[uv](https://docs.astral.sh/uv/), from any Python (it has no dependencies):

```bash
# uv (replaces an older version cleanly)
uv pip install --target <modules> "git+https://github.com/natansilva/blender-stylekit@v0.2.0"

# or pip (--upgrade is needed: without it, an existing install is silently kept)
pip install --upgrade --target <modules> "git+https://github.com/natansilva/blender-stylekit@v0.2.0"
```

`<modules>` for Blender 5.3 (change `5.3` for other versions):

| System | `<modules>` |
|---|---|
| Linux | `~/.config/blender/5.3/scripts/modules` |
| Windows | `%APPDATA%\Blender Foundation\Blender\5.3\scripts\modules` |
| macOS | `~/Library/Application Support/Blender/5.3/scripts/modules` |

Then `import stylekit` works in Blender's UI, in its Python console and in
`blender -b --python script.py`. Install it again with the same command to change versions.

With `--factory-startup`, Blender leaves the user's `scripts/modules` off `sys.path`. Add it on
the command line, before `--python`:

```bash
blender -b --factory-startup --python-exit-code 1 \
  --python-expr "import sys; sys.path.append('/path/to/modules')" \
  --python script.py
```

For headless pipelines run outside Blender with the `bpy` from PyPI (`uv run python ...`), the
package is a regular dependency: `uv add "git+https://github.com/natansilva/blender-stylekit@v0.2.0"`.

### Working on the package itself

To have Blender read your clone directly (edits show up after `importlib.reload` or a restart,
with no reinstall), use a startup script instead of installing. Create
`<scripts>/startup/stylekit_path.py`, where `<scripts>` is the folder above `<modules>`:

```python
"""Put blender-stylekit on sys.path so scripts can `import stylekit`."""

import sys

_REPO = "/path/to/blender-stylekit"


def register():
    if _REPO not in sys.path:
        sys.path.append(_REPO)


def unregister():
    if _REPO in sys.path:
        sys.path.remove(_REPO)
```

`--factory-startup` skips startup scripts too: append the repository path with `--python-expr`
as above.

## Modules

| Module | What it provides |
|---|---|
| `palette.py` | `Palette(base, toned)`: colour roles (sRGB hex), dark/light tones (`role.d`, `role.l`), linear `rgb()`, `index()`, `hex()`. The role order is fixed (the atlas order) and the maximum is 64 |
| `geo.py` | `MeshBuilder(palette, ...)`: `box` (chamfered or `soft`), `cyl`, `ico`, `lathe`, `prism`, `tube`, `rings`, `claw`; `tag()` and `outline_scale()`; helpers `T`, `R`, `S`, `ortho`, `oval`, `along`, `frame` |
| `materials.py` | `vertex_color()`, `emissive()`, `material_map(base, emissive_table, palette)` |
| `expressions.py` | `add_expressions(obj, head, table)`: shape keys built from the tagged parts |
| `styles/atlas.py` | `Atlas(palette, emissive, organic=...)`: `mb_kwargs` and `finish(mb, name)` |
| `styles/toon.py` | `Toon(palette, emissive, no_outline=..., settings=...)`: `mb_kwargs` and `finish(mb, name)` (mesh + outline) |
| `toon_settings.py` | `ToonSettings`: the toon look (three brightness levels, two light thresholds, outline thickness and colour), shared by Blender and Godot |
| `godot/export.py` | `export_glb`, `write_outline_alpha`, `write_lights`, `write_glb_import`, `write_atlas_import`, `save_image` |
| `godot/install.py` | `install(godot_project, atlas=..., toon=..., ambient_lum=...)`: copies `godot/src` to `res://stylekit/` and writes `toon.tres` |
| `godot/src/` | `toon.gdshader`, `outline.gdshader`, `toon.tres.template`, `atlas.tres.template`, `lights.gd` |
| `tools/fingerprint.py` | Geometry fingerprint of a `.blend`, to prove a code change didn't change the output |

## Minimal example

```python
from stylekit.palette import Palette
from stylekit.geo import MeshBuilder, T
from stylekit.styles.toon import Toon

palette = Palette({"wood": "#8A5E3B", "metal": "#4A4A50", "glow": "#FFB45A"}, {"wood": (0.75, 1.15)})
emissive = {"glow": ("glow", 4.0)}               # material key -> (colour, strength)
style = Toon(palette, emissive)

mb = MeshBuilder(palette, **style.mb_kwargs)
mb.box((0.8, 0.8, 0.8), T(), "wood", chamfer=0.2)
mb.cyl(0.05, 0.3, T(0, 0, 0.8), "glow", mat="glow")
objects = style.finish(mb, "crate")              # [mesh, outline]
```

The tests run this snippet (`tests/test_readme.py`), so it keeps working.

## Attribute contract

Every mesh finished by the `MeshBuilder` carries this data, which the styles and the exporter
read:

| Data | Type | Meaning |
|---|---|---|
| `Col` | corner colour (FLOAT_COLOR) | palette colour (linear); in an exported toon mesh, the alpha is the outline thickness |
| `role` | face int | index of the role in `Palette.roles` |
| `fine` | face int | 1 on small parts, which get no toon outline |
| `part` | face int | index into `obj["parts"]` (comma-separated names; `""` = untagged) |
| `outline` | face float | outline thickness factor (1 = full) |
| material slots | — | the keys used: `"base"` and the project's own (`"glow"`, `"eye"`...) |

Material names Godot remaps: `SK_Atlas`, `SK_Toon`, `SK_Outline`, `Emit_<key>`.

**Reproducible builds:** the mesh comes out triangulated (quads by the "beauty" method, n-gons
by "ear clip"), with each face starting at its lowest-position vertex and the elements in
canonical order. Blender's bevel creates faces in an order that changes from one process to
the next; without this, two builds gave the same shape in a different order. One rare
variation remains in parts that overlap exactly: the hidden triangulation may change, but the
renders come out identical.

## Godot

1. Export with `godot/export.py`: GLB with cameras, extras and blend shapes; `lights.json`; the
   first-time `.import` files (material remapping, automatic LOD off, atlas without
   compression or mipmaps).
2. `install(project, atlas="res://.../atlas.png", toon=settings)` copies the shaders and
   `lights.gd`, and writes the materials (`toon.tres` with the toon settings). It also runs
   outside Blender (with the default toon settings):
   `python3 -m stylekit.godot.install /path/to/project --atlas res://.../atlas.png`.
3. In Godot, `const Lights = preload("res://stylekit/lights.gd")` recreates the environment,
   sun and lights with the calibrated conversion (sun × 1/π, ambient 1.0, 0.0115 per watt,
   6 m range).

### Toon settings

The toon look lives in one place, `ToonSettings`. Pass the same object to `Toon` (Blender) and
to `install()` (Godot):

```python
from stylekit.toon_settings import ToonSettings

look = ToonSettings(mid_level=0.7, outline=0.03, outline_color="#1E1A2B")
style = Toon(palette, emissive, settings=look)
# ... build and export ...
install("/path/to/godot_project", toon=look)
```

The defaults are brightness levels 0.45/0.75/1.0, light thresholds 0.22/0.6, a 2 cm outline
and colour `#2B1D16`. They are also the shader uniform defaults, and a test checks that both
match. Rules:

- One toon look per `.blend`: the `SK_Toon`/`SK_Outline` materials are shared by name, and
  building with other settings when they already exist raises `ValueError`. Edits made to
  those materials by hand in Blender aren't detected.
- One `toon.tres` per Godot project: the last `install()` wins.
- `ambient_lum` (default 0.11) is an `install()` argument, not part of the look: it stands in
  for the world light Blender adds to the light level, and depends on the scene.

## Development

The environment uses [uv](https://docs.astral.sh/uv/) with Python 3.13 and `bpy` 5.3.1 from
PyPI (Blender packaged as a module). The tests run without opening Blender:

```bash
uv sync                 # creates .venv (the bpy wheel is a few hundred MB)
uv run pytest           # tests (the Godot ones are skipped if godot isn't on PATH)
uv run ruff check .     # lint
```

The Godot tests run headless, which uses a dummy renderer and **doesn't compile shaders**: a
broken `godot/src/*.gdshader` still passes them. Check every shader change by hand.

### Checking shader changes

1. Make an empty Godot project:
   `mkdir /tmp/shader-check && printf 'config_version=5\n' > /tmp/shader-check/project.godot`
2. Save this script as `shader_check.py` and run it from the repository with
   `uv run python shader_check.py /tmp/shader-check`. It installs the Godot sources and exports
   the toon crate of the minimal example:

   ```python
   import sys

   from stylekit.geo import MeshBuilder, T
   from stylekit.godot.export import export_glb, write_glb_import, write_outline_alpha
   from stylekit.godot.install import install
   from stylekit.palette import Palette
   from stylekit.styles.toon import Toon

   project = sys.argv[1]
   palette = Palette({"wood": "#8A5E3B", "metal": "#4A4A50", "glow": "#FFB45A"}, {"wood": (0.75, 1.15)})
   style = Toon(palette, {"glow": ("glow", 4.0)})
   mb = MeshBuilder(palette, **style.mb_kwargs)
   mb.box((0.8, 0.8, 0.8), T(), "wood", chamfer=0.2)
   mb.cyl(0.05, 0.3, T(0, 0, 0.8), "glow", mat="glow")
   mesh = style.finish(mb, "crate")[0]  # in Godot the outline comes from toon.tres, not the hull

   install(project)
   write_outline_alpha(mesh)
   export_glb(f"{project}/crate.glb", [mesh])
   write_glb_import(f"{project}/crate.glb", "res://crate.glb", {"SK_Toon": "res://stylekit/toon.tres"},
                    tangents=False)
   ```

3. Open the project in the Godot editor (`godot -e --path /tmp/shader-check`) and open
   `crate.glb`. Check that:
   - the **Output** panel shows no shader errors;
   - the crate shows hard light bands (rotate the preview sun from the viewport toolbar to see
     them change) and a dark outline;
   - with a changed `ToonSettings` passed to `Toon` and `install`, the look changes the same way.

Run the script again after editing `godot/src`: `install()` overwrites the copies.

## Known limits

- `ambient_lum` is calibrated by hand for each scene (see Toon settings).
- The outline has a fixed thickness in metres and doesn't adapt to the camera distance.

## License

MIT. See `LICENSE`.
