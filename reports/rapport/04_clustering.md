# 6. Clustering

> Responsable : P5. Notebook : `notebooks/05_clustering.ipynb` (`RANDOM_STATE = 42`). Figures : `reports/figures/clustering/`.

**Question.** Les films forment-ils des groupes naturels selon leur profil (budget, durée, popularité, note), et ces groupes diffèrent-ils par leur taux de succès ? Le clustering est une méthode **non supervisée** : la cible `class` n'est jamais donnée à l'algorithme. On ne s'en sert qu'à la fin, pour comparer les groupes.

**Données.** Dataset propre final de P3 (`data/processed/movies_clean.csv`, 22 922 films, 58 colonnes dont les variables OMDb, 1980-2024, 10 810 films avec `class`).

---

## 1. Variables retenues et préparation

### 1.1 Les cinq variables

| Variable | Rôle | Films renseignés |
| --- | --- | --- |
| Budget (USD) | envergure de la production | 58 % |
| Année de sortie | époque | 100 % |
| Durée (minutes) | format du film | 100 % |
| Note IMDb | accueil critique et public | 98 % |
| Nombre de votes IMDb | popularité | 98 % |

**Les recettes ne sont pas une variable du clustering.** `class` vaut 1 si recettes ÷ budget ≥ 2 : donner à la fois le budget et les recettes à l'algorithme lui fournirait de quoi reconstituer la cible, et le lien trouvé ensuite entre groupes et succès serait en partie mécanique. `class` et le ROI sont exclus pour la même raison. Les recettes servent seulement à **filtrer** la population (films dont `class` existe) et à **décrire** les groupes. Une variante qui les inclut est présentée en 5.5.

Les variables de Wikidata (grand studio, franchise, adaptation, Oscars, pages Wikipédia) sont trop peu renseignées (moins de 40 % des films retenus). Celles d'OMDb (Metascore, Rotten Tomatoes, prix, classification d'âge) ont une meilleure couverture, mais les exiger ensemble ferait tomber l'échantillon à 6 700 films ; Metascore et Rotten Tomatoes sont très corrélés à la note IMDb (0,73) et, comme elle, ne sont connus qu'après la sortie. Toutes ces variables servent à **décrire** les groupes une fois formés (sections 5.3 et 5.4).

### 1.2 Films retenus

Seuls les films **renseignés sur les cinq variables et dont les recettes sont connues** sont gardés : **10 763 films** sur 22 922. Les valeurs manquantes ne sont pas remplacées, pour ne pas créer de groupes artificiels. La perte vient surtout du budget (connu pour 58 % des films seulement) et des recettes.

Parmi les 10 810 films qui ont une `class`, 47 sont écartés parce qu'une des cinq variables leur manque. Aucun des films retenus n'a une durée imputée par P3.

### 1.3 Transformations

- **Logarithme** (`log1p`) du budget et du nombre de votes. Ces variables sont très asymétriques (asymétrie de 3,7 pour le budget et 8,0 pour les votes) : sans le logarithme, quelques superproductions dominent toutes les distances.
- **Standardisation** (moyenne 0, écart-type 1) de toutes les variables : K-means mesure des distances, et des dollars, des minutes et des années ne sont pas comparables.

---

## 2. K-means : choix du nombre de groupes

On a calculé K-means pour k = 2 à 10 (`n_init = 10`), avec la méthode du coude et le score de silhouette.

![Figure 6.1 — Méthode du coude et silhouette](../figures/clustering/kmeans_choice_k.png)

L'inertie décroît régulièrement, **sans coude net**. La silhouette est maximale pour k = 2, mais ce découpage sépare seulement deux familles (3,3 M$ de budget et 4 000 votes contre 20 M$ et 65 000 votes) et n'apprend rien. Les candidats ont donc été comparés sur trois critères supplémentaires : la **stabilité** (indice de Rand ajusté, ARI, entre quatre initialisations différentes), la taille du plus petit groupe et la lecture des profils.

| k | Silhouette | Stabilité (ARI minimal) | Plus petit groupe |
| --- | --- | --- | --- |
| 2 | 0,22 | 1,00 | 41 % |
| 3 | 0,20 | 0,99 | 28 % |
| 4 | 0,20 | 0,94 | 20 % |
| **5** | **0,20** | **0,96** | **15 %** |
| 6 | 0,20 | 0,95 | 10 % |

De k = 3 à k = 6, les silhouettes sont identiques et tous les k sont stables : le choix repose sur l'**interprétabilité**.

- **k = 3** fusionne les micro-budgets et 71 % des films mal notés dans un même groupe (budget 2 M$, 32 % de succès) : il cache les films mal notés, qui ont pourtant le taux de succès le plus bas.
- **k = 4** répartit les films mal notés entre les micro-budgets (51 %) et les productions moyennes (41 %).
- **k = 6** coupe les films longs et bien notés en deux (44 % et 55 %) pour créer un groupe de grandes productions (50 M$, 63 % de succès), et son plus petit groupe est plus petit (10 %).
- **k = 5** donne cinq groupes, chacun avec un profil distinct. C'est le choix retenu.

Une silhouette d'environ 0,20 est faible : **les groupes se chevauchent**. Les films forment plutôt un continuum que des familles nettement séparées. Les groupes sont des résumés utiles de profils, pas des catégories étanches.

---

## 3. CAH : dendrogramme et comparaison avec K-means

La classification ascendante hiérarchique (méthode de Ward, qui minimise la variance interne comme K-means) a été calculée sur **tous** les films : 58 millions de distances entre paires, quelques secondes de calcul. Un premier essai sur des échantillons de 3 000 films donnait un nombre de groupes suggéré qui changeait d'un tirage à l'autre (3 ou 5) ; il a été abandonné.

![Figure 6.2 — Dendrogramme de la CAH](../figures/clustering/cah_dendrogram.png)

L'écart de hauteur entre deux coupures mesure le caractère « naturel » d'un nombre de groupes :

| Nombre de groupes | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- |
| Écart de hauteur | 26,5 | 20,7 | 13,3 | **17,6** | 8,0 |

La séparation en 2 groupes est la plus nette, suivie de 3 groupes et de **5 groupes, qui est un pic local** (4 groupes : 13,3 ; 6 groupes : 8,0). Le dendrogramme est donc **compatible avec k = 5** sans l'imposer.

**Ce classement n'est pas stable.** Sur la version précédente du dataset de P3 (un film de moins), les écarts étaient 33,9 pour 2 groupes, 17,3 pour 3, 4,4 pour 4 et **26,2 pour 5** ; sur trois sous-échantillons aléatoires de 80 % des films, le plus grand écart change de nombre de groupes d'un tirage à l'autre. Il ne faut pas lire un nombre de groupes « naturel » dans ce dendrogramme : la CAH sert ici de **comparaison**, pas de critère de choix.

**Accord avec K-means.** ARI = **0,34** : accord faible. Les films anciens sont les mieux retrouvés (77 % dans un même groupe de la CAH), puis les micro-budgets (68 %). Les productions moyennes à grandes (56 % et 32 %), les films longs et bien notés (60 % et 37 %) et les films mal notés (53 % et 38 %) sont chacun répartis sur deux groupes de la CAH. La frontière entre ces groupes dépend de la méthode, ce qui est cohérent avec la faible silhouette.

---

## 4. ACP : visualisation en 2D

L'analyse en composantes principales projette les cinq variables sur deux axes. Elle sert uniquement à **visualiser** : les groupes sont calculés sur les cinq variables, pas sur ces deux axes.

![Figure 6.3 — ACP : groupes et cercle des corrélations](../figures/clustering/pca_clusters.png)

Les numéros de la figure correspondent aux groupes suivants : **0** films longs et bien notés, **1** films mal notés, **2** films anciens, **3** productions moyennes à grandes, **4** micro-budgets.

Les deux premiers axes conservent **61 %** de l'information (39 % et 22 %).

| Variable | Axe 1 | Axe 2 |
| --- | --- | --- |
| Nombre de votes | **0,87** | −0,27 |
| Budget | **0,75** | −0,40 |
| Note IMDb | 0,59 | 0,42 |
| Durée | 0,52 | **0,60** |
| Année | −0,04 | **0,59** |

- **Axe 1 : envergure et popularité.** Votes et budget sont corrélés entre eux ; la note et la durée y contribuent aussi. Les productions moyennes à grandes et les films longs et bien notés sont à droite, les micro-budgets à gauche.
- **Axe 2 : année et durée.** Les films récents et longs sont en haut, les films anciens en bas.
- Il y a beaucoup de recouvrement entre groupes sur ce plan, en cohérence avec la silhouette de 0,20.

---

## 5. Interprétation des groupes et lien avec `class`

### 5.1 Profil de chaque groupe (valeurs médianes)

Les recettes n'ont pas servi à former les groupes ; elles figurent ici pour les décrire.

| Groupe | Films | Budget | Recettes | Année | Durée | Note | Votes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Micro-budgets** | 1 635 | 0,7 M$ | 0,7 M$ | 2012 | 100 min | 6,5 | 1 205 |
| **Productions moyennes à grandes** | 3 476 | 21 M$ | 37 M$ | 2012 | 104 min | 6,4 | 67 186 |
| **Films anciens** | 2 388 | 11 M$ | 14 M$ | 1991 | 101 min | 6,4 | 21 640 |
| **Films mal notés** | 1 578 | 7 M$ | 4,1 M$ | 2011 | 95 min | **4,8** | 4 591 |
| **Films longs et bien notés** | 1 686 | 23 M$ | 40 M$ | 2010 | **137 min** | **7,3** | 82 604 |

### 5.2 Lien avec la réussite (`class`)

`class` vaut 1 si les recettes valent au moins deux fois le budget (ROI ≥ 2), 0 sinon.

![Figure 6.4 — Taux de succès par groupe](../figures/clustering/success_rate_by_cluster.png)

| Groupe | Taux de succès |
| --- | --- |
| Films longs et bien notés | **56,5 %** |
| Productions moyennes à grandes | 45 % |
| Micro-budgets | 40 % |
| Films anciens | 40 % |
| Films mal notés | **23 %** |
| *Tous les films* | *42 %* |

Le test du χ² rejette l'indépendance entre groupe et succès (χ² = 393 pour 4 degrés de liberté, p ≈ 10⁻⁸³). Avec plus de 10 000 films, presque toute différence est significative ; c'est donc la **force** du lien qui compte : le V de Cramér vaut **0,19**, un lien **faible à modéré**. Comme les recettes n'ont pas servi à former les groupes, ce lien n'est pas mécanique.

Ce qui sépare les groupes, c'est surtout la **note**, pas le budget :
- les films mal notés (7 M$) réussissent presque deux fois moins que les micro-budgets (0,7 M$) : 23 % contre 40 % ;
- les films longs et bien notés ont un budget voisin de celui des productions moyennes à grandes (23 M$ contre 21 M$) mais réussissent nettement mieux (56,5 % contre 45 %).

### 5.3 Description par des variables non utilisées (Wikidata)

Ces variables n'ont pas servi à former les groupes : elles les décrivent de façon indépendante.

| Groupe | Grand studio | Franchise | Adaptation | Suite | Oscars (moyenne par film) | Couverture Wikidata |
| --- | --- | --- | --- | --- | --- | --- |
| Micro-budgets | 11 % | 3 % | 7 % | 5 % | 0,00 | 16 % |
| Productions moyennes à grandes | 50 % | 21 % | 34 % | 16 % | 0,05 | 48 % |
| Films anciens | **52 %** | 17 % | 27 % | 11 % | 0,09 | 43 % |
| Films mal notés | 33 % | 10 % | 25 % | 19 % | 0,00 | 22 % |
| Films longs et bien notés | 49 % | **23 %** | **48 %** | 17 % | **0,38** | 51 % |

Les micro-budgets sont presque absents des grands studios et des franchises. Les films longs et bien notés comptent beaucoup d'adaptations et concentrent les Oscars (0,38 par film, contre 0,05 pour les productions moyennes à grandes) ; les films mal notés et les micro-budgets n'en ont aucun.

**Limite :** la couverture de Wikidata varie fortement selon les groupes (51 % des films longs et bien notés, 16 % des micro-budgets). Les pourcentages des petits groupes reposent sur peu de films.

### 5.4 Description par les données OMDb

Metascore, Rotten Tomatoes, prix et classification d'âge (colonnes ajoutées par P3 à partir d'OMDb) décrivent aussi les groupes sans les avoir formés.

| Groupe | Metascore (médiane) | Rotten Tomatoes (médiane) | Prix gagnés (moyenne) | Nominations (moyenne) | Classé R | Couverture du Metascore |
| --- | --- | --- | --- | --- | --- | --- |
| Micro-budgets | 65,5 | 79 | 4,3 | 6,3 | 56 % | **25 %** |
| Productions moyennes à grandes | 55 | 59 | 6,9 | 16,6 | 47 % | 92 % |
| Films anciens | 55 | 57 | 3,3 | 5,4 | 55 % | 75 % |
| Films mal notés | **34,5** | **21** | **1,3** | 3,0 | 46 % | 44 % |
| Films longs et bien notés | 67 | 77 | **19,6** | **37,3** | 52 % | 71 % |

Les films mal notés ont les pires avis de la critique et presque aucun prix ; les films longs et bien notés ont de très bons avis et de loin le plus de prix. Ces résultats **confirment** les profils.

**Limite :** la couverture du Metascore est de 92 % pour les productions moyennes à grandes mais de 25 % pour les micro-budgets : seuls les films connus ont des critiques. Le Metascore de 65,5 des micro-budgets décrit les rares films critiqués, pas tout le groupe. Les prix sont moyennés sur les films pour lesquels OMDb en indique, et ces variables ne sont connues qu'après la sortie.

### 5.5 Variante : clustering avec les recettes

Pour mesurer ce que changent les recettes, le clustering a été refait **en les ajoutant** aux cinq variables (k = 5, log + standardisation). Les groupes obtenus recoupent en partie ceux de la version principale (ARI = 0,42, silhouette 0,19).

| Groupe (avec recettes) | Films | Budget | Recettes | Note | Succès |
| --- | --- | --- | --- | --- | --- |
| Micro-budgets peu vus | 1 803 | 1,0 M$ | 0,3 M$ | 6,0 | 25 % |
| Grandes productions | 2 672 | 44 M$ | 118 M$ | 6,8 | **65,5 %** |
| Films anciens à budget moyen | 2 277 | 10 M$ | 13 M$ | 6,4 | 39 % |
| Films récents mal notés | 2 620 | 12 M$ | 10 M$ | 5,7 | 29 % |
| Films longs et bien notés | 1 391 | 5,6 M$ | 7,8 M$ | 7,0 | 46 % |

- Le lien avec `class` **monte** : V de Cramér de 0,19 à **0,31**.
- Cette hausse est en grande partie **mécanique** : les grandes productions sont regroupées parce qu'elles ont de fortes recettes, et ce sont elles qui réussissent (65,5 %) ; les micro-budgets, regroupés avec les films qui rapportent peu, tombent à 25 %.
- La version principale (sans recettes) est donc la plus honnête : **V = 0,19 est l'estimation sans fuite de la cible, V = 0,31 une borne haute.**

---

## 6. Limites

- **Représentativité.** Les films avec un budget et des recettes connus sont surtout américains et connus : 71 % sont en anglais, contre 56 % pour l'ensemble des films. Les conclusions valent **pour les films dont le budget est connu**, pas pour tous les films.
- **Groupes qui se chevauchent.** Silhouette faible (0,20) et accord faible entre K-means et CAH (ARI = 0,34) : les frontières entre groupes sont floues.
- **Lien faible à modéré.** V = 0,19 sans les recettes : le profil d'un film explique peu sa réussite financière ; il vient surtout de la note.
- **Choix de k.** Il repose sur l'interprétabilité. Le dendrogramme est compatible avec k = 5 mais son classement change avec un écart minime des données (section 3) : la CAH ne sert ici qu'à comparer, pas à choisir k.
- **Variables post-sortie.** La note et le nombre de votes ne sont connus qu'après la sortie : ils décrivent le succès, mais ne peuvent pas servir à le prédire.
- **Wikidata et OMDb.** Couverture inégale selon les groupes (sections 5.3 et 5.4).
- **Dépendance au nettoyage.** Les chiffres correspondent à la version finale de P3 (avec OMDb, commit `6519423`). Le passage de la version précédente (sans OMDb) à celle-ci a changé un film et quelques durées ; le classement du dendrogramme a changé, pas les profils de K-means. Le notebook se relance en un clic.

## 7. Conclusion et suite

Les films se répartissent en **cinq profils** lisibles : micro-budgets, productions moyennes à grandes, films anciens, films mal notés, films longs et bien notés. Leur taux de succès varie de **23 % à 56,5 %**, avec un lien faible à modéré (V = 0,19) qui n'est pas mécanique puisque les recettes ne servent pas au regroupement. Il vient surtout de la note : les films mal notés réussissent deux fois moins que les films bien notés. En ajoutant les recettes, le lien monte à V = 0,31, mais il est alors en grande partie artificiel.

**Pour le livrable 2** (prédire `class` avant la sortie) : parmi les cinq variables du clustering, seuls le budget, l'année et la durée sont connus **avant** la sortie. La note et le nombre de votes ne le sont qu'après : ils décrivent le succès, mais ne peuvent pas servir à le prédire (fuite de données). Le budget seul sépare peu : les micro-budgets (0,7 M$) réussissent à 40 %, les productions moyennes à grandes (21 M$) à 45 %. Les variables connues avant la sortie portent donc un signal **modeste**. Il faudra tester en priorité les données de « hype » collectées avant la sortie (bandes-annonces YouTube, recherches Google, pages Wikipédia) et l'historique des équipes (studio, franchise, adaptation, réalisateur et acteurs).

## Reproductibilité

- Notebook : `notebooks/05_clustering.ipynb` (Restart & Run All), graine `RANDOM_STATE = 42`.
- Entrée : `data/processed/movies_clean.csv` (version finale de P3 avec OMDb, 58 colonnes, commit `6519423` de la branche `p3-preparation`) ; description Wikidata : `data/interim/wikidata_films.csv` (P5).
- Sorties : `reports/figures/clustering/` (`kmeans_choice_k.png`, `cah_dendrogram.png`, `pca_clusters.png`, `success_rate_by_cluster.png`).
