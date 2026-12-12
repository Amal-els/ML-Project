# Fiche de source — Fichiers bruts IMDb

**Responsable** : P2 · **Clé dans le fichier brut** : `tconst` (déclarée dans `KEY_COLUMNS`)

| Champ | Valeur |
| --- | --- |
| Origine (URL, dataset, endpoint) | https://datasets.imdbws.com/ |
| Date de collecte | AAAA-MM-JJ |
| Fichier(s) | `data/raw/imdb/imdb_AAAAMMJJ.csv` |
| Nombre de lignes | |
| Nombre de colonnes | |
| Films distincts avec `imdb_id` valide | |
| Films avec budget **et** recettes | |
| Conditions d'utilisation / licence | |
| Méthode de collecte (script, paramètres, filtres) | |

## Colonnes

| Colonne brute | Type | Description | Colonne canonique (C3) |
| --- | --- | --- | --- |
| | | | |

## Problèmes connus

-

## Vérification

```
python -m movies.validate data/raw/imdb/imdb_AAAAMMJJ.csv --source imdb
```
