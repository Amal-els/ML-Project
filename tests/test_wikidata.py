"""Tests hors ligne du collecteur Wikidata (aucun appel réseau)."""

import pandas as pd

from movies.collect.wikidata import AWARDS_QUERY, MONEY_QUERY, bindings_to_frame, values_block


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
    assert "%(" not in AWARDS_QUERY % {"values": ""}
