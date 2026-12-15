"""Tests du collecteur OMDb, sans réseau : on remplace l'API par de fausses réponses."""

import json

import pandas as pd
import pytest
import requests

from movies.collect import omdb
from movies.validate import validate_frame

KEY = "SECRET123"


class FakeResponse:
    def __init__(self, status, payload=None, headers=None):
        self.status_code = status
        self._payload = payload
        self.headers = headers or {}

    def json(self):
        if self._payload is None:
            raise ValueError("pas de JSON")
        return self._payload


class FakeSession:
    """Renvoie des réponses préparées à l'avance, dans l'ordre (ou par identifiant)."""

    def __init__(self, responses=(), by_id=None):
        self.responses = list(responses)
        self.by_id = by_id or {}
        self.asked = []

    def get(self, url, params=None, timeout=None):
        self.asked.append(params["i"])
        answer = self.by_id[params["i"]] if params["i"] in self.by_id else self.responses.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    """Les attentes (time.sleep) deviennent instantanées pendant les tests."""
    monkeypatch.setattr(omdb.time, "sleep", lambda seconds: None)


def make_client(responses=(), by_id=None):
    return omdb.OMDbClient(KEY, min_interval=0, session=FakeSession(responses, by_id))


def movie(imdb_id, **fields):
    payload = {"Title": f"Film {imdb_id}", "Year": "2010", "imdbID": imdb_id,
               "Type": "movie", "Response": "True"}
    payload.update(fields)
    return payload


def ok(imdb_id, **fields):
    return FakeResponse(200, movie(imdb_id, **fields))


NOT_FOUND = FakeResponse(200, {"Response": "False", "Error": "Incorrect IMDb ID."})
QUOTA = FakeResponse(401, {"Response": "False", "Error": "Request limit reached!"})
BAD_KEY = FakeResponse(401, {"Response": "False", "Error": "Invalid API key!"})


def targets(*ids):
    return pd.DataFrame({"imdb_id": list(ids), "group": 1, "rank": range(1, len(ids) + 1)})


# --- Requêtes ----------------------------------------------------------------


def test_ok_response_is_returned_as_received():
    status, payload = make_client([ok("tt0000001", Metascore="N/A")]).get("tt0000001")
    assert status == "ok"
    assert payload["Metascore"] == "N/A"


def test_absent_keeps_the_error_text(tmp_path):
    store = omdb.RawStore(tmp_path)
    stats = omdb.collect(targets("tt0000001"), make_client([NOT_FOUND]), store)
    record = next(omdb.read_records(store.responses_path))
    assert stats["absent"] == 1
    assert record["status"] == "absent"
    assert record["response"]["Error"] == "Incorrect IMDb ID."


def test_quota_stops_the_run_and_stores_nothing_for_that_film(tmp_path):
    store = omdb.RawStore(tmp_path)
    client = make_client([ok("tt0000001"), QUOTA])
    stats = omdb.collect(targets("tt0000001", "tt0000002", "tt0000003"), client, store)
    assert store.status_by_id == {"tt0000001": "ok"}
    assert client.session.asked == ["tt0000001", "tt0000002"]  # tt0000003 jamais demandé
    assert "quota" in stats["stop"]
    assert stats["remaining"] == 2


def test_quota_message_is_case_insensitive():
    assert omdb.classify(401, {"Response": "False", "Error": "REQUEST LIMIT REACHED!"}) == "quota"


def test_invalid_key_raises_at_once():
    client = make_client([BAD_KEY, ok("tt0000001")])
    with pytest.raises(omdb.OMDbAuthError):
        client.get("tt0000001")
    assert client.n_requests == 1


def test_retry_on_server_error_429_and_network_then_success():
    client = make_client([
        FakeResponse(503),
        FakeResponse(429, headers={"Retry-After": "2"}),
        requests.ConnectionError("coupure"),
        ok("tt0000001"),
    ])
    assert client.get("tt0000001")[0] == "ok"
    assert client.n_requests == 4


def test_failure_after_all_attempts_is_counted_not_stored(tmp_path):
    store = omdb.RawStore(tmp_path)
    client = make_client([FakeResponse(500)] * omdb.MAX_ATTEMPTS + [ok("tt0000002")])
    stats = omdb.collect(targets("tt0000001", "tt0000002"), client, store)
    assert stats["failed"] == 1
    assert store.status_by_id == {"tt0000002": "ok"}  # tt0000001 sera redemandé


def test_key_never_appears_in_exception_text():
    leak = requests.ConnectionError(f"... url: /?i=tt0000001&apikey={KEY}")
    client = make_client([leak] * omdb.MAX_ATTEMPTS)
    with pytest.raises(omdb.OMDbRequestError) as info:
        client.get("tt0000001")
    assert KEY not in str(info.value)
    assert info.value.__context__ is None and info.value.__cause__ is None

    for answer in (BAD_KEY, QUOTA, FakeResponse(403, {"Error": KEY})):
        with pytest.raises(omdb.OMDbError) as info:
            make_client([answer]).get("tt0000001")
        assert KEY not in str(info.value)
        assert info.value.__context__ is None


# --- Reprise et budget de requêtes -------------------------------------------


def test_resume_skips_ids_already_stored_ok_and_absent(tmp_path):
    store = omdb.RawStore(tmp_path)
    store.add("tt0000001", "ok", movie("tt0000001"))
    store.add("tt0000002", "absent", {"Response": "False", "Error": "Incorrect IMDb ID."})

    store = omdb.RawStore(tmp_path)  # « coupure » : relu depuis le disque
    client = make_client([ok("tt0000003")])
    omdb.collect(targets("tt0000001", "tt0000002", "tt0000003"), client, store)
    assert client.session.asked == ["tt0000003"]


def test_truncated_last_line_is_ignored_and_repaired(tmp_path):
    store = omdb.RawStore(tmp_path)
    store.add("tt0000001", "ok", movie("tt0000001"))
    with store.responses_path.open("a", encoding="utf-8") as file:
        file.write('{"imdb_id": "tt0000002", "sta')  # écriture coupée net

    store = omdb.RawStore(tmp_path)
    assert set(store.status_by_id) == {"tt0000001"}
    store.add("tt0000003", "ok", movie("tt0000003"))
    ids = [r["imdb_id"] for r in omdb.read_records(store.responses_path)]
    assert ids == ["tt0000001", "tt0000003"]


def test_max_requests_stops_exactly_at_n(tmp_path):
    ids = [f"tt{i:07d}" for i in range(1, 11)]
    by_id = {i: ok(i) for i in ids}
    client = make_client(by_id=by_id)
    stats = omdb.collect(targets(*ids), client, omdb.RawStore(tmp_path), max_requests=3)
    assert client.n_requests == 3
    assert stats["requests"] == 3 and stats["ok"] == 3
    assert "--max-requests" in stats["stop"]


def test_max_requests_counts_retries(tmp_path):
    client = make_client([FakeResponse(503), ok("tt0000001"), ok("tt0000002")])
    store = omdb.RawStore(tmp_path)
    stats = omdb.collect(targets("tt0000001", "tt0000002", "tt0000003"), client, store,
                         max_requests=3)
    assert client.n_requests == 3
    assert set(store.status_by_id) == {"tt0000001", "tt0000002"}
    assert stats["failed"] == 0


def test_each_run_is_logged(tmp_path):
    store = omdb.RawStore(tmp_path)
    omdb.collect(targets("tt0000001"), make_client([ok("tt0000001")]), store)
    run = next(omdb.read_records(store.runs_path))
    assert run["requests"] == 1 and run["ok"] == 1 and run["stop"] == "liste terminée"


# --- Construction du CSV -----------------------------------------------------

RATINGS = [
    {"Source": "Internet Movie Database", "Value": "8.8/10"},
    {"Source": "Rotten Tomatoes", "Value": "87%"},
    {"Source": "Metacritic", "Value": "74/100"},
]


def build(tmp_path, records):
    store = omdb.RawStore(tmp_path)
    for imdb_id, status, response in records:
        store.add(imdb_id, status, response)
    return omdb.build_table(store.responses_path)


def test_build_na_becomes_empty_and_ratings_are_extracted(tmp_path):
    response = movie("tt1375666", Title="Inception", Runtime="148 min", BoxOffice="N/A",
                     Ratings=RATINGS, Metascore="74", imdbVotes="2,600,000")
    df = build(tmp_path, [("tt1375666", "ok", response)])
    row = df.iloc[0]
    assert row["BoxOffice"] is None
    assert row["Runtime"] == "148 min"  # pas de conversion
    assert row["imdbVotes"] == "2,600,000"
    assert json.loads(row["Ratings"]) == RATINGS
    assert (row["rating_imdb"], row["rating_rotten_tomatoes"], row["rating_metacritic"]) == (
        "8.8/10", "87%", "74/100")
    assert "Response" not in df.columns and "imdbID" not in df.columns
    assert list(df.columns[:3]) == ["imdb_id", "imdb_id_omdb", "Title"]
    assert df.columns[-1] == "collected_at"


def test_build_missing_rating_source_gives_empty_cell(tmp_path):
    df = build(tmp_path, [("tt0000001", "ok", movie("tt0000001", Ratings=RATINGS[:1]))])
    assert df.iloc[0]["rating_rotten_tomatoes"] is None


def test_build_keeps_requested_id_when_imdbid_differs(tmp_path):
    df = build(tmp_path, [("tt0000001", "ok", movie("tt0000099"))])
    assert df.iloc[0]["imdb_id"] == "tt0000001"
    assert df.iloc[0]["imdb_id_omdb"] == "tt0000099"


def test_build_keeps_unknown_field_and_excludes_absent(tmp_path):
    df = build(tmp_path, [
        ("tt0000001", "ok", movie("tt0000001", totalSeasons="3")),
        ("tt0000002", "ok", movie("tt0000002")),
        ("tt0000003", "absent", {"Response": "False", "Error": "Incorrect IMDb ID."}),
    ])
    assert list(df["imdb_id"]) == ["tt0000001", "tt0000002"]
    assert df.columns[-2] == "totalSeasons"
    assert df["totalSeasons"].tolist() == ["3", None]


def test_built_table_passes_validation(tmp_path):
    df = build(tmp_path, [("tt0000001", "ok", movie("tt0000001", Ratings=RATINGS))])
    assert validate_frame(df, "omdb").ok


# --- Liste des films à demander ----------------------------------------------


def merged_frame():
    return pd.DataFrame({
        "imdb_id": [f"tt{i:07d}" for i in range(1, 13)],
        "budget_usd__tmdb": ["100", "100", "", "100", "0", "100", "", "", "100", "100", "100", "100"],
        "budget_usd__kaggle": ["", "", "50", "", "", "", "", "", "", "", "", ""],
        "revenue_usd__tmdb": ["500", "", "", "500", "500", "0", "", "", "500", "500", "500", "500"],
        "revenue_worldwide_usd__wikidata": ["", "500", "500", "", "", "", "", "", "", "", "", ""],
        "us_gross_usd__kaggle_imdb5000": ["", "", "", "", "", "900", "", "", "", "", "", ""],
        "revenue_usa_usd__wikidata": ["", "", "", "", "", "900", "", "", "", "", "", ""],
    })


def test_targets_order_groups_and_no_duplicates():
    sample = ["tt0000008", "tt0000001", "tt0000008"]
    df = omdb.build_targets(merged_frame(), sample, seed=1)
    assert list(df["imdb_id"][:2]) == ["tt0000008", "tt0000001"]  # groupe 0, ordre du fichier
    assert list(df["group"]) == sorted(df["group"])  # 0, puis 1, puis 2
    assert set(df.loc[df["group"] == 1, "imdb_id"]) == {
        "tt0000002", "tt0000003", "tt0000004", "tt0000009", "tt0000010", "tt0000011", "tt0000012"}
    assert not df["imdb_id"].duplicated().any()
    assert list(df["rank"]) == list(range(1, len(df) + 1))
    assert len(df) == 12


def test_us_only_revenue_does_not_put_a_film_in_group_1():
    df = omdb.build_targets(merged_frame(), [], seed=1)
    assert df.set_index("imdb_id").loc["tt0000006", "group"] == 2


def test_targets_same_seed_same_order_and_row_order_does_not_matter():
    merged = merged_frame()
    first = omdb.build_targets(merged, [], seed=7)
    again = omdb.build_targets(merged.iloc[::-1], [], seed=7)
    pd.testing.assert_frame_equal(first, again)
    other = omdb.build_targets(merged, [], seed=8)
    assert list(first["imdb_id"]) != list(other["imdb_id"])
