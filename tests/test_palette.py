import pytest

from stylekit.palette import Palette, srgb_to_linear


def test_role_order_is_base_then_tone_pairs():
    p = Palette({"a": "#102030", "b": "#405060"}, {"a": (0.5, 1.5)})
    assert p.roles == ["a", "b", "a.d", "a.l"]
    assert p.index("a.l") == 3


def test_tones_are_darker_and_lighter():
    p = Palette({"a": "#806040"}, {"a": (0.7, 1.2)})
    lum = [sum(p.rgb(r)) for r in ("a.d", "a", "a.l")]
    assert lum[0] < lum[1] < lum[2]


def test_rgb_is_linear_and_accepts_hex():
    p = Palette({"grey": "#808080"}, {})
    assert p.rgb("grey") == p.rgb("#808080")
    assert p.rgb("grey")[0] == pytest.approx(srgb_to_linear(128 / 255))


def test_more_roles_than_atlas_cells_is_refused():
    base = {f"c{i}": "#000000" for i in range(200)}
    with pytest.raises(ValueError):
        Palette(base, {f"c{i}": (0.5, 1.5) for i in range(40)})
