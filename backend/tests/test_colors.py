import pytest

from app.services.colors import delta_e, hex_to_lab


@pytest.mark.parametrize(
    "hex_code, expected",
    [
        ("#000000", (0, 0, 0)),
        ("#ffffff", (100, 0, 0)),
        ("#ff0000", (53.24, 80.09, 67.20)),  # published sRGB/D65 reference
    ],
)
def test_hex_to_lab(hex_code, expected):
    assert hex_to_lab(hex_code) == pytest.approx(expected, abs=0.05)


def test_delta_e_of_identical_colors_is_zero():
    lab = hex_to_lab("#f9c1ce")
    assert delta_e(lab, lab) == pytest.approx(0)


def test_delta_e_ciede2000_reference_pair():
    # First pair of the Sharma et al. (2005) CIEDE2000 test data
    assert delta_e((50, 2.6772, -79.7751), (50, 0, -82.7485)) == pytest.approx(
        2.0425, abs=1e-4
    )


def test_delta_e_ranks_similar_colors_closer():
    pink = hex_to_lab("#f9c1ce")
    assert delta_e(pink, hex_to_lab("#f8b6ba")) < delta_e(pink, hex_to_lab("#003366"))
