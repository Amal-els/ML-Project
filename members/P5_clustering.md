# P5 — Clustering · Source : Wikidata ou Wikipedia

**Rôle** : collecter Wikidata, regrouper les films (K-means, CAH), visualiser par ACP, interpréter les groupes et les relier à `class`.
**Branche** : `p5-clustering` · **Notebook** : [notebooks/05_clustering.ipynb](../notebooks/05_clustering.ipynb)
**Code** : [src/movies/collect/wikidata.py](../src/movies/collect/wikidata.py)

## À faire

- [ ] Collecter via Wikidata (SPARQL, https://query.wikidata.org/) : films ayant un identifiant IMDb (`P345`), budget (`P2130`), recettes (`P2142`), prix reçus (`P166`), nominations (`P1411`)
      — attention aux unités de devise (qualificatif d'unité) : ne garder que l'USD ou noter la devise dans une colonne
- [ ] Brut → `data/raw/wikidata/wikidata_<AAAAMMJJ>.csv` avec `imdb_id` (C1) ; fiche [data/raw/wikidata/SOURCE.md](../data/raw/wikidata/SOURCE.md)
- [ ] Choisir et normaliser les variables numériques (**sans `class`**)
- [ ] K-means : choix de k (méthode du coude, score de silhouette)
- [ ] CAH : dendrogramme (Ward), comparaison avec K-means
- [ ] ACP pour visualiser les groupes en 2D (variance expliquée, cercle des corrélations)
- [ ] Interpréter les groupes et les relier à `class` (tableau croisé groupe × `class`)
- [ ] Rédiger la section « Clustering » du rapport

## Ce qu'on rend

| Livrable | Fichier | Échéance |
| --- | --- | --- |
| Wikidata brut + fiche | `data/raw/wikidata/` | dim 13, 22h |
| Notebook de clustering reproductible (`random_state` fixé) | `notebooks/05_clustering.ipynb` | mar 15 |
| Graphiques : coude, silhouette, ACP, dendrogramme | `reports/figures/clustering/*.png` | mer 16 |
| Section Clustering | `reports/rapport/04_clustering.md` | mer 16 |

## Dépendances

- Prépare son code dimanche sur sa propre source.
- Passe sur la v0 lundi, relance le clustering sur le dataset propre mardi.

> À savoir : le clustering se fait **sans** `class` ; on compare ensuite les groupes avec `class`.
