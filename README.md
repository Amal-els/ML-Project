# Data Mining — Sujet 2 : prévision du succès des films

Projet du module Machine Learning & Data Mining (GL4, S1), méthode **CRISP-DM**.
Livrable 1 (présentation des données, préparation, analyse et clustering) : **jeudi 17 décembre 2026** sur Classroom.

**Question.** Peut-on prévoir le succès d'un film ? La cible `class` vaut 1 si le retour sur investissement
`revenue / budget` est supérieur ou égal à 2, et 0 sinon (voir [CONTRACTS.md](CONTRACTS.md)).

## État du projet

| Étape | Résultat | Responsable |
| --- | --- | --- |
| Collecte | Kaggle, IMDb, TMDB, OMDb, Wikidata, plus les données « hype » (YouTube, Google Trends, Wikipedia) | P1 à P5 |
| Fusion | `data/interim/movies_merged_v0.csv` : 25 758 films, 127 colonnes (avec OMDb) | P2 |
| Nettoyage | `data/processed/movies_clean.csv` : 22 922 films, 58 colonnes, dont 10 810 avec `class` (41,7 % de succès) | P3 |
| Analyse descriptive | Saga, budget (lien en U), langue, mois et classification d'âge liés au succès ; liens faibles (V de Cramér de 0,289 au plus), qui tiennent à budget comparable | P4 |
| Clustering | 5 groupes de films (K-means, CAH, ACP), reliés à `class` | P5 |

### Résultat de l'analyse descriptive

Données : 22 922 films décrits ; le succès est étudié sur les 10 810 films avec `class` (41,7 % de succès). Notebook `notebooks/04_descriptive_analysis.ipynb`, figures `reports/figures/analysis/`, tableaux `reports/tables/analysis/`.
Parmi les variables connues avant la sortie, le lien le plus fort est l'appartenance à une saga (68,0 % de succès contre 34,0 %, V de Cramér = 0,289), en partie mécanique : le premier film d'une série n'est rangé dans une saga qu'après son succès ; au livrable 2, un indicateur de suite connu avant la sortie la remplacera. Viennent ensuite le budget, avec un lien en U (55,2 % de succès pour le premier décile, 57,9 % pour le dernier, de 35,5 % à 38,4 % entre les deux), la langue originale, le mois de sortie (juin, juillet, décembre) et la classification d'âge (films R : 37,3 %). Les genres pèsent peu (V de 0,087 au plus).
Ces liens tiennent à budget comparable (terciles de budget), sauf l'animation et l'aventure, dont l'avantage n'existe que pour les gros budgets.
Les variables connues après la sortie (votes, notes, critique, prix) séparent mieux succès et échecs (votes IMDb : AUC = 0,688), mais elles sont interdites au livrable 2. Détail dans [reports/rapport/03_analyse.md](reports/rapport/03_analyse.md).

### Résultat du clustering (P5)

Variables : budget, année, durée, note IMDb, nombre de votes (log + standardisation), 10 763 films complets. **Les recettes ne sont pas utilisées**, car `class` = recettes / budget ≥ 2 : budget et recettes ensemble redonneraient la cible à l'algorithme.
K-means avec k = 5 (choisi sur l'interprétation et la stabilité, ARI 0,96), comparé à la CAH (Ward, accord faible : ARI 0,34) et visualisé par l'ACP (61 % de variance sur 2 axes).

| Groupe | Films | Succès |
| --- | --- | --- |
| Micro-budgets | 1 635 | 40 % |
| Productions moyennes à grandes | 3 476 | 45 % |
| Films anciens | 2 388 | 40 % |
| Films mal notés | 1 578 | 23 % |
| Films longs et bien notés | 1 686 | 56,5 % |

Le lien entre groupes et `class` est faible à modéré (V de Cramér = 0,19) et vient surtout de la note IMDb, connue seulement après la sortie. En ajoutant les recettes aux variables, V monte à 0,31, mais ce lien est en grande partie mécanique. Détail dans [reports/rapport/04_clustering.md](reports/rapport/04_clustering.md).

## Documents

| Document | Contenu |
| --- | --- |
| [PLAN.md](PLAN.md) | Répartition, planning jour par jour, risques, suivi |
| [CONTRACTS.md](CONTRACTS.md) | Règles communes : clé IMDb, schéma des colonnes, `class`, formats, fichiers échangés |
| [members/](members/) | Fiche de chaque membre (P1 à P5) : tâches, livrables, dépendances |
| [docs/](docs/) | Fiche projet, plan de travail |
| [docs/data_dictionary.md](docs/data_dictionary.md) | Dictionnaire des variables : chaque colonne du dataset propre et de la v0, sources « hype », variables d'historique, fuites |
| [docs/merge_trace.md](docs/merge_trace.md) | Fusion des sources, colonne par colonne (P2) |
| [docs/journal_preparation.md](docs/journal_preparation.md) | Journal détaillé des décisions de préparation : chiffres, alternatives étudiées, vérifications à la main (P3) |
| [docs/collecte_omdb.md](docs/collecte_omdb.md) | Collecte OMDb répartie entre 4 personnes et 12 clés |
| [docs/collecte_partagee.md](docs/collecte_partagee.md) | Collecte YouTube et Google Trends répartie en 5 parts |
| `data/raw/<source>/SOURCE.md` | Fiche de chaque source : origine, date, taille, licence, problèmes connus |
| [reports/rapport/](reports/rapport/) | Rapport du livrable 1 : page de garde et sommaire (`000_page_de_garde.md`), puis une section par chapitre |

## Démarrage

```bash
git clone https://github.com/Amal-els/ML-Project.git && cd ML-Project
python -m venv .venv
# Windows : .venv\Scripts\activate     macOS/Linux : source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # puis renseigner les clés (voir ci-dessous)
pytest                        # les contrats communs doivent passer
jupyter notebook notebooks/
```

### Clés d'API (fichier `.env`, jamais dans git)

| Variable | Usage |
| --- | --- |
| `TMDB_API_KEY` | collecte TMDB |
| `OMDB_API_KEY` | collecte OMDb, une seule clé |
| `OMDB_API_KEY_1`, `_2`, `_3` | collecte OMDb partagée, 3 clés par personne ([docs/collecte_omdb.md](docs/collecte_omdb.md)) |

IMDb, Kaggle, Wikidata, Wikipedia, YouTube (`yt-dlp`) et Google Trends (`pytrends`) ne demandent ni clé ni compte.

## Reproduire les résultats

Chaque étape lit le fichier produit par la précédente. Les fichiers intermédiaires sont versionnés : on peut reprendre à n'importe quelle étape.

| Étape | Commande | Produit |
| --- | --- | --- |
| 1. Collecte | `python -m movies.collect.<source>` (voir la fiche `SOURCE.md` de chaque source) | `data/raw/<source>/` |
| 2. Fusion | `python -m movies.merge` (quelques secondes) ; `notebooks/02_data_understanding_merge.ipynb` refait la fusion en mémoire, vérifie qu'elle redonne la v0 et décrit sources et qualité, sans rien écrire | `data/interim/movies_merged_v0.csv` (25 758 × 127) |
| 3. Nettoyage | exécuter `notebooks/03_data_preparation.ipynb` en entier (environ 4 min) | `data/processed/movies_clean.csv` (22 922 × 58), `reports/cleaning_log.csv`, `reports/tables/preparation/` |
| 4. Analyse | exécuter `notebooks/04_descriptive_analysis.ipynb` | `reports/figures/analysis/` |
| 5. Clustering | exécuter `notebooks/05_clustering.ipynb` (`RANDOM_STATE = 42`) | `reports/figures/clustering/` |
| Variables d'historique (livrable 2) | `python -m movies.track_record` | `data/interim/track_record_features.csv` |

```bash
python -c "from movies import io; print(io.load_dataset('clean').shape)"   # (22922, 58)
```

Le fichier IMDb filtré (`data/raw/imdb/imdb_20261213.csv`, 167 Mo) dépasse la limite de GitHub : il n'est pas versionné. Il n'est nécessaire que pour relancer la fusion. `python -m movies.collect.imdb` retélécharge les fichiers d'IMDb et reconstruit l'extrait sous le nom `imdb_<date du jour>.csv`. Or `merge.py` lit `imdb_20261213.csv` (constante `IMDB_FILE`), et IMDb met ses fichiers à jour chaque jour (notes, votes, nouveaux films) : une fusion relancée avec un extrait plus récent donne des chiffres légèrement différents.

## Collecte partagée

YouTube et Google Trends sont trop longs pour une seule personne et sont répartis **sans doublon** :

- **OMDb** : 4 personnes × 3 clés, 12 tranches, terminée (25 749 films). Voir [docs/collecte_omdb.md](docs/collecte_omdb.md).
- **YouTube et Google Trends** : 5 parts, une par membre. Voir [docs/collecte_partagee.md](docs/collecte_partagee.md).

Les fichiers de chaque personne portent son numéro de part : on ne s'écrase jamais, on fusionne ensuite (`python -m movies.collect.combine youtube google_trends`).

| Collecte | Parts déposées au 17/12 | Films | Fiche |
| --- | --- | --- | --- |
| YouTube | premier passage, 2, 3, 5 | 10 616 sur 16 080 | [data/raw/youtube/SOURCE.md](data/raw/youtube/SOURCE.md) |
| Google Trends | premier passage, 2 | 3 441 sur 17 040 | [data/raw/google_trends/SOURCE.md](data/raw/google_trends/SOURCE.md) |

Ces données ne sont pas encore jointes au dataset fusionné : elles serviront au livrable 2.

## Organisation du dépôt

```
ML-Project/
├── PLAN.md, CONTRACTS.md      plan et règles communes
├── members/                   une fiche par membre (P1…P5)
├── data/
│   ├── raw/<source>/          brut, tel que reçu + SOURCE.md (kaggle, imdb, tmdb, omdb, wikidata, youtube, google_trends, wikipedia)
│   ├── sample/                20 identifiants pour le test de fusion
│   ├── interim/               movies_merged_v0.csv (P2), wikidata_films.csv (P5)
│   └── processed/             movies_clean_v1.csv (sans OMDb), movies_clean.csv (version finale, P3)
├── notebooks/                 un notebook par bloc : 01 métier … 05 clustering
├── src/movies/                code partagé
│   ├── ids.py, schema.py, target.py   contrats (clé, colonnes, class)
│   ├── io.py, config.py               chemins, chargement et enregistrement (load_clean, save_figure, save_table)
│   ├── validate.py                    vérification d'un fichier brut
│   ├── collect/                       un collecteur par source :
│   │     kaggle, imdb, tmdb (+ tmdb_audit), omdb, wikidata      sources principales
│   │     wikipedia, youtube, google_trends (+ films, combine)    sources « hype »
│   ├── merge.py                       fusion (P2)
│   ├── cleaning.py                    fonctions et journal de nettoyage (P3)
│   └── track_record.py                historique des équipes et concurrence (livrable 2)
├── tests/                     tests des contrats, de la fusion, du nettoyage et des collecteurs
├── reports/
│   ├── rapport/               page de garde (000), puis une section Markdown par chapitre (00 … 05, 01b sources « hype »)
│   ├── figures/               business/ (P1), preparation/ (P3), analysis/ (P4), clustering/ (P5)
│   ├── tables/preparation/    tableaux de l'audit et des règles de nettoyage, 01 à 31 (P3)
│   └── cleaning_log.csv       journal de chaque opération de nettoyage (P3)
└── docs/                      fiche projet, plan, dictionnaire, trace de la fusion, journal de préparation, guides de collecte
```

## Répartition

| Qui | Source | Étape CRISP-DM | Notebook |
| --- | --- | --- | --- |
| P1 | Kaggle | Compréhension du métier, rapport | `01_business_understanding` |
| P2 | IMDb | Compréhension des données, fusion, données « hype » | `02_data_understanding_merge` |
| P3 | TMDB | Préparation | `03_data_preparation` |
| P4 | OMDb | Analyse descriptive | `04_descriptive_analysis` |
| P5 | Wikidata | Clustering | `05_clustering` |

## Commandes utiles

```bash
# Vérifier un fichier brut (clé IMDb, nom du fichier, fiche SOURCE.md)
python -m movies.validate data/raw/tmdb/tmdb_20261212.csv --source tmdb
python -m movies.validate data/raw/kaggle/kaggle_20261214_imdb5000.csv --source kaggle --key movie_imdb_link

# Bilan de la collecte TMDB (lecture seule, sert à la fiche de source)
python -m movies.collect.tmdb_audit

# Refaire la fusion des sources (P2)
python -m movies.merge

# Regrouper les parts des collectes partagées en un fichier daté par source
python -m movies.collect.combine youtube google_trends

# Calculer l'historique des équipes et la concurrence (livrable 2)
python -m movies.track_record

# Lancer les tests (et les exemples des docstrings)
pytest
```

## Règles de travail

- Une branche par membre (`p1-metier`, `p2-data`, `p3-preparation`, `p4-analyse`, `p5-clustering`), fusion dans `main` par pull request.
- On ne modifie jamais `data/raw/` à la main ; le nettoyage est reproductible dans `03_data_preparation`.
- `class` se calcule uniquement avec `movies.target` ; les noms de colonnes viennent de `movies.schema`.
- **Aucune clé d'API dans le code ni dans git** (`.env` est ignoré). Les collecteurs n'affichent jamais d'URL ni de message d'erreur brut, qui contiennent la clé.
- Pas de `git add .` : on ajoute les fichiers un par un, pour ne pas pousser de données ou de clés par erreur.
- Si plusieurs branches sont ouvertes en même temps, utiliser un worktree par branche (`git worktree add <dossier> <branche>`), sans changer de branche dans un dossier où une collecte tourne.
- IA autorisée comme assistant : chacun comprend, teste et sait expliquer son code à l'oral.
