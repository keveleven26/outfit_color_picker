import json
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
from pydantic import BaseModel

from app.services.colors import delta_e, hex_to_lab

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
HEX_PATTERN = re.compile(r"^#?[0-9a-fA-F]{6}$")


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


class ColorMatch(BaseModel):
    color: WadaColor
    delta_e: float


class Palette:
    def __init__(self, colors: list[WadaColor], combinations: dict[tuple[int, int], Combination]):
        self.colors = colors
        self.combinations = combinations  # key: (volume, combination id)
        # Computed with hex_to_lab rather than read from the JSON, whose lab values
        # differ by up to 7.7 delta E, so palette and query colors are comparable.
        self._labs = hex_to_lab([c.hex for c in colors])

    def get_color(self, color_id: int) -> WadaColor | None:
        return self.colors[color_id] if 0 <= color_id < len(self.colors) else None

    def get_combination(self, volume: int, combo_id: int) -> Combination | None:
        return self.combinations.get((volume, combo_id))

    def combinations_with(self, color_id: int, volume: int = 1) -> list[Combination]:
        color = self.get_color(color_id)
        if color is None:
            return []
        return [self.combinations[(volume, cid)] for cid in color.combination_ids]

    def nearest_colors(self, hex: str, n: int = 3) -> list[ColorMatch]:
        """Return the n palette colors closest to hex (CIEDE2000), nearest first."""
        if not HEX_PATTERN.fullmatch(hex):
            raise ValueError(f"Expected a 6-digit hex color, got {hex!r}")
        if n < 1:
            raise ValueError("n must be at least 1")
        distances = delta_e(hex_to_lab(hex), self._labs)
        order = np.argsort(distances, kind="stable")[:n]
        return [ColorMatch(color=self.colors[i], delta_e=distances[i]) for i in order]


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