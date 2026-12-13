"""Tests hors ligne du collecteur Wikidata (aucun appel réseau)."""

import pandas as pd

from movies.collect.wikidata import (
    FILM_QUERIES,
    FILMS,
    LABEL_QUERY,
    MONEY_QUERY,
    _reviews_wide,
    bindings_to_frame,
    label_column,
    values_block,
)


def test_bindings_to_frame_strips_prefixes_and_keeps_missing():
    payload = {
        "head": {"vars": ["film", "imdb_id", "amount", "unit", "place", "rank"]},
        "results": {"bindings": [
            {"film": {"type": "uri", "value": "http://www.wikidata.org/entity/Q44578"},
             "imdb_id": {"type": "literal", "value": "tt0120338"},
             "amount": {"type": "literal", "value": "200000000"},
             "unit": {"type": "uri", "value": "http://www.wikidata.org/entity/Q4917"},
             "rank": {"type": "uri", "value": "http://wikiba.se/ontology#NormalRank"}},
        ]},
    }
    df = bindings_to_frame(payload)
    assert list(df.columns) == ["film", "imdb_id", "amount", "unit", "place", "rank"]
    row = df.iloc[0]
    assert (row["film"], row["unit"], row["rank"]) == ("Q44578", "Q4917", "NormalRank")
    assert pd.isna(row["place"])  # qualificatif absent -> manquant


def test_values_block():
    assert values_block(None) == ""
    assert values_block(["tt0111161", "tt0068646"]) == 'VALUES ?imdb_id { "tt0111161" "tt0068646" }'


def test_queries_fill_without_format_errors():
    money = MONEY_QUERY % {"prop": "P2130", "measure": "budget", "values": ""}
    assert "p:P2130" in money and "%(" not in money
    films = FILMS % {"values": values_block(["tt0111161"])}
    for name, query in FILM_QUERIES.items():
        filled = query % {"films": films}
        assert "%(" not in filled, name
        assert 'hint:optimizer "None"' in filled, name
    assert "%(" not in LABEL_QUERY % {"items": "wd:Q4917"}


def test_reviews_wide_one_row_per_film():
    reviews = pd.DataFrame({
        "film": ["Q1", "Q1", "Q1", "Q2"],
        "reviewer": ["Q105584", "Q105584", "Q150248", "Q150248"],
        "score": ["93%", "8.1/10", "74/100", "60/100"],
    })
    wide = _reviews_wide(reviews).set_index("film")
    assert wide.loc["Q1", "rt_scores"] == "93%|8.1/10"
    assert wide.loc["Q1", "metacritic_scores"] == "74/100"
    assert pd.isna(wide.loc["Q2", "rt_scores"])


def test_reviews_wide_empty():
    empty = pd.DataFrame(columns=["film", "reviewer", "score"])
    assert list(_reviews_wide(empty).columns) == ["film", "rt_scores", "metacritic_scores"]


def test_label_column_translates_keeps_unknown_and_missing():
    labels = {"Q1": "Warner Bros.", "Q2": "A|B Films"}
    codes = pd.Series(["Q1|Q2", "Q3", None])
    out = label_column(codes, labels)
    assert out[0] == "Warner Bros.|A/B Films"  # « | » interne remplacé
    assert out[1] == "Q3"  # pas de nom : on garde le code
    assert pd.isna(out[2])
