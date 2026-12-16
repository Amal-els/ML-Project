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
cp .env.example .env          # puis renseigner TMDB_API_KEY, OMDB_API_KEY (et OMDB_API_KEY_1..3 pour la collecte partagée)
pytest                        # les contrats communs doivent passer
jupyter notebook notebooks/
```

## Collecte OMDb partagée (à faire par chaque membre)

OMDb limite chaque clé gratuite à 1 000 requêtes par jour, et la liste compte 25 758 films. On se répartit donc le travail : **4 personnes × 3 clés = 12 000 requêtes par jour**, soit **3 jours** en tout. Chaque film n'est demandé que par **une seule clé**, donc il n'y a aucun doublon.

**Ce que chaque personne doit faire :**

1. **Prendre un numéro de 1 à 4** et le dire au groupe avant de lancer (deux personnes ne peuvent pas avoir le même).
2. **Créer 3 clés** sur <https://www.omdbapi.com/apikey.aspx> (plan gratuit, une adresse e-mail différente par clé), puis cliquer sur le lien d'activation reçu par e-mail.
3. **Les mettre dans son `.env`** (jamais commité) :
   ```
   OMDB_API_KEY_1=...
   OMDB_API_KEY_2=...
   OMDB_API_KEY_3=...
   ```
4. **Récupérer la branche** : `git fetch && git checkout omdb-shard` (ou `git pull` si on y est déjà). Ne jamais régénérer `data/raw/omdb/targets.csv` : tout le monde doit avoir le même.
5. **Lancer sa part** (U = son numéro, environ 10 minutes) :
   ```bash
   python -m movies.collect.omdb collect --user U
   ```
6. **Envoyer ses fichiers**, sans `git add .` :
   ```bash
   git add data/raw/omdb/shards/
   git commit -m "Collecte OMDb : part U/4, jour J"
   git push
   ```
7. **Recommencer le lendemain et le surlendemain** (étapes 5 et 6). Les films déjà faits sont sautés : on reprend là où on s'était arrêté.

Chacun écrit dans ses propres fichiers, donc aucun conflit au moment de pousser. Quand les 4 personnes ont fini, P4 lance `python -m movies.collect.omdb merge`, qui doit afficher 0 doublon et 0 erreur.

Tous les détails, les messages d'erreur courants et le regroupement : [docs/collecte_omdb.md](docs/collecte_omdb.md).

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
