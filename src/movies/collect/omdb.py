"""Collecteur de l'API OMDb (https://www.omdbapi.com/).

Clé : OMDB_API_KEY dans .env (jamais dans le code ni dans git).
Endpoint : GET https://www.omdbapi.com/?i=<imdb_id>&apikey=<clé>
(valeurs par défaut de l'API : plot=short, r=json).

Le plan gratuit autorise 1 000 requêtes par jour : la collecte est partielle et
se fait en plusieurs jours. La liste des films à demander est figée dans
data/raw/omdb/targets.csv, dans un ordre qui rend utile tout résultat partiel :
  0. les 20 films de data/sample (test de fusion) ;
  1. les films de la v0 qui ont un budget ET des recettes mondiales > 0,
     dans un ordre aléatoire à graine fixe ;
  2. tous les autres films de la v0, mélangés de la même façon.
Ce qui est collecté avant l'échéance est donc un échantillon aléatoire de son groupe.

Stockage :
  - data/raw/omdb/full/responses.jsonl : une ligne par film demandé, avec la
    réponse JSON exacte (ignoré par git) ; c'est aussi le point de reprise ;
  - data/raw/omdb/full/runs.jsonl : le bilan de chaque lancement ;
  - data/raw/omdb/omdb_<AAAAMMJJ>.csv : table construite depuis le JSONL, versionnée.
    Seules transformations : la colonne `imdb_id` (C1) et "N/A" -> cellule vide (C5).

Usage :
    python -m movies.collect.omdb targets --from data/interim/movies_merged_v0.csv
    python -m movies.collect.omdb collect --max-requests 1000   # relançable chaque jour
    python -m movies.collect.omdb build
    python -m movies.collect.omdb audit

Collecte partagée (4 personnes x 3 clés = 12 tranches, voir docs/collecte_omdb.md) :
    python -m movies.collect.omdb collect --user 2      # chacun lance SA part (1 à 4)
    python -m movies.collect.omdb merge                 # P4 : rassemble les tranches, puis build
La liste des films est coupée en 12 tranches par le rang (rang modulo 12) : un film
appartient à une seule tranche, donc à une seule clé. Aucune requête n'est dupliquée.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sys
import time
from collections import Counter
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests

from movies import config
from movies.collect import read_id_list
from movies.ids import is_valid_imdb_id, normalize_imdb_id
from movies.io import save_raw
from movies.schema import CSV_OPTIONS, MISSING_TOKENS

API_URL = "https://www.omdbapi.com/"
DAILY_LIMIT = 1000  # requêtes par jour avec une clé gratuite

MIN_INTERVAL = 0.2  # secondes entre deux requêtes -> au plus 5 requêtes/s
TIMEOUT = 20  # secondes avant d'abandonner une requête
MAX_ATTEMPTS = 5  # tentatives par film (erreurs réseau, 429, 5xx)
DEFAULT_429_WAIT = 10.0  # attente après un 429 sans en-tête Retry-After
MAX_CONSECUTIVE_FAILURES = 3  # au-delà, le réseau ou l'API est en panne : on s'arrête

SEED = 20261213  # graine du mélange des groupes 1 et 2 (ne pas changer en cours de collecte)

OMDB_DIR = config.RAW / "omdb"
FULL_DIR = OMDB_DIR / "full"
# Le nom ne commence pas par "omdb_" : io.latest_raw("omdb") le prendrait pour le brut.
TARGETS_PATH = OMDB_DIR / "targets.csv"
SAMPLE_IDS = config.SAMPLE / "imdb_ids_test20.txt"
# Collecte partagée : une tranche par clé, un fichier par tranche (versionné, sans conflit).
SHARD_DIR = OMDB_DIR / "shards"
N_USERS = 4  # personnes qui collectent
KEYS_PER_USER = 3  # clés (adresses e-mail) par personne : OMDB_API_KEY_1, _2, _3

# Champs d'une réponse OMDb, dans l'ordre de l'API.
OMDB_FIELDS = (
    "Title", "Year", "Rated", "Released", "Runtime", "Genre", "Director", "Writer",
    "Actors", "Plot", "Language", "Country", "Awards", "Poster", "Ratings", "Metascore",
    "imdbRating", "imdbVotes", "imdbID", "Type", "DVD", "BoxOffice", "Production", "Website",
)
# Valeur de "Source" dans Ratings -> colonne extraite (la chaîne "Value" telle que reçue).
RATING_COLUMNS = {
    "Internet Movie Database": "rating_imdb",
    "Rotten Tomatoes": "rating_rotten_tomatoes",
    "Metacritic": "rating_metacritic",
}
MISSING = "N/A"  # valeur manquante d'OMDb, écrite en cellule vide (C5)

# Colonne brute -> colonne canonique (C3), renommage seul : le contenu doit encore
# être converti au nettoyage (dates "16 Jul 2010", "148 min", "1,234,567", "$292,576,195",
# listes séparées par ", "). BoxOffice est la recette AUX ÉTATS-UNIS, pas revenue_usd.
# Awards n'est pas renommé : awards_wins et awards_nominations se calculent en l'analysant.
RAW_TO_CANONICAL = {
    "Title": "title",
    "Year": "year",
    "Released": "release_date",
    "Runtime": "runtime_min",
    "Genre": "genres",
    "Director": "director",
    "Actors": "main_actors",
    "Country": "countries",
    "Rated": "content_rating",
    "imdbRating": "imdb_rating",
    "imdbVotes": "imdb_votes",
    "Metascore": "metascore",
    "rating_rotten_tomatoes": "rt_score",
    "BoxOffice": "us_gross_usd",
}


class OMDbError(RuntimeError):
    """Erreur du collecteur OMDb. Les messages ne contiennent jamais la clé."""


class OMDbAuthError(OMDbError):
    """Clé refusée : inutile de continuer."""


class OMDbQuotaReached(OMDbError):
    """Quota journalier atteint : ce n'est pas une propriété du film, on s'arrête."""


class OMDbRequestError(OMDbError):
    """Un film a échoué malgré toutes les tentatives."""


class OMDbBudgetReached(OMDbError):
    """Le nombre de requêtes autorisé pour ce lancement (--max-requests) est atteint."""


# --- 1. Envoyer les requêtes --------------------------------------------------


class OMDbClient:
    """Envoie les requêtes à OMDb en respectant le débit et le budget de requêtes."""

    def __init__(self, api_key: str, min_interval: float = MIN_INTERVAL, session=None,
                 max_requests: int | None = None) -> None:
        self.api_key = api_key
        self.min_interval = min_interval
        self.session = session if session is not None else requests.Session()
        self.max_requests = max_requests  # None : pas de limite
        self.n_requests = 0  # requêtes HTTP réellement envoyées, nouvelles tentatives comprises
        self._last_call = 0.0

    def _wait_turn(self) -> None:
        """Attend si la requête précédente date de moins de `min_interval` secondes."""
        elapsed = time.monotonic() - self._last_call
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self._last_call = time.monotonic()

    def get(self, imdb_id: str) -> tuple[str, dict]:
        """Demande un film. Renvoie ("ok", réponse) ou ("absent", réponse avec "Error").

        Sécurité : l'URL envoyée contient la clé (paramètre apikey). Aucun message
        ne reprend donc l'URL ni le texte des exceptions de `requests`, et les
        exceptions sont levées hors des blocs `except` (pas de chaînage).
        """
        params = {"i": imdb_id, "apikey": self.api_key}
        problem = ""
        for attempt in range(1, MAX_ATTEMPTS + 1):
            if self.max_requests is not None and self.n_requests >= self.max_requests:
                raise OMDbBudgetReached(f"{self.max_requests} requêtes envoyées")
            if attempt > 1:
                time.sleep(wait)
            self._wait_turn()
            self.n_requests += 1
            wait = 2.0**attempt  # attente avant la tentative suivante : 2, 4, 8, 16 s
            try:
                response = self.session.get(API_URL, params=params, timeout=TIMEOUT)
            except requests.RequestException as exc:
                problem = type(exc).__name__  # pas str(exc) : il contient l'URL avec la clé
                continue

            status = response.status_code
            if status == 429:
                problem = "429 trop de requêtes"
                wait = _retry_after(response)
                continue
            if status >= 500:
                problem = f"erreur serveur {status}"
                continue
            payload = _json_or_none(response)
            outcome = classify(status, payload)
            if outcome in ("ok", "absent"):
                return outcome, payload
            if outcome == "quota":
                raise OMDbQuotaReached("OMDb : quota journalier atteint (« "
                                       f"{payload.get('Error')} »)")
            if outcome == "auth":
                raise OMDbAuthError(
                    f"OMDb refuse la clé ({status}) : vérifiez OMDB_API_KEY dans .env "
                    "et que la clé a été activée par le lien reçu par e-mail")
            if status == 200:  # JSON illisible : on réessaie
                problem = "réponse JSON illisible"
                continue
            raise OMDbRequestError(f"OMDb a répondu {status} pour {imdb_id}")
        raise OMDbRequestError(f"échec après {MAX_ATTEMPTS} tentatives pour {imdb_id} ({problem})")


def _json_or_none(response) -> dict | None:
    try:
        payload = response.json()
    except ValueError:
        return None
    return payload if isinstance(payload, dict) else None


def _retry_after(response) -> float:
    """Secondes à attendre après un 429 (en-tête Retry-After s'il existe)."""
    try:
        return max(float(response.headers.get("Retry-After", DEFAULT_429_WAIT)), 1.0)
    except (TypeError, ValueError):
        return DEFAULT_429_WAIT


def classify(status: int, payload: dict | None) -> str | None:
    """Range une réponse : "ok", "absent", "quota", "auth" ou None (inattendue).

    Les messages d'erreur d'OMDb ne sont pas documentés : on se fonde sur le code
    HTTP et sur le texte (sans tenir compte de la casse). Messages observés :
    401 "Invalid API key!", 401 "Request limit reached!",
    200 "Incorrect IMDb ID." ou "Error getting data.".
    """
    if payload is None:
        return "auth" if status == 401 else None
    error = str(payload.get("Error", "")).lower()
    if "limit" in error:
        return "quota"
    if status == 401 or "api key" in error:
        return "auth"
    if status != 200:
        return None
    flag = str(payload.get("Response", "")).lower()
    if flag == "true":
        return "ok"
    if flag == "false":
        return "absent"
    return None


def fetch_movie(imdb_id: str, client: OMDbClient) -> tuple[str, dict]:
    """Réponse OMDb pour un film : ("ok", fiche) ou ("absent", réponse d'erreur)."""
    return client.get(imdb_id)


# --- 2. Conserver les réponses brutes (et pouvoir reprendre) ------------------


def read_records(path: Path) -> Iterator[dict]:
    """Lit un JSONL ligne par ligne. Une ligne coupée par une interruption est ignorée."""
    path = Path(path)
    if not path.exists():
        return
    with path.open(encoding="utf-8") as file:
        for line in file:
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


class RawStore:
    """Réponses brutes d'OMDb (responses.jsonl) et bilans des lancements (runs.jsonl)."""

    def __init__(self, folder: Path = FULL_DIR, responses_name: str = "responses.jsonl",
                 runs_name: str = "runs.jsonl") -> None:
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.responses_path = self.folder / responses_name
        self.runs_path = self.folder / runs_name
        self._repair_last_line()
        # Films déjà demandés (ok ou absent), relus depuis le disque : c'est la reprise.
        self.status_by_id: dict[str, str] = {
            r["imdb_id"]: r["status"] for r in read_records(self.responses_path)
        }

    def _repair_last_line(self) -> None:
        """Si une coupure a laissé une ligne incomplète, on passe à la ligne suivante
        pour que le prochain film ne soit pas collé derrière."""
        path = self.responses_path
        if path.exists() and path.stat().st_size > 0:
            with path.open("rb") as file:
                file.seek(-1, 2)  # dernier octet du fichier
                if file.read(1) != b"\n":
                    with path.open("ab") as out:
                        out.write(b"\n")

    def __contains__(self, imdb_id: str) -> bool:
        return imdb_id in self.status_by_id

    def add(self, imdb_id: str, status: str, response: dict, collected_at: str | None = None) -> None:
        """Ajoute une réponse à la fin du JSONL (écrite tout de suite sur le disque)."""
        record = {
            "imdb_id": imdb_id,  # identifiant demandé
            "collected_at": collected_at or datetime.now().isoformat(timespec="seconds"),
            "status": status,
            "response": response,
        }
        with self.responses_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
            file.flush()
        self.status_by_id[imdb_id] = status

    def add_run(self, summary: dict) -> None:
        with self.runs_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(summary, ensure_ascii=False) + "\n")


# --- 3. Liste des films à demander --------------------------------------------

BUDGET_PREFIXES = ("budget_usd__",)
# Recettes MONDIALES seulement (C4). Exclues : us_gross_usd__*, revenue_usa_usd__*
# et revenue_unspecified_usd__* (zone géographique inconnue).
REVENUE_PREFIXES = ("revenue_usd__", "revenue_worldwide_usd__")


def money_columns(columns) -> tuple[list[str], list[str]]:
    """Colonnes de budget et de recettes mondiales de la v0, d'après l'en-tête."""
    budget = [c for c in columns if c.startswith(BUDGET_PREFIXES)]
    revenue = [c for c in columns if c.startswith(REVENUE_PREFIXES)]
    return budget, revenue


def _any_positive(df: pd.DataFrame, columns: list[str]) -> pd.Series:
    if not columns:
        return pd.Series(False, index=df.index)
    values = df[columns].apply(pd.to_numeric, errors="coerce")
    return (values > 0).any(axis=1)


def build_targets(merged: pd.DataFrame, sample_ids: list[str], seed: int = SEED) -> pd.DataFrame:
    """Liste ordonnée des films à demander : colonnes imdb_id, group, rank.

    Groupe 0 : films de test (ordre du fichier) ; groupe 1 : budget et recettes
    mondiales > 0 ; groupe 2 : le reste. Groupes 1 et 2 mélangés avec `seed`.
    """
    ids = merged["imdb_id"].map(normalize_imdb_id)
    budget_cols, revenue_cols = money_columns(merged.columns)
    has_money = _any_positive(merged, budget_cols) & _any_positive(merged, revenue_cols)

    seen: set[str] = set()
    group0 = []
    for imdb_id in sample_ids:
        imdb_id = normalize_imdb_id(imdb_id)
        if imdb_id and imdb_id not in seen:
            seen.add(imdb_id)
            group0.append(imdb_id)

    def shuffled(mask: pd.Series) -> list[str]:
        # Tri avant mélange : le résultat ne dépend pas de l'ordre des lignes de la v0.
        pool = sorted({i for i in ids[mask].dropna() if i not in seen})
        random.Random(seed).shuffle(pool)
        seen.update(pool)
        return pool

    group1 = shuffled(has_money)
    group2 = shuffled(~has_money)
    rows = [(i, g) for g, group in enumerate((group0, group1, group2)) for i in group]
    df = pd.DataFrame(rows, columns=["imdb_id", "group"])
    df["rank"] = range(1, len(df) + 1)
    return df


def read_targets(path: Path = TARGETS_PATH) -> pd.DataFrame:
    df = pd.read_csv(path, dtype={"imdb_id": str}, encoding="utf-8")
    return df.sort_values("rank", kind="stable").reset_index(drop=True)


# --- 4. Collecter ---------------------------------------------------------------


def collect(targets: pd.DataFrame, client: OMDbClient | None = None,
            store: RawStore | None = None, max_requests: int = DAILY_LIMIT,
            skip: frozenset[str] | set[str] = frozenset(), note: dict | None = None) -> dict:
    """Demande les films de `targets` (par rang) qui ne sont pas encore stockés.

    S'arrête après `max_requests` requêtes HTTP (nouvelles tentatives comprises)
    ou au quota journalier. Relançable : les films déjà demandés (ok ou absent)
    ne sont jamais redemandés. `skip` : films déjà collectés ailleurs (jamais demandés).
    `note` : informations ajoutées au bilan. Renvoie le bilan du lancement.
    """
    client = client or OMDbClient(config.api_key("OMDB_API_KEY"))
    store = store if store is not None else RawStore()
    client.max_requests = client.n_requests + max_requests
    started = datetime.now().isoformat(timespec="seconds")
    stats = {"ok": 0, "absent": 0, "failed": 0}
    stop, consecutive_failures = "liste terminée", 0

    todo = [i for i in targets.sort_values("rank", kind="stable")["imdb_id"]
            if i not in store and i not in skip]
    first_requests = client.n_requests
    try:
        for n, imdb_id in enumerate(todo, start=1):
            try:
                status, response = fetch_movie(imdb_id, client)
            except OMDbRequestError as exc:
                print(f"  ! {exc} : film ignoré, il sera redemandé au prochain lancement")
                stats["failed"] += 1
                consecutive_failures += 1
                if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
                    stop = f"{consecutive_failures} échecs de suite (réseau ou API en panne)"
                    break
                continue
            consecutive_failures = 0
            store.add(imdb_id, status, response)
            stats[status] += 1
            if status == "absent":
                print(f"  absent : {imdb_id} -> « {response.get('Error')} »")
            if n % 100 == 0:
                print(f"  {n} films, {client.n_requests - first_requests} requêtes")
    except OMDbBudgetReached:
        stop = f"--max-requests atteint ({max_requests} requêtes)"
    except OMDbQuotaReached as exc:
        stop = str(exc)
    except OMDbAuthError:
        stop = "clé refusée"
        raise
    finally:
        # Bilan enregistré même si la clé est refusée : les requêtes ont été envoyées.
        stats.update(
            started_at=started,
            ended_at=datetime.now().isoformat(timespec="seconds"),
            max_requests=max_requests,
            requests=client.n_requests - first_requests,
            requested=stats["ok"] + stats["absent"] + stats["failed"],
            stop=stop,
            stored=len(store.status_by_id),
            remaining=int((~targets["imdb_id"].isin(store.status_by_id)
                           & ~targets["imdb_id"].isin(skip)).sum()),
            **(note or {}),
        )
        store.add_run(stats)
    return stats


# --- 4 bis. Partager la collecte entre plusieurs personnes et plusieurs clés ----
#
# Une « tranche » = une clé API = 1 000 requêtes par jour. Avec 4 personnes x 3 clés,
# il y a 12 tranches. Le film de rang r (colonne `rank` de targets.csv) appartient à la
# tranche ((r - 1) modulo 12) + 1 : le partage ne dépend que du rang, donc
#   - un film n'est dans qu'une tranche : aucune requête en double ;
#   - toutes les tranches ont le même mélange de films prioritaires (l'ordre de
#     targets.csv est conservé dans chaque tranche) ;
#   - le résultat ne change pas selon qui a déjà collecté quoi.
# Tous doivent avoir le même targets.csv (`merge` le vérifie).


def slot_count(users: int = N_USERS, keys: int = KEYS_PER_USER) -> int:
    return users * keys


def slot_of_rank(rank: int, slots: int) -> int:
    """Numéro de tranche (1 à `slots`) du film de rang `rank` (1, 2, 3…)."""
    return (int(rank) - 1) % slots + 1


def slots_of_user(user: int, users: int = N_USERS, keys: int = KEYS_PER_USER) -> list[int]:
    """Tranches de la personne `user` (1 à `users`) : ses `keys` clés, dans l'ordre."""
    if not 1 <= user <= users:
        raise ValueError(f"--user doit être compris entre 1 et {users} (reçu : {user})")
    return [(user - 1) * keys + k for k in range(1, keys + 1)]


def key_variable(slot: int, keys: int = KEYS_PER_USER) -> str:
    """Variable d'environnement (.env) de la clé qui sert cette tranche."""
    return f"OMDB_API_KEY_{(slot - 1) % keys + 1}"


def shard_names(slot: int, slots: int) -> tuple[str, str]:
    """Noms des fichiers de la tranche : réponses et bilans (un fichier par tranche)."""
    return f"omdb_slot{slot:02d}of{slots}.jsonl", f"runs_slot{slot:02d}of{slots}.jsonl"


def slot_targets(targets: pd.DataFrame, slot: int, slots: int) -> pd.DataFrame:
    """Films de `targets` qui appartiennent à la tranche `slot`, dans l'ordre de priorité."""
    mine = (targets["rank"].astype(int) - 1) % slots == slot - 1
    return targets[mine].sort_values("rank", kind="stable").reset_index(drop=True)


def targets_fingerprint(targets: pd.DataFrame) -> str:
    """Empreinte de la liste des films (identifiants dans l'ordre des rangs)."""
    ids = targets.sort_values("rank", kind="stable")["imdb_id"]
    return hashlib.sha1("\n".join(ids).encode("utf-8")).hexdigest()[:12]


def already_collected_ids() -> set[str]:
    """Films déjà collectés avant le partage : table brute versionnée, et JSONL local s'il existe."""
    ids: set[str] = set()
    for path in OMDB_DIR.glob("omdb_*.csv"):
        ids.update(pd.read_csv(path, dtype=str, usecols=["imdb_id"], encoding="utf-8")["imdb_id"].dropna())
    ids.update(r["imdb_id"] for r in read_records(FULL_DIR / "responses.jsonl"))
    return ids


def collect_user(user: int, targets: pd.DataFrame, users: int = N_USERS, keys: int = KEYS_PER_USER,
                 max_requests: int = DAILY_LIMIT, shard_dir: Path = SHARD_DIR,
                 client_factory=None, skip: set[str] | None = None) -> list[dict]:
    """Collecte les tranches de `user`, une clé après l'autre (1 000 requêtes chacune)."""
    slots = slot_count(users, keys)
    client_factory = client_factory or (lambda name: OMDbClient(config.api_key(name)))
    skip = already_collected_ids() if skip is None else skip
    fingerprint = targets_fingerprint(targets)
    results = []
    for slot in slots_of_user(user, users, keys):
        name = key_variable(slot, keys)
        mine = slot_targets(targets, slot, slots)
        responses_name, runs_name = shard_names(slot, slots)
        store = RawStore(shard_dir, responses_name, runs_name)
        print(f"Tranche {slot}/{slots} (clé {name}) : {len(mine)} films, "
              f"{sum(1 for i in mine['imdb_id'] if i in store or i in skip)} déjà faits")
        note = {"slot": slot, "slots": slots, "user": user, "key": name, "targets": fingerprint}
        try:
            stats = collect(mine, client_factory(name), store, max_requests, skip=skip, note=note)
        except OMDbAuthError as exc:
            print(f"  ARRÊT de cette tranche : {exc}")
            results.append({"slot": slot, "stop": "clé refusée", "requests": 0})
            continue
        print(f"  Arrêt : {stats['stop']} ; {stats['requests']} requêtes, "
              f"restant dans la tranche : {stats['remaining']}")
        results.append(stats)
    return results


def merge_shards(targets: pd.DataFrame, store: RawStore, shard_dir: Path = SHARD_DIR) -> dict:
    """Ajoute à `store` (responses.jsonl) les réponses de toutes les tranches.

    Vérifie qu'aucun film n'apparaît deux fois, que chaque film est dans la tranche
    de son rang, et que toutes les tranches ont été faites avec le même targets.csv.
    """
    rank_of = dict(zip(targets["imdb_id"], targets["rank"].astype(int)))
    expected = targets_fingerprint(targets)
    stats = {"files": 0, "added": 0, "already": 0, "duplicates": 0, "wrong_slot": 0,
             "other_targets": 0}
    seen: set[str] = set()
    for path in sorted(Path(shard_dir).glob("omdb_slot*of*.jsonl")):
        match = re.search(r"slot(\d+)of(\d+)", path.name)
        slot, slots = int(match.group(1)), int(match.group(2))
        stats["files"] += 1
        runs = path.with_name(path.name.replace("omdb_slot", "runs_slot"))
        if any(r.get("targets") not in (None, expected) for r in read_records(runs)):
            stats["other_targets"] += 1
        for record in read_records(path):
            imdb_id = record["imdb_id"]
            if imdb_id in rank_of and slot_of_rank(rank_of[imdb_id], slots) != slot:
                stats["wrong_slot"] += 1
            if imdb_id in seen:
                stats["duplicates"] += 1
                continue
            seen.add(imdb_id)
            if imdb_id in store:
                stats["already"] += 1
                continue
            store.add(imdb_id, record["status"], record["response"], record.get("collected_at"))
            stats["added"] += 1
    return stats


# --- 5. Construire la table CSV à partir du JSONL ------------------------------


def _cell(value):
    """Valeur d'un champ OMDb pour le CSV : "N/A" -> vide (C5), le reste inchangé."""
    if value is None or value == MISSING:
        return None
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return value


def _ratings(response: dict) -> dict:
    """Chaîne "Value" de chaque source de Ratings, telle que reçue ("87%", "74/100")."""
    values = dict.fromkeys(RATING_COLUMNS.values())
    for item in response.get("Ratings") or []:
        column = RATING_COLUMNS.get(item.get("Source"))
        if column and values[column] is None:
            values[column] = _cell(item.get("Value"))
    return values


def raw_columns(extra_fields) -> list[str]:
    """Ordre des colonnes du CSV brut."""
    fields = [f for f in OMDB_FIELDS if f != "imdbID"]  # imdbID devient imdb_id_omdb
    at = fields.index("Ratings") + 1
    fields[at:at] = list(RATING_COLUMNS.values())
    return ["imdb_id", "imdb_id_omdb", *fields, *sorted(extra_fields), "collected_at"]


def build_table(responses_path: Path) -> pd.DataFrame:
    """Une ligne par réponse "ok" du JSONL. Les réponses "absent" ne sont pas écrites."""
    records = [r for r in read_records(responses_path) if r["status"] == "ok"]
    known = set(OMDB_FIELDS) | {"Response"}
    extra = {k for r in records for k in r["response"] if k not in known}
    rows = []
    for record in records:
        response = record["response"]
        row = {"imdb_id": record["imdb_id"], "imdb_id_omdb": response.get("imdbID")}
        for field in OMDB_FIELDS:
            if field not in ("imdbID", "Ratings"):
                row[field] = _cell(response.get(field))
        ratings = response.get("Ratings")
        row["Ratings"] = None if ratings is None else json.dumps(ratings, ensure_ascii=False)
        row.update(_ratings(response))
        for field in extra:
            row[field] = _cell(response.get(field))
        row["collected_at"] = record["collected_at"]
        rows.append(row)
    return pd.DataFrame(rows, columns=raw_columns(extra), dtype=object)


def last_collection_date(responses_path: Path):
    """Date de la dernière réponse reçue (ok ou absent) : c'est la date du fichier (C2)."""
    stamps = [r["collected_at"] for r in read_records(responses_path)]
    return datetime.fromisoformat(max(stamps)).date()


# --- 6. Chiffres pour la fiche de source ---------------------------------------

AWARDS_PATTERNS = {
    "Won N Oscar(s)": r"^Won \d+ Oscars?\.",
    "Nominated for N Oscar(s)": r"^Nominated for \d+ Oscars?\.",
    "Won / Nominated for N (autre prix nommé)": r"^(?:Won|Nominated for) \d+ (?!Oscar)",
    "N wins & N nominations": r"\d+ wins? & \d+ nominations?",
    "N wins seulement": r"(?:^|\. )\d+ wins?(?: total)?\.?$",
    "N nominations seulement": r"(?:^|\. )\d+ nominations?(?: total)?\.?$",
    "se termine par « total »": r" total$",
}


def _example(df: pd.DataFrame, mask: pd.Series, column: str | None = None) -> str:
    if not mask.any():
        return ""
    row = df[mask].iloc[0]
    shown = f" {column}={row[column]!r}" if column else ""
    return f"  ex. {row['Title']} ({row['imdb_id']}){shown}"


def audit(csv_path: Path, store: RawStore, targets: pd.DataFrame,
          merged: pd.DataFrame | None = None) -> None:
    """Affiche tous les chiffres de SOURCE.md, mesurés sur le CSV et le JSONL."""
    records = list(read_records(store.responses_path))
    runs = list(read_records(store.runs_path))
    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False, encoding="utf-8")
    empty = df == ""

    print("== Fichier")
    print(f"{csv_path.name} : {csv_path.stat().st_size} octets, {len(df)} lignes, "
          f"{df.shape[1]} colonnes")
    valid = df["imdb_id"][df["imdb_id"].map(is_valid_imdb_id)]
    print(f"imdb_id valides : {len(valid)}, distincts : {valid.nunique()}, "
          f"doublons : {int(df['imdb_id'].duplicated().sum())}")
    extra = [c for c in df.columns if c not in raw_columns([])]
    print(f"champs inattendus : {extra or 'aucun'}")

    print("\n== Collecte (JSONL)")
    stamps = sorted(r["collected_at"] for r in records)
    status = Counter(r["status"] for r in records)
    print(f"réponses stockées : {len(records)} (ok {status['ok']}, absent {status['absent']})")
    print(f"première réponse : {stamps[0]}, dernière : {stamps[-1]}")
    print(f"jours de collecte : {sorted({s[:10] for s in stamps})}")
    print(f"lancements : {len(runs)}, requêtes HTTP : {sum(r['requests'] for r in runs)}, "
          f"échecs : {sum(r['failed'] for r in runs)}")
    for r in runs:
        print(f"  {r['started_at']} -> {r['ended_at']} : {r['requests']} requêtes, "
              f"ok {r['ok']}, absent {r['absent']}, échecs {r['failed']}, arrêt : {r['stop']}")
    absent = [r for r in records if r["status"] == "absent"]
    for message, n in Counter(r["response"].get("Error") for r in absent).items():
        ids = [r["imdb_id"] for r in absent if r["response"].get("Error") == message]
        print(f"absent « {message} » : {n} {ids[:10]}")

    print("\n== Couverture par groupe (targets.csv)")
    ok_ids = set(df["imdb_id"])
    absent_ids = {r["imdb_id"] for r in absent}
    for group, part in targets.groupby("group"):
        n_ok = int(part["imdb_id"].isin(ok_ids).sum())
        n_abs = int(part["imdb_id"].isin(absent_ids).sum())
        print(f"groupe {group} : {len(part)} films, collectés {n_ok} ({n_ok / len(part):.2%}), "
              f"absents {n_abs}")
    print(f"films restant à demander : {int((~targets['imdb_id'].isin(store.status_by_id)).sum())}")
    print(f"tous les imdb_id du CSV sont dans targets.csv : {set(df['imdb_id']) <= set(targets['imdb_id'])}")
    sample = read_id_list(SAMPLE_IDS)
    print(f"films de test collectés : {sum(i in ok_ids for i in sample)}/{len(sample)}, "
          f"absents : {[i for i in sample if i in absent_ids]}")

    print("\n== Cellules vides par colonne")
    for column, n in empty.sum().items():
        print(f"  {column} : {n} ({n / len(df):.1%})")

    print("\n== Identifiants")
    differs = df["imdb_id"] != df["imdb_id_omdb"]
    print(f"imdbID différent de l'identifiant demandé : {int(differs.sum())}")
    for _, row in df[differs].head(10).iterrows():
        print(f"  {row['imdb_id']} -> {row['imdb_id_omdb']} ({row['Title']})")

    print("\n== Formats (non ISO)")
    checks = {
        "Year": r"\d{4}",
        "Released": r"\d{2} [A-Z][a-z]{2} \d{4}",
        "Runtime": r"\d+ min",
        "imdbVotes": r"\d{1,3}(,\d{3})*",
        "imdbRating": r"\d+\.\d",
        "Metascore": r"\d+",
        "BoxOffice": r"\$\d{1,3}(,\d{3})*",
    }
    for column, pattern in checks.items():
        filled = df[column][df[column] != ""]
        bad = ~filled.str.fullmatch(pattern)
        print(f"{column} : {len(filled)} remplis, au format {pattern!r} : {int((~bad).sum())}, "
              f"autres : {int(bad.sum())} {filled[bad].unique()[:5].tolist()}"
              + _example(df, df[column] != "", column))
    print(f"imdbVotes avec séparateur de milliers : {int(df['imdbVotes'].str.contains(',').sum())}")
    for column in ("Genre", "Country", "Language", "Director", "Writer", "Actors"):
        filled = df[column][df[column] != ""]
        print(f"{column} : {int(filled.str.contains(', ').sum())} valeurs multiples séparées par ', '"
              + _example(df, df[column].str.contains(", "), column))
    n_actors = df["Actors"][df["Actors"] != ""].str.split(", ").str.len()
    print(f"nombre de noms dans Actors : {n_actors.value_counts().sort_index().to_dict()}")

    print("\n== Notes")
    print(f"sources dans Ratings : {Counter(s['Source'] for v in df['Ratings'] if v for s in json.loads(v))}")
    both = (df["Metascore"] != "") & (df["rating_metacritic"] != "")
    same = df["rating_metacritic"][both].str.split("/").str[0] == df["Metascore"][both]
    print(f"Metascore et rating_metacritic tous deux remplis : {int(both.sum())}, égaux : "
          f"{int(same.sum())}, différents : {int((~same).sum())}")
    print(f"Metascore seul : {int(((df['Metascore'] != '') & (df['rating_metacritic'] == '')).sum())}, "
          f"rating_metacritic seul : {int(((df['Metascore'] == '') & (df['rating_metacritic'] != '')).sum())}")
    both = (df["imdbRating"] != "") & (df["rating_imdb"] != "")
    same = df["rating_imdb"][both].str.split("/").str[0] == df["imdbRating"][both]
    print(f"imdbRating et rating_imdb égaux : {int(same.sum())}/{int(both.sum())}")
    rt = df["rating_rotten_tomatoes"][df["rating_rotten_tomatoes"] != ""]
    n_percent = int(rt.str.fullmatch(r"\d+%").sum())
    print(f"rating_rotten_tomatoes au format N% : {n_percent}/{len(rt)}"
          + _example(df, df["rating_rotten_tomatoes"] != "", "rating_rotten_tomatoes"))

    print("\n== Awards")
    print(f"Awards renseignés : {int((df['Awards'] != '').sum())}")
    matched = pd.Series(False, index=df.index)
    for label, pattern in AWARDS_PATTERNS.items():
        hit = df["Awards"].str.contains(pattern, regex=True)
        matched |= hit
        print(f"{label} : {int(hit.sum())}" + _example(df, hit, "Awards"))
    other = ~matched & (df["Awards"] != "")
    print(f"aucun motif : {int(other.sum())} {df.loc[other, 'Awards'].unique()[:5].tolist()}")

    print("\n== Valeurs catégorielles")
    print(f"Type : {df['Type'].value_counts().to_dict()}")
    print(f"Rated : {df['Rated'].value_counts().to_dict()}")
    print(f"Rated 'Not Rated' ou 'Unrated' : {int(df['Rated'].isin(['Not Rated', 'Unrated']).sum())}")
    tokens = [t for t in MISSING_TOKENS if t]
    for column in ("Title", "Director", "Writer", "Production"):
        hit = df[column].isin(tokens)
        print(f"{column} égal à un MISSING_TOKENS : {int(hit.sum())} "
              f"{df.loc[hit, ['imdb_id', column]].values.tolist()[:5]}")

    if merged is not None:
        print("\n== Comparaison avec la v0")
        v0 = merged.set_index("imdb_id")
        print(f"tous les imdb_id du CSV sont dans la v0 : {set(df['imdb_id']) <= set(v0.index)}")
        if "imdb_rating__imdb" in v0.columns:
            common = df[df["imdb_id"].isin(v0.index) & (df["imdbRating"] != "")].set_index("imdb_id")
            dump = v0.loc[common.index]
            rating_diff = (common["imdbRating"] != dump["imdb_rating__imdb"]) & (dump["imdb_rating__imdb"] != "")
            votes_diff = (common["imdbVotes"].str.replace(",", "") != dump["imdb_votes__imdb"]) & (dump["imdb_votes__imdb"] != "")
            print(f"films comparés : {len(common)}, imdbRating différent du dump IMDb : "
                  f"{int(rating_diff.sum())}, imdbVotes différent : {int(votes_diff.sum())}")
            if votes_diff.any():
                i = votes_diff[votes_diff].index[0]
                print(f"  ex. {common.loc[i, 'Title']} ({i}) : OMDb {common.loc[i, 'imdbVotes']}, "
                      f"dump {dump.loc[i, 'imdb_votes__imdb']}")


# --- 7. Ligne de commande -----------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):  # console Windows : pas de plantage sur un titre accentué
        sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="Collecte OMDb")
    sub = parser.add_subparsers(dest="command", required=True)
    p_targets = sub.add_parser("targets", help="écrire data/raw/omdb/targets.csv depuis la v0")
    p_targets.add_argument("--from", dest="merged", type=Path, required=True)
    p_collect = sub.add_parser("collect", help="interroger l'API (relançable)")
    p_collect.add_argument("--max-requests", type=int, default=DAILY_LIMIT,
                           help="requêtes par clé et par lancement (1 000 par jour avec une clé gratuite)")
    p_collect.add_argument("--user", type=int,
                           help="collecte partagée : numéro de la personne (1 à --users), ses tranches seulement")
    p_collect.add_argument("--users", type=int, default=N_USERS, help="nombre de personnes qui collectent")
    p_collect.add_argument("--keys", type=int, default=KEYS_PER_USER, help="nombre de clés par personne")
    sub.add_parser("merge", help="rassembler les tranches dans full/responses.jsonl")
    sub.add_parser("build", help="construire le CSV brut depuis le JSONL")
    p_audit = sub.add_parser("audit", help="chiffres pour SOURCE.md")
    p_audit.add_argument("--merged", type=Path, help="v0, pour vérifier les identifiants")
    args = parser.parse_args(argv)

    if args.command == "targets":
        merged = pd.read_csv(args.merged, dtype=str, keep_default_na=False, encoding="utf-8")
        budget_cols, revenue_cols = money_columns(merged.columns)
        print(f"colonnes de budget : {budget_cols}")
        print(f"colonnes de recettes mondiales : {revenue_cols}")
        ignored = [c for c in merged.columns if ("revenue" in c or "gross" in c) and c not in revenue_cols]
        print(f"colonnes de recettes non utilisées : {ignored}")
        invalid = int(merged["imdb_id"].map(normalize_imdb_id).isna().sum())
        print(f"v0 : {len(merged)} lignes, imdb_id inexploitables : {invalid}")
        targets = build_targets(merged, read_id_list(SAMPLE_IDS))
        targets.to_csv(TARGETS_PATH, **CSV_OPTIONS)
        sizes = targets["group"].value_counts().sort_index().to_dict()
        print(f"{len(targets)} films -> {TARGETS_PATH} ; taille des groupes : {sizes}")
        return 0

    if args.command == "collect" and args.user is not None:
        try:
            results = collect_user(args.user, read_targets(), args.users, args.keys, args.max_requests)
        except (ValueError, RuntimeError) as exc:  # --user hors limites, clé absente du .env
            print(f"ARRÊT : {exc}")
            return 1
        total = sum(r.get("requests", 0) for r in results)
        print(f"Total : {total} requêtes sur {len(results)} tranche(s). "
              f"Poussez data/raw/omdb/shards/ (voir docs/collecte_omdb.md).")
        return 1 if any(r.get("stop") == "clé refusée" or "échecs de suite" in r.get("stop", "")
                        for r in results) else 0

    if args.command == "collect":
        try:
            stats = collect(read_targets(), max_requests=args.max_requests)
        except RuntimeError as exc:  # clé absente (config.api_key) ou refusée (OMDbAuthError)
            print(f"ARRÊT : {exc}")
            return 1
        print(f"Arrêt : {stats['stop']}")
        print(f"Ce lancement : {stats['requests']} requêtes, {stats['requested']} films demandés, "
              f"ok {stats['ok']}, absents {stats['absent']}, échecs {stats['failed']}")
        print(f"Total stocké : {stats['stored']} films ; restant à demander : {stats['remaining']}")
        return 1 if "échecs de suite" in stats["stop"] else 0

    store = RawStore()
    if args.command == "merge":
        stats = merge_shards(read_targets(), store)
        print(f"{stats['files']} fichier(s) de tranche ; ajoutés : {stats['added']}, "
              f"déjà présents : {stats['already']}, films en double : {stats['duplicates']}, "
              f"film dans la mauvaise tranche : {stats['wrong_slot']}, "
              f"tranches faites avec un autre targets.csv : {stats['other_targets']}")
        print(f"Total dans {store.responses_path.name} : {len(store.status_by_id)} films")
        return 1 if stats["duplicates"] or stats["wrong_slot"] or stats["other_targets"] else 0
    if args.command == "build":
        df = build_table(store.responses_path)
        path = save_raw(df, "omdb", last_collection_date(store.responses_path))
        n_absent = sum(1 for s in store.status_by_id.values() if s == "absent")
        mismatch = int((df["imdb_id"] != df["imdb_id_omdb"]).sum())
        print(f"{len(df)} lignes, {df.shape[1]} colonnes -> {path}")
        print(f"absents (non écrits) : {n_absent} ; imdbID différent de l'identifiant demandé : {mismatch}")
        others = sorted(p.name for p in OMDB_DIR.glob("omdb_*.csv") if p != path)
        if others:
            print(f"Ancien(s) fichier(s) à retirer (git rm) : {others}")
        return 0

    merged = None
    if args.merged:
        merged = pd.read_csv(args.merged, dtype=str, keep_default_na=False, encoding="utf-8")
    csv_path = max(OMDB_DIR.glob("omdb_*.csv"))
    audit(csv_path, store, read_targets(), merged)
    return 0


if __name__ == "__main__":
    sys.exit(main())
