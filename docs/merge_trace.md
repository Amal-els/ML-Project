# Traçabilité de la fusion des sources

Ce document décrit tout ce que fait la fusion des sources de données sur les films : quels fichiers sont lus, quelles lignes sont gardées, quelles colonnes sont renommées, supprimées, combinées ou gardées, et pourquoi.

| | |
| --- | --- |
| Responsable | P2 (compréhension des données et fusion) |
| Date | 2026-12-14, OMDb ajouté le 2026-12-16 |
| Code | `src/movies/merge.py` |
| Commande | `python -m movies.merge` (quelques secondes) |
| Fichier produit | `data/interim/movies_merged_v0.csv` (50 Mo) |
| Résultat | **25 758 films, 127 colonnes**, une ligne par film, aucun doublon |

Les fichiers d'entrée ne sont **jamais modifiés** : ils sont lus, puis tout le travail se fait en mémoire et seul le fichier fusionné est écrit. Cela a été vérifié en comparant l'empreinte (MD5) de chaque fichier d'entrée avant et après l'exécution.

Le fichier fusionné ne résout **pas** les désaccords entre sources (par exemple deux budgets différents pour le même film) : les valeurs de chaque source sont gardées côte à côte. Choisir la bonne valeur, convertir les formats et calculer la variable cible `class` relèvent de l'étape de nettoyage (P3).

---

## 1. Sources utilisées

| Source | Responsable | Fichier lu | Lignes | Colonnes | Colonne de l'identifiant IMDb | Suffixe dans le fichier fusionné |
| --- | --- | --- | --- | --- | --- | --- |
| IMDb | P2 | `data/raw/imdb/imdb_20261213.csv` | 763 460 | 20 | `tconst` | `__imdb` |
| TMDB (API) | P3 | `data/raw/tmdb/tmdb_20261212.csv` | 24 700 | 31 | `imdb_id` | `__tmdb` |
| Wikidata, version une ligne par film | P5 | `data/interim/wikidata_films.csv` | 10 498 | 20 | `imdb_id` | `__wikidata` |
| Wikidata, version brute (un montant par ligne) | P5 | `data/raw/wikidata/wikidata_20261213.csv` | 16 261 | 26 | `imdb_id` | `__wikidata` (3 colonnes de recettes, voir section 4) |
| The Movies Dataset (Kaggle, copie de TMDB de 2017) | P1 | `data/raw/kaggle/kaggle_20261214.csv` | 45 466 | 24 | `imdb_id` | `__kaggle` |
| IMDB 5000 Movie Dataset (Kaggle, pages IMDb de 2016) | P1 | `data/raw/kaggle/kaggle_20261214_imdb5000.csv` | 5 043 | 28 | `movie_imdb_link` (une adresse web IMDb) | `__kaggle_imdb5000` |
| OMDb (API) | P4 | `data/raw/omdb/omdb_20261216.csv` | 25 749 | 32 | `imdb_id` | `__omdb` |

OMDb a été interrogée avec la liste exacte des films de la version précédente du fichier fusionné : elle n'ajoute donc aucun film, seulement des colonnes.

**Le suffixe** indique de quelle source vient chaque colonne : `budget_usd__tmdb` est le budget selon TMDB, `budget_usd__kaggle` le budget selon The Movies Dataset.

---

## 2. Déroulement

```
 IMDb    TMDB    Wikidata     The Movies Dataset  IMDB 5000 Movie Dataset   OMDb
   │       │    (2 fichiers)       (Kaggle)              (Kaggle)             │
   ▼       ▼        ▼                 ▼                     ▼                 ▼
 ┌───────────────────────────────────────────────────────────────────────┐
 │ 1. Identifiant IMDb normalisé (format tt + 7 chiffres) → imdb_id       │
 │ 2. Lignes sans identifiant IMDb exploitable retirées                    │
 │ 3. Doublons retirés (Kaggle : on garde la première ligne)               │
 │ 4. Colonnes renommées avec les noms communs de l'équipe                 │
 │    (OMDb : textes convertis en nombres et en dates, section 5.1)        │
 │ 5. Suffixe de la source ajouté à chaque colonne                         │
 └───────────────────────────────────────────────────────────────────────┘
                                    ▼
          6. Sélection des films (section 3) : au moins un montant connu
             ET titre classé « movie » sur IMDb
                                    ▼
          7. Jointure sur imdb_id + colonnes de présence par source
                                    ▼
          8. Suppression de colonnes (section 6)
                                    ▼
          9. Combinaison des colonnes en double (section 7)
                                    ▼
             data/interim/movies_merged_v0.csv : 25 758 films × 127 colonnes
```

---

## 3. Sélection des lignes (films)

### 3.1 Nettoyage de chaque source avant la jointure

| Source | Lignes lues | Sans identifiant IMDb exploitable | Doublons retirés | Films distincts |
| --- | --- | --- | --- | --- |
| IMDb | 763 460 | 0 | 0 | 763 460 |
| TMDB | 24 700 | 2 839 | 0 | 21 861 |
| Wikidata (une ligne par film) | 10 498 | 0 | 0 | 10 498 |
| The Movies Dataset (Kaggle) | 45 466 | 20 | 30 | 45 416 |
| IMDB 5000 Movie Dataset (Kaggle) | 5 043 | 0 | 124 | 4 919 |
| OMDb | 25 749 | 0 | 0 | 25 749 |

- **Lignes sans identifiant** : elles ne peuvent pas être reliées aux autres sources. Parmi les 20 lignes de The Movies Dataset figurent 3 lignes « décalées » (un retour à la ligne dans le résumé a fait glisser les valeurs d'une colonne : l'identifiant contient `0` et le budget contient un chemin d'image).
- **Doublons** (Kaggle uniquement) : le même film apparaît deux fois avec des valeurs identiques, sauf parfois le nombre de votes. La première ligne est gardée, comme le recommande la fiche de source de P1. Pour IMDb, TMDB et Wikidata, un doublon arrêterait la fusion avec une erreur ; il n'y en a aucun.

### 3.2 Règle de sélection

Un film est gardé si **les deux conditions** sont remplies :

**Condition 1 : au moins un montant (budget ou recettes) est connu dans une source.**

| Source | Ce qui compte comme « montant connu » |
| --- | --- |
| TMDB | Tout film présent, **même si budget et recettes valent 0**. Raison : P3 n'a collecté que des films ayant des recettes renseignées sur TMDB. |
| Wikidata | Un budget en dollars, ou une des trois recettes en dollars (monde, États-Unis, non précisé) |
| The Movies Dataset (Kaggle) | Budget > 0 ou recettes > 0. Ici, `0` signifie « inconnu » (80 % des budgets valent 0). |
| IMDB 5000 Movie Dataset (Kaggle) | Budget > 0 ou recettes aux États-Unis > 0 |

OMDb ne compte pas pour cette condition : elle ne fournit ni budget ni recettes mondiales.

**Condition 2 : le titre est de type `movie` sur IMDb.** Les courts métrages, téléfilms, vidéos, épisodes, séries, jeux vidéo et identifiants inconnus d'IMDb sont exclus.

| | Films |
| --- | --- |
| Films avec au moins un montant connu | 27 743 |
| dont exclus car pas de type `movie` sur IMDb | 1 985 |
| **Films gardés** | **25 758** |

Films exclus par la condition 2, par source (un film peut être compté dans plusieurs sources) :

| Source | Films de la source non classés `movie` sur IMDb |
| --- | --- |
| TMDB | 1 140 |
| Wikidata | 742 |
| The Movies Dataset (Kaggle) | 6 398 |
| IMDB 5000 Movie Dataset (Kaggle) | 152 |

Exemples d'exclusions : *The Lego Movie 4D: A New Adventure* (court métrage), *Baywatch: Hawaiian Wedding* (téléfilm), *Undisputed II: Last Man Standing* (sortie directe en vidéo), *Call of Duty: Modern Warfare 2* (jeu vidéo).

### 3.3 Présence des films dans chaque source

| Source | Films du fichier fusionné présents dans la source |
| --- | --- |
| IMDb | 25 758 (tous) |
| TMDB | 20 721 |
| The Movies Dataset (Kaggle) | 15 111 |
| Wikidata | 7 682 |
| IMDB 5000 Movie Dataset (Kaggle) | 4 704 |
| OMDb | 25 749 (9 films absents d'OMDb) |

| Nombre de sources par film (IMDb compris) | Films |
| --- | --- |
| 2 | 9 |
| 3 | 11 184 |
| 4 | 8 678 |
| 5 | 3 879 |
| 6 | 2 008 |

**13 002 films** ont à la fois un budget et des recettes (en dollars, mondiales, États-Unis ou non précisées) dans au moins une source, sans compter IMDB 5000 Movie Dataset.

---

## 4. Wikidata : choix des recettes

La version une ligne par film de Wikidata (`wikidata_films.csv`) ne garde qu'une seule recette par film et écarte les recettes valables pour un seul pays. Pour ne pas perdre les recettes aux États-Unis, la fusion relit la version brute et crée **trois colonnes séparées**, une par portée :

| Colonne | Lignes brutes retenues | Films |
| --- | --- | --- |
| `revenue_worldwide_usd__wikidata` | Recettes en dollars, lieu = monde entier | 1 791 |
| `revenue_usa_usd__wikidata` | Recettes en dollars, lieu = États-Unis | 1 710 |
| `revenue_unspecified_usd__wikidata` | Recettes en dollars, lieu non précisé | 2 370 |

(Nombre de films avant la sélection de la section 3.)

Règles :
- Seules les recettes **en dollars US** sont prises. Les montants en euros, livres, yens… sont ignorés (aucune conversion).
- Les valeurs marquées « obsolètes » dans Wikidata sont écartées.
- Si un film a plusieurs recettes pour le même lieu, on garde celle marquée « préférée » dans Wikidata, sinon la plus récente, sinon la plus grande. C'est le même ordre que celui utilisé par P5 pour `wikidata_films.csv`.

Le budget (`budget_usd__wikidata`) vient tel quel de `wikidata_films.csv`.

---

## 5. Colonnes renommées

Quand une colonne correspond à un nom commun défini par l'équipe (dans `src/movies/schema.py`), elle est renommée avant l'ajout du suffixe. Les autres gardent leur nom d'origine.

| Source | Nom d'origine | Nom commun |
| --- | --- | --- |
| IMDb | `tconst` | `imdb_id` |
| IMDb | `primaryTitle` | `title` |
| IMDb | `originalTitle` | `original_title` |
| IMDb | `startYear` | `year` |
| IMDb | `runtimeMinutes` | `runtime_min` |
| IMDb | `directorNames` | `director` |
| IMDb | `averageRating` | `imdb_rating` |
| IMDb | `numVotes` | `imdb_votes` |
| TMDB | `runtime` | `runtime_min` |
| TMDB | `budget` | `budget_usd` |
| TMDB | `revenue` | `revenue_usd` |
| TMDB | `production_countries` | `countries` |
| TMDB | `directors` | `director` |
| TMDB | `vote_average`, `vote_count`, `popularity` | `tmdb_vote_average`, `tmdb_vote_count`, `tmdb_popularity` |
| The Movies Dataset (Kaggle) | `runtime`, `budget`, `revenue`, `production_countries` | `runtime_min`, `budget_usd`, `revenue_usd`, `countries` |
| The Movies Dataset (Kaggle) | `vote_average`, `vote_count`, `popularity` | `tmdb_vote_average`, `tmdb_vote_count`, `tmdb_popularity` |
| IMDB 5000 Movie Dataset (Kaggle) | `movie_imdb_link` | `imdb_id` |
| IMDB 5000 Movie Dataset (Kaggle) | `movie_title`, `title_year`, `duration` | `title`, `year`, `runtime_min` |
| IMDB 5000 Movie Dataset (Kaggle) | `country`, `director_name` | `countries`, `director` |
| IMDB 5000 Movie Dataset (Kaggle) | `gross` | `us_gross_usd` (recettes aux États-Unis seulement) |
| IMDB 5000 Movie Dataset (Kaggle) | `imdb_score`, `num_voted_users` | `imdb_rating`, `imdb_votes` |
| OMDb | `Title`, `Year`, `Released`, `Runtime` | `title`, `year`, `release_date`, `runtime_min` |
| OMDb | `Genre`, `Director`, `Actors`, `Country` | `genres`, `director`, `main_actors`, `countries` |
| OMDb | `Rated` | `content_rating` |
| OMDb | `imdbRating`, `imdbVotes`, `Metascore`, `rating_rotten_tomatoes` | `imdb_rating`, `imdb_votes`, `metascore`, `rt_score` |
| OMDb | `BoxOffice` | `us_gross_usd` (recettes aux États-Unis seulement) |

Wikidata (une ligne par film) utilise déjà les noms communs : aucun renommage.

Les correspondances de The Movies Dataset et d'IMDB 5000 Movie Dataset sont celles proposées par P1 dans `data/raw/kaggle/SOURCE.md`. Celles d'OMDb sont celles de P4 (`RAW_TO_CANONICAL` dans `src/movies/collect/omdb.py`). Les 18 autres colonnes d'OMDb gardent leur nom d'origine : les 32 colonnes sont toutes conservées.

### 5.1 Conversion des valeurs OMDb

OMDb renvoie tout en texte. La fusion convertit 11 colonnes ; une valeur qui ne suit pas le format attendu devient vide.

| Colonne (nom d'origine) | Texte reçu | Valeur dans le fichier fusionné | Valeurs perdues |
| --- | --- | --- | --- |
| `Year` | `1994` | 1994 | 0 |
| `Runtime` | `142 min` | 142 | 1 (*Trap*, tt1494828 : `59S min`) |
| `Released` | `14 Oct 1994` | 1994-10-14 | 0 |
| `DVD` | `22 Feb 2000` | 2000-02-22 | 0 |
| `imdbRating` | `9.3` | 9.3 | 0 |
| `rating_imdb` | `9.3/10` | 9.3 | 0 |
| `imdbVotes` | `3,273,486` | 3273486 | 0 |
| `Metascore` | `82` | 82 | 0 |
| `rating_metacritic` | `82/100` | 82 | 0 |
| `rating_rotten_tomatoes` | `89%` | 89 | 0 |
| `BoxOffice` | `$28,767,189` | 28767189 | 0 |

Les autres colonnes (listes séparées par `, `, `Awards`, `Ratings` en JSON…) restent telles que reçues.

---

## 6. Colonnes supprimées (28, aucune d'OMDb)

Toutes ces colonnes restent disponibles dans les fichiers d'entrée. Pour en remettre une, il suffit de retirer sa ligne de la liste `DROP_COLUMNS` dans `src/movies/merge.py` et de relancer la commande.

### 6.1 Valeur constante ou sans information sur le film

| Colonne | Raison |
| --- | --- |
| `titleType__imdb` | Toujours `movie` (seuls les films sont gardés) |
| `endYear__imdb` | Toujours vide : IMDb ne la remplit que pour les séries |
| `status__tmdb` | Toujours `Released` |
| `in_imdb` | Toujours vrai : tous les films viennent d'IMDb |

### 6.2 Traces de la collecte

| Colonne | Raison |
| --- | --- |
| `origin__tmdb` | Manière dont P3 a trouvé le film (`discover` ou `find`) |
| `imdb_id_tmdb__tmdb` | Copie de l'identifiant IMDb tel que TMDB l'a envoyé |
| `id__tmdb` | Identifiant interne de TMDB |
| `collected_at__tmdb` | Date et heure du téléchargement |
| `discover_year__tmdb` | Année demandée lors de la recherche : identique à l'année de sortie |
| `discover_rank__tmdb` | Rang du film par recettes dans la recherche de P3. Calculé à partir des recettes, connues seulement après la sortie |
| `wikidata_id__wikidata` | Identifiant interne de Wikidata |

### 6.3 Doublons des colonnes de recettes Wikidata (section 4)

| Colonne | Raison |
| --- | --- |
| `revenue_usd__wikidata` | Répète toujours une des colonnes de recettes monde ou non précisée |
| `revenue_scope__wikidata` | Indique la portée de la colonne précédente ; la colonne remplie le dit déjà |

### 6.4 Même information qu'une colonne IMDb gardée

Règle : quand plusieurs sources donnent la même information, la version d'IMDb est gardée (remplie pour presque tous les films).

| Colonne supprimée | Colonne gardée à la place |
| --- | --- |
| `title__tmdb`, `title__kaggle`, `title__kaggle_imdb5000` | `title__imdb` |
| `original_title__tmdb`, `original_title__kaggle` | `original_title__imdb` |
| `genres__tmdb`, `genres__kaggle`, `genres__kaggle_imdb5000` | `genres__imdb` |
| `director__tmdb`, `director__kaggle_imdb5000` | `director__imdb` |
| `cast_top5__tmdb`, `actor_1_name__kaggle_imdb5000`, `actor_2_name__kaggle_imdb5000`, `actor_3_name__kaggle_imdb5000` | `castNames__imdb` |
| `year__kaggle_imdb5000` | `year__imdb` |

Taux d'accord entre IMDb et TMDB, mesuré sur les films présents dans les deux, avant l'ajout de Kaggle :

| Information | Valeur identique |
| --- | --- |
| Titre | 86 % (TMDB donne le titre anglais) |
| Titre original | 72 % (orthographe, translittération) |
| Réalisateur | 87 % (orthographe, coréalisateurs) |

---

## 7. Colonnes combinées (2)

Pour deux informations, une seule colonne est créée en prenant la première valeur disponible, dans un ordre fixe. Les colonnes d'origine sont ensuite supprimées.

| Nouvelle colonne | Ordre des sources | Colonnes d'origine supprimées | Films remplis |
| --- | --- | --- | --- |
| `runtime_min` | IMDb → TMDB → The Movies Dataset → IMDB 5000 Movie Dataset → OMDb | `runtime_min__imdb`, `runtime_min__tmdb`, `runtime_min__kaggle`, `runtime_min__kaggle_imdb5000` | 99,3 % |
| `release_date` | TMDB → Wikidata → The Movies Dataset → OMDb | `release_date__tmdb`, `release_date__wikidata`, `release_date__kaggle` | 99,96 % |

OMDb est en dernier : elle ne remplit que les films vides dans toutes les autres sources (141 dates de sortie et 2 durées), sans changer aucune valeur existante. Ses colonnes `runtime_min__omdb` et `release_date__omdb` sont gardées.

Pour la durée, une valeur `0` (qui signifie « inconnue » chez TMDB et Kaggle) n'est jamais utilisée.

Accord entre IMDb et TMDB sur la durée : identique pour 71 % des films, à 5 minutes près pour 95 % (versions différentes du film).

---

## 8. Colonnes du fichier fusionné (127)

⏱ = valeur connue seulement **après** la sortie du film : elle ne peut pas servir à prédire le succès (fuite de données), mais reste utile pour l'analyse descriptive.

### Identifiant et informations de base

| Colonne | Contenu | Remplie |
| --- | --- | --- |
| `imdb_id` | Identifiant IMDb du film | 100 % |
| `title__imdb` | Titre des affiches | 100 % |
| `original_title__imdb` | Titre dans la langue d'origine | 100 % |
| `isAdult__imdb` | 1 si film pour adultes | 100 % |
| `year__imdb` | Année de sortie | 99,9 % |
| `release_date` | Date de sortie (combinée, section 7) | 99,96 % |
| `runtime_min` | Durée en minutes (combinée, section 7) | 99,3 % |
| `genres__imdb` | Jusqu'à 3 genres, séparés par des virgules | 99,6 % |

### IMDb : personnes et réception

| Colonne | Contenu | Remplie |
| --- | --- | --- |
| `imdb_rating__imdb` | ⏱ Note IMDb (0–10) | 98,1 % |
| `imdb_votes__imdb` | ⏱ Nombre de votes IMDb | 98,1 % |
| `directors__imdb` | Identifiants IMDb des réalisateurs (`nm…`) | 99,8 % |
| `writers__imdb` | Identifiants IMDb des scénaristes | 96,7 % |
| `director__imdb` | Noms des réalisateurs, séparés par `\|` | 99,8 % |
| `writerNames__imdb` | Noms des scénaristes | 96,7 % |
| `castNames__imdb` | 3 premiers acteurs | 99,0 % |
| `producerNames__imdb` | Producteurs | 93,1 % |
| `composerNames__imdb` | Compositeurs | 87,6 % |
| `cinematographerNames__imdb` | Directeurs de la photographie | 92,3 % |
| `editorNames__imdb` | Monteurs | 92,7 % |

Les identifiants des réalisateurs et scénaristes sont gardés en plus des noms : ils distinguent deux personnes portant le même nom, ce qui servira à calculer des variables comme le succès passé d'un réalisateur.

### TMDB

| Colonne | Contenu | Remplie |
| --- | --- | --- |
| `original_language__tmdb` | Langue originale (code ISO) | 80,4 % |
| `origin_country__tmdb` | Pays d'origine | 80,4 % |
| `adult__tmdb` | Film pour adultes | 80,4 % |
| `budget_usd__tmdb` | Budget en dollars (`0` = inconnu) | 80,4 % |
| `revenue_usd__tmdb` | ⏱ Recettes mondiales en dollars (`0` = inconnu) | 80,4 % |
| `production_companies__tmdb` | Sociétés de production | 80,4 % |
| `countries__tmdb` | Pays de production | 80,4 % |
| `spoken_languages__tmdb` | Langues parlées | 80,4 % |
| `keywords__tmdb` | Mots-clés | 80,4 % |
| `belongs_to_collection__tmdb` | Saga | 15,9 % |
| `cast_count__tmdb` | Nombre d'acteurs | 80,4 % |
| `crew_count__tmdb` | Taille de l'équipe technique | 80,4 % |
| `release_dates_us__tmdb` | Sorties aux États-Unis et classification d'âge | 58,1 % |
| `tmdb_vote_average__tmdb` | ⏱ Note TMDB | 80,4 % |
| `tmdb_vote_count__tmdb` | ⏱ Votes TMDB | 80,4 % |
| `tmdb_popularity__tmdb` | ⏱ Popularité TMDB le jour de la collecte | 80,4 % |

### Wikidata

| Colonne | Contenu | Remplie |
| --- | --- | --- |
| `budget_usd__wikidata` | Budget en dollars | 21,3 % |
| `revenue_worldwide_usd__wikidata` | ⏱ Recettes mondiales en dollars | 6,9 % |
| `revenue_usa_usd__wikidata` | ⏱ Recettes aux États-Unis en dollars | 6,6 % |
| `revenue_unspecified_usd__wikidata` | ⏱ Recettes en dollars, portée non précisée | 9,1 % |
| `awards_wins__wikidata` | ⏱ Prix gagnés | 29,8 % |
| `awards_nominations__wikidata` | ⏱ Nominations | 29,8 % |
| `oscar_wins__wikidata` | ⏱ Oscars gagnés | 29,8 % |
| `oscar_nominations__wikidata` | ⏱ Nominations aux Oscars | 29,8 % |
| `distributors__wikidata` | Distributeurs | 24,6 % |
| `major_studio__wikidata` | 1 si distribué par un grand studio | 24,6 % |
| `is_adaptation__wikidata` | 1 si adapté d'une œuvre | 29,8 % |
| `is_franchise__wikidata` | 1 si fait partie d'une franchise | 29,8 % |
| `is_sequel__wikidata` | 1 si c'est une suite | 29,8 % |
| `mpa_rating__wikidata` | Classification d'âge aux États-Unis | 13,6 % |
| `rt_score__wikidata` | ⏱ Rotten Tomatoes (0–100) | 21,7 % |
| `rt_average__wikidata` | ⏱ Note moyenne Rotten Tomatoes (0–10) | 19,8 % |
| `metascore__wikidata` | ⏱ Metacritic (0–100) | 16,1 % |
| `sitelinks__wikidata` | ⏱ Nombre d'articles Wikipedia (compté aujourd'hui) | 29,8 % |

### The Movies Dataset (Kaggle)

| Colonne | Contenu | Remplie |
| --- | --- | --- |
| `budget_usd__kaggle` | Budget en dollars (`0` = inconnu) | 58,7 % |
| `revenue_usd__kaggle` | ⏱ Recettes mondiales en dollars (`0` = inconnu) | 58,7 % |
| `original_language__kaggle` | Langue originale | 58,7 % |
| `production_companies__kaggle` | Sociétés de production (format Python, à lire avec `ast.literal_eval`) | 58,7 % |
| `countries__kaggle` | Pays de production | 58,7 % |
| `spoken_languages__kaggle` | Langues parlées | 58,7 % |
| `belongs_to_collection__kaggle` | Saga | 8,6 % |
| `adult__kaggle` | Film pour adultes | 58,7 % |
| `video__kaggle` | Sortie directe en vidéo | 58,7 % |
| `status__kaggle` | Statut (`Released`, `Rumored`…) | 58,6 % |
| `overview__kaggle` | Résumé | 58,3 % |
| `tagline__kaggle` | Accroche | 39,2 % |
| `homepage__kaggle` | Site web | 14,7 % |
| `poster_path__kaggle` | Chemin de l'affiche | 58,6 % |
| `id__kaggle` | Identifiant TMDB | 58,7 % |
| `tmdb_vote_average__kaggle` | ⏱ Note TMDB en 2017 | 58,7 % |
| `tmdb_vote_count__kaggle` | ⏱ Votes TMDB en 2017 | 58,7 % |
| `tmdb_popularity__kaggle` | ⏱ Popularité TMDB en 2017 | 58,7 % |

### IMDB 5000 Movie Dataset (Kaggle)

| Colonne | Contenu | Remplie |
| --- | --- | --- |
| `budget__kaggle_imdb5000` | Budget **en monnaie locale** pour les films non américains (voir section 9) | 17,1 % |
| `us_gross_usd__kaggle_imdb5000` | ⏱ Recettes **aux États-Unis seulement** | 15,7 % |
| `countries__kaggle_imdb5000` | Pays principal | 18,3 % |
| `language__kaggle_imdb5000` | Langue en toutes lettres (`English`) | 18,2 % |
| `content_rating__kaggle_imdb5000` | Classification d'âge (`R`, `PG-13`…) | 17,4 % |
| `plot_keywords__kaggle_imdb5000` | Mots-clés | 17,8 % |
| `color__kaggle_imdb5000` | Couleur ou noir et blanc | 18,2 % |
| `aspect_ratio__kaggle_imdb5000` | Format de l'image | 17,3 % |
| `facenumber_in_poster__kaggle_imdb5000` | Nombre de visages sur l'affiche | 18,2 % |
| `imdb_rating__kaggle_imdb5000` | ⏱ Note IMDb en 2016 | 18,3 % |
| `imdb_votes__kaggle_imdb5000` | ⏱ Votes IMDb en 2016 | 18,3 % |
| `num_critic_for_reviews__kaggle_imdb5000` | ⏱ Nombre de critiques de presse | 18,2 % |
| `num_user_for_reviews__kaggle_imdb5000` | ⏱ Nombre de critiques d'utilisateurs | 18,2 % |
| `movie_facebook_likes__kaggle_imdb5000` | ⏱ « J'aime » Facebook du film (2016) | 18,3 % |
| `director_facebook_likes__kaggle_imdb5000` | ⏱ « J'aime » Facebook du réalisateur | 18,3 % |
| `actor_1_facebook_likes__kaggle_imdb5000`, `actor_2_…`, `actor_3_…` | ⏱ « J'aime » Facebook des 3 acteurs principaux | 18,2 % |
| `cast_total_facebook_likes__kaggle_imdb5000` | ⏱ « J'aime » Facebook de toute la distribution | 18,3 % |

### OMDb

| Colonne | Contenu | Remplie |
| --- | --- | --- |
| `imdb_id_omdb__omdb` | Identifiant renvoyé par OMDb (toujours égal à `imdb_id`) | 100 % |
| `title__omdb` | Titre anglais | 100 % |
| `year__omdb` | Année de sortie | 100 % |
| `release_date__omdb` | Date de sortie (AAAA-MM-JJ) | 98,4 % |
| `runtime_min__omdb` | Durée en minutes | 97,6 % |
| `content_rating__omdb` | Classification d'âge (`R`, `PG-13`, `Not Rated`…) | 71,9 % |
| `genres__omdb` | Genres, séparés par `, ` | 99,5 % |
| `director__omdb` | Réalisateurs | 99,6 % |
| `Writer__omdb` | Scénaristes | 96,2 % |
| `main_actors__omdb` | 3 acteurs principaux en général | 98,8 % |
| `Plot__omdb` | Résumé court | 97,4 % |
| `Language__omdb` | Langues en toutes lettres (`English`) | 99,1 % |
| `countries__omdb` | Pays en toutes lettres (`United States`) | 99,6 % |
| `Awards__omdb` | ⏱ Résumé des prix (`Won 3 Oscars. 31 wins & 31 nominations total`) | 69,8 % |
| `Poster__omdb` | Adresse de l'affiche | 98,8 % |
| `Ratings__omdb` | ⏱ Notes des 3 sites, texte JSON tel que reçu | 100 % |
| `imdb_rating__omdb` | ⏱ Note IMDb (0–10), au jour de la collecte | 95,2 % |
| `rating_imdb__omdb` | ⏱ Même valeur que `imdb_rating__omdb` | 95,2 % |
| `imdb_votes__omdb` | ⏱ Votes IMDb, au jour de la collecte | 96,9 % |
| `rt_score__omdb` | ⏱ Rotten Tomatoes (0–100) | 59,8 % |
| `metascore__omdb` | ⏱ Metacritic (0–100) | 47,6 % |
| `rating_metacritic__omdb` | ⏱ Même valeur que `metascore__omdb` | 47,6 % |
| `us_gross_usd__omdb` | ⏱ Recettes **aux États-Unis seulement** | 51,4 % |
| `Type__omdb` | `movie` (un seul `episode`) | 100 % |
| `DVD__omdb` | Date de sortie en DVD | 0,9 % |
| `Production__omdb` | Société de production | 0,9 % |
| `Website__omdb` | Site officiel | 0,0 % |
| `Episode__omdb`, `Season__omdb`, `seriesID__omdb` | Champs de série, remplis pour 1 seul titre | 0,0 % |
| `collected_at__omdb` | Date et heure de la collecte | 100 % |

### Présence dans les sources

| Colonne | Contenu | Remplie |
| --- | --- | --- |
| `in_tmdb` | Le film est dans TMDB | 100 % |
| `in_wikidata` | Le film est dans Wikidata | 100 % |
| `in_kaggle` | Le film est dans The Movies Dataset (Kaggle) | 100 % |
| `in_kaggle_imdb5000` | Le film est dans IMDB 5000 Movie Dataset (Kaggle) | 100 % |
| `in_omdb` | Le film est dans OMDb | 100 % |
| `n_sources` | Nombre de sources contenant le film, IMDb compris (2 à 6) | 100 % |

---

## 9. Points ouverts pour le nettoyage (P3)

| Point | Détail |
| --- | --- |
| **Budget d'IMDB 5000 Movie Dataset en monnaie locale** | Gardé tel quel. 3 385 films américains (en dollars) et 1 009 films d'autres pays (en monnaie locale). Exemple : *The Host* (Corée du Sud) a un budget de 12 215 500 000, en wons (environ 11 millions de dollars selon TMDB). Il faut filtrer sur `countries__kaggle_imdb5000 == "USA"` ou convertir. |
| **Recettes d'IMDB 5000 Movie Dataset = États-Unis seulement** | Environ 59 % des recettes mondiales en médiane (selon la fiche de source de P1). Ne pas utiliser pour calculer `class`. |
| **Désaccords entre budgets et recettes** | Exemple, *The Shawshank Redemption* : recettes 28 341 469 $ (TMDB) contre 28 817 291 $ (Wikidata, monde). À arbitrer. |
| **`0` = inconnu** | Dans `budget_usd__tmdb`, `revenue_usd__tmdb`, `budget_usd__kaggle`, `revenue_usd__kaggle`. |
| **Formats de listes différents** | Virgules (IMDb), `\|` (noms IMDb, Wikidata, IMDB 5000 Movie Dataset), listes JSON (TMDB), listes Python (The Movies Dataset). |
| **Durée en texte mixte** | `runtime_min` contient `142` ou `142.0` selon la source qui l'a fournie. |
| **Colonnes ⏱** | À retirer des variables explicatives avant l'entraînement. |
| **OMDb : recettes aux États-Unis seulement** | `us_gross_usd__omdb` ne doit pas servir à calculer `class`. |
| **OMDb : classification d'âge** | `Not Rated`, `Unrated` (3 601 films) signifient « pas de classification » : valeurs manquantes déguisées. |
| **OMDb : colonnes presque vides ou en double** | `Website`, `Production`, `DVD`, `Episode`, `Season`, `seriesID` presque vides ; `rating_imdb` = `imdb_rating`, `rating_metacritic` = `metascore`. Gardées à la demande de P2, à supprimer au nettoyage. |
| **OMDb : `Awards` en texte libre** | À découper en nombre de prix et de nominations (détail des formats dans `data/raw/omdb/SOURCE.md`). |

---

## 10. Reproduire

```bash
source .venv/bin/activate
python -m movies.collect.imdb                   # télécharge les dumps IMDb si absents (2 Go) et reconstruit le fichier IMDb (167 Mo, non versionné)
python -m movies.merge                          # reconstruit data/interim/movies_merged_v0.csv
```

Le fichier IMDb (`data/raw/imdb/imdb_20261213.csv`, 167 Mo) dépasse la limite de 100 Mo de GitHub : il n'est pas versionné. Sans lui, la fusion ne peut pas être relancée ; il se reconstruit avec la première commande. Si les dumps sont déjà dans `data/raw/imdb/full/`, ajouter `--skip-download` pour ne pas les retélécharger.
