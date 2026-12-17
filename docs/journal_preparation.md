# Journal des décisions de préparation (P3)

Ce journal garde le détail de chaque décision de préparation : chiffres de l'analyse, alternatives étudiées, cas examinés à la main. Le rapport (chapitre 4, `reports/rapport/02_preparation.md`) en donne la synthèse.

Les numéros (décisions 1 à 11, règles A à G) sont ceux du notebook `notebooks/03_data_preparation.ipynb`, du journal `reports/cleaning_log.csv` et du contrôle final (`reports/tables/preparation/31_controle_final_qualite.csv`).

## Décisions

Décisions validées par P3 le 15/12/2026, à partir de l'audit du notebook 03 sur la v0 (25 758 films, 95 colonnes à cette date, avant l'ajout d'OMDb).

### 1. Période étudiée : 1980–2024

- Proposition de P5, retenue par l'équipe.
- Effet : 22 936 films gardés, 2 822 retirés (sortis avant 1980, ou en 2025 et après). L'année vient d'IMDb, complétée par la date de sortie. Pour 8 % des films, cette année diffère de celle de la date de sortie (décision 11).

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
- Ce qu'on perd (version sans OMDb) : prix et Oscars, `is_sequel`, `is_franchise`, metascore, Rotten Tomatoes. Ces données restent dans la v0, utilisables par P4 sur le sous-ensemble couvert, à condition de le préciser.
- **Figure** : `reports/figures/preparation/missing_threshold.png`. Elle montre les 121 colonnes de la v0 (version avec OMDb, hors indicateurs de présence) triées par taux de manquants, avec la ligne du seuil à 65 % et la bande grise de l'écart 62–73 % (en rouge, les colonnes au-dessus du seuil). Produite par le notebook 03, section 2.9.
- Résultat : parmi les colonnes finales, 4 sont supprimées (`metascore` 84,7 %, `rt_score` 80,3 %, `awards_wins` et `awards_nominations` 72,9 %).
- **Mise à jour après l'ajout d'OMDb (décision 9, 16/12)** : OMDb renseigne ces 4 colonnes pour 48 à 75 % des films. Dans la version finale, la colonne la plus vide est `metascore` (51,8 %) et le seuil de 65 % **ne supprime plus aucune colonne** (journal, étape 66 ; `10_seuil_colonnes_finales.csv`). Les chiffres « 4 supprimées » et « aucune colonne entre 40,5 % et 72,9 % » ci-dessus décrivent la version sans OMDb. Le seuil reste utile : il protège le dataset si une source ajoutée plus tard est peu renseignée.
- **Colonnes Kaggle IMDB 5000** : elles ne sont pas écartées par le seuil, mais parce que la combinaison des sources (`cleaning.coalesce`) ne lit que les 5 sources du contrat (`schema.SOURCES` : IMDb, TMDB, Kaggle, OMDb, Wikidata). Les colonnes `__kaggle_imdb5000` (budget en monnaie locale pour les films non américains, classification, recettes aux États-Unis) ne participent à aucune variable ; seul l'indicateur `in_kaggle_imdb5000` est gardé.

### 4. Durée : film de moins de 40 minutes retiré, pas de limite haute

- Sur 1980–2024 : médiane 100 min ; 7 films de moins de 40 min (courts métrages ou erreurs, ex. *Life Ek Settlement* : 2 min) ; 8 films de plus de 300 min.
- Limite basse **40 min** : c'est la définition du long métrage par l'Académie des Oscars (plus de 40 minutes). Le projet porte sur les longs métrages : P2 n'a gardé que les titres de type `movie` sur IMDb.
- **Pas de limite haute** : les films très longs sont réels (*Shoah* 566 min, *Satantango* 439 min, *The Best of Youth* 374 min). Les effacer supprimerait de vraies valeurs.
- **Vérification à la main des 7 films de la période (15/12, web)** : 3 ont vraiment moins de 40 min, et c'est le type « movie » d'IMDb qui est faux (*Edward Lee's the Bighead* 24 min, court métrage ; *Legend of the Lizard* 15 min ; *I Am Israel* 35 min). 2 sont de vrais longs métrages dont la durée IMDb est fausse (*Matinee Show* : 18 min dans IMDb, 57 min dans TMDB ; *Life Ek Settlement* : 2 min, environ 135 min en réalité). 2 sont introuvables. Tableau : `25_verification_web_durees_moins_40min.csv` (avec les sources).
- **Première version (15/12), abandonnée** : durée rendue manquante, puis imputée (règle G). Problème : la durée imputée (environ 90 min) était fausse pour les courts métrages, qui ne sont de toute façon pas dans le sujet.
- **Règle retenue (validée par P3 le 16/12)** : un film de moins de 40 min est **retiré** (règle de périmètre, comme la période). Règle simple : on n'étudie que les longs métrages. Perte assumée : *Matinee Show* et *Life Ek Settlement*, peut-être de vrais longs métrages, mais presque inconnus et sans `class`. Effet : 7 films retirés, tous presque inconnus (95 votes IMDb au plus). Tableaux : `12_durees_tranches.csv`, `12_durees_extremes.csv`.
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

### 6. Note TMDB à 0 -> manquante (validé par P3 le 16/12)

- **Problème** : 641 films de la période ont une note moyenne TMDB (`tmdb_vote_average`) de 0. Presque tous ont **0 vote** (628 sur 632 dans la source TMDB). TMDB écrit 0 quand personne n'a voté ; une moyenne de zéro vote n'existe pas, et la plus petite vraie note sur TMDB est 0,5. C'est une valeur manquante déguisée, comme les budgets à 0 (contrat C5).
- **Conséquence sans correction** : ces films comptent comme ayant « la pire note possible » et tirent vers le bas toute moyenne ou comparaison de notes TMDB (P4).
- **Règle** : `tmdb_vote_average` = 0 -> manquant, dans chaque source (TMDB et Kaggle) avant la fusion. Le **nombre** de votes à 0 est gardé (c'est vrai : personne n'a voté), ainsi que la popularité TMDB à 0 (vraie valeur très basse).
- Effet : `tmdb_vote_average` passe de 4,6 % à 7,4 % de vides ; plus aucun 0. Vérification : le fichier propre ne contient plus aucun 0 ni aucun texte (« unknown », « N/A », « - ») utilisé à la place d'un vide (les 2 titres « Unknown » sont de vrais titres de films, 2006 et 2011). Notebook section 5.

### 7. Normalisation : le fichier propre garde les vraies unités (validé par P3 le 16/12)

- Le fichier propre garde les dollars et les minutes : il reste lisible pour l'analyse descriptive (P4 : moyennes, graphiques en vraies unités).
- P5 normalise dans son notebook (`StandardScaler`), sur les variables qu'il choisit et sur les films complets. Sans normalisation, le budget (en millions) écraserait la durée (en minutes) dans le calcul des distances du K-means.
- Au livrable 2, la normalisation se fait dans un `Pipeline` scikit-learn, sur l'échantillon d'entraînement seulement (sinon fuite de données).

### 8. Un seul dataset propre, avec ses vides justifiés (validé par P3 le 16/12)

- La consigne demande de « nettoyer les données et traiter les valeurs manquantes ». Traiter ne veut pas dire tout remplir : chaque colonne a reçu une décision justifiée (supprimée au-delà de 65 %, transformée comme `in_collection`, imputée comme la durée, ou gardée vide ; voir G).
- On ne livre **pas** de deuxième fichier « sans aucun vide » : deux datasets propres sèmeraient la confusion dans l'équipe. Chaque analyse sélectionne les films complets sur ses variables (`dropna`), voir G.

### 9. Intégration d'OMDb (validé par P3 le 16/12)

OMDb a été collectée pour les 25 758 films de la v0 (25 749 trouvés) et ajoutée à la fusion par P2 (127 colonnes). **OMDb ne donne ni budget ni recettes mondiales** (`BoxOffice` = recettes aux États-Unis seulement) : `class` ne change pas. OMDb apporte des variables descriptives et complète quelques trous. Notebook sections 0, 4, 5, 7 et 8.

- **Colonnes gardées** (chiffres sur les 22 922 films du dataset propre) :

  | Colonne | Films renseignés | Dont films avec `class` | Connue avant la sortie | Remarque |
  | --- | --- | --- | --- | --- |
  | `content_rating` (G, PG, PG-13, R, NC-17) | 12 844 (56,0 %) | 8 022 (74,2 %) | oui (utilisable au livrable 2) | « Not Rated » et « Unrated » -> vide (3 601 valeurs dans la v0) : le film n'a pas été classé, ce n'est pas une catégorie d'âge. Codes regroupés en 5 groupes (décision 10) |
  | `metascore` (0-100) | 11 053 (48,2 %) | 7 304 (67,6 %) | non (fuite) | médiane 57 |
  | `rt_score` (Rotten Tomatoes, 0-100) | 13 635 (59,5 %) | 8 409 (77,8 %) | non (fuite) | 218 films à 0 : de **vrais** 0 % (toutes les critiques négatives), vérifiés sur le web pour 3 films (`27_verification_web_rt_score_zero.csv`). Contrairement à la note TMDB à 0 (décision 6), on les garde |
  | `awards_wins`, `awards_nominations` | 17 217 (75,1 %) | 9 207 (85,2 %) | non (fuite) | extraits du texte `Awards` (« Nominated for 7 Oscars. 21 wins & 43 nominations total » -> 21 et 43 ; les totaux comprennent déjà les Oscars). Un seul texte sans prix (*Kill Bill: The Whole Bloody Affair* : « See the Top 250… ») -> vide |
  | `in_omdb` | tous | — | — | indicateur de présence, comme `in_tmdb` |

- **Colonnes non gardées** : `us_gross_usd` (`BoxOffice`, recettes aux États-Unis seulement : risque de confusion avec `revenue_usd`, et la cible repose sur les recettes mondiales) ; `Plot`, `Poster`, `Writer`, `Language` (noms anglais, doublon de `original_language`) ; `DVD`, `Production`, `Website` (vides à 99 %) ; `Episode`, `Season`, `seriesID` (un seul titre). Elles restent dans la v0.
- **OMDb en dernier recours** pour les colonnes que d'autres sources donnent déjà (titre, année, genres, réalisateur, pays, note et votes IMDb) : IMDb, TMDB et Kaggle passent avant. Ce qu'OMDb complète : **pays de 1 647 films**, genres de 4, réalisateur de 5, votes IMDb de 6. Durée et date de sortie sont fusionnées par P2 (OMDb en dernier : 141 dates et 2 durées dans la v0) et gardées telles quelles.
- **Pays : un seul format, codes ISO 3166-1** (`US`, `FR`, comme TMDB). OMDb écrit des noms anglais (`United States, France`) : ils sont convertis par une table nom -> code construite à partir des paires (nom, code) de Kaggle, complétée à la main pour 55 noms (`United States`, `West Germany` -> `DE`, `Czechoslovakia` -> `XC`, code historique de TMDB…). 0 nom non converti. Trace : `26_pays_omdb_codes_iso.csv`.
  - **Défaut corrigé au passage** : la version sans OMDb lisait les **noms** de pays de Kaggle (`United States of America`) au lieu de leurs codes. 2 249 films avaient donc des noms mélangés aux codes, et un film américain pouvait ne pas être compté comme américain. On lit maintenant le code (`iso_3166_1`). Effet : part des films produits aux États-Unis 50,9 % au lieu de 42,7 % (tous les films) et 65,1 % au lieu de 64,3 % (films avec `class`).
- **Films datés seulement par OMDb : retirés** (2 films). IMDb ne leur donne pas d'année, ils sont absents de TMDB et de Kaggle, et leur seule date vient d'OMDb : c'est l'année **prévue** d'un projet non sorti (*Sherlock Holmes 3*, 2021 ; *Batgirl*, 2022, film annulé). Sans OMDb, ils n'avaient pas d'année et étaient déjà hors de la période : la règle garde le même ensemble de films.
- **Titre classé « épisode » par OMDb** (*Sailor Moon Eternal: The Movie. Part 2*) : gardé. IMDb le classe `movie`, et c'est IMDb qui fait foi pour le type de titre.
- **Effet sur le reste** : mêmes 22 922 films, même `class` (10 810 films). 157 durées imputées au lieu de 158 (une durée vient maintenant d'OMDb). Comme les données d'entrée du KNN ont un peu changé (genres, années), 108 des 157 durées imputées bougent de 5 min en moyenne. Les autres règles (A à G) donnent les mêmes résultats.

### 10. Classification d'âge : 5 groupes (validé par P3 le 16/12)

**Le point de départ.** `content_rating` est la classification d'âge d'un film : elle dit à quel public il est autorisé (« R » : interdit aux moins de 17 ans non accompagnés). Elle vient d'OMDb, qui mélange plusieurs systèmes, car un film peut avoir été classé pour le cinéma, la télévision ou une plateforme. Le dataset propre avait **25 codes différents** (28 dans la v0) :

| Système | Codes |
| --- | --- |
| Cinéma américain (MPAA) | G, PG, PG-13, R, NC-17 |
| Télévision américaine | TV-G, TV-Y, TV-Y7, TV-PG, TV-14, TV-MA… |
| Amazon | 13+, 16+, 18+ |
| Anciens codes | X, M, Approved, Passed, GP, M/PG, MA-13, MA-17 |
| Jeux vidéo (erreurs de saisie) | E, E10+, AO |
| Autres | III (Hong Kong), Open |

**Pourquoi c'était un problème.**

1. **Un même public est écrit de plusieurs façons.** « R » (cinéma), « TV-MA » (télé) et « 18+ » (Amazon) désignent tous des films pour adultes. Pour un algorithme, ce sont 3 catégories sans rapport : il ne voit pas que ces films visent le même public.
2. **Beaucoup de codes sont presque vides.** 18 codes ont moins de 40 films, certains un seul. Encodée en indicatrices 0/1 (une colonne par code) par P4 et P5, la variable aurait donné 25 colonnes presque toujours à 0, sans assez de films pour conclure.

**Ce qu'on a fait.** On garde les **5 groupes du cinéma américain** et on range chaque autre code dans le groupe de même tranche d'âge :

| Groupe | Public | Codes rangés dedans | Films (dataset propre) | Taux de succès (films avec `class`) |
| --- | --- | --- | --- | --- |
| **G** | tout public | G, TV-G, TV-Y, TV-Y7, TV-Y7-FV | 355 | 49,0 % (198 films) |
| **PG** | accord parental conseillé | PG, TV-PG (et GP, M/PG, anciens noms de PG, dans la v0) | 2 047 | 47,0 % (1 363) |
| **PG-13** | plus de 13 ans | PG-13, TV-14, 13+ | 3 522 | 48,0 % (2 396) |
| **R** | adultes (moins de 17 ans accompagnés) | R, TV-MA, 16+, 18+, MA-17 | 6 879 | 37,3 % (4 043) |
| **NC-17** | adultes seulement | NC-17, X (son ancien nom, jusqu'en 1990), AO | 41 | 50,0 % (22) |
| vide | — | Approved, Passed, M, E, E10+, III, Open, MA-13 | 20 films de plus | — |

Les codes **sans équivalent clair** deviennent vides plutôt que d'être devinés : *Approved* et *Passed* sont d'anciennes autorisations de censure (avant 1968) sans tranche d'âge ; *M* a un sens différent selon le pays (code américain de 1968-1970 ou code australien) ; *E*, *E10+* sont des codes de jeux vidéo ; *III*, *Open* et *MA-13* n'ont pas de correspondance sûre.

**Comment, concrètement.**

- Notebook section 0 (paramètres) : une table de correspondance `CONTENT_RATING_GROUP` (code -> système, groupe), par exemple `"TV-MA" -> "R"`, `"13+" -> "PG-13"`.
- Notebook section 5 : chaque valeur de `content_rating` est remplacée par son groupe, juste après « Not Rated » / « Unrated » -> vide (décision 9).
- **Sécurité** : si un code absent de la table apparaît (nouvelle collecte), le notebook s'arrête avec une erreur au lieu de le laisser passer. C'est ainsi que GP, M/PG et Passed, présents seulement dans la v0, ont été repérés et ajoutés.
- **Traçabilité** : le code d'origine reste dans la v0 (`content_rating__omdb`) ; le tableau `28_classification_regroupement.csv` donne pour chaque code d'origine son système, son groupe, ses films et son taux de succès ; l'opération est dans `cleaning_log.csv`.

**Le résultat.**

- 25 codes -> 5 groupes bien remplis. 1 675 valeurs recodées dans la v0 (surtout *Approved* et *Passed*, des films d'avant 1980) ; dans le dataset propre, environ 1 700 films changent de code (ex. TV-MA -> R) et **20 seulement** deviennent vides (`content_rating` renseigné : 12 844 films au lieu de 12 864).
- 93 % des films classés n'ont pas changé : ils avaient déjà un code du cinéma américain.
- **Observation pour P4** : les films classés **R** réussissent nettement moins souvent (37,3 %) que les autres groupes (47 à 50 %).
- **Limite** : l'équivalence entre systèmes est approximative (TV-14 correspond à 14 ans, PG-13 à 13 ans). Elle ne concerne que 7 % des films classés.

### 11. Écart entre l'année et la date de sortie : documenté, pas corrigé (validé par P3 le 16/12)

**Le point de départ.** Deux colonnes parlent de la date d'un film :

| Colonne | D'où elle vient | Ce qu'elle donne |
| --- | --- | --- |
| `year` | IMDb | l'année de la **première projection** du film, n'importe où dans le monde (souvent un festival ou le pays d'origine) |
| `release_date` | fusion de P2 (TMDB en priorité) | une date complète (jour, mois, année), le plus souvent la **sortie commerciale** en salle |

On s'attendrait à ce que l'année de `release_date` soit égale à `year`. C'est le cas pour 92 % des films, mais pas pour **1 817 films (7,9 %)**. Les 10 films sans `release_date` ne sont pas comptés.

**Pourquoi il y a un écart.**

- **Cas normal, le plus fréquent (80 % des écarts, +1 an) : le festival.** Le film est montré en festival une année et sort en salle l'année suivante : *Meek's Cutoff* (Venise 2010, sortie en salle 2011), *The Family Fang* (Toronto 2015, sortie 2016), *Better Watch Out* (2016, sortie 2017). Ce n'est **pas une erreur** : les deux dates sont justes, elles ne mesurent pas la même chose.
- **Cas rares : 13 films avec 7 ans d'écart ou plus** (dont 3 avec `class`) :
  - ressorties ou sorties tardives : *Miss Kim* (1985, date 2021), *Solstice* (1993, date 2018) ;
  - versions remontées : *Kill Bill: The Whole Bloody Affair* (2004, cette version montrée en 2011) ;
  - erreurs de saisie probables : *Indestructible: Afterlife* (2018, date 2008).

**Ce qu'on a fait : documenté, pas corrigé.** Chaque colonne est juste pour son usage :

1. **`year` reste la référence pour l'année** : période 1980–2024 (décision 1) et analyses par année. IMDb est la source la plus fiable et la plus complète.
2. **`release_month` vient de `release_date`**, donc de la sortie commerciale. C'est le bon mois pour étudier la saisonnalité : les recettes se font à la sortie en salle, pas au festival.
3. **Les 13 cas extrêmes ne sont pas corrigés** : il faudrait vérifier chaque film à la main, pour un effet négligeable (0,06 % des films, 3 avec `class`).

**Comment, concrètement.**

- Notebook section 11 bis : pour chaque film, écart = année de `release_date` − `year`.
- Nombre de films et taux de succès par écart : `29_ecart_annee_date_sortie.csv`.
- Liste des 13 cas extrêmes : `30_ecart_annee_date_extremes.csv`.

**Le résultat, et une découverte utile.**

| Écart (année de la date − `year`) | Films | Films avec `class` | Taux de succès |
| --- | --- | --- | --- |
| -2 ans ou moins | 55 | 8 | 75,0 % |
| -1 an | 132 | 20 | 50,0 % |
| 0 (même année) | 21 095 | 10 222 | **42,5 %** |
| +1 an (festival puis salle) | 1 467 | 516 | **24,4 %** |
| +2 ans | 116 | 37 | 37,8 % |
| +3 ans ou plus | 47 | 7 | 28,6 % |

Les films sortis en salle un an après leur première projection **réussissent presque deux fois moins souvent**. Un film qui passe en festival sans sortir rapidement en salle est souvent un film d'auteur, ou un film qui a eu du mal à trouver un distributeur. L'écart est connu **avant** la sortie en salle : c'est une variable candidate pour le livrable 2 (piste pour P4, non créée ici). Les groupes négatifs (-1 an et moins) ont trop peu de films avec `class` (28) pour conclure.

## Contrôle qualité de la v1 : règles A à E (validées par P3 le 15/12/2026)

Un contrôle de la v1 a montré des montants faux qui faussent `class` dans les deux sens (faux succès, faux échecs). Principe commun : **on rend la valeur inconnue, on ne supprime pas le film**. Ses autres informations (genre, durée, notes) restent justes et utiles à P4 et P5 ; au livrable 2, les films sans `class` sont écartés automatiquement (contrat C4). Supprimer des lignes biaiserait l'analyse descriptive (on retirerait surtout des petits films).

Chiffres de l'analyse ci-dessous mesurés sur la v1 avant ces règles ; effets définitifs dans « Résultat » après exécution.

### A. Budget < 10 000 $ -> manquant

- **Problème** : 179 budgets entre 1 000 et 10 000 $ restaient dans la v1 (100 avec `class`). Beaucoup sont saisis en milliers ou en millions : *The Tiger* (2015, film coréen à plusieurs millions) a 5 000 $, donc un ROI de 2 216. Signe d'un biais : ces films ont 48 % de succès contre 40,7 % en moyenne (budget trop petit = ROI trop grand).
- **Choix du seuil** (seuils comparés) :

  | Seuil | Budgets retirés | `class` retirées | Films connus touchés |
  | --- | --- | --- | --- |
  | 5 000 $ | 104 | 63 | *Freaks* |
  | **10 000 $** | **179** | **100** | *Freaks*, *Primer* (7 000 $, réel), *Following* (6 000 $, réel) |
  | 20 000 $ | 384 | 240 | + *Paranormal Activity* (15 000 $, réel), *Skinamarink*… |
  | 50 000 $ | 603 | 351 | + *Clerks*, *Bad Taste*, *Terrifier*… |

  À 20 000 $, on efface des micro-budgets célèbres et réels ; à 5 000 $, on garde des erreurs (*The Tiger*). À 10 000 $, perte assumée de 2 vrais cas (*Primer*, *Following*) contre une centaine de valeurs fausses.
- Budget seulement : des recettes de quelques milliers de dollars sont plausibles (sortie très limitée).
- Appliqué source par source **avant** la fusion : si une autre source donne un budget plausible, il est utilisé.
- Traces : `14_budgets_sous_10000.csv`, notebook section 6.

### B. Budget exactement égal aux recettes -> les deux manquants

- **Problème** : 141 films ont un budget égal aux recettes au dollar près (*Europa Report* : 125 687 $ et 125 687 $ ; *The Final Girls* : 4,5 M$ et 4,5 M$). Impossible en réalité : un chiffre recopié d'une case à l'autre. 131 cas sur 141 entièrement dans TMDB (fiches remplies par les utilisateurs).
- Les 141 sont tous classés en échec (ROI = 1) : l'erreur pousse toujours dans le même sens.
- Aucune autre source ne donne un chiffre différent : impossible de savoir lequel est juste, donc **les deux** deviennent manquants. Garder le budget pour P4 serait risqué (il peut être la valeur recopiée).
- 30 de ces films sont déjà traités par la règle A (budget < 10 000 $).
- Traces : `15_budget_egal_recettes.csv`, notebook section 7.

### C. Recettes égales à exactement 100 ou 1 000 fois le budget -> les deux manquants

- **Problème** : 17 films, tous de TMDB, presque tous philippins ou iraniens peu connus (médiane de 35 votes IMDb), avec des montants ronds : *Bullet* (1999) 1 M$ de budget et 100 M$ de recettes, *Balasubas* (1998) 100 000 $ et 100 M$. Un film philippin de 1999 à 100 M$ dépasserait la plupart des films hollywoodiens de l'époque : valeurs de remplissage, toutes de faux succès.
- **ROI exactement 10 gardé** (32 films) : une partie est suspecte (20 films iraniens à 10 000 $ et 100 000 $), mais plusieurs sont réels (*Bronson* 230 000 $ et 2,3 M$, *A Nightmare on Elm Street 2* 3 M$ et 30 M$, *Enter the Ninja*). Un ROI de 10 est possible pour un vrai succès ; 100 ou 1 000 avec des montants ronds ne l'est pas. **Limite** : les films iraniens à ROI 10 restent.
- **Preuve statistique** (budgets et recettes TMDB bruts, 12 069 films) : pour chaque valeur de ROI, part des films proches (±10 %) qui tombent **pile** sur la valeur. Des montants réels ne tombent presque jamais pile sur un multiple rond ; autour de 100 et 1 000, deux tiers des films y tombent : trace d'une saisie artificielle.

  | ROI | Films proches (±10 %) | Films pile | Part pile |
  | --- | --- | --- | --- |
  | 2 | 754 | 54 | 7 % |
  | 3 | 670 | 23 | 3 % |
  | 10 | 242 | 41 | 17 % |
  | **100** | **27** | **18** | **67 %** |
  | **1 000** | **6** | **4** | **67 %** |

- Dans la liste, 13 films sur 21 ont exactement le même couple : 1 M$ de budget et 100 M$ de recettes.
- Traces : `16_roi_100_ou_1000.csv`, `21_roi_exact_par_valeur.csv` (notebook section 2.13), notebook section 7.

### D. Recettes contradictoires : TMDB gardée, sauf vote à la majorité contre elle

- **Problème** : TMDB et Kaggle se contredisent de plus du double pour 422 films (319 avec `class`). Dans 388 cas, TMDB donne le chiffre le plus élevé.
- **Explication** : Kaggle donne souvent les recettes **américaines** et TMDB les recettes **mondiales** (*Lucy* : TMDB 469 M$, Kaggle 127 M$ = box-office US, Wikidata 463 M$ ; *The Hangover Part II* : 587 M$, 254 M$, 587 M$).
- Quand Wikidata permet de trancher (128 films), il est d'accord avec **TMDB dans 87 cas**, avec Kaggle dans 19, avec aucun dans 22. TMDB a donc raison dans environ 80 % des cas vérifiables.
- **Proposition initiale abandonnée** : rendre les recettes manquantes en cas de contradiction (comme pour le budget) aurait jeté 319 `class` presque toutes justes.
- **Règle retenue** : TMDB reste prioritaire, **sauf** si Wikidata est d'accord avec Kaggle (écart < 10 %) et pas avec TMDB : deux sources contre une, on prend Kaggle. Exemple : *Léon* (1994), TMDB 20 M$, Kaggle et Wikidata 45 M$ : ROI 1,3 (échec) devient 2,8 (succès). Aucun film perdu. Précisée le 16/12 (voir ci-dessous) : le vote n'est appliqué que si Kaggle est plus haut que TMDB.
- **Test complémentaire (15/12) : le vote est-il un vrai vote ?** Pour les 21 films, la colonne Wikidata utilisée est « non précisée » dans 17 cas (« mondiale » dans 4), et Wikidata donne **exactement le chiffre de Kaggle, au dollar près, dans 11 cas** (*Natural Born Killers* : 50 282 766 $ dans les deux). Les deux sources ont sans doute copié la même source, le box-office américain : c'est la même voix comptée deux fois.
  - **Kaggle plus haut que TMDB (5 films : *Léon*, *Rocky III*, *Enter the Dragon*, *Mesrine*, *Perfect Sense*)** : TMDB avait le chiffre américain, la correction est bonne.
  - **TMDB plus haut que Kaggle (16 films)** : le plus souvent, TMDB a le chiffre mondial et la correction est fausse (*Natural Born Killers* 110 M$ dans TMDB contre 50 M$, *The Lunchbox*, *The Raid*, *Cinema Paradiso* : chiffres à vérifier sur Box Office Mojo). Quelques vraies erreurs de TMDB en font partie (*Universal Soldier: Day of Reckoning* 113,7 M$, *Sheena* 58 M$, *Hot Tub Time Machine 2* 64,8 M$).
  - **Décision (validée par P3 le 16/12)** : le vote n'est appliqué que si **Kaggle est plus haut que TMDB**. Dans ce sens, l'écart ne peut pas venir de « monde contre États-Unis » : c'est bien TMDB qui se trompe. Dans l'autre sens, TMDB est gardée. Effet : **5 films** passent à Kaggle (au lieu de 21) ; 16 retrouvent leur chiffre TMDB mondial. **Limite** : 3 ou 4 vraies erreurs de TMDB restent (*Universal Soldier: Day of Reckoning*, *Sheena*, *Hot Tub Time Machine 2*). Colonne `kaggle_retenu` du tableau 17.
- Traces : `17_recettes_vote_majorite.csv` (colonnes `colonne_wikidata`, `wikidata_egal_kaggle_au_dollar`, `kaggle_superieur_a_tmdb`), notebook section 7.

### E. Recettes < 1 % du budget -> recettes manquantes (films sans vraie sortie en salle)

- **Problème** : `class` mesure le succès **en salle**. Certains films ne sont presque pas sortis au cinéma (streaming, vidéo, festivals) et sont classés en échec à tort :

  | Film | Budget | Recettes | Recettes / budget |
  | --- | --- | --- | --- |
  | *The Irishman* (2019, Netflix) | 159 M$ | 0,97 M$ | 0,6 % |
  | *Red Notice* (2021, Netflix) | 160 M$ | 0,18 M$ | 0,1 % |
  | *The Gray Man* (2022, Netflix) | 200 M$ | 0,45 M$ | 0,2 % |
  | *Society of the Snow* (2023, Netflix) | 65,5 M$ | 1 281 $ | 0,002 % |
  | *Chip 'n Dale* (2022, Disney+) | 70 M$ | 0,62 M$ | 0,9 % |

- **Repérer le streaming par la société de production ne marche pas** : TMDB n'indique presque jamais Netflix comme producteur (*The Irishman* n'y apparaît pas comme film Netflix). Les films Amazon ou Apple repérés, eux, sont sortis en salle et ont de vrais ROI (*Napoleon*, *Air*).
- **Choix du seuil** : 0,1 % (proposition initiale) ne touche que 40 films et laisse passer *The Irishman*, *The Gray Man*, *Maestro*. **1 %** touche 279 films et les attrape, ainsi que les sorties directes en vidéo (*Trick 'r Treat*, *The Boondock Saints*). Un vrai échec sorti dans beaucoup de salles récupère nettement plus de 1 % de son budget.
- Le budget est gardé (il est juste), seules les recettes deviennent manquantes.
- Effet de la première version : environ 2,5 % des `class` retirées, toutes des échecs, donc un taux de succès un peu trop optimiste ; de vrais flops étaient aussi retirés. D'où la précision du 16/12 ci-dessous.
- **Justification du seuil de 1 % (tests du 15/12)**. Les données ne montrent pas de coupure à 1 % : c'est un seuil **prudent**, choisi par raisonnement.
  - Part des films sortis normalement en salle aux États-Unis (type 3 de TMDB), par tranche de recettes/budget (période étudiée, budgets d'au moins 10 000 $) :

    | Recettes / budget | Films | Sortie normale | Sans date US |
    | --- | --- | --- | --- |
    | plus de 200 % | 4 454 | 77 % | 15 % |
    | 50 à 100 % | 1 513 | 70 % | 18 % |
    | 10 à 20 % | 567 | 54 % | 20 % |
    | 5 à 10 % | 372 | 40 % | 21 % |
    | 1 à 5 % | 464 | 28 à 35 % | 15 à 23 % |
    | 0,5 à 1 % | 111 | 28 % | 22 % |
    | moins de 0,1 % | 37 | 49 % | 14 % |

    Plus les recettes sont faibles, moins les films sont de vraies sorties en salle, mais la baisse est progressive : elle commence vers 10 à 20 %, sans saut à 1 %.
  - **Pourquoi 1 % quand même** : même les échecs les plus connus sortis largement en salle récupèrent 7 à 10 % de leur budget (*Gigli* 2003 : 7,3 M$ pour 75 M$ ; *The Adventures of Pluto Nash* 2002 : 7,1 M$ pour 100 M$ ; chiffres à vérifier avant citation). 1 % laisse donc une marge de 5 à 10 fois. Un seuil de 5 ou 10 % retirerait de vrais flops. Le seuil a aussi été calé sur des cas connus (*The Irishman* 0,6 %, *Chip 'n Dale* 0,9 %, ratés à 0,1 %).
  - **Ce que contient la liste** (type de sortie aux États-Unis des 279 films de la période) : sortie limitée 97 (*The Irishman*, *Mank*, *The Gray Man*), **sortie normale 95** (*Mr. Right*, *The Last Days on Mars*, *Barefoot* ; mais aussi *Red Notice*, Netflix, mal renseigné), sans date US 52 (films étrangers : *Arizona Dream*, *Laurence Anyways* ; seules les recettes US sont connues), vidéo, streaming ou TV 24 (*Trick 'r Treat*, *Damsel*), festival seulement 11.
  - **Limites** : 29 % seulement de ces films datent de l'époque du streaming (2017–2024). La règle retire aussi de vrais échecs en salle (*Postal* 15 M$ -> 0,15 M$, *Bunraku*, *Margaret*), ce qui pousse le taux de succès vers le haut. Juste au-dessus de 1 %, des films Netflix restent comptés comme échecs (*Don't Look Up* 1,06 %, *The Hand of God* 1,29 %).
  - **Alternatives étudiées** : (1) garder la règle telle quelle (279 films vidés) ; (2) ne rien vider et ajouter une colonne indicatrice `faible_sortie_salle` (à mettre dans `LEAKAGE_COLUMNS`) pour une analyse de sensibilité : écartée, car la colonne dit seulement « douteux » sans permettre de savoir quel film est mal classé, et *The Irishman* resterait un échec par défaut ; (3) utiliser le type de sortie aux États-Unis pour séparer les vrais échecs des films sans vraie sortie.
  - **Décision (validée par P3 le 16/12) : option 3.** Pour les films dont les recettes font moins de 1 % du budget : s'ils sont **sortis normalement en salle** aux États-Unis (type 3 de TMDB), les recettes sont **gardées** : ce sont de vrais échecs (`class = 0`) ; sinon (sortie limitée, streaming, vidéo, festival, pas de date US), les recettes deviennent manquantes. Sur la période : **184 recettes vidées, 95 vrais échecs gardés** (*Mr. Right*, *The Last Days on Mars*, *Barefoot*, *Mayhem*). Sur la v0 entière (la règle s'applique avant le filtre de période) : 197 vidées, 100 gardées.
  - **Limite** : le type de sortie est rempli par les utilisateurs de TMDB et n'est pas toujours juste. *Red Notice* (Netflix, 0,1 %) est noté « sortie normale » et reste donc un échec à tort.
- Traces : `18_recettes_sous_1pct_budget.csv` (trié par votes IMDb, colonne `sortie_us`), `22_recettes_type_sortie_par_tranche.csv` (notebook section 2.14), notebook section 7.

### F. Films pour adultes -> retirés (règle de périmètre)

- **Problème** : IMDb marque certains titres comme films pour adultes (`isAdult = 1`). Ils ne relèvent pas du sujet (succès commercial des films de cinéma) : ils ne sortent pas dans le circuit des salles et n'ont presque jamais de budget ni de recettes fiables.
- **Règle (validée le 15/12)** : un film avec `isAdult__imdb = 1` est **retiré**, comme les films hors période.
- **Effet** : 14 films dans la v0, dont **7 sur la période 1980–2024** (*Café Flesh*, *Sex: The Annabel Chong Story*, *Nightdreams*…, 1 444 votes IMDb au plus). **Aucun n'avait de `class`** : la règle ne change ni le nombre de films étiquetés ni le taux de succès.
- Ne pas confondre avec la classification d'âge `R` ou `NC-17` (films pour adultes au sens de la censure américaine, décision 10), qui reste une variable du dataset.
- Trace : `cleaning_log.csv` (catégorie `perimetre`), notebook section 8.

### G. Traitement des valeurs manquantes : seule la durée est imputée

- La fiche du projet demande un traitement des valeurs manquantes. Chaque colonne a été examinée : on remplit seulement quand c'est raisonnable, et on justifie chaque vide gardé.
- **Durée** (`runtime_min`, 157 films sans durée, 0,7 %) : imputée par **`KNNImputer` avec 20 voisins** (validé par P3 le 15/12, à la place de la médiane par genres). Chaque durée manquante reçoit la moyenne des durées des 20 films les plus semblables selon les genres (indicatrices 0/1), la langue (10 langues principales + autres) et l'année (centrée-réduite, pour peser comme les indicatrices). Valeurs imputées entre 79 et 117 min (médiane 94).
- **Origine des 157 durées manquantes** : toutes vides dans la v0, même après OMDb (les films de moins de 40 min sont retirés, décision 4). 74 sont des documentaires, 16 n'ont pas de genre, 9 seulement ont une `class`.
- **Choix de la méthode, par un test** : 20 % des durées connues sont cachées (graine fixe, même masque pour toutes les méthodes), puis comparées à la valeur prédite.

  | Méthode | Variables | Utilisable au livrable 2 | Erreur moyenne |
  | --- | --- | --- | --- |
  | Médiane globale (100 min) | aucune | oui | 14,9 min |
  | Médiane du 1er genre | 1er genre | oui | 14,1 min |
  | Médiane des films de mêmes genres (ancienne méthode) | genres | oui | 13,6 min |
  | IterativeImputer, modèle linéaire (BayesianRidge) | genres, langue, année | oui | 12,9 min |
  | KNNImputer, k = 5 | genres, langue, année | oui | 13,6 min |
  | **KNNImputer, k = 20 (retenue)** | **genres, langue, année** | **oui** | **12,7 min** |
  | KNNImputer, k = 50 | genres, langue, année | oui | 12,7 min |
  | IterativeImputer, modèle linéaire | + budget, votes, note IMDb | non | 11,9 min |
  | KNNImputer, k = 20 | + budget, votes, note IMDb | non | 11,5 min |
  | KNNImputer, k = 50 | + budget, votes, note IMDb | non | 11,5 min |
  | IterativeImputer, forêt aléatoire (30 arbres) | + budget, votes, note IMDb | non | 11,5 min |

  Chiffres de l'exécution avec OMDb (16/12). Sans OMDb, les erreurs étaient de 0,1 à 0,4 min plus élevées (KNN k = 20 : 12,8 min) ; le classement et le choix ne changent pas.

  - **Médiane du 1er genre** : n'a pas de sens, car IMDb range les genres par **ordre alphabétique** (*Titanic* : `Drama,Romance` ; un documentaire biographique : `Biography,Documentary`). Gardée comme point de comparaison : elle montre que le genre aide, mais qu'il faut la combinaison complète.
  - **Pourquoi KNN, k = 20** : meilleure méthode sans variable connue après la sortie. k = 5 est trop petit (un film extrême fausse la moyenne) ; k = 20 et k = 50 donnent la même erreur, donc le résultat ne dépend pas du choix exact de k. Rapide (quelques secondes) et facile à expliquer.
  - **Pourquoi pas les variantes avec budget, votes et note** : elles gagnent environ 1 min, mais votes et note IMDb ne sont connus qu'après la sortie (fuite de données, interdits au livrable 2). La forêt aléatoire est en plus lente (plusieurs minutes) et difficile à expliquer.
  - **Limite** : k a été choisi sur le même test qui mesure l'erreur, ce qui rend l'erreur un peu optimiste. Comme k = 20 et k = 50 donnent le même résultat, l'effet est négligeable.
- **Le genre ne détermine pas la durée, il aide à la deviner.** La combinaison de genres explique 22 % des écarts de durée entre films (R² = 0,219) ; la décennie de sortie presque rien (R² = 0,003). La durée varie beaucoup à l'intérieur d'un même genre : de 76 à 102 min pour 80 % des films « Adventure, Animation, Comedy » (médiane 89), de 86 à 130 min pour « Drama » (médiane 103, jusqu'à 439 min), de 100 à 153 min pour « Biography, Drama, History » (médiane 122). L'imputation est donc une **estimation**, pas une valeur exacte. Elle ne concerne que 0,7 % des films.
- **Genres utilisés** : `genres__imdb` (1 à 3 genres par film). *Documentary* est un genre IMDb comme *Action* ou *Drama* (ex. `Documentary,Music`, `Biography,Documentary,History`), pas un type de titre. Les types de titre (`movie`, `short`, `tvMovie`…) sont dans une autre colonne IMDb, `titleType`, que P2 a utilisée pour ne garder que les longs métrages (`src/movies/collect/imdb.py`). Il n'y a donc ni courts métrages ni téléfilms dans les données, sauf erreur de type d'IMDb (décision 4).
- Une colonne **`runtime_imputed`** (1 = durée imputée, 0 = vraie durée) permet à P4 et P5 d'exclure ces films, ou de comparer les résultats avec et sans eux. Bonne pratique : chaque valeur remplie reste repérable.
- Traces : `19_imputation_duree_methodes.csv`, `23_duree_part_expliquee.csv`, `24_duree_par_genres.csv` (combinaisons d'au moins 100 films), notebook section 8 ter.
- **Vides gardés volontairement** :

  | Colonne | Vides | Pourquoi on ne remplit pas |
  | --- | --- | --- |
  | `budget_usd`, `revenue_usd`, `roi`, `class` | 17 à 53 % | Ce serait inventer la cible ; une valeur médiane commune créerait un faux groupe dans le K-means |
  | Notes et votes (IMDb, TMDB) | 2 à 7 % | Variables d'analyse seulement, interdites au livrable 2 ; la note TMDB à 0 (0 vote) est un vide (décision 6) |
  | `metascore`, `rt_score`, `awards_*` (OMDb) | 25 à 52 % | Scores et prix connus après la sortie (analyse seulement) ; un film sans critique n'a pas de score, en inventer un fausserait l'analyse (décision 9) |
  | `content_rating` (OMDb) | 44 % | Film non classé ou classification inconnue ; une catégorie « Not Rated » mélangerait les deux (décision 9) |
  | `release_month` | ~6 % | Vide voulu : dates par défaut au 1er janvier (décision 5) |
  | `original_language`, `production_companies`, `in_collection` | 5 à 11 % | Films absents de TMDB et Kaggle : information réellement inconnue ; le contrat C5 interdit « unknown » |
  | `countries` | 0,1 % | 26 films sans pays dans aucune source, OMDb comprise |
  | `genres`, `genre_*` | 0,4 % | Trop peu de films, et deviner un genre n'a pas de sens |

- **Clustering (P5)** : analyse sur cas complets, c'est-à-dire seulement les films renseignés pour les variables choisies (`dropna`). Exemples mesurés sur la v1 : environ 11 000 films avec budget, recettes, durée, année, note, votes et genres ; environ 22 400 sans les variables d'argent.
- **Limite : biais de représentativité des films avec `class`**. Les budgets sont surtout connus pour les films américains connus. Tout résultat sur `class` (P4) ou sur les cas complets avec budget (P5) concerne surtout des films commerciaux anglophones bien documentés :

  | Indicateur | Films avec `class` | Tous les films |
  | --- | --- | --- |
  | Films en anglais | 70,7 % | 56,3 % |
  | Produits aux États-Unis | 65,1 % | 50,9 % |
  | Documentaires | 1,6 % | 6,7 % |
  | Votes IMDb (médiane) | 23 192 | 5 277 |

  Imputer le budget ne corrigerait pas ce biais : il resterait, caché sous des valeurs inventées. On le mesure et on le signale. Traces : `20_representativite_films_avec_class.csv`.
- **Genres rares sans indicatrice** : un genre doit apparaître au moins 50 fois pour avoir sa colonne `genre_*` (`MIN_GENRE_COUNT`). Sont exclus *News* (16 films), *Reality-TV* (5) et *Talk-Show* (1) : trop rares pour des statistiques fiables (4 films *News* seulement ont une `class`), et risque de surapprentissage. Les 16 films *News* sont tous aussi des documentaires et restent repérés par `genre_documentary`. Le plus petit genre gardé, *Western*, a 91 films : aucun genre entre 16 et 91, donc le seuil exact ne change rien.
- **Pour le livrable 2** : les 20 voisins sont cherchés ici parmi tous les films. Au livrable 2, il faudra les chercher dans l'échantillon d'entraînement seulement (mettre le `KNNImputer` dans un `Pipeline` scikit-learn) ; sinon des informations de l'échantillon de test passent dans l'entraînement (fuite de données).

## Résultat (exécution du 16/12/2026 avec OMDb, toutes les décisions comprises)

**Version finale** : `data/processed/movies_clean.csv` (16/12/2026, **avec OMDb**), produite par le notebook avec `OUTPUT = config.CLEAN_FINAL` ; lecture : `io.load_clean()`. Elle remplace la version finale sans OMDb du même jour (mêmes films, même `class`, 6 colonnes en plus, pays corrigés ; décision 9). `movies_clean_v1.csv` reste la première livraison (sans OMDb).

| | v0 (fusion P2) | Dataset propre |
| --- | --- | --- |
| Films | 25 758 | 22 922 |
| Colonnes | 127 | 58 (dont 21 indicatrices de genre) |
| Films avec `class` | — | 10 810 (1 = 4 505, 0 = 6 305, soit 41,7 % de succès) |

Des 25 758 films de la v0 aux 22 922 films du dataset propre (journal, catégorie `perimetre`) :

| Étape | Films retirés | Films restants |
| --- | --- | --- |
| v0 (fusion P2) | | 25 758 |
| Films datés seulement par OMDb (décision 9) | 2 | 25 756 |
| Hors période 1980–2024 (décision 1) | 2 820 | 22 936 |
| Films pour adultes (règle F) | 7 | 22 929 |
| Films de moins de 40 min (décision 4) | 7 | **22 922** |

- Budget renseigné : 58,1 % des films. Source retenue : TMDB 10 678, Kaggle 1 679, Wikidata 968. Budget minimum : 10 000 $.
- Recettes renseignées : 83,6 % des films. Source retenue : TMDB 18 519, Wikidata 616, Kaggle 33.
- Durée : aucune valeur manquante (157 imputées par KNN, signalées par `runtime_imputed`) ; minimum 40 min.
- OMDb (décision 9) : classification d'âge 56,0 % (5 groupes, décision 10), Metascore 48,2 %, Rotten Tomatoes 59,5 %, prix et nominations 75,1 % ; pays renseignés pour 99,9 % des films (92,7 % sans OMDb).
- Le taux de succès passe de 40,7 % (avant les règles A à E) à 41,7 %. Les règles retirent surtout de faux échecs (budget = recettes, films sans vraie sortie en salle) ; la précision de la règle E (16/12) garde les vrais échecs sortis en salle, ce qui limite la hausse (42,0 % avec la première version).

Effet de chaque règle (journal `reports/cleaning_log.csv`). Les règles B, C, D et E s'appliquent avant le filtre de période, donc sur les 25 758 films de la v0 : leurs chiffres diffèrent un peu de ceux de l'analyse, mesurés sur la v1.

| Règle | Valeurs modifiées | Liste des films |
| --- | --- | --- |
| A. Budget < 10 000 $ | 216 valeurs (TMDB 130, Wikidata 50, Kaggle 36) | `14_budgets_sous_10000.csv` (205 films) |
| B. Budget = recettes | 119 films | `15_budget_egal_recettes.csv` |
| C. ROI exactement 100 ou 1 000 | 21 films | `16_roi_100_ou_1000.csv` |
| D. Vote à la majorité sur les recettes (si Kaggle > TMDB) | 5 films (Kaggle retenu) ; 16 votes non appliqués | `17_recettes_vote_majorite.csv` (colonne `kaggle_retenu`) |
| E. Recettes < 1 % du budget, sauf sortie normale en salle | 197 recettes vidées ; 100 gardées (vrais échecs) | `18_recettes_sous_1pct_budget.csv` (colonne `recettes_videes`) |
| F. Films pour adultes retirés (`isAdult` IMDb) | 7 films de la période (14 dans la v0), aucun avec `class` | `cleaning_log.csv` |
| Note TMDB à 0 -> manquante (décision 6) | 814 valeurs dans les sources (TMDB 632, Kaggle 182) ; 641 films de la période | `cleaning_log.csv` |
| Films de moins de 40 min retirés (décision 4) | 7 films | `25_verification_web_durees_moins_40min.csv` |
| G. Durée imputée (KNN, k = 20) | 157 films | `19_imputation_duree_methodes.csv` |
| OMDb : « Not Rated » / « Unrated » -> manquant (décision 9) | 3 601 valeurs dans la v0 | `cleaning_log.csv` |
| OMDb : pays en codes ISO (décision 9) | 25 659 films dans la v0 ; 0 nom non converti | `26_pays_omdb_codes_iso.csv` |
| Films datés seulement par OMDb retirés (décision 9) | 2 films | `cleaning_log.csv` |
| Classification regroupée en 5 groupes (décision 10) | 1 675 valeurs dans la v0 ; 20 films de la période deviennent vides | `28_classification_regroupement.csv` |
| Écart entre `year` et `release_date` (décision 11) | aucune (documenté) ; 1 817 films concernés | `29_ecart_annee_date_sortie.csv`, `30_ecart_annee_date_extremes.csv` |

Tests complémentaires du 15/12 (justifications ; ils ont conduit aux décisions du 16/12 sur D, E, la durée et la méthode d'imputation) :

| Test | Tableau |
| --- | --- |
| ROI pile sur 100 ou 1 000 : anomalie statistique (règle C) | `21_roi_exact_par_valeur.csv` |
| Colonne Wikidata utilisée par le vote (règle D) | colonnes ajoutées à `17_recettes_vote_majorite.csv` |
| Type de sortie aux États-Unis par tranche de recettes/budget (règle E) | `22_recettes_type_sortie_par_tranche.csv`, colonne `sortie_us` de `18_…` |
| Comparaison de 11 méthodes d'imputation de la durée (règle G) | `19_imputation_duree_methodes.csv` |
| Part de la durée expliquée par le genre (R²), durée par genres | `23_duree_part_expliquee.csv`, `24_duree_par_genres.csv` |
| Vérification web des 7 films de moins de 40 min (fait à la main, pas par le notebook) | `25_verification_web_durees_moins_40min.csv` |
| Vérification web de 3 scores Rotten Tomatoes à 0 (fait à la main, 16/12) | `27_verification_web_rt_score_zero.csv` |

## Contrôle final de qualité (16/12/2026, après les décisions 10 et 11)

Question posée : le dataset propre est-il vraiment propre, ou reste-t-il du travail ? Contrôle mené sur `movies_clean.csv` (22 922 films × 58 colonnes). Il est **rejouable** : la section 13 du notebook relit le fichier écrit, refait chaque contrôle et s'arrête si l'un échoue. Résultats : `31_controle_final_qualite.csv` (statut `ok` = contrôle réussi, `info` = chiffre de référence, `limite connue` = compté, pas corrigé).

**Verdict : propre.** Aucune erreur restante à corriger. Les limites ci-dessous sont connues et assumées. Le vrai gain possible est ailleurs : ajouter des variables connues avant la sortie.

**1. Ce qui est vérifié et bon**

| Contrôle | Résultat |
| --- | --- |
| Doublons (`imdb_id` ou lignes entières) | 0 |
| Encodage | UTF-8 valide, 0 caractère cassé |
| Dates | mois toujours cohérent avec la date ; les 1 239 dates au 1er janvier ont bien un mois vide (décision 5) ; 10 films sans date |
| Cible | 10 810 films avec `class` : 4 505 succès (41,7 %), 6 305 échecs |
| Montants | 0 budget égal aux recettes, 0 budget sous 10 000 $ (règles A à E appliquées) |
| Manquants | sur les films avec `class`, aucune variable connue avant la sortie n'a plus de 26 % de vides (`content_rating`) |
| Valeurs extrêmes | réelles, gardées : *Paranormal Activity* (ROI 12 945 : 15 000 $ de budget, 194 M$ de recettes), *The Blair Witch Project*, *Shoah* (566 min) |
| Formats | une seule écriture par variable : pays en codes ISO (décision 9), classification en 5 groupes (décision 10) |

**2. Limites connues (non corrigées)**

- **Recettes très faibles pour un gros budget** : 221 films avec `class` ont moins de 100 000 $ de recettes pour plus de 1 M$ de budget. Ce sont le plus souvent des sorties limitées, donc de vrais échecs ; la règle E a déjà vidé les cas les plus clairs (films sans vraie sortie en salle). Une partie peut rester des erreurs de TMDB.
- **ROI très élevés** : 237 films ont un ROI supérieur à 20 (34 au-dessus de 100). Les cas examinés sont de vrais succès de films à petit budget ; les valeurs artificielles (ROI pile 100 ou 1 000) sont déjà retirées (règle C).
- **Écart année / date** pour 8 % des films (décision 11) : expliqué, pas une erreur.
- **Pour P5** : budgets, recettes, ROI, votes et durée sont très asymétriques (quelques valeurs énormes). Le fichier garde les vraies unités (décision 7) ; passer ces variables au logarithme avant le K-means évite que quelques films dominent les distances.

**3. Où il reste du travail possible : les variables connues avant la sortie**

Les variables les plus riches du dataset sont connues seulement **après** la sortie (`LEAKAGE_COLUMNS` : notes et votes IMDb et TMDB, popularité, Metascore, Rotten Tomatoes, prix et nominations, en plus de recettes, ROI et `class`). Elles servent à l'analyse, mais sont interdites pour prédire `class` au livrable 2. Pour la prédiction, il reste : année, mois, durée, budget, genres, langue, pays, sociétés de production, réalisateur, classification d'âge, `in_collection`. C'est un socle limité.

**Attention à `in_collection` et aux colonnes techniques.** Elles ne sont pas dans `LEAKAGE_COLUMNS`, mais elles dépendent de la notoriété du film. Sur les films avec `class`, le taux de succès est de 68,0 % quand `in_collection = 1` et de 34,0 % sinon : le **premier** film d'une franchise n'est rangé dans une saga que parce qu'une suite a été tournée après son succès. De même, 64,4 % de succès pour les films présents dans 6 sources (`n_sources`) contre 34,7 % pour ceux présents dans 3. Au livrable 2, il vaut mieux remplacer `in_collection` par un indicateur « suite » connu avant la sortie (film antérieur dans la même saga, calculé par `track_record.py`) et écarter `in_*`, `n_sources` et `*_source`. Détail : `docs/data_dictionary.md`, section 2.6.

Données déjà disponibles qui pourraient le compléter :

| Donnée | Où | État au 17/12 |
| --- | --- | --- |
| Vues Wikipedia avant la sortie (5 986 films) | `data/raw/wikipedia/` | collectée, pas encore dans la fusion (v0) |
| Bandes-annonces YouTube (date, chaîne officielle, durée) | `data/raw/youtube/` | 10 616 films sur 16 080 (parts 1 et 4 non déposées) |
| Google Trends | `data/raw/google_trends/` | 3 441 films sur 17 040 (part 2 déposée, part 3 collectée) |
| Historique des équipes (réalisateur, scénaristes, acteurs, producteurs, compositeur, saga) et concurrence à la même date | `src/movies/track_record.py` (P2) | code testé le 17/12 (33 colonnes, 1 s), fichier pas encore généré |
| Wikidata : suite, franchise, adaptation, grand studio | v0 | hors du schéma commun, donc absentes du dataset propre ; renseignées pour 36 à 38 % des films avec `class` |
| Écart festival / sortie en salle | `year` et `release_date` | calculable (décision 11) |

**Décision** : le dataset est livré tel quel. Ces ajouts demandent d'abord que P2 les fusionne dans la v0 ; ils seraient ensuite nettoyés avec les mêmes règles et la même documentation. Sinon, ils sont cités comme **pistes d'amélioration** dans le rapport.

## Où trouver les traces

| Quoi | Fichier |
| --- | --- |
| Dataset propre, version finale avec OMDb (v1 = première livraison, sans OMDb) | `data/processed/movies_clean.csv` |
| Journal de chaque opération (raison, valeurs modifiées) | `reports/cleaning_log.csv` |
| Tableaux de l'audit et des règles (couverture, manquants, formats, conflits, montants, budgets contradictoires, seuil, recettes Wikidata, durées, 1er janvier, règles A à G, représentativité, tests complémentaires, pays OMDb, classification, écart année / date, contrôle final) | `reports/tables/preparation/01_…csv` à `31_…csv` |
| Figures | `reports/figures/preparation/` |
| Code exécutable | `notebooks/03_data_preparation.ipynb`, `src/movies/cleaning.py` |
