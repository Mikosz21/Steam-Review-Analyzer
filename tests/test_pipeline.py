from dataclasses import replace

import pytest

from reviewradar.pipeline import analyze, stub_components
from reviewradar.schema import ASPECTS, LABEL_COLUMNS


def test_analysis_covers_one_game(sample):
    result = analyze(sample, "Valheim")

    assert set(result.reviews["game"]) == {"Valheim"}
    assert list(result.aspects["aspect"]) == ASPECTS
    assert "Valheim" in result.report


def test_trend_for_every_aspect(sample):
    result = analyze(sample, "Valheim", trend_freq="M")

    assert list(result.trends) == ASPECTS
    assert list(result.trends["gameplay"].columns) == ["date", "mentions", "negative_share"]


def test_negative_reviews_get_clusters(sample):
    result = analyze(sample, "Counter-Strike 2")

    assert len(result.negatives) > 0
    assert result.negatives[[f"{a}_neg" for a in ASPECTS]].any(axis=1).all()
    assert set(result.negatives["cluster_id"]) <= set(result.cluster_names)


def test_predicts_labels_when_they_are_missing(sample):
    raw = sample.drop(columns=LABEL_COLUMNS)

    result = analyze(raw, "Valheim")

    assert set(LABEL_COLUMNS) <= set(result.reviews.columns)
    assert result.aspects[["positive", "negative"]].to_numpy().sum() > 0


def test_uses_the_components_it_is_given(sample):
    components = replace(stub_components(), write_report=lambda summary: summary["game"].upper())

    result = analyze(sample, "Valheim", components)

    assert result.report == "VALHEIM"


def test_game_without_negative_reviews(sample):
    clean = sample.copy()
    clean[[c for c in LABEL_COLUMNS if c.endswith("_neg")]] = 0

    result = analyze(clean, "Valheim")

    assert result.negatives.empty
    assert result.cluster_names == {}


def test_unknown_game_raises(sample):
    with pytest.raises(ValueError):
        analyze(sample, "No Such Game")
