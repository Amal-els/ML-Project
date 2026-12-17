# Fiche de source — Recherches Google avant la sortie (Google Trends)

**Responsable** : P2 (code) · collecte partagée entre les 5 membres · **Clé** : `imdb_id`

Mesure de l'intérêt du public pour un film **avant** sa sortie : le volume de recherches Google sur le film dans les 7, 30 et 90 jours précédant la date de sortie, ramené à une échelle commune. Toutes ces valeurs sont connues avant la sortie : elles peuvent servir de variables explicatives.

| Champ | Valeur |
| --- | --- |
| Origine | Google Trends (https://trends.google.com), interrogé avec la bibliothèque non officielle `pytrends`, **sans compte ni clé d'API** : suggestions de sujets et intérêt au fil du temps, monde entier |
| Date de collecte | Fichiers déposés le 15 décembre 2026 (premier passage) et le 17 décembre 2026 (part 2 de la collecte partagée) ; chaque part a duré plusieurs heures avant son dépôt |
| Fichiers | `google_trends_progress.csv` (73 films, 6 Ko), `google_trends_shard2of5_progress.csv` (3 368 films, 264 Ko) ; étalonnage : `google_trends_anchor_scales.csv` (46 lignes) |
| Nombre de lignes | 3 441 films distincts, une ligne par film, 10 colonnes |
| Films concernés | Films du fichier fusionné `data/interim/movies_merged_v0.csv` dont la fenêtre de 90 jours commence **après le 1er janvier 2004** (début de Google Trends), les films qui ont un budget et des recettes en premier, puis du plus récent au plus ancien |
| Conditions d'utilisation | Données publiques de Google Trends (indices relatifs, pas de volumes) ; usage limité à ce projet d'étude |
| Code | `python -m movies.collect.google_trends --shard K/5` (`src/movies/collect/google_trends.py`, parties communes dans `films.py`) |

## État de la collecte (17/12/2026)

| Fichier | Part | Films | Statut |
| --- | --- | --- | --- |
| `google_trends_progress.csv` | premier passage, avant la répartition | 73 | déposé (P2, 15/12) |
| `google_trends_shard2of5_progress.csv` | 2/5 | 3 368 | déposé (P2, 17/12) |
| `google_trends_shard3of5_progress.csv` | 3/5 | 3 942 | collecté par P3, **pas encore déposé** |
| — | 1/5, 4/5, 5/5 | — | non déposées |

3 441 des 17 040 films visés sont collectés (7 068 avec la part 3). La répartition et le nom des fichiers suivent les mêmes règles que YouTube (voir `data/raw/youtube/SOURCE.md` et [docs/collecte_partagee.md](../../../docs/collecte_partagee.md)). Regroupement final : `python -m movies.collect.combine google_trends`.

## Méthode

1. **Identifier le film.** Google regroupe les recherches sur une même entité en « sujets ». Le script demande les suggestions de Google pour le titre et garde le premier sujet de type « film » sorti l'année du film, à un an près (`query_type = topic`). Sinon, il cherche le titre comme simple mot-clé, limité à la catégorie Cinéma de Google, n° 34 (`query_type = search_term`).
2. **Fenêtre.** De 90 jours avant la sortie jusqu'à la veille de la sortie.
3. **Mot de référence.** Google Trends ne donne pas de volumes, seulement un indice de 0 à 100 relatif au terme le plus recherché de la même demande. Le film est donc demandé **avec un mot de référence**, essayé dans cet ordre : « film review », puis « trailer », puis « movie ». Le script garde le premier dont l'indice moyen atteint au moins 2 sur la fenêtre, pour que le mot reste mesurable sans écraser le film.
4. **Échelle commune.** Les valeurs sont ramenées à l'échelle du mot « movie » grâce aux rapports entre mots de référence, mesurés **une fois par année civile** et enregistrés dans `google_trends_anchor_scales.csv` :

```
 film ──÷──► « film review » ──×── film review / trailer ──×── trailer / movie ──► fraction de « movie »
```

   Contrôle : pour *Avengers: Endgame*, la chaîne donne 0,194 et la comparaison directe avec « movie » 0,206.
5. **Calcul** des moyennes sur 7, 30 et 90 jours, de la croissance de la dernière semaine et du jour du pic.
6. **Blocages** : pause de 2 à 4 s entre deux requêtes ; si Google refuse, attente de 1 à 5 minutes (5 essais), puis longue pause de 30 min à 3 h. Un film qui échoue deux fois est sauté et repris au lancement suivant.

### Fichier d'étalonnage `google_trends_anchor_scales.csv`

| Colonne | Description |
| --- | --- |
| `year` | Année civile de mesure (2004 à 2026) : celle du début de la fenêtre du film |
| `smaller` | Mot de référence le plus faible de la paire : `film review` (comparé à `trailer`) ou `trailer` (comparé à `movie`) |
| `smaller_over_larger` | Rapport des indices moyens sur l'année : `smaller / larger` |

2 lignes par année, 46 lignes en tout. Le fichier est commun à toutes les parts : un rapport déjà présent est réutilisé, un rapport absent est mesuré puis ajouté.

## Colonnes

| Nom | Type | Ce qu'elle représente |
| --- | --- | --- |
| `imdb_id` | texte | Identifiant IMDb du film |
| `query` | texte | Sujet Google (code `/m/…` ou `/g/…`) ou titre utilisé |
| `query_type` | texte | `topic` (sujet « film » trouvé) ou `search_term` (titre seul) |
| `anchor_used` | texte | Mot de référence utilisé |
| `release_date` | date | Date de sortie utilisée (celle de la v0) |
| `trends_vs_movie_7d` | réel | Recherches sur le film dans les 7 jours avant la sortie, en fraction des recherches sur « movie » |
| `trends_vs_movie_30d` | réel | Même mesure sur 30 jours |
| `trends_vs_movie_90d` | réel | Même mesure sur 90 jours |
| `trends_growth_7d_vs_90d` | réel | Niveau de la dernière semaine ÷ niveau moyen sur 90 jours (> 1 : l'intérêt monte avant la sortie) ; vide si le film n'a jamais dépassé 0 |
| `trends_peak_day` | entier | Jours entre le pic de recherches et la sortie ; vide si le film n'a jamais dépassé 0 |

Exemple :

| imdb_id | query | query_type | anchor_used | release_date | trends_vs_movie_7d | trends_vs_movie_30d | trends_vs_movie_90d | trends_growth_7d_vs_90d | trends_peak_day |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tt0468569 | /m/0btpm6 | topic | film review | 2008-07-16 | 0.10634 | 0.06277 | 0.03741 | 2.8261 | 1 |

## Résultat

| | Valeur |
| --- | --- |
| Sujet « film » trouvé | 2 086 films (61 %) |
| Titre seul | 1 355 films (39 %) |
| Mot de référence | « film review » pour 3 433 films, « trailer » pour 8, « movie » jamais |
| Valeur 0 sur 7 jours | 1 381 films (40 %) |
| Croissance et jour du pic vides | 1 058 films (31 %) |
| Films présents dans le dataset propre | 3 226, dont 1 389 avec `class` |

## Problèmes connus

| Problème | Détail |
| --- | --- |
| Beaucoup de 0 | 40 % des films ont 0 : leurs recherches sont trop faibles pour apparaître face au mot de référence. Ce sont surtout des petits films ; la variable distingue quand même les grosses sorties des petites |
| Titres ambigus | Sans sujet « film », un titre courant mélange le film avec d'autres recherches. Exemple : *Moon* (2009) a la valeur la plus haute de l'échantillon, à cause du mot « moon » |
| Étalonnage propre à chaque ordinateur | Chaque membre a mesuré ses propres rapports entre mots de référence. Entre la version déposée par P2 et celle de P3 (mêmes 46 paires année / mot), l'écart médian est de 0 % et l'écart maximal de 5,4 %. Les valeurs de deux parts peuvent donc différer de quelques pour cent pour un même niveau de recherche. Le rapport utilisé n'est pas enregistré film par film |
| Indice relatif | Les valeurs sont des rapports, pas des nombres de recherches |
| Limite de requêtes | Google refuse vite les requêtes répétées depuis une même adresse : 7 à 75 secondes par film, collecte non terminée |
| Bibliothèque non officielle | `pytrends` dépend du fonctionnement interne du site de Google et peut cesser de fonctionner |

## Reproduire

```bash
python -m movies.collect.google_trends --shard K/5   # K = numéro de sa part, 1 à 5
python -m movies.collect.combine google_trends        # une fois toutes les parts déposées
```

Le script reprend là où il s'est arrêté s'il est interrompu. Les valeurs Google Trends sont échantillonnées : une nouvelle collecte peut donner des valeurs légèrement différentes.
