"""Contrats C3, C4, C5 — schéma canonique, cible, valeurs manquantes.

Source unique de vérité : si une règle change ici, mettre à jour CONTRACTS.md.
"""

from __future__ import annotations

from dataclasses import dataclass

# --- Sources -----------------------------------------------------------------

SOURCES: tuple[str, ...] = ("kaggle", "imdb", "tmdb", "omdb", "wikidata")

SOURCE_OWNERS: dict[str, str] = {
    "kaggle": "P1",
    "imdb": "P2",
    "tmdb": "P3",
    "omdb": "P4",
    "wikidata": "P5",
}

# Nom de la colonne clé DANS LE FICHIER BRUT de chaque source (contrat C1).
# Les sources API écrivent directement `imdb_id`. Pour les fichiers téléchargés,
# on déclare ici le nom d'origine. À compléter par chaque propriétaire de source.
KEY_COLUMNS: dict[str, str] = {
    "kaggle": "imdb_id",  # The Movies Dataset, movies_metadata.csv
    "imdb": "tconst",
    "tmdb": "imdb_id",
    "omdb": "imdb_id",
    "wikidata": "imdb_id",
}

# Second fichier d'une source : suffixe du nom de fichier -> colonne clé.
EXTRA_KEY_COLUMNS: dict[str, dict[str, str]] = {
    "kaggle": {"imdb5000": "movie_imdb_link"},  # URL IMDb, normalisée à la fusion
}

# --- Cible (C4) — confirmée par P1 le 14 décembre (voir notebook 01) ---------

TARGET = "class"
SUCCESS_ROI_THRESHOLD = 2.0  # class = 1 si revenue_usd / budget_usd >= seuil

# --- Formats (C5) ------------------------------------------------------------

MULTI_VALUE_SEP = "|"
MISSING_TOKENS: tuple[str, ...] = ("", "N/A", "NA", "n/a", "-", "\\N", "unknown", "None", "null")
DATE_FORMAT = "%Y-%m-%d"
CSV_OPTIONS = {"sep": ",", "encoding": "utf-8", "index": False}

# --- Colonnes canoniques (C3) ------------------------------------------------


@dataclass(frozen=True)
class Column:
    name: str
    dtype: str  # "string", "Int64", "float", "date", "multi"
    description: str
    known_before_release: bool = True


CANONICAL_COLUMNS: tuple[Column, ...] = (
    Column("imdb_id", "string", "Identifiant IMDb, clé commune (tt + 7 chiffres min.)"),
    Column("title", "string", "Titre principal"),
    Column("original_title", "string", "Titre original"),
    Column("year", "Int64", "Année de sortie"),
    Column("release_date", "date", "Date de sortie (AAAA-MM-JJ)"),
    Column("release_month", "Int64", "Mois de sortie 1-12 (créé par P3)"),
    Column("runtime_min", "float", "Durée en minutes"),
    Column("genres", "multi", "Genres, séparés par |"),
    Column("original_language", "string", "Langue originale, code ISO 639-1"),
    Column("countries", "multi", "Pays de production, séparés par |"),
    Column("production_companies", "multi", "Sociétés de production, séparées par |"),
    Column("director", "multi", "Réalisateur(s), séparés par |"),
    Column("content_rating", "string", "Classification d'âge américaine (R, PG-13… ; OMDb)"),
    Column("main_actors", "multi", "Trois acteurs principaux, séparés par |"),
    Column("budget_usd", "float", "Budget en USD (0 = manquant)"),
    Column("revenue_usd", "float", "Recettes mondiales en USD (0 = manquant)", False),
    Column("us_gross_usd", "float", "Recettes aux États-Unis seulement (IMDB 5000) : pas pour class", False),
    Column("roi", "float", "revenue_usd / budget_usd (créé par P3)", False),
    Column(TARGET, "Int64", "Cible : 1 succès si roi >= seuil, 0 sinon", False),
    Column("imdb_rating", "float", "Note IMDb 0-10", False),
    Column("imdb_votes", "Int64", "Nombre de votes IMDb", False),
    Column("tmdb_vote_average", "float", "Note TMDB 0-10", False),
    Column("tmdb_vote_count", "Int64", "Nombre de votes TMDB", False),
    Column("tmdb_popularity", "float", "Popularité TMDB", False),
    Column("metascore", "float", "Score Metacritic 0-100 (OMDb)", False),
    Column("rt_score", "float", "Score Rotten Tomatoes 0-100 (OMDb)", False),
    Column("awards_wins", "Int64", "Nombre de prix gagnés", False),
    Column("awards_nominations", "Int64", "Nombre de nominations", False),
)

COLUMN_NAMES: tuple[str, ...] = tuple(c.name for c in CANONICAL_COLUMNS)
COLUMNS_BY_NAME: dict[str, Column] = {c.name: c for c in CANONICAL_COLUMNS}

# Colonnes connues seulement après la sortie : interdites comme variables
# explicatives au livrable 2 (fuite de données).
LEAKAGE_COLUMNS: tuple[str, ...] = tuple(
    c.name for c in CANONICAL_COLUMNS if not c.known_before_release
)

# Colonnes monétaires où 0 signifie « inconnu ».
ZERO_MEANS_MISSING: tuple[str, ...] = ("budget_usd", "revenue_usd")


def merged_column(column: str, source: str) -> str:
    """Nom d'une colonne dans le dataset fusionné v0 (contrat C5 bis)."""
    if source not in SOURCES:
        raise ValueError(f"source inconnue : {source!r} (attendu : {SOURCES})")
    return f"{column}__{source}"


def presence_column(source: str) -> str:
    """Indicateur de présence d'un film dans une source, dans la v0."""
    if source not in SOURCES:
        raise ValueError(f"source inconnue : {source!r} (attendu : {SOURCES})")
    return f"in_{source}"
