"""P3 — API TMDB (https://developer.themoviedb.org/docs). Clé : TMDB_API_KEY dans .env.

Une requête par film : lancer tôt, enregistrer au fil de l'eau (reprise possible).
Endpoints :
    GET https://api.themoviedb.org/3/find/{imdb_id}?external_source=imdb_id
    GET https://api.themoviedb.org/3/movie/{tmdb_id}
    (ou /discover/movie puis /movie/{id}?append_to_response=external_ids
     pour découvrir des films absents des autres sources)

Le DataFrame brut garde les champs tels que renvoyés (budget, revenue, genres,
original_language, production_companies, release_date, vote_average, …)
plus une colonne `imdb_id` au format canonique (C1).
"""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

API_URL = "https://api.themoviedb.org/3"


def fetch_movie(imdb_id: str, api_key: str) -> dict | None:
    """Renvoie la fiche TMDB d'un film à partir de son imdb_id, ou None s'il est absent."""
    raise NotImplementedError("P3 : à implémenter")


def collect(imdb_ids: Iterable[str]) -> pd.DataFrame:
    """Collecte une liste de films. Gérer : erreurs HTTP, 429 (attendre), reprise."""
    raise NotImplementedError("P3 : à implémenter")
