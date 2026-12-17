# Collecte partagée : YouTube et Google Trends

Deux collectes de données « avant la sortie du film » sont très longues sur un seul ordinateur, car YouTube et Google limitent le nombre de requêtes **par connexion internet**. On les répartit donc entre les 5 membres de l'équipe : chacun collecte un cinquième des films, depuis chez soi.

| Collecte | Ce qu'elle récupère | Films concernés |
| --- | --- | --- |
| YouTube | Bandes-annonces : date de la première, nombre, chaîne officielle ou non | Films sortis depuis 2006 |
| Google Trends | Intérêt de recherche Google pour le film dans les 7, 30 et 90 jours avant sa sortie | Films sortis depuis 2004 |

---

## Qui lance quelle part

| Membre | Part |
| --- | --- |
| P1 | `1/5` |
| P2 | `2/5` |
| P3 | `3/5` |
| P4 | `4/5` |
| P5 | `5/5` |

Chaque part contient environ 2 700 films YouTube et 3 400 films Google Trends. Les films déjà collectés sont sautés automatiquement.

## Où lancer

| Connexion | OK ? |
| --- | --- |
| Box internet de son domicile | ✅ |
| Partage de connexion 4G/5G du téléphone | ✅ |
| Wifi de l'université | ❌ (adresse partagée, souvent déjà bloquée) |
| Plusieurs membres sur le même wifi | ❌ (ils partagent le même quota) |

---

## Étapes

**1. Récupérer le code et les films déjà collectés** (branche `p2-data`) :

```bash
git fetch
git checkout p2-data
git pull
```

**2. Préparer l'environnement Python** (une seule fois) :

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Sous Windows, la deuxième ligne devient `.venv\Scripts\activate`.

**3. Lancer les deux collectes**, chacune dans un onglet de terminal, en remplaçant `K` par sa part :

```bash
python -m movies.collect.youtube --shard K/5
```

```bash
python -m movies.collect.google_trends --shard K/5
```

Chaque ligne affiche l'avancement et une estimation de fin, par exemple :

```
youtube 520/2675 (19.4%) | 9.1 s per film | 5 h 29 min left | ends about Tue 15 Dec 21:40
```

**4. Empêcher l'ordinateur de se mettre en veille** pendant la collecte :
- Mac : laisser tourner `caffeinate -dims` dans un troisième onglet.
- Windows : Paramètres → Système → Alimentation → mise en veille « Jamais ».

**5. À la fin**, envoyer ses résultats (remplacer `K` par sa part) :

```bash
git pull
git add data/raw/youtube/youtube_shardKof5_progress.csv data/raw/google_trends/google_trends_shardKof5_progress.csv
git commit -m "Collecte partagée : part K/5"
git push
```

**Fichier d'étalonnage Google Trends.** Pendant la collecte, le script complète `data/raw/google_trends/google_trends_anchor_scales.csv` avec les rapports entre mots de référence qu'il mesure sur son ordinateur (voir `data/raw/google_trends/SOURCE.md`). Deux ordinateurs mesurent des valeurs un peu différentes (jusqu'à 5 % d'écart). Pour garder la trace des valeurs utilisées par sa part sans écraser la version commune :

```bash
cp data/raw/google_trends/google_trends_anchor_scales.csv data/raw/google_trends/google_trends_anchor_scales_shardKof5.csv
git checkout -- data/raw/google_trends/google_trends_anchor_scales.csv
git add data/raw/google_trends/google_trends_anchor_scales_shardKof5.csv
```

---

## Ce qui est normal

| Message | Signification | Action |
| --- | --- | --- |
| `1 video(s) refused (age_restricted)` | Bande-annonce interdite aux mineurs, ignorée | Aucune |
| `YouTube robot check … waiting 5 min` | YouTube vérifie qu'on n'est pas un robot ; le script attend puis réessaie | Aucune |
| `blocked by the server: pausing 30 min, resuming automatically about …` | Blocage temporaire ; le script reprend tout seul (pauses de 30 min à 3 h) | Aucune |
| `Google refused the request …, waiting 60 s` | Google limite les requêtes ; le script attend | Aucune |

**Si le terminal est fermé ou l'ordinateur redémarre** : relancer la même commande. Le script reprend là où il s'était arrêté, rien n'est perdu.

**Ne pas utiliser de compte YouTube ou Google** : les scripts fonctionnent sans connexion à un compte.

---

## Regroupement (P2)

Une fois les 5 parts envoyées, P2 regroupe tous les fichiers en un seul par source :

```bash
python -m movies.collect.combine youtube google_trends
```

Fichiers produits : `data/raw/youtube/youtube_<AAAAMMJJ>.csv` et `data/raw/google_trends/google_trends_<AAAAMMJJ>.csv`, une ligne par film.
