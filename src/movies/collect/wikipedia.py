"""Collect English Wikipedia pageviews in the days before each film's release."""

from __future__ import annotations

import time
from datetime import timedelta
from urllib.parse import quote

import pandas as pd
import requests

from movies.collect.films import Eta, long_pause, USER_AGENT, WINDOWS, Progress, parser, targets
from movies.io import read_csv

SOURCE = "wikipedia"
SPARQL_URL = "https://query.wikidata.org/sparql"
PAGEVIEWS_URL = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
                 "en.wikipedia.org/all-access/user/{title}/daily/{start}/{end}")
PAGEVIEWS_START = pd.Timestamp("2015-07-01")
BATCH = 200
PAUSE_S = 0.5
EMPTY = pd.Series(dtype=float, index=pd.DatetimeIndex([]))
COLUMNS = ["imdb_id", "wikipedia_title", "release_date",
           *[f"pageviews_{w}d" for w in WINDOWS], f"days_with_data_{max(WINDOWS)}d"]

session = requests.Session()
session.headers["User-Agent"] = USER_AGENT


def _get(url: str, **kwargs) -> requests.Response:
    for attempt in range(8):
        time.sleep(PAUSE_S)
        try:
            response = session.get(url, timeout=60, **kwargs)
        except requests.RequestException as error:
            wait = min(15 * 2 ** attempt, 600)
            print(f"\nnetwork problem ({type(error).__name__}), waiting {wait} s")
            time.sleep(wait)
            continue
        if response.status_code not in (429, 500, 502, 503, 504):
            return response
        retry_after = response.headers.get("Retry-After", "")
        wait = int(retry_after) if retry_after.isdigit() else min(15 * 2 ** attempt, 600)
        print(f"\nserver busy ({response.status_code}), waiting {wait} s")
        time.sleep(wait)
    raise RuntimeError("Wikipedia keeps failing: run the same command later to resume")


def wikipedia_titles(imdb_ids: list[str]) -> pd.DataFrame:
    rows = []
    for start in range(0, len(imdb_ids), BATCH):
        values = " ".join(f'"{i}"' for i in imdb_ids[start:start + BATCH])
        query = f"""SELECT ?imdb ?title ?links WHERE {{
          VALUES ?imdb {{ {values} }}
          ?item wdt:P345 ?imdb ; wikibase:sitelinks ?links .
          ?article schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?title .
        }}"""
        response = _get(SPARQL_URL, params={"query": query, "format": "json"})
        response.raise_for_status()
        for binding in response.json()["results"]["bindings"]:
            rows.append({"imdb_id": binding["imdb"]["value"], "wikipedia_title": binding["title"]["value"],
                         "links": int(binding["links"]["value"])})
        print(f"\rtitles {min(start + BATCH, len(imdb_ids))}/{len(imdb_ids)}", end="", flush=True)
    print()
    found = pd.DataFrame(rows, columns=["imdb_id", "wikipedia_title", "links"])
    found = found.sort_values("links", ascending=False).drop_duplicates("imdb_id")
    return found[["imdb_id", "wikipedia_title"]]


def daily_views(title: str, start: pd.Timestamp, end: pd.Timestamp) -> pd.Series:
    url = PAGEVIEWS_URL.format(title=quote(title.replace(" ", "_"), safe=""),
                               start=start.strftime("%Y%m%d"), end=end.strftime("%Y%m%d"))
    response = _get(url)
    if response.status_code == 404:
        return EMPTY
    response.raise_for_status()
    items = response.json().get("items", [])
    if not items:
        return EMPTY
    return pd.Series({pd.Timestamp(i["timestamp"][:8]): i["views"] for i in items}, dtype=float)


def film_row(imdb_id: str, title: str, release: pd.Timestamp) -> dict:
    row = {"imdb_id": imdb_id, "wikipedia_title": title, "release_date": release.date().isoformat()}
    end = release - timedelta(days=1)
    first = release - timedelta(days=max(WINDOWS))
    views = daily_views(title, max(first, PAGEVIEWS_START), end) if end >= PAGEVIEWS_START else EMPTY
    for window in WINDOWS:
        start = release - timedelta(days=window)
        row[f"pageviews_{window}d"] = int(views[views.index >= start].sum()) if start >= PAGEVIEWS_START else None
    row[f"days_with_data_{max(WINDOWS)}d"] = len(views)
    return row


def main() -> int:
    args = parser(__doc__).parse_args()
    films = targets(args.limit, args.ids)
    films = films[films["release_date"] > PAGEVIEWS_START]
    progress = Progress(SOURCE, COLUMNS)
    titles_file = progress.path.with_name(f"{SOURCE}_titles.csv")
    known = read_csv(titles_file, dtype=str) if titles_file.exists() else pd.DataFrame(columns=["imdb_id", "wikipedia_title"])
    missing = sorted(set(films["imdb_id"]) - set(known["imdb_id"]))
    if missing:
        known = pd.concat([known, wikipedia_titles(missing)]).drop_duplicates("imdb_id")
        known.to_csv(titles_file, index=False)
    films = films.merge(known, on="imdb_id")
    todo = films[~films["imdb_id"].isin(progress.done)]
    print(f"{len(films)} films with a Wikipedia article after {PAGEVIEWS_START.date()}, {len(todo)} to collect")
    eta = Eta("pageviews", len(todo))
    pauses = 0
    for n, film in enumerate(todo.itertuples(), 1):
        while True:
            try:
                progress.add(film_row(film.imdb_id, film.wikipedia_title, film.release_date))
                pauses = 0
                break
            except RuntimeError:
                long_pause(pauses, eta)
                pauses += 1
        eta.show(n)
    print()
    print(f"-> {progress.finish(SOURCE)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
