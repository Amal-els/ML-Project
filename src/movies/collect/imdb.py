"""Download IMDb dumps and build a one-row-per-movie extract."""

from __future__ import annotations

import argparse
import csv
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from movies import config
from movies.io import save_dataset, raw_path
from movies.schema import MISSING_TOKENS, MULTI_VALUE_SEP

BASE_URL = "https://datasets.imdbws.com/"
FILES = ("title.basics.tsv.gz", "title.ratings.tsv.gz", "title.crew.tsv.gz", "name.basics.tsv.gz",
         "title.akas.tsv.gz", "title.episode.tsv.gz", "title.principals.tsv.gz")
FULL_DIR = config.RAW / "imdb" / "full"

CHUNK_ROWS = 500_000
CAST_CATEGORIES = ("actor", "actress", "self")
CAST_SIZE = 3
CREW_COLUMNS = {
    "producer": "producerNames",
    "composer": "composerNames",
    "cinematographer": "cinematographerNames",
    "editor": "editorNames",
}

TSV_OPTIONS = {
    "sep": "\t",
    "dtype": str,
    "na_values": list(MISSING_TOKENS),
    "keep_default_na": True,
    "quoting": csv.QUOTE_NONE,
    "encoding": "utf-8",
}


def download(dest: Path = FULL_DIR, files: tuple[str, ...] = FILES,
             force: bool = False) -> list[Path]:
    dest.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in files:
        path = dest / name
        paths.append(path)
        if path.exists() and not force:
            print(f"déjà présent : {path.name}")
            continue
        part = path.with_name(path.name + ".part")
        with requests.get(BASE_URL + name, stream=True, timeout=60) as response:
            response.raise_for_status()
            total = int(response.headers.get("content-length", 0))
            done = 0
            with open(part, "wb") as out:
                for block in response.iter_content(chunk_size=1 << 20):
                    out.write(block)
                    done += len(block)
                    if total:
                        print(f"\r{name} : {done / total:6.1%}", end="", flush=True)
        part.replace(path)
        print(f"\r{name} : {done / 1e6:.0f} Mo   ")
    return paths


def _read_chunks(path: Path, usecols: list[str] | None = None) -> Iterator[pd.DataFrame]:
    return pd.read_csv(path, usecols=usecols, chunksize=CHUNK_ROWS, **TSV_OPTIONS)


def _person_names(full_dir: Path, nconsts: set[str]) -> dict[str, str]:
    names: dict[str, str] = {}
    for chunk in _read_chunks(full_dir / "name.basics.tsv.gz", ["nconst", "primaryName"]):
        chunk = chunk[chunk["nconst"].isin(nconsts) & chunk["primaryName"].notna()]
        names.update(zip(chunk["nconst"], chunk["primaryName"]))
    return names


def _principals(full_dir: Path, movie_ids: set[str]) -> pd.DataFrame:
    wanted = set(CAST_CATEGORIES) | set(CREW_COLUMNS)
    rows = pd.concat(
        chunk[chunk["tconst"].isin(movie_ids) & chunk["category"].isin(wanted)]
        for chunk in _read_chunks(full_dir / "title.principals.tsv.gz",
                                  ["tconst", "ordering", "nconst", "category"])
    )
    rows["ordering"] = rows["ordering"].astype(int)
    return rows.sort_values(["tconst", "ordering"])


def _join_names(ids: object, names: dict[str, str]) -> str | None:
    if not isinstance(ids, list):
        return None
    return MULTI_VALUE_SEP.join(names[n] for n in ids if n in names) or None


def extract_movies(full_dir: Path = FULL_DIR) -> pd.DataFrame:
    basics = pd.concat(
        chunk[chunk["titleType"] == "movie"]
        for chunk in _read_chunks(full_dir / "title.basics.tsv.gz")
    )
    movie_ids = set(basics["tconst"])

    ratings = pd.read_csv(full_dir / "title.ratings.tsv.gz", **TSV_OPTIONS)
    crew = pd.concat(
        chunk[chunk["tconst"].isin(movie_ids)]
        for chunk in _read_chunks(full_dir / "title.crew.tsv.gz")
    )
    movies = (basics.merge(ratings, on="tconst", how="left", validate="one_to_one")
                    .merge(crew, on="tconst", how="left", validate="one_to_one"))

    principals = _principals(full_dir, movie_ids)
    cast = principals[principals["category"].isin(CAST_CATEGORIES)]
    cast_ids = cast.groupby("tconst")["nconst"].apply(lambda s: list(s.head(CAST_SIZE)))
    crew_ids = {
        column: principals[principals["category"] == category]
                .groupby("tconst")["nconst"].apply(list)
        for category, column in CREW_COLUMNS.items()
    }

    director_ids = movies["directors"].str.split(",")
    writer_ids = movies["writers"].str.split(",")
    needed = {n for ids in pd.concat([director_ids, writer_ids]).dropna() for n in ids}
    needed |= set(principals["nconst"])
    names = _person_names(full_dir, needed)

    movies["directorNames"] = director_ids.map(lambda ids: _join_names(ids, names))
    movies["writerNames"] = writer_ids.map(lambda ids: _join_names(ids, names))
    movies["castNames"] = movies["tconst"].map(cast_ids).map(lambda ids: _join_names(ids, names))
    for column, ids_by_movie in crew_ids.items():
        movies[column] = movies["tconst"].map(ids_by_movie).map(lambda ids: _join_names(ids, names))
    return movies.reset_index(drop=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Download IMDb dumps and build the movie extract.")
    parser.add_argument("--force", action="store_true", help="download the dumps again")
    parser.add_argument("--skip-download", action="store_true",
                        help="use the dumps already in data/raw/imdb/full/")
    args = parser.parse_args(argv)

    if not args.skip_download:
        download(force=args.force)
    movies = extract_movies()
    path = save_dataset(movies, raw_path("imdb", date.today()))
    print(f"{len(movies)} films, {movies.shape[1]} colonnes -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
