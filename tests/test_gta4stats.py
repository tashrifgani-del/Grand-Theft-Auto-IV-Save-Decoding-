"""Tests run against the shipped stats-block fixtures, so no full save files are needed."""
from pathlib import Path
import struct

import pytest

from gta4stats import (SaveFile, find_stats_block, iter_blocks, minimal_save,
                       read_title, stat_name, summarize)
from gta4stats.savefile import STATS_BLOCK_SIZE, detect_episode, stat_offset
from gta4stats.statnames import convert, stat_unit

BLOCKS = Path(__file__).resolve().parent.parent / "data" / "stats_blocks"
TITLES = {
    "SGTA412": "Story Complete",
    "SGTA413": "TLAD - TLAD Complete",
    "SGTA414": "TBoGT - TBoGT Complete",
}


def load(name):
    return SaveFile.from_stats_block(BLOCKS / f"{name}.bin", TITLES[name])


# --- file structure -------------------------------------------------------

def test_title_round_trip():
    data = minimal_save((BLOCKS / "SGTA412.bin").read_bytes(), "Story Complete")
    assert read_title(data) == "Story Complete"


def test_block_walk_finds_filler_and_stats_block():
    save = load("SGTA412")
    sizes = [b.size for b in iter_blocks(save.data)]
    assert sizes == [16, STATS_BLOCK_SIZE]
    assert find_stats_block(save.data).size == STATS_BLOCK_SIZE


def test_missing_stats_block_raises():
    with pytest.raises(ValueError):
        find_stats_block(b"\x00" * 200)


def test_stat_offset_rejects_out_of_range():
    save = load("SGTA412")
    with pytest.raises(ValueError):
        stat_offset(save.stats_block, 503)


@pytest.mark.parametrize("title,episode", [
    ("Story Complete", "IV"), ("TLAD - Roman's Holiday", "TLAD"), ("TBoGT - Party's Over", "TBoGT"),
])
def test_episode_from_title(title, episode):
    assert detect_episode(title) == episode


def test_float_and_int_slots():
    # IDs <= 252 are float32, the rest uint32: the same 4 bytes read both ways differ.
    save = load("SGTA412")
    assert isinstance(save.stat(108), float)   # money
    assert isinstance(save.stat(257), int)     # people killed


# --- values checked against the in-game stats screens ----------------------

@pytest.mark.parametrize("name,expected", [
    ("SGTA412", {"character": "Niko", "kills": 653, "missions_passed": 94, "deaths": 0,
                 "headshots": 394, "shots": 14365, "hits": 7331, "run_down": 128, "money": 1006810}),
    ("SGTA413", {"character": "Johnny", "kills": 324, "missions_passed": 23, "missions_failed": 1,
                 "deaths": 1, "run_down": 42, "money": 62396}),
    ("SGTA414", {"character": "Luis", "kills": 487, "missions_passed": 26, "deaths": 0, "run_down": 69}),
])
def test_known_values(name, expected):
    rec = summarize(load(name))
    for key, value in expected.items():
        assert rec[key] == value, key


def test_progress_lives_in_episode_specific_ids():
    assert round(load("SGTA412").stat(0), 2) == 78.67      # IV
    assert load("SGTA413").stat(133) == 75.0               # TLAD
    assert round(load("SGTA414").stat(187), 2) == 81.43    # TBoGT


def test_playing_time_converts_to_hours():
    hours = convert(load("SGTA413").stat(44), stat_unit(44))
    assert hours == pytest.approx(10.247, abs=0.001)       # 10:15 on the in-game screen


# --- names ----------------------------------------------------------------

def test_same_id_means_different_things_per_game():
    assert stat_name(195, "TBoGT") == "Henrique like"
    assert stat_name(124, "TLAD") == "Jim like"
    assert stat_name(124, "IV") == ""                      # unused in IV
    assert stat_name(257, "TLAD") == "People killed"       # shared general stat


def test_relationships_match_screens():
    johnny, luis = load("SGTA413"), load("SGTA414")
    assert (johnny.stat(123), johnny.stat(124)) == (83.0, 73.0)   # Jim respect, like
    assert (luis.stat(195), luis.stat(196)) == (100.0, 50.0)      # Henrique like, respect
