"""P2 — Fusion des cinq sources sur `imdb_id` (contrat C5 bis).

Sortie attendue (data/interim/movies_merged_v0.csv) :
    - une ligne par imdb_id (union des sources) ;
    - colonnes canoniques suffixées par la source : `budget_usd__tmdb`, … ;
    - indicateurs `in_<source>` (bool) et `n_sources` (int) ;
    - aucun conflit résolu ici (c'est le travail de P3).
"""

from __future__ import annotations

import pandas as pd

from movies.schema import KEY_COLUMNS, SOURCES, merged_column, presence_column  # noqa: F401

# Correspondance colonnes brutes -> colonnes canoniques, par source.
# À remplir par P2 avec chaque propriétaire de source (dimanche).
# Exemple IMDb : {"primaryTitle": "title", "startYear": "year", "runtimeMinutes": "runtime_min"}
COLUMN_MAPS: dict[str, dict[str, str]] = {source: {} for source in SOURCES}


def stage_source(raw: pd.DataFrame, source: str) -> pd.DataFrame:
    """Prépare UNE source pour la fusion, sans la nettoyer.

    À faire (P2) :
        1. normaliser la colonne clé KEY_COLUMNS[source] -> `imdb_id` (movies.ids) ;
        2. retirer les lignes sans imdb_id (les compter pour le rapport) ;
        3. renommer avec COLUMN_MAPS[source] et ne garder que les colonnes mappées ;
        4. une ligne par imdb_id (si doublons : règle à documenter) ;
        5. suffixer chaque colonne non-clé avec merged_column(col, source).
    """
    raise NotImplementedError("P2 : à implémenter")


def merge_sources(staged: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Fusionne les sources préparées (clé = nom de source) en une table v0.

    À faire (P2) : jointure externe successive sur `imdb_id`, puis ajout de
    presence_column(source) pour chaque source et de `n_sources`.
    Une source absente du dictionnaire (abandonnée au point de contrôle) est ignorée.
    """
    raise NotImplementedError("P2 : à implémenter")
