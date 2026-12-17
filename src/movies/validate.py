"""Vérifie qu'un fichier brut respecte les contrats avant le point de contrôle.

Usage :
    python -m movies.validate data/raw/tmdb/tmdb_20261213.csv --source tmdb
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from movies.ids import IMDB_ID_PATTERN, normalize_imdb_ids
from movies.io import read_csv
from movies.schema import KEY_COLUMNS, SOURCES

# Sources téléchargées telles quelles (contrat C1) : on ne corrige pas le fichier.
DOWNLOADED_SOURCES: frozenset[str] = frozenset({"kaggle", "imdb"})

# Un second fichier d'une même source prend un suffixe : kaggle_20261214_imdb5000.csv
FILENAME_PATTERN = re.compile(
    r"^(?P<source>[a-z]+)_(?P<date>\d{8})(?:_(?P<suffix>[a-z0-9]+))?\.(csv|tsv|json)$"
)


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    info: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def validate_frame(df: pd.DataFrame, source: str, key: str | None = None) -> Report:
    """`key` remplace KEY_COLUMNS[source] pour un second fichier de la source."""
    report = Report()
    key = key or KEY_COLUMNS[source]
    report.info.append(f"{len(df)} lignes, {df.shape[1]} colonnes")

    if key not in df.columns:
        report.errors.append(
            f"colonne clé {key!r} absente (colonnes : {list(df.columns)[:10]}…). "
            f"Ajoutez-la ou corrigez KEY_COLUMNS[{source!r}] dans schema.py."
        )
        return report

    raw_ids = df[key]
    normalized = normalize_imdb_ids(raw_ids)
    unusable = int(normalized.isna().sum())
    if unusable:
        report.warnings.append(f"{unusable} lignes sans identifiant IMDb exploitable")

    # Les sources API doivent déjà écrire le format canonique. Les fichiers
    # téléchargés (C1) restent tels quels : un format invalide y est signalé,
    # et la ligne sera exclue à la fusion.
    if key == "imdb_id":
        present = raw_ids.dropna().astype(str)
        bad = int((~present.str.fullmatch(IMDB_ID_PATTERN.pattern)).sum())
        if bad:
            message = (
                f"{bad} valeurs de imdb_id hors format 'tt' + 7 chiffres "
                "(utilisez movies.ids.normalize_imdb_id)"
            )
            if source in DOWNLOADED_SOURCES:
                report.warnings.append(message + " — fichier téléchargé : exclues à la fusion")
            else:
                report.errors.append(message)

    dupes = int(normalized.dropna().duplicated().sum())
    if dupes:
        report.warnings.append(f"{dupes} identifiants en double (à signaler dans la fiche)")
    report.info.append(f"{int(normalized.nunique())} films distincts")
    return report


def validate_file(path: Path, source: str, key: str | None = None) -> Report:
    report = Report()
    if source not in SOURCES:
        report.errors.append(f"source inconnue {source!r} (attendu : {SOURCES})")
        return report
    if not path.exists():
        report.errors.append(f"fichier introuvable : {path}")
        return report

    match = FILENAME_PATTERN.match(path.name)
    if match is None or match["source"] != source:
        report.errors.append(
            f"nom de fichier attendu : {source}_AAAAMMJJ.csv ou {source}_AAAAMMJJ_<suffixe>.csv "
            f"(reçu : {path.name})"
        )
    if path.parent.name != source:
        report.warnings.append(f"le fichier devrait être dans data/raw/{source}/")
    if not (path.parent / "SOURCE.md").exists():
        report.errors.append(f"fiche de source manquante : {path.parent / 'SOURCE.md'}")

    df = pd.read_json(path) if path.suffix == ".json" else read_csv(path, dtype=str)
    frame_report = validate_frame(df, source, key)
    report.errors += frame_report.errors
    report.warnings += frame_report.warnings
    report.info += frame_report.info
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", type=Path)
    parser.add_argument("--source", required=True, choices=SOURCES)
    parser.add_argument("--key", help="colonne clé si différente de KEY_COLUMNS (second fichier)")
    args = parser.parse_args(argv)

    report = validate_file(args.path, args.source, args.key)
    for line in report.info:
        print(f"  info    {line}")
    for line in report.warnings:
        print(f"  ATTENTION {line}")
    for line in report.errors:
        print(f"  ERREUR  {line}")
    print("OK : prêt pour le point de contrôle" if report.ok else "ÉCHEC : à corriger")
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
