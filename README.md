# GTA IV save decoding

Reads the career statistics out of **GTA IV and Episodes from Liberty City** PC save files (*The Lost and Damned*, *The Ballad of Gay Tony*). It turns them into pandas tables and uses them for a small playstyle analysis.

There's no official documentation of the save format. The decoder was worked out from the raw bytes by finding numbers already known from the in-game stats screen. Each step is explained in the notebook.

| | Niko (IV) | Johnny (TLAD) | Luis (TBoGT) |
|---|---:|---:|---:|
| Progress | 78.67% | 75.00% | 81.43% |
| Hours played | 62.9 | 10.2 | 20.5 |
| Missions passed | 94 | 23 | 26 |
| People killed | 653 | 324 | 487 |
| Kills per hour | 10.4 | 31.6 | 23.8 |
| Accuracy | 51.0% | 55.5% | 40.5% |
| Deaths | 0 | 1 | 0 |

## What's in here

| Path | What it is |
|---|---|
| `gta4stats/` | The decoder package: byte reading uses only the standard library, tables use pandas |
| `gta4stats/stat_names.csv` | Names for all 503 stat IDs in each game, from GTAMods |
| `notebooks/gta4_save_analytics.ipynb` | The walkthrough: bytes → numbers → validation → features → k-means |
| `tests/` | 15 pytest tests against known values |
| `data/stats_blocks/` | The 5953-byte statistics chunk from four saves (test fixtures) |
| `data/gta4_characters.csv` | One row per character, key stats |
| `data/gta4_all_stats_long.csv` | Every named stat from each save, long format |
| `data/gta5_characters_from_screens.csv` | GTA V stats typed in by hand from the in-game screens |

The full save files (~2 MB each) aren't in the repo. Only their statistics chunks are.

## The format in short

```
bytes 0-15     header, "SAVE" at bytes 12-15
bytes 16-143   save title, UTF-16LE ("Story Complete", "TLAD - TLAD Complete", ...)
then           32 chunks, each: b"BLOCK" + uint32 size (whole chunk) + payload
```

* The career stats live in the chunk of **5953 bytes**. The layout is the same in all three games.
* Stat *i* sits at `chunk start + 9 + 4 × (26 + i)`.
* IDs 0–252 are little-endian float32; IDs 253–502 are uint32.
* Times are in milliseconds. Distances are stored as miles × 1669.74.
* IDs 40–120 and 253–502 mean the same thing in every game. The rest are reused: friendships in IV, the Lost brothers in TLAD, per-mission medal stats in TBoGT. Game progress is ID 0 in IV, 133 in TLAD and 187 in TBoGT.

## Use it

```bash
pip install -e ".[notebook,dev]"

# summary table for one or more saves
gta4stats path/to/SGTA412 path/to/SGTA413 path/to/SGTA414

# every named stat, saved as CSV
gta4stats path/to/SGTA4* --all --csv all_stats.csv

pytest
```

```python
from gta4stats import SaveFile, decode_long, summarize

save = SaveFile.open("SGTA412")
save.episode            # 'IV'
save.stat(257)          # 653  (people killed)
summarize(save)         # dict of key stats, hours and money converted
decode_long(save)       # DataFrame: one row per named stat
```

The Complete Edition keeps saves in `Documents/Rockstar Games/GTA IV/Profiles/<id>/` (where this repo's came from), named `SGTA4xx`. Older releases used a `savegames` folder under `AppData\Local\Rockstar Games\GTA IV\`.

## Findings and open questions

* **Validated:** every value checked against the in-game screens (money, kills, missions, shots, hits, headshots, run-downs) matches exactly, except the two below.
* **Explained:** playing time on screen is always a few seconds higher (43, 20, 7 s), because the clock keeps running after a save is loaded.
* **Open:** Luis's money is $231,403 in the save but showed $239,047 on screen.
* **Open:** "Stars evaded" is higher than "stars attained" for Niko (151 vs 146) and Johnny (39 vs 28), so at least one of those labels is misleading.
* **Open:** "Made from missions" rose by $22,453 between two saves with no mission passed.
* **Open:** the 26-word preamble at the start of the stats chunk isn't understood.
* **Clustering:** across six characters (adding GTA V's three), Niko, Michael and Franklin always group together, as do Luis and Trevor. Johnny switches sides depending on whether accuracy is standardised within each game. Six points is a case study, not a dataset.

## GTA V

GTA V's PC saves are encrypted, so they aren't decoded here. Its numbers come from the in-game stats screens.

## Credits

Stat IDs and names: GTAMods wiki, [List of statistics (GTA4)](https://gtamods.com/wiki/List_of_statistics_(GTA4)). The decoder and analysis are original. Grand Theft Auto is a trademark of Take-Two Interactive; this project isn't affiliated with Rockstar Games.

## License

MIT
