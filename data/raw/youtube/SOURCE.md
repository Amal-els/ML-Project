# Fiche de source — Bandes-annonces YouTube

**Responsable** : P2 (code) · collecte partagée entre les 5 membres · **Clé** : `imdb_id`

Mesure de la promotion d'un film **avant** sa sortie : présence de bandes-annonces, date de la première, chaîne officielle ou non, durée. Ces valeurs sont connues avant la sortie, sauf les vues et les « j'aime », mesurés au jour de la collecte.

| Champ | Valeur |
| --- | --- |
| Origine | Pages publiques de YouTube (recherche et fiche de chaque vidéo), lues avec la bibliothèque `yt-dlp`, **sans compte ni clé d'API**. Aucune vidéo n'est téléchargée (`skip_download`) |
| Date de collecte | Fichiers déposés le 15 décembre 2026 (premier passage, un seul ordinateur) et le 16 décembre 2026 (parts 2, 3 et 5 de la collecte partagée) ; chaque part a duré plusieurs heures avant son dépôt |
| Fichiers | 4 fichiers de progression de 423 à 426 Ko, 15 colonnes chacun (tableau ci-dessous) |
| Nombre de lignes | 10 616 films distincts, une ligne par film |
| Films concernés | Films du fichier fusionné `data/interim/movies_merged_v0.csv` sortis **à partir du 1er janvier 2006** (création de YouTube), les films qui ont un budget et des recettes en premier, puis du plus récent au plus ancien |
| Conditions d'utilisation | Métadonnées publiques ; usage limité à ce projet d'étude. Les vidéos elles-mêmes ne sont ni téléchargées ni redistribuées |
| Code | `python -m movies.collect.youtube --shard K/5` (`src/movies/collect/youtube.py`, parties communes dans `films.py`) |

## État de la collecte (17/12/2026)

| Fichier | Part | Films | Déposé par |
| --- | --- | --- | --- |
| `youtube_progress.csv` | premier passage, avant la répartition | 2 601 | P2 (15/12) |
| `youtube_shard2of5_progress.csv` | 2/5 | 2 672 | P2 (16/12) |
| `youtube_shard3of5_progress.csv` | 3/5 | 2 670 | P3 (16/12) |
| `youtube_shard5of5_progress.csv` | 5/5 | 2 673 | P5 (16/12) |
| — | 1/5 et 4/5 | — | non déposées |

**Répartition sans doublon** : les films sont classés dans l'ordre ci-dessus, puis le film de rang `r` va dans la part `((r − 1) modulo 5) + 1`. Un film déjà présent dans un fichier de progression (y compris celui du premier passage) est sauté. Guide : [docs/collecte_partagee.md](../../../docs/collecte_partagee.md).

**Nom des fichiers** : exception au contrat C2 (`<source>_<AAAAMMJJ>.csv`) tant que la collecte n'est pas terminée. Une fois les parts déposées, `python -m movies.collect.combine youtube` les regroupe en `youtube_<AAAAMMJJ>.csv` (une ligne par film, la dernière version gardée en cas de doublon).

## Méthode

1. **Recherche** : « *titre* *année* official trailer », 8 premiers résultats.
2. **Filtre** : une vidéo est retenue comme bande-annonce si son titre contient « trailer » ou « teaser », reprend au moins 60 % des mots du titre du film, et ne contient aucun des mots « reaction », « review », « fan made », « fanmade », « concept », « breakdown », « explained », « parody ».
3. **Détails** des 3 premières bandes-annonces retenues : date de mise en ligne, chaîne et badge « certifiée », durée, vues et « j'aime ».
4. **Blocages** : pause de 2 à 4 s entre deux requêtes. Si YouTube demande de prouver qu'on n'est pas un robot, le script attend 5 minutes et réessaie le film une fois ; après 3 films bloqués de suite, il fait une longue pause (30 min, puis 1 h, 2 h, 3 h au plus).

## Colonnes

| Nom | Type | Ce qu'elle représente | Fuite |
| --- | --- | --- | --- |
| `imdb_id` | texte | Identifiant IMDb du film | non |
| `search` | texte | Recherche envoyée à YouTube | non |
| `release_date` | date | Date de sortie utilisée (celle de la v0) | non |
| `yt_trailers_found` | entier | Bandes-annonces retenues parmi les 8 résultats (0 à 8) | non |
| `yt_trailers_before_release` | entier | Parmi les 3 détaillées, celles mises en ligne avant la sortie | non |
| `yt_first_trailer_date` | date | Date de la plus ancienne des 3 bandes-annonces détaillées | non |
| `yt_days_first_trailer_before_release` | entier | Jours entre cette date et la sortie ; **négatif = mise en ligne après la sortie** | non |
| `yt_official_channel` | 0/1 | 1 si au moins une des 3 vient d'une chaîne certifiée | non |
| `yt_trailer_duration_s` | entier | Durée de la première bande-annonce détaillée, en secondes | non |
| `yt_channels` | multi | Chaînes des vidéos détaillées, séparées par `\|` | non |
| `yt_video_ids` | multi | Identifiants YouTube des vidéos détaillées | non |
| `yt_views_today_max` | entier | Vues de la vidéo la plus vue, **au jour de la collecte** | **oui** |
| `yt_likes_today_max` | entier | « J'aime » de la vidéo la plus aimée, au jour de la collecte | **oui** |
| `yt_videos_refused` | entier | Vidéos dont YouTube a refusé les détails (0 à 3) | non |
| `yt_refusal_reasons` | multi | Raisons des refus : `age_restricted`, `bot_check`, `private`, `unavailable`, `other` | non |

Exemple :

| imdb_id | search | release_date | yt_trailers_found | yt_trailers_before_release | yt_days_first_trailer_before_release | yt_official_channel | yt_trailer_duration_s |
| --- | --- | --- | --- | --- | --- | --- | --- |
| tt4154796 | Avengers: Endgame 2019 official trailer | 2019-04-24 | 4 | 2 | 138 | 1 | 146 |

## Résultat

| | Valeur |
| --- | --- |
| Au moins une bande-annonce retenue | 9 348 films (88 %) |
| Aucune bande-annonce retenue | 1 268 films (12 %). Avec 9 films dont toutes les vidéos ont été refusées, 1 277 films n'ont aucun détail (colonnes `yt_*` vides sauf `yt_trailers_found` et `yt_videos_refused`) |
| Au moins une chaîne certifiée | 6 355 films (60 %) |
| Écart médian entre la première bande-annonce et la sortie | 36 jours |
| Films présents dans le dataset propre | 10 022, dont 4 677 avec `class` |

## Problèmes connus

| Problème | Détail |
| --- | --- |
| Première bande-annonce **après** la sortie | 3 103 films (33 %). Pour les films anciens ou peu connus, la recherche trouve surtout des remises en ligne tardives. `yt_days_first_trailer_before_release` n'a de sens comme variable « avant la sortie » que s'il est positif |
| Vues et « j'aime » | Mesurés le jour de la collecte, des années après la sortie pour les films anciens : interdits pour prédire `class` |
| Seulement 3 vidéos détaillées | `yt_trailers_before_release` et la date de la première bande-annonce ne portent que sur les 3 premières vidéos retenues, pas sur toutes |
| Titres courants | Malgré le filtre, une recherche peut ramener la bande-annonce d'un autre film du même nom |
| Vidéos refusées | 146 films ont au moins une vidéo refusée, surtout des vidéos interdites aux mineurs (`age_restricted`) |
| Dates hors période | 1 film du premier passage est daté avant 2006 ; 1 film a une sortie prévue après la collecte (jusqu'au 22 octobre 2027) |
| Collecte incomplète | Parts 1 et 4 non déposées : 5 465 des 16 080 films visés n'ont pas encore de ligne |

## Reproduire

```bash
python -m movies.collect.youtube --shard K/5     # K = numéro de sa part, 1 à 5
python -m movies.collect.combine youtube          # une fois toutes les parts déposées
```

Environ 9 secondes par film. Le script reprend là où il s'est arrêté s'il est interrompu.
