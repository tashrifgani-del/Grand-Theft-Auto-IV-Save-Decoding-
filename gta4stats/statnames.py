"""Statistic names and units, from the GTAMods 'List of statistics (GTA4)' table.

https://gtamods.com/wiki/List_of_statistics_(GTA4)

The three games share one list of 503 IDs but not one meaning for every ID:
- IDs 40-120 and 253-502 are general stats (playing time, money, kills ...)
  shared by all three, unless an episode gives the ID its own meaning;
- IDs 0-39 and 121-252 mean different things per game (Niko's friends in IV,
  Jim and Terry in TLAD, per-mission medals in TBoGT).
"""
from __future__ import annotations

import csv
from functools import lru_cache
from importlib import resources

MILES_SCALE = 1669.74   # distances in miles are stored as miles * 1669.74
SHARED_RANGES = (range(40, 121), range(253, 503))
EPISODE_COLUMN = {"IV": "iv", "TLAD": "tlad", "TBoGT": "tbogt"}


@lru_cache(maxsize=1)
def _table() -> dict[int, dict[str, str]]:
    with resources.files(__package__).joinpath("stat_names.csv").open(newline="") as f:
        return {int(row["id"]): row for row in csv.DictReader(f)}


def _is_shared(stat_id: int) -> bool:
    return any(stat_id in r for r in SHARED_RANGES)


def stat_name(stat_id: int, episode: str = "IV") -> str:
    """Human-readable name of a stat for the given game ('' if unused/unknown)."""
    row = _table()[stat_id]
    own = row[EPISODE_COLUMN[episode]]
    if own:
        return own
    return row["iv"] if episode != "IV" and _is_shared(stat_id) else ""


def stat_unit(stat_id: int, episode: str = "IV") -> str:
    """Storage unit: 'ms', 'miles*1669.74', '$', '%' or ''."""
    row = _table()[stat_id]
    if episode != "IV" and row[EPISODE_COLUMN[episode]]:
        return ""  # the episode re-uses this ID for something else
    return row["iv_unit"]


def convert(value: float | int, unit: str) -> float | int:
    """Turn a stored value into a natural one: ms -> hours, scaled miles -> miles."""
    if unit == "ms":
        return value / 3_600_000
    if unit == "miles*1669.74":
        return value / MILES_SCALE
    return value


def natural_unit(unit: str) -> str:
    return {"ms": "hours", "miles*1669.74": "miles"}.get(unit, unit)
