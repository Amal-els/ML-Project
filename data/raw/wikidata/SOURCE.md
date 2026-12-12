# Fiche de source — Wikidata (SPARQL)

**Responsable** : P5 · **Clé dans le fichier brut** : `imdb_id` (déclarée dans `KEY_COLUMNS`)

| Champ | Valeur |
| --- | --- |
| Origine (URL, dataset, endpoint) | https://query.wikidata.org/sparql |
| Date de collecte | AAAA-MM-JJ |
| Fichier(s) | `data/raw/wikidata/wikidata_AAAAMMJJ.csv` |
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
python -m movies.validate data/raw/wikidata/wikidata_AAAAMMJJ.csv --source wikidata
```
