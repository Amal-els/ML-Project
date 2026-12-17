# P4 — Analyse descriptive · Source : API OMDb

**Rôle** : collecter OMDb, décrire les données (statistiques, distributions, corrélations, graphiques), rédiger la synthèse des informations clés.
**Branche** : `p4-analyse` · **Notebook** : [notebooks/04_descriptive_analysis.ipynb](../notebooks/04_descriptive_analysis.ipynb)
**Code** : [src/movies/collect/omdb.py](../src/movies/collect/omdb.py)

## À faire

- [ ] **Samedi, tôt** : créer une clé OMDb (https://www.omdbapi.com/apikey.aspx), la mettre dans `.env` (`OMDB_API_KEY`)
- [x] Collecter via l'API OMDb (`?i=<imdb_id>`) : notes (IMDb, Rotten Tomatoes, Metacritic), récompenses — **~1 000 requêtes/jour** : commencer samedi, prioriser les films qui ont budget et recettes (liste de P1/P3)
- [x] Brut → `data/raw/omdb/omdb_<AAAAMMJJ>.csv` avec `imdb_id` (C1) ; fiche [data/raw/omdb/SOURCE.md](../data/raw/omdb/SOURCE.md)
- [x] Statistiques : moyenne, médiane, écart-type des variables numériques
- [x] Distributions et répartition de `class`
- [x] Matrice de corrélation et lien avec le succès
- [x] Graphiques par genre, par année et par budget
- [x] Synthèse des informations clés du dataset
- [x] Rédiger la section « Analyse » du rapport

## Ce qu'on rend

| Livrable | Fichier | Échéance |
| --- | --- | --- |
| OMDb brut + fiche | `data/raw/omdb/` | dim 13, 22h |
| Notebook d'analyse avec graphiques | `notebooks/04_descriptive_analysis.ipynb` | mar 15 |
| Figures | `reports/figures/analysis/*.png` (via `movies.io.save_figure`) | mer 16 |
| Section Analyse + synthèse | `reports/rapport/03_analyse.md` | mer 16 |

## Dépendances

- Commence dimanche sur sa source OMDb.
- Passe sur le dataset fusionné (v0) lundi, puis sur le propre mardi : le notebook prend le fichier d'entrée en paramètre (`DATASET = "merged"` / `"clean"`).

> Règle : chaque graphique et chaque tableau sont suivis d'une interprétation complète, aussi longue que le résultat l'exige : ce qui est montré et sur quel effectif, les chiffres principaux et les comparaisons, une explication possible présentée comme une hypothèse, les limites (petits groupes, effet du budget, variable connue après la sortie, films avec `class` non représentatifs), et ce que cela implique pour le livrable 2.
