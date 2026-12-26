import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.palette import get_palette


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_colors(client):
    response = client.get("/colors")
    assert response.status_code == 200
    colors = response.json()
    assert len(colors) == 159
    assert [c["id"] for c in colors] == list(range(159))


def test_get_color(client):
    response = client.get("/colors/0")
    assert response.status_code == 200
    assert response.json() == {
        "id": 0,
        "name": "Hermosa Pink",
        "hex": "#f9c1ce",
        "rgb": [249, 193, 206],
        "cmyk": [0, 30, 6, 0],
        "swatch": 0,
        "combination_ids": [176, 227, 273],
    }


def test_color_combinations(client):
    response = client.get("/colors/0/combinations")
    assert response.status_code == 200
    combos = response.json()
    assert [c["id"] for c in combos] == [176, 227, 273]
    for combo in combos:
        assert 0 in [color["id"] for color in combo["colors"]]


def test_get_combination(client):
    response = client.get("/combinations/1/176")
    assert response.status_code == 200
    combo = response.json()
    assert (combo["volume"], combo["id"]) == (1, 176)
    assert [c["id"] for c in combo["colors"]] == [0, 42, 115]


@pytest.mark.parametrize(
    "path, detail",
    [
        ("/colors/159", "Color not found"),
        ("/colors/-1", "Color not found"),
        ("/colors/159/combinations", "Color not found"),
        ("/combinations/1/349", "Combination not found"),
        ("/combinations/2/1", "Combination not found"),
    ],
)
def test_unknown_ids_return_404(client, path, detail):
    response = client.get(path)
    assert response.status_code == 404
    assert response.json() == {"detail": detail}


def test_non_integer_id_is_rejected(client):
    assert client.get("/colors/pink").status_code == 422


def test_palette_is_loaded_at_startup():
    get_palette.cache_clear()
    with TestClient(app):
        assert get_palette.cache_info().currsize == 1


def test_nearest_colors(client):
    response = client.get("/colors/nearest", params={"hex": "#3a6ea5"})
    assert response.status_code == 200
    matches = response.json()
    assert [m["color"]["name"] for m in matches] == [
        "Blue",
        "Helvetia Blue",
        "Olympic Blue",
    ]
    assert matches[0]["delta_e"] == pytest.approx(3.36, abs=0.01)


def test_nearest_colors_without_hash_and_with_n(client):
    response = client.get("/colors/nearest?hex=3a6ea5&n=1")
    assert response.status_code == 200
    assert [m["color"]["name"] for m in response.json()] == ["Blue"]


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"hex": "#fff"},
        {"hex": "pink"},
        {"hex": "3a6ea5\n"},
        {"hex": "3a6ea5", "n": 0},
        {"hex": "3a6ea5", "n": "many"},
    ],
)
def test_nearest_colors_rejects_invalid_params(client, params):
    assert client.get("/colors/nearest", params=params).status_code == 422
