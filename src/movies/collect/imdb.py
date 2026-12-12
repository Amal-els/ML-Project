"""P2 — Fichiers bruts IMDb (https://datasets.imdbws.com/, usage non commercial).

Fichiers utiles : title.basics.tsv.gz, title.ratings.tsv.gz, title.crew.tsv.gz,
name.basics.tsv.gz. Valeur manquante IMDb = `\\N`. Clé = `tconst`.

Les dumps complets vont dans data/raw/imdb/full/ (ignoré par git, trop gros).
L'extrait versionné = lignes `titleType == "movie"`, colonnes inchangées (C2).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from movies import config

BASE_URL = "https://datasets.imdbws.com/"
FILES = ("title.basics.tsv.gz", "title.ratings.tsv.gz", "title.crew.tsv.gz", "name.basics.tsv.gz")
FULL_DIR = config.RAW / "imdb" / "full"


def download(dest: Path = FULL_DIR, files: tuple[str, ...] = FILES) -> list[Path]:
    """Télécharge les dumps IMDb dans `dest` (à implémenter : requests en streaming)."""
    raise NotImplementedError("P2 : à implémenter")


def extract_movies(full_dir: Path = FULL_DIR) -> pd.DataFrame:
    """Joint basics + ratings (+ crew) sur `tconst`, garde titleType == 'movie'.

    Ne renomme rien, ne convertit rien : c'est un extrait brut (C2).
    Astuce mémoire : lire avec dtype=str et usecols.
    """
    raise NotImplementedError("P2 : à implémenter")
