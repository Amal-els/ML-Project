# Plan de travail — Livrable 1

**Projet Data Mining · Sujet 2 : prévision du succès des films (CRISP-DM)**
Dépôt sur Classroom le **jeudi 17 décembre 2026**, par chaque membre · Équipe de 5.

Principe : chacun collecte une source brute, puis garde une étape de CRISP-DM qu'il pourra présenter seul à l'oral.
Les règles techniques communes sont dans [CONTRACTS.md](CONTRACTS.md). Le détail de chaque rôle est dans [members/](members/).

## Ce que demande la fiche projet

1. **Sujet et données** : présenter le sujet et un dataset assez grand pour les approches vues en cours.
2. **Préparation** : nettoyage, traitement des valeurs manquantes.
3. **Analyse** : analyse descriptive, visualisation et clustering, avec une synthèse des informations clés.

À déposer : rapport, fichiers bruts de chaque source, dataset fusionné, dataset propre, notebooks.

## Répartition

| Qui | Source collectée | Étape CRISP-DM et rôle | Ce qu'on rend | Fiche |
| --- | --- | --- | --- | --- |
| P1 | Datasets Kaggle bruts | Compréhension du métier : contexte, `class`, assemblage du rapport | Sujet, `class`, rapport final | [P1](members/P1_metier.md) |
| P2 | Fichiers bruts IMDb | Compréhension des données : fusion, dictionnaire, qualité | Dataset fusionné (v0), dictionnaire | [P2](members/P2_donnees.md) |
| P3 | API TMDB | Préparation : audit, nettoyage, nouvelles variables, encodage | Dataset propre, journal de nettoyage | [P3](members/P3_preparation.md) |
| P4 | API OMDb | Analyse descriptive : statistiques, corrélations, graphiques | Notebook d'analyse, synthèse | [P4](members/P4_analyse.md) |
| P5 | Wikidata ou Wikipedia | Clustering : K-means, CAH, ACP, interprétation | Notebook de clustering, graphiques | [P5](members/P5_clustering.md) |

Noms des membres : _à compléter_ (P1 = …, P2 = …, P3 = …, P4 = …, P5 = …).

## Sources et leurs limites

| Source | Apporte | Limite |
| --- | --- | --- |
| Kaggle (P1) | Budget, recettes, genres déjà rassemblés | Films récents souvent absents |
| IMDb (P2) | Liste très large de films, notes, équipe | Ni budget ni recettes |
| TMDB (P3) | Budget, recettes, langue, production | Une requête par film : lancer tôt |
| OMDb (P4) | Notes des critiques, récompenses | Environ 1 000 requêtes par jour (gratuit) |
| Wikidata (P5) | Budget, recettes, récompenses | Couverture partielle |

Objectif de la collecte : le plus de films possible avec budget et recettes connus, pour pouvoir définir `class`.

## Enchaînement

```
TOUS: collecte (sam–dim) ─► P2: fusion v0 (lun matin) ─► P3: v1 propre (lun), finale (mar)
                                         │                         │
                                         └──► P4 analyse, P5 clustering : leur source (dim), v0 (lun), finale (mar)
```

Pour éviter les blocages :
- P1 fixe la clé commune et `class` samedi, avant la collecte.
- P4 et P5 avancent sur leur source puis sur la v0, sans attendre le nettoyage.
- P3 livre une première version propre lundi, la finale mardi.

## Planning

| Jour | Ce qui se passe | Fichiers attendus |
| --- | --- | --- |
| Sam 12 | P1 fixe la clé commune et `class` ; tous obtiennent leurs clés d'API et commencent à collecter ; test de fusion sur 20 films | `CONTRACTS.md` validé, `.env` de chacun |
| Dim 13 | Fin de la collecte, fiches de source. **Point de contrôle 22h** : source non livrée = abandonnée | `data/raw/<source>/…` + `SOURCE.md` |
| Lun 14 | P2 fusionne (v0) ; P3 livre une v1 propre ; P4 et P5 travaillent sur la v0 | `movies_merged_v0.csv`, `data_dictionary.md`, `movies_clean_v1.csv` |
| Mar 15 | P3 livre la version finale ; P4 et P5 relancent leurs notebooks ; P1 rédige l'introduction | `movies_clean.csv`, `cleaning_log.csv` |
| Mer 16 | Chacun envoie sa section, ses figures et son code ; P1 assemble le rapport | `reports/rapport/*.md`, `reports/figures/**` |
| Jeu 17 | Relecture commune, puis dépôt sur Classroom par chaque membre | rapport final (PDF) + archive |

## Risques et plan B

| Risque | Plan B |
| --- | --- |
| Une source non livrée dimanche à 22h | On l'abandonne et on continue ; les datasets Kaggle de P1 servent de base |
| Les sources ne se fusionnent pas | Clé commune et schéma fixés samedi ; test de fusion sur 20 films dès dimanche ([data/sample/imdb_ids_test20.txt](data/sample/imdb_ids_test20.txt)) |
| Une API limite les requêtes (OMDb gratuit) | Enrichir un sous-ensemble de films ; les manquants sont traités au nettoyage |
| Peu de films avec budget et recettes connus | Compter ces films après la fusion et élargir la collecte si nécessaire |
| Fuite de données au livrable 2 | Colonnes connues après la sortie marquées dans le dictionnaire (`LEAKAGE_COLUMNS`) |

## Règles communes

1. **Un seul dépôt de code**, un notebook par bloc de travail.
2. **Conventions communes** : mêmes noms de colonnes, même traitement des manquants, même définition de `class` ([CONTRACTS.md](CONTRACTS.md)).
3. **Tous lisent tout** : chacun relit le rapport complet pour répondre sur l'ensemble du projet à l'oral.
4. **IA autorisée comme assistant**, mais chacun doit comprendre, tester et expliquer son code.

## À vérifier avec l'enseignante

- La fiche demande des équipes de 6 ou 7 personnes ; nous sommes 5.

## Suivi

- [ ] Rôles et sources attribués, noms complétés ci-dessus
- [x] Clé commune et `class` confirmées (CONTRACTS.md C1, C4)
- [ ] Clés d'API TMDB et OMDb obtenues, `.env` rempli
- [ ] Test de fusion sur 20 films réussi
- [ ] 5 sources déposées avant dim 13 déc., 22h
- [ ] `movies_merged_v0.csv` + dictionnaire (lun 14)
- [ ] `movies_clean_v1.csv` (lun 14), `movies_clean.csv` (mar 15)
- [ ] Notebooks d'analyse et de clustering relancés sur la version finale (mar 15)
- [ ] Sections et figures envoyées à P1 (mer 16)
- [ ] Rapport relu et déposé par chaque membre (jeu 17)
