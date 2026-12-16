"""Merge IMDb, TMDB, Wikidata, Kaggle and OMDb into one row per movie."""

from __future__ import annotations

from functools import reduce

import pandas as pd

from movies import config
from movies.ids import normalize_imdb_ids
from movies.io import read_csv, save_dataset
from movies.schema import KEY_COLUMNS

IMDB_FILE = config.RAW / "imdb" / "imdb_20261213.csv"
TMDB_FILE = config.RAW / "tmdb" / "tmdb_20261212.csv"
WIKIDATA_RAW_FILE = config.RAW / "wikidata" / "wikidata_20261213.csv"
WIKIDATA_FILMS_FILE = config.INTERIM / "wikidata_films.csv"
KAGGLE_FILE = config.RAW / "kaggle" / "kaggle_20261214.csv"
KAGGLE_IMDB5000_FILE = config.RAW / "kaggle" / "kaggle_20261214_imdb5000.csv"
OMDB_FILE = config.RAW / "omdb" / "omdb_20261216.csv"
MERGED_FILE = config.MERGED_V0

KEYS = {**KEY_COLUMNS, "kaggle_imdb5000": "movie_imdb_link"}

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
    "kaggle": {
        "runtime": "runtime_min",
        "budget": "budget_usd",
        "revenue": "revenue_usd",
        "production_countries": "countries",
        "vote_average": "tmdb_vote_average",
        "vote_count": "tmdb_vote_count",
        "popularity": "tmdb_popularity",
    },
    "kaggle_imdb5000": {
        "movie_title": "title",
        "title_year": "year",
        "duration": "runtime_min",
        "country": "countries",
        "director_name": "director",
        "gross": "us_gross_usd",
        "imdb_score": "imdb_rating",
        "num_voted_users": "imdb_votes",
    },
    "omdb": {
        "Title": "title",
        "Year": "year",
        "Released": "release_date",
        "Runtime": "runtime_min",
        "Genre": "genres",
        "Director": "director",
        "Actors": "main_actors",
        "Country": "countries",
        "Rated": "content_rating",
        "imdbRating": "imdb_rating",
        "imdbVotes": "imdb_votes",
        "Metascore": "metascore",
        "rating_rotten_tomatoes": "rt_score",
        "BoxOffice": "us_gross_usd",
    },
}

OMDB_NUMBERS = {
    "Year": r"^(\d{4})$",
    "Runtime": r"^(\d+) min$",
    "imdbRating": r"^(\d+(?:\.\d+)?)$",
    "rating_imdb": r"^(\d+(?:\.\d+)?)/10$",
    "imdbVotes": r"^([\d,]+)$",
    "Metascore": r"^(\d+)$",
    "rating_metacritic": r"^(\d+)/100$",
    "rating_rotten_tomatoes": r"^(\d+)%$",
    "BoxOffice": r"^\$([\d,]+)$",
}
OMDB_DATES = {"Released": "%d %b %Y", "DVD": "%d %b %Y"}

KEEP_FIRST_DUPLICATE = {"kaggle", "kaggle_imdb5000"}

USD = "Q4917"
REVENUE_PLACES = {
    "Q13780930": "revenue_worldwide_usd",
    "Q30": "revenue_usa_usd",
    None: "revenue_unspecified_usd",
}
WIKIDATA_AMOUNTS = ["budget_usd", "revenue_worldwide_usd", "revenue_usa_usd", "revenue_unspecified_usd"]
POSITIVE_AMOUNTS = {
    "kaggle": ["budget_usd", "revenue_usd"],
    "kaggle_imdb5000": ["budget", "us_gross_usd"],
}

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
    "title__kaggle",
    "original_title__kaggle",
    "genres__kaggle",
    "title__kaggle_imdb5000",
    "year__kaggle_imdb5000",
    "genres__kaggle_imdb5000",
    "director__kaggle_imdb5000",
    "actor_1_name__kaggle_imdb5000",
    "actor_2_name__kaggle_imdb5000",
    "actor_3_name__kaggle_imdb5000",
]

RUNTIME_ORDER = ["runtime_min__imdb", "runtime_min__tmdb", "runtime_min__kaggle", "runtime_min__kaggle_imdb5000"]
RELEASE_DATE_ORDER = ["release_date__tmdb", "release_date__wikidata", "release_date__kaggle"]


def merged_column(column: str, source: str) -> str:
    return f"{column}__{source}"


def presence_column(source: str) -> str:
    return f"in_{source}"


def stage_source(raw: pd.DataFrame, source: str) -> pd.DataFrame:
    key = KEYS[source]
    ids = normalize_imdb_ids(raw[key])
    staged = raw.drop(columns=[key]).rename(columns=COLUMN_MAPS.get(source, {}))
    staged.insert(0, "imdb_id", ids)
    staged = staged[staged["imdb_id"].notna()]
    if source in KEEP_FIRST_DUPLICATE:
        staged = staged.drop_duplicates("imdb_id", keep="first")
    elif staged["imdb_id"].duplicated().any():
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


def convert_omdb(raw: pd.DataFrame) -> pd.DataFrame:
    converted = raw.copy()
    for column, pattern in OMDB_NUMBERS.items():
        digits = converted[column].str.extract(pattern, expand=False).str.replace(",", "", regex=False)
        numbers = pd.to_numeric(digits, errors="coerce")
        converted[column] = numbers if "." in pattern else numbers.astype("Int64")
    for column, date_format in OMDB_DATES.items():
        dates = pd.to_datetime(converted[column], format=date_format, errors="coerce")
        converted[column] = dates.dt.strftime("%Y-%m-%d")
    return converted


def _first_filled(merged: pd.DataFrame, columns: list[str], positive: bool) -> pd.Series:
    result = pd.Series(pd.NA, index=merged.index, dtype="object")
    for column in columns:
        values = merged[column]
        if positive:
            values = values.where(pd.to_numeric(values, errors="coerce") > 0)
        result = result.fillna(values)
    return result


def combine_duplicates(merged: pd.DataFrame) -> pd.DataFrame:
    runtime = _first_filled(merged, RUNTIME_ORDER + ["runtime_min__omdb"], positive=True)
    release_date = _first_filled(merged, RELEASE_DATE_ORDER + ["release_date__omdb"], positive=False)
    merged.insert(merged.columns.get_loc("runtime_min__imdb"), "runtime_min", runtime)
    merged.insert(merged.columns.get_loc("year__imdb") + 1, "release_date", release_date)
    return merged.drop(columns=RUNTIME_ORDER + RELEASE_DATE_ORDER)


def _ids_with_amount(staged: dict[str, pd.DataFrame]) -> set[str]:
    ids = set(staged["tmdb"]["imdb_id"])
    wiki = staged["wikidata"]
    wiki_columns = [merged_column(c, "wikidata") for c in WIKIDATA_AMOUNTS if merged_column(c, "wikidata") in wiki]
    ids |= set(wiki.loc[wiki[wiki_columns].notna().any(axis=1), "imdb_id"])
    for source, columns in POSITIVE_AMOUNTS.items():
        frame = staged[source]
        amounts = frame[[merged_column(c, source) for c in columns]].apply(pd.to_numeric, errors="coerce")
        ids |= set(frame.loc[(amounts > 0).any(axis=1), "imdb_id"])
    return ids


def build_merged() -> pd.DataFrame:
    films = read_csv(WIKIDATA_FILMS_FILE, dtype=str)
    revenues = wikidata_revenues(read_csv(WIKIDATA_RAW_FILE, dtype=str))

    staged = {
        "imdb": stage_source(read_csv(IMDB_FILE, dtype=str), "imdb"),
        "tmdb": stage_source(read_csv(TMDB_FILE, dtype=str), "tmdb"),
        "wikidata": stage_source(films.merge(revenues, on="imdb_id", how="left"), "wikidata"),
        "kaggle": stage_source(read_csv(KAGGLE_FILE, dtype=str), "kaggle"),
        "kaggle_imdb5000": stage_source(read_csv(KAGGLE_IMDB5000_FILE, dtype=str), "kaggle_imdb5000"),
        "omdb": stage_source(convert_omdb(read_csv(OMDB_FILE, dtype=str)), "omdb"),
    }

    keep = _ids_with_amount(staged) & set(staged["imdb"]["imdb_id"])
    staged = {s: f[f["imdb_id"].isin(keep)] for s, f in staged.items()}
    return combine_duplicates(merge_sources(staged).drop(columns=DROP_COLUMNS))


def main() -> int:
    merged = build_merged()
    path = save_dataset(merged, MERGED_FILE)
    print(f"{len(merged)} films, {merged.shape[1]} colonnes -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
