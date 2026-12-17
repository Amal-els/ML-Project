# 4. Préparation des données

> Responsable : P3. Notebook : `notebooks/03_data_preparation.ipynb`. Code commun : `src/movies/cleaning.py`, `src/movies/target.py`. Détail de chaque décision (chiffres, alternatives étudiées, cas vérifiés à la main) : `docs/journal_preparation.md`.

La préparation transforme la v0 (25 758 films × 127 colonnes, chapitre 2) en un **dataset préparé** qui a une ligne par film et une valeur par variable : `data/processed/movies_clean.csv`, **22 922 films × 58 colonnes**, dont **10 810 films avec une `class`** (41,7 % de succès).

Ce chapitre présente la démarche (section 1) et l'audit de départ (2). Il décrit ensuite le choix des films (3), puis le traitement des formats (4), des montants et de la cible (5) et des valeurs manquantes (6). Il termine par les variables créées (7), le contrôle final (8) et les limites (9).

## 1. Démarche

**Une préparation reproductible et tracée.** Toute la préparation est faite par un seul notebook, exécuté dans l'ordre du début à la fin. Chaque opération est enregistrée dans un journal (`reports/cleaning_log.csv`, 71 étapes) avec sa raison, les colonnes touchées et le nombre de valeurs modifiées. Les analyses qui justifient les choix sont sauvegardées dans 31 tableaux (`reports/tables/preparation/`). Les fonctions réutilisables (choix entre les sources, formats, encodage, calcul de `class`) font partie du code commun de l'équipe et sont couvertes par des tests.

**Quatre principes.**

1. **Une valeur fausse devient inconnue, mais le film est gardé.** Un budget aberrant devient vide ; le film garde son genre, sa durée et ses notes, utiles à l'analyse descriptive et au clustering. Supprimer ces films retirerait surtout de petits films et fausserait la description du cinéma. Seules quatre règles de **périmètre** retirent des films (section 3).
2. **Chaque source est corrigée avant le choix entre les sources.** Un montant aberrant de TMDB est retiré avant la combinaison : si Kaggle ou Wikidata donne une valeur plausible pour le même film, c'est elle qui est retenue.
3. **Chaque seuil est justifié par les données** et vérifié sur des films connus, dont les vrais chiffres sont publics.
4. **Aucune information connue après la sortie ne sert à remplir une variable** qui pourra servir à prédire `class` au livrable 2.

Les décisions portent les mêmes numéros que dans le notebook et le journal : décisions 1 à 11, règles A à G. Elles s'enchaînent dans cet ordre :

```
v0 : 25 758 films × 127 colonnes
 │  1. formats : listes « A|B », pays en codes ISO, dates, prix OMDb découpés en nombres
 │  2. manquants déguisés : 0 → vide, « Not Rated » → vide, note TMDB de 0 → vide
 │  3. montants aberrants, source par source : moins de 1 000 $, budget sous 10 000 $ (règle A)
 │  4. choix entre les sources : budgets contradictoires, vote sur les recettes (règle D), priorités
 │  5. contrôles des montants retenus : règles B, C et E
 │  6. périmètre : période, films pour adultes, films de moins de 40 minutes
 │  7. seuil de valeurs manquantes, imputation de la durée, variables créées, encodage
 ▼  8. contrôle final (le notebook relit le fichier écrit)
dataset préparé : 22 922 films × 58 colonnes, 10 810 films avec class
```

## 2. Audit de la v0

Avant toute correction, le notebook mesure l'état de la v0 (section 2 du notebook, tableaux 01 à 09). Le tableau 4.1 résume les problèmes trouvés et renvoie au traitement choisi.

| Problème | Ampleur dans la v0 | Traitement |
| --- | --- | --- |
| Valeurs manquantes déguisées | `0` signifie « inconnu » dans TMDB et Kaggle (8 651 budgets TMDB, 6 675 budgets et 7 755 recettes Kaggle) ; « Not Rated » dans OMDb (3 601 films) | remises à vide (section 4) |
| Formats différents | listes séparées par des virgules, par `\|`, en JSON ou en syntaxe Python ; pays en codes ou en noms | une seule écriture par variable (section 4) |
| Dates inventées | 5,4 % des films datés du 1er janvier, 20 fois plus que le hasard | mois rendu inconnu (section 4) |
| Montants contradictoires | 6,5 à 14,1 % de désaccords entre deux sources sur le budget, 14,2 % sur les recettes | règles de choix (section 5) |
| Montants aberrants | budgets de quelques dollars, budget égal aux recettes, ROI tombant pile sur 100 ou 1 000 | règles A à C (section 5) |
| Recettes qui ne sont pas mondiales | recettes des États-Unis seulement dans *IMDB 5000*, OMDb et une colonne de Wikidata | jamais utilisées pour `class` (section 5) |
| Films hors du sujet | films d'avant 1980, films pour adultes, courts métrages mal classés | retirés (section 3) |
| Colonnes très peu remplies | 46 colonnes sur 121 vides à plus de 72 % | seuil de 65 % (section 6) |
| Doublons | aucun identifiant en double ni invalide | rien à faire |

*Tableau 4.1 : problèmes relevés par l'audit de la v0.*

Les taux de valeurs manquantes des colonnes de la v0 forment **deux groupes bien séparés** (figure 4.1). D'un côté, 75 colonnes ont au plus 62,2 % de vides (surtout IMDb, TMDB, *The Movies Dataset* et OMDb). De l'autre, 46 colonnes en ont au moins 72,9 % (Wikidata, *IMDB 5000*, champs rares d'OMDb). Aucune colonne ne se trouve entre les deux. Cet écart sert à fixer le seuil de suppression des colonnes (section 6).

![Figure 4.1 — Valeurs manquantes par colonne de la v0 et seuil de 65 %](../figures/preparation/missing_threshold.png)

*Figure 4.1 : part de films sans valeur pour chacune des 121 colonnes de la v0 (hors indicateurs de présence), films sortis de 1980 à 2024. La bande grise montre l'écart sans aucune colonne, entre 62 % et 73 %. En rouge, les colonnes de source au-dessus du seuil : elles ne servent qu'à compléter les autres sources.*

## 3. Choix des films : le périmètre de l'étude

Quatre règles retirent des films. Ce sont des règles de **périmètre** : elles définissent les films étudiés, et non des corrections d'erreurs.

| Étape | Films retirés | Films restants |
| --- | --- | --- |
| v0 (fusion) | | 25 758 |
| Films datés seulement par OMDb (décision 9) | 2 | 25 756 |
| Films sortis avant 1980 ou après 2024 (décision 1) | 2 820 | 22 936 |
| Films pour adultes (règle F) | 7 | 22 929 |
| Films de moins de 40 minutes (décision 4) | 7 | **22 922** |

*Tableau 4.2 : des 25 758 films de la v0 aux 22 922 films du dataset préparé.*

**Période 1980–2024 (décision 1).** L'année vient d'IMDb ; c'est l'année de première projection du film. Avant 1980, les montants conservés sont surtout ceux des grands succès : parmi les films d'avant 1980 dont TMDB donne un budget et des recettes, 65,8 % seraient des succès, contre 41,2 % pour 1980–2024. C'est le biais de survie déjà visible au chapitre 1 (figure 1.2). Après 2024, les recettes sont probablement incomplètes : les films de 2025 n'auraient que 33,8 % de succès, et aucun des films datés de 2026 ou après n'a à la fois un budget et des recettes dans TMDB. (Ces taux sont calculés avec les montants bruts de TMDB, avant nettoyage.)

**Films datés seulement par OMDb (décision 9).** Deux films n'ont pas d'année IMDb et sont absents de TMDB et de Kaggle ; leur seule date vient d'OMDb et correspond à une sortie prévue qui n'a pas eu lieu (*Sherlock Holmes 3*, *Batgirl*, film annulé). Ils sont retirés.

**Films pour adultes (règle F).** IMDb marque 14 films de la v0 comme films pour adultes, dont 7 sur la période. Ils ne relèvent pas du sujet, qui porte sur le succès des films sortis en salle. Aucun n'avait de `class`. Il ne faut pas les confondre avec les films classés R ou NC-17 (classification d'âge, section 4), qui restent dans le dataset.

**Films de moins de 40 minutes (décision 4).** Le sujet porte sur les longs métrages, que l'Académie des Oscars définit comme les films de plus de 40 minutes. Les 7 films concernés ont été vérifiés un par un sur le web. 3 sont de vrais courts métrages mal classés par IMDb, 2 sont des longs métrages dont la durée IMDb est fausse et 2 sont introuvables. Tous sont presque inconnus (95 votes IMDb au plus). Il n'y a **pas de limite haute** : les films très longs existent vraiment (*Shoah*, 566 minutes) et les retirer effacerait des valeurs justes.

## 4. Formats et valeurs manquantes déguisées

### 4.1 Une seule écriture par variable

- **Listes** (genres, pays, sociétés de production, réalisateurs) : toutes écrites `A|B`, quel que soit le format de la source.
- **Pays** : codes ISO à deux lettres (`US`, `FR`), comme dans TMDB. Les noms anglais d'OMDb (`United States`, `West Germany`) sont convertis par une table construite à partir des paires nom–code de Kaggle et complétée à la main pour 55 noms ; aucun nom ne reste non converti. Ce travail a aussi révélé une erreur de lecture : pour 2 249 films, les pays de Kaggle étaient lus sous forme de noms au lieu de codes. Après correction, la part des films produits aux États-Unis passe de 42,7 % à 50,9 %.
- **Dates** au format `AAAA-MM-JJ`.
- **Prix** : le texte d'OMDb (« Nominated for 7 Oscars. 21 wins & 43 nominations total ») est découpé en deux nombres, 21 prix et 43 nominations.

### 4.2 Valeurs manquantes déguisées

Certaines valeurs ont l'air renseignées mais signifient « inconnu ». Les garder fausserait les moyennes et les ROI.

| Valeur | Où | Ce qu'elle signifie | Traitement |
| --- | --- | --- | --- |
| Budget ou recettes à 0 | TMDB, Kaggle | montant inconnu | vide |
| Montant inférieur à 1 000 $ | toutes les sources | montant saisi en milliers ou en millions | vide |
| Note TMDB de 0 (décision 6) | TMDB, Kaggle | aucun vote : 628 des 632 films concernés dans TMDB ont 0 vote, et la plus petite vraie note est 0,5 | vide (814 valeurs) |
| « Not Rated », « Unrated » | OMDb | film sans classification d'âge | vide (3 601 valeurs) |
| Date au 1er janvier (décision 5) | surtout Wikidata | seule l'année est connue | mois vide, année gardée |

*Tableau 4.3 : valeurs manquantes déguisées.*

À l'inverse, certains zéros sont de vraies valeurs et sont gardés : un nombre de votes nul, une popularité TMDB nulle, et les 218 scores Rotten Tomatoes de 0 %, qui signifient que toutes les critiques étaient négatives (vérifié sur le web pour trois films).

**Dates au 1er janvier (décision 5).** 1 239 films du dataset préparé sont datés du 1er janvier, alors qu'une soixantaine seulement le seraient si les dates étaient réparties au hasard. La part de dates au 1er janvier est de 0,9 % pour les dates venant de TMDB, mais de 62,0 % pour celles venant de Wikidata, qui écrit « année-01-01 » quand il ne connaît que l'année. Sans correction, janvier semblerait l'un des plus gros mois de sortie (2 662 films au lieu de 1 426). Le mois de ces films est donc rendu inconnu ; l'année, elle, est juste et elle est gardée.

### 4.3 Classification d'âge : 5 groupes (décision 10)

La classification d'âge vient d'OMDb, qui mélange plusieurs systèmes : cinéma américain, télévision américaine (TV-MA, TV-14…), plateformes (18+, 13+), anciens codes (X, GP) et même quelques codes de jeux vidéo. Le dataset en comptait 25. « R », « TV-MA » et « 18+ » désignent pourtant le même public, et 18 codes avaient moins de 40 films. Chaque code a donc été rangé dans l'un des 5 groupes du cinéma américain selon la tranche d'âge visée. Les codes sans équivalent sûr (*Approved*, *Passed*, *M*…) deviennent vides : 20 films seulement sont concernés. Les 5 groupes sont présentés dans le tableau 4.4.

| Groupe | Public | Codes regroupés | Films | Taux de succès (films avec `class`) |
| --- | --- | --- | --- | --- |
| G | tout public | G, TV-G, TV-Y, TV-Y7, TV-Y7-FV | 355 | 49,0 % (198 films) |
| PG | accord parental conseillé | PG, TV-PG, GP, M/PG | 2 047 | 47,0 % (1 363) |
| PG-13 | plus de 13 ans | PG-13, TV-14, 13+ | 3 522 | 48,0 % (2 396) |
| R | moins de 17 ans accompagnés | R, TV-MA, 16+, 18+, MA-17 | 6 879 | 37,3 % (4 043) |
| NC-17 | adultes seulement | NC-17, X, AO | 41 | 50,0 % (22) |

*Tableau 4.4 : groupes de classification d'âge.*

93 % des films classés avaient déjà un code du cinéma américain. Les films classés R réussissent nettement moins souvent (37,3 %) que les autres (47 à 50 %).

## 5. Montants et variable cible

Le ROI, et donc `class`, dépend de deux montants. Une erreur sur l'un d'eux change directement la classe d'un film. C'est la partie de la préparation qui a demandé le plus de vérifications.

### 5.1 Choix des montants entre les sources

**Budget : TMDB, puis Kaggle, puis Wikidata (décision 2).** TMDB et Kaggle sont les sources les plus cohérentes entre elles (6,5 % de désaccords). Mais TMDB donne parfois le coût total du film, marketing compris, au lieu du budget de production : 659 M$ pour *Jurassic World: Dominion* (165 M$ selon Wikidata), 557 M$ pour *Deadpool & Wolverine* (200 M$), 490 M$ pour *Star Wars : L'Ascension de Skywalker* (275 M$). Un budget gonflé donne un ROI trop faible, donc un faux échec. Règle : **si deux sources diffèrent de plus d'un facteur 2, le budget devient inconnu** (189 films de la v0) et le film n'a pas de `class`.

**Recettes : TMDB, puis Kaggle, puis Wikidata (décision 2 bis).** Seules les recettes **mondiales** sont utilisées. Les recettes des États-Unis seules (*IMDB 5000*, OMDb, colonne « États-Unis » de Wikidata) valent environ la moitié des recettes mondiales : le rapport médian entre la colonne américaine de Wikidata et TMDB est de 0,53. Les utiliser transformerait des succès en échecs. Wikidata n'est utilisée qu'en dernier recours, d'abord ses recettes mondiales, puis ses recettes sans zone précisée (rapport médian avec TMDB : 1,00). Elle permet de donner une `class` à environ 190 films de plus.

**Recettes contradictoires (règle D).** TMDB et Kaggle diffèrent de plus d'un facteur 2 pour environ 420 films. L'explication la plus fréquente est que Kaggle donne les recettes américaines et TMDB les recettes mondiales (*Lucy* : 469 M$ dans TMDB, 127 M$ dans Kaggle, 463 M$ dans Wikidata). TMDB reste donc prioritaire. Elle est écartée seulement quand Wikidata est d'accord avec Kaggle contre elle et que Kaggle donne le chiffre le plus élevé. Dans ce sens, l'écart ne peut pas venir de « monde contre États-Unis ». Cinq films sont concernés ; par exemple, *Léon* (1994) passe de 20 M$ à 45 M$ de recettes et de l'échec (ROI 1,3) au succès (ROI 2,8).

Après ces choix, le budget retenu vient de TMDB pour 10 678 films, de Kaggle pour 1 679 et de Wikidata pour 968. Les recettes viennent de TMDB pour 18 519 films, de Wikidata pour 616 et de Kaggle pour 33. Les colonnes `budget_usd_source` et `revenue_usd_source` gardent la source de chaque montant.

### 5.2 Contrôle des montants retenus (règles A, B, C et E)

Un contrôle des premiers résultats a montré des montants faux qui changent `class` dans les deux sens : faux succès et faux échecs.

| Règle | Problème | Exemple | Traitement | Effet sur la v0 |
| --- | --- | --- | --- | --- |
| A. Budget inférieur à 10 000 $ | budget saisi en milliers ou en millions | *The Tiger* (2015, film coréen à plusieurs millions) : 5 000 $, ROI de 2 216 | budget vide, dans chaque source avant la combinaison | 216 valeurs |
| B. Budget égal aux recettes au dollar près | chiffre recopié d'une case à l'autre ; ces films étaient tous des échecs (ROI = 1) | *Europa Report* : 125 687 $ et 125 687 $ | budget et recettes vides | 119 films |
| C. Recettes égales à 100 ou 1 000 fois le budget | valeurs de remplissage, toutes de faux succès | *Bullet* (1999, Philippines) : 1 M$ de budget, 100 M$ de recettes | budget et recettes vides | 21 films |
| E. Recettes inférieures à 1 % du budget | film sans vraie sortie en salle (streaming, vidéo), compté à tort comme un échec | *The Irishman* (2019, Netflix) : 159 M$ de budget, 0,97 M$ de recettes | recettes vides, **sauf** si le film est sorti normalement en salle aux États-Unis | 197 recettes vidées, 100 gardées |

*Tableau 4.5 : règles de contrôle des montants (journal `cleaning_log.csv` ; liste des films dans les tableaux 14 à 18).*

**Règle A : pourquoi 10 000 $.** Quatre seuils ont été comparés. À 20 000 $, on effacerait des micro-budgets réels et célèbres (*Paranormal Activity*, 15 000 $). À 5 000 $, des erreurs resteraient (*The Tiger*). À 10 000 $, on perd deux vrais cas (*Primer*, 7 000 $ ; *Following*, 6 000 $) mais on retire une centaine de valeurs fausses. Avant la règle, les films concernés avaient 48 % de succès contre 40,7 % en moyenne : un budget trop petit donne un ROI trop grand.

**Règle C : une preuve statistique.** Des montants réels ne tombent presque jamais pile sur un multiple rond du budget. Le notebook compte, pour chaque valeur de ROI, la part des films proches (à 10 % près) qui tombent exactement dessus.

| ROI | Films proches (± 10 %) | Films pile sur la valeur | Part |
| --- | --- | --- | --- |
| 2 | 754 | 54 | 7 % |
| 10 | 242 | 41 | 17 % |
| 100 | 27 | 18 | **67 %** |
| 1 000 | 6 | 4 | **67 %** |

*Tableau 4.6 : part des films dont le ROI tombe exactement sur une valeur ronde (montants TMDB bruts, tableau 21).*

Autour de 100 et 1 000, deux films sur trois tombent pile sur la valeur : c'est la trace d'une saisie artificielle. Un ROI de 10 reste possible pour un vrai succès (*A Nightmare on Elm Street 2* : 3 M$ de budget, 30 M$ de recettes) et il est gardé.

**Règle E : séparer les films de streaming des vrais échecs.** `class` mesure le succès en salle. Un film Netflix presque pas sorti au cinéma n'est pas un échec commercial au sens du sujet. Le seuil de 1 % a été calé sur des cas connus : *The Irishman* (0,6 %) ou *Chip 'n Dale* (0,9 %, Disney+), qu'un seuil de 0,1 % laisserait passer. Les données ne montrent pas de coupure nette à 1 % : c'est un seuil prudent, choisi par raisonnement. Pour ne pas effacer de vrais échecs, les films **sortis normalement en salle aux États-Unis** (type de sortie de TMDB) gardent leurs recettes et restent des échecs. C'est le cas de 100 films, comme *Mr. Right* ou *The Last Days on Mars*. La règle a des limites : le type de sortie est saisi par les utilisateurs de TMDB, et *Red Notice* (Netflix), noté « sortie normale », reste compté comme un échec.

### 5.3 ROI et `class`

Le ROI et `class` sont calculés une seule fois, par le code commun (`movies.target`), avec le seuil défini au chapitre 1 :

```
roi   = revenue_usd / budget_usd
class = 1 si roi ≥ 2, 0 sinon ; vide si le budget ou les recettes sont inconnus
```

Résultat : **10 810 films ont une `class`**, dont 4 505 succès et 6 305 échecs, soit **41,7 % de succès**. Avant les règles A à E, ce taux était de 40,7 %. Les règles retirent surtout de faux échecs (budget égal aux recettes, films sans vraie sortie en salle), mais aussi de faux succès (règle C).

Les films qui ont une `class` ne représentent pas tous les films. Leur budget est surtout connu quand il s'agit de films américains connus, comme le montre le tableau 4.7.

| Indicateur | Films avec `class` | Tous les films |
| --- | --- | --- |
| Films en anglais | 70,7 % | 56,3 % |
| Films produits aux États-Unis | 65,1 % | 50,9 % |
| Documentaires | 1,6 % | 6,7 % |
| Votes IMDb (médiane) | 23 192 | 5 277 |

*Tableau 4.7 : représentativité des films qui ont une `class` (tableau 20).*

Tout résultat sur `class` concerne donc surtout des films commerciaux anglophones bien documentés. Imputer les budgets manquants ne corrigerait pas ce biais : il resterait, caché sous des valeurs inventées.

## 6. Valeurs manquantes

### 6.1 Colonnes : seuil de suppression de 65 % (décision 3)

Une colonne vide pour plus de 65 % des films est supprimée : au-delà, l'imputer reviendrait à inventer la majorité de ses valeurs. Le chiffre exact a peu d'importance, car aucune colonne de la v0 n'a entre 62,2 % et 72,9 % de vides (figure 4.1). Tout seuil compris dans cet intervalle donne la même sélection ; 65 % reste loin du groupe à 72,9 %, donc stable si les données changent un peu.

Le seuil s'applique **après la combinaison des sources**, sur les variables finales. Une colonne de source presque vide, comme le budget de Wikidata, sert d'abord à compléter la variable `budget_usd` ; elle n'est pas jetée avant. Grâce à OMDb, les variables les moins remplies sont bien en dessous du seuil : Metascore a 51,8 % de vides, Rotten Tomatoes 40,5 %, les prix 24,9 %. **Aucune variable n'est donc supprimée** dans la version finale. Le seuil reste utile : sans OMDb, il supprimait 4 variables (Metascore, Rotten Tomatoes, prix et nominations).

Le dataset préparé ne garde que les **variables communes** définies par l'équipe (contrat C3). Les autres colonnes de la v0 (mots-clés, scénaristes, indicateurs de suite ou de franchise de Wikidata, colonnes d'*IMDB 5000*…) ne sont pas supprimées par le seuil : elles restent disponibles dans la v0.

### 6.2 Imputation : seulement la durée (règle G)

Seule la durée est imputée. 157 films (0,7 %) n'en ont dans aucune source ; parmi eux, 74 sont des documentaires et 9 seulement ont une `class`. Chaque durée manquante reçoit la moyenne des durées des **20 films les plus semblables** (`KNNImputer`, k = 20) selon les genres, la langue originale et l'année.

La méthode a été choisie par un test : 20 % des durées connues sont cachées, puis comparées à la valeur prédite par chaque méthode.

| Méthode | Variables utilisées | Erreur moyenne |
| --- | --- | --- |
| Médiane de tous les films (100 min) | aucune | 14,9 min |
| Médiane des films de mêmes genres | genres | 13,6 min |
| Régression linéaire (`IterativeImputer`) | genres, langue, année | 12,9 min |
| KNN, k = 5 | genres, langue, année | 13,6 min |
| **KNN, k = 20 (retenue)** | **genres, langue, année** | **12,7 min** |
| KNN, k = 50 | genres, langue, année | 12,7 min |
| KNN, k = 20 | + budget, votes et note IMDb | 11,5 min |

*Tableau 4.8 : comparaison des méthodes d'imputation de la durée (extrait du tableau 19, qui en compare 11).*

KNN avec k = 20 est la meilleure méthode qui n'utilise aucune variable connue après la sortie. Ajouter les votes et la note IMDb gagnerait environ une minute, mais ces variables sont interdites au livrable 2. Avec k = 5, un seul film extrême fausse la moyenne. Comme k = 20 et k = 50 donnent la même erreur, le résultat ne dépend pas du choix exact de k. La durée imputée reste une estimation : le genre n'explique que 22 % des écarts de durée entre films. La colonne `runtime_imputed` repère les 157 films concernés, qu'une analyse peut ainsi exclure.

### 6.3 Vides gardés volontairement

Traiter les valeurs manquantes ne veut pas dire tout remplir. Pour chaque autre variable, les vides sont gardés pour une raison précise :

| Variables | Vides | Pourquoi elles ne sont pas remplies |
| --- | --- | --- |
| `budget_usd`, `revenue_usd`, `roi`, `class` | 16 à 53 % | ce serait inventer la cible ; une même valeur pour tous les films vides créerait un faux groupe dans le clustering |
| Notes et votes (IMDb, TMDB) | 2 à 7 % | variables d'analyse seulement, interdites au livrable 2 |
| Metascore, Rotten Tomatoes, prix | 25 à 52 % | un film sans critique n'a pas de score ; en inventer un fausserait l'analyse |
| `content_rating` | 44 % | film non classé ou classification inconnue : une catégorie « inconnu » mélangerait les deux |
| `release_month` | 5,4 % | dates par défaut au 1er janvier (section 4.2) |
| Langue, sociétés de production, `in_collection` | 5 à 11 % | films absents de TMDB et de Kaggle : information réellement inconnue |
| Pays, genres | moins de 0,5 % | trop peu de films ; deviner un genre n'a pas de sens |

*Tableau 4.9 : vides gardés et leur justification.*

L'équipe utilise **un seul dataset préparé** (décision 8). Chaque analyse sélectionne les films complets sur les variables qu'elle utilise : le clustering (chapitre 6) travaille ainsi sur les 10 763 films qui ont un budget, des recettes, une durée, une note et un nombre de votes IMDb.

## 7. Variables créées, encodage et normalisation

| Variable | Définition | Remarque |
| --- | --- | --- |
| `release_month` | mois de `release_date` | vide pour les dates au 1er janvier |
| `roi`, `class` | section 5.3 | connues après la sortie (fuite) |
| `in_collection` | 1 si TMDB range le film dans une saga | 4 008 films ; vide si le film est absent de TMDB et de Kaggle |
| `budget_usd_source`, `revenue_usd_source` | source du montant retenu | traçabilité |
| `awards_wins`, `awards_nominations` | nombre de prix et de nominations, extraits du texte d'OMDb, complétés par Wikidata | connues après la sortie (fuite) |
| `runtime_imputed` | 1 si la durée a été imputée | 157 films |
| `original_language_grouped` | 10 langues les plus fréquentes, les autres regroupées dans `other` | évite des dizaines de catégories presque vides |
| `genre_*` (21 colonnes) | 1 si le film a ce genre, 0 sinon | genres présents au moins 50 fois |
| `content_rating` | classification regroupée en 5 groupes | section 4.3 |

*Tableau 4.10 : variables créées ou transformées.*

**Encodage.** Un film a 1 à 3 genres : les genres sont donc encodés en **21 indicatrices** 0/1 plutôt qu'en une seule variable catégorielle. Les genres présents moins de 50 fois n'ont pas d'indicatrice (*News* 16 films, *Reality-TV* 5, *Adult* 1, *Talk-Show* 1). Ils sont trop rares pour donner des résultats fiables, et les 16 films *News* sont aussi des documentaires. Le plus petit genre gardé, *Western*, a 91 films : aucun genre n'est compris entre 16 et 91 films, donc le seuil exact ne change rien. Les variables à valeurs multiples et nombreuses (pays, sociétés de production, réalisateurs) restent au format `A|B` : leur encodage dépendra du modèle choisi au livrable 2.

**Normalisation (décision 7).** Le dataset préparé garde les vraies unités (dollars, minutes) : il reste lisible pour l'analyse descriptive. La normalisation est faite par chaque méthode qui en a besoin. Le clustering passe ainsi le budget et le nombre de votes au logarithme, puis standardise ses variables ; sans cela, le budget (en millions) écraserait la durée (en minutes) dans le calcul des distances. Au livrable 2, normalisation et imputation seront faites dans un `Pipeline` scikit-learn, ajusté sur l'échantillon d'entraînement seulement, pour éviter toute fuite de données.

## 8. Résultat et contrôle final

| | v0 (fusion) | Dataset préparé |
| --- | --- | --- |
| Films | 25 758 | 22 922 |
| Colonnes | 127 (une par source et par information) | 58 (une par variable, dont 21 indicatrices de genre) |
| Films utilisables pour `class` | 13 002 avec un budget et des recettes dans au moins une source, non vérifiés | 10 810 avec une `class` (41,7 % de succès) |
| Doublons | 0 | 0 |

*Tableau 4.11 : avant et après la préparation.*

Les 58 colonnes se répartissent ainsi : identification et dates (6), description du film connue avant la sortie (9), montants et cible (6), réception du film connue après la sortie (9), traçabilité (7) et indicatrices de genre (21). Le budget est connu pour 58,1 % des films, les recettes pour 83,6 %, la durée pour tous. La classification d'âge est connue pour 56,0 %, le Metascore pour 48,2 %, Rotten Tomatoes pour 59,5 %, les prix pour 75,1 % et les pays pour 99,9 %. Le dictionnaire (`docs/data_dictionary.md`, section 2) décrit chaque colonne.

**Contrôle final.** La dernière section du notebook relit le fichier écrit et refait 16 contrôles ; le notebook s'arrête si l'un d'eux échoue. Tous sont réussis : aucun doublon, aucun caractère mal encodé, aucune année hors de la période, aucune durée inférieure à 40 minutes, aucun budget sous 10 000 $ ni égal aux recettes, aucun ROI pile sur 100 ou 1 000, une `class` toujours conforme à la règle du ROI, et une seule écriture par variable (pays, classification). Sur les films qui ont une `class`, aucune variable connue avant la sortie n'a plus de 26 % de vides.

Quelques **limites connues** sont comptées mais pas corrigées, car il ne s'agit pas d'erreurs certaines :

- 221 films avec `class` ont moins de 100 000 $ de recettes pour plus de 1 M$ de budget. Ce sont le plus souvent des sorties limitées, donc de vrais échecs ; une partie peut rester des erreurs de TMDB.
- 237 films ont un ROI supérieur à 20, dont 34 au-dessus de 100. Les cas examinés sont de vrais succès de films à petit budget : *Paranormal Activity* a un ROI de 12 945 (15 000 $ de budget, 194 M$ de recettes).
- Pour 1 817 films (7,9 %), l'année de `release_date` diffère de `year` (décision 11). `year` est l'année de première projection, souvent en festival, et `release_date` la sortie en salle. Les deux sont justes. Cet écart est d'ailleurs informatif : les films sortis en salle un an après leur première projection réussissent beaucoup moins souvent (24,4 % contre 42,5 %).

## 9. Limites et suite

**Biais de représentativité.** Les résultats sur `class` portent surtout sur des films américains et anglophones connus (tableau 4.7).

**Variables à écarter pour prédire `class`.** Les 12 variables connues après la sortie (recettes, ROI, `class`, notes, votes, popularité, critiques, prix ; liste `LEAKAGE_COLUMNS` du code) sont gardées pour l'analyse mais seront interdites au livrable 2. D'autres variables demandent de la prudence, car elles dépendent de la notoriété du film. Le taux de succès est de 68,0 % quand `in_collection` vaut 1, contre 34,0 % sinon : un premier film n'est rangé dans une saga que parce qu'une suite a été tournée après son succès. De même, il est de 64,4 % pour les films présents dans 6 sources, contre 34,7 % pour ceux présents dans 3. Au livrable 2, `in_collection` devra être remplacé par un indicateur de suite connu avant la sortie, et les indicateurs de présence (`in_*`, `n_sources`, `*_source`) devront être écartés (dictionnaire, section 2.6).

**Peu de variables connues avant la sortie.** Pour prédire `class`, le dataset préparé offre l'année, le mois, la durée, le budget, les genres, la langue, les pays, les sociétés de production, le réalisateur et la classification d'âge. C'est un socle limité. Des données déjà disponibles pourront le compléter au livrable 2 :

- l'attente du public avant la sortie : vues Wikipedia, recherches Google, bandes-annonces YouTube (chapitre 3) ;
- l'historique des équipes : nombre de films antérieurs, recettes, ROI, taux de succès et note moyenne des films précédents du réalisateur, des scénaristes, des acteurs, des producteurs, du compositeur et de la saga, ainsi que le nombre de films sortis à 3 jours près (33 colonnes, calculées par `src/movies/track_record.py` à partir des seuls films sortis avant) ;
- les indicateurs de Wikidata (suite, franchise, adaptation, grand studio), présents dans la v0 ;
- l'écart entre première projection et sortie en salle (décision 11).

Ces ajouts devront d'abord être joints à la fusion, puis préparés avec les mêmes règles.

**Où trouver les traces.**

| Quoi | Fichier |
| --- | --- |
| Dataset préparé | `data/processed/movies_clean.csv` |
| Journal de chaque opération | `reports/cleaning_log.csv` |
| Tableaux de l'audit, des règles et du contrôle final | `reports/tables/preparation/01_…csv` à `31_…csv` |
| Détail des décisions, alternatives étudiées, vérifications à la main | `docs/journal_preparation.md` |
| Code | `notebooks/03_data_preparation.ipynb`, `src/movies/cleaning.py`, `src/movies/target.py` |
