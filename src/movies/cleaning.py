"""P3 — Nettoyage : journal des opérations + fonctions réutilisables.

Journal : chaque opération est tracée et justifiée.
    log = CleaningLog()
    before = len(df)
    df = df.drop_duplicates("imdb_id")
    log.record("doublons", "drop_duplicates sur imdb_id", rows_before=before,
               rows_after=len(df), reason="un film = une ligne")
    log.save()   # -> reports/cleaning_log.csv

Fonctions (utilisées par notebooks/03_data_preparation.ipynb) :
    1. formats      : parse_multi, join_multi, to_multi, map_multi, parse_awards (multi-valeurs -> "A|B")
    2. manquants    : nonpositive_to_missing, below_to_missing   (0, montants absurdes -> NaN)
    3. dates        : release_month
    4. conflits     : source_columns, coalesce, conflict_table   (plusieurs sources -> une valeur)
    5. encodage     : multi_hot, top_categories
    6. contrôle     : missing_table, n_changed
Elles ne modifient jamais le DataFrame reçu : elles renvoient un nouvel objet.
"""

from __future__ import annotations

import ast
import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from movies import config
from movies.schema import MULTI_VALUE_SEP, SOURCES, merged_column


@dataclass
class CleaningStep:
    step: int
    category: str  # doublons | manquants | aberrants | conflits | format | variable | encodage
    action: str
    reason: str
    columns: str = ""
    rows_before: int | None = None
    rows_after: int | None = None
    values_changed: int | None = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))


class CleaningLog:
    def __init__(self) -> None:
        self.steps: list[CleaningStep] = []

    def record(
        self,
        category: str,
        action: str,
        reason: str,
        columns: str | list[str] = "",
        rows_before: int | None = None,
        rows_after: int | None = None,
        values_changed: int | None = None,
    ) -> CleaningStep:
        if isinstance(columns, list):
            columns = "|".join(columns)
        step = CleaningStep(len(self.steps) + 1, category, action, reason, columns,
                            rows_before, rows_after, values_changed)
        self.steps.append(step)
        return step

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame([asdict(s) for s in self.steps])

    def save(self, path: Path = config.CLEANING_LOG) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.to_frame().to_csv(path, index=False, encoding="utf-8")
        return path


# --- 1. Formats : valeurs multiples -> "A|B" (contrat C5) ---------------------


def parse_multi(value: object, sep: str = MULTI_VALUE_SEP, key: str = "name") -> list[str]:
    """Lit une cellule multi-valeurs, quel que soit le format de la source.

    Formats reconnus :
      - liste JSON (TMDB)                    '["Action", "Drama"]'
      - liste Python avec dictionnaires      "[{'id': 28, 'name': 'Action'}]"  (Kaggle)
      - texte séparé par `sep`               "Action|Drama", ou "Action,Drama" avec sep=","
    Renvoie [] si la cellule est vide, manquante ou est une liste vide.

    >>> parse_multi('["Action", "Drama"]')
    ['Action', 'Drama']
    >>> parse_multi("[{'id': 28, 'name': 'Action'}]")
    ['Action']
    >>> parse_multi("Action,Drama", sep=",")
    ['Action', 'Drama']
    >>> parse_multi("[]")
    []
    >>> parse_multi("[{'iso_3166_1': 'US', 'name': 'United States of America'}]", key="iso_3166_1")
    ['US']
    """
    if value is None or value is pd.NA or (isinstance(value, float) and np.isnan(value)):
        return []
    if isinstance(value, (list, tuple)):
        items = list(value)
    else:
        text = str(value).strip()
        if text.startswith("["):
            try:
                items = json.loads(text)
            except json.JSONDecodeError:
                try:
                    items = ast.literal_eval(text)  # liste écrite par Python (guillemets simples)
                except (ValueError, SyntaxError):
                    items = [text]  # format inconnu : on garde le texte tel quel
        else:
            items = text.split(sep)
    names: list[str] = []
    for item in items:
        if isinstance(item, dict):  # {"id": 28, "name": "Action"} -> "Action"
            item = item.get(key)
        if item is None:
            continue
        name = str(item).strip()
        if name and name not in names:  # sans vide ni doublon, ordre conservé
            names.append(name)
    return names


def join_multi(names: Iterable[str]) -> str | None:
    """['Action', 'Drama'] -> 'Action|Drama' ; [] -> None (manquant).

    Un « | » à l'intérieur d'un nom est remplacé par « / » pour ne pas créer de faux séparateur.
    """
    names = [name.replace(MULTI_VALUE_SEP, "/") for name in names]
    return MULTI_VALUE_SEP.join(names) if names else None


def to_multi(series: pd.Series, sep: str = MULTI_VALUE_SEP, key: str = "name") -> pd.Series:
    """Colonne multi-valeurs (n'importe quel format) -> colonne au format du contrat 'A|B'.

    `key` : champ lu dans une liste de dictionnaires (Kaggle : "name", ou "iso_3166_1" pour les pays).
    """
    return series.map(lambda value: join_multi(parse_multi(value, sep, key))).astype("string")


def map_multi(series: pd.Series, mapping: dict[str, str]) -> tuple[pd.Series, pd.Series]:
    """Remplace chaque valeur d'une colonne 'A|B' par mapping[valeur] (ex. nom de pays -> code ISO).

    Une valeur absente de `mapping` est retirée. Renvoie (colonne convertie, valeurs non converties).
    """
    unknown: list[str] = []

    def convert(value):
        if value is None or value is pd.NA or (isinstance(value, float) and np.isnan(value)):
            return None
        names = []
        for name in str(value).split(MULTI_VALUE_SEP):
            if name in mapping:
                names.append(mapping[name])
            else:
                unknown.append(name)
        return join_multi(dict.fromkeys(names))

    converted = series.map(convert).astype("string")
    return converted, pd.Series(unknown, dtype="string")


def parse_awards(text: object) -> tuple[float, float]:
    """Texte Awards d'OMDb -> (prix gagnés, nominations).

    >>> parse_awards("Won 3 Oscars. 31 wins & 31 nominations total")
    (31.0, 31.0)
    >>> parse_awards("Nominated for 2 Oscars. 4 nominations total")
    (0.0, 4.0)
    >>> parse_awards("1 win")
    (1.0, 0.0)

    Les totaux « N wins » et « N nominations » comprennent déjà les Oscars. Un texte qui ne
    parle d'aucun prix (« . See the Top 250… ») ou une cellule vide -> (NaN, NaN).
    """
    if not isinstance(text, str) or not text.strip():
        return (np.nan, np.nan)
    wins = re.search(r"(\d+) wins?\b", text)
    noms = re.search(r"(\d+) nominations?\b", text)
    won = re.search(r"^Won (\d+) ", text)
    nominated = re.search(r"^Nominated for (\d+) ", text)
    if not (wins or noms or won or nominated):
        return (np.nan, np.nan)
    n_wins = int(wins.group(1)) if wins else (int(won.group(1)) if won else 0)
    n_noms = int(noms.group(1)) if noms else (int(nominated.group(1)) if nominated else 0)
    return (float(n_wins), float(n_noms))


# --- 2. Valeurs manquantes « déguisées » ---------------------------------------


def nonpositive_to_missing(series: pd.Series) -> pd.Series:
    """0 ou négatif -> NaN. Pour budget, recettes, durée : 0 veut dire « inconnu » (C5)."""
    numbers = pd.to_numeric(series, errors="coerce").astype(float)
    return numbers.where(numbers > 0)


def below_to_missing(series: pd.Series, threshold: float) -> pd.Series:
    """Valeurs strictement sous `threshold` -> NaN (ex. budget de 2 $ saisi en millions)."""
    numbers = pd.to_numeric(series, errors="coerce").astype(float)
    return numbers.where(~(numbers < threshold))


# --- 3. Dates ------------------------------------------------------------------


def release_month(dates: pd.Series, jan_first_as_missing: bool = False) -> pd.Series:
    """Mois de sortie 1-12 (Int64).

    Si `jan_first_as_missing` : une date au 1er janvier donne un mois manquant, car c'est
    souvent une date saisie par défaut quand seule l'année est connue (voir SOURCE.md TMDB).
    """
    dates = pd.to_datetime(dates, errors="coerce")
    month = dates.dt.month.astype("Int64")
    if jan_first_as_missing:
        month = month.mask((dates.dt.month == 1) & (dates.dt.day == 1))
    return month


# --- 4. Conflits entre sources -------------------------------------------------


def source_columns(df: pd.DataFrame, column: str) -> dict[str, str]:
    """Sources qui fournissent `column` dans la v0 : {'tmdb': 'budget_usd__tmdb', …}."""
    return {s: merged_column(column, s) for s in SOURCES if merged_column(column, s) in df.columns}


def coalesce(df: pd.DataFrame, column: str, priority: Sequence[str]) -> tuple[pd.Series, pd.Series]:
    """Une seule valeur par film : la première source non vide dans l'ordre `priority`.

    Renvoie (valeur, source utilisée). La seconde série garde la trace du choix.
    """
    value = pd.Series(np.nan, index=df.index, dtype="object")
    origin = pd.Series(pd.NA, index=df.index, dtype="string")
    available = source_columns(df, column)
    for source in priority:
        if source not in available:
            continue
        candidate = df[available[source]]
        fill = value.isna() & candidate.notna()
        value[fill] = candidate[fill]
        origin[fill] = source
    return value.infer_objects(), origin


def source_disagreement(df: pd.DataFrame, column: str, max_ratio: float) -> pd.Series:
    """Films où au moins deux sources sont renseignées (> 0) et diffèrent de plus de `max_ratio`.

    Ex. max_ratio=2 : TMDB 600 M$ et Wikidata 200 M$ -> True (rapport 3).
    """
    values = pd.DataFrame({s: pd.to_numeric(df[name], errors="coerce")
                           for s, name in source_columns(df, column).items()}, index=df.index)
    values = values.where(values > 0)
    several = values.notna().sum(axis=1) >= 2
    ratio = values.max(axis=1) / values.min(axis=1)
    return several & (ratio > max_ratio)


def conflict_table(df: pd.DataFrame, column: str, rel_tol: float = 0.10) -> pd.DataFrame:
    """Compare deux à deux les sources d'une colonne numérique.

    Pour chaque paire : nombre de films renseignés (> 0) dans les deux, nombre de
    désaccords (écart relatif > rel_tol) et rapport médian source_a / source_b.
    """
    available = source_columns(df, column)
    names = list(available)
    rows = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            x = pd.to_numeric(df[available[a]], errors="coerce")
            y = pd.to_numeric(df[available[b]], errors="coerce")
            both = (x > 0) & (y > 0)
            gap = ((x - y).abs() / np.maximum(x, y))[both]  # écart relatif, entre 0 et 1
            rows.append({
                "colonne": column, "source_a": a, "source_b": b,
                "films_dans_les_deux": int(both.sum()),
                "desaccords": int((gap > rel_tol).sum()),
                "pct_desaccords": round(100 * float((gap > rel_tol).mean()), 1) if both.any() else np.nan,
                "rapport_median_a_sur_b": round(float((x[both] / y[both]).median()), 3) if both.any() else np.nan,
            })
    return pd.DataFrame(rows)


# --- 5. Encodage -----------------------------------------------------------------


def _slug(text: str) -> str:
    """'Science Fiction' -> 'science_fiction' (nom de colonne valide)."""
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def multi_hot(series: pd.Series, prefix: str, min_count: int = 1) -> pd.DataFrame:
    """Colonne 'A|B' -> une indicatrice 0/1 par valeur ('genre_action', …).

    Seules les valeurs présentes au moins `min_count` fois ont leur colonne.
    Une ligne manquante donne des indicatrices manquantes (on ne sait pas), pas des 0.
    """
    lists = series.map(parse_multi)
    counts = pd.Series([name for names in lists for name in names], dtype="object").value_counts()
    known = series.notna()
    columns = {}
    for name in counts[counts >= min_count].index:
        flags = lists.map(lambda names, n=name: int(n in names)).astype("Int64")
        columns[f"{prefix}_{_slug(name)}"] = flags.where(known)
    return pd.DataFrame(columns, index=series.index)


def top_categories(series: pd.Series, k: int, other: str = "other") -> pd.Series:
    """Garde les k valeurs les plus fréquentes, regroupe le reste dans `other`."""
    top = series.value_counts().index[:k]
    return series.where(series.isin(top) | series.isna(), other)


# --- 6. Contrôle -------------------------------------------------------------------


def missing_table(df: pd.DataFrame) -> pd.DataFrame:
    """Nombre et pourcentage de valeurs manquantes par colonne (du plus au moins manquant)."""
    n_missing = df.isna().sum()
    return (pd.DataFrame({"manquants": n_missing, "pct": (100 * n_missing / len(df)).round(1)})
            .sort_values("manquants", ascending=False))


def columns_above_missing(df: pd.DataFrame, threshold: float,
                          protect: Iterable[str] = ()) -> list[str]:
    """Colonnes dont la part de valeurs manquantes dépasse `threshold` (0–1), sauf `protect`."""
    rates = df.isna().mean()
    protected = set(protect)
    return [c for c in df.columns if rates[c] > threshold and c not in protected]


def n_changed(before: pd.Series, after: pd.Series) -> int:
    """Nombre de cellules modifiées (deux manquants comptent comme égaux) : pour le journal."""
    one_missing = before.isna() ^ after.isna()  # ^ : « ou exclusif », un seul des deux manque
    both_present = before.notna() & after.notna()
    # Les manquants deviennent None avant de comparer (pd.NA ne se compare pas) ;
    # de toute façon, seules les lignes où les deux valeurs existent comptent ici.
    b = before.astype(object).where(before.notna(), None)
    a = after.astype(object).where(after.notna(), None)
    differ = both_present & (b != a)
    return int((one_missing | differ).sum())
