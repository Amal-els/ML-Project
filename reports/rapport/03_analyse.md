# 5. Analyse descriptive

> Responsable : P4. Notebook : `notebooks/04_descriptive_analysis.ipynb` ; données `data/processed/movies_clean.csv` ; figures `reports/figures/analysis/` ; tableaux `reports/tables/analysis/`.

## Introduction

**Question.** Qu'est-ce qui distingue les films rentables des autres ? Un film est un succès (`class = 1`) quand ses recettes mondiales atteignent au moins deux fois son budget, soit un ROI d'au moins 2 (chapitre 1). L'analyse décrit d'abord les données, puis cherche quelles variables vont avec le succès, en séparant celles qui sont connues avant la sortie (utilisables au livrable 2) de celles qui ne sont connues qu'après.

**Données.** Le dataset propre final : 22 922 films sortis de 1980 à 2024, 58 colonnes, dont 21 indicatrices de genre (chapitre 4).

**Deux populations.**

- **Tous les films (N = 22 922)** servent à décrire les données : statistiques, distributions, corrélations, couverture des variables.
- **Les films avec `class` (N = 10 810)**, c'est-à-dire avec un budget et des recettes connus, servent à tout ce qui concerne le succès. Ils ne sont pas représentatifs de l'ensemble (voir la synthèse).

Chaque figure et chaque tableau indique son effectif N.

**Méthode et définitions.**

- Les montants, le ROI et les votes sont très asymétriques : ils sont tracés sur une échelle logarithmique et résumés par la médiane plutôt que par la moyenne.
- **Corrélation de Spearman** (rho) : corrélation calculée sur les rangs des valeurs plutôt que sur les valeurs elles-mêmes. Elle mesure si deux variables augmentent ensemble, même sans relation linéaire, et elle est peu sensible aux valeurs extrêmes. Elle va de −1 à 1 ; 0 signifie aucun lien monotone.
- **Test de Mann-Whitney** : compare une variable numérique entre succès et échecs à partir des rangs, sans supposer de loi normale.
- **AUC** : probabilité qu'un succès pris au hasard ait une valeur plus élevée qu'un échec pris au hasard (les égalités comptent pour moitié). 0,5 signifie aucun signal ; plus l'AUC s'éloigne de 0,5, vers 1 ou vers 0, plus la variable sépare les deux classes.
- **Intervalle de confiance de Wilson à 95 %** : plage de valeurs plausibles pour un taux de succès, fiable même pour les petits groupes.
- **Test du khi²** : vérifie si la part de succès dépend de la catégorie (genre, langue, mois…).
- **V de Cramér** : force du lien entre deux variables catégorielles, de 0 (aucun lien) à 1 (lien parfait). On lit 0,1 comme un lien faible et 0,3 comme un lien moyen.
- **Facteur de confusion** : variable liée à la fois à la catégorie étudiée et au succès, qui peut créer un lien apparent entre les deux. Ici, le budget : un genre peut sembler réussir seulement parce que ses films coûtent peu (section 6).
- Avec environ 10 000 films, presque toutes les p-valeurs sont minuscules : on interprète la taille de l'effet (AUC, V de Cramér), pas la p-valeur.
- Une catégorie de moins de 100 films avec `class` est signalée et n'est pas interprétée.

**Groupes de variables.** Ils sont définis une seule fois, à partir du code commun quand c'est possible (`schema.LEAKAGE_COLUMNS` pour les variables connues après la sortie), et le code vérifie que chaque colonne appartient à un groupe.

- **Après la sortie** : descriptives seulement, interdites comme variables explicatives au livrable 2 (fuite de données). Recettes, ROI et `class` en font partie : `class` est calculée à partir des recettes et du budget.
- **Avant la sortie** : année, mois, durée, budget, 21 genres, classification d'âge, langue originale regroupée, appartenance à une saga. Ce sont les candidates pour le livrable 2, avec une réserve pour la saga : pour le premier film d'une série, elle n'est connue qu'après la sortie (section 3.3).
- **Provenance** : indicateurs de source, nombre de sources, source du budget et des recettes, durée imputée. Ils sont exclus de toute analyse du succès : un film connu apparaît dans plus de sources et réussit plus souvent, sans que la source en soit la cause.
- **Texte à nombreuses valeurs** (titre, réalisateur, sociétés de production, pays, langue d'origine) : seule leur couverture est décrite.

## 1. Statistiques descriptives

### 1.1 Variables numériques

**Question.** Quelles sont l'échelle, la dispersion et la part de valeurs manquantes de chaque variable numérique ? (tous les films, N = 22 922 ; variables de provenance exclues)

| Variable | Connue avant la sortie | Films renseignés | Manquants (%) | Moyenne | Médiane | Écart-type | Min | Max | Asymétrie |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| année | oui | 22 922 | 0,0 | 2008,3 | 2011 | 11,1 | 1980 | 2024 | −0,71 |
| mois de sortie | oui | 21 673 | 5,4 | 6,85 | 7,00 | 3,42 | 1,00 | 12,00 | −0,16 |
| durée (min) | oui | 22 922 | 0,0 | 104,46 | 100,00 | 21,08 | 40,00 | 566,00 | 2,10 |
| budget | oui | 13 325 | 41,9 | 20,7 M$ | 8,0 M$ | 34,9 M$ | 0,01 M$ | 489,9 M$ | 3,68 |
| recettes mondiales | non | 19 168 | 16,4 | 39,6 M$ | 3,9 M$ | 120,9 M$ | 0,001 M$ | 2 942,7 M$ | 7,70 |
| ROI | non | 10 810 | 52,8 | 5,50 | 1,50 | 132,04 | 0,00018 | 12 945,54 | 90,01 |
| note IMDb | non | 22 494 | 1,9 | 6,15 | 6,30 | 1,15 | 1,00 | 9,70 | −0,71 |
| votes IMDb | non | 22 498 | 1,8 | 45 936 | 5 277 | 139 476 | 5 | 3 273 057 | 8,04 |
| note TMDB | non | 21 226 | 7,4 | 6,19 | 6,30 | 1,12 | 0,50 | 10,00 | −0,63 |
| votes TMDB | non | 21 867 | 4,6 | 954 | 113 | 2 603 | 0 | 42 241 | 5,81 |
| popularité TMDB | non | 21 867 | 4,6 | 3,15 | 1,94 | 4,07 | 0,00 | 113,09 | 5,52 |
| Metascore | non | 11 053 | 51,8 | 56,54 | 57,00 | 17,68 | 1,00 | 100,00 | −0,23 |
| Rotten Tomatoes | non | 13 635 | 40,5 | 59,48 | 64,00 | 27,90 | 0,00 | 100,00 | −0,39 |
| prix gagnés | non | 17 217 | 24,9 | 5,72 | 1,00 | 14,75 | 0,00 | 408,00 | 8,85 |
| nominations | non | 17 217 | 24,9 | 10,73 | 3,00 | 25,28 | 0,00 | 436,00 | 7,09 |

*Statistiques des variables numériques, tous les films (N = 22 922). Montants en millions de dollars courants.*

- **Les montants et l'audience sont très asymétriques.** La moyenne du budget vaut 2,6 fois sa médiane (20,7 M$ contre 8,0 M$), celle des recettes 10,2 fois (39,6 M$ contre 3,9 M$) et celle des votes IMDb 8,7 fois (45 936 contre 5 277). L'asymétrie vaut 3,68 pour le budget, 7,70 pour les recettes et 8,04 pour les votes. Quelques superproductions et quelques films très connus tirent la moyenne vers le haut : la médiane décrit mieux un film typique.
- **Le ROI est la variable la plus extrême** : médiane 1,50, moyenne 5,50 (3,7 fois plus), maximum 12 945,5, asymétrie 90,01. Sa moyenne ne décrit aucun film réel ; c'est une des raisons de définir le succès par un seuil (ROI ≥ 2) plutôt que par la valeur du ROI.
- **Les manquants dépendent de la variable** : Metascore 51,8 %, budget 41,9 %, Rotten Tomatoes 40,5 %, prix et nominations 24,9 %, recettes 16,4 %, aucun pour l'année et la durée. Le budget manquant est la principale raison pour laquelle moins d'un film sur deux a une `class`.
- La durée (médiane 100 min, de 40 à 566 min) comprend les 157 durées imputées à la préparation (0,7 % des films).
- Les notes sont à peu près symétriques : note IMDb de moyenne 6,15 et de médiane 6,30, Metascore de médiane 57.

### 1.2 Variables texte et catégorielles

**Question.** Les variables texte et catégorielles sont-elles renseignées, et combien de valeurs différentes prennent-elles ? (tous les films, N = 22 922 ; une colonne donne aussi la part renseignée parmi les films avec `class`)

| Variable | Renseignés, tous les films (%) | Renseignés, films avec class (%) | Valeurs distinctes | Valeur la plus fréquente |
| --- | ---: | ---: | ---: | --- |
| titre | 100,0 | 100,0 | 22 070 | Love (5 films) |
| titre original | 100,0 | 100,0 | 22 374 | Heaven (4 films) |
| réalisateur | 99,8 | 100,0 | 12 645 | Woody Allen (40 films) |
| sociétés de production | 89,0 | 97,3 | 21 615 | Universal Pictures (581 films) |
| pays | 99,9 | 100,0 | 168 | US (11 677 films) |
| langue originale | 95,4 | 99,5 | 95 | en (12 912 films) |
| genres | 99,6 | 100,0 | 25 | Drama (11 862 films) |
| classification d'âge | 56,0 | 74,2 | 5 | R (6 879 films) |
| langue originale regroupée | 95,4 | 99,5 | 11 | en (12 912 films) |

*Couverture des variables texte et catégorielles (tous les films, N = 22 922 ; films avec class, N = 10 810).*

- Titre, réalisateur, pays et genres sont presque toujours renseignés (de 99,6 % à 100 %). Les sociétés de production le sont pour 89,0 % des films, mais pour 97,3 % des films avec `class`.
- Ces variables ont beaucoup de valeurs différentes : 12 645 réalisateurs, 21 615 sociétés de production, 168 pays, 95 langues. Elles ne peuvent pas servir telles quelles au livrable 2 ; il faudra les résumer, par exemple par l'historique de succès du réalisateur ou du studio, calculé sans utiliser les films à prédire.
- Les États-Unis (`US`) apparaissent dans 11 677 films et l'anglais est la langue originale de 12 912 films : le cinéma américain domine le dataset.
- La classification d'âge n'est connue que pour 56,0 % des films (74,2 % des films avec `class`) : les films sans classification américaine n'en ont pas.
- Aucun film n'a plus de 3 genres et 6 842 des 10 810 films avec `class` en ont exactement 3 : la liste de genres de la source s'arrête à trois. Un même film compte donc souvent dans plusieurs genres.

## 2. Distributions et répartition de `class`

### 2.1 La variable cible

**Question.** Combien de films ont une `class`, comment se répartissent succès et échecs, et comment le ROI se distribue-t-il autour du seuil de 2 ? (à gauche : tous les films, N = 22 922 ; à droite : films avec `class`, N = 10 810)

![Figure 5.1 — Répartition de class et distribution du ROI](../figures/analysis/01_repartition_class.png)

*Figure 5.1 : Gauche : films selon class (N = 22 922). Droite : ROI des films avec class sur une échelle logarithmique, avec le seuil de succès (N = 10 810).*

- Sur les 22 922 films, 10 810 (47,2 %) ont une `class` : 4 505 succès et 6 305 échecs, soit **41,7 % de succès**. Les 12 112 autres (52,8 %) n'ont pas de budget ou pas de recettes connus. Les classes sont un peu déséquilibrées mais aucune n'est rare : prédire toujours « échec » donnerait 58,3 % de bonnes réponses, c'est le niveau à dépasser au livrable 2.
- Sur l'échelle logarithmique, le ROI a une forme de cloche centrée un peu sous le seuil (médiane 1,50) : beaucoup de films sont proches de 2, d'un côté comme de l'autre. Une petite erreur sur le budget ou les recettes peut donc faire changer un film de classe.
- 18,8 % des films ont un ROI entre 1 et 2 : ils remboursent leur budget de production mais sont classés en échec, car le seuil de 2 tient compte du marketing et de la part des salles (chapitre 1).
- Les queues sont longues : 8,9 % des films rapportent moins du dixième de leur budget (ROI < 0,1) et 5,7 % plus de dix fois leur budget (ROI > 10). Le chapitre 1 montrait cette forme sur Kaggle seul ; elle se retrouve sur le dataset final.

### 2.2 Distribution des principales variables

**Question.** Quelle forme ont les distributions des principales variables ? (tous les films, N indiqué dans chaque panneau)

![Figure 5.2 — Distribution des principales variables](../figures/analysis/02_distributions_variables.png)

*Figure 5.2 : Budget, recettes et votes sur une échelle logarithmique ; médiane en trait noir ; N dans chaque panneau (tous les films).*

- Budget, recettes et votes IMDb, tracés sur une échelle logarithmique, ont une forme proche d'une cloche : leur logarithme est à peu près symétrique. Toute méthode fondée sur des distances ou des moyennes (clustering, régression) doit donc les passer au logarithme, sinon quelques films dominent.
- Le budget présente des pics sur les montants ronds : ce sont des montants annoncés et arrondis, pas des coûts exacts.
- Les recettes descendent bien plus bas que le budget (jusqu'à 1 000 $), sans doute pour des films sortis dans très peu de salles.
- La durée est concentrée autour de 100 minutes, avec une queue vers les films longs ; 15 films de plus de 240 minutes ne sont pas tracés.
- La note IMDb s'étale davantage vers les mauvaises notes que vers les très bonnes.
- Le nombre de films augmente avec les années jusqu'au milieu des années 2010, puis chute en 2020, probablement à cause de la fermeture des salles pendant la pandémie, avant de remonter. Les films récents dominent : l'année médiane est 2011.

## 3. Corrélations et lien avec le succès

### 3.1 Corrélations entre variables

**Question.** Quelles variables évoluent ensemble ? (tous les films ; rho de Spearman sur les paires d'observations complètes, de 7 889 à 22 922 films par paire ; le bloc en haut à gauche regroupe les variables connues avant la sortie, le reste les variables connues après)

![Figure 5.3 — Matrice des corrélations de Spearman](../figures/analysis/03_correlations_spearman.png)

*Figure 5.3 : Corrélations de Spearman sur les paires complètes (de 7 889 à 22 922 films par paire) ; bloc 1 : variables connues avant la sortie, bloc 2 : après la sortie.*

- **Le budget va avec l'audience** : rho = 0,74 avec les recettes, 0,68 avec les votes IMDb, 0,67 avec la popularité TMDB. Un film cher est plus visible, rapporte plus et reçoit plus de votes en valeur absolue. Cela ne dit rien de sa rentabilité, qui rapporte les recettes au budget.
- **Le budget ne va pas avec la qualité perçue** : rho = 0,05 avec la note IMDb, −0,15 avec le Metascore et −0,20 avec Rotten Tomatoes. Les films chers ne sont pas mieux notés ; la critique les note même un peu moins bien.
- **Les mesures d'audience sont presque interchangeables** : votes IMDb et votes TMDB (0,92), votes IMDb et popularité TMDB (0,85). Les notes se recoupent aussi : note IMDb et note TMDB (0,78), Metascore et Rotten Tomatoes (0,91).
- La durée est modérément liée au budget (0,31) et aux nominations (0,34) : les films longs coûtent un peu plus et sont un peu plus souvent nommés pour des prix.
- L'année est presque indépendante du reste (rho entre −0,16 et 0,16). Les films récents ont un peu moins de votes (−0,16), sans doute parce qu'ils ont eu moins de temps pour en accumuler.
- Le ROI n'est pas dans la matrice : comme ROI = recettes / budget, sa corrélation avec le budget serait négative par construction et ne prouverait rien.
- Pour le livrable 2, les trois variables numériques connues avant la sortie sont peu corrélées entre elles : budget, durée et année apportent des informations distinctes.

### 3.2 Variables numériques connues avant la sortie

**Question.** Les succès diffèrent-ils des échecs par l'année, la durée ou le budget ? (films avec `class`, N = 10 810)

![Figure 5.4 — Année, durée et budget selon class](../figures/analysis/04_variables_numeriques_avant_sortie.png)

*Figure 5.4 : Distribution de l'année, de la durée et du budget pour les échecs et les succès, avec l'AUC (N = 10 810).*

- **Durée** : les succès durent un peu plus longtemps (médiane 107 min contre 103 min). L'AUC de 0,553 indique un lien faible mais réel : c'est la seule des trois variables qui s'écarte nettement de 0,5.
- **Année** : aucune différence d'ensemble (médianes 2009 et 2008, AUC = 0,497, p = 0,65). Cela ne veut pas dire que l'année ne compte pas : le taux de succès monte et descend selon les périodes (section 4.3), et ces variations se compensent.
- **Budget** : les médianes sont presque égales (11 M$ pour les succès, 10 M$ pour les échecs) et l'AUC vaut 0,507 (p = 0,19). Pourtant la section 4.2 montre que le budget compte : le taux de succès est élevé aux deux extrémités et bas au milieu. Une mesure fondée sur les rangs comme l'AUC ne voit pas un lien en U.
- Les boîtes se chevauchent presque entièrement : aucune de ces trois variables ne sépare seule les succès des échecs. Pour le livrable 2, le budget ne doit pas entrer seulement sous une forme linéaire.

### 3.3 Classification d'âge, langue originale et saga

**Question.** Le taux de succès dépend-il de la classification d'âge, de la langue originale ou de l'appartenance à une saga ? (films avec `class`, N = 10 810 ; les films sans valeur sont montrés à part et n'entrent pas dans le khi²)

![Figure 5.5 — Taux de succès par classification d'âge, langue et saga](../figures/analysis/05_taux_succes_categories.png)

*Figure 5.5 : Taux de succès et intervalle de confiance à 95 % par catégorie ; trait noir : taux moyen de 41,7 % (N = 10 810).*

- **Saga** : c'est le lien le plus fort du groupe « avant la sortie » (V = 0,289, proche d'un lien moyen). Les films d'une saga réussissent dans 68,0 % des cas (2 459 films), les autres dans 34,0 % (8 293 films), deux fois moins. Ce lien est **en partie mécanique** : `in_collection` range aussi dans la saga le premier film d'une série, et ce premier film n'y figure que parce qu'une suite a été tournée après son succès. Pour un premier film, la variable n'est donc pas connue avant la sortie, et ses succès gonflent le taux des sagas. La partie légitime du lien vient des suites : elles profitent d'un public déjà acquis, et une suite n'est en général tournée que si le film précédent a marché, ce qui se sait avant sa sortie. Au livrable 2, `in_collection` sera remplacée par un indicateur de suite : le film a-t-il un prédécesseur de la même saga sorti avant lui (chapitre 4, section 9) ?
- **Langue originale** (V = 0,144) : les films en anglais sont dans la moyenne (41,9 %, 7 645 films). Les films en français (20,6 %, 441 films) et en italien (16,9 %, 172 films) réussissent beaucoup moins, ceux en coréen (64,9 %, 114 films), en chinois (59,1 %, 154 films) et en hindi (51,8 %, 398 films) beaucoup plus. Hypothèse : beaucoup de films européens ont des recettes mondiales incomplètes (sortie surtout nationale), alors que les films asiatiques présents ici sont surtout de grands succès de leur marché intérieur, les seuls dont les chiffres sont connus. L'allemand (75 films) est sous le seuil de 100 films et n'est pas interprété.
- **Classification d'âge** (V = 0,106, 8 022 films classés) : les films classés R (moins de 17 ans accompagnés) réussissent moins (37,3 %, 4 043 films) que les films G, PG et PG-13 (de 47,0 % à 49,0 %). Hypothèse : un film R se prive d'une partie du public, en particulier les adolescents. NC-17 (22 films) est trop petit pour être interprété. Les 2 788 films sans classification ont un taux proche de la moyenne (39,3 %).
- Les intervalles de confiance des grandes catégories (anglais, R, hors saga) sont étroits. Ceux des petites langues sont larges, mais les écarts avec la moyenne restent nets pour le français, l'italien, le coréen et le chinois.
- La section 6 vérifie si ces liens tiennent à budget comparable.

## 4. Par genre, par budget, par année

### 4.1 Genres

**Question.** Certains genres réussissent-ils plus souvent que d'autres ? (10 805 films avec `class` et genre connu ; un film compte dans chacun de ses genres, trois au plus ; une indicatrice de genre vide signifie genre inconnu, pas 0)

![Figure 5.6 — Taux de succès par genre](../figures/analysis/06_taux_succes_par_genre.png)

*Figure 5.6 : Taux de succès et intervalle de confiance à 95 % par genre ; un film compte dans chacun de ses genres (N = 10 805).*

- Les écarts entre genres sont réels mais modestes : le V de Cramér de chaque genre (film du genre ou non) ne dépasse pas 0,087, valeur atteinte par le drame.
- **En dessous de la moyenne de 41,7 %** : histoire (26,9 %, 435 films), guerre (28,3 %, 184 films), biographie (32,7 %, 682 films), policier (36,9 %, 2 021 films) et drame (37,7 %, 5 796 films). Hypothèse : ces films visent souvent un public adulte et les prix plutôt que le grand public.
- **Au-dessus** : documentaire (50,6 %, 172 films), horreur (47,9 %, 1 168 films), animation (46,7 %, 643 films), aventure (46,5 %, 1 975 films), comédie (45,3 %, 4 170 films). Les films d'horreur sont réputés rentables grâce à leurs petits budgets ; la section 6 vérifie si le budget suffit à expliquer leur taux.
- Les documentaires avec `class` sont peu nombreux (172) et sans doute sélectionnés : seuls ceux qui ont eu une vraie sortie en salle ont des recettes connues. Leur taux élevé ne vaut pas pour les documentaires en général.
- Le western (46 films) est sous le seuil de 100 films : son taux (32,6 %) n'est pas interprété.
- Comme un film compte dans plusieurs genres, les genres ne sont pas indépendants : une partie de l'écart du drame peut venir des films à la fois drame et histoire, ou drame et biographie.

### 4.2 Budget

**Question.** Comment le taux de succès varie-t-il avec le budget ? (films avec `class`, N = 10 810, répartis en 10 déciles de budget de 984 à 1 161 films ; montants non corrigés de l'inflation)

![Figure 5.7 — Taux de succès par décile de budget](../figures/analysis/07_taux_succes_par_decile_budget.png)

*Figure 5.7 : Taux de succès et intervalle de confiance à 95 % par décile de budget, en dollars courants (N = 10 810).*

- Le lien est **en U** : 55,2 % de succès pour les plus petits budgets (premier décile, jusqu'à 0,75 M$), entre 35,5 % et 38,4 % du troisième au huitième décile (de 2,32 M$ à 35 M$), puis 57,9 % pour les plus gros budgets (dernier décile, à partir de 62 M$). Le V de Cramér sur les déciles vaut 0,159 : c'est le deuxième lien le plus fort parmi les variables connues avant la sortie (section 7).
- Hypothèse pour les gros budgets : les studios ne consacrent plus de 62 M$ qu'à des projets jugés sûrs (suites, adaptations, vedettes), soutenus par une large sortie et beaucoup de marketing.
- Hypothèse pour les petits budgets : il s'agit en partie d'un **biais de sélection**. Un très petit film n'a de recettes connues, donc une `class`, que s'il a eu une sortie en salle remarquée ; ses échecs restent sans recettes et sortent de l'échantillon. Un petit budget n'est donc pas, en soi, un gage de succès.
- On ne calcule pas de corrélation entre budget et ROI : comme ROI = recettes / budget, à recettes égales un petit budget donne mécaniquement un ROI élevé, et la corrélation serait négative par construction.
- Les montants ne sont pas corrigés de l'inflation : un même budget nominal ne représente pas le même effort en 1985 et en 2020, et les déciles mélangent les époques (section 4.3).
- Pour le livrable 2 : le budget est utile, mais sous une forme qui permet un effet non linéaire (classes de budget, arbres de décision), pas comme un simple coefficient.

### 4.3 Année de sortie

**Question.** Le nombre de films, le taux de succès et le budget ont-ils changé avec l'année de sortie ? (films avec `class`, N = 10 810 ; de 83 à 423 films par année)

![Figure 5.8 — Films, taux de succès et budget médian par année](../figures/analysis/08_films_et_succes_par_annee.png)

*Figure 5.8 : Par année de sortie : films avec class, taux de succès avec son intervalle de confiance, budget médian en dollars courants (N = 10 810).*

- **Nombre de films** : 83 films avec `class` en 1980, 423 en 2016, puis 164 en 2020 et 196 en 2021. Les années 1980 pèsent peu dans le total.
- **Taux de succès** : élevé de 1980 à 1985 (de 46,7 % à 57,0 %), plus bas de 1986 à 2009 (de 33,3 % à 45,3 %), au-dessus de la moyenne de 2010 à 2019 (de 42,8 % à 48,8 %), puis au plus bas en **2020 (28,7 %) et 2021 (29,1 %)**. De 2022 à 2024, il reste sous la moyenne (de 34,3 % à 39,2 %).
- Hypothèses : pour les années 1980, un biais de survie, comme celui que le chapitre 1 relève pour les films d'avant 1980 : les chiffres conservés sont surtout ceux des films qui ont marché ; pour 2020 et 2021, la fermeture des salles pendant la pandémie, qui a réduit les recettes sans réduire les budgets déjà engagés ; pour 2022 à 2024, des recettes peut-être encore incomplètes et un marché pas encore revenu à son niveau antérieur.
- **Budget médian** (dollars courants) : de 6 M$ à 9 M$ de 1980 à 1988, jusqu'à 20 M$ en 1994 et en 1996, puis de 6,9 M$ à 10 M$ de 2010 à 2019. Il baisse après 2000 alors que l'inflation fait monter les prix : le dataset contient de plus en plus de petits films récents. Comparer des budgets entre périodes demanderait une correction de l'inflation, que ces montants n'ont pas.
- Pour le livrable 2 : l'année n'a pas d'effet monotone (AUC = 0,497) mais des périodes distinctes. Le creux de 2020 et 2021 tient au contexte, pas aux films : un modèle testé sur ces années serait pénalisé.

### 4.4 Mois de sortie

**Question.** Le mois de sortie compte-t-il ? (10 673 films avec `class` et mois connu ; le mois est vide pour 137 films avec `class`. Sur l'ensemble des films, il est vide pour 1 249 films : 1 239 datés du 1er janvier, une date souvent inventée quand seule l'année est connue (décision 5, chapitre 4), et 10 sans date)

![Figure 5.9 — Taux de succès par mois de sortie](../figures/analysis/09_taux_succes_par_mois.png)

*Figure 5.9 : Taux de succès et intervalle de confiance à 95 % par mois de sortie (N = 10 673 films au mois connu).*

- Deux périodes ressortent : **l'été** (juin 49,6 %, juillet 52,6 %) et **décembre** (47,3 %). À l'inverse, **septembre et octobre** sont les mois les plus faibles (34,1 % et 34,3 %), alors que ce sont ceux où sortent le plus de films (1 163 et 1 141).
- Hypothèse : les studios placent leurs films les plus attendus pendant les vacances d'été et de fin d'année, quand le public est le plus nombreux ; la rentrée accueille des films plus petits ou tournés vers les prix.
- Le lien est faible (V = 0,111). Le mois est connu avant la sortie, mais il dépend en partie de la confiance du studio dans son film : il reflète autant la qualité attendue du projet qu'un effet propre du calendrier.

## 5. Variables connues après la sortie et données OMDb

Ces variables ne peuvent pas servir à prédire `class` (fuite de données) : elles sont lues comme des conséquences du succès, pas comme des causes. Les recettes et le ROI ne sont pas montrés, puisque `class` en est calculée.

### 5.1 Notes, audience et prix selon `class`

**Question.** Les succès sont-ils mieux notés, plus vus et plus primés que les échecs ? (films avec `class`, N indiqué dans chaque panneau)

![Figure 5.10 — Variables connues après la sortie selon class](../figures/analysis/10_variables_post_sortie.png)

*Figure 5.10 : Notes, votes, popularité, prix et nominations des échecs et des succès, avec l'AUC (N dans chaque panneau).*

- Toutes ces variables séparent mieux les succès des échecs que les variables connues avant la sortie : AUC de 0,582 à 0,688, contre 0,553 au mieux pour la durée.
- **L'audience sépare le mieux** : votes IMDb (AUC = 0,688 ; médiane de 57 028 votes pour les succès contre 14 312 pour les échecs) et popularité TMDB (0,658). Un film rentable a été vu par beaucoup de monde, donc il a reçu beaucoup de votes : le succès produit les votes, pas l'inverse.
- **Les notes du public** suivent (note TMDB 0,651, note IMDb 0,635, avec une note IMDb médiane de 6,7 contre 6,2), comme **les prix et les nominations** (0,641 et 0,642).
- **La critique sépare le moins** : Rotten Tomatoes (0,602 ; médiane 68 contre 54) et Metascore (0,582 ; médiane 59 contre 53). Un film peut être rentable sans plaire à la critique, et un film salué par la critique peut perdre de l'argent.
- Ces variables décrivent un succès déjà acquis : un modèle qui les utiliserait au livrable 2 serait très bon en test et inutilisable avant la sortie.

### 5.2 Accord entre le public et la critique

**Question.** Le public et la critique jugent-ils les films de la même façon ? (tous les films ; de 10 773 à 21 135 films par paire de notes ; nuage de points : 11 053 films qui ont un Metascore et une note IMDb)

![Figure 5.11 — Accord entre le public et la critique](../figures/analysis/11_accord_public_critiques.png)

*Figure 5.11 : Gauche : corrélations de Spearman entre les quatre notes. Droite : Metascore et note IMDb des 11 053 films qui ont les deux.*

- Les deux mesures de la critique se recoupent presque entièrement : rho = 0,912 entre Metascore et Rotten Tomatoes (10 773 films). Les deux notes du public aussi, un peu moins : rho = 0,777 entre note IMDb et note TMDB (21 135 films).
- Entre public et critique, l'accord est net mais imparfait : rho = 0,710 entre Metascore et note IMDb, 0,711 entre Rotten Tomatoes et note IMDb. Le nuage forme une bande montante assez large : à Metascore égal, la note IMDb varie de plusieurs points.
- La note TMDB s'accorde moins avec la critique (0,577 avec le Metascore, 0,599 avec Rotten Tomatoes) que la note IMDb. Hypothèse : elle repose sur beaucoup moins de votes par film (médiane de 113 votes TMDB contre 5 277 votes IMDb).
- Conséquence : Metascore et Rotten Tomatoes apportent presque la même information ; pour décrire les films, un seul des deux suffit.

### 5.3 Notes de la critique manquantes

**Question.** Quels films ont une note de la critique, et cela fausse-t-il les comparaisons ? (tous les films, N = 22 922, et films avec `class`, N = 10 810 ; couverture par décile de budget sur les films avec `class`)

![Figure 5.12 — Couverture des notes de la critique selon le budget](../figures/analysis/12_couverture_critiques_par_budget.png)

*Figure 5.12 : Part des films avec class qui ont un Metascore ou un score Rotten Tomatoes, par décile de budget (N = 10 810).*

| Indicateur | Valeur | Films |
| --- | ---: | ---: |
| Metascore renseigné, tous les films (%) | 48,2 | 22 922 |
| Metascore renseigné, films avec class (%) | 67,6 | 10 810 |
| Rotten Tomatoes renseigné, tous les films (%) | 59,5 | 22 922 |
| Rotten Tomatoes renseigné, films avec class (%) | 77,8 | 10 810 |
| taux de succès avec Metascore (%) | 45,0 (IC à 95 % : 43,9 à 46,1) | 7 304 |
| taux de succès sans Metascore (%) | 34,8 (IC à 95 % : 33,2 à 36,4) | 3 506 |
| budget médian avec Metascore | 17,5 M$ | 7 304 |
| budget médian sans Metascore | 3,5 M$ | 3 506 |
| votes IMDb médians avec Metascore | 50 554 | 7 304 |
| votes IMDb médians sans Metascore | 2 722 | 3 460 |

*Couverture des notes de la critique et caractéristiques des films avec et sans Metascore (films avec class).*

- Le Metascore est connu pour 48,2 % des films et pour 67,6 % des films avec `class` ; Rotten Tomatoes pour 59,5 % et 77,8 %. Les films avec `class` sont mieux couverts, car ce sont des films plus connus.
- La couverture monte avec le budget : de 25,5 % (Metascore) et 32,7 % (Rotten Tomatoes) dans le premier décile de budget à 97,3 % et 99,1 % dans le dernier. Les films avec un Metascore ont un budget médian de 17,5 M$ et 50 554 votes IMDb médians, contre 3,5 M$ et 2 722 votes pour les autres.
- Les films avec un Metascore réussissent plus souvent (45,0 %, 7 304 films) que les autres (34,8 %, 3 506 films ; V = 0,097). Les manquants **ne sont donc pas dus au hasard** : l'absence de note de la critique signale un petit film, peu vu, qui réussit moins.
- Conséquence : toute moyenne ou comparaison de Metascore ou de Rotten Tomatoes porte sur les films connus, pas sur l'ensemble. Ces notes sont de plus connues après la sortie : elles ne servent ici qu'à décrire.

## 6. Contrôle du budget

**Question.** Les liens trouvés pour les genres, la saga et la classification d'âge tiennent-ils à budget comparable, ou viennent-ils du budget ? Le budget est un facteur de confusion possible : il est lié au succès (en U, section 4.2) et il diffère selon les catégories. On compare donc le taux de succès de chaque catégorie à celui des autres films **à l'intérieur de chaque tercile de budget** (films avec `class`, N = 10 810 ; T1 : jusqu'à 5 M$, 3 671 films ; T2 : de 5 M$ à 20 M$, 3 703 films ; T3 : de 20 M$ à 490 M$, 3 436 films). Catégories contrôlées : les 16 genres qui ont au moins 300 films avec `class`, la saga, et les classifications G, PG, PG-13 et R (NC-17 a trop peu de films).

**Règle de lecture.** L'écart est le taux de succès de la catégorie moins celui des autres films, en points de pourcentage. L'écart ajusté est la moyenne des écarts des trois terciles, pondérée par le nombre de films de la catégorie dans chaque tercile : c'est l'écart à budget comparable. Verdict : « s'inverse » si l'écart change de sens d'au moins 2 points dans un tercile ; « tient » sinon, si l'écart ajusté garde au moins les trois quarts de l'écart brut ; « s'atténue » dans les autres cas ; « lien faible au départ » si l'écart brut fait moins de 2 points.

![Figure 5.13 — Écarts de taux de succès par tercile de budget](../figures/analysis/13_controle_budget_terciles.png)

*Figure 5.13 : Écart de taux de succès entre chaque catégorie et le reste des films, tous budgets confondus et dans chaque tercile de budget, avec le verdict (N = 10 810).*

| Catégorie | Écart brut | T1 | T2 | T3 | Écart ajusté | Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| saga | +34,0 | +27,8 | +32,0 | +40,1 | +34,3 | tient |
| classé PG-13 | +7,9 | +10,3 | +10,7 | +4,2 | +7,1 | tient |
| horreur | +6,9 | +2,7 | +13,0 | +8,0 | +7,3 | tient |
| classé G | +6,7 | −3,7 | +2,6 | +13,0 | +6,5 | s'inverse dans T1 |
| comédie | +6,0 | +8,5 | +5,4 | +4,6 | +6,1 | tient |
| aventure | +5,9 | +1,9 | −3,7 | +11,7 | +6,1 | s'inverse dans T2 |
| classé PG | +5,4 | +7,3 | +1,8 | +7,9 | +5,5 | tient |
| animation | +5,3 | −7,0 | −5,6 | +15,2 | +4,7 | s'inverse dans T1, T2 |
| famille | +4,2 | +0,5 | +7,9 | +3,2 | +4,1 | tient |
| romance | +3,0 | +9,3 | +2,3 | −1,9 | +3,4 | tient |
| action | +2,7 | +2,8 | −0,4 | +3,5 | +2,2 | tient |
| thriller | +1,7 | −0,7 | +0,8 | +5,0 | +1,6 | lien faible au départ (écart brut < 2 points) |
| mystère | +1,1 | +1,4 | +1,6 | +1,3 | +1,5 | lien faible au départ (écart brut < 2 points) |
| science-fiction | +0,9 | −3,0 | −4,3 | +4,3 | +0,3 | lien faible au départ (écart brut < 2 points) |
| musique | +0,8 | +4,9 | +2,1 | −3,0 | +1,8 | lien faible au départ (écart brut < 2 points) |
| fantastique | −1,9 | −4,9 | −8,8 | +4,2 | −2,2 | lien faible au départ (écart brut < 2 points) |
| policier | −5,9 | −5,9 | −4,3 | −6,9 | −5,6 | tient |
| drame | −8,6 | −3,2 | −4,9 | −16,3 | −7,3 | tient |
| biographie | −9,6 | −8,5 | −2,7 | −16,6 | −9,2 | tient |
| classé R | −10,4 | −10,5 | −9,5 | −11,2 | −10,3 | tient |
| histoire | −15,4 | −5,2 | −12,8 | −24,4 | −15,1 | tient |

*Écart de taux de succès entre la catégorie et les autres films, en points, tous budgets confondus (brut), par tercile de budget et à budget comparable (ajusté) ; films avec class, N = 10 810. Effectifs et intervalles de confiance de chaque case : `reports/tables/analysis/15_controle_budget_terciles.csv`.*

- **La plupart des liens tiennent.** Pour chaque catégorie, l'écart ajusté reste proche de l'écart brut ; la plus grande différence concerne le drame (−8,6 points brut, −7,3 ajusté). Aucun lien ne s'atténue. Le budget n'explique donc pas les différences entre genres, saga et classifications. L'horreur, par exemple, ne réussit pas seulement parce qu'elle coûte peu : elle garde +7,3 points à budget comparable, et son avance est la plus forte dans le tercile moyen (+13,0 points).
- **Saga** : +27,8, +32,0 et +40,1 points selon le tercile. C'est le lien le plus net de l'analyse, et il grandit avec le budget ; il comprend la part mécanique décrite en 3.3 (premiers films rangés dans une saga après leur succès).
- **Classé R** : −10,5, −9,5 et −11,2 points : le désavantage est le même quel que soit le budget.
- **Drame, histoire et biographie** gardent un désavantage dans chaque tercile, surtout marqué pour les gros budgets (drame : −3,2 points dans T1 contre −16,3 dans T3 ; histoire : −5,2 contre −24,4 ; biographie : −8,5 contre −16,6). Un drame historique coûteux est un pari risqué.
- **L'animation et l'aventure ne réussissent que dans les gros budgets.** L'animation est à +15,2 points dans T3 (59,0 % de succès, 329 films) mais sous les autres films dans T1 et T2 (−7,0 et −5,6 points) ; l'aventure est à +11,7 points dans T3 et à −3,7 dans T2. Leur avantage global vient des grandes productions (grands studios d'animation, superproductions), pas du genre lui-même. Dans T1 et T2, les intervalles de confiance de l'animation chevauchent ceux des autres films : l'inversion n'est pas certaine, mais l'avantage n'y existe pas.
- **Classé G** s'inverse dans T1, mais avec 34 films seulement dans ce tercile : ce n'est pas interprétable.
- Limites : les terciles restent larges (T3 va de 20 M$ à 490 M$), d'autres facteurs de confusion existent (année, langue), et cette lecture reste descriptive : elle ne remplace pas un modèle.

## 7. Classement des variables connues avant la sortie

**Question.** Quelles variables connues avant la sortie sont le plus liées au succès ? (films avec `class`, N = 10 810.) À gauche, les variables numériques classées par max(AUC, 1 − AUC), qui mesure un lien monotone, avec le sens du lien. À droite, les variables catégorielles classées par le V de Cramér ; les variables numériques y figurent aussi, découpées en déciles, pour mesurer un lien de forme quelconque. Les deux échelles ne sont pas comparables. Les recettes et le ROI sont exclus, puisque `class` en est calculée.

![Figure 5.14 — Classement des variables connues avant la sortie](../figures/analysis/14_classement_variables_avant_sortie.png)

*Figure 5.14 : Gauche : max(AUC, 1 − AUC) des variables numériques. Droite : V de Cramér des variables catégorielles et des variables numériques en déciles (N = 10 810).*

- **Aucune variable ne sépare fortement les succès des échecs.** Le lien le plus fort, la saga (V = 0,289), reste juste sous un lien moyen, et il est en partie mécanique (section 3.3) ; tous les autres sont faibles.
- Ordre des liens : saga (0,289), budget en déciles (0,159), langue originale (0,144), durée en déciles (0,114), mois de sortie (0,111), classification d'âge (0,106), puis le drame (0,087), l'année en déciles (0,078) et les autres genres (0,061 au plus).
- **La forme du lien compte** : mesuré par l'AUC, le budget ne montre presque rien (0,507) ; découpé en déciles, il devient le deuxième lien (0,159), à cause du U de la section 4.2. La durée est la seule variable numérique avec un lien monotone notable (AUC = 0,553 : plus un film est long, plus il réussit souvent).
- Avec 10 catégories, le V de Cramér reste un peu au-dessus de 0 même sans lien réel : des valeurs proches (0,106 et 0,114, par exemple) ne permettent pas de départager deux variables.
- Pour le livrable 2 : réunies, ces variables devraient faire mieux que la classe majoritaire, mais probablement de peu. Les gains viendront plutôt de nouvelles variables connues avant la sortie (historique du réalisateur ou du studio, données de « hype » avant la sortie), hors du périmètre de cette analyse.

## 8. Synthèse

- **Les données.** 22 922 films sortis de 1980 à 2024 ; 10 810 (47,2 %) ont une `class`, avec 41,7 % de succès (4 505 films). Budget, recettes, votes et ROI sont très asymétriques (la moyenne du budget vaut 2,6 fois sa médiane, celle des recettes 10,2 fois) : on les lit en médiane et sur une échelle logarithmique.
- **Ce qui va avec le succès, parmi les variables connues avant la sortie.** Appartenir à une saga (68,0 % de succès contre 34,0 %, V = 0,289), un lien en partie mécanique, car le premier film d'une série n'est rangé dans une saga qu'après son succès ; un budget aux extrêmes (55,2 % dans le premier décile, 57,9 % dans le dernier, entre 35,5 % et 38,4 % du troisième au huitième ; V = 0,159 en déciles alors que l'AUC du budget vaut 0,507) ; la langue originale (français 20,6 %, coréen 64,9 % ; V = 0,144) ; une sortie en juin, juillet ou décembre (V = 0,111) ; une classification autre que R (R : 37,3 % ; V = 0,106) ; une durée plus longue (AUC = 0,553). Les genres pèsent peu (V de 0,087 au plus) : histoire, guerre, biographie et drame réussissent moins, horreur et comédie un peu plus.
- **À budget comparable, ces liens tiennent** : saga (de +27,8 à +40,1 points selon le tercile de budget), classé R (de −9,5 à −11,2 points), horreur, comédie, drame. Seules l'animation et l'aventure changent : leur avantage n'existe que pour les budgets de plus de 20 M$.
- **Après la sortie**, le succès se lit dans l'audience (votes IMDb : AUC = 0,688), moins dans les notes du public (note IMDb : 0,635) et encore moins dans la critique (Metascore : 0,582). Ces variables sont des conséquences du succès, pas des causes.
- **Limites.** Les films avec `class` ne sont pas représentatifs : 70,7 % sont en anglais contre 56,3 % de tous les films, 65,1 % sont produits aux États-Unis contre 50,9 %, 1,6 % sont des documentaires contre 6,7 % (tableau 4.7 du chapitre 4). Les montants ne sont pas corrigés de l'inflation. Un film compte dans chacun de ses genres. Les notes de la critique manquent surtout pour les petits films (Metascore connu pour 25,5 % du premier décile de budget, 97,3 % du dernier), qui réussissent moins (34,8 % de succès sans Metascore, 45,0 % avec). Les années 2020 et 2021 (28,7 % et 29,1 % de succès) et les années suivantes sont atypiques.
- **Pour le livrable 2.** Variables à tester : un indicateur de suite (film précédent de la même saga sorti avant lui) à la place de `in_collection`, budget sous une forme non linéaire, langue, mois, classification d'âge, durée et quelques genres (drame, histoire, comédie). Variables interdites : recettes, ROI, notes, votes, popularité, Metascore, Rotten Tomatoes, prix et nominations (`LEAKAGE_COLUMNS`), ainsi que les variables de provenance comme `n_sources`. Le signal des variables autorisées est modeste : sans nouvelles variables, un modèle risque de faire à peine mieux que la classe majoritaire (58,3 % d'échecs).
- Le chapitre 6 cherche, sans utiliser `class`, des groupes de films au profil semblable, puis compare leur taux de succès.

## Reproductibilité

- Notebook : `notebooks/04_descriptive_analysis.ipynb`, exécuté de haut en bas (*Restart & Run All*), ou `jupyter nbconvert --to notebook --execute --inplace notebooks/04_descriptive_analysis.ipynb` depuis la racine du dépôt. Le calcul ne fait aucun tirage aléatoire : il redonne exactement les mêmes chiffres.
- Données : `data/processed/movies_clean.csv` (dataset propre final, commit `739816c`), lu par `io.load_dataset("clean")`.
- Sorties : figures dans `reports/figures/analysis/`, tableaux dans `reports/tables/analysis/`. Chaque chiffre cité vient d'un de ces tableaux ou de `00_chiffres_cles.csv`.
