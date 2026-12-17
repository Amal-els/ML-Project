"""Compute past-success features per film from earlier films of the same people."""

from __future__ import annotations

import numpy as np
import pandas as pd

from movies import config
from movies.io import load_merged, save_dataset
from movies.schema import SUCCESS_ROI_THRESHOLD

OUTPUT = config.INTERIM / "track_record_features.csv"

ROLES = {
    "director": ("directors__imdb", ","),
    "writer": ("writers__imdb", ","),
    "cast": ("castNames__imdb", "|"),
    "producer": ("producerNames__imdb", "|"),
    "composer": ("composerNames__imdb", "|"),
    "collection": ("belongs_to_collection__tmdb", None),
}
METRICS = ["revenue", "roi", "success", "rating"]
REVENUE_ORDER = ["revenue_usd__tmdb", "revenue_worldwide_usd__wikidata", "revenue_usd__kaggle",
                 "revenue_unspecified_usd__wikidata"]
BUDGET_ORDER = ["budget_usd__tmdb", "budget_usd__wikidata", "budget_usd__kaggle"]
COMPETITION_DAYS = 3


def _first_positive(merged: pd.DataFrame, columns: list[str]) -> pd.Series:
    result = pd.Series(np.nan, index=merged.index)
    for column in columns:
        values = pd.to_numeric(merged[column], errors="coerce")
        result = result.fillna(values.where(values > 0))
    return result


def film_facts(merged: pd.DataFrame) -> pd.DataFrame:
    facts = pd.DataFrame({
        "imdb_id": merged["imdb_id"],
        "date": pd.to_datetime(merged["release_date"], errors="coerce"),
        "revenue": _first_positive(merged, REVENUE_ORDER),
        "budget": _first_positive(merged, BUDGET_ORDER),
        "rating": pd.to_numeric(merged["imdb_rating__imdb"], errors="coerce"),
    })
    facts["roi"] = facts["revenue"] / facts["budget"]
    facts["success"] = (facts["roi"] >= SUCCESS_ROI_THRESHOLD).astype(float).where(facts["roi"].notna())
    return facts


def role_features(merged: pd.DataFrame, facts: pd.DataFrame, role: str) -> pd.DataFrame:
    column, separator = ROLES[role]
    people = merged[column].astype("string")
    people = people.str.split(separator) if separator else people.map(lambda v: [v] if pd.notna(v) else [])
    long = facts.assign(person=people.values).explode("person")
    long = long[long["person"].notna() & (long["person"].str.strip() != "") & long["date"].notna()]
    long["person"] = long["person"].str.strip()

    per_day = long.groupby(["person", "date"]).agg(
        films=("imdb_id", "size"),
        **{f"{m}_sum": (m, "sum") for m in METRICS},
        **{f"{m}_count": (m, "count") for m in METRICS},
    ).sort_index()
    prior = per_day.groupby(level="person").cumsum() - per_day
    stats = pd.DataFrame({"prior_films": prior["films"]}, index=prior.index)
    for metric in METRICS:
        stats[f"prior_mean_{metric}"] = prior[f"{metric}_sum"] / prior[f"{metric}_count"].replace(0, np.nan)
    long = long.join(stats, on=["person", "date"])

    per_film = long.groupby("imdb_id").agg(
        prior_films=("prior_films", "max"),
        **{f"prior_mean_{m}": (f"prior_mean_{m}", "mean") for m in METRICS},
    )
    per_film.columns = [f"{role}_{c}" for c in per_film.columns]
    return per_film


def competition(facts: pd.DataFrame) -> pd.DataFrame:
    dated = facts[facts["date"].notna()].sort_values("date")
    days = dated["date"].values.astype("datetime64[D]").astype(np.int64)
    budgets = dated["budget"].fillna(0).to_numpy()
    cumulative = np.concatenate([[0], np.cumsum(budgets)])
    low = np.searchsorted(days, days - COMPETITION_DAYS, side="left")
    high = np.searchsorted(days, days + COMPETITION_DAYS, side="right")
    return pd.DataFrame({
        "competition_films": high - low - 1,
        "competition_budget_usd": cumulative[high] - cumulative[low] - budgets,
    }, index=dated["imdb_id"].values)


def build() -> pd.DataFrame:
    merged = load_merged()
    facts = film_facts(merged)
    features = facts[["imdb_id"]].set_index("imdb_id")
    for role in ROLES:
        features = features.join(role_features(merged, facts, role))
    features = features.join(competition(facts))
    return features.reset_index()


def main() -> int:
    features = build()
    path = save_dataset(features, OUTPUT)
    print(f"{len(features)} films, {features.shape[1]} columns -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
