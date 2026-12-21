"""The toon look, shared by the Blender style (stylekit.styles.toon) and the Godot shaders
(installed by stylekit.godot.install). Free of bpy so the installer runs outside Blender.

The defaults are also the uniform defaults in godot/src/toon.gdshader and outline.gdshader;
tests/test_toon_settings.py checks that they match.
"""
import re
from dataclasses import dataclass

_HEX = re.compile(r"#[0-9A-Fa-f]{6}")


@dataclass(frozen=True)
class ToonSettings:
    """Three brightness levels picked by the light that reaches the surface, plus the outline.

    `floor_level` / `mid_level` / `high_level`: brightness multiplier of the vertex colour below
    `threshold_mid`, between the thresholds and above `threshold_high` (light levels).
    `outline`: outline thickness in metres (scaled per face by the "outline" attribute).
    `outline_color`: sRGB hex ("#RRGGBB").
    """

    floor_level: float = 0.45
    mid_level: float = 0.75
    high_level: float = 1.0
    threshold_mid: float = 0.22
    threshold_high: float = 0.6
    outline: float = 0.02
    outline_color: str = "#2B1D16"

    def __post_init__(self):
        for name in ("floor_level", "mid_level", "high_level"):
            if not 0.0 <= getattr(self, name) <= 1.0:
                raise ValueError(f"{name} must be in [0, 1], got {getattr(self, name)}")
        if not 0.0 < self.threshold_mid < self.threshold_high < 1.0:
            raise ValueError("thresholds must satisfy 0 < threshold_mid < threshold_high < 1 "
                             f"(Blender colour ramp positions), got {self.threshold_mid}, {self.threshold_high}")
        if self.outline < 0.0:
            raise ValueError(f"outline must be >= 0, got {self.outline}")
        if not _HEX.fullmatch(self.outline_color):
            raise ValueError(f'outline_color must be "#RRGGBB", got {self.outline_color!r}')

    @property
    def bands(self):
        """Colour ramp stops: (light level, brightness multiplier)."""
        return [(0.0, self.floor_level), (self.threshold_mid, self.mid_level), (self.threshold_high, self.high_level)]

    @property
    def outline_srgb(self):
        return tuple(int(self.outline_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
