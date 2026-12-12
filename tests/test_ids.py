import math

import pandas as pd
import pytest

from movies.ids import is_valid_imdb_id, normalize_imdb_id, normalize_imdb_ids


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("tt0111161", "tt0111161"),
        ("TT0111161", "tt0111161"),
        (" tt0111161 ", "tt0111161"),
        ("tt111161", "tt0111161"),  # zéros perdus
        (111161, "tt0111161"),
        (111161.0, "tt0111161"),
        ("111161", "tt0111161"),
        ("tt10872600", "tt10872600"),  # 8 chiffres
        ("https://www.imdb.com/title/tt0068646/", "tt0068646"),
    ],
)
def test_normalize_valid(raw, expected):
    assert normalize_imdb_id(raw) == expected
    assert is_valid_imdb_id(expected)


@pytest.mark.parametrize("raw", [None, "", "\\N", "nan", math.nan, 0, "tt", "abc", 1.5])
def test_normalize_invalid(raw):
    assert normalize_imdb_id(raw) is None


def test_normalize_series_keeps_index_and_na():
    s = pd.Series(["tt0111161", None, 68646], index=[10, 11, 12])
    out = normalize_imdb_ids(s)
    assert list(out.index) == [10, 11, 12]
    assert out[10] == "tt0111161"
    assert pd.isna(out[11])
    assert out[12] == "tt0068646"
