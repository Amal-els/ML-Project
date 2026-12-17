# Dictionnaire des variables

Ce document décrit chaque colonne des fichiers de données du projet : ce qu'elle contient, d'où elle vient, combien de valeurs manquent, et si elle peut servir à prédire `class` au livrable 2.

| Fichier | Lignes × colonnes | Rôle | Détail |
| --- | --- | --- | --- |
| `data/raw/<source>/…` | selon la source | Données brutes, telles que reçues | Fiche `SOURCE.md` de chaque source |
| `data/interim/movies_merged_v0.csv` | 25 758 × 127 | Fusion des sources, sans arbitrage (P2) | Section 3 ci-dessous et [merge_trace.md](merge_trace.md) |
| `data/processed/movies_clean.csv` | 22 922 × 58 | **Dataset propre**, une valeur par variable (P3) | Section 2 ci-dessous, `reports/rapport/02_preparation.md` et `docs/journal_preparation.md` |
| `data/raw/wikipedia`, `youtube`, `google_trends` | 3 441 à 10 616 films | Attente du public avant la sortie (P2), **pas encore jointes** | Section 4 |
| calculées par `src/movies/track_record.py` | 25 758 × 33 | Historique des équipes et concurrence, **pas encore générées** | Section 5 |

Chiffres calculés le 17/12/2026 sur la version finale de `movies_clean.csv` (avec OMDb). Lecture conseillée : `movies.io.load_clean()`.

---

## 1. Conventions

**Colonne « Fuite »** : peut-on utiliser la variable pour prédire `class` au livrable 2 ?

| Valeur | Sens |
| --- | --- |
| non | Connue avant la sortie du film : utilisable comme variable explicative |
| **oui** | Connue seulement après la sortie : interdite (liste `schema.LEAKAGE_COLUMNS`) |
| **à surveiller** | Colonne technique, absente de `LEAKAGE_COLUMNS`, mais liée à la notoriété du film, donc en partie à son succès (voir 2.6). À ne pas utiliser telle quelle |

**Colonnes « % vides »** : part de cellules vides sur les 22 922 films, puis sur les 10 810 films qui ont une `class` (ceux du livrable 2).

**Types** : `texte` ; `multi` = plusieurs valeurs séparées par `|` sans espace (`Action|Drama`) ; `0/1` = indicatrice. Dans le CSV, une colonne entière qui contient des vides est écrite en réel (`class` vaut `1.0` ou `0.0`) ; les indicateurs `in_*` sont écrits `True` / `False`.

**Origine** : quand plusieurs sources donnent la même information, le dataset propre garde la **première source renseignée** dans l'ordre indiqué (`cleaning.coalesce`). Ordre par défaut : IMDb > TMDB > Kaggle > OMDb > Wikidata. Seules les 5 sources du contrat (`schema.SOURCES`) sont lues : les colonnes du second dataset Kaggle (IMDB 5000) ne sont reprises dans aucune variable (voir 3.3).

---

## 2. Dataset propre : `data/processed/movies_clean.csv`

### 2.1 Identification et dates

| Variable | Type | Description | Valeurs | Origine | % vides | % vides (avec `class`) | Fuite |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `imdb_id` | texte | Identifiant IMDb, clé commune, une ligne par film | `tt` + au moins 7 chiffres | toutes (contrat C1) | 0 | 0 | non |
| `title` | texte | Titre principal | 22 070 titres distincts | IMDb > OMDb | 0 | 0 | non |
| `original_title` | texte | Titre dans la langue d'origine | | IMDb | 0 | 0 | non |
| `year` | entier | Année de sortie | 1980 à 2024 (médiane 2011) | IMDb > OMDb | 0 | 0 | non |
| `release_date` | date | Date de sortie (souvent la première sortie, festival compris) | `AAAA-MM-JJ` | fusionnée par P2 : TMDB > Wikidata > Kaggle > OMDb | 0,04 (10 films) | 0 | non |
| `release_month` | entier | Mois de sortie | 1 à 12 ; **vide si la date est un 1er janvier** (date par défaut quand seule l'année est connue, décision 5) | calculée (P3) | 5,4 | 1,3 | non |

`year` et l'année de `release_date` diffèrent pour 1 817 films (7,9 %) : `year` est l'année IMDb, `release_date` peut être une sortie en festival ou dans un autre pays (décision 11 du journal de préparation, `docs/journal_preparation.md`).

### 2.2 Description du film (connue avant la sortie)

| Variable | Type | Description | Valeurs | Origine | % vides | % vides (avec `class`) | Fuite |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `runtime_min` | réel | Durée | 40 à 566 min (médiane 100) ; films de moins de 40 min retirés | fusionnée par P2 : IMDb > TMDB > Kaggle > IMDB 5000 > OMDb ; 157 valeurs imputées (KNN, k = 20) | 0 | 0 | non |
| `genres` | multi | Genres | 25 genres IMDb, 627 combinaisons | IMDb > OMDb | 0,4 | 0 | non |
| `original_language` | texte | Langue originale | code ISO 639-1 (`en`, `fr`…), 95 langues | TMDB > Kaggle | 4,6 | 0,5 | non |
| `original_language_grouped` | texte | Langue originale, les 10 plus fréquentes gardées, les autres regroupées | `en`, `fr`, `es`, `ja`, `it`, `zh`, `ru`, `hi`, `de`, `ko`, `other` | calculée (P3, `cleaning.top_categories`, k = 10) | 4,6 | 0,5 | non |
| `countries` | multi | Pays de production | codes ISO 3166-1 (`US`, `FR`) ; noms OMDb convertis | TMDB > Kaggle > OMDb | 0,1 | 0 | non |
| `production_companies` | multi | Sociétés de production | 18 006 combinaisons | TMDB > Kaggle | 11,0 | 2,7 | non |
| `director` | multi | Réalisateur(s) | noms | IMDb > OMDb | 0,2 | 0 | non |
| `content_rating` | texte | Classification d'âge américaine, regroupée en 5 groupes (décision 10) | `G` 355, `PG` 2 047, `PG-13` 3 522, `R` 6 879, `NC-17` 41 ; « Not Rated » et « Unrated » → vide | OMDb | 44,0 | 25,8 | non |
| `in_collection` | 0/1 | 1 si TMDB range le film dans une saga | 1 : 4 008 films ; vide si le film est absent de TMDB et de Kaggle | `belongs_to_collection` de TMDB ou Kaggle (P3) | 4,6 | 0,5 | **à surveiller** |

### 2.3 Montants et variable cible

| Variable | Type | Description | Valeurs | Origine | % vides | % vides (avec `class`) | Fuite |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `budget_usd` | réel | Budget de production | dollars courants (non corrigés de l'inflation), de 10 000 $ à 490 M$, médiane 8 M$ | TMDB > Kaggle > Wikidata ; **vide si deux sources diffèrent de plus d'un facteur 2** ; règles A à C | 41,9 | 0 | non |
| `revenue_usd` | réel | Recettes mondiales en salle | dollars courants, médiane 3,9 M$ | TMDB > Kaggle > Wikidata (mondiales, puis « non précisées ») ; jamais les recettes des États-Unis seules ; règles B à E | 16,4 | 0 | **oui** |
| `roi` | réel | Retour sur investissement : `revenue_usd / budget_usd` | médiane 1,50 ; maximum 12 945 (*Paranormal Activity*) | `movies.target.compute_roi` | 52,8 | 0 | **oui** |
| `class` | 0/1 | **Variable cible** : 1 (succès) si `roi ≥ 2`, 0 sinon | 4 505 succès, 6 305 échecs (41,7 % de succès) | `movies.target.compute_class` (contrat C4) | 52,8 | 0 | **oui** |
| `budget_usd_source` | texte | Source du budget retenu | `tmdb` 10 678, `kaggle` 1 679, `wikidata` 968 | P3 (`coalesce`) | 41,9 | 0 | **à surveiller** |
| `revenue_usd_source` | texte | Source des recettes retenues | `tmdb` 18 519, `wikidata` 616, `kaggle` 33 | P3 (`coalesce`) | 16,4 | 0 | **à surveiller** |

### 2.4 Réception du film (connue après la sortie)

Toutes ces variables sont interdites comme variables explicatives au livrable 2. Elles servent à l'analyse descriptive et au clustering.

| Variable | Type | Description | Valeurs | Origine | % vides | % vides (avec `class`) | Fuite |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `imdb_rating` | réel | Note moyenne IMDb | 1 à 9,7 (médiane 6,3) | IMDb > OMDb | 1,9 | 0,4 | **oui** |
| `imdb_votes` | entier | Nombre de votes IMDb | 5 à 3,3 millions (médiane 5 277) | IMDb > OMDb | 1,8 | 0,4 | **oui** |
| `tmdb_vote_average` | réel | Note moyenne TMDB | 0,5 à 10 ; une note de 0 → vide (décision 6) | TMDB > Kaggle | 7,4 | 1,9 | **oui** |
| `tmdb_vote_count` | entier | Nombre de votes TMDB | 0 à 42 241 | TMDB > Kaggle | 4,6 | 0,5 | **oui** |
| `tmdb_popularity` | réel | Indice de popularité TMDB au jour de la collecte (2017 pour Kaggle) | 0 à 113 | TMDB > Kaggle | 4,6 | 0,5 | **oui** |
| `metascore` | réel | Note de la presse (Metacritic) | 1 à 100 (médiane 57) | OMDb > Wikidata | 51,8 | 32,4 | **oui** |
| `rt_score` | réel | Part de critiques positives (Rotten Tomatoes) | 0 à 100 ; 0 = vraiment 0 % de critiques positives | OMDb > Wikidata | 40,5 | 22,2 | **oui** |
| `awards_wins` | entier | Prix gagnés (total, Oscars compris) | 0 à 408 | texte `Awards` d'OMDb > Wikidata | 24,9 | 14,8 | **oui** |
| `awards_nominations` | entier | Nominations (total) | 0 à 436 | texte `Awards` d'OMDb > Wikidata | 24,9 | 14,8 | **oui** |

### 2.5 Traçabilité

| Variable | Type | Description | Valeurs | Origine | % vides | Fuite |
| --- | --- | --- | --- | --- | --- | --- |
| `in_tmdb` | booléen | Le film est dans la collecte TMDB | 19 383 films | P2 (fusion) | 0 | **à surveiller** |
| `in_wikidata` | booléen | Le film est dans la collecte Wikidata (P5 : budget, recettes ou prix) | 6 205 | P2 | 0 | **à surveiller** |
| `in_kaggle` | booléen | Le film est dans *The Movies Dataset* (Kaggle) | 13 277 | P2 | 0 | **à surveiller** |
| `in_kaggle_imdb5000` | booléen | Le film est dans *IMDB 5000 Movie Dataset* (Kaggle) | 4 461 | P2 | 0 | **à surveiller** |
| `in_omdb` | booléen | Le film est dans OMDb | 22 914 | P2 | 0 | **à surveiller** |
| `n_sources` | entier | Nombre de sources où le film figure, IMDb compris | 2 à 6 | P2 | 0 | **à surveiller** |
| `runtime_imputed` | 0/1 | 1 si la durée a été imputée (KNN) | 157 films | P3 | 0 | non |

Il n'y a pas de colonne `in_imdb` : la fusion ne garde que des films présents dans IMDb (voir [merge_trace.md](merge_trace.md), section 3).

### 2.6 Pourquoi certaines colonnes sont « à surveiller »

Ces colonnes ne sont pas dans `LEAKAGE_COLUMNS`, mais elles dépendent de la **notoriété** du film, qui vient en partie de son succès. Taux de succès sur les 10 810 films avec `class` :

| Colonne | Taux de succès | Explication |
| --- | --- | --- |
| `in_collection` | 68,0 % si 1, 34,0 % si 0 | Un film n'entre dans une saga TMDB que lorsqu'une suite existe. Le **premier** film d'une franchise est donc marqué parce qu'il a eu assez de succès pour qu'on lui donne une suite : c'est connu après sa sortie |
| `n_sources` | 64,4 % avec 6 sources, 34,7 % avec 3 | Plus un film est connu, plus il est documenté par de nombreuses sources |
| `in_wikidata` | 53,1 % si présent, 34,5 % sinon | Wikidata renseigne surtout les montants des films connus |
| `in_kaggle_imdb5000` | 51,6 % si présent, 36,6 % sinon | Ce dataset a été construit à partir des pages IMDb les plus consultées |
| `budget_usd_source`, `revenue_usd_source` | | Indiquent quelle source a été retenue ; ils servent à la traçabilité, pas à la prédiction |

**Recommandation pour le livrable 2** : ne pas utiliser `in_*`, `n_sources` ni `*_source` comme variables explicatives. Remplacer `in_collection` par l'indicateur « suite », connu avant la sortie : un film est une suite s'il a dans sa saga un film **sorti avant lui** (`collection_prior_films > 0`, section 5). Taux de succès : 65,6 % pour les suites, 39,0 % pour les autres.

### 2.7 Indicatrices de genre (21 colonnes)

Une colonne `genre_<nom>` par genre présent au moins 50 fois (`MIN_GENRE_COUNT`), calculée à partir de `genres` (`cleaning.multi_hot`). Valeur 1 si le film a ce genre, 0 sinon, **vide si `genres` est vide** (0,4 % des films). Un film peut avoir plusieurs genres. Fuite : non.

| Colonne | Films | Colonne | Films | Colonne | Films |
| --- | --- | --- | --- | --- | --- |
| `genre_drama` | 11 862 | `genre_mystery` | 1 788 | `genre_sci_fi` | 1 072 |
| `genre_comedy` | 8 161 | `genre_documentary` | 1 526 | `genre_history` | 870 |
| `genre_action` | 4 568 | `genre_animation` | 1 492 | `genre_music` | 748 |
| `genre_crime` | 3 552 | `genre_fantasy` | 1 412 | `genre_sport` | 475 |
| `genre_romance` | 3 411 | `genre_biography` | 1 331 | `genre_war` | 403 |
| `genre_adventure` | 3 239 | `genre_family` | 1 256 | `genre_musical` | 291 |
| `genre_thriller` | 3 071 | `genre_horror` | 2 470 | `genre_western` | 91 |

Genres trop rares, sans indicatrice : *News* (16 films), *Reality-TV* (5), *Adult* (1) et *Talk-Show* (1).

### 2.8 Variables du contrat absentes du dataset propre

| Variable | Pourquoi elle est absente |
| --- | --- |
| `main_actors` | Ajoutée au schéma par P1 le 14/12 pour nommer les acteurs d'IMDB 5000 à la fusion, arrivée dans main le 17/12. Écartée du dataset propre (`NOT_IN_CLEAN`, notebook 03, section 0), prévue pour le livrable 2 ; elle reste dans la v0 (`main_actors__omdb`) |
| `us_gross_usd` | Recettes des États-Unis seulement : pas utilisée pour `class` (décision 9), écartée du dataset propre (`NOT_IN_CLEAN`, notebook 03, section 0) ; elle reste dans la v0 (`us_gross_usd__omdb`, `us_gross_usd__kaggle_imdb5000`) |

---

## 3. Dataset fusionné : `data/interim/movies_merged_v0.csv`

### 3.1 Nommage

Une ligne par film (25 758 films, tous présents dans IMDb et ayant au moins un montant connu). Chaque colonne porte le **suffixe de sa source** : `budget_usd__tmdb` est le budget selon TMDB. Aucun désaccord entre sources n'est arbitré à ce stade.

| Suffixe | Source | Colonnes |
| --- | --- | --- |
| `__imdb` | IMDb (fichiers officiels) | 16 |
| `__tmdb` | API TMDB | 16 |
| `__kaggle` | *The Movies Dataset* (Kaggle) | 18 |
| `__kaggle_imdb5000` | *IMDB 5000 Movie Dataset* (Kaggle) | 19 |
| `__omdb` | API OMDb | 31 |
| `__wikidata` | Wikidata | 18 |
| sans suffixe | `imdb_id`, `release_date` et `runtime_min` (déjà combinées par P2), 5 indicateurs `in_*`, `n_sources` | 9 |

### 3.2 Colonnes canoniques disponibles par source

| Variable | Sources dans la v0 |
| --- | --- |
| `title`, `year`, `genres`, `director` | IMDb, OMDb |
| `original_title` | IMDb |
| `original_language`, `production_companies` | TMDB, Kaggle |
| `countries` | TMDB, Kaggle, IMDB 5000, OMDb |
| `content_rating` | IMDB 5000, OMDb |
| `main_actors` | OMDb |
| `budget_usd` | TMDB, Kaggle, Wikidata (et `budget__kaggle_imdb5000`, en monnaie locale) |
| `revenue_usd` | TMDB, Kaggle ; Wikidata en 3 colonnes : `revenue_worldwide_usd`, `revenue_unspecified_usd`, `revenue_usa_usd` |
| `us_gross_usd` | IMDB 5000, OMDb |
| `imdb_rating`, `imdb_votes` | IMDb, IMDB 5000, OMDb |
| `tmdb_vote_average`, `tmdb_vote_count`, `tmdb_popularity` | TMDB, Kaggle |
| `metascore`, `rt_score` | OMDb, Wikidata |
| `awards_wins`, `awards_nominations` | Wikidata (OMDb : texte `Awards__omdb`, converti par P3) |

Les autres colonnes de la v0 (équipe complète IMDb, mots-clés, informations Wikidata sur les studios, suites et adaptations, « j'aime » Facebook d'IMDB 5000…) sont décrites dans [merge_trace.md](merge_trace.md) et dans la fiche de chaque source.

### 3.3 Second dataset Kaggle (IMDB 5000) : non repris dans le dataset propre

La préparation ne lit que les 5 sources du contrat (`schema.SOURCES` : `imdb`, `tmdb`, `kaggle`, `omdb`, `wikidata`). Les colonnes `__kaggle_imdb5000` ne participent donc à aucune variable du dataset propre ; seul l'indicateur `in_kaggle_imdb5000` est gardé. Cela écarte aussi les budgets en monnaie locale de ce dataset (fiche `data/raw/kaggle/SOURCE.md`). Conséquence mesurée : 449 films du dataset propre ont un budget IMDB 5000 mais pas de `budget_usd` (une partie a été vidée volontairement par les règles de la préparation).

---

## 4. Sources « avant la sortie » (pas encore jointes)

Ces trois sources mesurent l'attente du public **avant** la sortie. Elles ne sont ni dans la v0 ni dans le dataset propre : elles seront jointes sur `imdb_id` pour le livrable 2. Description complète des colonnes : fiche de chaque source et `reports/rapport/01b_sources_hype.md`.

| Source | Fichier(s) | Films | Dont dans le dataset propre | Dont avec `class` | Variables interdites (fuite) |
| --- | --- | --- | --- | --- | --- |
| Wikipedia | `data/raw/wikipedia/wikipedia_20261215.csv` | 5 986 | 5 435 | 2 598 | aucune |
| YouTube | `data/raw/youtube/youtube_*_progress.csv` | 10 616 | 10 022 | 4 677 | `yt_views_today_max`, `yt_likes_today_max` (mesurées au jour de la collecte) |
| Google Trends | `data/raw/google_trends/google_trends_*_progress.csv` | 3 441 | 3 226 | 1 389 | aucune |

| Source | Variables utilisables pour la prédiction |
| --- | --- |
| Wikipedia | `pageviews_7d`, `pageviews_30d`, `pageviews_90d`, `days_with_data_90d` (un 0 signifie souvent « pas de page avant la sortie ») |
| YouTube | `yt_trailers_found`, `yt_trailers_before_release`, `yt_days_first_trailer_before_release` (fiable seulement si positif), `yt_official_channel`, `yt_trailer_duration_s` |
| Google Trends | `trends_vs_movie_7d`, `trends_vs_movie_30d`, `trends_vs_movie_90d`, `trends_growth_7d_vs_90d`, `trends_peak_day` |

---

## 5. Historique des équipes et concurrence : `src/movies/track_record.py`

Ce module calcule, pour chaque film, ce que ses équipes avaient fait **avant** lui. Les valeurs ne sont pas encore écrites dans un fichier :

```bash
python -m movies.track_record      # environ 1 seconde -> data/interim/track_record_features.csv
```

### 5.1 Méthode

1. Pour chaque film de la v0 : date de sortie, recettes (TMDB > Wikidata mondiales > Kaggle > Wikidata non précisées), budget (TMDB > Wikidata > Kaggle), ROI, succès (ROI ≥ 2) et note IMDb.
2. Pour chaque personne d'un rôle (réalisateur, scénariste…), on cumule ses films **sortis strictement avant** la date du film. Les films sortis le même jour ne comptent pas.
3. Pour un film, `<rôle>_prior_films` est le maximum sur les personnes du rôle, et chaque `<rôle>_prior_mean_*` est la moyenne, sur ces personnes, de leurs moyennes passées.

### 5.2 Colonnes (33)

| Colonne | Description |
| --- | --- |
| `<rôle>_prior_films` | Nombre de films antérieurs de la personne la plus expérimentée du rôle |
| `<rôle>_prior_mean_revenue` | Recettes moyennes de leurs films antérieurs (USD) |
| `<rôle>_prior_mean_roi` | ROI moyen de leurs films antérieurs |
| `<rôle>_prior_mean_success` | Part de succès (ROI ≥ 2) de leurs films antérieurs |
| `<rôle>_prior_mean_rating` | Note IMDb moyenne de leurs films antérieurs |
| `competition_films` | Nombre d'autres films sortis à 3 jours près |
| `competition_budget_usd` | Budget total de ces films concurrents |

Rôles (6) : `director` (`directors__imdb`), `writer` (`writers__imdb`), `cast` (`castNames__imdb`), `producer` (`producerNames__imdb`), `composer` (`composerNames__imdb`) et `collection` (`belongs_to_collection__tmdb` : les films antérieurs de la même saga). 6 rôles × 5 mesures + 2 colonnes de concurrence + `imdb_id` = 33 colonnes.

Couverture sur les 10 810 films avec `class` : réalisateur avec au moins un film antérieur 64,2 % ; acteurs 85,7 % ; suite d'une saga (`collection_prior_films > 0`) 10,2 %.

### 5.3 Limites

| Limite | Conséquence |
| --- | --- |
| « Antérieur » = antérieur **dans la v0** | Seuls les films de la v0 (ceux qui ont un montant) sont comptés, pas toute la filmographie |
| `prior_mean_rating` | La note IMDb d'un film ancien est mesurée aujourd'hui : elle intègre des votes postérieurs à la sortie du film étudié (petite fuite, à signaler) |
| Montants bruts de la v0 | Les règles de nettoyage (A à E) et l'ordre de priorité de P3 (TMDB > Kaggle > Wikidata) ne sont pas appliqués : le succès passé peut différer de la `class` du dataset propre |
| Date de sortie | Celle de la v0 (souvent la première sortie, festival compris) |
