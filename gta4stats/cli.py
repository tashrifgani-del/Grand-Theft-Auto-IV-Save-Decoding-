"""Command line: decode GTA IV save files.

    gta4stats SGTA412                      # key stats, readable
    gta4stats SGTA412 SGTA413 --csv out.csv  # key stats of several saves to CSV
    gta4stats SGTA412 --all --csv all.csv  # every named statistic, long format
"""
from __future__ import annotations

import argparse
import sys

import pandas as pd

from .decode import decode_long, summarize_many


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="gta4stats", description="Decode GTA IV / EFLC PC save statistics.")
    p.add_argument("saves", nargs="+", help="save files, e.g. SGTA412")
    p.add_argument("--all", action="store_true", help="every named statistic (long format)")
    p.add_argument("--csv", metavar="PATH", help="write a CSV instead of printing")
    args = p.parse_args(argv)

    try:
        if args.all:
            df = pd.concat([decode_long(s) for s in args.saves], ignore_index=True)
        else:
            df = summarize_many(args.saves)
    except (OSError, ValueError) as e:
        print(f"gta4stats: {e}", file=sys.stderr)
        return 1

    if args.csv:
        df.to_csv(args.csv, index=False)
        print(f"wrote {len(df)} rows to {args.csv}")
    else:
        with pd.option_context("display.max_rows", None, "display.width", 120):
            print(df.T.to_string(header=False) if not args.all else df.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
