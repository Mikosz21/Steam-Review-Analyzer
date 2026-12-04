import pandas as pd

from reviewradar import stubs
from reviewradar.schema import ASPECTS, LABEL_COLUMNS


def test_predict_aspects_returns_label_columns():
    out = stubs.predict_aspects(["fine", "also fine"])

    assert list(out.columns) == LABEL_COLUMNS
    assert len(out) == 2


def test_predict_aspects_finds_aspect_and_sign():
    out = stubs.predict_aspects(["The servers are terrible", "Great graphics"])

    assert out.loc[0, "servers_neg"] == 1
    assert out.loc[1, "audio_visual_pos"] == 1


def test_predict_aspects_without_keywords_is_all_zeros():
    out = stubs.predict_aspects(["nothing to see here"])

    assert out.to_numpy().sum() == 0


def test_cluster_negative_uses_the_negative_aspect():
    df = pd.DataFrame({f"{a}_neg": [0, 0] for a in ASPECTS})
    df.loc[0, "price_neg"] = 1
    df.loc[1, "servers_neg"] = 1

    out = stubs.cluster_negative(df, 5)

    assert list(out["cluster_id"]) == [ASPECTS.index("price"), ASPECTS.index("servers")]


def test_aspect_trend_groups_by_month():
    day = 86400
    df = pd.DataFrame(
        {
            "created_at": [0, day, 40 * day, 41 * day],
            "price_pos": [1, 0, 0, 0],
            "price_neg": [0, 1, 1, 1],
        }
    )

    out = stubs.aspect_trend(df, "price", "M")

    assert list(out["mentions"]) == [2, 2]
    assert list(out["negative_share"]) == [0.5, 1.0]


def test_aspect_trend_ignores_reviews_that_skip_the_aspect():
    df = pd.DataFrame({"created_at": [0, 1], "price_pos": [0, 1], "price_neg": [0, 0]})

    out = stubs.aspect_trend(df, "price", "M")

    assert list(out["mentions"]) == [1]


def test_write_report_lists_the_worst_aspects():
    aspects = [
        {"name": "Cena", "negative": 5},
        {"name": "Fabuła", "negative": 0},
        {"name": "Serwery i sieć", "negative": 9},
    ]
    summary = {"game": "Test", "reviews": 20, "positive_share": 0.5, "aspects": aspects}

    report = stubs.write_report(summary)

    assert report.index("Serwery") < report.index("Cena")
    assert "Fabuła" not in report
