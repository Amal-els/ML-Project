# Fiche de source — Vues des pages Wikipedia avant la sortie

**Responsable** : P2 · **Clé** : `imdb_id`

Mesure de l'intérêt du public pour un film **avant** sa sortie : le nombre de fois où sa page Wikipedia en anglais a été consultée dans les 7, 30 et 90 jours précédant la date de sortie. Toutes ces valeurs sont connues avant la sortie : elles peuvent servir de variables explicatives.

| Champ | Valeur |
| --- | --- |
| Origine | 1. Wikidata (requête SPARQL, https://query.wikidata.org/sparql) pour trouver le titre de l'article anglais à partir de l'identifiant IMDb. 2. API Wikimedia Pageviews (https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia.org/all-access/user/…) pour les vues par jour |
| Date de collecte | du 14 au 15 décembre 2026 |
| Fichier | `data/raw/wikipedia/wikipedia_20261215.csv` (350 Ko) |
| Nombre de lignes | 5 986 (un film par ligne, aucun doublon) |
| Films concernés | films du fichier fusionné `data/interim/movies_merged_v0.csv` sortis **après le 1er juillet 2015** et ayant un article Wikipedia en anglais |
| Licence | Données Wikimedia sous licence CC0 (domaine public) |
| Code | `python -m movies.collect.wikipedia` (`src/movies/collect/wikipedia.py`) |

## Méthode

1. Pour chaque film, Wikidata donne l'article Wikipedia anglais lié à son identifiant IMDb (propriété `P345`). Si plusieurs éléments Wikidata partagent le même identifiant (par exemple un film et sa ressortie), on garde celui qui a des articles dans le plus de langues : c'est le film principal.
2. L'API Pageviews renvoie les vues **humaines** par jour (les robots sont exclus, paramètre `user`), de 90 jours avant la sortie jusqu'à la veille de la sortie.
3. Les vues sont additionnées sur trois fenêtres : 7, 30 et 90 jours avant la sortie.

```
 sortie − 90 j          sortie − 30 j       sortie − 7 j    sortie
      │────────────────────│──────────────────│─────────────│
      └────────────────── pageviews_90d ────────────────────┘
                           └──────── pageviews_30d ─────────┘
                                              └ pageviews_7d ┘
```

## Colonnes

| Nom | Type | Ce qu'elle représente |
| --- | --- | --- |
| `imdb_id` | texte | Identifiant IMDb du film |
| `wikipedia_title` | texte | Titre actuel de l'article Wikipedia anglais |
| `release_date` | date | Date de sortie utilisée (colonne `release_date` du fichier fusionné) |
| `pageviews_7d` | entier | Vues dans les 7 jours avant la sortie |
| `pageviews_30d` | entier | Vues dans les 30 jours avant la sortie |
| `pageviews_90d` | entier | Vues dans les 90 jours avant la sortie |
| `days_with_data_90d` | entier | Nombre de jours, sur les 90, pour lesquels l'API a renvoyé une valeur (0 à 90) |

Exemple :

| imdb_id | wikipedia_title | release_date | pageviews_7d | pageviews_30d | pageviews_90d | days_with_data_90d |
| --- | --- | --- | --- | --- | --- | --- |
| tt4154796 | Avengers: Endgame | 2019-04-24 | 1425244 | 3381337 | 6050642 | 90 |

## ⚠️ Attention : les valeurs 0

**1 919 films (32 %) ont 0 vue sur les 90 jours** (`days_with_data_90d = 0`). Ce sont surtout des films modestes ou non anglophones (exemples : *Baaji*, film marathi ; *Mastaney*, film pendjabi ; *Shinjuku Swan II*, film japonais).

**Un 0 ne veut pas dire « personne ne s'intéressait au film »**, mais « aucune page sous ce titre avant la sortie ». Deux causes probables :

| Cause | Pourquoi on obtient 0 |
| --- | --- |
| L'article a été créé **après** la sortie du film | Pas de page, donc pas de vues avant la sortie |
| L'article a été **renommé** après la sortie (par exemple « Baaji » devenu « Baaji (2019 film) ») | L'API ne compte que les vues sous le titre **actuel**, pas sous l'ancien |

**Recommandation pour le nettoyage** : ne pas utiliser 0 comme une vraie valeur. Soit le traiter comme une valeur manquante, soit créer une variable « page Wikipedia existante avant la sortie » (1 si `days_with_data_90d > 0`, 0 sinon).

## Autres problèmes connus

| Problème | Détail |
| --- | --- |
| Pages créées pendant la fenêtre | 1 278 films ont entre 1 et 89 jours de données : la page est apparue entre 90 jours avant et la veille de la sortie. Leurs totaux couvrent moins de jours que la fenêtre. `days_with_data_90d` permet de les repérer |
| Fenêtre avant juillet 2015 | L'API n'a pas de données avant le 1er juillet 2015. Si une fenêtre commence avant cette date, sa valeur est vide : 7 vides pour `pageviews_7d`, 42 pour `pageviews_30d`, 179 pour `pageviews_90d` |
| Films sans article anglais | Les films du fichier fusionné sortis après juillet 2015 mais sans article Wikipedia anglais (environ 2 350) n'apparaissent pas dans ce fichier |
| Dates de sortie futures | Quelques films ont une date de sortie postérieure à la collecte (jusqu'au 22 octobre 2027) : leurs fenêtres sont incomplètes |
| Date de sortie | La date vient de TMDB, sinon de Wikidata ou de Kaggle. C'est souvent la toute première sortie (festival ou premier pays), pas forcément la sortie aux États-Unis |

## Reproduire

```bash
python -m movies.collect.wikipedia
```

Environ 10 heures : l'API Wikimedia limite à environ 10 requêtes par minute pour ce client. Le script reprend où il s'est arrêté s'il est interrompu.
