"""Merge IMDb, TMDB and Wikidata into one row per movie."""

from __future__ import annotations

from functools import reduce

import pandas as pd

from movies import config
from movies.ids import normalize_imdb_ids
from movies.io import read_csv, save_dataset
from movies.schema import KEY_COLUMNS, merged_column, presence_column

IMDB_FILE = config.RAW / "imdb" / "imdb_20261213.csv"
TMDB_FILE = config.RAW / "tmdb" / "tmdb_20261212.csv"
WIKIDATA_RAW_FILE = config.RAW / "wikidata" / "wikidata_20261213.csv"
WIKIDATA_FILMS_FILE = config.INTERIM / "wikidata_films.csv"
MERGED_FILE = config.MERGED_V0

COLUMN_MAPS: dict[str, dict[str, str]] = {
    "imdb": {
        "primaryTitle": "title",
        "originalTitle": "original_title",
        "startYear": "year",
        "runtimeMinutes": "runtime_min",
        "genres": "genres",
        "directorNames": "director",
        "averageRating": "imdb_rating",
        "numVotes": "imdb_votes",
    },
    "tmdb": {
        "runtime": "runtime_min",
        "budget": "budget_usd",
        "revenue": "revenue_usd",
        "production_countries": "countries",
        "directors": "director",
        "vote_average": "tmdb_vote_average",
        "vote_count": "tmdb_vote_count",
        "popularity": "tmdb_popularity",
    },
    "wikidata": {},
}

USD = "Q4917"
REVENUE_PLACES = {
    "Q13780930": "revenue_worldwide_usd",
    "Q30": "revenue_usa_usd",
    None: "revenue_unspecified_usd",
}
AMOUNT_COLUMNS = ["budget_usd", "revenue_worldwide_usd", "revenue_usa_usd", "revenue_unspecified_usd"]

DROP_COLUMNS = [
    "titleType__imdb",
    "endYear__imdb",
    "status__tmdb",
    "in_imdb",
    "origin__tmdb",
    "imdb_id_tmdb__tmdb",
    "id__tmdb",
    "collected_at__tmdb",
    "discover_year__tmdb",
    "discover_rank__tmdb",
    "wikidata_id__wikidata",
    "revenue_usd__wikidata",
    "revenue_scope__wikidata",
    "title__tmdb",
    "original_title__tmdb",
    "director__tmdb",
    "genres__tmdb",
    "cast_top5__tmdb",
]


def stage_source(raw: pd.DataFrame, source: str) -> pd.DataFrame:
    key = KEY_COLUMNS[source]
    ids = normalize_imdb_ids(raw[key])
    staged = raw.drop(columns=[key]).rename(columns=COLUMN_MAPS.get(source, {}))
    staged.insert(0, "imdb_id", ids)
    staged = staged[staged["imdb_id"].notna()]
    if staged["imdb_id"].duplicated().any():
        raise ValueError(f"{source} : imdb_id en double")
    return staged.rename(columns={c: merged_column(c, source) for c in staged.columns if c != "imdb_id"})


def merge_sources(staged: dict[str, pd.DataFrame]) -> pd.DataFrame:
    if not staged:
        return pd.DataFrame(columns=["imdb_id", "n_sources"])
    merged = reduce(lambda left, right: left.merge(right, on="imdb_id", how="outer"), staged.values())
    for source, frame in staged.items():
        merged[presence_column(source)] = merged["imdb_id"].isin(frame["imdb_id"])
    merged["n_sources"] = merged[[presence_column(s) for s in staged]].sum(axis=1).astype(int)
    return merged.sort_values("imdb_id").reset_index(drop=True)


def wikidata_revenues(raw: pd.DataFrame) -> pd.DataFrame:
    rows = raw[(raw["measure"] == "revenue") & (raw["unit"] == USD)
               & (raw["rank"] != "DeprecatedRank")].copy()
    rows["column"] = rows["place"].map(lambda p: REVENUE_PLACES.get(p if isinstance(p, str) else None))
    rows = rows[rows["column"].notna()]
    rows["preferred"] = rows["rank"] == "PreferredRank"
    rows["amount_num"] = pd.to_numeric(rows["amount"], errors="coerce")
    rows = rows.sort_values(["preferred", "date", "amount_num"], ascending=False, na_position="last")
    best = rows.drop_duplicates(["imdb_id", "column"])
    return best.pivot(index="imdb_id", columns="column", values="amount").reset_index()


def combine_duplicates(merged: pd.DataFrame) -> pd.DataFrame:
    runtime_tmdb = merged["runtime_min__tmdb"].where(
        pd.to_numeric(merged["runtime_min__tmdb"], errors="coerce") > 0)
    merged.insert(merged.columns.get_loc("runtime_min__imdb"), "runtime_min",
                  merged["runtime_min__imdb"].fillna(runtime_tmdb))
    merged.insert(merged.columns.get_loc("year__imdb") + 1, "release_date",
                  merged["release_date__tmdb"].fillna(merged["release_date__wikidata"]))
    return merged.drop(columns=["runtime_min__imdb", "runtime_min__tmdb",
                                "release_date__tmdb", "release_date__wikidata"])


def build_merged() -> pd.DataFrame:
    imdb = read_csv(IMDB_FILE, dtype=str)
    tmdb = read_csv(TMDB_FILE, dtype=str)
    films = read_csv(WIKIDATA_FILMS_FILE, dtype=str)
    revenues = wikidata_revenues(read_csv(WIKIDATA_RAW_FILE, dtype=str))
    wikidata = films.merge(revenues, on="imdb_id", how="left")

    staged = {
        "imdb": stage_source(imdb, "imdb"),
        "tmdb": stage_source(tmdb, "tmdb"),
        "wikidata": stage_source(wikidata, "wikidata"),
    }

    wiki_amounts = [merged_column(c, "wikidata") for c in AMOUNT_COLUMNS
                    if merged_column(c, "wikidata") in staged["wikidata"]]
    with_amount = set(staged["tmdb"]["imdb_id"]) | set(
        staged["wikidata"].loc[staged["wikidata"][wiki_amounts].notna().any(axis=1), "imdb_id"])
    keep = with_amount & set(staged["imdb"]["imdb_id"])

    staged = {s: f[f["imdb_id"].isin(keep)] for s, f in staged.items()}
    return combine_duplicates(merge_sources(staged).drop(columns=DROP_COLUMNS))


def main() -> int:
    merged = build_merged()
    path = save_dataset(merged, MERGED_FILE)
    print(f"{len(merged)} films, {merged.shape[1]} colonnes -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
