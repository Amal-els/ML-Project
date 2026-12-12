# P2 — Compréhension des données · Source : IMDb

**Rôle** : collecter IMDb, fusionner les cinq sources, rédiger le dictionnaire des variables, faire un premier état de la qualité.
**Branche** : `p2-donnees` · **Notebook** : [notebooks/02_data_understanding_merge.ipynb](../notebooks/02_data_understanding_merge.ipynb)
**Code** : [src/movies/collect/imdb.py](../src/movies/collect/imdb.py), [src/movies/merge.py](../src/movies/merge.py)

## À faire

- [ ] Télécharger les fichiers bruts IMDb (TSV) depuis https://datasets.imdbws.com/ dans `data/raw/imdb/full/` : `title.basics`, `title.ratings`, `title.crew` (+ `name.basics` pour les noms des réalisateurs)
- [ ] Produire l'extrait versionné filtré sur `titleType == "movie"` : `data/raw/imdb/imdb_<AAAAMMJJ>.csv` (C2, exception IMDb)
- [ ] Remplir la fiche [data/raw/imdb/SOURCE.md](../data/raw/imdb/SOURCE.md) : origine, taille, colonnes
- [ ] **Samedi** : décider de `class` avec P1
- [ ] **Samedi–dimanche** : test de fusion sur les 20 films de [data/sample/imdb_ids_test20.txt](../data/sample/imdb_ids_test20.txt)
- [ ] Implémenter `merge_sources()` dans `src/movies/merge.py` (contrat C5 bis), le test `tests/test_merge.py` doit passer
- [ ] Fusionner les cinq sources sur `imdb_id` → `data/interim/movies_merged_v0.csv`
- [ ] Repérer les films présents dans plusieurs sources (`n_sources`, diagramme de recouvrement)
- [ ] Rédiger le dictionnaire des variables : [docs/data_dictionary.md](../docs/data_dictionary.md)
- [ ] Premier état de la qualité : taux de manquants par colonne et par source, doublons, nombre de films avec budget **et** recettes
- [ ] Rédiger la section « Données sources » du rapport

## Ce qu'on rend

| Livrable | Fichier | Échéance |
| --- | --- | --- |
| IMDb brut + fiche | `data/raw/imdb/` | dim 13, 22h |
| Dataset fusionné v0 | `data/interim/movies_merged_v0.csv` | **lun 14, matin** |
| Dictionnaire des variables | `docs/data_dictionary.md` | lun 14 |
| Section Données sources | `reports/rapport/01_donnees_sources.md` | mer 16 |

## Dépendances

- Reçoit les quatre autres sources **dimanche à 22h**.
- P3 nettoie la v0 ; P4 et P5 l'utilisent dès lundi : la v0 est le chemin critique.

> Remarque de la prof : des datasets non nettoyés et de plusieurs sources sont mieux valorisés.
