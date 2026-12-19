"""Low-level reading of GTA IV / Episodes from Liberty City PC save files.

Layout, as worked out from real saves (see notebooks/):

* bytes 0-15   : file header (the ASCII tag "SAVE" sits at bytes 12-15)
* bytes 16-143 : the save's title, UTF-16LE, null-terminated ("Story Complete")
* then a run of chunks, each starting with the ASCII marker b"BLOCK"
  followed by a 4-byte little-endian size that counts the whole chunk
  (marker and size field included).

The career statistics live in the chunk whose size is 5953 bytes. Inside it,
after the 9-byte chunk header, come 26 four-byte words of preamble and then
one four-byte slot per statistic ID. IDs 0-252 are 32-bit floats, IDs 253 and
up are 32-bit unsigned integers (rule documented on the GTAMods wiki).

Only PC saves are covered, and only these were tested: GTA IV, The Lost and
Damned and The Ballad of Gay Tony, run on macOS through CrossOver.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

BLOCK_MARKER = b"BLOCK"
BLOCK_HEADER_SIZE = 9          # 5-byte marker + 4-byte size
STATS_BLOCK_SIZE = 5953        # size field of the statistics chunk
STATS_PREAMBLE_WORDS = 26      # 4-byte words before stat ID 0
LAST_FLOAT_ID = 252            # IDs <= 252 are float32, the rest uint32
N_STATS = 503                  # IDs 0..502
TITLE_OFFSET, TITLE_BYTES = 16, 128


@dataclass(frozen=True)
class Block:
    offset: int   # where b"BLOCK" starts in the file
    size: int     # value of the size field (whole chunk, header included)

    @property
    def payload_offset(self) -> int:
        return self.offset + BLOCK_HEADER_SIZE


def read_title(data: bytes) -> str:
    """Return the save title shown in the game's load menu."""
    raw = data[TITLE_OFFSET:TITLE_OFFSET + TITLE_BYTES]
    return raw.decode("utf-16-le", errors="ignore").split("\x00")[0]


def detect_episode(title: str) -> str:
    """'TLAD', 'TBoGT' or 'IV', from the title prefix the game writes."""
    t = title.strip().lower()
    if t.startswith("tlad"):
        return "TLAD"
    if t.startswith("tbogt"):
        return "TBoGT"
    return "IV"


def iter_blocks(data: bytes) -> list[Block]:
    """Walk the file chunk by chunk, using each size field to jump to the next."""
    blocks, pos = [], 0
    while True:
        start = data.find(BLOCK_MARKER, pos)
        if start < 0:
            return blocks
        (size,) = struct.unpack_from("<I", data, start + len(BLOCK_MARKER))
        blocks.append(Block(start, size))
        # A sane size lets us skip the payload (which may contain the bytes
        # "BLOCK" by chance); a broken one falls back to scanning on.
        pos = start + (size if BLOCK_HEADER_SIZE < size < len(data) else BLOCK_HEADER_SIZE)


def find_stats_block(data: bytes) -> Block:
    for block in iter_blocks(data):
        if block.size == STATS_BLOCK_SIZE:
            return block
    raise ValueError(
        f"no {STATS_BLOCK_SIZE}-byte statistics block found; "
        "this may not be a GTA IV PC save, or the format differs"
    )


def stat_offset(block: Block, stat_id: int) -> int:
    """Absolute file offset of one statistic's 4-byte slot."""
    if not 0 <= stat_id < N_STATS:
        raise ValueError(f"stat_id must be 0..{N_STATS - 1}, got {stat_id}")
    return block.payload_offset + 4 * (STATS_PREAMBLE_WORDS + stat_id)


def read_stat(data: bytes, block: Block, stat_id: int) -> float | int:
    fmt = "<f" if stat_id <= LAST_FLOAT_ID else "<I"
    (value,) = struct.unpack_from(fmt, data, stat_offset(block, stat_id))
    return value


def read_all_stats(data: bytes, block: Block) -> dict[int, float | int]:
    return {i: read_stat(data, block, i) for i in range(N_STATS)}


def minimal_save(stats_block: bytes, title: str) -> bytes:
    """Wrap a raw statistics chunk in the smallest file this module can read.

    Real saves are ~2 MB; the repo ships only each save's 5953-byte stats chunk
    (data/stats_blocks/). This rebuilds a file around one for tests and demos:
    header, title, a filler chunk, then the stats chunk.
    """
    if len(stats_block) != STATS_BLOCK_SIZE or not stats_block.startswith(BLOCK_MARKER):
        raise ValueError("expected a raw 5953-byte statistics chunk starting with b'BLOCK'")
    header = b"\x00" * 12 + b"SAVE"
    title_bytes = title.encode("utf-16-le")[:TITLE_BYTES - 2].ljust(TITLE_BYTES, b"\x00")
    filler = BLOCK_MARKER + struct.pack("<I", 16) + b"\x00" * 7
    return header + title_bytes + filler + stats_block


@dataclass
class SaveFile:
    path: Path
    data: bytes

    @classmethod
    def open(cls, path: str | Path) -> "SaveFile":
        path = Path(path)
        return cls(path, path.read_bytes())

    @classmethod
    def from_stats_block(cls, block_path: str | Path, title: str) -> "SaveFile":
        """Load one of the shipped data/stats_blocks/*.bin fixtures."""
        block_path = Path(block_path)
        return cls(block_path, minimal_save(block_path.read_bytes(), title))

    @property
    def title(self) -> str:
        return read_title(self.data)

    @property
    def episode(self) -> str:
        return detect_episode(self.title)

    @property
    def stats_block(self) -> Block:
        return find_stats_block(self.data)

    def stat(self, stat_id: int) -> float | int:
        return read_stat(self.data, self.stats_block, stat_id)

    def stats(self) -> dict[int, float | int]:
        return read_all_stats(self.data, self.stats_block)

    def stats_block_bytes(self) -> bytes:
        """The raw statistics chunk, header included (handy as a test fixture)."""
        b = self.stats_block
        return self.data[b.offset:b.offset + b.size]
