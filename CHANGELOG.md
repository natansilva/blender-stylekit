# Changelog

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow
[SemVer](https://semver.org/). Before 1.0, the API may change between 0.x versions.

## [Unreleased]

### Added

- Characters: `stylekit/sculpt.py` (hand-placed surfaces), `stylekit/skin.py` (weights given while
  modelling, colours by position) and `stylekit/rig.py` (armatures, IK, actions).
- `export_rigged_glb()` and `discard_rig()` in `stylekit/godot/export.py`.
- `MeshBuilder.paint()`, public: colours faces created directly in `mb.bm`. It was `_paint`.
- Palettes of up to 256 roles. Past 64, the atlas is 256 px with 16×16 cells instead of 128 px with
  8×8, so every mesh using that palette has to be exported again. Up to 64, nothing changes.

### Changed

- `fingerprint()` of a rigged mesh repeats across processes and includes the bone of each weight.
  Other meshes keep their fingerprints.
- `write_glb_import` adds missing materials to an existing `.import`, leaving the rest as it is. A
  material added to a model used to be ignored by Godot without a warning.
- `stylekit.styles.atlas.GRID` is gone; the size of the grid is `Atlas.grid`.
- README: install with `uv` only. For working on the package, reinstall from the clone with
  `uv pip install --target` instead of using a startup script.

## [0.2.0] - 2026-12-21

### Added

- `ToonSettings` (`stylekit/toon_settings.py`): the toon look (brightness levels, light
  thresholds, outline thickness and colour) in one place, passed to `Toon(settings=...)` and to
  `install(toon=...)`. `install()` also takes `ambient_lum`.

### Changed

- **Breaking:** `install()` now writes `res://stylekit/toon.tres` from `toon.tres.template`,
  with every shader parameter set; `toon.tres` is no longer in `install.FILES`. The
  `BANDS`, `OUTLINE` and `OUTLINE_COLOR` constants of `stylekit.styles.toon` are gone (use
  `ToonSettings`); the outline colour must be a hex (`"#RRGGBB"`), not a palette role.
  Building a toon asset with other settings than the `SK_Toon`/`SK_Outline` already in the
  `.blend` raises `ValueError`.
- **Breaking:** the prefixes from the early experiments ("style 2" and "style 5") are gone.
  Materials (and the atlas image) `S2_Atlas`, `S5_Toon` and `S5_Outline` become `SK_Atlas`,
  `SK_Toon` and `SK_Outline`; the Godot files become `toon.gdshader`, `outline.gdshader`,
  `toon.tres` and `atlas.tres` (from `atlas.tres.template`). To migrate a Godot project:
  1. delete the `s5_*` files and `s2_atlas.tres` (and their `.uid` files) from
     `res://stylekit/` and run `install()` again;
  2. delete the existing `*.glb.import` files, because `write_glb_import` doesn't overwrite
     one that already exists, and re-export with the new material map
     (`{"SK_Toon": "res://stylekit/toon.tres", ...}`);
  3. replace any reference to `res://stylekit/s5_toon.tres` or `s2_atlas.tres` with the new
     paths.
- README: install with `pip`/`uv pip install --target` into Blender's user `scripts/modules`
  (no clone needed); for working on the package, a startup script that puts the repository on
  `sys.path` replaces the symlink.
- Documentation (README, CHANGELOG, CLAUDE.md) is now in English.

### Fixed

- With the PyPI `bpy`, outside Blender, `stylekit.geo`, `stylekit.styles.atlas`,
  `stylekit.styles.toon` and `stylekit.expressions` failed to import unless `bpy` was imported
  first (`No module named 'bmesh'`).

## [0.1.0] - 2026-12-18

### Added

- `Palette`: colour roles with dark and light tones, in the fixed atlas order.
- `MeshBuilder`: blocks (chamfered or rounded), cylinders, icospheres, lathe, prisms, tubes,
  rings and claws, with tagged parts (`tag`), per-region outline thickness (`outline_scale`)
  and triangulated meshes in canonical order (reproducible builds).
- `Atlas` (palette texture with tones by normal) and `Toon` (cel shading and inverted-hull
  outline) styles.
- `add_expressions`: facial expressions as shape keys.
- Export to Godot 4: GLB, `lights.json`, `.import` files, outline alpha; toon and outline
  shaders, materials and a calibrated lights loader; `install()`.
- `tools/fingerprint.py`: geometry fingerprint of a `.blend`.
- Tests with `bpy` from PyPI (`uv run pytest`).
