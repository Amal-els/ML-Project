# Introduction et compréhension du métier

> Rédigé par P1. Code : `notebooks/01_business_understanding.ipynb`. Figures : `reports/figures/business/`.

## 1. Contexte

L'industrie du cinéma est un secteur à haut risque. Produire un film coûte de quelques centaines de milliers à plus de 300 millions de dollars, et presque toute la dépense est engagée avant que le public n'ait vu le film. Une fois le film sorti, les écarts sont considérables : certains films rapportent des dizaines de fois leur budget, beaucoup ne le remboursent pas.

Les studios, les distributeurs et les financeurs ont donc besoin d'estimer, **au moment de décider** (accord de production, budget, date de sortie), la probabilité qu'un film soit rentable. C'est l'objet du sujet 2 : utiliser le data mining pour prévoir le succès des films.

## 2. Objectifs

| Niveau | Objectif |
| --- | --- |
| Métier | Aider à décider si un projet de film a de bonnes chances d'être rentable, à partir de ce que l'on sait avant sa sortie. |
| Data mining | Définir une variable cible binaire `class` (succès / échec) ; constituer un jeu de données multi-sources ; le décrire et le segmenter (livrable 1) ; entraîner et comparer des modèles de classification de `class` (livrable 2). |
| Critère de réussite | Au livrable 2, un modèle nettement meilleur que la prédiction de la classe majoritaire (« échec », ≈ 57 % des films du dataset fusionné), sans utiliser d'information connue seulement après la sortie. |

## 3. Démarche CRISP-DM

Le projet suit les étapes de la méthode CRISP-DM. Chaque membre de l'équipe est responsable d'une étape et a collecté une source de données.

| Étape CRISP-DM | Contenu dans ce rapport | Responsable | Source collectée |
| --- | --- | --- | --- |
| 1. Compréhension du métier | Contexte, définition du succès et de `class` | P1 | Kaggle (2 datasets) |
| 2. Compréhension des données | Présentation des sources, fusion, dictionnaire, qualité | P2 | IMDb |
| 3. Préparation des données | Nettoyage, valeurs manquantes, nouvelles variables | P3 | API TMDB |
| 4. Analyse (descriptive) | Statistiques, distributions, corrélations | P4 | API OMDb |
| 4. Analyse (clustering) | K-means, CAH, ACP | P5 | Wikidata |
| 5–6. Modélisation, évaluation, déploiement | Livrable 2 | toute l'équipe | — |

La source Kaggle comprend deux datasets : *The Movies Dataset* (45 416 films, extraction TMDB de 2017, avec budget et recettes mondiales) et *IMDB 5000 Movie Dataset* (4 919 films, extraits des pages IMDb, qui ajoutent la classification d'âge, les acteurs principaux et les recettes aux États-Unis).

Les cinq sources sont reliées par une clé commune, l'**identifiant IMDb** (`tt` suivi d'au moins 7 chiffres). Les règles communes (noms des colonnes, formats, valeurs manquantes) sont fixées dans `CONTRACTS.md` et appliquées par le code partagé `src/movies/`.

## 4. Définition du succès : la variable `class`

### 4.1 Règle retenue

```
ROI   = recettes mondiales / budget de production
class = 1 (succès)  si ROI ≥ 2
class = 0 (échec)   si ROI < 2
class non définie   si le budget ou les recettes sont inconnus (ou nuls)
```

La règle est implémentée une seule fois (`movies.target.compute_class`) et le seuil est une constante (`SUCCESS_ROI_THRESHOLD = 2.0`), ce qui garantit que toute l'équipe utilise la même définition.

### 4.2 Justification

**Sens métier.** Le budget publié ne couvre que la production. Il faut y ajouter le marketing et la distribution, souvent 50 à 100 % du budget de production pour un film de studio, et les salles conservent environ la moitié du box-office. Un film ne devient rentable pour ses producteurs qu'autour de 2 à 2,5 fois son budget. Avec un seuil de 1, un film qui perd de l'argent serait compté comme un succès.

**Distribution observée.** Sur les 5 375 films du dataset Kaggle qui ont un budget et des recettes, le ROI médian est de **2,06** : le seuil de 2 se situe au centre de la distribution (figure 1).

![Figure 1 — Distribution du ROI (échelle logarithmique) et seuil de succès](../figures/business/roi_distribution.png)

*Figure 1 : la distribution du ROI est à peu près symétrique sur l'échelle logarithmique et centrée près de 2. Les valeurs extrêmes (ROI < 0,01 ou > 100) viennent surtout de montants mal saisis, traités à la préparation.*

**Équilibre des classes.** Le tableau 1 montre la part de films à succès selon le seuil, sur le dataset Kaggle et sur le dataset fusionné de l'équipe. Ce dernier contient plus de films récents et de petits films, qui réussissent moins souvent. Avec un seuil de 2, on obtient 51 % de succès sur Kaggle et environ 43 % sur le dataset fusionné : aucune classe n'est rare, un rééchantillonnage ne sera pas indispensable au livrable 2.

| Seuil de ROI | Films étiquetés | 1,0 | 1,5 | **2,0** | 2,5 | 3,0 |
| --- | --- | --- | --- | --- | --- | --- |
| Kaggle (*The Movies Dataset*) | 5 375 | 70,2 % | 59,6 % | **51,2 %** | 42,8 % | 36,1 % |
| Dataset fusionné v0 (montants TMDB) | 11 540 | 62,0 % | 50,7 % | **42,6 %** | 35,5 % | 29,8 % |

*Tableau 1 : part de films à succès (`class = 1`) selon le seuil. Pour le dataset fusionné, calcul provisoire avec les montants TMDB, hors montants inférieurs à 10 000 $ (aberrants) ; la version définitive est calculée après le nettoyage.*

**Pourquoi pas un seuil de 1,5, qui donnerait 50 / 50 sur le dataset fusionné ?** Parce que le seuil doit d'abord avoir un sens métier : un film qui rapporte 1,5 fois son budget perd en général de l'argent une fois le marketing et la part des salles déduits. On accepte un léger déséquilibre (43 / 57) plutôt que d'appeler « succès » des films non rentables.

**Stabilité entre sources.** Pour les 5 015 films présents à la fois dans Kaggle et dans TMDB, la classe calculée est la même dans **96,8 %** des cas. La définition ne dépend donc presque pas de la source utilisée.

**Effet de l'époque.** La part de succès est plus élevée pour les films anciens (figure 2). Ce résultat traduit probablement un biais de survie : pour les films d'avant 1980, ce sont surtout les chiffres des grands succès qui ont été conservés. L'année de sortie sera donc une variable explicative à interpréter avec prudence.

![Figure 2 — Part de films à succès par décennie](../figures/business/class_by_decade.png)

**Un premier lien avec une variable connue avant la sortie.** En croisant `class` avec la classification d'âge du second dataset Kaggle, les films tous publics réussissent plus souvent (tableau 2). C'est un premier signe que des variables connues avant la sortie peuvent aider à prévoir `class`.

| Classification | G | PG | PG-13 | R |
| --- | --- | --- | --- | --- |
| Part de succès | 67,1 % | 62,1 % | 55,8 % | 51,8 % |
| Films | 85 | 493 | 1 086 | 1 389 |

*Tableau 2 : part de succès par classification d'âge (films présents dans les deux datasets Kaggle).*

### 4.3 Limites de cette définition

- Les montants ne sont pas corrigés de l'inflation. Le ROI, qui est un ratio, n'est pas affecté, mais le budget en valeur absolue l'est.
- Les recettes ne comptent que le box-office en salles : ni la vidéo, ni la télévision, ni le streaming.
- `class` utilise les recettes **mondiales**. Les recettes aux États-Unis du second dataset Kaggle (en médiane 59 % des recettes mondiales) ne servent pas à la calculer : elles sous-estimeraient le succès.
- Le budget publié est parfois une estimation et ne comprend pas le marketing.
- `class` ne peut être calculée que pour les films dont le budget et les recettes sont connus : seulement 11,8 % des films du dataset Kaggle. D'où la collecte de plusieurs sources (TMDB, Wikidata) pour augmenter le nombre de films étiquetés.

## 5. Variables exclues au livrable 2 (fuite de données)

Le modèle du livrable 2 doit prévoir le succès d'un film **avant sa sortie**. Toute variable connue seulement après la sortie provoquerait une fuite de données : le modèle serait excellent en test mais inutilisable en pratique.

| Exclues des variables explicatives | Raison |
| --- | --- |
| `revenue_usd`, `roi`, `us_gross_usd` | Recettes : servent à calculer `class` ou en sont très proches |
| `imdb_rating`, `imdb_votes`, `tmdb_vote_average`, `tmdb_vote_count`, `tmdb_popularity` | Réaction du public après la sortie |
| `metascore`, `rt_score` | Critiques publiées à la sortie |
| `awards_wins`, `awards_nominations` | Attribuées après la sortie |

Variables explicatives autorisées : budget, genres, durée, langue originale, pays, sociétés de production, réalisateur, acteurs principaux, classification d'âge, date de sortie (année, mois). Les « j'aime » Facebook du second dataset Kaggle, mesurés en 2016 après la sortie des films, sont aussi exclus. La liste exacte est `schema.LEAKAGE_COLUMNS` dans le code. Les variables exclues restent utilisées au livrable 1, pour l'analyse descriptive et le clustering.
