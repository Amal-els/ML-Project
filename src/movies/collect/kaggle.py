"""P1 — Datasets Kaggle bruts.

Les datasets Kaggle se téléchargent à la main (ou avec la CLI `kaggle datasets download`).
Le fichier est copié TEL QUEL dans data/raw/kaggle/kaggle_<AAAAMMJJ>.csv ;
si deux datasets sont pris, le second va dans kaggle_<AAAAMMJJ>_b.csv et la fiche
SOURCE.md décrit les deux.

Pistes : « The Movies Dataset » (movies_metadata.csv : imdb_id, budget, revenue, genres…),
« TMDB 5000 Movie Dataset ». Vérifier la licence et la présence d'une colonne IMDb.
"""

from __future__ import annotations

import shutil
from datetime import date
from pathlib import Path

from movies.io import raw_path


def store_download(downloaded_file: Path, collected_on: date | None = None) -> Path:
    """Copie le fichier téléchargé sans le modifier, sous le nom du contrat C2."""
    target = raw_path("kaggle", collected_on, ext=Path(downloaded_file).suffix.lstrip("."))
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(downloaded_file, target)
    return target
