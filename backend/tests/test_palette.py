import json

import pytest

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
