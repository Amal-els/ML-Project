"""Tests de to_film_table : passage du brut Wikidata (format long) à une ligne par film."""

import pandas as pd
import pytest

from movies.collect.wikidata import (
    FILM_COLUMNS,
    is_franchise_cell,
    major_studio_cell,
    metascore_from_cell,
    mpa_from_cell,
    parse_score,
    rt_from_cell,
    to_film_table,
)

WW, US_PLACE, USD, EUR = "Q13780930", "Q30", "Q4917", "Q4916"
FILM_DEFAULTS = {
    "awards_wins": "3", "awards_nominations": "5", "oscar_wins": "1", "oscar_nominations": "2",
    "distributors": None, "distributors_label": None, "based_on": None, "based_on_label": None,
    "series": None, "series_label": None, "follows": None, "mpa_rating": None,
    "mpa_rating_label": None, "rt_scores": None, "metacritic_scores": None,
    "sitelinks": "40", "release_date_min": "2001-12-19T00:00:00Z", "release_dates_count": "2",
}


def money(film, imdb_id, measure, amount, unit=USD, place=None, date=None,
          rank="NormalRank", **film_values):
    row = {"film": film, "imdb_id": imdb_id, "measure": measure, "amount": str(amount),
           "unit": unit, "place": place, "date": date, "rank": rank}
    return {**row, **FILM_DEFAULTS, **film_values}


def table(rows):
    return to_film_table(pd.DataFrame(rows)).set_index("imdb_id")


# --- Montants ------------------------------------------------------------------


def test_one_row_per_imdb_id_with_canonical_columns():
    out = to_film_table(pd.DataFrame([
        money("Q1", "tt0000001", "budget", 100),
        money("Q1", "tt0000001", "revenue", 300, place=WW),
        money("Q1", "tt0000001", "revenue", 120, place=US_PLACE),
        money("Q2", "tt0000002", "budget", 50),
    ]))
    assert list(out.columns) == list(FILM_COLUMNS)
    assert out["imdb_id"].is_unique and len(out) == 2


def test_budget_preferred_beats_normal_and_range_gives_median():
    out = table([
        money("Q1", "tt0000001", "budget", 100),
        money("Q1", "tt0000001", "budget", 120, rank="PreferredRank"),
        money("Q2", "tt0000002", "budget", 50),  # fourchette 50-60 M
        money("Q2", "tt0000002", "budget", 60),
    ])
    assert out.loc["tt0000001", "budget_usd"] == 120
    assert out.loc["tt0000002", "budget_usd"] == 55


def test_deprecated_and_non_usd_amounts_are_ignored():
    out = table([
        money("Q1", "tt0000001", "budget", 999, rank="DeprecatedRank"),
        money("Q1", "tt0000001", "budget", 80, unit=EUR),
        money("Q1", "tt0000001", "revenue", 500, unit=EUR, place=WW),
    ])
    assert pd.isna(out.loc["tt0000001", "budget_usd"])
    assert pd.isna(out.loc["tt0000001", "revenue_usd"])


def test_revenue_prefers_worldwide_then_unspecified_never_one_country():
    out = table([
        money("Q1", "tt0000001", "revenue", 900, place=US_PLACE),
        money("Q1", "tt0000001", "revenue", 400),  # lieu non précisé
        money("Q1", "tt0000001", "revenue", 700, place=WW),
        money("Q2", "tt0000002", "revenue", 300),
        money("Q2", "tt0000002", "revenue", 250, place=US_PLACE),
        money("Q3", "tt0000003", "revenue", 200, place=US_PLACE),
    ])
    assert out.loc["tt0000001", ["revenue_usd", "revenue_scope"]].tolist() == [700, "worldwide"]
    assert out.loc["tt0000002", ["revenue_usd", "revenue_scope"]].tolist() == [300, "unspecified"]
    assert pd.isna(out.loc["tt0000003", "revenue_usd"])  # seulement les États-Unis


def test_revenue_ties_broken_by_rank_then_date_then_amount():
    out = table([
        money("Q1", "tt0000001", "revenue", 800, place=WW),
        money("Q1", "tt0000001", "revenue", 750, place=WW, rank="PreferredRank"),
        money("Q2", "tt0000002", "revenue", 600, place=WW, date="2019-01-01T00:00:00Z"),
        money("Q2", "tt0000002", "revenue", 650, place=WW, date="2022-06-01T00:00:00Z"),
        money("Q2", "tt0000002", "revenue", 999, place=WW),  # sans date : en dernier
        money("Q3", "tt0000003", "revenue", 100, place=WW),
        money("Q3", "tt0000003", "revenue", 140, place=WW),
    ])
    assert out.loc["tt0000001", "revenue_usd"] == 750
    assert out.loc["tt0000002", "revenue_usd"] == 650
    assert out.loc["tt0000003", "revenue_usd"] == 140


def test_film_with_two_imdb_ids_gets_a_row_for_each():
    out = table([
        money("Q1", "tt0000001", "budget", 100),
        money("Q1", "tt0000009", "budget", 100),
    ])
    assert set(out.index) == {"tt0000001", "tt0000009"}
    assert (out["wikidata_id"] == "Q1").all()


# --- Caractéristiques du film ----------------------------------------------------


def test_film_columns_and_flags():
    out = table([money(
        "Q1", "tt0000001", "budget", 100,
        distributors_label="Netflix|New Line Cinema", based_on="Q208002",
        series_label="BBC's 100 Greatest Films of the 21st Century|The Lord of the Rings",
        follows="Q164963", mpa_rating_label="PG-13|R",
        rt_scores="91%|8.8/10", metacritic_scores="92/100",
    )]).loc["tt0000001"]
    assert out["release_date"] == "2001-12-19"
    assert (out["major_studio"], out["is_adaptation"], out["is_franchise"], out["is_sequel"]) == (1, 1, 1, 1)
    assert out["mpa_rating"] == "PG-13"
    assert (out["rt_score"], out["rt_average"], out["metascore"]) == (91.0, 8.8, 92.0)
    assert (out["oscar_wins"], out["sitelinks"]) == (1, 40)


def test_empty_film_columns_give_zero_flags_and_unknown_studio():
    out = table([money("Q1", "tt0000001", "budget", 100)]).loc["tt0000001"]
    assert (out["is_adaptation"], out["is_franchise"], out["is_sequel"]) == (0, 0, 0)
    assert pd.isna(out["major_studio"])  # aucun distributeur connu : inconnu, pas « non »
    assert pd.isna(out["mpa_rating"]) and pd.isna(out["rt_score"]) and pd.isna(out["metascore"])


# --- Fonctions de lecture ----------------------------------------------------------


@pytest.mark.parametrize("text, expected", [
    ("93%", (93.0, 100.0)), ("8.1/10", (8.1, 10.0)), ("74/100", (74.0, 100.0)),
    ("9.3", (9.3, 10.0)), ("83", (83.0, 100.0)), ("7,3/10", (7.3, 10.0)),
    ("tbd/100", None), ("", None), (None, None),
])
def test_parse_score(text, expected):
    assert parse_score(text) == expected


def test_rt_and_metascore_cells():
    assert rt_from_cell("90%|94%|8.1/10") == (92.0, 8.1)  # médiane des Tomatometer
    assert rt_from_cell("9.3") == (None, 9.3)
    assert rt_from_cell(None) == (None, None)
    assert metascore_from_cell("tbd/100|7,3/10") == 73.0
    assert metascore_from_cell("tbd/100") is None


@pytest.mark.parametrize("cell, expected", [
    ("R", "R"), ("PG-13|R", "PG-13"), ("GP", "PG"), ("M/PG", "PG"), ("X", "NC-17"),
    ("R|X", "R"), ("G|PG|PG-13|R|NC-17|M|X", "G"), (None, None), ("Unrated", None),
])
def test_mpa_from_cell(cell, expected):
    assert mpa_from_cell(cell) == expected


@pytest.mark.parametrize("cell, expected", [
    ("James Bond", 1), ("list of Pixar films", 0), ("Studio Ghibli Feature Films", 0),
    ("Walt Disney Animation Studios feature film", 0),
    ("list of Sony Pictures Animation productions", 0),
    ("BBC's 100 Greatest Films of the 21st Century|Inception universe", 1), (None, 0),
])
def test_is_franchise_cell(cell, expected):
    assert is_franchise_cell(cell) == expected


@pytest.mark.parametrize("cell, expected", [
    ("Warner Bros. Entertainment", 1), ("Netflix|20th Century Studios", 1),
    ("Columbia Pictures", 1), ("Sony Pictures Releasing", 1),
    ("Disney+", 0), ("Paramount+", 0), ("Sony Pictures Television", 0),
    ("Netflix|InterCom", 0), ("Miramax", 0), (None, None),
])
def test_major_studio_cell(cell, expected):
    assert major_studio_cell(cell) == expected
