"""Test de fusion (contrat C5 bis) — à faire passer par P2.

Ignoré tant que `merge_sources` n'est pas implémenté.
"""

import pandas as pd
import pytest

from movies import merge


def _merge_implemented() -> bool:
    try:
        merge.merge_sources({})
    except NotImplementedError:
        return False
    except Exception:
        return True
    return True


pytestmark = pytest.mark.skipif(not _merge_implemented(), reason="P2 : merge_sources à implémenter")


def test_merge_union_presence_and_suffixes():
    staged = {
        "tmdb": pd.DataFrame({"imdb_id": ["tt0000001", "tt0000002"],
                              "budget_usd__tmdb": [10.0, 20.0]}),
        "kaggle": pd.DataFrame({"imdb_id": ["tt0000002", "tt0000003"],
                                "budget_usd__kaggle": [21.0, 30.0]}),
    }
    out = merge.merge_sources(staged).set_index("imdb_id").sort_index()

    assert list(out.index) == ["tt0000001", "tt0000002", "tt0000003"]
    assert out.index.is_unique
    assert out.loc["tt0000002", "budget_usd__tmdb"] == 20.0
    assert out.loc["tt0000002", "budget_usd__kaggle"] == 21.0  # conflit conservé
    assert out["in_tmdb"].tolist() == [True, True, False]
    assert out["in_kaggle"].tolist() == [False, True, True]
    assert out["n_sources"].tolist() == [1, 2, 1]
