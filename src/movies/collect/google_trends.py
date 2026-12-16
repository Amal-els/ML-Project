"""Collect Google Trends search interest in the days before each film's release."""

from __future__ import annotations

import time
from datetime import timedelta

import pandas as pd
import requests
from pytrends.exceptions import ResponseError, TooManyRequestsError
from pytrends.request import TrendReq

from movies.collect.films import Eta, apply_shard, long_pause, parse_shard, polite_pause, WINDOWS, Progress, parser, progress_path, targets
from movies.io import read_csv

SOURCE = "google_trends"
TRENDS_START = pd.Timestamp("2004-01-01")
MOVIES_CATEGORY = 34
ANCHORS = ("film review", "trailer", "movie")
MIN_ANCHOR = 2
FILM_ATTEMPTS = 2
COLUMNS = ["imdb_id", "query", "query_type", "anchor_used", "release_date",
           *[f"trends_vs_movie_{w}d" for w in WINDOWS],
           "trends_growth_7d_vs_90d", "trends_peak_day"]


def _retry(call):
    for attempt in range(5):
        polite_pause()
        try:
            return call()
        except (TooManyRequestsError, ResponseError, requests.RequestException) as error:
            wait = 60 * (attempt + 1)
            print(f"\nGoogle refused the request ({type(error).__name__}), waiting {wait} s")
            time.sleep(wait)
    raise RuntimeError("Google Trends keeps refusing requests")


def interest(client: TrendReq, terms: list[str], category: int, timeframe: str) -> pd.DataFrame:
    def call():
        client.build_payload(terms, cat=category, timeframe=timeframe, geo="")
        return client.interest_over_time()

    return _retry(call)


class AnchorScales:
    def __init__(self, client: TrendReq):
        self.client = client
        self.path = progress_path(SOURCE).with_name(f"{SOURCE}_anchor_scales.csv")
        self.steps = {}
        if self.path.exists():
            for saved in read_csv(self.path).itertuples():
                self.steps[(int(saved.year), saved.smaller)] = saved.smaller_over_larger

    def _step(self, year: int, smaller: str, larger: str) -> float | None:
        key = (year, smaller)
        if key not in self.steps:
            data = interest(self.client, [smaller, larger], 0, f"{year}-01-01 {year}-12-31")
            ratio = None
            if not data.empty and data[smaller].mean() > 0 and data[larger].mean() > 0:
                ratio = data[smaller].mean() / data[larger].mean()
            self.steps[key] = ratio
            pd.DataFrame([{"year": y, "smaller": a, "smaller_over_larger": r}
                          for (y, a), r in self.steps.items()]).to_csv(self.path, index=False)
        return self.steps[key]

    def to_movie(self, year: int, anchor: str) -> float | None:
        scale = 1.0
        for smaller, larger in zip(ANCHORS[ANCHORS.index(anchor):], ANCHORS[ANCHORS.index(anchor) + 1:]):
            step = self._step(year, smaller, larger)
            if not step:
                return None
            scale *= step
        return scale


def film_topic(client: TrendReq, title: str, year: int | None) -> str | None:
    years = {str(year + d) for d in (-1, 0, 1)} if year else set()
    polite_pause()
    try:
        suggestions = client.suggestions(title)
    except TooManyRequestsError:
        suggestions = _retry(lambda: client.suggestions(title))
    except ResponseError as error:
        print(f"\ntopic lookup failed for {title!r} (error {error.response.status_code}), using the plain title")
        return None
    except requests.RequestException:
        suggestions = _retry(lambda: client.suggestions(title))
    for suggestion in suggestions:
        kind = suggestion.get("type", "")
        if kind.endswith(" film") and (not years or kind.split(" ")[0] in years):
            return suggestion["mid"]
    return None


def film_row(client: TrendReq, scales: AnchorScales, imdb_id: str, title: str, year,
             release: pd.Timestamp) -> dict:
    topic = film_topic(client, title, None if pd.isna(year) else int(year))
    query, category = (topic, 0) if topic else (title, MOVIES_CATEGORY)
    row = {"imdb_id": imdb_id, "query": query, "query_type": "topic" if topic else "search_term",
           "release_date": release.date().isoformat()}
    start, end = release - timedelta(days=max(WINDOWS)), release - timedelta(days=1)
    timeframe = f"{start.date().isoformat()} {end.date().isoformat()}"

    data, anchor, scale = pd.DataFrame(), None, None
    for candidate in ANCHORS:
        data = interest(client, [query, candidate], category, timeframe)
        if data.empty or query not in data:
            return row
        if data[candidate].mean() >= MIN_ANCHOR or candidate == ANCHORS[-1]:
            anchor, scale = candidate, scales.to_movie(start.year, candidate)
            break
    row["anchor_used"] = anchor
    if scale is None:
        return row

    for window in WINDOWS:
        part = data[data.index >= release - timedelta(days=window)]
        anchor_mean = part[anchor].mean()
        if anchor_mean:
            row[f"trends_vs_movie_{window}d"] = round(part[query].mean() / anchor_mean * scale, 5)
    film = data[query]
    if film.max() > 0:
        last_week = film[film.index >= release - timedelta(days=min(WINDOWS))].mean()
        row["trends_growth_7d_vs_90d"] = round(last_week / film.mean(), 4)
        row["trends_peak_day"] = (release - film.idxmax()).days
    return row


def main() -> int:
    args = parser(__doc__).parse_args()
    films = targets(args.limit, args.ids)
    films = films[films["release_date"] - timedelta(days=max(WINDOWS)) >= TRENDS_START]
    shard = parse_shard(args.shard)
    films = apply_shard(films, shard)
    progress = Progress(SOURCE, COLUMNS, shard)
    todo = films[~films["imdb_id"].isin(progress.done)]
    print(f"{len(films)} films released after {TRENDS_START.date()}, {len(todo)} to collect")
    client = TrendReq(hl="en-US", tz=0, timeout=(10, 30))
    scales = AnchorScales(client)
    eta = Eta("trends", len(todo))
    pauses = 0
    for n, film in enumerate(todo.itertuples(), 1):
        for attempt in range(FILM_ATTEMPTS):
            try:
                progress.add(film_row(client, scales, film.imdb_id, film.title, film.year, film.release_date))
                pauses = 0
                break
            except RuntimeError:
                if attempt == FILM_ATTEMPTS - 1:
                    print(f"\n{film.imdb_id} keeps failing: skipped for now, it will be retried next run")
                    break
                long_pause(pauses, eta)
                pauses += 1
        eta.show(n)
    print()
    print(f"-> {progress.finish(SOURCE)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
