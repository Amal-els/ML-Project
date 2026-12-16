"""Tests des fonctions de nettoyage (P3), sur de petits exemples écrits à la main."""

import numpy as np
import pandas as pd

from movies import cleaning
from movies.schema import COLUMN_NAMES


# --- Formats ---------------------------------------------------------------------


def test_parse_multi_reads_every_source_format():
    assert cleaning.parse_multi('["Action", "Drama"]') == ["Action", "Drama"]  # TMDB (JSON)
    assert cleaning.parse_multi("[{'id': 28, 'name': 'Action'}]") == ["Action"]  # Kaggle
    assert cleaning.parse_multi("Action,Drama", sep=",") == ["Action", "Drama"]  # IMDb
    assert cleaning.parse_multi(" Action | Drama |Action") == ["Action", "Drama"]  # espaces, doublon


def test_parse_multi_empty_means_missing():
    for empty in (None, np.nan, pd.NA, "", "[]", "  "):
        assert cleaning.parse_multi(empty) == []


def test_to_multi_produces_contract_format():
    raw = pd.Series(['["Action", "Science Fiction"]', "[]", None, '["AC|DC"]'])
    out = cleaning.to_multi(raw)
    assert out[0] == "Action|Science Fiction"
    assert pd.isna(out[1]) and pd.isna(out[2])  # liste vide = manquant (C5)
    assert out[3] == "AC/DC"  # un « | » dans un nom ne crée pas de faux séparateur


# --- Manquants et aberrants -----------------------------------------------------


def test_zero_and_negative_become_missing():
    out = cleaning.nonpositive_to_missing(pd.Series([0, -5, 120, None]))
    assert out.isna().tolist() == [True, True, False, True]
    assert out[2] == 120


def test_below_threshold_becomes_missing_but_keeps_large_values():
    out = cleaning.below_to_missing(pd.Series([2.0, 999.0, 1000.0, np.nan]), 1000)
    assert out.isna().tolist() == [True, True, False, True]


# --- Dates -------------------------------------------------------------------------


def test_release_month_optionally_ignores_january_first():
    dates = pd.Series(["2010-01-01", "2010-07-16", None])
    assert cleaning.release_month(dates).tolist()[:2] == [1, 7]
    strict = cleaning.release_month(dates, jan_first_as_missing=True)
    assert pd.isna(strict[0]) and strict[1] == 7 and pd.isna(strict[2])


# --- Conflits ------------------------------------------------------------------------


def merged_example():
    return pd.DataFrame({
        "imdb_id": ["tt0000001", "tt0000002", "tt0000003"],
        "budget_usd__kaggle": [10.0, np.nan, 30.0],
        "budget_usd__tmdb": [12.0, 20.0, 30.0],
        "budget_usd__wikidata": [np.nan, np.nan, 31.0],
    })


def test_coalesce_follows_priority_and_records_origin():
    value, origin = cleaning.coalesce(merged_example(), "budget_usd", ["tmdb", "kaggle"])
    assert value.tolist() == [12.0, 20.0, 30.0]
    assert origin.tolist() == ["tmdb", "tmdb", "tmdb"]
    value, origin = cleaning.coalesce(merged_example(), "budget_usd", ["kaggle", "tmdb"])
    assert value.tolist() == [10.0, 20.0, 30.0]
    assert origin.tolist() == ["kaggle", "tmdb", "kaggle"]


def test_conflict_table_counts_disagreements():
    table = cleaning.conflict_table(merged_example(), "budget_usd", rel_tol=0.10)
    kaggle_tmdb = table[(table.source_a == "kaggle") & (table.source_b == "tmdb")].iloc[0]
    assert kaggle_tmdb.films_dans_les_deux == 2
    assert kaggle_tmdb.desaccords == 1  # 10 contre 12 : écart de 17 % > 10 %
    assert len(table) == 3  # kaggle-tmdb, kaggle-wikidata, tmdb-wikidata


# --- Encodage -----------------------------------------------------------------------


def test_multi_hot_unknown_stays_unknown():
    genres = pd.Series(["Action|Drama", "Drama", None])
    out = cleaning.multi_hot(genres, "genre")
    assert set(out.columns) == {"genre_action", "genre_drama"}
    assert out.loc[0].tolist() == [1, 1]
    assert out.loc[1, "genre_action"] == 0
    assert out.loc[2].isna().all()  # genre inconnu : pas « 0 = pas d'action »


def test_top_categories_groups_rare_values():
    langs = pd.Series(["en", "en", "fr", "fr", "ja", None])
    out = cleaning.top_categories(langs, k=2)
    assert out.tolist()[:5] == ["en", "en", "fr", "fr", "other"]
    assert pd.isna(out[5])


# --- Contrôle et correspondance TMDB --------------------------------------------------


def test_n_changed_counts_new_missing_and_modified_values():
    before = pd.Series([0.0, 5.0, np.nan, 7.0])
    after = pd.Series([np.nan, 5.0, np.nan, 8.0])
    assert cleaning.n_changed(before, after) == 2


def test_tmdb_mapping_targets_canonical_columns():
    from movies.collect.tmdb import RAW_COLUMNS, RAW_TO_CANONICAL

    assert set(RAW_TO_CANONICAL) <= set(RAW_COLUMNS)
    assert set(RAW_TO_CANONICAL.values()) <= set(COLUMN_NAMES)


# --- Désaccord entre sources et seuil de manquants --------------------------------


def test_source_disagreement_flags_ratio_above_limit():
    df = pd.DataFrame({
        "budget_usd__tmdb": [600e6, 100e6, 100e6, 0.0, np.nan],
        "budget_usd__wikidata": [200e6, 90e6, np.nan, 5e6, 5e6],
        "budget_usd__kaggle": [np.nan, 300e6, np.nan, np.nan, np.nan],
    })
    flags = cleaning.source_disagreement(df, "budget_usd", max_ratio=2)
    # rapport 3 ; rapport 300/90 ; une seule source ; le 0 ne compte pas ; une seule source
    assert flags.tolist() == [True, True, False, False, False]


def test_columns_above_missing_respects_threshold_and_protect():
    df = pd.DataFrame({"a": [1, 2, 3, 4], "b": [1, None, None, None], "c": [None] * 4})
    assert cleaning.columns_above_missing(df, 0.65) == ["b", "c"]
    assert cleaning.columns_above_missing(df, 0.65, protect=["c"]) == ["b"]
    assert cleaning.columns_above_missing(df, 0.80) == ["c"]
