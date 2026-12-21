import json
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class WadaColor(BaseModel):
    id: int
    name: str
    hex: str
    rgb: tuple[int, int, int]
    cmyk: tuple[int, int, int, int]
    swatch: int
    combination_ids: list[int]


class Combination(BaseModel):
    id: int
    volume: int
    colors: list[WadaColor]


class Palette:
    def __init__(self, colors: list[WadaColor], combinations: dict[tuple[int, int], Combination]):
        self.colors = colors
        self.combinations = combinations  # key: (volume, combination id)

    def get_color(self, color_id: int) -> WadaColor | None:
        return self.colors[color_id] if 0 <= color_id < len(self.colors) else None

    def get_combination(self, volume: int, combo_id: int) -> Combination | None:
        return self.combinations.get((volume, combo_id))

    def combinations_with(self, color_id: int, volume: int = 1) -> list[Combination]:
        color = self.get_color(color_id)
        if color is None:
            return []
        return [self.combinations[(volume, cid)] for cid in color.combination_ids]


def _load_volume(path: Path, volume: int):
    raw = json.loads(path.read_text(encoding="utf-8"))

    colors = [
        WadaColor(
            id=i,
            name=c["name"],
            hex=c["hex"],
            rgb=tuple(c["rgb"]),
            cmyk=tuple(c["cmyk"]),
            swatch=c["swatch"],
            combination_ids=sorted(c["combinations"]),
        )
        for i, c in enumerate(raw)
    ]

    # Rebuild combinations: group colors by the combination numbers they list
    grouped: dict[int, list[WadaColor]] = defaultdict(list)
    for color in colors:
        for cid in color.combination_ids:
            grouped[cid].append(color)

    combinations = {
        (volume, cid): Combination(id=cid, volume=volume, colors=members)
        for cid, members in sorted(grouped.items())
    }
    return colors, combinations


@lru_cache
def get_palette() -> Palette:
    colors, combinations = _load_volume(DATA_DIR / "wada_v1.json", volume=1)
    return Palette(colors, combinations)