# 2. Données sources et compréhension des données

> Responsable : P2 (fusion, dictionnaire). Chaque source a été collectée par un membre et décrite dans sa fiche `data/raw/<source>/SOURCE.md`. Code : `src/movies/collect/` (collecte) et `src/movies/merge.py` (fusion). Trace complète de la fusion : `docs/merge_trace.md`.

## 1. Cinq sources reliées par l'identifiant IMDb

Pour calculer `class` (chapitre 1), il faut connaître le **budget** et les **recettes mondiales** d'un film. Aucune source gratuite ne donne ces deux montants pour beaucoup de films : seuls 11,8 % des films du dataset Kaggle les ont tous les deux. L'équipe a donc collecté cinq sources, une par membre, et les a reliées par l'**identifiant IMDb** (`tt` suivi d'au moins 7 chiffres), présent dans toutes.

| Source | Collectée par | Origine | Date de collecte | Lignes × colonnes | Films distincts | Films avec budget et recettes | Licence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| IMDb | P2 | Fichiers officiels publiés chaque jour par IMDb (datasets.imdbws.com) | 12–13/12/2026 | 763 460 × 20 | 763 460 | aucun (IMDb ne publie pas ces montants) | usage personnel et non commercial |
| TMDB | P3 | API TMDB v3 (`/discover/movie`, `/movie/{id}`) | 12/12/2026 | 24 700 × 31 | 21 861 | 12 829 | conditions de l'API : non commercial, attribution |
| Wikidata | P5 | Requêtes SPARQL (query.wikidata.org) | 13/12/2026 | 16 261 × 26 (une ligne par montant) | 10 498 | 3 115 (en dollars) | CC0 (domaine public) |
| Kaggle : *The Movies Dataset* | P1 | Dataset Kaggle (extraction TMDB de 2017) | 14/12/2026 | 45 466 × 24 | 45 416 | 5 375 | CC0 |
| Kaggle : *IMDB 5000 Movie Dataset* | P1 | Dataset Kaggle (pages IMDb de 2016) | 14/12/2026 | 5 043 × 28 | 4 919 | 3 790 (recettes des États-Unis seulement) | ODbL (base), DbCL (contenu) |
| OMDb | P4 | API OMDb, une requête par film de la fusion | 15–16/12/2026 | 25 749 × 32 | 25 749 | aucun (pas de budget ; recettes des États-Unis seulement) | CC BY-NC 4.0 |

*Tableau 2.1 : les sources collectées. « Films distincts » = films avec un identifiant IMDb valide, après suppression des doublons.*

Chaque source a un rôle :

- **IMDb** donne la liste de référence des films (763 460 titres de type « film »), avec genres, durée, équipe, note et votes. Le script télécharge les fichiers publiés par IMDb (2 Go compressés) et garde les titres de type `movie`.
- **TMDB** est la principale source de montants. La collecte demande, pour chaque année de 1970 à 2025, les films triés par recettes décroissantes, et s'arrête à la première page qui contient un film sans recettes. Elle récupère ainsi tous les films de TMDB dont les recettes sont renseignées (25 202 requêtes, 76 minutes, aucun échec). Elle apporte aussi la langue, les pays, les sociétés de production et l'appartenance à une saga.
- **Wikidata** apporte des budgets et des recettes indépendants de TMDB, ainsi que les prix et les distributeurs. Ses recettes peuvent être mondiales, limitées aux États-Unis ou sans zone précisée : la fusion garde les trois dans des colonnes séparées.
- **Kaggle** comprend deux datasets téléchargés sans modification. *The Movies Dataset* est une copie de TMDB datant de 2017 : elle complète TMDB pour les films dont la fiche a changé depuis. *IMDB 5000 Movie Dataset* apporte la classification d'âge et des recettes aux États-Unis.
- **OMDb** a été interrogée pour chacun des 25 758 films de la fusion (clé gratuite limitée à 1 000 requêtes par jour : la collecte a été partagée entre 4 membres avec 12 clés). Elle apporte la classification d'âge, les notes de la presse (Metascore, Rotten Tomatoes) et le résumé des prix.

Toutes les licences autorisent un usage académique non commercial. Les conditions de l'API TMDB (§1.C) interdisent cependant d'utiliser ses données pour entraîner une application d'apprentissage automatique. La question a été posée à l'enseignante pour le livrable 2.

Trois sources complémentaires, qui mesurent l'attente du public avant la sortie (Wikipedia, Google Trends, YouTube), sont présentées au chapitre 3. Elles ne font pas encore partie de la fusion.

## 2. Fusion

La fusion produit un fichier d'une ligne par film, `data/interim/movies_merged_v0.csv` (la « v0 »), à partir duquel la préparation (chapitre 4) travaille.

### 2.1 Nettoyage de la clé dans chaque source

L'identifiant IMDb est d'abord écrit au même format partout (`tt` + au moins 7 chiffres, fonction commune `movies.ids.normalize_imdb_id`). Les lignes sans identifiant ne peuvent pas être reliées aux autres sources ; elles sont écartées.

| Source | Lignes sans identifiant | Doublons retirés | Films gardés |
| --- | --- | --- | --- |
| TMDB | 2 839 (11,5 %) | 0 | 21 861 |
| *The Movies Dataset* | 20 | 30 | 45 416 |
| *IMDB 5000 Movie Dataset* | 0 | 124 | 4 919 |
| IMDb, Wikidata, OMDb | 0 | 0 | toutes les lignes |

Les doublons de Kaggle sont des copies du même film (seul le nombre de votes change parfois) : la première ligne est gardée.

### 2.2 Films retenus

Un film entre dans la fusion s'il remplit **deux conditions** :

1. **au moins un montant est connu** (budget ou recettes) dans TMDB, Wikidata ou l'un des deux datasets Kaggle. Sans montant, un film ne pourra jamais recevoir de `class` ;
2. **IMDb le classe comme long métrage** (type `movie`). Les courts métrages, téléfilms, sorties directes en vidéo, épisodes et jeux vidéo présents dans TMDB ou Kaggle sont exclus.

Sur 27 743 films ayant au moins un montant, 1 985 sont exclus par la seconde condition (par exemple *Call of Duty: Modern Warfare 2*, un jeu vidéo, ou *Baywatch: Hawaiian Wedding*, un téléfilm). **La v0 contient 25 758 films.** OMDb ne compte pas pour la première condition : elle a été collectée après, à partir de la liste des films de la v0.

### 2.3 Construction des colonnes

- Les colonnes qui correspondent à une variable commune de l'équipe (`schema.py`, contrat C3) sont renommées (`runtime` devient `runtime_min`, `vote_average` devient `tmdb_vote_average`…), puis chaque colonne reçoit le **suffixe de sa source** (`budget_usd__tmdb`, `budget_usd__kaggle`…). Les valeurs des différentes sources restent côte à côte : le choix entre elles est fait à la préparation, avec des règles justifiées (chapitre 4).
- **28 colonnes sont supprimées** : valeurs constantes, traces de la collecte (identifiants internes, date de téléchargement), et doublons d'une information qu'IMDb donne pour presque tous les films (titres, genres, réalisateur, acteurs).
- **2 colonnes sont combinées** en prenant la première source renseignée : la durée (IMDb, puis TMDB, Kaggle et OMDb, 99,3 % de films renseignés) et la date de sortie (TMDB, puis Wikidata, Kaggle et OMDb, 99,96 %).
- Les textes d'OMDb sont convertis en nombres ou en dates (11 colonnes : « 142 min » devient 142, « $28,767,189 » devient 28767189).

Résultat : **25 758 films × 127 colonnes**.

| Origine des colonnes | Colonnes |
| --- | --- |
| OMDb (`__omdb`) | 31 |
| *IMDB 5000 Movie Dataset* (`__kaggle_imdb5000`) | 19 |
| Wikidata (`__wikidata`) | 18 |
| *The Movies Dataset* (`__kaggle`) | 18 |
| IMDb (`__imdb`) | 16 |
| TMDB (`__tmdb`) | 16 |
| Sans suffixe : `imdb_id`, durée et date combinées, indicateurs de présence (`in_tmdb`…) et `n_sources` | 9 |

*Tableau 2.2 : composition de la v0.*

## 3. Recouvrement entre les sources

| Source | Films de la v0 présents dans la source | Part |
| --- | --- | --- |
| IMDb | 25 758 | 100 % |
| OMDb | 25 749 | 99,97 % |
| TMDB | 20 721 | 80,4 % |
| *The Movies Dataset* | 15 111 | 58,7 % |
| Wikidata | 7 682 | 29,8 % |
| *IMDB 5000 Movie Dataset* | 4 704 | 18,3 % |

| Nombre de sources par film (IMDb compris) | Films | Part |
| --- | --- | --- |
| 2 | 9 | 0,03 % |
| 3 | 11 184 | 43,4 % |
| 4 | 8 678 | 33,7 % |
| 5 | 3 879 | 15,1 % |
| 6 | 2 008 | 7,8 % |

*Tableau 2.3 : présence des films dans chaque source et nombre de sources par film.*

Chaque film est présent dans IMDb, dans au moins une source de montants et, presque toujours, dans OMDb : le minimum est donc de 3 sources. Les 9 films présents dans 2 sources seulement sont les 9 films absents d'OMDb. Les films présents dans 5 ou 6 sources sont surtout des films connus. Le nombre de sources mesure donc en partie la notoriété d'un film ; la préparation en tient compte (chapitre 4, section 9).

Là où deux sources décrivent le même film, elles sont en général d'accord, mais pas toujours :

| Information comparée | Sources | Films comparés | Accord |
| --- | --- | --- | --- |
| Titre | IMDb / TMDB | films communs | 86 % identiques (TMDB donne le titre anglais) |
| Réalisateur | IMDb / TMDB | films communs | 87 % identiques (orthographe, coréalisateurs) |
| Durée | IMDb / TMDB | films communs | 71 % identiques, 95 % à 5 minutes près |
| Année | IMDb / OMDb | 25 739 | 100 % |
| Budget | *The Movies Dataset* / TMDB | 5 880 | 6,5 % de désaccords |
| Budget | TMDB / Wikidata | 3 362 | 11,8 % de désaccords |
| Budget | *The Movies Dataset* / Wikidata | 2 824 | 14,1 % de désaccords |
| Recettes | *The Movies Dataset* / TMDB | 6 920 | 14,2 % de désaccords |

*Tableau 2.4 : accord entre sources (tableau `reports/tables/preparation/06_conflits_sources.csv`). Un désaccord est un écart de plus de 10 % entre deux montants.*

Les désaccords sur les montants sont les plus importants, car ils changent le ROI et donc `class`. Le chapitre 4 explique comment ils sont tranchés.

## 4. Dictionnaire des variables

Le dictionnaire complet est dans `docs/data_dictionary.md`. Il décrit :

- les 58 variables du dataset préparé : type, description, valeurs, source d'origine, part de valeurs vides (sur tous les films et sur les films qui ont une `class`), et risque de **fuite de données** (variable connue seulement après la sortie) ;
- les 127 colonnes de la v0, groupées par source (convention des suffixes) ;
- les colonnes des sources complémentaires (chapitre 3) et celles de l'historique des équipes (`src/movies/track_record.py`), qui pourront servir au livrable 2.

La liste des colonnes de la v0 avec leur taux de remplissage est aussi dans `docs/merge_trace.md` (section 8).

## 5. Premier état de la qualité

L'audit de la v0, fait au début de la préparation (notebook `03_data_preparation.ipynb`, section 2), donne l'état de départ des données.

| Point contrôlé | Constat sur la v0 |
| --- | --- |
| Doublons | aucun identifiant en double ni invalide (25 758 identifiants distincts) |
| Films avec budget **et** recettes | 13 002 films (50,5 %) dans au moins une source, avant tout nettoyage |
| Valeurs manquantes | très variables selon la source : les colonnes TMDB sont remplies pour 80,4 % des films, celles de *The Movies Dataset* pour 58,7 %, celles de Wikidata pour 6,6 à 29,8 %, celles d'*IMDB 5000* pour 16 à 18 % ; 6 colonnes d'OMDb sont vides à plus de 99 % |
| Manquants déguisés | dans TMDB et Kaggle, `0` signifie « inconnu » : 8 651 budgets TMDB et 6 675 budgets Kaggle valent 0, ainsi que 7 755 recettes Kaggle. OMDb écrit « Not Rated » ou « Unrated » (3 601 films) pour une classification absente |
| Montants trop petits | 202 budgets TMDB et 221 budgets Kaggle sont compris entre 1 et 1 000 $ ; 514 recettes TMDB aussi. Ce sont souvent des montants saisis en milliers ou en millions |
| Formats | quatre écritures des listes (virgules chez IMDb, `\|` chez Wikidata, listes JSON chez TMDB, listes Python chez Kaggle) ; pays en codes ISO (TMDB) ou en noms anglais (OMDb) |
| Unités | le budget d'*IMDB 5000* est en monnaie locale pour les films non américains (*The Host*, film sud-coréen : 12,2 milliards, en wons) |
| Portée des recettes | *IMDB 5000*, OMDb et une des colonnes de Wikidata ne donnent que les recettes **aux États-Unis**, environ la moitié des recettes mondiales : elles ne peuvent pas servir à calculer `class` |
| Variables connues après la sortie | notes, votes, popularité, critiques, prix et recettes : utiles pour décrire les films, interdites pour prédire `class` (chapitre 1, section 5) |

*Tableau 2.5 : premier état de la qualité de la v0 (tableaux `02_manquants_v0.csv`, `03_cle_doublons.csv`, `05_manquants_deguises.csv` et `07_distribution_montants.csv` de `reports/tables/preparation/`).*

Les données sont donc riches, avec plusieurs valeurs pour une même information, mais elles ne sont pas directement utilisables : les montants doivent être choisis entre les sources, les valeurs « 0 » remises à vide, et les formats unifiés. C'est l'objet de la préparation (chapitre 4). Après ce travail, **10 810 films** ont une `class` fiable.
