from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query

from app.services.palette import (
    HEX_PATTERN,
    ColorMatch,
    Combination,
    Palette,
    WadaColor,
    get_palette,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_palette()  # load the palette and compute its LAB values before serving
    yield


app = FastAPI(title="Outfit Colors API", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/colors", response_model=list[WadaColor])
def list_colors(palette: Palette = Depends(get_palette)):
    return palette.colors


# Must stay above /colors/{color_id}, which would otherwise capture "nearest"
@app.get("/colors/nearest", response_model=list[ColorMatch])
def nearest_colors(
    hex: Annotated[str, Query(pattern=HEX_PATTERN.pattern)],
    n: Annotated[int, Query(ge=1)] = 3,
    palette: Palette = Depends(get_palette),
):
    return palette.nearest_colors(hex, n)


@app.get("/colors/{color_id}", response_model=WadaColor)
def get_color(color_id: int, palette: Palette = Depends(get_palette)):
    color = palette.get_color(color_id)
    if color is None:
        raise HTTPException(404, "Color not found")
    return color


@app.get("/colors/{color_id}/combinations", response_model=list[Combination])
def color_combinations(color_id: int, palette: Palette = Depends(get_palette)):
    if palette.get_color(color_id) is None:
        raise HTTPException(404, "Color not found")
    return palette.combinations_with(color_id)


@app.get("/combinations/{volume}/{combo_id}", response_model=Combination)
def get_combination(volume: int, combo_id: int, palette: Palette = Depends(get_palette)):
    combo = palette.get_combination(volume, combo_id)
    if combo is None:
        raise HTTPException(404, "Combination not found")
    return combo