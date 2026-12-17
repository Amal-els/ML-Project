"""Chemins du projet et clés d'API (lues depuis .env)."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DATA = ROOT / "data"
RAW = DATA / "raw"
INTERIM = DATA / "interim"
PROCESSED = DATA / "processed"
SAMPLE = DATA / "sample"

REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
TABLES = REPORTS / "tables"

MERGED_V0 = INTERIM / "movies_merged_v0.csv"
CLEAN_V1 = PROCESSED / "movies_clean_v1.csv"
CLEAN_FINAL = PROCESSED / "movies_clean.csv"
CLEANING_LOG = REPORTS / "cleaning_log.csv"

try:  # python-dotenv est optionnel pour les tests
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:  # pragma: no cover
    pass


def api_key(name: str) -> str:
    """Renvoie une clé d'API depuis l'environnement, ou lève une erreur claire."""
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(
            f"{name} manquante : copiez .env.example en .env et renseignez la clé."
        )
    return value
