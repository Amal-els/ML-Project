# Préparation des données

> Rédigé par P3. Figures : `reports/figures/…`, insérées avec `![légende](../figures/…)`.

## À couvrir

- [ ] Audit : manquants, doublons, formats, conflits entre sources
- [ ] Règles de nettoyage choisies et justification
- [ ] Variables créées : année, mois, ROI, « class »
- [ ] Encodage et normalisation
- [ ] Résumé du journal de nettoyage (reports/cleaning_log.csv), avant / après

## Décisions prises (à reprendre dans le texte)

Décisions validées par P3 le 15/12/2026, à partir de l'audit du notebook 03 sur la v0 (25 758 films, 95 colonnes).

### 1. Période étudiée : 1980–2024

- Proposition de P5, retenue par l'équipe.
- Effet : 22 936 films gardés, 2 822 retirés (sortis avant 1980, ou en 2025 et après). L'année vient d'IMDb, complétée par la date de sortie.

### 2. Budget : priorité TMDB > Kaggle > Wikidata, et budget manquant si les sources se contredisent

- Ordre de priorité : TMDB, puis Kaggle, puis Wikidata. Kaggle et TMDB sont les plus cohérents entre eux (6,5 % de désaccords à plus de 10 %).
- Si deux sources diffèrent **de plus d'un facteur 2**, le budget devient **manquant** et le film n'a pas de `class`.
- Raison : TMDB contient des coûts totaux (production + publicité) au lieu du budget de production. Exemples :

  | Film | TMDB | Wikidata | Valeur publique |
  | --- | --- | --- | --- |
  | Jurassic World: Dominion | 659 M$ | 165 M$ | ≈ 165–265 M$ |
  | Deadpool & Wolverine | 557 M$ | 200 M$ | ≈ 200 M$ |
  | Star Wars IX | 490 M$ | 275 M$ | ≈ 275 M$ |

  Un budget gonflé donne un ROI trop faible, donc une `class` fausse.
- Ampleur : 7 277 films ont au moins deux budgets. 191 ont un écart de plus d'un facteur 2 (23 de plus d'un facteur 10, sans doute des erreurs d'unité). Au plus 191 films perdus sur 12 389 films ayant une `class`.

### 2 bis. Recettes : TMDB > Kaggle > Wikidata, sans jamais les recettes US seules

- P2 livre les recettes Wikidata sous trois colonnes. Comparées aux recettes TMDB (mondiales) sur les films communs :

  | Colonne Wikidata | Films communs | Rapport médian Wikidata / TMDB | Utilisée |
  | --- | --- | --- | --- |
  | `revenue_worldwide_usd` | 1 546 | 1,00 | oui (1re) |
  | `revenue_unspecified_usd` | 1 653 | 1,00 (7 % nettement plus bas) | oui (2e) |
  | `revenue_usa_usd` | 1 417 | **0,53** | **non** |

- `revenue_usa_usd` ne compte que les États-Unis : environ la moitié des recettes mondiales. L'utiliser donnerait un ROI trop faible, donc des « échecs » à tort. Même raison pour `us_gross_usd__kaggle_imdb5000`, également exclue.
- Wikidata ne sert qu'en dernier recours, après TMDB et Kaggle.
- Effet : +188 films avec `class` (de 11 035 à 11 223). Tableau : `reports/tables/preparation/11_recettes_wikidata.csv`.

### 3. Seuil de valeurs manquantes : colonne supprimée au-delà de 65 %

- Pourquoi 65 % : les taux de manquants, mesurés sur les films 1980–2024, forment **deux groupes séparés** :
  - les colonnes à **≤ 42,5 %** de manquants (IMDb, TMDB, Kaggle), plus une colonne isolée à 62,2 % (`tagline__kaggle`) ;
  - les colonnes à **≥ 72,9 %** de manquants (Wikidata, Kaggle IMDB 5000, metascore, mpa_rating…).

  Aucune colonne ne se trouve entre 62,2 % et 72,9 %. **Tout seuil dans cet intervalle donne la même sélection**, donc le résultat ne dépend pas du chiffre exact. 65 % est dans cet intervalle, loin du groupe à 72,9 %, donc stable si la fusion change un peu (ajout d'OMDb, nouveaux films). 70 % aurait été trop proche de ce groupe.
- Sur les **colonnes finales** (après fusion des sources), là où le seuil est réellement appliqué, l'écart est encore plus net : aucune colonne entre **40,5 %** (`budget_usd`) et **72,9 %** (`awards_wins`). Tableau : `reports/tables/preparation/10_seuil_colonnes_finales.csv`.
- Justification générale : au-delà de ce seuil, imputer reviendrait à inventer la majorité des valeurs.
- Le seuil s'applique **après la fusion des sources** (section 7 du notebook). Une colonne de source presque vide (ex. `budget_usd__wikidata`, 82 %) sert d'abord à compléter la colonne canonique : elle n'est pas jetée directement.
- Exception : une case vide qui a un sens (`belongs_to_collection` vide = pas de saga) devient une variable oui/non et n'est pas supprimée.
- Ce qu'on perd : prix et Oscars, `is_sequel`, `is_franchise`, metascore, Rotten Tomatoes, colonnes Kaggle IMDB 5000. Ces données restent dans la v0, utilisables par P4 sur le sous-ensemble couvert, à condition de le préciser.
- **Figure** : `reports/figures/preparation/missing_threshold.png`. Elle montre les 90 colonnes de la v0 triées par taux de manquants, avec la ligne du seuil à 65 % et la bande grise de l'écart 62–73 % (en rouge, les colonnes au-dessus du seuil). Produite par le notebook 03, section 2.9.
- Résultat : parmi les colonnes finales, 4 sont supprimées (`metascore` 84,7 %, `rt_score` 80,3 %, `awards_wins` et `awards_nominations` 72,9 %).

### 4. Durée : moins de 40 minutes -> manquante, pas de limite haute

- Sur 1980–2024 : médiane 100 min ; 7 films de moins de 40 min (courts métrages ou erreurs, ex. *Life Ek Settlement* : 2 min) ; 8 films de plus de 300 min.
- Limite basse **40 min** : c'est la définition du long métrage par l'Académie des Oscars (plus de 40 minutes).
- **Pas de limite haute** : les films très longs sont réels (*Shoah* 566 min, *Satantango* 439 min, *The Best of Youth* 374 min). Les effacer supprimerait de vraies valeurs.
- Effet : 10 durées mises en manquant (dont 7 sur la période). Tableaux : `12_durees_tranches.csv`, `12_durees_extremes.csv`.
- Correction d'un bug au passage : P2 livre la durée déjà fusionnée (`runtime_min` sans suffixe de source), et la règle ne s'appliquait pas. La v1 du premier push contenait encore des durées de 2 min.

### 5. Films datés du 1er janvier : mois inconnu, année gardée

- 1 242 films datés du 1er janvier (5,4 %), alors qu'on en attendrait environ 62 si les dates étaient réparties au hasard (1 jour sur 365). C'est 20 fois trop.
- Cause, selon la source de la date :

  | Source de la date | Part au 1er janvier |
  | --- | --- |
  | TMDB | 0,9 % |
  | Kaggle | 6,2 % |
  | **Wikidata** | **62,0 %** |

  Quand Wikidata ne connaît que l'année, il écrit « année-01-01 » (ex. 367 films de 2016). Le jour et le mois sont donc inventés.
- Conséquence sans correction : janvier paraîtrait un des plus gros mois de sortie (2 662 films au lieu de 1 426). Un graphique des sorties par mois serait faux.
- Règle : date au 1er janvier -> `release_month` **inconnu**, `year` gardée (elle est juste). On perd au plus une soixantaine de vrais 1er janvier, contre plus de 1 100 dates inventées corrigées.
- Effet : mois connu pour 21 548 films sur 22 936. Tableaux : `13_1er_janvier_par_source.csv`, `13_sorties_par_mois.csv`.

## Résultat de la v1 (exécution du 15/12/2026)

| | v0 (fusion P2) | v1 propre |
| --- | --- | --- |
| Films | 25 758 | 22 936 |
| Colonnes | 95 | 51 (dont 21 indicatrices de genre) |
| Films avec `class` | — | 11 223 (1 = 4 570, 0 = 6 653, soit 40,7 % de succès) |

- Budget renseigné : 59,5 % des films. Source retenue : TMDB 10 914, Kaggle 1 707, Wikidata 1 015.
- Recettes renseignées : 85,0 % des films. Source retenue : TMDB 18 830, Wikidata 623, Kaggle 34.
- Budgets mis en manquant (sources contradictoires) : 191 films.
- Nouvelle variable `in_collection` (saga oui/non).

## Où trouver les traces

| Quoi | Fichier |
| --- | --- |
| Journal de chaque opération (raison, valeurs modifiées) | `reports/cleaning_log.csv` |
| Tableaux de l'audit (couverture, manquants, formats, conflits, montants, budgets contradictoires, seuil) | `reports/tables/preparation/01_…csv` à `10_…csv` |
| Figures | `reports/figures/preparation/` |
| Code exécutable | `notebooks/03_data_preparation.ipynb`, `src/movies/cleaning.py` |

## Texte

_À rédiger._
