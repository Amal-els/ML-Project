"""Collect YouTube trailer metadata for each film with yt-dlp."""

from __future__ import annotations

import re
import time

import pandas as pd
import yt_dlp

from movies.collect.films import Eta, Progress, apply_shard, long_pause, parse_shard, parser, polite_pause, targets

SOURCE = "youtube"
YOUTUBE_START = pd.Timestamp("2006-01-01")
SEARCH_RESULTS = 8
DETAILED_VIDEOS = 3
TRAILER_WORDS = ("trailer", "teaser")
EXCLUDED_WORDS = ("reaction", "review", "fan made", "fanmade", "concept", "breakdown", "explained", "parody")
TITLE_MATCH = 0.6
BOT_CHECK_WAIT_S = 300
MAX_BOT_CHECKS = 3
FILM_ATTEMPTS = 2
COLUMNS = ["imdb_id", "search", "release_date", "yt_trailers_found", "yt_trailers_before_release",
           "yt_first_trailer_date", "yt_days_first_trailer_before_release", "yt_official_channel",
           "yt_trailer_duration_s", "yt_channels", "yt_video_ids", "yt_views_today_max", "yt_likes_today_max",
           "yt_videos_refused", "yt_refusal_reasons"]
REFUSALS = {"confirm your age": "age_restricted", "not a bot": "bot_check", "please sign in": "bot_check",
            "private video": "private", "unavailable": "unavailable"}


class _Silent:
    def debug(self, message): pass
    def warning(self, message): pass
    def error(self, message): pass


SEARCH_OPTIONS = {"quiet": True, "no_warnings": True, "skip_download": True, "extract_flat": True,
                  "logger": _Silent()}
VIDEO_OPTIONS = {"quiet": True, "no_warnings": True, "skip_download": True, "logger": _Silent()}


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def is_trailer(video_title: str, film_title: str) -> bool:
    lowered = video_title.lower()
    if not any(w in lowered for w in TRAILER_WORDS) or any(w in lowered for w in EXCLUDED_WORDS):
        return False
    film_words = set(_words(film_title))
    if not film_words:
        return False
    return len(film_words & set(_words(video_title))) / len(film_words) >= TITLE_MATCH


def search(query: str) -> list[dict]:
    polite_pause()
    with yt_dlp.YoutubeDL(SEARCH_OPTIONS) as client:
        result = client.extract_info(f"ytsearch{SEARCH_RESULTS}:{query}", download=False)
    return [e for e in result.get("entries", []) if e]


def refusal_reason(message: str) -> str:
    lowered = message.lower()
    return next((reason for text, reason in REFUSALS.items() if text in lowered), "other")


def video_details(video_id: str) -> tuple[dict | None, str | None]:
    polite_pause()
    try:
        with yt_dlp.YoutubeDL(VIDEO_OPTIONS) as client:
            info = client.extract_info(f"https://www.youtube.com/watch?v={video_id}", download=False, process=False)
            return info, None
    except yt_dlp.utils.DownloadError as error:
        return None, refusal_reason(str(error))


def film_row(imdb_id: str, title: str, year, release: pd.Timestamp) -> dict:
    query = f"{title} {'' if pd.isna(year) else int(year)} official trailer".replace("  ", " ")
    row = {"imdb_id": imdb_id, "search": query, "release_date": release.date().isoformat()}
    trailers = [e for e in search(query) if is_trailer(e.get("title") or "", title)]
    row["yt_trailers_found"] = len(trailers)
    results = [video_details(e["id"]) for e in trailers[:DETAILED_VIDEOS]]
    details = [info for info, _ in results if info]
    refusals = [reason for _, reason in results if reason]
    row["yt_videos_refused"] = len(refusals)
    row["yt_refusal_reasons"] = "|".join(refusals)
    if refusals:
        print(f"\n{imdb_id}: {len(refusals)} video(s) refused ({', '.join(refusals)})")
    if not details:
        return row
    dates = [pd.Timestamp(d["upload_date"]) for d in details if d.get("upload_date")]
    if dates:
        first = min(dates)
        row["yt_first_trailer_date"] = first.date().isoformat()
        row["yt_days_first_trailer_before_release"] = (release - first).days
        row["yt_trailers_before_release"] = sum(d < release for d in dates)
    row["yt_official_channel"] = int(any(d.get("channel_is_verified") for d in details))
    row["yt_trailer_duration_s"] = details[0].get("duration")
    row["yt_channels"] = "|".join(dict.fromkeys(d.get("channel") or "" for d in details))
    row["yt_video_ids"] = "|".join(d["id"] for d in details)
    row["yt_views_today_max"] = max((d.get("view_count") or 0) for d in details)
    row["yt_likes_today_max"] = max((d.get("like_count") or 0) for d in details)
    return row


def main() -> int:
    args = parser(__doc__).parse_args()
    films = targets(args.limit, args.ids)
    films = films[films["release_date"] >= YOUTUBE_START]
    shard = parse_shard(args.shard)
    films = apply_shard(films, shard)
    progress = Progress(SOURCE, COLUMNS, shard)
    todo = films[~films["imdb_id"].isin(progress.done)]
    print(f"{len(films)} films released after {YOUTUBE_START.date()}, {len(todo)} to collect")
    eta = Eta("youtube", len(todo))
    blocked_films, pauses = 0, 0
    for n, film in enumerate(todo.itertuples(), 1):
        for attempt in range(FILM_ATTEMPTS):
            row, blocked = None, False
            try:
                row = film_row(film.imdb_id, film.title, film.year, film.release_date)
                blocked = "bot_check" in (row.get("yt_refusal_reasons") or "")
            except yt_dlp.utils.DownloadError as error:
                blocked = refusal_reason(str(error)) == "bot_check"
                if not blocked:
                    print(f"\n{film.imdb_id}: search failed ({refusal_reason(str(error))}), will retry next run")
            if not blocked or attempt == FILM_ATTEMPTS - 1:
                break
            print(f"\nYouTube robot check on {film.imdb_id}: waiting {BOT_CHECK_WAIT_S // 60} min, then retrying it once")
            time.sleep(BOT_CHECK_WAIT_S)
            eta.reset()
        if row:
            progress.add(row)
        blocked_films = blocked_films + 1 if blocked else 0
        if not blocked:
            pauses = 0
        if blocked_films >= MAX_BOT_CHECKS:
            long_pause(pauses, eta)
            blocked_films, pauses = 0, pauses + 1
        eta.show(n)
    print()
    print(f"-> {progress.finish(SOURCE)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
