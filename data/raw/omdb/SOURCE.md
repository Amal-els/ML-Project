# Fiche de source — API OMDb

**Responsable** : P4 · **Clé dans le fichier brut** : `imdb_id` (déclarée dans `KEY_COLUMNS`)

| Champ | Valeur |
| --- | --- |
| Origine (URL, dataset, endpoint) | API OMDb, https://www.omdbapi.com/ : `GET /?i=<imdb_id>&apikey=<clé>`, une requête par film, valeurs par défaut de l'API (`plot=short`, `r=json`) |
| Date de collecte | 2026-12-15 (première réponse 03:22:37, dernière 03:53:02) |
| Fichier(s) | `data/raw/omdb/omdb_20261215.csv` (734 639 octets, versionné). Réponses JSON exactes : `data/raw/omdb/full/responses.jsonl` (local, ignoré par git) |
| Nombre de lignes | 998 (une ligne par film trouvé par OMDb) |
| Nombre de colonnes | 29 |
| Films distincts avec `imdb_id` valide | 998 (aucun doublon, aucun identifiant invalide) |
| Films avec budget **et** recettes | OMDb ne fournit ni budget ni recettes mondiales (`BoxOffice` = recettes aux États-Unis seulement). Couverture par groupe de la liste ciblée : groupe 0 (films de test) 20/20 (100 %), groupe 1 (budget et recettes mondiales > 0 dans la v0) 978/12 668 (7,72 %), groupe 2 (autres films de la v0) 0/13 070 (0 %) |
| Conditions d'utilisation / licence | Contenu sous licence [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) (mention sur omdbapi.com) : usage non commercial, attribution obligatoire. Attribution : *« Données : OMDb API (https://www.omdbapi.com/), CC BY-NC 4.0. »* Clé gratuite : 1 000 requêtes par jour |
| Méthode de collecte (script, paramètres, filtres) | `python -m movies.collect.omdb targets`, `collect`, `build` (code : `src/movies/collect/omdb.py`). Voir ci-dessous |

## Méthode de collecte

1. **Liste des films à demander** : `data/raw/omdb/targets.csv` (colonnes `imdb_id`, `group`, `rank`), construite par
   `python -m movies.collect.omdb targets --from movies_merged_v0.csv` à partir de la v0 du commit `7ed65ff` (25 758 films, tous avec un `imdb_id` valide).
   - groupe 0 : les 20 films de `data/sample/imdb_ids_test20.txt`, dans l'ordre du fichier ;
   - groupe 1 (12 668 films) : budget > 0 dans une colonne `budget_usd__*` (`tmdb`, `wikidata`, `kaggle`) **et** recettes mondiales > 0 dans `revenue_usd__tmdb`, `revenue_usd__kaggle` ou `revenue_worldwide_usd__wikidata`. Les colonnes américaines (`us_gross_usd__kaggle_imdb5000`, `revenue_usa_usd__wikidata`) et `revenue_unspecified_usd__wikidata` (zone inconnue) ne comptent pas : la cible (C4) repose sur les recettes mondiales. Les 20 films de test remplissent aussi ce critère, mais sont déjà dans le groupe 0 ;
   - groupe 2 (13 070 films) : tous les autres films de la v0 ;
   - groupes 1 et 2 mélangés avec une graine fixe (`SEED = 20261213`) : les films collectés avant l'échéance forment un échantillon aléatoire de leur groupe.
2. **Collecte** : `python -m movies.collect.omdb collect --max-requests N`. Les films sont demandés dans l'ordre de `rank`, au plus 5 requêtes par seconde, avec nouvelles tentatives en cas d'erreur réseau, 429 ou 5xx. Chaque réponse est écrite tout de suite dans `full/responses.jsonl` ; un film déjà demandé (trouvé ou absent) n'est jamais redemandé, la collecte reprend donc là où elle s'est arrêtée. Arrêt propre au quota journalier.
3. **Lancements** (`full/runs.jsonl`) : 3 lancements le 2026-12-15, **999 requêtes** envoyées par le collecteur, 998 films trouvés, 0 absent, 0 échec.
   - 1 requête refusée (`401 Invalid API key!`) avant l'activation de la clé ;
   - `--max-requests 20` : les 20 films de test ;
   - `--max-requests 978` : les 978 premiers films du groupe 1.
4. **Construction du CSV** : `python -m movies.collect.omdb build`, une ligne par réponse `"Response": "True"`. Seules transformations :
   - colonne `imdb_id` = identifiant demandé, au format du contrat C1 (clé de fusion) ;
   - la chaîne exacte `"N/A"` d'OMDb est écrite en cellule vide (C5).

   Aucune autre conversion : les dates, durées, votes et montants restent des textes tels que reçus. `Ratings` est gardé en texte JSON, et la valeur de chaque source en est extraite telle quelle (`"87%"`, `"74/100"`).

## Colonnes

| Colonne brute | Type | Description | Colonne canonique (C3) |
| --- | --- | --- | --- |
| `imdb_id` | texte | Identifiant IMDb demandé, format C1 | `imdb_id` |
| `imdb_id_omdb` | texte | `imdbID` tel que renvoyé par OMDb (traçabilité) | aucune |
| `Title` | texte | Titre (en anglais) | `title` |
| `Year` | texte (4 chiffres) | Année de sortie | `year` |
| `Rated` | texte | Classification d'âge américaine (`R`, `PG-13`, `Not Rated`…) | `content_rating` |
| `Released` | texte (`14 Oct 1994`) | Date de sortie | `release_date` (à convertir en ISO) |
| `Runtime` | texte `N min` | Durée (`142 min`) | `runtime_min` (à convertir) |
| `Genre` | texte, liste séparée par `, ` | Genres | `genres` |
| `Director` | texte, liste séparée par `, ` | Réalisateur(s) | `director` |
| `Writer` | texte, liste séparée par `, ` | Scénaristes | aucune |
| `Actors` | texte, liste séparée par `, ` | Acteurs principaux (3 en général) | `main_actors` |
| `Plot` | texte | Résumé court | aucune |
| `Language` | texte, liste séparée par `, ` | Langues (noms anglais : `English`) | aucune (pas un code ISO 639-1) |
| `Country` | texte, liste séparée par `, ` | Pays (noms anglais : `United States`) | `countries` (à convertir) |
| `Awards` | texte | Résumé des prix (`Won 3 Oscars. 31 wins & 31 nominations total`) **(fuite)** | aucune ; `awards_wins` et `awards_nominations` après analyse du texte au nettoyage |
| `Poster` | texte (URL) | Affiche | aucune |
| `Ratings` | texte JSON | Liste `[{"Source", "Value"}]` telle que reçue **(fuite)** | aucune |
| `rating_imdb` | texte `N.N/10` | Valeur `Internet Movie Database` de `Ratings` **(fuite)** | aucune (doublon de `imdbRating`) |
| `rating_rotten_tomatoes` | texte `N%` | Valeur `Rotten Tomatoes` de `Ratings` **(fuite)** | `rt_score` (à convertir) |
| `rating_metacritic` | texte `N/100` | Valeur `Metacritic` de `Ratings` **(fuite)** | aucune (doublon de `Metascore`) |
| `Metascore` | texte `N` | Score Metacritic 0-100 **(fuite)** | `metascore` |
| `imdbRating` | texte `N.N` | Note IMDb 0-10, à la date de collecte **(fuite)** | `imdb_rating` |
| `imdbVotes` | texte `1,234,567` | Nombre de votes IMDb, à la date de collecte **(fuite)** | `imdb_votes` (à convertir) |
| `Type` | texte | Type de titre (`movie`) | aucune |
| `DVD` | texte | Date de sortie en DVD | aucune |
| `BoxOffice` | texte `$1,234,567` | Recettes **aux États-Unis seulement** **(fuite)** | `us_gross_usd` (jamais `revenue_usd`) |
| `Production` | texte | Société de production | aucune |
| `Website` | texte | Site officiel | aucune |
| `collected_at` | date-heure ISO | Moment où la réponse a été reçue | aucune (traçabilité) |

**(fuite)** : connue seulement après la sortie, interdite comme variable explicative au livrable 2 (`LEAKAGE_COLUMNS`).

Le renommage est dans `RAW_TO_CANONICAL` de `src/movies/collect/omdb.py`. `content_rating`, `main_actors` et `us_gross_usd` ne sont pas encore dans `schema.py` sur `main` : ils sont proposés sur une autre branche. Le renommage est gardé tel quel en attendant la fusion.

## Problèmes connus

Chiffres obtenus avec `python -m movies.collect.omdb audit --merged <v0>`. Rien n'est corrigé dans le brut : ces points sont traités au nettoyage.

**Couverture partielle**
- 998 films sur 25 758 demandables (quota gratuit de 1 000 requêtes par jour) : 20/20 films de test, 978/12 668 du groupe 1 (7,72 %), 0/13 070 du groupe 2. 24 760 films restent à demander. L'ordre aléatoire à graine fixe fait des 978 films un échantillon aléatoire du groupe 1, pas les films les plus connus.
- Aucun film absent d'OMDb, aucun `imdbID` différent de l'identifiant demandé, aucun champ inattendu. `Type` vaut `movie` pour les 998 films.

**Valeurs manquantes** (cellules vides, venant de `"N/A"`)
- `Website` 998 (100 %), `Production` 991 (99,3 %), `DVD` 987 (98,9 %) : champs quasiment vides, inutilisables.
- `Metascore` et `rating_metacritic` 357 (35,8 %), `BoxOffice` 307 (30,8 %), `rating_rotten_tomatoes` 243 (24,3 %), `Awards` 191 (19,1 %), `Rated` 161 (16,1 %).
- `imdbRating` et `rating_imdb` 30 (3,0 %), `imdbVotes` 18 (1,8 %), `Writer` 15, `Plot` 14, `Released` 11, `Runtime` 7, `Poster` 7, `Actors` 3, `Director` 2, `Genre` 1. Aucun vide pour `Title`, `Year`, `Language`, `Country`, `Ratings`.

**Formats non conformes au contrat C5** (tous réguliers, donc convertibles)
- `Released` : 987/987 au format jour, mois abrégé en anglais, année, ex. *The Shawshank Redemption* (tt0111161) `14 Oct 1994`.
- `Runtime` : 991/991 au format `N min`, ex. `142 min`.
- `imdbVotes` : séparateur de milliers pour 871 valeurs sur 980, ex. `3,273,486`.
- `BoxOffice` : 691/691 au format `$N,NNN,NNN`, ex. `$28,767,189`. Recettes aux États-Unis uniquement : ne pas utiliser pour `class`.
- Listes séparées par `, ` (et non `|`) : `Genre` 864 valeurs multiples, ex. *The Godfather* (tt0068646) `Crime, Drama` ; `Country` 346 ; `Language` 371 ; `Director` 79, ex. *The Matrix* (tt0133093) `Lana Wachowski, Lilly Wachowski` ; `Writer` 706.
- `Country` et `Language` sont des noms anglais (`United States`, `English`), pas des codes ISO.
- `Actors` : 3 noms pour 989 films, 1 nom pour 3, 2 noms pour 2, 4 noms pour 1. `main_actors` correspond donc presque toujours aux 3 acteurs principaux.

**Notes**
- `Ratings` contient l'IMDb pour 968 films, Rotten Tomatoes pour 755, Metacritic pour 641.
- `Metascore` et `rating_metacritic` sont remplis ensemble pour 641 films et égaux dans les 641 cas ; jamais l'un sans l'autre. Même chose pour `imdbRating` et `rating_imdb` (968/968).
- `rating_rotten_tomatoes` : 755/755 au format `N%`, ex. `89%`.
- `imdbRating` et `imdbVotes` sont mesurés au moment de la collecte. Sur les 968 films avec une note, 107 notes et 958 nombres de votes diffèrent du dump IMDb de la v0, ex. *The Shawshank Redemption* : 3,273,486 votes sur OMDb, 3273057 dans le dump.

**Awards** (texte libre, 807 films renseignés)
- `Won N Oscar(s).` : 66, ex. *The Godfather* `Won 3 Oscars. 31 wins & 31 nominations total`.
- `Nominated for N Oscar(s).` : 89, ex. *The Shawshank Redemption* `Nominated for 7 Oscars. 21 wins & 43 nominations total`.
- Autre prix nommé en tête (BAFTA…) : 19, ex. *Harry Potter and the Order of the Phoenix* (tt0373889) `Nominated for 2 BAFTA Awards. 17 wins & 50 nominations total`.
- `N wins & N nominations` : 558 ; prix seuls : 48, ex. *Manos unidas* (tt4261452) `1 win` ; nominations seules : 201, ex. *White Dog* (tt0084899) `1 nomination total`.
- 642 textes finissent par `total`. Les 807 textes suivent tous l'un de ces motifs : `awards_wins` et `awards_nominations` peuvent être extraits par expressions régulières.

**Classification (`Rated`)**
- Valeurs : `R` 348, `PG-13` 193, `PG` 107, `Not Rated` 100, `G` 21, `Approved` 19, `Unrated` 13, `TV-MA` 11, `TV-PG` 8, `TV-14` 7, `Passed` 5, `X` 1, `TV-G` 1, `GP` 1, `18+` 1, `TV-Y7` 1, vide 161.
- `Not Rated` et `Unrated` (113 films) signifient « pas de classification » : ce sont des valeurs manquantes déguisées. `Approved`, `Passed`, `GP` et `X` sont d'anciens systèmes, et les `TV-*` des classifications télé.

**Autres**
- Aucun `Title`, `Director`, `Writer` ou `Production` égal à une valeur de `MISSING_TOKENS` (comme `None`).

## Vérification

```
python -m movies.validate data/raw/omdb/omdb_20261215.csv --source omdb
```

Résultat du 2026-12-15 : `OK : prêt pour le point de contrôle` (998 lignes, 29 colonnes, 998 films distincts).
