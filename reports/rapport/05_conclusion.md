# 7. Conclusion

> Responsable : P1.

## 1. Ce que l'on retient

**Un jeu de données multi-sources, préparé et documenté.** Cinq sources (IMDb, TMDB, Wikidata, deux datasets Kaggle, OMDb) ont été collectées et reliées par l'identifiant IMDb. La fusion compte 25 758 films et 127 colonnes. Après préparation, le dataset contient **22 922 films** sortis de 1980 à 2024 et **58 variables**. **10 810 films** y ont une `class`, soit deux fois plus que le meilleur dataset Kaggle seul (5 375 films avec budget et recettes). Chaque étape est reproductible et tracée : fiches de source, trace de la fusion, journal de nettoyage, dictionnaire des variables.

**Une cible définie avec un sens métier.** Un film est un succès si ses recettes mondiales valent au moins deux fois son budget. Ce seuil tient compte du marketing et de la part des salles. Il donne des classes peu déséquilibrées (41,7 % de succès) et une classe stable d'une source à l'autre : elle est la même dans Kaggle et TMDB pour 96,8 % des films communs.

**Les montants sont le point faible des données.** Les sources se contredisent sur le budget (6,5 à 14,1 % de désaccords) et sur les recettes, notent « 0 » pour « inconnu », confondent parfois recettes mondiales et américaines, et contiennent des erreurs de saisie (budgets de quelques dollars, budget recopié dans les recettes, ROI pile sur 100). Chaque problème a reçu une règle justifiée et vérifiée sur des films connus (chapitre 4). Sans ces règles, une partie des classes aurait été fausse, dans les deux sens.

**Ce que montre l'analyse descriptive (chapitre 5).**

- **Aucune variable connue avant la sortie ne sépare fortement les succès des échecs.** Le lien le plus fort est l'appartenance à une saga (68,0 % de succès contre 34,0 %, V de Cramér de 0,289), mais il est en partie mécanique : le premier film d'une série n'est rangé dans une saga qu'après son succès.
- **Le budget a un lien en U.** Les plus petits budgets réussissent dans 55,2 % des cas et les plus gros dans 57,9 %, contre 35,5 à 38,4 % au milieu. Mesuré comme un lien croissant (AUC de 0,507), le budget ne montre presque rien : il devra entrer dans un modèle sous une forme non linéaire.
- **D'autres liens sont faibles mais nets** : la langue originale (V de 0,144), le mois de sortie (été et décembre au-dessus de la moyenne, septembre et octobre en dessous), la classification d'âge (37,3 % de succès pour les films classés R) et la durée (AUC de 0,553). Les genres pèsent peu : histoire, guerre, biographie et drame réussissent moins, horreur et comédie un peu plus. À budget comparable, ces liens tiennent, sauf pour l'animation et l'aventure, dont l'avantage n'existe que pour les budgets de plus de 20 M$.
- **Après la sortie, le succès se lit surtout dans l'audience** (votes IMDb : AUC de 0,688), moins dans les notes du public et encore moins dans la critique (Metascore : 0,582). Ces variables sont des conséquences du succès, pas des causes.
- **Les années 2020 et 2021 sont atypiques** (28,7 % et 29,1 % de succès), probablement à cause de la fermeture des salles pendant la pandémie.

**Ce que montre le clustering.** Les films se répartissent en cinq profils : micro-budgets, productions moyennes à grandes, films anciens, films mal notés, films longs et bien notés. Leur taux de succès va de 23 % à 56,5 %, mais les groupes se chevauchent (silhouette de 0,20) et le lien avec `class` reste faible à modéré (V de Cramér de 0,19). Ce lien vient surtout de la note du public, qui n'est connue qu'après la sortie. Le budget seul sépare peu les films qui réussissent de ceux qui échouent.

**Deux signaux de plus, relevés à la préparation.** Les films sortis en salle un an après leur première projection en festival réussissent beaucoup moins (24,4 % contre 42,5 %). Les suites réussissent plus souvent : 65,6 % de succès pour les films qui ont un film antérieur dans la même saga, contre 39,0 % pour les autres. Cette variable doit être mesurée avec les seuls films sortis avant, sinon elle révèle le succès qu'on cherche à prédire (chapitre 4, section 9).

## 2. Limites

- **Représentativité.** Les films qui ont une `class` sont surtout américains, anglophones et connus : 70,7 % sont en anglais, contre 56,3 % pour l'ensemble des films. Les conclusions sur `class` valent pour ces films.
- **Mesure du succès.** Les recettes ne comptent que les entrées en salle (ni vidéo, ni télévision, ni streaming). Les montants ne sont pas corrigés de l'inflation ; c'est sans effet sur le ROI, qui est un rapport. Le budget publié est parfois une estimation.
- **Erreurs résiduelles.** Quelques montants douteux restent, car rien ne permet de trancher : 221 films ont moins de 100 000 $ de recettes pour plus de 1 M$ de budget, et certains films de streaming mal renseignés restent comptés comme des échecs.
- **Variables connues après la sortie.** Les variables les plus liées au succès (notes, votes, critiques, prix) sont connues trop tard pour le prédire. Les variables connues avant la sortie dans le dataset actuel forment un socle limité.
- **Sources complémentaires partielles.** Les vues Wikipedia, les recherches Google et les bandes-annonces YouTube ne couvrent encore qu'une partie des films qui ont une `class` (1 389 à 4 677 films sur 10 810 selon la source).
- **Conditions d'utilisation.** Les conditions de l'API TMDB interdisent l'entraînement de modèles d'apprentissage automatique sur ses données. La question a été posée à l'enseignante avant le livrable 2.

## 3. Perspectives pour le livrable 2

Le livrable 2 devra prédire `class` **avant la sortie d'un film**. Un modèle utile doit faire nettement mieux que la prédiction de la classe majoritaire (« échec », 58,3 % des films), sans utiliser aucune variable connue après la sortie.

1. **Enrichir les variables connues avant la sortie.** Plusieurs ajouts sont prêts :
   - l'attente du public avant la sortie (vues Wikipedia, recherches Google, bandes-annonces YouTube), après la fin des collectes ;
   - l'historique des équipes (33 variables : succès passés du réalisateur, des scénaristes, des acteurs, des producteurs et de la saga, concurrence à la même date) ;
   - les indicateurs de Wikidata (suite, franchise, adaptation, grand studio) ;
   - l'écart entre première projection et sortie en salle.

   Ces données seront jointes à la fusion, puis préparées avec les mêmes règles.
2. **Écarter les variables qui trichent.** Il faudra retirer les variables connues après la sortie (liste `LEAKAGE_COLUMNS`) et les indicateurs liés à la notoriété (présence dans les sources). L'appartenance à une saga sera remplacée par un indicateur de suite calculé avant la sortie.
3. **Éviter toute fuite dans l'évaluation.** L'imputation, l'encodage et la normalisation seront ajustés sur l'échantillon d'entraînement seulement (`Pipeline` scikit-learn). Une évaluation sur les films les plus récents vérifiera que le modèle prédit bien des films qu'il n'a jamais vus, en tenant compte des années 2020 et 2021, atypiques.
4. **Comparer plusieurs modèles de classification** à la prédiction de la classe majoritaire, avec des mesures adaptées à des classes un peu déséquilibrées. Le budget y entrera sous une forme qui permet un effet non linéaire (classes de budget, arbres de décision). D'après le chapitre 5, les variables actuelles devraient faire mieux que la classe majoritaire, mais probablement de peu : les nouvelles variables du point 1 sont la principale piste de progrès.
