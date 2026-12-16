# Fiche de source — API OMDb

**Responsable** : P4 · **Clé dans le fichier brut** : `imdb_id` (déclarée dans `KEY_COLUMNS`)

| Champ | Valeur |
| --- | --- |
| Origine (URL, dataset, endpoint) | API OMDb, https://www.omdbapi.com/ : `GET /?i=<imdb_id>&apikey=<clé>`, une requête par film, valeurs par défaut de l'API (`plot=short`, `r=json`) |
| Date de collecte | 2026-12-15 (998 films, 03:22:37 à 03:53:02) et 2026-12-16 (24 760 films, 12:03:59 à 14:35:01, collecte partagée entre 4 personnes) |
| Fichier(s) | `data/raw/omdb/omdb_20261216.csv` (18 078 789 octets, versionné ; remplace `omdb_20261215.csv`). Réponses JSON exactes : `data/raw/omdb/shards/omdb_slotNNof12.jsonl` (versionnées) et `full/responses.jsonl` (local, ignoré par git) |
| Nombre de lignes | 25 749 (une ligne par film trouvé par OMDb ; 9 films absents d'OMDb) |
| Nombre de colonnes | 32 (les 29 d'origine + `Episode`, `Season`, `seriesID`, voir « Problèmes connus ») |
| Films distincts avec `imdb_id` valide | 25 749 (aucun doublon, aucun identifiant invalide, tous dans la v0) |
| Films avec budget **et** recettes | OMDb ne fournit ni budget ni recettes mondiales (`BoxOffice` = recettes aux États-Unis seulement). Couverture par groupe de la liste ciblée : groupe 0 (films de test) 20/20 (100 %), groupe 1 (budget et recettes mondiales > 0 dans la v0) 12 663/12 668 (99,96 %), groupe 2 (autres films de la v0) 13 066/13 070 (99,97 %) |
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
3. **Lancements du 2026-12-15** (`full/runs.jsonl`, P4) : 3 lancements, **999 requêtes** envoyées par le collecteur, 998 films trouvés, 0 absent, 0 échec.
   - 1 requête refusée (`401 Invalid API key!`) avant l'activation de la clé ;
   - `--max-requests 20` : les 20 films de test ;
   - `--max-requests 978` : les 978 premiers films du groupe 1.
4. **Collecte partagée du 2026-12-16** (procédure : `docs/collecte_omdb.md`) : les films restants sont répartis en 12 tranches (film de rang r dans la tranche `((r - 1) mod 12) + 1`), 3 tranches par personne, chacune écrite dans `shards/omdb_slotNNof12.jsonl` et `shards/runs_slotNNof12.jsonl` avec `python -m movies.collect.omdb collect --user U`. Les 998 films du 15/12 ne sont pas redemandés.
   - 45 lancements, **24 777 requêtes**, 24 760 films demandés : 24 751 trouvés, 9 absents, 0 échec ;
   - 17 requêtes sans film : 6 lancements arrêtés sur `401` (clé pas encore activée) et 9 sur `Request limit reached!` (quota journalier) ;
   - `python -m movies.collect.omdb merge` : 12 tranches, 24 760 films ajoutés, 0 film en double, 0 film dans la mauvaise tranche, 0 tranche faite avec un autre `targets.csv`.
5. **Construction du CSV** : `python -m movies.collect.omdb build`, une ligne par réponse `"Response": "True"`. Seules transformations :
   - colonne `imdb_id` = identifiant demandé, au format du contrat C1 (clé de fusion) ;
   - la chaîne exacte `"N/A"` d'OMDb est écrite en cellule vide (C5).

   Aucune autre conversion : les dates, durées, votes et montants restent des textes tels que reçus. `Ratings` est gardé en texte JSON, et la valeur de chaque source en est extraite telle quelle (`"87%"`, `"74/100"`).

   Les réponses JSON des 998 films du 15/12 ne sont que dans le `full/responses.jsonl` local de P4 (ignoré par git). `build` a donc été lancé sur les 24 760 réponses des tranches (24 751 lignes), puis les 998 lignes de `omdb_20261215.csv`, produites par le même `build`, ont été ajoutées en tête (colonnes `Episode`, `Season`, `seriesID` vides pour elles). Résultat : `omdb_20261216.csv`, 25 749 lignes, identique à ce que `build` aurait produit avec toutes les réponses.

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
| `Episode`, `Season`, `seriesID` | texte | Champs propres aux épisodes de série (remplis pour 1 seul titre, voir « Problèmes connus ») | aucune |
| `collected_at` | date-heure ISO | Moment où la réponse a été reçue | aucune (traçabilité) |

**(fuite)** : connue seulement après la sortie, interdite comme variable explicative au livrable 2 (`LEAKAGE_COLUMNS`).

Le renommage est dans `RAW_TO_CANONICAL` de `src/movies/collect/omdb.py`. `content_rating`, `main_actors` et `us_gross_usd` ne sont pas encore dans `schema.py` sur `main` : ils sont proposés sur une autre branche. Le renommage est gardé tel quel en attendant la fusion.

## Problèmes connus

Chiffres obtenus avec `python -m movies.collect.omdb audit --merged <v0>`. Rien n'est corrigé dans le brut : ces points sont traités au nettoyage.

**Couverture**
- 25 749 films trouvés sur 25 758 demandés (99,97 %) : 20/20 films de test, 12 663/12 668 du groupe 1, 13 066/13 070 du groupe 2.
- 9 films absents d'OMDb (`Error getting data.`) : `tt26657665`, `tt52883934`, `tt17161826`, `tt26659406`, `tt15340236`, `tt14582816`, `tt32544379`, `tt8259442`, `tt23847450`.
- Aucun `imdbID` différent de l'identifiant demandé. Tous les `imdb_id` du CSV sont dans la v0 et dans `targets.csv`.
- `Type` vaut `movie` pour 25 748 films et `episode` pour 1 : *Sailor Moon Eternal: The Movie. Part 2* (tt25407384), qu'OMDb classe comme épisode 2 de la saison 4 de la série tt3124992. C'est le seul titre qui remplit les champs `Episode`, `Season` et `seriesID` ; les 25 748 autres les ont vides.

**Valeurs manquantes** (cellules vides, venant de `"N/A"`)
- `Website` 25 745 (100,0 %), `Production` 25 511 (99,1 %), `DVD` 25 510 (99,1 %) : champs quasiment vides, inutilisables.
- `Metascore` et `rating_metacritic` 13 492 (52,4 %), `BoxOffice` 12 500 (48,5 %), `rating_rotten_tomatoes` 10 354 (40,2 %), `Awards` 7 761 (30,1 %), `Rated` 7 218 (28,0 %).
- `imdbRating` et `rating_imdb` 1 231 (4,8 %), `Writer` 969 (3,8 %), `imdbVotes` 788 (3,1 %), `Plot` 658, `Runtime` 614, `Released` 400, `Poster` 309, `Actors` 296, `Language` 200, `Genre` 122, `Director` 100, `Country` 90. Aucun vide pour `Title`, `Year`, `Ratings`, `Type`.

**Formats non conformes au contrat C5** (presque tous réguliers, donc convertibles)
- `Released` : 25 349/25 349 au format jour, mois abrégé en anglais, année, ex. *The Shawshank Redemption* (tt0111161) `14 Oct 1994`.
- `Runtime` : 25 134/25 135 au format `N min`, ex. `142 min`. Une exception : *Trap* (tt1494828, 2010) `59S min`, à traiter au nettoyage.
- `imdbVotes` : séparateur de milliers pour 18 785 valeurs sur 24 961, ex. `3,273,486`.
- `BoxOffice` : 13 249/13 249 au format `$N,NNN,NNN`, ex. `$28,767,189`. Recettes aux États-Unis uniquement : ne pas utiliser pour `class`.
- Listes séparées par `, ` (et non `|`) : `Genre` 20 373 valeurs multiples, ex. *The Godfather* (tt0068646) `Crime, Drama` ; `Country` 7 672 ; `Language` 7 754 ; `Director` 2 290, ex. *The Matrix* (tt0133093) `Lana Wachowski, Lilly Wachowski` ; `Writer` 16 245.
- `Country` et `Language` sont des noms anglais (`United States`, `English`), pas des codes ISO.
- `Actors` : 3 noms pour 25 061 films, 1 nom pour 164, 2 noms pour 138, 4 noms pour 90.

**Notes**
- `Ratings` contient l'IMDb pour 24 518 films, Rotten Tomatoes pour 15 395, Metacritic pour 12 257.
- `Metascore` et `rating_metacritic` sont remplis ensemble pour 12 257 films et égaux dans tous les cas ; jamais l'un sans l'autre. Même chose pour `imdbRating` et `rating_imdb` (24 518/24 518).
- `rating_rotten_tomatoes` : 15 395/15 395 au format `N%`, ex. `89%`.
- `imdbRating` et `imdbVotes` sont mesurés au moment de la collecte. Sur les 24 518 films avec une note, 4 372 notes et 24 120 nombres de votes diffèrent du dump IMDb de la v0, ex. *The Shawshank Redemption* : 3,273,486 votes sur OMDb, 3273057 dans le dump.

**Awards** (texte libre, 17 988 films renseignés)
- `Won N Oscar(s).` : 757, ex. *The Godfather* `Won 3 Oscars. 31 wins & 31 nominations total`.
- `Nominated for N Oscar(s).` : 1 421, ex. *The Shawshank Redemption* `Nominated for 7 Oscars. 21 wins & 43 nominations total`.
- Autre prix nommé en tête (BAFTA…) : 458, ex. *Harry Potter and the Order of the Phoenix* (tt0373889) `Nominated for 2 BAFTA Awards. 17 wins & 50 nominations total`.
- `N wins & N nominations` : 11 745 ; prix seuls : 1 511, ex. *Manos unidas* (tt4261452) `1 win` ; nominations seules : 4 719, ex. *White Dog* (tt0084899) `1 nomination total`.
- 12 378 textes finissent par `total`. Un seul texte ne suit aucun motif : *Kill Bill: The Whole Bloody Affair* (tt6019206) `. See the Top 250 movies as rated by IMDb users`, qui n'est pas un prix (valeur à vider au nettoyage).

**Classification (`Rated`)**
- Valeurs principales : `R` 7 085, `PG-13` 3 336, `Not Rated` 3 149, `PG` 2 341, `Approved` 666, `Unrated` 450, `G` 448, `TV-MA` 310, `TV-14` 279, `TV-PG` 151, `Passed` 71, `NC-17` 45, vide 7 218 ; une vingtaine de valeurs rares (`TV-G`, `13+`, `X`, `GP`, `18+`, `M`, `16+`, `M/PG`, `E10+`…).
- `Not Rated`, `Unrated`, `NOT RATED` et `UNRATED` (3 601 films) signifient « pas de classification » : ce sont des valeurs manquantes déguisées. `Approved`, `Passed`, `GP`, `M`, `M/PG` et `X` sont d'anciens systèmes, les `TV-*` des classifications télé, `13+`, `16+`, `18+` des classifications de plateformes.

**Autres**
- Aucun `Title`, `Director`, `Writer` ou `Production` égal à une valeur de `MISSING_TOKENS` (comme `None`).

## Vérification

```
python -m movies.validate data/raw/omdb/omdb_20261216.csv --source omdb
```

Résultat du 2026-12-16 : `OK : prêt pour le point de contrôle` (25 749 lignes, 32 colonnes, 25 749 films distincts).
