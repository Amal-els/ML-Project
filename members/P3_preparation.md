# P3 — Préparation des données · Source : API TMDB

**Rôle** : collecter TMDB, auditer et nettoyer le dataset fusionné, créer les nouvelles variables, tenir le journal de nettoyage.
**Branche** : `p3-preparation` · **Notebook** : [notebooks/03_data_preparation.ipynb](../notebooks/03_data_preparation.ipynb)
**Code** : [src/movies/collect/tmdb.py](../src/movies/collect/tmdb.py), [src/movies/cleaning.py](../src/movies/cleaning.py)

## À faire

- [ ] **Samedi, tôt** : créer une clé d'API TMDB (https://www.themoviedb.org/settings/api), la mettre dans `.env` (`TMDB_API_KEY`)
- [ ] Collecter via l'API TMDB : budget, recettes, langue, production — **une requête par film, lancer tôt**
      (`/find/{imdb_id}?external_source=imdb_id` puis `/movie/{id}`, ou `/discover/movie` + `/movie/{id}?append_to_response=external_ids`)
- [ ] Le fichier brut contient une colonne `imdb_id` au format du contrat C1 → `data/raw/tmdb/tmdb_<AAAAMMJJ>.csv`
- [ ] Remplir [data/raw/tmdb/SOURCE.md](../data/raw/tmdb/SOURCE.md)
- [ ] Auditer la v0 : manquants, doublons, formats, conflits entre sources (ex. `budget_usd__tmdb` ≠ `budget_usd__kaggle`)
- [ ] Choisir et justifier les règles de nettoyage (priorité entre sources, seuils d'aberrants, imputation)
- [ ] Traiter manquants, aberrants et conflits ; chaque opération passe par `CleaningLog` (journal)
- [ ] Créer les variables : `year`, `release_month`, `roi`, `class` (via `movies.target.compute_class`, jamais recodée)
- [ ] Encoder (genres multi-valeurs → indicatrices, langue…) et normaliser
- [ ] Rédiger la section « Préparation » du rapport

## Ce qu'on rend

| Livrable | Fichier | Échéance |
| --- | --- | --- |
| TMDB brut + fiche | `data/raw/tmdb/` | dim 13, 22h |
| Dataset propre v1 | `data/processed/movies_clean_v1.csv` | lun 14 |
| Dataset propre final | `data/processed/movies_clean.csv` | **mar 15** |
| Journal de nettoyage | `reports/cleaning_log.csv` | mar 15 |
| Section Préparation | `reports/rapport/02_preparation.md` | mer 16 |

## Dépendances

- Reçoit de P2 le dataset fusionné (v0) lundi matin.
- Livre à P4 et P5 le dataset propre (v1 lundi, final mardi).

> À garder : les fichiers bruts, car le nettoyage doit être reproductible dans un notebook (on part toujours de la v0, jamais d'un fichier modifié à la main).
