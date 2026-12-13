"""P3 — Collecteur de l'API TMDB (https://developer.themoviedb.org/docs).

Clé : TMDB_API_KEY dans .env (jamais dans le code ni dans git).

Stratégie (validée le 12/12/2026) :
  1. Les 20 films de data/sample, via /find/{imdb_id} (test de fusion de P2).
  2. Pour chaque année de 1970 à 2025 : /discover/movie trié par recettes
     décroissantes, page par page. Pour chaque film, UNE requête
     /movie/{id}?append_to_response=credits,keywords,release_dates.
     On arrête l'année dès qu'une page contient un film sans recettes
     (revenue = 0) : grâce au tri, tous les films suivants sont aussi à 0.

Stockage :
  - data/raw/tmdb/full/movies.jsonl : une réponse JSON complète par ligne.
    C'est la donnée vraiment brute (ignorée par git) et le point de reprise.
  - data/raw/tmdb/full/progress.json : les années terminées.
  - data/raw/tmdb/tmdb_<AAAAMMJJ>.csv : table aplatie construite depuis le
    JSONL, versionnée. Aucun nettoyage : les 0 et les listes vides restent.

Usage :
    python -m movies.collect.tmdb collect --sample     # test : 20 films (full/sample/)
    python -m movies.collect.tmdb collect --first-year 2010 --last-year 2010
    python -m movies.collect.tmdb collect              # tout ; relançable, reprend où il s'est arrêté
    python -m movies.collect.tmdb build                # écrit data/raw/tmdb/tmdb_<AAAAMMJJ>.csv
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Iterable, Iterator
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests

from movies import config
from movies.collect import read_id_list
from movies.ids import normalize_imdb_id
from movies.io import save_raw
from movies.schema import CSV_OPTIONS

API_URL = "https://api.themoviedb.org/3"
APPEND = "credits,keywords,release_dates"  # sous-requêtes ajoutées à /movie/{id}
LANGUAGE = "en-US"  # langue des titres et des noms de genres

FIRST_YEAR, LAST_YEAR = 1970, 2025
PAGE_SIZE = 20  # TMDB renvoie 20 films par page de /discover
MAX_DISCOVER_PAGE = 500  # TMDB refuse les pages au-delà de 500

MIN_INTERVAL = 0.1  # secondes entre deux requêtes -> au plus 10 requêtes/s
TIMEOUT = 20  # secondes avant d'abandonner une requête
MAX_ATTEMPTS = 5  # tentatives par requête (erreurs réseau, 429, 5xx)
DEFAULT_429_WAIT = 10.0  # attente si TMDB répond 429 sans en-tête Retry-After

FULL_DIR = config.RAW / "tmdb" / "full"
SAMPLE_DIR = FULL_DIR / "sample"
SAMPLE_IDS = config.SAMPLE / "imdb_ids_test20.txt"


class TMDBAuthError(RuntimeError):
    """La clé est refusée (401) : inutile de continuer."""


class TMDBRequestError(RuntimeError):
    """Une requête a échoué malgré toutes les tentatives."""


# --- 1. Envoyer les requêtes --------------------------------------------------


class TMDBClient:
    """Envoie les requêtes GET à l'API en respectant la limite de débit."""

    def __init__(self, api_key: str, min_interval: float = MIN_INTERVAL, session=None) -> None:
        self.api_key = api_key
        self.min_interval = min_interval
        self.session = session if session is not None else requests.Session()
        self.n_requests = 0
        self._last_call = 0.0

    def _wait_turn(self) -> None:
        """Attend si la requête précédente date de moins de `min_interval` secondes."""
        elapsed = time.monotonic() - self._last_call
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self._last_call = time.monotonic()

    def get(self, path: str, **params) -> dict | None:
        """GET {API_URL}/{path}. Renvoie le JSON, ou None si TMDB répond 404 (absent).

        Sécurité : l'URL envoyée contient la clé (paramètre api_key). Aucun message
        d'erreur ne reprend donc l'URL ni le texte des exceptions de `requests`.
        """
        params["api_key"] = self.api_key
        problem = ""
        for attempt in range(1, MAX_ATTEMPTS + 1):
            self._wait_turn()
            self.n_requests += 1
            try:
                response = self.session.get(f"{API_URL}/{path}", params=params, timeout=TIMEOUT)
            except requests.RequestException as exc:
                problem = type(exc).__name__  # pas str(exc) : il contient l'URL avec la clé
                time.sleep(2**attempt)  # attente croissante : 2, 4, 8, 16 s
                continue

            status = response.status_code
            if status == 200:
                try:
                    return response.json()
                except ValueError:
                    problem = "réponse JSON illisible"
                    time.sleep(2**attempt)
                    continue
            if status == 404:
                return None
            if status == 401:
                raise TMDBAuthError("TMDB refuse la clé (401) : vérifiez TMDB_API_KEY dans .env")
            if status == 429:
                problem = "429 trop de requêtes"
                time.sleep(_retry_after(response))
                continue
            if status >= 500:
                problem = f"erreur serveur {status}"
                time.sleep(2**attempt)
                continue
            raise TMDBRequestError(f"TMDB a répondu {status} pour /{path}")
        raise TMDBRequestError(f"échec après {MAX_ATTEMPTS} tentatives pour /{path} ({problem})")


def _retry_after(response) -> float:
    """Nombre de secondes à attendre après un 429 (en-tête Retry-After s'il existe)."""
    try:
        return max(float(response.headers.get("Retry-After", DEFAULT_429_WAIT)), 1.0)
    except (TypeError, ValueError):
        return DEFAULT_429_WAIT


def fetch_details(tmdb_id: int, client: TMDBClient) -> dict | None:
    """Fiche complète d'un film (+ crédits, mots-clés, dates de sortie) en UNE requête."""
    return client.get(f"movie/{tmdb_id}", append_to_response=APPEND, language=LANGUAGE)


def find_tmdb_id(imdb_id: str, client: TMDBClient) -> int | None:
    """Identifiant TMDB correspondant à un imdb_id, ou None si TMDB ne le connaît pas."""
    data = client.get(f"find/{imdb_id}", external_source="imdb_id")
    results = (data or {}).get("movie_results") or []
    return results[0]["id"] if results else None


def fetch_movie(imdb_id: str, client: TMDBClient) -> dict | None:
    """Fiche TMDB d'un film à partir de son imdb_id (2 requêtes), ou None s'il est absent."""
    tmdb_id = find_tmdb_id(imdb_id, client)
    return None if tmdb_id is None else fetch_details(tmdb_id, client)


def discover_page(year: int, page: int, client: TMDBClient) -> dict | None:
    """Une page (20 films) de /discover/movie pour une année, triée par recettes décroissantes."""
    return client.get(
        "discover/movie",
        primary_release_year=year,
        sort_by="revenue.desc",
        include_adult="false",
        include_video="false",
        language=LANGUAGE,
        page=page,
    )


# --- 2. Conserver les réponses brutes (et pouvoir reprendre) ------------------


def read_records(path: Path) -> Iterator[dict]:
    """Lit le JSONL ligne par ligne. Une ligne coupée par une interruption est ignorée."""
    if not path.exists():
        return
    with path.open(encoding="utf-8") as file:
        for line in file:
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


class RawStore:
    """Réponses brutes de TMDB (movies.jsonl) et années terminées (progress.json)."""

    def __init__(self, folder: Path = FULL_DIR) -> None:
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.movies_path = self.folder / "movies.jsonl"
        self.progress_path = self.folder / "progress.json"
        self._repair_last_line()

        # Ce qui est déjà collecté, relu depuis le disque : c'est ce qui permet la reprise.
        self.revenue_by_id: dict[int, int] = {}  # id TMDB -> recettes (pour la règle d'arrêt)
        self.imdb_ids: set[str] = set()
        for record in read_records(self.movies_path):
            self._remember(record["response"])
        self.years_done: set[int] = set()
        if self.progress_path.exists():
            progress = json.loads(self.progress_path.read_text(encoding="utf-8"))
            self.years_done = set(progress["years_done"])

    def _repair_last_line(self) -> None:
        """Si une coupure a laissé une ligne incomplète, on passe à la ligne suivante
        pour que le prochain film ne soit pas collé derrière."""
        if self.movies_path.exists() and self.movies_path.stat().st_size > 0:
            with self.movies_path.open("rb") as file:
                file.seek(-1, 2)  # dernier octet du fichier
                if file.read(1) != b"\n":
                    with self.movies_path.open("ab") as out:
                        out.write(b"\n")

    def _remember(self, movie: dict) -> None:
        self.revenue_by_id[movie["id"]] = movie.get("revenue") or 0
        imdb_id = normalize_imdb_id(movie.get("imdb_id"))
        if imdb_id:
            self.imdb_ids.add(imdb_id)

    def add(self, movie: dict, origin: str, discover_year: int | None = None,
            discover_rank: int | None = None) -> None:
        """Ajoute une réponse brute à la fin du JSONL (écrite tout de suite sur le disque)."""
        record = {
            "collected_at": datetime.now().isoformat(timespec="seconds"),
            "origin": origin,  # "find" (liste d'imdb_id) ou "discover"
            "discover_year": discover_year,
            "discover_rank": discover_rank,
            "response": movie,
        }
        with self.movies_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
        self._remember(movie)

    def mark_year_done(self, year: int) -> None:
        """Note l'année comme terminée. Écriture dans un fichier temporaire puis
        remplacement : une coupure ne peut pas laisser progress.json à moitié écrit."""
        self.years_done.add(year)
        tmp = self.progress_path.with_suffix(".tmp")
        tmp.write_text(json.dumps({"years_done": sorted(self.years_done)}, indent=1),
                       encoding="utf-8")
        tmp.replace(self.progress_path)


# --- 3. Collecter ---------------------------------------------------------------


def collect_ids(imdb_ids: Iterable[str], client: TMDBClient, store: RawStore) -> list[str]:
    """Collecte une liste d'imdb_id (via /find). Renvoie ceux que TMDB ne connaît pas."""
    not_found = []
    for imdb_id in imdb_ids:
        if imdb_id in store.imdb_ids:  # déjà collecté lors d'un lancement précédent
            continue
        movie = fetch_movie(imdb_id, client)
        if movie is None:
            not_found.append(imdb_id)
            continue
        store.add(movie, origin="find")
    return not_found


def collect_year(year: int, client: TMDBClient, store: RawStore) -> dict:
    """Collecte les films d'une année ayant des recettes. Renvoie un petit bilan.

    L'année n'est marquée terminée que si aucun film n'a échoué : au prochain
    lancement, elle sera reprise et seuls les films manquants seront demandés.
    """
    stats = {"year": year, "pages": 0, "new": 0, "failed": 0}
    page, last_page = 1, MAX_DISCOVER_PAGE
    while page <= last_page:
        data = discover_page(year, page, client)
        if data is None:
            break
        last_page = min(data.get("total_pages") or 0, MAX_DISCOVER_PAGE)
        stats["pages"] += 1

        reached_zero_revenue = False
        for position, item in enumerate(data.get("results") or [], start=1):
            tmdb_id = item["id"]
            if tmdb_id in store.revenue_by_id:  # déjà collecté (reprise)
                revenue = store.revenue_by_id[tmdb_id]
            else:
                try:
                    movie = fetch_details(tmdb_id, client)
                except TMDBRequestError as exc:
                    print(f"  ! film TMDB {tmdb_id} ignoré pour l'instant : {exc}")
                    stats["failed"] += 1
                    continue
                if movie is None:  # supprimé de TMDB entre-temps
                    continue
                store.add(movie, "discover", year, (page - 1) * PAGE_SIZE + position)
                stats["new"] += 1
                revenue = movie.get("revenue") or 0
            if revenue == 0:
                reached_zero_revenue = True

        if reached_zero_revenue:  # tri par recettes : la suite est à 0
            break
        page += 1

    if stats["failed"] == 0:
        store.mark_year_done(year)
    return stats


def collect(imdb_ids: Iterable[str] = (), years: Iterable[int] = (),
            client: TMDBClient | None = None, store: RawStore | None = None) -> RawStore:
    """Collecte d'abord une liste d'imdb_id, puis des années entières. Relançable."""
    client = client or TMDBClient(config.api_key("TMDB_API_KEY"))
    store = store or RawStore()
    start = time.monotonic()

    imdb_ids = list(imdb_ids)
    if imdb_ids:
        not_found = collect_ids(imdb_ids, client, store)
        print(f"Liste d'imdb_id : {len(imdb_ids)} demandés, absents de TMDB : {not_found or 'aucun'}")

    for year in years:
        if year in store.years_done:
            continue
        s = collect_year(year, client, store)
        minutes = (time.monotonic() - start) / 60
        print(f"{year} : {s['pages']} pages, {s['new']} nouveaux films, {s['failed']} échecs"
              f" | total {len(store.revenue_by_id)} films, {client.n_requests} requêtes,"
              f" {minutes:.1f} min")
    return store


# --- 4. Construire la table CSV à partir du JSONL ------------------------------

RAW_COLUMNS = (
    "imdb_id", "imdb_id_tmdb", "id",
    "title", "original_title", "release_date", "status", "runtime",
    "original_language", "origin_country", "adult",
    "budget", "revenue",
    "genres", "production_companies", "production_countries", "spoken_languages",
    "keywords", "belongs_to_collection",
    "directors", "cast_top5", "cast_count", "crew_count",
    "release_dates_us",
    "vote_average", "vote_count", "popularity",
    "collected_at", "origin", "discover_year", "discover_rank",
)


# Colonne brute -> colonne canonique (C3). Même contenu que le tableau de SOURCE.md ;
# P2 peut le reprendre tel quel dans merge.COLUMN_MAPS["tmdb"].
RAW_TO_CANONICAL = {
    "title": "title",
    "original_title": "original_title",
    "release_date": "release_date",
    "runtime": "runtime_min",
    "original_language": "original_language",
    "production_countries": "countries",
    "production_companies": "production_companies",
    "directors": "director",
    "genres": "genres",
    "budget": "budget_usd",
    "revenue": "revenue_usd",
    "vote_average": "tmdb_vote_average",
    "vote_count": "tmdb_vote_count",
    "popularity": "tmdb_popularity",
}


def _to_json(values: list | None) -> str | None:
    """Liste Python -> texte JSON (accents conservés). None si le champ est absent."""
    return None if values is None else json.dumps(values, ensure_ascii=False)


def _pluck(items: list[dict] | None, key: str) -> list | None:
    """[{"id": 18, "name": "Drama"}, …] -> ["Drama", …] (avec key="name")."""
    return None if items is None else [item.get(key) for item in items]


def _us_release_dates(movie: dict) -> list | None:
    """Entrées de sortie aux États-Unis (dates, type de sortie, classification PG-13…)."""
    block = movie.get("release_dates")
    if block is None:
        return None
    for country in block.get("results") or []:
        if country.get("iso_3166_1") == "US":
            return country.get("release_dates")
    return None


def flatten(record: dict) -> dict:
    """Une ligne du JSONL -> une ligne du CSV brut. On extrait, on ne corrige rien."""
    movie = record["response"]
    credits = movie.get("credits")
    keywords = movie.get("keywords")
    collection = movie.get("belongs_to_collection")

    row = {
        "imdb_id": normalize_imdb_id(movie.get("imdb_id")),  # format du contrat C1
        "imdb_id_tmdb": movie.get("imdb_id"),  # valeur telle que reçue
        "id": movie.get("id"),
        "title": movie.get("title"),
        "original_title": movie.get("original_title"),
        "release_date": movie.get("release_date"),
        "status": movie.get("status"),
        "runtime": movie.get("runtime"),
        "original_language": movie.get("original_language"),
        "origin_country": _to_json(movie.get("origin_country")),
        "adult": movie.get("adult"),
        "budget": movie.get("budget"),
        "revenue": movie.get("revenue"),
        "genres": _to_json(_pluck(movie.get("genres"), "name")),
        "production_companies": _to_json(_pluck(movie.get("production_companies"), "name")),
        # Pays et langues : codes ISO (le champ "name" des langues est dans la langue
        # elle-même, ex. "日本語", moins pratique que "ja").
        "production_countries": _to_json(_pluck(movie.get("production_countries"), "iso_3166_1")),
        "spoken_languages": _to_json(_pluck(movie.get("spoken_languages"), "iso_639_1")),
        "keywords": None if keywords is None else _to_json(_pluck(keywords.get("keywords"), "name")),
        "belongs_to_collection": collection.get("name") if collection else None,
        "directors": None,
        "cast_top5": None,
        "cast_count": None,
        "crew_count": None,
        "release_dates_us": _to_json(_us_release_dates(movie)),
        "vote_average": movie.get("vote_average"),
        "vote_count": movie.get("vote_count"),
        "popularity": movie.get("popularity"),
        "collected_at": record.get("collected_at"),
        "origin": record.get("origin"),
        "discover_year": record.get("discover_year"),
        "discover_rank": record.get("discover_rank"),
    }
    if credits is not None:
        crew = credits.get("crew") or []
        cast = sorted(credits.get("cast") or [], key=lambda p: p.get("order", 10**6))
        row["directors"] = _to_json([p.get("name") for p in crew if p.get("job") == "Director"])
        row["cast_top5"] = _to_json([p.get("name") for p in cast[:5]])
        row["cast_count"] = len(cast)
        row["crew_count"] = len(crew)
    return row


def build_table(movies_path: Path) -> pd.DataFrame:
    """Table brute (une ligne par réponse TMDB) à partir du JSONL."""
    rows = [flatten(record) for record in read_records(movies_path)]
    df = pd.DataFrame(rows, columns=list(RAW_COLUMNS))
    # Entiers « nullables » : sans ça, une seule valeur manquante transforme
    # toute la colonne en réels (2010 -> 2010.0) dans le CSV.
    for col in ("cast_count", "crew_count", "discover_year", "discover_rank"):
        df[col] = df[col].astype("Int64")
    return df


# --- 5. Ligne de commande -----------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Collecte TMDB (P3)")
    sub = parser.add_subparsers(dest="command", required=True)
    p_collect = sub.add_parser("collect", help="interroger l'API (relançable)")
    p_collect.add_argument("--sample", action="store_true",
                           help="seulement les 20 films de data/sample, dans full/sample/")
    p_collect.add_argument("--first-year", type=int, default=FIRST_YEAR)
    p_collect.add_argument("--last-year", type=int, default=LAST_YEAR)
    p_build = sub.add_parser("build", help="construire le CSV brut depuis le JSONL")
    p_build.add_argument("--sample", action="store_true")
    args = parser.parse_args(argv)

    folder = SAMPLE_DIR if args.sample else FULL_DIR
    if args.command == "collect":
        years = [] if args.sample else range(args.first_year, args.last_year + 1)
        try:
            collect(read_id_list(SAMPLE_IDS), years, store=RawStore(folder))
        except RuntimeError as exc:  # clé absente ou refusée, ou requête en échec répété
            print(f"ARRÊT : {exc}\nRelancez la même commande : la collecte reprendra où elle s'est arrêtée.")
            return 1
        return 0

    df = build_table(folder / "movies.jsonl")
    if args.sample:
        path = folder / "tmdb_sample.csv"
        df.to_csv(path, **CSV_OPTIONS)
    else:
        # Contrat C2 : le nom porte la date de COLLECTE (dernier film reçu),
        # pas la date du jour où l'on construit le CSV.
        collected_on = pd.to_datetime(df["collected_at"]).max().date()
        path = save_raw(df, "tmdb", collected_on)
    print(f"{len(df)} lignes, {df.shape[1]} colonnes -> {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
