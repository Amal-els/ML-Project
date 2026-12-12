# Fiche de source — Datasets Kaggle

**Responsable** : P1 · **Clé dans le fichier brut** : `imdb_id (à vérifier)` (déclarée dans `KEY_COLUMNS`)

| Champ | Valeur |
| --- | --- |
| Origine (URL, dataset, endpoint) | Téléchargement manuel / CLI kaggle |
| Date de collecte | AAAA-MM-JJ |
| Fichier(s) | `data/raw/kaggle/kaggle_AAAAMMJJ.csv` |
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
python -m movies.validate data/raw/kaggle/kaggle_AAAAMMJJ.csv --source kaggle
```
