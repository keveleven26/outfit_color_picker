import json

import pytest

from app.services import palette as palette_module
from app.services.colors import delta_e, hex_to_lab
from app.services.palette import _load_volume, get_palette


@pytest.fixture(scope="module")
def palette():
    return get_palette()


def test_combinations_are_rebuilt_from_colors(tmp_path):
    def raw(name, combinations):
        return {
            "name": name,
            "hex": "#000000",
            "rgb": [0, 0, 0],
            "cmyk": [0, 0, 0, 100],
            "swatch": 0,
            "combinations": combinations,
        }

    path = tmp_path / "volume.json"
    path.write_text(json.dumps([raw("A", [2, 1]), raw("B", [2]), raw("C", [1])]))

    colors, combinations = _load_volume(path, volume=7)

    assert colors[0].combination_ids == [1, 2]  # sorted on load
    assert list(combinations) == [(7, 1), (7, 2)]
    assert [c.name for c in combinations[(7, 1)].colors] == ["A", "C"]
    assert [c.name for c in combinations[(7, 2)].colors] == ["A", "B"]


def test_dataset_is_complete(palette):
    assert len(palette.colors) == 159
    assert set(palette.combinations) == {(1, cid) for cid in range(1, 349)}
    assert {len(c.colors) for c in palette.combinations.values()} == {2, 3, 4}


def test_hex_matches_rgb(palette):
    for color in palette.colors:
        assert color.hex == "#{:02x}{:02x}{:02x}".format(*color.rgb), color.name


@pytest.mark.parametrize("color_id", [-1, 159])
def test_unknown_color(palette, color_id):
    assert palette.get_color(color_id) is None
    assert palette.combinations_with(color_id) == []


def test_unknown_combination(palette):
    assert palette.get_combination(1, 349) is None
    assert palette.get_combination(2, 1) is None


def test_every_color_is_its_own_nearest_match(palette):
    for color in palette.colors:
        match = palette.nearest_colors(color.hex, n=1)[0]
        assert match.color.hex == color.hex
        assert match.delta_e == pytest.approx(0, abs=1e-6)


def test_nearest_colors_matches_brute_force(palette):
    query = "#3a6ea5"
    target = hex_to_lab(query)
    expected = sorted(
        (float(delta_e(target, hex_to_lab(c.hex))), c.id) for c in palette.colors
    )

    matches = palette.nearest_colors(query, n=5)

    assert [m.color.id for m in matches] == [cid for _, cid in expected[:5]]
    assert [m.delta_e for m in matches] == pytest.approx([d for d, _ in expected[:5]])


def test_nearest_colors_count(palette):
    assert len(palette.nearest_colors("#3a6ea5")) == 3
    assert len(palette.nearest_colors("#3a6ea5", n=1000)) == 159


def test_nearest_colors_accepts_uppercase_and_missing_hash(palette):
    assert palette.nearest_colors("3A6EA5") == palette.nearest_colors("#3a6ea5")


@pytest.mark.parametrize("bad_hex", ["", "pink", "#fff", "#gggggg", "#f9c1ce00"])
def test_nearest_colors_rejects_invalid_hex(palette, bad_hex):
    with pytest.raises(ValueError, match="6-digit hex"):
        palette.nearest_colors(bad_hex)


@pytest.mark.parametrize("n", [0, -1])
def test_nearest_colors_rejects_invalid_n(palette, n):
    with pytest.raises(ValueError, match="at least 1"):
        palette.nearest_colors("#3a6ea5", n=n)


def test_palette_labs_are_computed_only_once(palette, monkeypatch):
    calls = []

    def counting_hex_to_lab(value):
        calls.append(value)
        return hex_to_lab(value)

    monkeypatch.setattr(palette_module, "hex_to_lab", counting_hex_to_lab)
    palette.nearest_colors("#3a6ea5")
    assert calls == ["#3a6ea5"]
