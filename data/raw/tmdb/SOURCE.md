# Fiche de source — API TMDB

**Responsable** : P3 · **Clé dans le fichier brut** : `imdb_id` (déclarée dans `KEY_COLUMNS`)

| Champ | Valeur |
| --- | --- |
| Origine (URL, dataset, endpoint) | API TMDB v3, https://api.themoviedb.org/3 : `/discover/movie`, `/movie/{id}?append_to_response=credits,keywords,release_dates`, `/find/{imdb_id}?external_source=imdb_id` |
| Date de collecte | 2026-12-12 (de 19h15 à 20h43) |
| Fichier(s) | `data/raw/tmdb/tmdb_20261212.csv` (18,5 Mo, versionné). Réponses JSON complètes : `data/raw/tmdb/full/movies.jsonl` (627 Mo, local, ignoré par git) |
| Nombre de lignes | 24 700 (une ligne par fiche TMDB) |
| Nombre de colonnes | 31 |
| Films distincts avec `imdb_id` valide | 21 861 (2 839 lignes sans `imdb_id`, soit 11,5 %) |
| Films avec budget **et** recettes | 14 909 lignes avec les deux > 0 ; 12 829 films distincts avec, en plus, un `imdb_id` ; environ 12 170 si l'on écarte les montants < 1 000 $ |
| Conditions d'utilisation / licence | [API Terms of Use](https://www.themoviedb.org/api-terms-of-use) (version du 20/10/2023) : usage **non commercial** gratuit, avec attribution obligatoire : *« This product uses the TMDB API but is not endorsed or certified by TMDB. »* Cache limité à 6 mois. ⚠️ Le §1.C interdit l'usage des données TMDB « in connection with […] training, a machine learning (ML) or artificial intelligence (AI) based Application ». Question posée à l'enseignante pour le livrable 2 |
| Méthode de collecte (script, paramètres, filtres) | `python -m movies.collect.tmdb collect`, puis `build` (code : `src/movies/collect/tmdb.py`). Voir ci-dessous |

## Méthode de collecte

1. **Les 20 films de test** (`data/sample/imdb_ids_test20.txt`), via `/find/{imdb_id}` : tous les 20 ont été trouvés.
2. **Chaque année de 1970 à 2025**, via `/discover/movie` avec :
   - `primary_release_year=<année>` : année de la *première* sortie, dans n'importe quel pays ;
   - `sort_by=revenue.desc` : du plus gros au plus petit en recettes ;
   - `include_adult=false` et `include_video=false` : sans films pour adultes et sans « vidéos » (concerts, compilations, sorties directes en DVD), qui n'ont pas de recettes en salle. Ce sont les valeurs par défaut de TMDB, écrites explicitement dans le code ;
   - `language=en-US` : titres et genres en anglais (`original_title` garde le titre d'origine).
3. **Une requête `/movie/{id}` par film**, avec crédits, mots-clés et dates de sortie (`append_to_response`).
4. **Règle d'arrêt** : on passe à l'année suivante après la première page (20 films) qui contient un film avec `revenue = 0`. Grâce au tri, tous les films suivants ont aussi des recettes à 0.
5. **Débit** : au plus 10 requêtes par seconde (TMDB tolère environ 40/s). Nouvelles tentatives en cas d'erreur 429, 5xx ou réseau. **Bilan : 25 202 requêtes, 76 min, 0 échec.**
6. **Aplatissement** (`build`) : chaque réponse JSON devient une ligne du CSV. On **extrait sans corriger** : les 0, les listes vides et les chaînes vides sont conservés.
   - Les listes (genres, sociétés…) sont des **listes JSON** de noms, par exemple `["Action", "Drama"]`.
   - Les pays et les langues sont en **codes ISO**, par exemple `["US"]`, `["en"]`. Le nom d'une langue est fourni dans cette langue même (`"日本語"`), moins pratique qu'un code.

Résultat : **tous les films connus de TMDB avec des recettes renseignées**, pour chaque année de 1970 à 2025, plus environ 10 films à recettes nulles par année (fin de la dernière page). Au total, 24 130 films ont `revenue > 0` et 570 ont `revenue = 0`.

## Colonnes

| Colonne brute | Type | Description | Colonne canonique (C3) |
| --- | --- | --- | --- |
| `imdb_id` | texte | Identifiant IMDb normalisé (`movies.ids.normalize_imdb_id`) | `imdb_id` |
| `imdb_id_tmdb` | texte | Identifiant IMDb tel que reçu de TMDB (traçabilité) | — |
| `id` | entier | Identifiant TMDB | — |
| `title` | texte | Titre (en anglais) | `title` |
| `original_title` | texte | Titre original | `original_title` |
| `release_date` | texte `AAAA-MM-JJ` | Première sortie, dans n'importe quel pays | `release_date` (→ `year`, `release_month`) |
| `status` | texte | Statut TMDB (toujours `Released` ici) | — |
| `runtime` | entier | Durée en minutes (0 = inconnue) | `runtime_min` |
| `original_language` | texte | Langue originale, ISO 639-1 | `original_language` |
| `origin_country` | liste JSON | Pays d'origine, ISO 3166-1 | — |
| `adult` | booléen | Film pour adultes (toujours `False` ici) | — |
| `budget` | entier | Budget en dollars (0 = inconnu) | `budget_usd` |
| `revenue` | entier | Recettes mondiales en dollars (0 = inconnu) | `revenue_usd` **(fuite)** |
| `genres` | liste JSON | Genres | `genres` |
| `production_companies` | liste JSON | Sociétés de production | `production_companies` |
| `production_countries` | liste JSON | Pays de production, ISO 3166-1 | `countries` |
| `spoken_languages` | liste JSON | Langues parlées, ISO 639-1 | — |
| `keywords` | liste JSON | Mots-clés TMDB | — |
| `belongs_to_collection` | texte | Nom de la saga (vide si le film n'en fait pas partie). Connue avant la sortie | — (à proposer) |
| `directors` | liste JSON | Réalisateurs (`job == "Director"` dans les crédits) | `director` |
| `cast_top5` | liste JSON | 5 premiers acteurs du générique (`order`) | — |
| `cast_count`, `crew_count` | entier | Taille de la distribution et de l'équipe technique | — |
| `release_dates_us` | JSON | Sorties aux États-Unis : date, type (3 = salles), classification (`PG-13`, `R`…) | — (classification à extraire) |
| `vote_average` | réel | Note TMDB 0-10 | `tmdb_vote_average` **(fuite)** |
| `vote_count` | entier | Nombre de votes TMDB | `tmdb_vote_count` **(fuite)** |
| `popularity` | réel | Popularité TMDB, mesurée **au moment de la collecte** | `tmdb_popularity` **(fuite)** |
| `collected_at` | date-heure | Moment où la réponse a été reçue | — (traçabilité) |
| `origin` | texte | `discover` (année) ou `find` (liste de test) | — (traçabilité) |
| `discover_year`, `discover_rank` | entier | Année demandée et rang dans le tri par recettes (vides pour `find`) | — (traçabilité) |

**(fuite)** : connue seulement après la sortie, interdite comme variable explicative au livrable 2 (`LEAKAGE_COLUMNS`).

## Problèmes connus

Chiffres obtenus avec `python -m movies.collect.tmdb_audit`. Rien n'est corrigé dans le brut : ces problèmes sont traités au nettoyage (P3, `03_data_preparation`).

**Montants**
- **0 = inconnu** : 9 221 films ont des recettes mais un budget à 0. La devise n'est pas documentée par TMDB : c'est le dollar par convention, mais il n'y a pas de garantie pour les films non anglophones (33 % des films qui ont les deux montants).
- **Unités mélangées (millions ou dollars)** : 2 099 budgets et 2 661 recettes valent entre 1 et 999 $.
  - Budget saisi en millions : *Oy Vey! My Son Is Gay!* (tt1223082) a un budget de **2** $ pour 6 000 007 $ de recettes, donc un ROI de 3 millions.
  - Recettes saisies en millions : *Monsieur Aznavour* (tt26743414) a un budget de 28 000 000 et des recettes de **16**. **Vérifié** : les vraies recettes sont d'environ 16,1 M$ (Wikipedia, Box Office Mojo).
  - Au total : 21 films avec un budget < 1 000 $ et des recettes ≥ 1 M$, et 40 films dans le cas inverse.
- **Un petit montant n'est pas toujours faux** :
  - *Trojan War* (tt0120376) a réellement rapporté **309 $** pour un budget de 15 M$ (sortie dans une seule salle).
  - *The Blair Witch Project* (tt0185937) a réellement eu un ROI d'environ 4 100 (60 000 $ de budget, 248 M$ de recettes).
- **ROI extrême** : le ROI va de 0 à 100 000 000, avec une médiane de 1,33 et une moyenne de 9 569. 155 films ont un ROI > 100, et 436 un ROI < 0,01.
- **Budgets douteux pour des superproductions** :
  - *Jurassic World Dominion* : 658,8 M$ ;
  - *Deadpool & Wolverine* : 556,8 M$ ;
  - *Star Wars: The Rise of Skywalker* : 489,9 M$.

  Ces montants sont bien au-dessus des chiffres publiés, peut-être parce qu'ils incluent le marketing. Ce sont des conflits à résoudre avec Kaggle et Wikidata. Une erreur évidente : *Rich's Stolen Tractor* a un budget de 999 999 999 $ pour 2 $ de recettes.
- **Ressorties en salle** : les recettes cumulent les ressorties. Exemples : *Star Wars* (1977) à 775 M$, *Titanic* à 2,26 G$, *Avatar* à 2,92 G$. Le ROI des films anciens est donc gonflé.
- **2024-2025 incomplets** : beaucoup de films (1 380 et 1 400), mais 436 et 514 d'entre eux ont des recettes < 1 000 $. La médiane des recettes est de 61 248 $, contre 1 552 897 $ en 2015-2019.

**Dates**
- `release_date` est la **première** sortie mondiale (festival compris), pas forcément la sortie en salle aux États-Unis : *Pulp Fiction* a `1994-09-10`, pour une sortie américaine le 14/10/1994. Voir `release_dates_us`.
- **Dates par défaut** : il y a 539 sorties un 1er janvier (2,2 %, contre environ 0,3 % attendu), et le 1er du mois est 2 fois plus fréquent que les autres jours. C'est sans doute une date saisie quand seule l'année (ou seulement le mois) est connue. Il faudra en tenir compte pour `release_month`.
- 33 `release_date` vides. Aucune incohérence entre l'année de `release_date` et l'année demandée à `/discover`.

**Clé et doublons**
- 2 839 lignes sans `imdb_id` (11,5 %), exclues de la fusion. Ce sont surtout de très petits films : un budget médian de 9 860 $ pour les 406 qui ont des montants ≥ 1 000 $.
- Dans la réponse TMDB, 91 `imdb_id` et 33 `release_date` valent une chaîne vide `""` plutôt que `null`. Les deux deviennent une cellule vide dans le CSV, conformément au contrat C5.
- Aucun `imdb_id` en double, aucun identifiant TMDB en double.

**Autres champs**
- `runtime = 0` pour 1 383 films (durée inconnue, comme les 0 des montants). 2 015 films durent moins de 40 min, et 33 plus de 240 min.
- Listes vides `[]` (« inconnu ») : 689 pour `genres`, 501 pour `directors`, 2 557 pour `production_companies`, 1 903 pour `production_countries`, 5 712 pour `keywords`.
- Le titre du film tt36693713 est littéralement **« None »** : `movies.io.read_csv` le lit comme une valeur manquante, parce que « None » fait partie de `MISSING_TOKENS`. Ce n'est pas le cas des deux films intitulés « Unknown », car le jeton est en minuscules (`unknown`).
- `popularity` et `vote_count` sont des mesures prises **au moment de la collecte**, pas au moment de la sortie.

**Biais de sélection**
- Seuls les films dont les recettes sont renseignées sur TMDB sont collectés. Les échecs sont moins bien documentés, donc la part de succès est probablement surestimée, surtout pour les décennies anciennes. Aperçu de `class` avant nettoyage : 64 % de succès pour les années 1970, 32 % pour les années 2020.
- TMDB est rempli par ses utilisateurs : sa couverture augmente avec le temps (environ 80 films par an dans les années 1970, plus de 1 000 par an en 2023-2025).

## Vérification

```
python -m movies.validate data/raw/tmdb/tmdb_20261212.csv --source tmdb
```

Résultat du 2026-12-13 : `OK : prêt pour le point de contrôle` (24 700 lignes, 31 colonnes, 21 861 films distincts, 2 839 lignes sans identifiant IMDb exploitable).
