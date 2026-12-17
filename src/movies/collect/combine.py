"""Combine every progress file of a source (all shards) into one dated file."""

from __future__ import annotations

import sys

from movies.collect.films import all_progress, combine


def main() -> int:
    for source in sys.argv[1:] or ["youtube", "google_trends", "wikipedia"]:
        films = len(all_progress(source))
        print(f"{source}: {films} films -> {combine(source)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
