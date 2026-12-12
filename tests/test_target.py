import numpy as np
import pandas as pd

from movies.schema import SUCCESS_ROI_THRESHOLD
from movies.target import add_target, compute_class, compute_roi


def test_roi_missing_or_zero_is_nan():
    revenue = pd.Series([300.0, 100.0, np.nan, 0.0, 50.0])
    budget = pd.Series([100.0, 0.0, 100.0, 100.0, np.nan])
    roi = compute_roi(revenue, budget)
    assert roi[0] == 3.0
    assert roi[1:].isna().all()


def test_class_threshold_is_inclusive():
    budget = pd.Series([100.0, 100.0, 100.0])
    revenue = budget * pd.Series([SUCCESS_ROI_THRESHOLD, SUCCESS_ROI_THRESHOLD - 0.01, 5.0])
    assert compute_class(revenue, budget).tolist() == [1, 0, 1]


def test_class_unknown_is_na_and_dtype_int64():
    labels = compute_class(pd.Series([np.nan, 10.0]), pd.Series([5.0, 0.0]))
    assert str(labels.dtype) == "Int64"
    assert labels.isna().all()


def test_add_target_adds_columns_without_mutating():
    df = pd.DataFrame({"budget_usd": [10.0, 10.0], "revenue_usd": [30.0, 5.0]})
    out = add_target(df)
    assert "class" not in df.columns
    assert out["class"].tolist() == [1, 0]
    assert out["roi"].tolist() == [3.0, 0.5]
