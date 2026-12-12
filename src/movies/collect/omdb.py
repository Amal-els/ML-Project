"""P4 — API OMDb (https://www.omdbapi.com/). Clé : OMDB_API_KEY dans .env.

Limite du plan gratuit : environ 1 000 requêtes par jour. Commencer samedi,
prioriser les films qui ont budget et recettes connus, sauvegarder après chaque lot.
Endpoint :
    GET https://www.omdbapi.com/?i={imdb_id}&apikey={key}

Le JSON contient `imdbID`, `Ratings` (IMDb, Rotten Tomatoes, Metacritic),
`Metascore`, `Awards` (texte : « Won 3 Oscars. 120 wins & 200 nominations »),
`BoxOffice` (US uniquement). On garde le brut ; le parsing de `Awards` se fait
au nettoyage (P3) ou dans l'analyse.
Le DataFrame brut contient une colonne `imdb_id` au format canonique (C1).
"""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

API_URL = "https://www.omdbapi.com/"
DAILY_LIMIT = 1000


def fetch_movie(imdb_id: str, api_key: str) -> dict | None:
    """Renvoie la réponse OMDb pour un film, ou None si `Response == "False"`."""
    raise NotImplementedError("P4 : à implémenter")


def collect(imdb_ids: Iterable[str], max_requests: int = DAILY_LIMIT) -> pd.DataFrame:
    """Collecte au plus `max_requests` films ; à relancer chaque jour sur le reste."""
    raise NotImplementedError("P4 : à implémenter")
