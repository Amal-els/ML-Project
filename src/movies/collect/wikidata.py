"""P5 — Wikidata (SPARQL, https://query.wikidata.org/). Données CC0.

Périmètre : les films (identifiant IMDb `tt…`) qui ont un budget (P2130) ou des
recettes (P2142) dans Wikidata, soit ~10 500 films.

Requêtes (testées les 12 et 13/12/2026, 1 à 11 s chacune ; limite serveur : 60 s) :

1. MONEY_QUERY (une par mesure : budget P2130, recettes P2142) — format LONG :
   une ligne par déclaration de montant, avec son unité (devise), son lieu
   (P3005 : monde Q13780930, USA Q30, autres pays…), sa date (P585) et son rang
   (PreferredRank / NormalRank / DeprecatedRank). Un film a souvent plusieurs
   recettes (monde, USA, par pays) : on garde tout, le choix se fait au nettoyage.
2. FILM_QUERIES — une valeur (ou une liste « A|B ») par film :
   prix et nominations (P166, P1411), distributeur (P750), œuvre adaptée (P144),
   série (P179), film précédent (P155), classification MPA (P1657),
   notes critiques Rotten Tomatoes / Metacritic (P444), Oscars, date de sortie
   (P577) et nombre d'articles Wikipedia (sitelinks).
3. LABEL_QUERY — noms anglais des codes Q (distributeurs, œuvres, séries,
   classifications), demandés par paquets après coup.

Le fichier brut = MONEY, avec les colonnes « film » jointes sur `film`
(répétées sur chaque ligne du film). Rien n'est filtré ni converti (contrat C2).

Pièges rencontrés :
- sans `hint:Query hint:optimizer "None"`, Blazegraph réordonne les jointures et
  dépasse la limite de temps, même sur 20 films ;
- demander les libellés dans les grosses requêtes multiplie le temps par 6 :
  on les demande à part, seulement pour les codes utiles ;
- le serveur accorde ~60 s de calcul par minute et par client : au-delà, HTTP 429.
  D'où la pause entre deux requêtes ;
- un BOM (caractère U+FEFF) en tête de requête = erreur de syntaxe.

Usage :
    python -m movies.collect.wikidata            # collecte complète -> data/raw/wikidata/
    python -m movies.collect.wikidata --test20   # 20 films de test, affichage seulement
"""

from __future__ import annotations

import argparse
import time

import pandas as pd
import requests

from movies import config
from movies.collect import read_id_list
from movies.ids import normalize_imdb_ids

SPARQL_URL = "https://query.wikidata.org/sparql"
HEADERS = {
    # Wikimedia refuse les requêtes sans User-Agent descriptif.
    "User-Agent": "student-data-mining-project/0.1 (educational use)",
    "Accept": "application/sparql-results+json",
}
ENTITY_PREFIX = "http://www.wikidata.org/entity/"
ONTOLOGY_PREFIX = "http://wikiba.se/ontology#"

PAUSE = 8  # secondes entre deux requêtes (limite de calcul du serveur public)
LABEL_BATCH = 400  # codes Q par requête de libellés

MEASURES = {"budget": "P2130", "revenue": "P2142"}
REVIEWERS = {"Q105584": "rt_scores", "Q150248": "metacritic_scores"}  # Rotten Tomatoes, Metacritic
ACADEMY_AWARDS = "Q19020"

# Les requêtes utilisent le formatage % (pas str.format : les accolades SPARQL le casseraient).
# %(values)s = bloc VALUES optionnel pour restreindre à une liste d'imdb_id.

MONEY_QUERY = """
SELECT ?film ?imdb_id ?measure ?amount ?unit ?place ?date ?rank WHERE {
  hint:Query hint:optimizer "None" .
  %(values)s
  ?film p:%(prop)s ?st .
  ?film wdt:P345 ?imdb_id .
  FILTER(STRSTARTS(?imdb_id, "tt"))
  ?st psv:%(prop)s ?v ; wikibase:rank ?rank .
  ?v wikibase:quantityAmount ?amount ; wikibase:quantityUnit ?unit .
  BIND("%(measure)s" AS ?measure)
  OPTIONAL { ?st pq:P3005 ?place . }
  OPTIONAL { ?st pq:P585 ?date . }
}
"""

# Sous-requête commune : les films du périmètre.
FILMS = """
  { SELECT DISTINCT ?film WHERE {
      %(values)s
      { ?film wdt:P2130 [] } UNION { ?film wdt:P2142 [] }
      ?film wdt:P345 ?imdb_id .
      FILTER(STRSTARTS(?imdb_id, "tt"))
  } }
"""


def _concat_query(prop: str, column: str) -> str:
    """Requête « liste de codes Q séparés par | » pour une propriété à valeurs multiples."""
    return f"""
SELECT ?film (GROUP_CONCAT(DISTINCT STRAFTER(STR(?x), "entity/"); separator="|") AS ?{column})
WHERE {{
  hint:Query hint:optimizer "None" .
  %(films)s
  ?film wdt:{prop} ?x .
}}
GROUP BY ?film
"""


# Nom de la requête -> texte. Chaque requête renvoie ?film + ses colonnes.
FILM_QUERIES: dict[str, str] = {
    "awards": """
SELECT ?film (COUNT(DISTINCT ?award) AS ?awards_wins)
             (COUNT(DISTINCT ?nomination) AS ?awards_nominations) WHERE {
  hint:Query hint:optimizer "None" .
  %(films)s
  OPTIONAL { ?film wdt:P166 ?award . }
  OPTIONAL { ?film wdt:P1411 ?nomination . }
}
GROUP BY ?film
""",
    "oscars": """
SELECT ?film (COUNT(DISTINCT ?win) AS ?oscar_wins)
             (COUNT(DISTINCT ?nomination) AS ?oscar_nominations) WHERE {
  hint:Query hint:optimizer "None" .
  %(films)s
  OPTIONAL { ?film wdt:P166 ?win . ?win wdt:P31/wdt:P279* wd:""" + ACADEMY_AWARDS + """ . }
  OPTIONAL { ?film wdt:P1411 ?nomination . ?nomination wdt:P31/wdt:P279* wd:""" + ACADEMY_AWARDS + """ . }
}
GROUP BY ?film
""",
    "distributors": _concat_query("P750", "distributors"),
    "based_on": _concat_query("P144", "based_on"),
    "series": _concat_query("P179", "series"),
    "follows": _concat_query("P155", "follows"),
    "mpa_rating": _concat_query("P1657", "mpa_rating"),
    # Une ligne par note : regroupée par critique dans `_reviews_wide`.
    "reviews": """
SELECT ?film ?reviewer ?score WHERE {
  hint:Query hint:optimizer "None" .
  %(films)s
  ?film p:P444 ?st .
  ?st ps:P444 ?score ; pq:P447 ?reviewer .
  FILTER(?reviewer IN (wd:Q105584, wd:Q150248))
}
""",
    # wdt: ne renvoie que les meilleures valeurs (jamais les valeurs obsolètes).
    "release_sitelinks": """
SELECT ?film ?sitelinks (MIN(?date) AS ?release_date_min) (COUNT(DISTINCT ?date) AS ?release_dates_count)
WHERE {
  hint:Query hint:optimizer "None" .
  %(films)s
  ?film wikibase:sitelinks ?sitelinks .
  OPTIONAL { ?film wdt:P577 ?date . }
}
GROUP BY ?film ?sitelinks
""",
}

# Colonnes de codes Q qui reçoivent une colonne de noms `<colonne>_label`.
LABELLED = ("distributors", "based_on", "series", "mpa_rating")

LABEL_QUERY = """
SELECT ?item ?label WHERE {
  VALUES ?item { %(items)s }
  OPTIONAL { ?item rdfs:label ?en . FILTER(LANG(?en) = "en") }
  OPTIONAL { ?item rdfs:label ?mul . FILTER(LANG(?mul) = "mul") }
  BIND(COALESCE(?en, ?mul) AS ?label)
}
"""


# --- Requêtes -------------------------------------------------------------------


def values_block(imdb_ids: list[str] | None) -> str:
    """Bloc VALUES pour restreindre une requête à des imdb_id (vide = tous les films)."""
    if not imdb_ids:
        return ""
    quoted = " ".join(f'"{i}"' for i in imdb_ids)
    return f"VALUES ?imdb_id {{ {quoted} }}"


def bindings_to_frame(payload: dict) -> pd.DataFrame:
    """Aplatit une réponse SPARQL JSON en DataFrame (valeurs en texte, préfixes retirés)."""
    columns = payload["head"]["vars"]
    rows = [{k: v["value"] for k, v in b.items()} for b in payload["results"]["bindings"]]
    df = pd.DataFrame(rows, columns=columns)
    for col in df.columns:
        # astype("string") : une colonne entièrement vide serait sinon de type float
        df[col] = (df[col].astype("string").str.replace(ENTITY_PREFIX, "", regex=False)
                          .str.replace(ONTOLOGY_PREFIX, "", regex=False))
    return df


def run_query(query: str, retries: int = 4, timeout: int = 90) -> pd.DataFrame:
    """Exécute une requête SPARQL ; réessaie sur erreur serveur ou 429 (trop de requêtes)."""
    for attempt in range(1, retries + 1):
        response = requests.get(SPARQL_URL, params={"query": query, "format": "json"},
                                headers=HEADERS, timeout=timeout)
        if response.status_code == 200:
            return bindings_to_frame(response.json())
        if response.status_code in (429, 500, 502, 503, 504) and attempt < retries:
            wait = int(response.headers.get("Retry-After", 20 * attempt))
            print(f"  HTTP {response.status_code}, nouvel essai dans {wait} s…")
            time.sleep(wait)
            continue
        raise RuntimeError(f"SPARQL HTTP {response.status_code} : {response.text[:500]}")
    raise RuntimeError("SPARQL : échec après plusieurs essais")


# --- Mise en forme (sans nettoyage) ---------------------------------------------


def _reviews_wide(reviews: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par film : notes RT et Metacritic telles que saisies, séparées par |."""
    columns = ["film", *REVIEWERS.values()]
    if reviews.empty:
        return pd.DataFrame(columns=columns)
    joined = (reviews.groupby(["film", "reviewer"])["score"]
                     .agg(lambda s: "|".join(dict.fromkeys(s.dropna())))
                     .unstack("reviewer")
                     .rename(columns=REVIEWERS)
                     .reset_index())
    return joined.reindex(columns=columns)


def collect_labels(codes: set[str]) -> dict[str, str]:
    """Nom anglais (ou multilingue) de chaque code Q, par paquets de LABEL_BATCH."""
    labels: dict[str, str] = {}
    ordered = sorted(codes)
    for start in range(0, len(ordered), LABEL_BATCH):
        chunk = ordered[start:start + LABEL_BATCH]
        items = " ".join(f"wd:{code}" for code in chunk)
        frame = run_query(LABEL_QUERY % {"items": items})
        labels.update(frame.dropna(subset=["label"]).set_index("item")["label"].to_dict())
        time.sleep(1)
    return labels


def label_column(codes: pd.Series, labels: dict[str, str]) -> pd.Series:
    """'Q1|Q2' -> 'nom 1|nom 2'. Un code sans nom garde son code ; un « | » dans un nom devient « / »."""
    def translate(cell):
        if pd.isna(cell) or cell == "":
            return pd.NA
        return "|".join(labels.get(code, code).replace("|", "/") for code in cell.split("|"))
    return codes.map(translate).astype("string")


# --- Collecte ---------------------------------------------------------------------


def collect(imdb_ids: list[str] | None = None) -> pd.DataFrame:
    """Collecte montants + caractéristiques des films ; renvoie le DataFrame brut (format long)."""
    values = values_block(imdb_ids)
    films = FILMS % {"values": values}

    money = []
    for measure, prop in MEASURES.items():
        print(f"Requête {measure} ({prop})…")
        money.append(run_query(MONEY_QUERY % {"prop": prop, "measure": measure, "values": values}))
        time.sleep(PAUSE)
    raw = pd.concat(money, ignore_index=True)

    for name, query in FILM_QUERIES.items():
        print(f"Requête {name}…")
        frame = run_query(query % {"films": films})
        if name == "reviews":
            frame = _reviews_wide(frame)
        raw = raw.merge(frame, on="film", how="left")
        time.sleep(PAUSE)

    codes = {code for col in LABELLED for cell in raw[col].dropna() for code in cell.split("|")}
    print(f"Libellés de {len(codes)} codes…")
    labels = collect_labels(codes)
    for col in LABELLED:
        position = raw.columns.get_loc(col) + 1
        raw.insert(position, f"{col}_label", label_column(raw[col], labels))

    # La valeur reste celle de Wikidata ; on vérifie seulement le format du contrat C1.
    raw["imdb_id"] = normalize_imdb_ids(raw["imdb_id"])
    return raw


def main(argv: list[str] | None = None) -> None:
    from movies.io import save_raw

    parser = argparse.ArgumentParser(description="Collecte Wikidata (P5)")
    parser.add_argument("--test20", action="store_true",
                        help="ne collecter que les 20 films de test, sans enregistrer")
    args = parser.parse_args(argv)

    if args.test20:
        ids = read_id_list(config.SAMPLE / "imdb_ids_test20.txt")
        df = collect(ids)
        per_film = df.drop_duplicates("imdb_id").set_index("imdb_id")
        with pd.option_context("display.width", 250, "display.max_columns", 40,
                               "display.max_colwidth", 40):
            print(per_film.drop(columns=["measure", "amount", "unit", "place", "date", "rank"]))
        print(f"\n{len(df)} lignes, {df.shape[1]} colonnes, "
              f"{df['imdb_id'].nunique()}/{len(ids)} films de test trouvés")
        return

    df = collect()
    path = save_raw(df, "wikidata")
    print(f"{len(df)} lignes, {df.shape[1]} colonnes, {df['imdb_id'].nunique()} films -> {path}")


if __name__ == "__main__":
    main()
