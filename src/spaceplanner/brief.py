"""Brief and area schedule (method sections 1 and 2)."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

from .coords import sqft_to_m2


@dataclass(frozen=True)
class ScheduleLine:
    key: str
    activity: str
    initial_sqft: int
    generous_sqft: int


@dataclass(frozen=True)
class Schedule:
    lines: tuple[ScheduleLine, ...]

    @property
    def initial_total(self) -> int:
        return sum(line.initial_sqft for line in self.lines)

    @property
    def generous_total(self) -> int:
        return sum(line.generous_sqft for line in self.lines)

    def summary(self) -> dict:
        """Totals in both units. Unrounded figures are kept for calculation."""
        return {
            "initialSqFt": self.initial_total,
            "generousSqFt": self.generous_total,
            "initialM2": sqft_to_m2(self.initial_total),
            "generousM2": sqft_to_m2(self.generous_total),
        }


def load_schedule(path: Path) -> Schedule:
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    lines = tuple(ScheduleLine(r["key"], r["activity"], int(r["initial_sqft"]),
                               int(r["generous_sqft"])) for r in rows)
    keys = [line.key for line in lines]
    if len(set(keys)) != len(keys):
        raise ValueError(f"Duplicate schedule keys in {path}")
    for line in lines:
        if line.generous_sqft < line.initial_sqft:
            raise ValueError(f"{line.key}: generous allowance is below the initial one")
    return Schedule(lines)


def load_brief(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))
