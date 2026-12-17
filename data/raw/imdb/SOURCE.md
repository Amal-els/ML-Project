# Fiche de source — Fichiers bruts IMDb

**Responsable** : P2 · **Clé dans le fichier brut** : `tconst`, l'identifiant IMDb d'un titre (ex. `tt0111161`). C'est la clé commune qui sert à fusionner les cinq sources.

| Champ | Valeur |
| --- | --- |
| Origine (URL, dataset, endpoint) | https://datasets.imdbws.com/ : fichiers officiels publiés par IMDb, mis à jour chaque jour |
| Date de collecte | 2026-12-13 (téléchargement du 12 au 13 décembre 2026) |
| Fichier(s) | `data/raw/imdb/imdb_20261213.csv` (167 Mo) |
| Nombre de lignes | 763 460 (une ligne par film) |
| Nombre de colonnes | 20 |
| Films distincts avec `imdb_id` valide | 763 460 (aucun doublon, aucun identifiant invalide) |
| Films avec budget **et** recettes | 0 : IMDb ne publie ni budget ni recettes dans ces fichiers |
| Conditions d'utilisation / licence | Usage personnel et non commercial uniquement (conditions d'IMDb) |
| Méthode de collecte (script, paramètres, filtres) | `python -m movies.collect.imdb` (voir ci-dessous) |

## Méthode de collecte

Le script `src/movies/collect/imdb.py` télécharge les **sept fichiers** publiés par IMDb dans `data/raw/imdb/full/` (2 Go compressés). Ce dossier n'est pas versionné dans git, car trop volumineux.

| Fichier | Taille | Lignes | Contenu | Utilisé dans le CSV |
| --- | --- | --- | --- | --- |
| `title.basics` | 232 Mo | 13 060 796 | Titre, type, année, durée, genres de chaque titre | ✅ |
| `title.ratings` | 9 Mo | 1 742 444 | Note moyenne et nombre de votes | ✅ |
| `title.crew` | 85 Mo | 13 060 796 | Identifiants des réalisateurs et scénaristes | ✅ |
| `title.principals` | 795 Mo | 103 357 552 | Personnes principales de chaque titre (acteurs, producteurs, compositeurs…) | ✅ |
| `name.basics` | 314 Mo | 15 888 528 | Nom de chaque personne | ✅ |
| `title.akas` | 528 Mo | 60 996 995 | Titres traduits par pays et par langue | ❌ téléchargé, pas encore utilisé |
| `title.episode` | 56 Mo | 10 117 664 | Épisodes de séries | ❌ téléchargé, sans objet pour des films |

Les lignes comptent l'en-tête.

Construction du CSV :

```
title.basics ── garde titleType == "movie" ──► 763 460 films
      │
      ├── + title.ratings     (note, votes)
      ├── + title.crew        (identifiants réalisateurs, scénaristes)
      ├── + title.principals  (3 premiers acteurs, producteurs, compositeurs,
      │                        directeurs photo, monteurs)
      └── + name.basics       (identifiant nm… → nom de la personne)
      ▼
imdb_20261213.csv : 1 ligne = 1 film, 20 colonnes
```

Règles appliquées :

| Règle | Détail |
| --- | --- |
| Films uniquement | Seuls les titres de type `movie` sont gardés : courts métrages, téléfilms, vidéos, séries et épisodes sont exclus |
| Aucune transformation des valeurs | Tout est lu comme du texte : pas de conversion de nombres, pas de nettoyage |
| Valeurs manquantes | Sont considérées comme manquantes (case vide) : `\N` (marqueur d'IMDb), `NA`, `N/A`, `n/a`, `-`, `unknown`, `None`, `null` et une case vide, comme pour toutes les sources de l'équipe |
| Acteurs | Les 3 premières personnes créditées comme `actor`, `actress` ou `self` (personne jouant son propre rôle), dans l'ordre d'importance d'IMDb |
| Équipe technique | Toutes les personnes créditées comme `producer`, `composer`, `cinematographer` ou `editor` dans la liste des personnes principales d'IMDb |
| Listes de noms | Séparées par `\|`, car un nom peut contenir une virgule |

Pour reconstruire le CSV sans retélécharger : `python -m movies.collect.imdb --skip-download` (quelques minutes).

## Colonnes

La « colonne canonique » est le nom commun que toutes les sources utilisent dans le dataset fusionné. « — » signifie que la colonne n'est pas reprise dans la fusion.

| Colonne brute | Type | Description | Colonne canonique (C3) |
| --- | --- | --- | --- |
| `tconst` | texte | Identifiant IMDb du film | `imdb_id` |
| `titleType` | texte | Type de titre, toujours `movie` ici | — |
| `primaryTitle` | texte | Titre utilisé sur les affiches | `title` |
| `originalTitle` | texte | Titre dans la langue d'origine | `original_title` |
| `isAdult` | 0/1 | 1 si film pour adultes | — |
| `startYear` | année (AAAA) | Année de sortie | `year` |
| `endYear` | année (AAAA) | Année de fin, pour les séries uniquement : toujours vide ici | — |
| `runtimeMinutes` | entier | Durée en minutes | `runtime_min` |
| `genres` | liste, virgules | Jusqu'à 3 genres | `genres` |
| `averageRating` | décimal 0–10 | Note moyenne des utilisateurs IMDb | `imdb_rating` |
| `numVotes` | entier | Nombre de votes IMDb | `imdb_votes` |
| `directors` | liste d'identifiants, virgules | Identifiants des réalisateurs (`nm…`) | — |
| `writers` | liste d'identifiants, virgules | Identifiants des scénaristes (`nm…`) | — |
| `directorNames` | liste, `\|` | Noms des réalisateurs | `director` |
| `writerNames` | liste, `\|` | Noms des scénaristes | — |
| `castNames` | liste, `\|` | 3 premiers acteurs | — |
| `producerNames` | liste, `\|` | Producteurs | — |
| `composerNames` | liste, `\|` | Compositeurs | — |
| `cinematographerNames` | liste, `\|` | Directeurs de la photographie | — |
| `editorNames` | liste, `\|` | Monteurs | — |

`averageRating` et `numVotes` ne sont connues qu'après la sortie du film. Elles ne pourront pas servir à prédire le succès au livrable 2 (fuite de données). Les noms (acteurs, équipe) sont connus avant la sortie.

**Exemple**

| tconst | primaryTitle | startYear | runtimeMinutes | genres | averageRating | numVotes | directorNames | writerNames | castNames | producerNames | composerNames | cinematographerNames | editorNames |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tt0111161 | The Shawshank Redemption | 1994 | 142 | Drama | 9.3 | 3273057 | Frank Darabont | Stephen King\|Frank Darabont | Tim Robbins\|Morgan Freeman\|Bob Gunton | Niki Marvin | Thomas Newman | Roger Deakins | Richard Francis-Bruce |

## Taux de remplissage

| Colonne | Remplie | Colonne | Remplie |
| --- | --- | --- | --- |
| `primaryTitle` | 100 % | `writers`, `writerNames` | 76,5 % |
| `startYear` | 85,2 % | `castNames` | 78,8 % |
| `runtimeMinutes` | 64,5 % | `producerNames` | 63,9 % |
| `genres` | 89,8 % | `cinematographerNames` | 63,7 % |
| `averageRating`, `numVotes` | 46,3 % | `editorNames` | 56,5 % |
| `directors`, `directorNames` | 89,4 % | `composerNames` | 45,2 % |

## Problèmes connus

| Problème | Ampleur | Conséquence |
| --- | --- | --- |
| Pas de budget ni de recettes | Tous les films | IMDb ne permet pas de calculer `class` seul : il faut Kaggle, TMDB ou Wikidata |
| Films sans note | 409 999 films (53,7 %) | Surtout des films peu connus, sans aucun vote IMDb |
| Peu de films très vus | 49 723 films (6,5 %) avec au moins 1 000 votes | Les films très peu vus risquent de ne pas avoir de budget dans les autres sources |
| Année manquante | 113 067 films (14,8 %) | Films anciens ou mal renseignés |
| Films annoncés, pas encore sortis | 2 277 films après 2026 (jusqu'à 2032) | À exclure au nettoyage |
| Films pour adultes | 9 103 films (`isAdult = 1`) | À exclure ou non, décision au nettoyage |
| Titre traduit | 97 783 films où `primaryTitle` ≠ `originalTitle` | Normal pour les films non anglophones |
| Titres vidés par la règle des valeurs manquantes | 3 films | Un film intitulé exactement « NA » ou « None » a un titre vide |
| Nom introuvable | 56 films sans `directorNames` et 39 sans `writerNames` alors que les identifiants existent | La personne n'a pas de nom dans `name.basics` |
| Plusieurs réalisateurs | 61 442 films | Valeurs multiples dans `directors` et `directorNames` |
| Séparateur des genres | Tous les films | Virgule chez IMDb, alors que la règle commune impose `\|` : à convertir au nettoyage |
| Version de `name.basics` | 314 391 224 octets contre 314 322 620 annoncés par le serveur le 13/12 | Archive complète et lisible, mais pas la version annoncée : le serveur a probablement servi une autre version du jour |
| Taille du CSV | 167 Mo | Dépasse la limite de 100 Mo de GitHub : le fichier ne peut pas être poussé tel quel. En attendant, chacun peut le reconstruire avec le script |

## Vérification

```
python -m movies.validate data/raw/imdb/imdb_20261213.csv --source imdb
```

Résultat le 2026-12-13 : `OK : prêt pour le point de contrôle` (763 460 lignes, 763 460 films distincts).
