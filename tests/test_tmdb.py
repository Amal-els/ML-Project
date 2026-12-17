"""Tests du collecteur TMDB, sans réseau : on remplace l'API par de fausses réponses."""

import json

import pytest
import requests

from movies.collect import tmdb


class FakeResponse:
    def __init__(self, status, payload=None, headers=None):
        self.status_code = status
        self._payload = payload
        self.headers = headers or {}

    def json(self):
        return self._payload


class FakeSession:
    """Renvoie des réponses préparées à l'avance, dans l'ordre."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = 0

    def get(self, url, params=None, timeout=None):
        self.calls += 1
        answer = self.responses.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    """Les attentes (time.sleep) deviennent instantanées pendant les tests."""
    monkeypatch.setattr(tmdb.time, "sleep", lambda seconds: None)


def make_client(responses):
    return tmdb.TMDBClient("SECRET", min_interval=0, session=FakeSession(responses))


# --- Requêtes ----------------------------------------------------------------


def test_get_retries_after_429_and_server_error():
    client = make_client([
        FakeResponse(429, headers={"Retry-After": "2"}),
        FakeResponse(503),
        FakeResponse(200, {"ok": True}),
    ])
    assert client.get("movie/1") == {"ok": True}
    assert client.n_requests == 3


def test_get_404_means_absent():
    assert make_client([FakeResponse(404)]).get("movie/1") is None


def test_get_401_stops_immediately():
    with pytest.raises(tmdb.TMDBAuthError):
        make_client([FakeResponse(401)]).get("movie/1")


def test_errors_never_leak_the_key():
    leak = requests.ConnectionError("... url: /3/movie/1?api_key=SECRET")
    client = make_client([leak] * tmdb.MAX_ATTEMPTS)
    with pytest.raises(tmdb.TMDBRequestError) as info:
        client.get("movie/1")
    assert "SECRET" not in str(info.value)
    assert info.value.__context__ is None  # l'exception d'origine n'est pas attachée


# --- Collecte d'une année et reprise ----------------------------------------


class FakeClient:
    """Faux client : pages de /discover et fiches /movie/{id} préparées à l'avance."""

    def __init__(self, pages, revenues):
        self.pages = pages  # numéro de page -> liste d'id TMDB
        self.revenues = revenues  # id TMDB -> recettes
        self.paths = []

    def get(self, path, **params):
        self.paths.append(path)
        if path == "discover/movie":
            ids = self.pages[params["page"]]
            return {"total_pages": len(self.pages), "results": [{"id": i} for i in ids]}
        tmdb_id = int(path.split("/")[1])
        return {"id": tmdb_id, "imdb_id": f"tt{tmdb_id:07d}", "revenue": self.revenues[tmdb_id]}


def test_collect_year_stops_after_first_page_with_zero_revenue(tmp_path):
    client = FakeClient(pages={1: [1, 2], 2: [3, 4], 3: [5, 6]},
                        revenues={1: 900, 2: 500, 3: 100, 4: 0, 5: 0, 6: 0})
    store = tmdb.RawStore(tmp_path)
    stats = tmdb.collect_year(2010, client, store)

    assert set(store.revenue_by_id) == {1, 2, 3, 4}  # la page 3 n'est jamais demandée
    assert stats == {"year": 2010, "pages": 2, "new": 4, "failed": 0}
    assert 2010 in store.years_done


def test_restart_skips_movies_already_collected(tmp_path):
    pages, revenues = {1: [1, 2], 2: [3]}, {1: 900, 2: 500, 3: 0}
    store = tmdb.RawStore(tmp_path)
    store.add({"id": 1, "imdb_id": "tt0000001", "revenue": 900}, "discover", 2010, 1)

    # « Coupure » : on recrée le magasin depuis le disque, comme au relancement.
    store = tmdb.RawStore(tmp_path)
    client = FakeClient(pages, revenues)
    tmdb.collect_year(2010, client, store)
    assert "movie/1" not in client.paths  # pas redemandé
    assert "movie/2" in client.paths


def test_truncated_last_line_is_ignored_and_repaired(tmp_path):
    store = tmdb.RawStore(tmp_path)
    store.add({"id": 1, "imdb_id": "tt0000001", "revenue": 10}, "find")
    with store.movies_path.open("a", encoding="utf-8") as file:
        file.write('{"response": {"id": 2, "rev')  # écriture coupée net

    store = tmdb.RawStore(tmp_path)
    store.add({"id": 3, "imdb_id": "tt0000003", "revenue": 30}, "find")
    ids = [r["response"]["id"] for r in tmdb.read_records(store.movies_path)]
    assert ids == [1, 3]


# --- Aplatissement en CSV ----------------------------------------------------

MOVIE = {
    "id": 603, "imdb_id": "tt0133093", "title": "The Matrix", "original_title": "The Matrix",
    "release_date": "1999-03-31", "status": "Released", "runtime": 136,
    "original_language": "en", "origin_country": ["US"], "adult": False,
    "budget": 63000000, "revenue": 463517383,
    "genres": [{"id": 28, "name": "Action"}, {"id": 878, "name": "Science Fiction"}],
    "production_companies": [{"id": 79, "name": "Village Roadshow Pictures"}],
    "production_countries": [{"iso_3166_1": "US", "name": "United States of America"}],
    "spoken_languages": [{"iso_639_1": "en", "name": "English"}],
    "belongs_to_collection": {"id": 2344, "name": "The Matrix Collection"},
    "keywords": {"keywords": [{"id": 1, "name": "simulated reality"}]},
    "credits": {
        "cast": [{"name": "Laurence Fishburne", "order": 1}, {"name": "Keanu Reeves", "order": 0}],
        "crew": [{"name": "Lana Wachowski", "job": "Director"},
                 {"name": "Joel Silver", "job": "Producer"},
                 {"name": "Lilly Wachowski", "job": "Director"}],
    },
    "release_dates": {"results": [
        {"iso_3166_1": "FR", "release_dates": [{"certification": "12"}]},
        {"iso_3166_1": "US", "release_dates": [{"certification": "R", "type": 3}]},
    ]},
    "vote_average": 8.2, "vote_count": 26000, "popularity": 80.5,
}


def test_flatten_extracts_without_cleaning():
    row = tmdb.flatten({"collected_at": "2026-12-12T10:00:00", "origin": "find", "response": MOVIE})
    assert set(row) == set(tmdb.RAW_COLUMNS)
    assert row["imdb_id"] == "tt0133093"
    assert json.loads(row["genres"]) == ["Action", "Science Fiction"]
    assert json.loads(row["directors"]) == ["Lana Wachowski", "Lilly Wachowski"]
    assert json.loads(row["cast_top5"]) == ["Keanu Reeves", "Laurence Fishburne"]  # trié par "order"
    assert json.loads(row["release_dates_us"]) == [{"certification": "R", "type": 3}]
    assert row["belongs_to_collection"] == "The Matrix Collection"
    assert row["budget"] == 63000000  # valeur brute, non convertie


def test_flatten_keeps_zero_budget_and_missing_imdb_id():
    raw = {"id": 1, "imdb_id": None, "budget": 0, "revenue": 0, "genres": []}
    row = tmdb.flatten({"response": raw})
    assert row["imdb_id"] is None
    assert row["budget"] == 0  # 0 = « inconnu » : traité au nettoyage, pas ici
    assert row["genres"] == "[]"
    assert row["directors"] is None  # crédits absents
