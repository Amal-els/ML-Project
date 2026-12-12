"""Contrat C4 — calcul unique de `roi` et de la variable cible `class`.

Personne ne recode cette règle dans son notebook : on importe ces fonctions.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from movies.schema import SUCCESS_ROI_THRESHOLD


def compute_roi(revenue: pd.Series, budget: pd.Series) -> pd.Series:
    """roi = revenue / budget ; NaN si l'un manque ou si l'un est <= 0."""
    revenue = pd.to_numeric(revenue, errors="coerce").astype(float)
    budget = pd.to_numeric(budget, errors="coerce").astype(float)
    valid = (budget > 0) & (revenue > 0)
    return (revenue / budget).where(valid, np.nan)


def compute_class(
    revenue: pd.Series,
    budget: pd.Series,
    threshold: float = SUCCESS_ROI_THRESHOLD,
) -> pd.Series:
    """class = 1 si roi >= threshold, 0 sinon, <NA> si roi inconnu."""
    roi = compute_roi(revenue, budget)
    labels = pd.Series(pd.NA, index=roi.index, dtype="Int64")
    known = roi.notna()
    labels[known] = (roi[known] >= threshold).astype(int)
    return labels


def add_target(df: pd.DataFrame, threshold: float = SUCCESS_ROI_THRESHOLD) -> pd.DataFrame:
    """Ajoute `roi` et `class` à partir de `revenue_usd` et `budget_usd`."""
    out = df.copy()
    out["roi"] = compute_roi(out["revenue_usd"], out["budget_usd"])
    out["class"] = compute_class(out["revenue_usd"], out["budget_usd"], threshold)
    return out
