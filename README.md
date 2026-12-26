# Outfit Color Picker

Pick outfit colors based on *A Dictionary of Color Combinations* (Haishoku Soukan) by the artist and designer Sanzo Wada.

The project is currently a FastAPI backend that serves the book's 159 colors and 348 combinations of two, three or four colors. It can also find the Wada colors closest to any hex color. Picking colors out of an outfit photo is not built yet.

## Getting started

Run all commands from `backend/`.

### With Docker

```sh
docker compose up --build
```

Changes to files in `backend/app/` reload automatically.

### With uv

Requires [uv](https://docs.astral.sh/uv/) and Python 3.12 or later.

```sh
uv sync
uv run uvicorn app.main:app --reload
```

The API runs at <http://localhost:8000>, with interactive docs at <http://localhost:8000/docs>.

## API

| Endpoint | Returns |
| --- | --- |
| `GET /health` | Service status |
| `GET /colors` | All colors |
| `GET /colors/nearest?hex={hex}&n={n}` | The `n` colors closest to a hex color, nearest first |
| `GET /colors/{color_id}` | One color |
| `GET /colors/{color_id}/combinations` | Every combination that includes the color |
| `GET /combinations/{volume}/{combo_id}` | One combination and its colors |

Color IDs run from 0 to 158 and combination IDs from 1 to 348. The only volume available is `1`. Unknown IDs return a 404.

For example, `GET /colors/0` returns:

```json
{
  "id": 0,
  "name": "Hermosa Pink",
  "hex": "#f9c1ce",
  "rgb": [249, 193, 206],
  "cmyk": [0, 30, 6, 0],
  "swatch": 0,
  "combination_ids": [176, 227, 273]
}
```

### Finding the nearest colors

`hex` is a 6-digit hex color. Leave off the `#`, or encode it as `%23`. `n` is optional and defaults to 3. Invalid values return a 422.

```sh
curl "http://localhost:8000/colors/nearest?hex=3a6ea5&n=1"
```

Each result has a `color`, in the same format as above, and a `delta_e`, its CIEDE2000 distance from your color. Lower is closer, and 0 is an exact match. Here the closest color is Blue (`#006eb8`), with a `delta_e` of about 3.36.

## Tests

```sh
uv run pytest
```

## Project layout

```
backend/
├── app/
│   ├── main.py               # API routes
│   ├── data/wada_v1.json     # Colors and the combinations they belong to
│   └── services/
│       ├── palette.py        # Loads the data, looks up and matches colors
│       └── colors.py         # Hex to CIELAB conversion and color difference
├── tests/
├── Dockerfile
└── compose.yaml
```
