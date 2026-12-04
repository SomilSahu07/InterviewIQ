"""Metric definitions used by the reproducible academic report."""

import runpy
from pathlib import Path

import pytest

MODULE = runpy.run_path(
    str(Path(__file__).resolve().parents[1] / "scripts" / "evaluate_academic.py")
)


def test_rank_ties_and_undefined_correlation(tmp_path):
    assert MODULE["average_ranks"]([20, 10, 20, 30]) == [2.5, 1, 2.5, 4]
    ratings = tmp_path / "ratings.csv"
    ratings.write_text("answer_id,model_score,rater_a,rater_b\nx,50,40,40\ny,50,60,60\n")
    result = MODULE["assess_raters"](ratings)
    assert result["spearman"] is None
    assert result["mean_absolute_error"] == 10
    ratings.write_text("answer_id,model_score,rater_a,rater_b\nx,50,40,40\nx,60,60,60\n")
    with pytest.raises(ValueError):
        MODULE["assess_raters"](ratings)
