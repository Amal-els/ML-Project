<!--
Notes d'assemblage (invisibles dans le rendu) :
- Ordre : ce fichier, puis 00_introduction, 01_donnees_sources, 01b_sources_hype, 02_preparation,
  03_analyse, 04_clustering, 05_conclusion.
- Chapitres numérotés dans le titre de chaque section (« # 4. Préparation des données »).
- Figures et tableaux numérotés « Figure c.n » et « Tableau c.n », c = numéro du chapitre.
- Avant l'export : compléter les noms et l'enseignante.
-->

# Prévision du succès des films

**Projet Data Mining — Sujet 2 · Livrable 1**

Compréhension, préparation et analyse des données (méthode CRISP-DM)

Module Machine Learning & Data Mining · GL4, semestre 1

Enseignante : _à compléter_

Dépôt : jeudi 17 décembre 2026

## Équipe

| Membre | Nom | Source collectée | Rôle dans le projet | Chapitres |
| --- | --- | --- | --- | --- |
| P1 | _à compléter_ | Kaggle (2 datasets) | Compréhension du métier, définition de `class`, assemblage du rapport | 1, 7 |
| P2 | _à compléter_ | IMDb | Compréhension des données : fusion des sources, dictionnaire, sources complémentaires | 2, 3 |
| P3 | _à compléter_ | API TMDB | Préparation des données : audit, nettoyage, valeurs manquantes, nouvelles variables | 4 |
| P4 | _à compléter_ | API OMDb | Analyse descriptive | 5 |
| P5 | _à compléter_ | Wikidata | Clustering | 6 |

Les sources complémentaires (Wikipedia, Google Trends, YouTube) et une partie d'OMDb ont été collectées en commun, la collecte étant répartie entre les membres.

## Résumé

Ce rapport présente le premier livrable d'un projet de data mining dont le but est de prévoir le succès commercial d'un film avant sa sortie. Un film est considéré comme un succès si ses recettes mondiales atteignent au moins deux fois son budget de production.

Cinq sources ont été collectées et fusionnées sur l'identifiant IMDb : IMDb, TMDB, Wikidata, deux datasets Kaggle et OMDb. La fusion compte 25 758 films. La préparation tranche les désaccords entre sources et corrige les montants aberrants. Le dataset préparé compte ensuite 22 922 films sortis de 1980 à 2024, dont 10 810 ont une classe (41,7 % de succès).

L'analyse descriptive montre qu'aucune variable connue avant la sortie ne sépare fortement les succès des échecs. Les liens les plus nets sont l'appartenance à une saga, en partie mécanique, puis le budget (lien en U), la langue originale, le mois de sortie et la classification d'âge. Le clustering fait apparaître cinq profils, dont le taux de succès varie de 23 % à 56,5 %. Ce lien vient surtout de la note du public, connue seulement après la sortie. Le livrable 2 devra donc s'appuyer sur des variables connues avant la sortie, que ce rapport prépare : attente du public, historique des équipes, suites.

## Sommaire

1. Introduction et compréhension du métier
2. Données sources et compréhension des données
3. Sources complémentaires : l'attente du public avant la sortie
4. Préparation des données
5. Analyse descriptive
6. Clustering
7. Conclusion

**Documents de référence (dans le dépôt).**

| Document | Fichier |
| --- | --- |
| Dictionnaire des variables | `docs/data_dictionary.md` |
| Trace de la fusion des sources | `docs/merge_trace.md` |
| Journal des décisions de préparation | `docs/journal_preparation.md` |
| Fiche de chaque source (origine, date, licence, méthode de collecte) | `data/raw/<source>/SOURCE.md` |
| Règles communes de l'équipe | `CONTRACTS.md` |

**Fichiers rendus.**

| Livrable | Fichier |
| --- | --- |
| Fichiers bruts de chaque source | `data/raw/<source>/`. Le fichier IMDb (167 Mo) dépasse la taille autorisée par GitHub ; il se reconstruit avec `python -m movies.collect.imdb` |
| Dataset fusionné | `data/interim/movies_merged_v0.csv` |
| Dataset préparé | `data/processed/movies_clean.csv` |
| Notebooks | `notebooks/01_business_understanding.ipynb` à `notebooks/05_clustering.ipynb` |
