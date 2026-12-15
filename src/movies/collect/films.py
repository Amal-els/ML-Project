"""Shared helpers for collectors that work from the merged film list."""

from __future__ import annotations

import argparse
import csv
import time
from collections import deque
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

from movies import config
from movies.io import load_merged, read_csv
from movies.track_record import film_facts

WINDOWS = (7, 30, 90)
LONG_PAUSE_S = 1800
MAX_LONG_PAUSE_S = 10800
USER_AGENT = "movies-success-student-project/0.1 (educational data mining project)"


def targets(limit: int | None = None, ids: list[str] | None = None) -> pd.DataFrame:
    merged = load_merged()
    films = pd.DataFrame({
        "imdb_id": merged["imdb_id"],
        "title": merged["title__imdb"],
        "year": pd.to_numeric(merged["year__imdb"], errors="coerce").astype("Int64"),
        "release_date": pd.to_datetime(merged["release_date"], errors="coerce"),
    })
    facts = film_facts(merged)
    films["has_money"] = (facts["budget"].notna() & facts["revenue"].notna()).values
    if ids:
        films = films[films["imdb_id"].isin(ids)]
    films = films[films["release_date"].notna()]
    films = films.sort_values(["has_money", "release_date"], ascending=False).reset_index(drop=True)
    return films.head(limit) if limit else films


def output_path(source: str, collected_on: date | None = None) -> Path:
    stamp = (collected_on or date.today()).strftime("%Y%m%d")
    return config.RAW / source / f"{source}_{stamp}.csv"


def progress_path(source: str) -> Path:
    return config.RAW / source / f"{source}_progress.csv"


class Progress:
    def __init__(self, source: str, columns: list[str]):
        self.path = progress_path(source)
        self.columns = columns
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.done = set()
        if self.path.exists():
            saved = read_csv(self.path, dtype=str)
            if list(saved.columns) != columns:
                saved.reindex(columns=columns).to_csv(self.path, index=False)
            self.done = set(saved["imdb_id"])

    def add(self, row: dict) -> None:
        new_file = not self.path.exists()
        with self.path.open("a", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=self.columns, extrasaction="ignore")
            if new_file:
                writer.writeheader()
            writer.writerow(row)
        self.done.add(row["imdb_id"])

    def finish(self, source: str) -> Path:
        path = output_path(source)
        read_csv(self.path, dtype=str).drop_duplicates("imdb_id", keep="last").to_csv(path, index=False)
        return path


class Eta:
    def __init__(self, label: str, total: int, recent: int = 50):
        self.label = label
        self.total = total
        self.start = time.monotonic()
        self.times = deque([self.start], maxlen=recent + 1)

    def reset(self) -> None:
        self.times.clear()
        self.times.append(time.monotonic())

    def show(self, done: int) -> None:
        now = time.monotonic()
        self.times.append(now)
        per_item = (self.times[-1] - self.times[0]) / max(len(self.times) - 1, 1)
        left = per_item * (self.total - done)
        finish = (datetime.now() + timedelta(seconds=left)).strftime("%a %H:%M")
        hours, minutes = divmod(int(left // 60), 60)
        print(f"\r{self.label} {done}/{self.total} ({done / self.total:.1%}) | {per_item:.1f} s per film"
              f" | {hours} h {minutes:02d} min left | ends about {finish}   ", end="", flush=True)


def long_pause(level: int, eta: "Eta | None" = None) -> None:
    wait = min(LONG_PAUSE_S * 2 ** level, MAX_LONG_PAUSE_S)
    resume = (datetime.now() + timedelta(seconds=wait)).strftime("%a %H:%M")
    print(f"\nblocked by the server: pausing {wait // 60} min, resuming automatically about {resume}")
    time.sleep(wait)
    if eta:
        eta.reset()


def parser(description: str) -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(description=description)
    cli.add_argument("--limit", type=int, help="only the first N films")
    cli.add_argument("--ids", nargs="+", help="only these imdb_id values")
    return cli
