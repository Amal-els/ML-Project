# Dictionnaire des variables

> Rédigé par P2 (lundi 14 décembre). Point de départ : les colonnes canoniques de [CONTRACTS.md](../CONTRACTS.md) C3.
> La colonne « Fuite » marque les variables connues seulement après la sortie : interdites comme variables explicatives au livrable 2.

| Variable | Type | Description | Unité / format | Source(s) | % manquants (v0) | Fuite |
| --- | --- | --- | --- | --- | --- | --- |
| `imdb_id` | texte | Identifiant IMDb, clé commune | `tt` + 7 chiffres min. | toutes | | non |
| `title` | texte | Titre principal | | | | non |
| `year` | entier | Année de sortie | | | | non |
| `release_date` | date | Date de sortie | AAAA-MM-JJ | | | non |
| `runtime_min` | réel | Durée | minutes | | | non |
| `genres` | multi | Genres | séparés par `\|` | | | non |
| `original_language` | texte | Langue originale | ISO 639-1 | | | non |
| `content_rating` | texte | Classification d'âge | G, PG, PG-13, R… | kaggle (IMDB 5000) | | non |
| `main_actors` | multi | Trois acteurs principaux | séparés par `\|` | kaggle (IMDB 5000) | | non |
| `budget_usd` | réel | Budget | USD | | | non |
| `revenue_usd` | réel | Recettes mondiales | USD | | | **oui** |
| `us_gross_usd` | réel | Recettes aux États-Unis seulement (pas pour `class`) | USD | kaggle (IMDB 5000) | | **oui** |
| `roi` | réel | revenue / budget | ratio | calculé | | **oui** |
| `class` | 0/1 | Succès si roi ≥ seuil (C4) | | calculé | | **oui** |
| `imdb_rating` | réel | Note IMDb | 0–10 | | | **oui** |
| `imdb_votes` | entier | Votes IMDb | | | | **oui** |
| `metascore` | réel | Metacritic | 0–100 | | | **oui** |
| `rt_score` | réel | Rotten Tomatoes | 0–100 | | | **oui** |
| `awards_wins` | entier | Prix gagnés | | | | **oui** |
| `awards_nominations` | entier | Nominations | | | | **oui** |
| … | | | | | | |
