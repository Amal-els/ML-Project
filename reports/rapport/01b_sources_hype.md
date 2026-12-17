# 3. Sources complémentaires : l'attente du public avant la sortie

> Responsable : P2. Collecte répartie entre les membres de l'équipe (`docs/collecte_partagee.md`). Fiches de source : `data/raw/wikipedia/`, `data/raw/google_trends/`, `data/raw/youtube/`.

## 1. Pourquoi ces sources

Les sources principales (IMDb, TMDB, Wikidata, Kaggle, OMDb) décrivent surtout le film lui-même : genre, durée, budget, équipe. Les informations sur la **réaction du public** (notes, votes, critiques, recettes) n'existent qu'**après** la sortie : elles ne peuvent pas servir à prédire le succès, car le modèle les utiliserait pour « deviner » un résultat déjà connu (fuite de données).

Le budget marketing, qui pèse souvent autant que le budget de production, n'est pas public. Trois sources gratuites mesurent à la place **l'attente du public avant la sortie** :

| Source | Ce qu'elle mesure | Période couverte par la source |
| --- | --- | --- |
| Wikipedia | Nombre de consultations de la page du film avant sa sortie | depuis juillet 2015 |
| Google Trends | Volume de recherches Google sur le film avant sa sortie | depuis 2004 |
| YouTube | Bandes-annonces publiées : date, chaîne officielle ou non, durée | depuis 2006 |

Toutes les valeurs sont calculées sur une **fenêtre qui se termine la veille de la sortie** : elles sont connues avant la sortie et peuvent servir de variables explicatives.

```
 sortie − 90 j              sortie − 30 j          sortie − 7 j       sortie
      │──────────────────────────│──────────────────────│───────────────│
      └──────────────────── fenêtre de 90 jours ────────────────────────┘
                                 └────────── fenêtre de 30 jours ───────┘
                                                        └ fenêtre de 7 j ┘
```

---

## 2. Fonctionnement commun des trois scripts

| Étape | Détail |
| --- | --- |
| Films demandés | Ceux du fichier fusionné `data/interim/movies_merged_v0.csv`, en commençant par les films qui ont un budget et des recettes (ceux qui ont une variable cible) |
| Date de sortie | Colonne `release_date` du fichier fusionné (TMDB, sinon Wikidata, Kaggle ou OMDb) |
| Reprise | Chaque film est écrit dans un fichier de progression dès qu'il est traité : un script interrompu reprend là où il s'est arrêté |
| Blocages | Pause entre deux requêtes ; si le site refuse les requêtes, attente automatique (30 minutes, puis 1 h, 2 h, 3 h au plus) puis reprise |
| Répartition | Les films peuvent être répartis entre plusieurs ordinateurs (option `--shard K/5`), chacun ayant sa propre adresse internet, car les limites s'appliquent par adresse |
| Clé | `imdb_id`, pour la jointure avec le fichier fusionné |

```
 movies_merged_v0.csv ──► liste des films (date de sortie connue)
                                  │
            ┌─────────────────────┼──────────────────────┐
            ▼                     ▼                      ▼
     wikipedia.py          google_trends.py          youtube.py
  Wikidata → titre       Google → sujet « film »    YouTube → recherche
  de la page anglaise    ou titre du film           « titre année official trailer »
            │                     │                      │
  vues par jour          recherches par jour         détails des
  (API Wikimedia)        (Google Trends)             3 premières bandes-annonces
            ▼                     ▼                      ▼
     wikipedia_*.csv      google_trends_*.csv        youtube_*.csv
            └─────────────────────┼──────────────────────┘
                                  ▼
                    jointure sur imdb_id (livrable 2)
```

Code : `src/movies/collect/` (`wikipedia.py`, `google_trends.py`, `youtube.py`, et `films.py` pour les parties communes).

---

## 3. Wikipedia : consultations de la page avant la sortie

### Méthode

1. **Trouver la page** : Wikidata (base de connaissances liée à Wikipedia) relie chaque identifiant IMDb à l'article Wikipedia anglais du film. Si plusieurs éléments partagent le même identifiant (un film et sa ressortie, par exemple), on garde celui qui a des articles dans le plus de langues.
2. **Compter les vues** : l'API Wikimedia Pageviews donne les consultations **humaines** par jour (les robots sont exclus).
3. **Additionner** les vues sur les fenêtres de 7, 30 et 90 jours avant la sortie.

### Colonnes

| Nom | Type | Ce qu'elle représente |
| --- | --- | --- |
| `imdb_id` | texte | Identifiant IMDb du film |
| `wikipedia_title` | texte | Titre de l'article Wikipedia anglais |
| `release_date` | date | Date de sortie utilisée |
| `pageviews_7d` | entier | Vues dans les 7 jours avant la sortie |
| `pageviews_30d` | entier | Vues dans les 30 jours avant la sortie |
| `pageviews_90d` | entier | Vues dans les 90 jours avant la sortie |
| `days_with_data_90d` | entier | Jours, sur les 90, pour lesquels la page existait (0 à 90) |

Exemple :

| imdb_id | wikipedia_title | release_date | pageviews_7d | pageviews_30d | pageviews_90d | days_with_data_90d |
| --- | --- | --- | --- | --- | --- | --- |
| tt4154796 | Avengers: Endgame | 2019-04-24 | 1425244 | 3381337 | 6050642 | 90 |

### Résultat

| | Valeur |
| --- | --- |
| Films collectés | **5 986** (sortis après le 1er juillet 2015, avec un article anglais) |
| Durée de la collecte | environ 10 heures (l'API limite à environ 10 requêtes par minute) |
| Fichier | `data/raw/wikipedia/wikipedia_20261215.csv` |

### Limites

| Limite | Conséquence |
| --- | --- |
| Pas de données avant juillet 2015 | Les films plus anciens n'ont pas cette variable |
| 1 919 films (32 %) ont 0 vue | Un 0 signifie « pas de page sous ce titre avant la sortie » (page créée après, ou renommée), pas « aucun intérêt ». À traiter comme une valeur manquante ou comme un indicateur « page existante avant la sortie » |
| 1 278 films ont une page apparue pendant la fenêtre | `days_with_data_90d` permet de les repérer |
| Environ 2 350 films récents sans article anglais | Absents du fichier |

Détail complet : `data/raw/wikipedia/SOURCE.md`.

---

## 4. Google Trends : recherches Google avant la sortie

### Méthode

1. **Identifier le film** : Google propose des « sujets » qui regroupent toutes les recherches sur une même entité, quelle que soit la formulation. Le script cherche le sujet de type « film » de l'année de sortie (à un an près). S'il n'en trouve pas, il utilise le titre comme simple mot-clé, limité à la catégorie Cinéma de Google.
2. **Rendre les films comparables** : Google Trends ne donne pas de volumes, seulement un indice de 0 à 100 relatif à la requête la plus forte de la demande. Chaque film est donc demandé **avec un mot de référence**, puis ramené à une échelle commune, la popularité du mot « movie » :

```
 film ──comparé à──► « film review » ──► « trailer » ──► « movie »
                     (mot de référence le plus faible qui reste mesurable)
```

   Le script prend le premier mot de référence dont l'indice moyen est d'au moins 2 sur la fenêtre. Les rapports entre mots de référence sont mesurés une fois par année puis réutilisés. Contrôle : pour *Avengers: Endgame*, la chaîne donne 0,194 et la comparaison directe avec « movie » 0,206.

3. **Calculer** le niveau moyen sur 7, 30 et 90 jours, la croissance de la dernière semaine et le jour du pic.

### Colonnes

| Nom | Type | Ce qu'elle représente |
| --- | --- | --- |
| `imdb_id` | texte | Identifiant IMDb du film |
| `query` | texte | Sujet Google (code `/m/…` ou `/g/…`) ou titre utilisé |
| `query_type` | texte | `topic` (sujet « film » trouvé) ou `search_term` (titre seul) |
| `anchor_used` | texte | Mot de référence utilisé (`film review`, `trailer` ou `movie`) |
| `release_date` | date | Date de sortie utilisée |
| `trends_vs_movie_7d` | réel | Recherches sur le film dans les 7 jours avant la sortie, en fraction des recherches sur « movie » |
| `trends_vs_movie_30d` | réel | Même mesure sur 30 jours |
| `trends_vs_movie_90d` | réel | Même mesure sur 90 jours |
| `trends_growth_7d_vs_90d` | réel | Niveau de la dernière semaine divisé par le niveau moyen sur 90 jours (> 1 : l'intérêt monte avant la sortie) |
| `trends_peak_day` | entier | Nombre de jours entre le pic de recherches et la sortie |

Exemple :

| imdb_id | query | query_type | anchor_used | release_date | trends_vs_movie_7d | trends_vs_movie_30d | trends_vs_movie_90d | trends_growth_7d_vs_90d | trends_peak_day |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tt0468569 | /m/0btpm6 | topic | film review | 2008-07-16 | 0.10634 | 0.06277 | 0.03741 | 2.8261 | 1 |

*The Dark Knight* : la semaine précédant sa sortie, il était recherché environ un dixième autant que le mot « movie », avec un intérêt 2,8 fois plus fort que sa moyenne sur 90 jours et un pic la veille.

### Résultat

| | Valeur |
| --- | --- |
| Films collectés | **3 441** (collecte partielle, sortis entre 2004 et 2026) |
| Sujet « film » trouvé | 2 086 (61 %) |
| Titre seul | 1 355 (39 %) |
| Vitesse | 7 à 75 secondes par film selon les limites imposées par Google |
| Fichiers | `data/raw/google_trends/google_trends_*_progress.csv` |

### Limites

| Limite | Conséquence |
| --- | --- |
| Environ 40 % des films ont 0 | Recherches trop faibles pour apparaître face au mot de référence. Ce sont surtout des petits films : la variable sépare quand même les grosses sorties des petites |
| Titres ambigus | Quand aucun sujet « film » n'est trouvé, un titre courant mélange le film avec d'autres recherches. Exemple : *Moon* (2009) obtient la valeur la plus haute de l'échantillon, parce que le mot « moon » est très recherché pour d'autres raisons |
| Limite de requêtes stricte | Google refuse vite les requêtes répétées depuis une même adresse : collecte lente, non terminée pour tous les films |
| Indice relatif | Les valeurs sont des rapports, pas des nombres de recherches |

---

## 5. YouTube : bandes-annonces

### Méthode

1. **Rechercher** sur YouTube « *titre* *année* official trailer » et lire les 8 premiers résultats (outil `yt-dlp`, sans compte ni clé).
2. **Filtrer** les vraies bandes-annonces : le titre de la vidéo doit contenir « trailer » ou « teaser », reprendre au moins 60 % des mots du titre du film, et ne pas contenir de mots comme « reaction », « review », « fan made » ou « parody ».
3. **Lire les détails** des 3 premières bandes-annonces retenues : date de mise en ligne, chaîne (certifiée ou non), durée.

YouTube ne donne que le nombre de vues **actuel**, pas celui d'une date passée. Les vues et les « j'aime » sont collectés pour l'analyse descriptive, mais **ne peuvent pas** servir à prédire le succès (fuite de données, marqué ⏱).

### Colonnes

| Nom | Type | Ce qu'elle représente |
| --- | --- | --- |
| `imdb_id` | texte | Identifiant IMDb du film |
| `search` | texte | Recherche envoyée à YouTube |
| `release_date` | date | Date de sortie utilisée |
| `yt_trailers_found` | entier | Bandes-annonces retenues parmi les 8 résultats |
| `yt_trailers_before_release` | entier | Parmi les 3 détaillées, celles publiées avant la sortie |
| `yt_first_trailer_date` | date | Date de la plus ancienne des 3 bandes-annonces |
| `yt_days_first_trailer_before_release` | entier | Jours entre cette date et la sortie (négatif : publiée après) |
| `yt_official_channel` | 0/1 | 1 si au moins une vient d'une chaîne certifiée |
| `yt_trailer_duration_s` | entier | Durée de la première bande-annonce, en secondes |
| `yt_channels` | texte | Chaînes qui ont publié les vidéos |
| `yt_video_ids` | texte | Identifiants YouTube des vidéos |
| `yt_views_today_max` | entier | ⏱ Vues de la vidéo la plus vue, au jour de la collecte |
| `yt_likes_today_max` | entier | ⏱ « J'aime » de la vidéo la plus aimée, au jour de la collecte |
| `yt_videos_refused` | entier | Vidéos dont YouTube a refusé les détails |
| `yt_refusal_reasons` | texte | Raisons des refus (`age_restricted`, `bot_check`…) |

Exemple :

| imdb_id | search | release_date | yt_trailers_found | yt_trailers_before_release | yt_first_trailer_date | yt_days_first_trailer_before_release | yt_official_channel | yt_trailer_duration_s | yt_channels | yt_views_today_max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tt4154796 | Avengers: Endgame 2019 official trailer | 2019-04-24 | 4 | 2 | 2018-12-07 | 138 | 1 | 146 | Marvel Entertainment\|FilmSelect | 170956780 |

### Résultat

| | Valeur |
| --- | --- |
| Films collectés | **10 616** (sortis après 2006, collecte partielle) |
| Au moins une bande-annonce trouvée | 9 348 (88 %) |
| Au moins une sur une chaîne certifiée | 6 355 (60 %) |
| Écart médian entre première bande-annonce et sortie | 36 jours |
| Durée médiane d'une bande-annonce | 128 secondes |
| Vidéos refusées | 146 films, surtout des vidéos réservées aux adultes (135) |
| Fichiers | `data/raw/youtube/youtube_*_progress.csv` |

### Limites

| Limite | Conséquence |
| --- | --- |
| 3 103 films (33 %) ont leur première bande-annonce **après** la sortie | Pour les films anciens ou peu connus, la recherche trouve souvent des remises en ligne plus tardives. La date n'est fiable que si elle précède la sortie |
| Vues au jour de la collecte | Inutilisables comme variables explicatives |
| Recherche par titre | Un titre très courant peut ramener la bande-annonce d'un autre film, malgré le filtre |
| Contrôles anti-robots | YouTube bloque parfois les requêtes répétées : le script attend puis reprend |

---

## 6. Synthèse

| Source | Films | Variables utilisables pour la prédiction | Principale limite |
| --- | --- | --- | --- |
| Wikipedia | 5 986 | vues sur 7, 30 et 90 jours | seulement depuis juillet 2015 ; les 0 sont souvent des manquants |
| Google Trends | 3 441 | niveau sur 7, 30 et 90 jours, croissance, jour du pic | collecte partielle ; titres ambigus |
| YouTube | 10 616 | nombre de bandes-annonces, délai avant la sortie, chaîne officielle, durée | dates après la sortie pour un tiers des films |

Ces trois sources n'ajoutent aucun film au jeu de données : elles ajoutent des colonnes, qui seront jointes sur `imdb_id` au livrable 2. Elles ne font pas encore partie de la fusion (v0) ni du dataset préparé (chapitre 4). Elles ne couvrent qu'une partie des films, surtout les plus récents : parmi les 10 810 films qui ont une `class`, 2 598 ont des vues Wikipedia, 4 677 des données YouTube et 1 389 des données Google Trends. Leurs valeurs manquantes devront donc être traitées avant la modélisation, et les collectes YouTube et Google Trends, encore partielles, devront être terminées.
