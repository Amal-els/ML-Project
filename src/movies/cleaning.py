"""P3 — Journal de nettoyage : chaque opération est tracée et justifiée.

Exemple :
    log = CleaningLog()
    before = len(df)
    df = df.drop_duplicates("imdb_id")
    log.record("doublons", "drop_duplicates sur imdb_id", rows_before=before,
               rows_after=len(df), reason="un film = une ligne")
    log.save()   # -> reports/cleaning_log.csv
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd

from movies import config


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
