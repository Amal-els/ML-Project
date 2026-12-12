# Fiche de source — Wikidata (SPARQL)

**Responsable** : P5 · **Clé dans le fichier brut** : `imdb_id` (déclarée dans `KEY_COLUMNS`)

| Champ | Valeur |
| --- | --- |
| Origine (URL, dataset, endpoint) | Wikidata Query Service, https://query.wikidata.org/sparql |
| Date de collecte | 2026-12-12 |
| Fichier(s) | `data/raw/wikidata/wikidata_20261212.csv` |
| Nombre de lignes | 16 260 (format long : une ligne par montant déclaré) |
| Nombre de colonnes | 10 |
| Films distincts avec `imdb_id` valide | 10 498 |
| Films avec budget | 8 094 |
| Films avec recettes | 6 064 |
| Films avec budget **et** recettes | 3 660 (3 114 avec les deux en USD ; 1 316 avec budget USD et recettes USD explicitement mondiales) |
| Films avec au moins un prix (`awards_wins > 0`) | 1 979 |
| Conditions d'utilisation / licence | CC0 (domaine public), aucune restriction |
| Méthode de collecte | `python -m movies.collect.wikidata` ([src/movies/collect/wikidata.py](../../../src/movies/collect/wikidata.py)) : 3 requêtes SPARQL (budget P2130, recettes P2142, prix P166 / nominations P1411), ~8 s chacune. Aucun filtre sur la date ni sur le montant. |

## Colonnes

| Colonne brute | Type | Description | Colonne canonique (C3) |
| --- | --- | --- | --- |
| `film` | texte | Identifiant de l'élément Wikidata (ex. `Q44578`) | — (traçabilité) |
| `imdb_id` | texte | Identifiant IMDb (propriété P345), format `tt` + 7 chiffres min. | `imdb_id` |
| `measure` | texte | `budget` (P2130) ou `revenue` (P2142) | sert à séparer `budget_usd` / `revenue_usd` |
| `amount` | réel | Montant déclaré, dans la devise de `unit` | `budget_usd` / `revenue_usd` (après choix et conversion) |
| `unit` | texte | Devise (élément Wikidata) : `Q4917` dollar US, `Q4916` euro, `Q25224` livre sterling, `Q8146` yen… | — |
| `place` | texte | Qualificatif « valable dans » (P3005) : `Q13780930` monde, `Q30` États-Unis, `Q408` Australie… ; vide si non précisé | — |
| `date` | date | Qualificatif « date » (P585) du montant, souvent vide | — |
| `rank` | texte | Rang de la déclaration : `NormalRank`, `PreferredRank`, `DeprecatedRank` (valeur obsolète) | — |
| `awards_wins` | entier | Nombre de prix distincts (P166) de l'élément | `awards_wins` |
| `awards_nominations` | entier | Nombre de nominations distinctes (P1411) | `awards_nominations` |

## Problèmes connus

- **Plusieurs lignes par film** (5 762 lignes répètent un `imdb_id` déjà vu, signalées par le validateur) : c'est voulu, le fichier est au format long. Un film a souvent une ligne budget et plusieurs lignes recettes (monde, États-Unis, par pays).
- **Recettes de portée inconnue** : 3 263 lignes de recettes n'ont pas de lieu (`place` vide). On ne sait pas si c'est le monde ou les États-Unis.
- **Devises multiples** : 12 491 lignes en USD sur 16 260. Les autres sont en euro (1 273), en dollar australien (641), en livre sterling (324), etc. On ne convertit pas dans le brut.
- **Valeurs obsolètes** : 164 lignes en `DeprecatedRank`, à écarter au nettoyage.
- **Budgets multiples** : 69 films ont plusieurs budgets (fourchettes, sources différentes).
- **Montants suspects** : 169 lignes ont un montant inférieur à 1 000 (erreurs de saisie probables).
- **Couverture partielle** : seulement 3 660 films ont budget et recettes. Wikidata complète Kaggle et TMDB plutôt que de servir de base.
- 1 `imdb_id` est relié à deux éléments Wikidata différents (doublon d'élément).
- Pas de date de sortie ni de titre dans le fichier : ils viennent d'IMDb à la fusion. Les libellés multipliaient le temps de requête par 6.

## Règle de sélection proposée (pour P2 / P3)

Pour passer à une ligne par film :
- **budget** = ligne en USD, rang non `DeprecatedRank`, `PreferredRank` en priorité ;
- **recettes** = ligne en USD, rang non `DeprecatedRank`, lieu `Q13780930` (monde) en priorité, sinon lieu vide, jamais un seul pays ; `PreferredRank` puis `date` la plus récente en cas d'égalité.

## Points à coordonner

- **P2 (fusion)** : ce fichier a plusieurs lignes par film, alors que la fusion attend une ligne par `imdb_id`. La règle de sélection est juste au-dessus. Proposition : P5 écrit l'étape qui passe à une ligne par film (une quinzaine de lignes de pandas, appelée dans `stage_source` pour `wikidata`). P2 confirme ou la prend en charge.
- **P1 (périmètre)** : faire confirmer par l'équipe la période retenue, **films sortis de 1980 à 2024** (proposition). Elle décide aussi quels films P4 interroge sur OMDb, où les requêtes sont limitées (~1 000 par jour). Raisons :
  - après 2024, les recettes ne sont pas encore définitives ;
  - avant 1980, les ressorties gonflent les recettes et les montants sont peu fiables.

  Le filtre s'applique au nettoyage (P3), pas dans le brut.

## Vérification

```
python -m movies.validate data/raw/wikidata/wikidata_20261212.csv --source wikidata
```
Résultat : OK (16 260 lignes, 10 498 films distincts ; avertissement attendu sur les identifiants répétés).
