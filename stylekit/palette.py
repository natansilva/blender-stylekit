"""A project's palette: named colour roles (sRGB hex), plus dark/light tone entries
("<role>.d", "<role>.l") for selected roles, used by styles that shade faces by their normal.

Role order is fixed (base roles in order, then the .d/.l pairs in toned order): the palette
atlas assigns one cell per role in that order, so reordering changes the atlas.
"""
import colorsys


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _hex(rgb3):
    return "#" + "".join(f"{round(max(0.0, min(1.0, c)) * 255):02X}" for c in rgb3)


def tone(hex_color: str, k: float) -> str:
    """Scale value by k; darks get slightly more saturation, lights slightly less."""
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    s = s * (1.1 if k < 1 else 0.92)
    return _hex(colorsys.hsv_to_rgb(h, min(1.0, s), min(1.0, v * k)))


class Palette:
    def __init__(self, base: dict, toned: dict, max_roles: int = 256):
        """`base`: role -> sRGB hex. `toned`: role -> (dark factor, light factor)."""
        self.toned = dict(toned)
        self.colors = dict(base)
        for role, (dark, light) in self.toned.items():
            self.colors[f"{role}.d"] = tone(base[role], dark)
            self.colors[f"{role}.l"] = tone(base[role], light)
        self.roles = list(self.colors)
        if len(self.roles) > max_roles:
            raise ValueError(f"{len(self.roles)} palette roles, more than the {max_roles} atlas cells")

    def hex(self, role: str) -> str:
        return self.colors[role]

    def index(self, role: str) -> int:
        return self.roles.index(role)

    def rgb(self, name: str) -> tuple:
        """Linear RGB (what Blender expects in colour sockets and attributes) for a role or a hex."""
        h = self.colors.get(name, name)
        return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255) for i in (1, 3, 5))
