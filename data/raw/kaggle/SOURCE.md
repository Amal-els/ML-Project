# Fiche de source — Datasets Kaggle

**Responsable** : P1 · Deux datasets, décrits l'un après l'autre :

| Fichier | Dataset | Colonne clé |
| --- | --- | --- |
| `kaggle_20261214.csv` | A. *The Movies Dataset* | `imdb_id` (`KEY_COLUMNS`) |
| `kaggle_20261214_imdb5000.csv` | B. *IMDB 5000 Movie Dataset* | `movie_imdb_link`, une URL IMDb (`EXTRA_KEY_COLUMNS`) |

Pourquoi deux : A est une extraction TMDB de 2017, donc proche de la source TMDB de P3 ; B vient des pages IMDb et apporte des variables absentes ailleurs (classification d'âge, acteurs principaux, mots-clés), ainsi qu'une mesure des recettes indépendante (États-Unis).

---

# A. The Movies Dataset

| Champ | Valeur |
| --- | --- |
| Origine (URL, dataset, endpoint) | Kaggle, *The Movies Dataset* (Rounak Banik), version 7 — https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset — fichier `movies_metadata.csv` |
| Date de collecte | 2026-12-14 |
| Fichier(s) | `data/raw/kaggle/kaggle_20261214.csv` (copie à l'identique de `movies_metadata.csv`, SHA-256 `37ec3227…71fa895fd`) |
| Nombre de lignes | 45 466 |
| Nombre de colonnes | 24 |
| Films distincts avec `imdb_id` valide | 45 416 (20 lignes sans identifiant exploitable, 30 doublons) |
| Films avec budget **et** recettes | 5 375 films distincts (budget > 0 et recettes > 0) |
| Conditions d'utilisation / licence | CC0 : Public Domain (indiquée sur la page Kaggle). Données d'origine extraites de TMDB et GroupLens (MovieLens) |
| Méthode de collecte (script, paramètres, filtres) | `kagglehub.dataset_download("rounakbanik/the-movies-dataset")` (aucun compte requis), puis copie sans modification. Aucun filtre |

Les autres fichiers du dataset (`credits.csv`, `keywords.csv`, `links.csv`, `ratings*.csv`) ne sont pas versionnés : `ratings.csv` fait 700 Mo et les notes d'utilisateurs MovieLens ne servent pas à définir `class`. Ils se retéléchargent avec la même commande si besoin.

## Colonnes

| Colonne brute | Type | Description | Colonne canonique (C3) |
| --- | --- | --- | --- |
| `imdb_id` | str | Identifiant IMDb (`tt` + 7 chiffres) | `imdb_id` |
| `id` | str | Identifiant TMDB | — (non canonique) |
| `title` | str | Titre | `title` |
| `original_title` | str | Titre original | `original_title` |
| `release_date` | date `AAAA-MM-JJ` | Date de sortie | `release_date` |
| `runtime` | float | Durée en minutes | `runtime_min` |
| `genres` | liste JSON (`[{'id':…, 'name':…}]`) | Genres | `genres` (à convertir en `A\|B`) |
| `original_language` | str ISO 639-1 | Langue originale | `original_language` |
| `production_countries` | liste JSON | Pays de production | `countries` (à convertir) |
| `production_companies` | liste JSON | Sociétés de production | `production_companies` (à convertir) |
| `budget` | int (texte) | Budget en USD, `0` = inconnu | `budget_usd` |
| `revenue` | float | Recettes mondiales en USD, `0` = inconnu | `revenue_usd` (**fuite**) |
| `vote_average` | float 0–10 | Note TMDB | `tmdb_vote_average` (**fuite**) |
| `vote_count` | float | Votes TMDB | `tmdb_vote_count` (**fuite**) |
| `popularity` | float | Popularité TMDB en 2017 | `tmdb_popularity` (**fuite**) |
| `belongs_to_collection` | dict JSON | Saga (ex. *Toy Story Collection*) | — (piste : variable « suite / franchise ») |
| `spoken_languages` | liste JSON | Langues parlées | — |
| `status` | str | `Released`, `Rumored`, `Post Production`… | — |
| `adult` | bool | Film pour adultes | — |
| `video` | bool | Sortie vidéo directe | — |
| `overview`, `tagline` | str | Résumé, accroche | — |
| `homepage`, `poster_path` | str | Liens | — |

Correspondance pour `merge.py` (P2) :

```python
"kaggle": {
    "runtime": "runtime_min",
    "budget": "budget_usd",
    "revenue": "revenue_usd",
    "production_countries": "countries",
    "vote_average": "tmdb_vote_average",
    "vote_count": "tmdb_vote_count",
    "popularity": "tmdb_popularity",
},
```

## Problèmes connus

- **Instantané de 2017** : seuls 38 films ont une date de sortie après juillet 2017 (sorties alors annoncées), sans recettes connues. Les films récents viennent de TMDB (P3) et Wikidata (P5).
- **Même origine que TMDB** : Kaggle est une extraction TMDB de 2017. Utile pour repérer les conflits (budget corrigé depuis, recettes mises à jour) et pour 360 films qui ont budget et recettes ici mais pas dans la collecte TMDB de P3.
- **`0` = valeur inconnue** : 80,4 % des budgets et 83,7 % des recettes valent `0` (règle C5 : traiter comme manquant).
- **Montants aberrants** : 245 budgets et 155 recettes entre 1 et 999 USD (ex. *The Prophecy* : budget `8`, recettes `16`) ; le montant est probablement saisi en millions. À traiter par P3.
- **3 lignes décalées** (index 19730, 29503, 35587) : un retour à la ligne dans `overview` a fait glisser les colonnes. `imdb_id` y contient une date, `budget` un chemin d'image. Exclues à la fusion.
- **Doublons** : 29 identifiants IMDb apparaissent deux fois. Les deux lignes sont identiques, sauf parfois `popularity` et `vote_count`. Garder la première à la fusion (`stage_source` refuse les doublons).
- **Colonnes en JSON Python** (`genres`, `production_companies`…) : listes de dictionnaires avec apostrophes, à lire avec `ast.literal_eval`, pas `json.loads`.
- `status` : 365 films non sortis (`Rumored`, `Planned`…) et 87 sans statut ; ils ont rarement budget et recettes.

## Vérification

```
python -m movies.validate data/raw/kaggle/kaggle_20261214.csv --source kaggle
```

Résultat (2026-12-14) : **OK**. 45 466 lignes, 45 416 films distincts ; avertissements : 20 lignes sans identifiant, 3 identifiants hors format (lignes décalées), 30 doublons.

---

# B. IMDB 5000 Movie Dataset

| Champ | Valeur |
| --- | --- |
| Origine | Kaggle, *IMDB 5000 Movie Dataset* (publié par carolzhangdc), version 1 — https://www.kaggle.com/datasets/carolzhangdc/imdb-5000-movie-dataset — fichier `movie_metadata.csv` |
| Date de collecte | 2026-12-14 |
| Fichier | `data/raw/kaggle/kaggle_20261214_imdb5000.csv` (copie à l'identique, SHA-256 `ee65e153…6621bc`) |
| Nombre de lignes | 5 043 |
| Nombre de colonnes | 28 |
| Films distincts avec identifiant IMDb valide | 4 919 (124 lignes en double, aucune ligne sans identifiant) |
| Films avec budget **et** recettes | 3 790 (mais recettes = États-Unis seulement, voir plus bas) |
| Recouvrement | 4 595 films aussi présents dans A ; 296 films avec budget et recettes absents de A et de TMDB |
| Conditions d'utilisation / licence | Indiquée sur la page Kaggle : **à vérifier par P1**. Données extraites par l'auteur des pages IMDb en 2016 |
| Méthode de collecte | `kagglehub.dataset_download("carolzhangdc/imdb-5000-movie-dataset")`, copie sans modification |

## Colonnes

| Colonne brute | Type | Description | Colonne canonique (C3) |
| --- | --- | --- | --- |
| `movie_imdb_link` | str (URL) | `http://www.imdb.com/title/tt0499549/?ref_=…` | `imdb_id` (via `normalize_imdb_id`) |
| `movie_title` | str | Titre (finit par une espace insécable) | `title` |
| `title_year` | float | Année de sortie | `year` |
| `duration` | float | Durée en minutes | `runtime_min` |
| `genres` | str | Genres déjà séparés par `\|` | `genres` |
| `language` | str | Langue en toutes lettres (`English`) | `original_language` (à convertir en ISO 639-1) |
| `country` | str | Pays principal (un seul) | `countries` |
| `content_rating` | str | Classification d'âge : `R`, `PG-13`, `PG`, `G`, `Not Rated`… | `content_rating` (**nouvelle**) |
| `director_name` | str | Réalisateur | `director` |
| `actor_1_name`, `actor_2_name`, `actor_3_name` | str | Acteurs principaux | `main_actors` (**nouvelle**, `A\|B\|C`) |
| `budget` | float | Budget, **en monnaie locale** pour les films non américains | `budget_usd` (films `USA` seulement) |
| `gross` | float | Recettes **aux États-Unis seulement** | `us_gross_usd` (**nouvelle**, fuite) |
| `imdb_score`, `num_voted_users` | float | Note et votes IMDb (2016) | `imdb_rating`, `imdb_votes` (fuite) |
| `num_critic_for_reviews`, `num_user_for_reviews` | float | Nombre de critiques | — (fuite) |
| `movie_facebook_likes`, `director_facebook_likes`, `actor_*_facebook_likes`, `cast_total_facebook_likes` | float | « J'aime » Facebook mesurés en 2016 | — (fuite : mesurés après la sortie) |
| `plot_keywords` | str | Mots-clés séparés par `\|` | — (piste pour P4) |
| `color`, `aspect_ratio`, `facenumber_in_poster` | | Format de l'image, nombre de visages sur l'affiche | — |

Correspondance pour `merge.py` (P2), clé `movie_imdb_link` :

```python
"kaggle_imdb5000": {
    "movie_title": "title",
    "title_year": "year",
    "duration": "runtime_min",
    "country": "countries",
    "director_name": "director",
    "gross": "us_gross_usd",
    "imdb_score": "imdb_rating",
    "num_voted_users": "imdb_votes",
},
# + main_actors = actor_1_name|actor_2_name|actor_3_name ; budget seulement si country == "USA"
```

## Problèmes connus

- **`gross` n'est pas `revenue_usd`** : ce sont les recettes aux États-Unis, en médiane 59 % des recettes mondiales (3 147 films communs avec A). Calculé avec `gross`, `class` ne donnerait que 31 % de succès pour les films américains : le succès serait sous-estimé. **Ne pas l'utiliser pour `class`.**
- **Budgets en monnaie locale** : 1 018 films non américains ont un budget, souvent en monnaie locale (*The Host*, Corée du Sud : 12 215 500 000, en wons). Ne garder `budget` que pour `country == "USA"`, ou le convertir (P3).
- **Cohérence avec A** : pour les films américains présents dans les deux, le budget est identique dans 85 % des cas.
- **Doublons** : 117 films apparaissent 2 fois ou plus (124 lignes en trop). Les lignes ne diffèrent que par les votes et les « j'aime » ; garder la première.
- **Titres** : 98 % finissent par une espace insécable (`\xa0`), à retirer.
- Manquants : `gross` 17,5 %, `budget` 9,8 %, `content_rating` 6,0 %.
- Films sortis jusqu'en 2016 seulement, surtout américains (3 807 sur 5 043).

## Vérification

```
python -m movies.validate data/raw/kaggle/kaggle_20261214_imdb5000.csv --source kaggle --key movie_imdb_link
```

Résultat (2026-12-14) : **OK**. 5 043 lignes, 4 919 films distincts ; avertissement : 124 doublons.
