# Collecte partagée : OMDb

L'API OMDb limite chaque clé gratuite à **1 000 requêtes par jour**. La liste compte **25 758 films** (`data/raw/omdb/targets.csv`) : avec une seule clé, il faudrait 26 jours. On répartit donc la collecte entre **4 personnes qui ont chacune 3 clés** (une par adresse e-mail), soit **12 clés et 12 000 requêtes par jour**.

| Jour | Requêtes | Films couverts | Films avec `class` couverts (sur 10 810) |
| --- | --- | --- | --- |
| 1 | 12 000 | 12 998 | environ 10 070 (93 %) |
| 2 | 12 000 | 24 998 | environ 10 780 (99,7 %) |
| 3 | 760 | 25 758 (tous) | 10 810 |

(Les 998 films déjà collectés par P4 sont comptés et ne sont pas redemandés.)

## Comment on évite les doublons

La liste des films est coupée en **12 tranches** par le rang du film : le film de rang `r` appartient à la tranche `((r - 1) modulo 12) + 1`. Chaque tranche correspond à **une clé** et donne un fichier à part. Donc :

- un film n'est que dans **une** tranche : personne ne demande le même film qu'un autre ;
- chaque tranche garde l'ordre de priorité de `targets.csv` (les films avec budget et recettes d'abord) : même si on s'arrête tôt, chacun a fait la même part de films utiles ;
- chaque personne écrit dans **ses propres fichiers** : pas de conflit au moment de pousser sur git ;
- relancer la même commande ne redemande rien (les films faits sont sautés).

| Personne | Tranches | Variables `.env` |
| --- | --- | --- |
| 1 | 1, 2, 3 | `OMDB_API_KEY_1`, `_2`, `_3` |
| 2 | 4, 5, 6 | `OMDB_API_KEY_1`, `_2`, `_3` |
| 3 | 7, 8, 9 | `OMDB_API_KEY_1`, `_2`, `_3` |
| 4 | 10, 11, 12 | `OMDB_API_KEY_1`, `_2`, `_3` |

**Chaque personne choisit un numéro différent et le dit à l'équipe avant de lancer** : deux personnes avec le même numéro feraient les mêmes films.

## Étapes

**1. Obtenir ses 3 clés** (une par adresse e-mail différente) sur https://www.omdbapi.com/apikey.aspx : plan gratuit, puis cliquer sur le lien d'activation reçu par e-mail.

**2. Les mettre dans son `.env`** (jamais commité), sur le modèle de `.env.example` :

```
OMDB_API_KEY_1=...
OMDB_API_KEY_2=...
OMDB_API_KEY_3=...
```

**3. Récupérer le code et la liste des films** (branche `omdb-shard`, ou `p4-analyse` une fois fusionnée) :

```bash
git fetch && git checkout omdb-shard
```

Tout le monde doit avoir le **même** `data/raw/omdb/targets.csv` : ne le régénérez jamais (`merge` vérifie l'empreinte et signale une différence).

**4. Lancer sa part** (remplacer `U` par son numéro, de 1 à 4). Les trois clés sont utilisées l'une après l'autre, environ 10 minutes en tout :

```bash
python -m movies.collect.omdb collect --user U
```

**5. Envoyer ses résultats** : seulement ses 6 fichiers, jamais `git add .`

```bash
git add data/raw/omdb/shards/
git commit -m "Collecte OMDb : part U/4, jour J"
git push
```

**6. Le lendemain**, refaire les étapes 4 et 5 : les films déjà faits sont sautés, on continue où on s'était arrêté. Compter 3 jours en tout.

## Ce qui est normal

| Message | Signification | Action |
| --- | --- | --- |
| `Arrêt : OMDb : quota journalier atteint` | La clé a fait ses 1 000 requêtes | Aucune : la clé suivante prend le relais, relancer demain |
| `absent : tt… -> « Incorrect IMDb ID. »` | OMDb ne connaît pas ce film | Aucune |
| `OMDB_API_KEY_2 manquante` | Clé absente du `.env` | La renseigner |
| `OMDb refuse la clé` | Clé mal copiée ou pas activée par e-mail | Vérifier la clé et le lien d'activation ; les autres clés continuent |

## Regroupement (P4)

Quand les 4 personnes ont poussé :

```bash
git pull
python -m movies.collect.omdb merge     # rassemble les tranches ; doit afficher 0 doublon et 0 erreur
python -m movies.collect.omdb build     # produit data/raw/omdb/omdb_<AAAAMMJJ>.csv
python -m movies.collect.omdb audit     # chiffres pour SOURCE.md
```

`merge` signale (et sort avec une erreur) si un film est en double, s'il est dans la mauvaise tranche, ou si une tranche a été faite avec un autre `targets.csv`.

Après la fusion, **P3 doit relancer le nettoyage** pour intégrer OMDb (il l'a demandé).
