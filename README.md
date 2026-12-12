# Data Mining — Sujet 2 : prévision du succès des films

Projet du module Machine Learning & Data Mining (GL4, S1), méthode **CRISP-DM**.
Livrable 1 (présentation des données, préparation, analyse et clustering) : **jeudi 17 décembre 2026** sur Classroom.

| Document | Contenu |
| --- | --- |
| [PLAN.md](PLAN.md) | Répartition, planning jour par jour, risques, suivi |
| [CONTRACTS.md](CONTRACTS.md) | Règles communes : clé IMDb, schéma des colonnes, `class`, formats, fichiers échangés |
| [members/](members/) | Fiche de chaque membre (P1 à P5) : tâches, livrables, dépendances |
| [docs/](docs/) | Fiche projet, plan de travail, dictionnaire des variables |

## Démarrage

```bash
git clone <url-du-depot> && cd ML-Project
python -m venv .venv
# Windows : .venv\Scripts\activate     macOS/Linux : source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # puis renseigner TMDB_API_KEY et OMDB_API_KEY
pytest                        # les contrats communs doivent passer
jupyter notebook notebooks/
```

## Organisation du dépôt

```
ML-Project/
├── PLAN.md, CONTRACTS.md      plan et règles communes
├── members/                   une fiche par membre (P1…P5)
├── data/
│   ├── raw/<source>/          brut, tel que reçu + SOURCE.md (kaggle, imdb, tmdb, omdb, wikidata)
│   ├── sample/                20 identifiants pour le test de fusion
│   ├── interim/               movies_merged_v0.csv (P2)
│   └── processed/             movies_clean_v1.csv, movies_clean.csv (P3)
├── notebooks/                 un notebook par bloc : 01 métier … 05 clustering
├── src/movies/                code partagé
│   ├── ids.py, schema.py, target.py   contrats (clé, colonnes, class)
│   ├── io.py, config.py               chemins et chargement des fichiers
│   ├── validate.py                    vérification d'un fichier brut
│   ├── collect/                       un collecteur par source
│   ├── merge.py                       fusion (P2)
│   └── cleaning.py                    journal de nettoyage (P3)
├── tests/                     tests des contrats (+ test de fusion pour P2)
├── reports/
│   ├── rapport/               une section Markdown par membre
│   ├── figures/               analysis/ (P4), clustering/ (P5)
│   └── cleaning_log.csv       (P3)
└── docs/                      fiche projet, plan, dictionnaire des variables
```

## Répartition

| Qui | Source | Étape CRISP-DM | Notebook |
| --- | --- | --- | --- |
| P1 | Kaggle | Compréhension du métier, rapport | `01_business_understanding` |
| P2 | IMDb | Compréhension des données, fusion | `02_data_understanding_merge` |
| P3 | TMDB | Préparation | `03_data_preparation` |
| P4 | OMDb | Analyse descriptive | `04_descriptive_analysis` |
| P5 | Wikidata | Clustering | `05_clustering` |

## Commandes utiles

```bash
# Vérifier un fichier brut avant le point de contrôle (dimanche 22h)
python -m movies.validate data/raw/tmdb/tmdb_20261213.csv --source tmdb

# Lancer les tests
pytest
```

## Règles de travail

- Une branche par membre (`p1-metier`, `p2-donnees`, `p3-preparation`, `p4-analyse`, `p5-clustering`), fusion dans `main` par pull request.
- On ne modifie jamais `data/raw/` à la main ; le nettoyage est reproductible dans `03_data_preparation`.
- `class` se calcule uniquement avec `movies.target` ; les noms de colonnes viennent de `movies.schema`.
- Aucune clé d'API dans le code ni dans git (`.env`).
- IA autorisée comme assistant : chacun comprend, teste et sait expliquer son code à l'oral.
