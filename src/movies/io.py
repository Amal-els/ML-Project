"""Contrats C2 et C6 — où lire et écrire les fichiers échangés."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import pandas as pd

from movies import config
from movies.schema import CSV_OPTIONS, MISSING_TOKENS, SOURCES


def raw_path(source: str, collected_on: date | None = None, ext: str = "csv") -> Path:
    """Chemin d'un fichier brut : data/raw/<source>/<source>_<AAAAMMJJ>.<ext>."""
    if source not in SOURCES:
        raise ValueError(f"source inconnue : {source!r} (attendu : {SOURCES})")
    stamp = (collected_on or date.today()).strftime("%Y%m%d")
    return config.RAW / source / f"{source}_{stamp}.{ext}"


def save_raw(df: pd.DataFrame, source: str, collected_on: date | None = None) -> Path:
    """Écrit un DataFrame brut collecté (API) au bon endroit. N'altère pas les données."""
    path = raw_path(source, collected_on)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, **CSV_OPTIONS)
    return path


def latest_raw(source: str) -> Path:
    """Fichier brut principal le plus récent d'une source (d'après la date dans le nom).

    Les fichiers secondaires à suffixe (ex. kaggle_20261214_imdb5000.csv) sont ignorés :
    on les lit avec `extra_raw()`.
    """
    folder = config.RAW / source
    pattern = re.compile(rf"^{source}_\d{{8}}\.(csv|tsv|json)$")
    files = sorted(p for p in folder.glob(f"{source}_*.*") if pattern.match(p.name))
    if not files:
        raise FileNotFoundError(f"aucun fichier brut pour {source!r} dans {folder}")
    return files[-1]


def extra_raw(source: str, suffix: str) -> Path:
    """Fichier brut secondaire le plus récent : data/raw/<source>/<source>_<date>_<suffix>.<ext>."""
    folder = config.RAW / source
    pattern = re.compile(rf"^{source}_\d{{8}}_{suffix}\.(csv|tsv|json)$")
    files = sorted(p for p in folder.glob(f"{source}_*_{suffix}.*") if pattern.match(p.name))
    if not files:
        raise FileNotFoundError(f"aucun fichier {source}_*_{suffix} dans {folder}")
    return files[-1]


def read_csv(path: Path | str, **kwargs) -> pd.DataFrame:
    """Lecture CSV avec les conventions communes de valeurs manquantes."""
    path = Path(path)
    sep = "\t" if path.suffix == ".tsv" else ","
    options = {"sep": sep, "na_values": list(MISSING_TOKENS), "keep_default_na": True,
               "low_memory": False}
    options.update(kwargs)
    return pd.read_csv(path, **options)


def load_raw(source: str) -> pd.DataFrame:
    return read_csv(latest_raw(source))


def load_merged() -> pd.DataFrame:
    """Dataset fusionné v0 (P2)."""
    return read_csv(config.MERGED_V0, dtype={"imdb_id": "string"})


def load_clean(version: str = "final") -> pd.DataFrame:
    """Dataset propre (P3) : version 'v1' (lundi) ou 'final' (mardi)."""
    path = {"v1": config.CLEAN_V1, "final": config.CLEAN_FINAL}[version]
    return read_csv(path, dtype={"imdb_id": "string"})


def load_dataset(name: str) -> pd.DataFrame:
    """Pour P4/P5 : 'merged', 'clean_v1' ou 'clean' — change un seul paramètre."""
    loaders = {"merged": load_merged, "clean_v1": lambda: load_clean("v1"),
               "clean": lambda: load_clean("final")}
    return loaders[name]()


def save_dataset(df: pd.DataFrame, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, **CSV_OPTIONS)
    return path


def save_table(df: pd.DataFrame, name: str, section: str, index: bool = False) -> Path:
    """Enregistre un tableau dans reports/tables/<section>/<name>.csv (pour le rapport)."""
    path = config.TABLES / section / f"{name}.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=index, encoding="utf-8")
    return path


def save_figure(fig, name: str, section: str) -> Path:
    """Enregistre une figure dans reports/figures/<section>/<name>.png (pour le rapport)."""
    path = config.FIGURES / section / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    return path
