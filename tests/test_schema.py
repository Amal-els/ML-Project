import re

import pandas as pd
import pytest

from movies.schema import (
    COLUMN_NAMES,
    KEY_COLUMNS,
    LEAKAGE_COLUMNS,
    SOURCES,
    merged_column,
    presence_column,
)
from movies.validate import validate_frame


def test_column_names_are_unique_snake_case():
    assert len(COLUMN_NAMES) == len(set(COLUMN_NAMES))
    for name in COLUMN_NAMES:
        assert re.fullmatch(r"[a-z][a-z0-9_]*", name), name


def test_every_source_declares_a_key_column():
    assert set(KEY_COLUMNS) == set(SOURCES)


def test_leakage_contains_post_release_columns():
    for col in ("revenue_usd", "roi", "class", "imdb_rating", "imdb_votes"):
        assert col in LEAKAGE_COLUMNS
    for col in ("imdb_id", "budget_usd", "genres", "year"):
        assert col not in LEAKAGE_COLUMNS


def test_merged_and_presence_names():
    assert merged_column("budget_usd", "tmdb") == "budget_usd__tmdb"
    assert presence_column("omdb") == "in_omdb"
    with pytest.raises(ValueError):
        merged_column("budget_usd", "netflix")


def test_validate_frame_rejects_bad_api_ids():
    df = pd.DataFrame({"imdb_id": ["tt0111161", "111161", None], "budget": [1, 2, 3]})
    report = validate_frame(df, "tmdb")
    assert not report.ok


def test_validate_frame_accepts_imdb_tconst():
    df = pd.DataFrame({"tconst": ["tt0111161", "tt0068646"], "primaryTitle": ["a", "b"]})
    assert validate_frame(df, "imdb").ok
