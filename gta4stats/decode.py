"""Turn save files into tidy tables."""
from __future__ import annotations

import pandas as pd

from .savefile import SaveFile
from .statnames import convert, natural_unit, stat_name, stat_unit

CHARACTER = {"IV": "Niko", "TLAD": "Johnny", "TBoGT": "Luis"}

# The handful of stats the analysis uses, by ID (same IDs in all three games).
KEY_STATS = {
    "hours_played": 44,
    "money": 108,
    "missions_passed": 253,
    "missions_failed": 254,
    "kills": 257,
    "cheats": 259,
    "days_passed": 260,
    "deaths": 261,
    "run_down": 262,
    "stars_attained": 278,
    "stars_evaded": 279,
    "times_drunk": 283,
    "shots": 287,
    "hits": 288,
    "headshots": 289,
    "melee_kills": 290,
    "armed_kills": 291,
    "busted": 419,
    "saves_made": 420,
}
PROGRESS_ID = {"IV": 0, "TLAD": 133, "TBoGT": 187}


def _as_save(save_or_path) -> SaveFile:
    return save_or_path if isinstance(save_or_path, SaveFile) else SaveFile.open(save_or_path)


def decode_long(save_or_path) -> pd.DataFrame:
    """Every named statistic in one save, one row per stat."""
    save = _as_save(save_or_path)
    ep = save.episode
    rows = []
    for stat_id, raw in save.stats().items():
        name = stat_name(stat_id, ep)
        if not name:
            continue
        unit = stat_unit(stat_id, ep)
        rows.append({
            "file": save.path.name,
            "title": save.title,
            "episode": ep,
            "character": CHARACTER[ep],
            "stat_id": stat_id,
            "stat": name,
            "raw_value": raw,
            "value": convert(raw, unit),
            "unit": natural_unit(unit),
        })
    return pd.DataFrame(rows)


def summarize(save_or_path) -> dict:
    """The key stats of one save as a flat record (one row per character)."""
    save = _as_save(save_or_path)
    ep = save.episode
    rec = {"file": save.path.name, "title": save.title, "episode": ep,
           "character": CHARACTER[ep],
           "progress_pct": round(save.stat(PROGRESS_ID[ep]), 2)}
    for key, stat_id in KEY_STATS.items():
        raw = save.stat(stat_id)
        if key == "hours_played":
            rec[key] = round(convert(raw, stat_unit(stat_id, ep)), 3)
        elif key == "money":
            rec[key] = int(raw)  # stored as a float32 (ID 108 < 253)
        else:
            rec[key] = raw
    return rec


def summarize_many(saves_or_paths) -> pd.DataFrame:
    return pd.DataFrame([summarize(s) for s in saves_or_paths])
