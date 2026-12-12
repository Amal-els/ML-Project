"""P5 — Wikidata (SPARQL, https://query.wikidata.org/). Données CC0.

Propriétés : P31=Q11424 (film), P345 (IMDb ID), P2130 (budget), P2142 (recettes),
P166 (prix reçu), P1411 (nomination), P577 (date de publication).
Les montants ont une unité (devise) : récupérer aussi l'unité, ne pas convertir ici.
Mettre un User-Agent générique et paginer (LIMIT/OFFSET) pour éviter le timeout.
Le DataFrame brut contient une colonne `imdb_id` au format canonique (C1).
"""

from __future__ import annotations

import pandas as pd

SPARQL_URL = "https://query.wikidata.org/sparql"

# Point de départ, à adapter (P5).
QUERY_TEMPLATE = """
SELECT ?film ?imdb_id ?budget ?budgetUnit ?revenue ?revenueUnit
       (COUNT(DISTINCT ?award) AS ?awards_wins)
       (COUNT(DISTINCT ?nomination) AS ?awards_nominations)
WHERE {
  ?film wdt:P31 wd:Q11424 ;
        wdt:P345 ?imdb_id .
  OPTIONAL { ?film p:P2130/psv:P2130 [ wikibase:quantityAmount ?budget ;
                                       wikibase:quantityUnit ?budgetUnit ] . }
  OPTIONAL { ?film p:P2142/psv:P2142 [ wikibase:quantityAmount ?revenue ;
                                       wikibase:quantityUnit ?revenueUnit ] . }
  OPTIONAL { ?film wdt:P166 ?award . }
  OPTIONAL { ?film wdt:P1411 ?nomination . }
  FILTER(BOUND(?budget) || BOUND(?revenue))
}
GROUP BY ?film ?imdb_id ?budget ?budgetUnit ?revenue ?revenueUnit
LIMIT %(limit)d OFFSET %(offset)d
"""
# Usage : QUERY_TEMPLATE % {"limit": 5000, "offset": 0}
# (pas de str.format : les accolades SPARQL le casseraient)


def run_query(query: str) -> pd.DataFrame:
    """Exécute une requête SPARQL (format JSON) et renvoie un DataFrame brut."""
    raise NotImplementedError("P5 : à implémenter")


def collect(page_size: int = 5000) -> pd.DataFrame:
    """Parcourt toutes les pages de QUERY_TEMPLATE et concatène les résultats."""
    raise NotImplementedError("P5 : à implémenter")
