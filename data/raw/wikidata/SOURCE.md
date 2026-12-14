# Fiche de source — Wikidata (SPARQL)

**Responsable** : P5 · **Clé dans le fichier brut** : `imdb_id` (déclarée dans `KEY_COLUMNS`)

| Champ | Valeur |
| --- | --- |
| Origine (URL, dataset, endpoint) | Wikidata Query Service, https://query.wikidata.org/sparql |
| Date de collecte | 2026-12-13 |
| Fichier(s) | `data/raw/wikidata/wikidata_20261213.csv` (remplace la collecte du 12/12, qui n'avait que les montants et les prix) |
| Nombre de lignes | 16 261 (format long : une ligne par montant déclaré) |
| Nombre de colonnes | 26 |
| Films distincts avec `imdb_id` valide | 10 498 (10 486 éléments Wikidata) |
| Films avec budget | 8 094 |
| Films avec recettes | 6 065 |
| Films avec budget **et** recettes | 3 661 (3 115 avec les deux en USD ; 1 316 avec budget USD et recettes USD explicitement mondiales) |
| Films sortis de 1980 à 2024 (d'après `release_date_min`) | 8 520 (1 567 avant 1980, 337 après 2024) |
| Conditions d'utilisation / licence | CC0 (domaine public), aucune restriction, aucune clé d'API |
| Méthode de collecte | `python -m movies.collect.wikidata` ([src/movies/collect/wikidata.py](../../../src/movies/collect/wikidata.py)) : 11 requêtes SPARQL (1 à 11 s chacune, pause de 8 s entre deux) + 10 requêtes de libellés. Périmètre : films avec identifiant IMDb et budget ou recettes. Aucun filtre sur la date ni sur le montant. |

## Colonnes

Les 8 premières colonnes décrivent un **montant** (une ligne chacun). Les suivantes décrivent le **film** : elles sont répétées sur toutes les lignes du même film.

| Colonne brute | Propriété | Type | Description | Films renseignés | Connue avant la sortie ? | Colonne canonique (C3) |
| --- | --- | --- | --- | --- | --- | --- |
| `film` | — | texte | Identifiant de l'élément Wikidata (ex. `Q44578`) | 10 486 | — | — (traçabilité) |
| `imdb_id` | P345 | texte | Identifiant IMDb, format `tt` + 7 chiffres min. | 10 498 | — | `imdb_id` |
| `measure` | — | texte | `budget` (P2130) ou `revenue` (P2142) : dit ce que mesure `amount` | — | — | sépare `budget_usd` / `revenue_usd` |
| `amount` | P2130 / P2142 | réel | Montant déclaré, dans la devise de `unit` | — | budget : oui ; recettes : non | `budget_usd` / `revenue_usd` (après choix et conversion) |
| `unit` | — | texte | Devise (code Q, voir tables) | — | — | — |
| `place` | P3005 | texte | Lieu de validité du montant (code Q) ; vide si non précisé | — | — | — |
| `date` | P585 | date | Date du montant, souvent vide | — | — | — |
| `rank` | — | texte | Rang de la déclaration (voir tables) | — | — | — |
| `awards_wins` | P166 | entier | Nombre de prix distincts | 10 483 | non | `awards_wins` |
| `awards_nominations` | P1411 | entier | Nombre de nominations distinctes | 10 483 | non | `awards_nominations` |
| `oscar_wins` | P166 ⊂ Q19020 | entier | Oscars gagnés (catégories distinctes) | 10 483 (493 avec au moins un) | non | à ajouter au schéma |
| `oscar_nominations` | P1411 ⊂ Q19020 | entier | Nominations aux Oscars | 10 483 (1 256 avec au moins une) | non | à ajouter au schéma |
| `distributors` | P750 | codes Q « A\|B » | Distributeurs | 7 363 | oui | à ajouter au schéma |
| `distributors_label` | — | texte « A\|B » | Noms des distributeurs | 7 363 | oui | — |
| `based_on` | P144 | codes Q « A\|B » | Œuvre(s) adaptée(s) (roman, BD, film…) | 2 482 | oui | à ajouter (`is_adaptation`) |
| `based_on_label` | — | texte | Titres des œuvres adaptées | 2 482 | oui | — |
| `series` | P179 | codes Q « A\|B » | Série / franchise dont le film fait partie | 1 265 | oui | à ajouter (`is_franchise`) |
| `series_label` | — | texte | Noms des séries | 1 265 | oui | — |
| `follows` | P155 | code Q | Film qui précède celui-ci (suite) | 937 | oui | à ajouter (`is_sequel`) |
| `mpa_rating` | P1657 | code Q | Classification MPA (États-Unis) | 3 577 | oui | à ajouter au schéma |
| `mpa_rating_label` | — | texte | `G`, `PG`, `PG-13`, `R`, `NC-17`… | 3 577 | oui | — |
| `rt_scores` | P444 + P447 = Q105584 | texte « A\|B » | Notes Rotten Tomatoes telles que saisies (`93%`, `8.1/10`) | 5 947 | non | `rt_score` (après lecture) |
| `metacritic_scores` | P444 + P447 = Q150248 | texte | Notes Metacritic (`74/100`) | 4 223 | non | `metacritic` (après lecture) |
| `sitelinks` | — | entier | Nombre d'articles Wikipedia (toutes langues) sur le film | 10 483 | non | à ajouter au schéma |
| `release_date_min` | P577 | date | Première date de sortie connue (avant-première, festival ou sortie en salle) | 10 425 | oui | `release_date` (à confronter aux autres sources) |
| `release_dates_count` | P577 | entier | Nombre de dates de sortie différentes (une par pays ou événement) | 10 425 | oui | — |

## Lire le fichier

Le fichier est trié : toutes les lignes `budget` d'abord (lignes 2 à 8 179), puis les lignes `revenue`. Les colonnes `place` et `date` ne sont remplies que sur certaines lignes de recettes : 4 819 lignes sur 16 261 pour `place` (aucune ligne de budget), 809 pour `date`.

Exemple : `Q1077160, tt0082432, revenue, 11740000, Q259502, Q408, 1981-01-01, NormalRank` se lit « ce film a rapporté 11 740 000 dollars australiens en Australie, chiffre daté de 1981 ».

Les valeurs de `unit`, `place` et des colonnes de codes sont des identifiants d'éléments Wikidata. N'importe lequel se consulte sur `https://www.wikidata.org/wiki/<identifiant>`. Le brut garde les codes (contrat C2) ; les colonnes `_label` donnent les noms.

### Devises (`unit`)

| Code | Devise | Lignes |
| --- | --- | --- |
| `Q4917` | dollar US | 12 492 |
| `Q4916` | euro | 1 273 |
| `Q259502` | dollar australien | 641 |
| `Q25224` | livre sterling | 324 |
| `Q41044` | rouble russe | 274 |
| `Q8146` | yen japonais | 158 |
| `Q1104069` | dollar canadien | 123 |

Les autres devises représentent moins de 100 lignes chacune.

### Lieux (`place`, recettes uniquement)

| Code | Lieu | Lignes |
| --- | --- | --- |
| *(vide)* | non précisé | 3 264 |
| `Q13780930` | monde entier | 1 870 |
| `Q30` | États-Unis | 1 714 |
| `Q408` | Australie | 581 |
| `Q17` | Japon | 139 |
| `Q145` | Royaume-Uni | 74 |

### Rangs (`rank`)

| Valeur | Sens | Lignes |
| --- | --- | --- |
| `NormalRank` | valeur ordinaire (rang par défaut : un contributeur ne le change que s'il y a plusieurs valeurs) | 16 054 |
| `PreferredRank` | valeur jugée la meilleure quand il y en a plusieurs | 43 |
| `DeprecatedRank` | valeur obsolète ou fausse, à écarter | 164 |

**Pour le projet** : on garde `unit = Q4917` (USD) et, pour les recettes, `place = Q13780930` (monde) ou un lieu vide.

## Problèmes connus

**Montants**
- **Plusieurs lignes par film** (5 763 lignes répètent un `imdb_id` déjà vu, signalées par le validateur) : c'est voulu, le fichier est au format long. Un film a souvent une ligne budget et plusieurs lignes recettes (monde, États-Unis, par pays).
- **Recettes de portée inconnue** : 3 264 lignes de recettes n'ont pas de lieu. On ne sait pas si c'est le monde ou les États-Unis.
- **Devises multiples** : 12 492 lignes en USD sur 16 261. On ne convertit pas dans le brut.
- **Valeurs obsolètes** : 164 lignes en `DeprecatedRank`, à écarter au nettoyage.
- **Budgets multiples** : 69 films ont plusieurs budgets (fourchettes, sources différentes).
- **Montants suspects** : 169 lignes ont un montant inférieur à 1 000 (erreurs de saisie probables).
- **Couverture partielle** : seulement 3 661 films ont budget et recettes. Wikidata complète Kaggle et TMDB plutôt que de servir de base.
- **Doublons d'identifiant** : 13 éléments Wikidata ont deux identifiants IMDb ; leurs montants apparaissent une fois par identifiant. 1 ligne est un doublon exact présent dans Wikidata.

**Caractéristiques des films**
- **Vide ne veut pas dire « non »** : un film sans `based_on` peut être une adaptation que personne n'a saisie. `is_adaptation = 0` signifie « non signalé comme adaptation ». Même chose pour `series`, `follows` et les Oscars.
- **Distributeurs mélangés** : P750 regroupe distributeurs en salle, plateformes et distributeurs locaux. Netflix apparaît sur 4 025 films, et 4 420 films ont au moins une plateforme (Netflix, Disney+, Hulu, iTunes…). Pour une variable « grand studio », ne garder que les distributeurs en salle (Warner Bros., Universal, Paramount, Disney, 20th Century, Columbia, Lionsgate…).
- **Séries détournées** : P179 contient aussi des listes (« BBC's 100 Greatest Films of the 21st Century »…), environ 123 films concernés. Filtrer ces libellés avant d'en tirer `is_franchise`.
- **`follows` suit l'ordre de l'histoire**, pas toujours l'ordre de sortie (ex. Star Wars 1977 « suit » Rogue One, sorti en 2016).
- **Oscars sous-comptés** : sur les 20 films de test, Titanic a 8 Oscars dans Wikidata (11 en réalité), Le Retour du roi 9 (11). Les nombres sont des minimums.
- **Notes RT de deux natures** : `rt_scores` mélange le Tomatometer (`93%`) et la note moyenne (`8.1/10`, parfois `9.3` sans « /10 »). À séparer à la lecture : `%` = Tomatometer.
- **`release_date_min` = la toute première projection** (avant-première ou festival), qui peut précéder la sortie en salle de plusieurs mois.
- **Classifications anciennes ou multiples** : `GP` et `M` (années 1970), ou deux valeurs (`PG-13|R`) pour les versions longues.
- 45 films ont un distributeur sans nom anglais : son code Q reste dans `distributors_label`.
- Pas de titre dans le fichier : il vient d'IMDb à la fusion.

## Une ligne par film : `to_film_table()`

Implémenté dans [src/movies/collect/wikidata.py](../../../src/movies/collect/wikidata.py), testé dans `tests/test_wikidata_films.py`.
`python -m movies.collect.wikidata --films` écrit `data/interim/wikidata_films.csv` : **10 498 films, 20 colonnes, 2 734 avec budget et recettes en USD**.

| Colonne | Règle |
| --- | --- |
| `budget_usd` | Lignes en USD, non `DeprecatedRank`. Valeurs `PreferredRank` s'il y en a ; s'il en reste plusieurs (fourchette), médiane |
| `revenue_usd`, `revenue_scope` | Lignes en USD, non `DeprecatedRank`, lieu monde ou non précisé (jamais un seul pays). Ordre : monde, rang préféré, date la plus récente, montant le plus grand. `revenue_scope` = `worldwide` (1 791) ou `unspecified` (2 354) |
| `release_date` | `release_date_min` coupée à `AAAA-MM-JJ` |
| `awards_*`, `oscar_*`, `sitelinks` | Copiés tels quels |
| `distributors` | Noms des distributeurs (`A\|B`) |
| `major_studio` | 1 si un des cinq grands studios ou une de leurs filiales en salle (Warner Bros., New Line, Universal, Focus, Paramount, Disney, Buena Vista, 20th Century, Columbia, TriStar, Sony Pictures sauf Television) ; 0 sinon ; **vide si aucun distributeur connu** (3 133 films) |
| `is_adaptation`, `is_sequel` | 1 si `based_on` / `follows` est renseigné, 0 sinon (0 = « non signalé ») |
| `is_franchise` | 1 si au moins une série qui n'est ni une liste (« list of… », « Greatest Films ») ni un catalogue de studio (« … feature films », « … productions ») |
| `mpa_rating` | Anciennes classifications ramenées à l'actuelle (`GP`, `M`, `M/PG` → `PG` ; `X` → `NC-17`) ; si plusieurs, la moins restrictive (en général la version sortie en salle) |
| `rt_score` / `rt_average` | Tomatometer 0-100 (`93%`) / note moyenne 0-10 (`8.1/10`, ou un nombre seul ≤ 10) ; médiane si plusieurs |
| `metascore` | Note ramenée sur 100 (`74/100`, `7,3/10` → 73) ; `tbd` → vide |

**Laissé au nettoyage (P3)**, parce qu'il faut les autres sources pour décider : les montants absurdes (budget minimum 1 $, maximum 2,2 × 10¹¹ $), la conversion des autres devises, le filtre 1980–2024.

## Points à coordonner

- **P2 (fusion)** : le passage à une ligne par film est fait (`to_film_table`, section ci-dessus). Dans `stage_source`, pour `wikidata` : appeler `to_film_table(raw)` d'abord ; les colonnes portent déjà les noms canoniques, donc `COLUMN_MAPS["wikidata"]` est l'identité sur ces colonnes.
- **P2 (fusion)** : 18 colonnes de caractéristiques ont été ajoutées le 13/12 (distributeur, adaptation, série, suite, classification MPA, notes critiques, Oscars, articles Wikipedia, date de sortie). Celles marquées « à ajouter au schéma » n'ont pas encore de nom canonique dans `schema.py` : à décider avec P1.
- **P1 (périmètre)** : faire confirmer par l'équipe la période retenue, **films sortis de 1980 à 2024** (proposition). Elle décide aussi quels films P4 interroge sur OMDb, où les requêtes sont limitées (~1 000 par jour). Raisons :
  - après 2024, les recettes ne sont pas encore définitives ;
  - avant 1980, les ressorties gonflent les recettes et les montants sont peu fiables.

  Le filtre s'applique au nettoyage (P3), pas dans le brut.
- **P4 (OMDb)** : Wikidata fournit déjà des notes Rotten Tomatoes pour 5 947 films et Metacritic pour 4 223. OMDb peut se concentrer sur les films qui n'en ont pas.

## Vérification

```
python -m movies.validate data/raw/wikidata/wikidata_20261213.csv --source wikidata
```
Résultat : OK (16 261 lignes, 10 498 films distincts ; avertissement attendu sur les identifiants répétés).
