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
    python -m movies.collect.wikidata --films    # une ligne par film -> data/interim/wikidata_films.csv
"""

from __future__ import annotations

import argparse
import re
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


# --- Une ligne par film (pour la fusion de P2) ------------------------------------
#
# Lecture des conventions de Wikidata (codes Q, rangs, lieux, formats des notes),
# sans correction des valeurs : les montants minuscules, la conversion des devises
# et le filtre sur les années restent au nettoyage (P3), qui voit toutes les sources.

USD = "Q4917"
WORLDWIDE = "Q13780930"
DEPRECATED, PREFERRED = "DeprecatedRank", "PreferredRank"
FILM_TABLE_PATH = config.INTERIM / "wikidata_films.csv"

# Entrées de P179 qui ne sont pas des franchises : listes et catalogues de studio.
NOT_A_SERIES = re.compile(r"^list of|greatest films|feature films?$|productions$", re.IGNORECASE)

# Les cinq grands studios (« Big Five ») et leurs filiales de distribution en salle.
# Exclus volontairement : plateformes (Disney+, Paramount+), télévision.
MAJOR_STUDIO = re.compile(
    r"warner bros|new line cinema"                                   # Warner Bros. Discovery
    r"|universal pictures|focus features"                            # Comcast / NBCUniversal
    r"|paramount pictures|paramount vantage"                         # Paramount
    r"|walt disney (studios|pictures)|buena vista|touchstone"        # Disney
    r"|20th century|twentieth century"                               # Disney (ex-Fox)
    r"|columbia pictures|tristar|sony pictures(?! television)",      # Sony
    re.IGNORECASE,
)

# Anciennes classifications MPA -> équivalent actuel ; ordre du moins au plus restrictif.
MPA_MODERN = {"GP": "PG", "M": "PG", "M/PG": "PG", "X": "NC-17"}
MPA_ORDER = ("G", "PG", "PG-13", "R", "NC-17")

_SCORE = re.compile(r"^(\d+(?:[.,]\d+)?)\s*(%|/\s*(\d+(?:[.,]\d+)?))?$")

FILM_COLUMNS = (
    "imdb_id", "wikidata_id",
    "budget_usd", "revenue_usd", "revenue_scope", "release_date",
    "awards_wins", "awards_nominations", "oscar_wins", "oscar_nominations",
    "distributors", "major_studio", "is_adaptation", "is_franchise", "is_sequel",
    "mpa_rating", "rt_score", "rt_average", "metascore", "sitelinks",
)


def parse_score(text: object) -> tuple[float, float] | None:
    """Lit une note telle que saisie -> (valeur, échelle), ou None si illisible.

    >>> parse_score("93%"), parse_score("8.1/10"), parse_score("74/100")
    ((93.0, 100.0), (8.1, 10.0), (74.0, 100.0))
    >>> parse_score("9.3"), parse_score("7,3/10"), parse_score("tbd/100")
    ((9.3, 10.0), (7.3, 10.0), None)
    """
    if text is None or pd.isna(text):
        return None
    match = _SCORE.match(str(text).strip())
    if match is None:
        return None
    value = float(match.group(1).replace(",", "."))
    if match.group(2) == "%":
        return value, 100.0
    if match.group(3):
        return value, float(match.group(3).replace(",", "."))
    return value, (10.0 if value <= 10 else 100.0)  # nombre seul : l'échelle se devine


def _scores(cell: object) -> list[tuple[float, float]]:
    if cell is None or pd.isna(cell):
        return []
    return [s for s in (parse_score(t) for t in str(cell).split("|")) if s is not None]


def rt_from_cell(cell: object) -> tuple[float | None, float | None]:
    """Cellule `rt_scores` -> (Tomatometer 0-100, note moyenne 0-10). Médiane si plusieurs."""
    scores = _scores(cell)
    percent = [v for v, scale in scores if scale == 100]
    average = [v for v, scale in scores if scale == 10]
    median = lambda values: float(pd.Series(values).median()) if values else None
    return median(percent), median(average)


def metascore_from_cell(cell: object) -> float | None:
    """Cellule `metacritic_scores` -> note 0-100 (une note sur 10 est ramenée sur 100)."""
    values = [v * 100 / scale for v, scale in _scores(cell) if scale > 0]
    return float(pd.Series(values).median()) if values else None


def mpa_from_cell(cell: object) -> str | None:
    """'PG-13|R' -> 'PG-13' : la moins restrictive (en général la version sortie en salle)."""
    if cell is None or pd.isna(cell):
        return None
    labels = {MPA_MODERN.get(label, label) for label in str(cell).split("|")}
    known = [label for label in MPA_ORDER if label in labels]
    return known[0] if known else None


def is_franchise_cell(cell: object) -> int:
    """1 si au moins une série qui n'est ni une liste ni un catalogue de studio."""
    if cell is None or pd.isna(cell):
        return 0
    return int(any(not NOT_A_SERIES.search(name) for name in str(cell).split("|")))


def major_studio_cell(cell: object) -> int | None:
    """1 si un grand studio distribue le film, 0 sinon, <NA> si aucun distributeur connu."""
    if cell is None or pd.isna(cell):
        return None
    return int(any(MAJOR_STUDIO.search(name) for name in str(cell).split("|")))


def _usable_amounts(raw: pd.DataFrame, measure: str) -> pd.DataFrame:
    """Montants en USD, non obsolètes, pour une mesure, avec colonnes d'aide au tri."""
    rows = raw[(raw["measure"] == measure) & (raw["unit"] == USD) & (raw["rank"] != DEPRECATED)]
    return rows.assign(
        _amount=pd.to_numeric(rows["amount"], errors="coerce"),
        _preferred=rows["rank"] == PREFERRED,
        _date=pd.to_datetime(rows["date"], errors="coerce", utc=True),
    ).dropna(subset=["_amount"])


def select_budget(raw: pd.DataFrame) -> pd.Series:
    """Budget par imdb_id : valeurs préférées s'il y en a, puis médiane (fourchettes)."""
    rows = _usable_amounts(raw, "budget")
    has_preferred = rows.groupby("imdb_id")["_preferred"].transform("any")
    rows = rows[~has_preferred | rows["_preferred"]]
    return rows.groupby("imdb_id")["_amount"].median().rename("budget_usd")


def select_revenue(raw: pd.DataFrame) -> pd.DataFrame:
    """Recettes par imdb_id : monde, sinon lieu non précisé (jamais un seul pays) ;
    puis rang préféré, date la plus récente, montant le plus grand."""
    rows = _usable_amounts(raw, "revenue")
    rows = rows[(rows["place"] == WORLDWIDE) | rows["place"].isna()]
    rows = rows.assign(_worldwide=rows["place"] == WORLDWIDE)
    rows = rows.sort_values(["imdb_id", "_worldwide", "_preferred", "_date", "_amount"],
                            ascending=[True, False, False, False, False], na_position="last")
    best = rows.drop_duplicates("imdb_id").set_index("imdb_id")
    return pd.DataFrame({
        "revenue_usd": best["_amount"],
        "revenue_scope": best["_worldwide"].map({True: "worldwide", False: "unspecified"}),
    })


def to_film_table(raw: pd.DataFrame) -> pd.DataFrame:
    """Fichier brut Wikidata (format long) -> une ligne par imdb_id, noms canoniques.

    Colonnes : voir FILM_COLUMNS et data/raw/wikidata/SOURCE.md. Un montant absent
    (pas de valeur en USD utilisable) reste vide ; rien n'est inventé.
    """
    films = raw.drop_duplicates("imdb_id").set_index("imdb_id")
    rt = films["rt_scores"].map(rt_from_cell)

    table = pd.DataFrame(index=films.index)
    table["wikidata_id"] = films["film"]
    table = table.join(select_budget(raw)).join(select_revenue(raw))
    table["release_date"] = films["release_date_min"].str[:10]
    for col in ("awards_wins", "awards_nominations", "oscar_wins", "oscar_nominations", "sitelinks"):
        table[col] = pd.to_numeric(films[col], errors="coerce").astype("Int64")
    table["distributors"] = films["distributors_label"]
    table["major_studio"] = films["distributors_label"].map(major_studio_cell).astype("Int64")
    table["is_adaptation"] = films["based_on"].notna().astype("Int64")
    table["is_franchise"] = films["series_label"].map(is_franchise_cell).astype("Int64")
    table["is_sequel"] = films["follows"].notna().astype("Int64")
    table["mpa_rating"] = films["mpa_rating_label"].map(mpa_from_cell).astype("string")
    table["rt_score"] = rt.map(lambda pair: pair[0]).astype(float)
    table["rt_average"] = rt.map(lambda pair: pair[1]).astype(float)
    table["metascore"] = films["metacritic_scores"].map(metascore_from_cell).astype(float)

    return table.reset_index().reindex(columns=list(FILM_COLUMNS))


def main(argv: list[str] | None = None) -> None:
    from movies.io import latest_raw, read_csv, save_dataset, save_raw

    parser = argparse.ArgumentParser(description="Collecte Wikidata (P5)")
    parser.add_argument("--test20", action="store_true",
                        help="ne collecter que les 20 films de test, sans enregistrer")
    parser.add_argument("--films", action="store_true",
                        help="construire data/interim/wikidata_films.csv depuis le dernier brut")
    args = parser.parse_args(argv)

    if args.films:
        source = latest_raw("wikidata")
        table = to_film_table(read_csv(source, dtype=str))
        save_dataset(table, FILM_TABLE_PATH)
        both = table["budget_usd"].notna() & table["revenue_usd"].notna()
        print(f"{source.name} -> {FILM_TABLE_PATH} : {len(table)} films, "
              f"{int(both.sum())} avec budget et recettes en USD")
        return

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
