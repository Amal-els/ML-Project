# Contrats communs — Livrable 1

Ce fichier fixe les règles que **tout le monde** respecte pour que les cinq sources se fusionnent.
La version exécutable de ces règles est dans [src/movies/schema.py](src/movies/schema.py),
[src/movies/ids.py](src/movies/ids.py) et [src/movies/target.py](src/movies/target.py).
Si on change une règle, on change **le code et ce fichier ensemble**, et on prévient l'équipe.

> Statut : proposé par P1 le samedi 12 décembre 2026 ; variable cible (C4) confirmée le 14 décembre. Mis à jour le 17 décembre pour décrire ce que le code fait réellement (sources « hype », dataset fusionné, colonnes du dataset propre).

---

## C1. Clé commune : l'identifiant IMDb

| Règle | Valeur |
| --- | --- |
| Nom de colonne | `imdb_id` |
| Format | `tt` suivi d'au moins 7 chiffres, zéros conservés : `tt0111161`, `tt10872600` |
| Type | texte (jamais un entier : on perdrait les zéros) |
| Fonction de normalisation | `movies.ids.normalize_imdb_id()` |

- **Sources collectées par API** (TMDB, OMDb, Wikidata) : le collecteur écrit lui-même une colonne `imdb_id` au bon format.
- **Fichiers téléchargés** (Kaggle, IMDb) : on ne touche pas au fichier. Le nom de leur colonne clé est déclaré dans `KEY_COLUMNS` de `schema.py` (ex. `tconst` pour IMDb) et la normalisation se fait au moment de la fusion.
- Une ligne sans identifiant IMDb exploitable est gardée dans le brut mais **exclue de la fusion** (P2 compte combien).

## C2. Données brutes

1. On ne nettoie rien dans `data/raw/` : le fichier reste tel que reçu.
2. Nom du fichier : `data/raw/<source>/<source>_<AAAAMMJJ>.<ext>` (date de collecte). Ex. `data/raw/tmdb/tmdb_20261213.csv`.
3. Chaque source a sa **fiche de source** : `data/raw/<source>/SOURCE.md` (modèle fourni).
4. `<source>` ∈ `kaggle`, `imdb`, `tmdb`, `omdb`, `wikidata`.
4 bis. Second fichier d'une même source : suffixe après la date, `data/raw/<source>/<source>_<AAAAMMJJ>_<suffixe>.<ext>` (ex. `kaggle_20261214_imdb5000.csv`). Sa colonne clé est déclarée dans `EXTRA_KEY_COLUMNS` (`schema.py`) ; on le lit avec `io.extra_raw(source, suffixe)` et on le vérifie avec `--key <colonne>`.
4 ter. **Sources « hype »** (`wikipedia`, `youtube`, `google_trends`, P2) : collectées après la fusion, à partir de la liste des films de la v0. Elles ne font pas partie de `schema.SOURCES`, donc ni `movies.validate` ni la fusion ne les lisent. Pendant une collecte partagée, chaque part écrit `data/raw/<source>/<source>_shard<K>of5_progress.csv` (exception à la règle 2) ; `python -m movies.collect.combine <source>` regroupe ensuite les parts en `<source>_<AAAAMMJJ>.csv`. Chacune a sa fiche `SOURCE.md`.
5. Avant le point de contrôle (dimanche 13 décembre, 22h), chacun vérifie son fichier :
   `python -m movies.validate data/raw/<source>/<fichier> --source <source>`

**Exception IMDb (taille)** : les dumps complets (`title.basics.tsv.gz`, …) dépassent la limite GitHub. Ils restent dans `data/raw/imdb/full/` (ignoré par git, retéléchargeable par le script). On versionne un extrait **filtré sur les films** (`titleType == "movie"`), sans autre modification : `data/raw/imdb/imdb_<AAAAMMJJ>.csv`.

## C3. Schéma des colonnes (noms canoniques)

Règles de nommage : anglais, `snake_case`, unité dans le nom si utile (`_usd`, `_min`).

| Colonne | Type | Description | Connue avant la sortie ? |
| --- | --- | --- | --- |
| `imdb_id` | str | Clé commune (C1) | oui |
| `title` | str | Titre principal | oui |
| `original_title` | str | Titre original | oui |
| `year` | int | Année de sortie | oui |
| `release_date` | date ISO `AAAA-MM-JJ` | Date de sortie | oui |
| `release_month` | int 1–12 | Mois de sortie (créé par P3) | oui |
| `runtime_min` | float | Durée en minutes | oui |
| `genres` | str multi-valeurs | Genres, séparés par `\|` | oui |
| `original_language` | str | Code ISO 639-1 (`en`, `fr`) | oui |
| `countries` | str multi-valeurs | Pays de production, `\|` | oui |
| `production_companies` | str multi-valeurs | Sociétés, `\|` | oui |
| `director` | str multi-valeurs | Réalisateur(s), `\|` | oui |
| `content_rating` | str | Classification d'âge américaine (OMDb) ; dans le dataset propre, 5 groupes : `G`, `PG`, `PG-13`, `R`, `NC-17` | oui |
| `main_actors` | str multi-valeurs | Trois acteurs principaux, `\|` | oui |
| `budget_usd` | float | Budget en dollars US (non corrigé de l'inflation) | oui |
| `revenue_usd` | float | Recettes mondiales en dollars US | **non** |
| `us_gross_usd` | float | Recettes aux États-Unis seulement ; **ne sert pas** à calculer `class` | **non** |
| `roi` | float | `revenue_usd / budget_usd` (créé par P3) | **non** |
| `class` | int 0/1 | Variable cible (C4) | **non** |
| `imdb_rating` | float 0–10 | Note IMDb | **non** |
| `imdb_votes` | int | Nombre de votes IMDb | **non** |
| `tmdb_vote_average` | float 0–10 | Note TMDB | **non** |
| `tmdb_vote_count` | int | Votes TMDB | **non** |
| `tmdb_popularity` | float | Popularité TMDB | **non** |
| `metascore` | float 0–100 | Metacritic (OMDb) | **non** |
| `rt_score` | float 0–100 | Rotten Tomatoes (OMDb) | **non** |
| `awards_wins` | int | Nombre de prix | **non** |
| `awards_nominations` | int | Nombre de nominations | **non** |

La colonne « Connue avant la sortie ? » prépare le livrable 2 : les colonnes à **non** ne pourront pas servir de variables explicatives pour prédire `class` (fuite de données). La liste est dans `LEAKAGE_COLUMNS`.

Un membre peut ajouter une colonne : il l'ajoute à `CANONICAL_COLUMNS` dans `schema.py` et au dictionnaire des variables.

**Le nettoyage (P3) lit ce schéma** : chaque colonne canonique présente dans la v0 est combinée entre sources et gardée dans le dataset propre si elle a moins de 65 % de vides. Ajouter une colonne ici change donc le dataset propre au prochain lancement du notebook 03. Exception : les colonnes de `NOT_IN_CLEAN` (notebook 03, section 0) ne sont pas reprises dans le dataset propre : `us_gross_usd` (recettes des États-Unis seulement) et `main_actors` (prévue pour le livrable 2).

**Colonnes ajoutées par P3 dans le dataset propre**, hors de ce tableau : `in_collection`, `runtime_imputed`, `original_language_grouped`, `budget_usd_source`, `revenue_usd_source` et 21 indicatrices `genre_*`. Les indicateurs `in_*`, `n_sources`, `*_source` et `in_collection` ne sont pas dans `LEAKAGE_COLUMNS`, mais ils dépendent de la notoriété du film : à ne pas utiliser tels quels au livrable 2. Détail et chiffres : [docs/data_dictionary.md](docs/data_dictionary.md).

## C4. Variable cible `class` — confirmée par P1 le 14 décembre 2026

```
roi   = revenue_usd / budget_usd
class = 1 (succès)  si roi >= 2.0
class = 0 (échec)   si roi <  2.0
class = vide        si budget ou recettes manquants, ou budget <= 0
```

- Implémentée une seule fois : `movies.target.compute_class()`. Personne ne la recode dans son notebook.
- Le seuil est la constante `SUCCESS_ROI_THRESHOLD` dans `schema.py`.
- Justification (seuil 2 : coûts de marketing et part des salles ; 51 % de succès sur Kaggle, ≈ 43 % sur le fusionné v0 ; même classe dans Kaggle et TMDB pour 97 % des films communs) : `notebooks/01_business_understanding.ipynb` et `reports/rapport/00_introduction.md`.
- Les films sans `class` restent utiles pour l'analyse descriptive, pas pour le livrable 2.

## C5. Valeurs manquantes et formats

| Cas | Règle |
| --- | --- |
| Valeur manquante | cellule vide dans le CSV (`NaN` dans pandas). Jamais `0`, `"N/A"`, `"-"`, `"unknown"` |
| Budget ou recettes à `0` | considéré comme **manquant** (TMDB met souvent 0 quand il ne sait pas) |
| Valeurs multiples | séparées par `\|`, sans espaces autour : `Action\|Drama` |
| Dates | ISO `AAAA-MM-JJ` |
| Argent | dollars US, nombre brut sans symbole ni séparateur (`150000000`) |
| Fichiers CSV | UTF-8, séparateur `,`, une ligne d'en-tête |

## C5 bis. Dataset fusionné v0 (P2)

- Une ligne par `imdb_id`. Films gardés : présents dans IMDb (type `movie`) **et** ayant au moins un montant (budget ou recettes) dans une source, soit 25 758 films ([docs/merge_trace.md](docs/merge_trace.md), section 3).
- Colonnes : `imdb_id`, puis chaque colonne **suffixée par sa source** : `budget_usd__tmdb`, `budget_usd__kaggle`, `budget_usd__wikidata`… Le second fichier Kaggle a le suffixe `__kaggle_imdb5000`.
- Exceptions : `runtime_min` et `release_date` sont déjà combinées par P2 (sans suffixe, ordre de priorité dans `merge.py`).
- Indicateurs de présence : `in_tmdb`, `in_wikidata`, `in_kaggle`, `in_kaggle_imdb5000`, `in_omdb` (bool) et `n_sources` (int, IMDb compris). Il n'y a pas de `in_imdb` : tous les films y sont.
- P2 ne résout **pas** les autres conflits entre sources : c'est le travail de P3.

## C6. Fichiers échangés entre membres

| Fichier | Produit par | Pour | Échéance |
| --- | --- | --- | --- |
| `data/raw/<source>/<source>_<date>.<ext>` + `SOURCE.md` | chaque membre | P2 | dim 13 déc., 22h |
| `data/interim/movies_merged_v0.csv` | P2 | P3, P4, P5 | lun 14 déc., matin |
| `docs/data_dictionary.md` | P2 | tous | lun 14 déc. |
| `data/processed/movies_clean_v1.csv` | P3 | P4, P5 | lun 14 déc. |
| `data/processed/movies_clean.csv` (final) | P3 | P4, P5 | mar 15 déc. |
| `reports/cleaning_log.csv` | P3 | rapport | mar 15 déc. |
| `reports/tables/preparation/*.csv` | P3 | rapport | mar 15 déc. |
| `reports/figures/business/*.png` | P1 | rapport | mer 16 déc. |
| `reports/figures/preparation/*.png` | P3 | rapport | mer 16 déc. |
| `reports/figures/analysis/*.png` | P4 | rapport | mer 16 déc. |
| `reports/figures/clustering/*.png` | P5 | rapport | mer 16 déc. |
| `reports/rapport/<NN>_<section>.md` | chacun | P1 | mer 16 déc. |
| `data/raw/{wikipedia,youtube,google_trends}/` + `SOURCE.md` | P2 (collecte partagée) | livrable 2 | en cours |

Chargement : utiliser `movies.io` (`load_merged()`, `load_clean()`, `load_dataset()`) et enregistrement (`save_figure()`, `save_table()`) plutôt que des chemins écrits à la main.

## C7. Code et git

- Un notebook par bloc de travail, dans `notebooks/`, numéroté (`01_` … `05_`). Chacun ne modifie **que** son notebook.
- Le code réutilisable va dans `src/movies/`, avec un test dans `tests/` quand c'est une règle commune.
- Une branche par membre (`p1-metier`, `p2-data`, …), fusion dans `main` par pull request.
- Les clés d'API vont dans `.env` (jamais commité), sur le modèle de `.env.example`.
- Avant de pousser : `pytest` passe, et le notebook tourne de haut en bas (« Restart & Run All »).
