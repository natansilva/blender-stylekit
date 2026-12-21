# blender-stylekit: notes for Claude

Python package `stylekit` for building low-poly assets in code in Blender 5.3 and taking them
to Godot 4.8 (atlas and toon styles). Read `README.md` before changing anything. Code,
docstrings and comments in English.

## Commands

| To | Command |
|---|---|
| Set up the environment | `uv sync` |
| Tests (must finish with no failures) | `uv run pytest` |
| Lint | `uv run ruff check .` |

The tests use `bpy` 5.3.1 from PyPI (Python 3.13) and don't need Blender installed. The Godot
ones are skipped without `godot` on PATH and don't compile shaders (headless). After changing
`godot/src/*.gdshader`, say that it needs the manual check in README ("Checking shader changes").

## Rules

- **Reproducible builds.** Every mesh goes through `MeshBuilder.finish`, which triangulates,
  fixes the start of each face and puts the elements in canonical order. Don't iterate a `set`
  of bmesh elements (the order follows the memory address) and don't seed randomness with sums
  taken in loop order. `tests/test_determinism.py` checks this across processes.
- **Toon defaults in two places.** `ToonSettings` (`stylekit/toon_settings.py`) and the uniform
  defaults in `stylekit/godot/src/*.gdshader` must match; `tests/test_toon_settings.py` checks
  it. A new uniform also goes in `toon.tres.template` and `install()`.
- **`stylekit/toon_settings.py` and `stylekit/godot/install.py` don't import `bpy`**, so the
  installer runs outside Blender (tested).
- **Material names** (`SK_Atlas`, `SK_Toon`, `SK_Outline`, `Emit_<key>`) are used by the
  Godot `.import` files. Don't rename them without updating the consumers.
- **`godot/src` is the only copy to edit.** Projects get copies through `install()`.
- The package can't depend on anything beyond what ships with Blender. Dependencies go only in
  the `dev` group of `pyproject.toml`.
- Version in `stylekit/__init__.py`; record changes in `CHANGELOG.md`.
