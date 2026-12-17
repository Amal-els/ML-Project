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


def test_validate_frame_downloaded_source_warns_on_bad_ids():
    # Kaggle est téléchargé tel quel (C1) : lignes décalées signalées, pas bloquantes.
    df = pd.DataFrame({"imdb_id": ["tt0111161", "1997-08-20", None]})
    report = validate_frame(df, "kaggle")
    assert report.ok
    assert any("hors format" in w for w in report.warnings)


def test_filename_pattern_accepts_suffixed_second_file():
    from movies.validate import FILENAME_PATTERN
    assert FILENAME_PATTERN.match("kaggle_20261214.csv")
    assert FILENAME_PATTERN.match("kaggle_20261214_imdb5000.csv")["suffix"] == "imdb5000"
    assert not FILENAME_PATTERN.match("kaggle_2026121_x.csv")


def test_validate_frame_key_override():
    df = pd.DataFrame({"movie_imdb_link": ["http://www.imdb.com/title/tt0499549/?ref_=fn_tt_tt_1"]})
    assert validate_frame(df, "kaggle", key="movie_imdb_link").ok
    assert not validate_frame(df, "kaggle").ok  # sans override : colonne imdb_id absente


def test_latest_raw_ignores_suffixed_files(tmp_path, monkeypatch):
    from movies import config, io
    folder = tmp_path / "kaggle"
    folder.mkdir()
    for name in ("kaggle_20261214.csv", "kaggle_20261214_imdb5000.csv"):
        (folder / name).write_text("imdb_id\n")
    monkeypatch.setattr(config, "RAW", tmp_path)
    assert io.latest_raw("kaggle").name == "kaggle_20261214.csv"
    assert io.extra_raw("kaggle", "imdb5000").name == "kaggle_20261214_imdb5000.csv"
