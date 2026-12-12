"""Contrat C1 — clé commune : identifiant IMDb au format `tt` + au moins 7 chiffres."""

from __future__ import annotations

import math
import re

import pandas as pd

IMDB_ID_PATTERN = re.compile(r"^tt\d{7,}$")
_DIGITS = re.compile(r"(\d+)")


def normalize_imdb_id(value: object) -> str | None:
    """Ramène un identifiant IMDb au format canonique, ou None s'il est inexploitable.

    >>> normalize_imdb_id("tt0111161")
    'tt0111161'
    >>> normalize_imdb_id(111161)          # entier : zéros perdus, on les remet
    'tt0111161'
    >>> normalize_imdb_id(" https://www.imdb.com/title/tt0111161/ ")
    'tt0111161'
    >>> normalize_imdb_id("\\\\N") is None   # valeur manquante IMDb
    True
    """
    if value is None:
        return None
    if isinstance(value, float):
        if math.isnan(value) or not value.is_integer():
            return None
        value = int(value)
    if isinstance(value, int):
        return f"tt{value:07d}" if value > 0 else None

    text = str(value).strip().lower()
    if not text or text in {"\\n", "nan", "none", "null"}:
        return None
    match = re.search(r"tt(\d+)", text)
    if match is None:
        match = _DIGITS.fullmatch(text)
    if match is None:
        return None
    number = int(match.group(1))
    return f"tt{number:07d}" if number > 0 else None


def normalize_imdb_ids(series: pd.Series) -> pd.Series:
    """Version colonne de `normalize_imdb_id` (renvoie une Series de str ou NA)."""
    return series.map(normalize_imdb_id).astype("string")


def is_valid_imdb_id(value: object) -> bool:
    return isinstance(value, str) and IMDB_ID_PATTERN.fullmatch(value) is not None
