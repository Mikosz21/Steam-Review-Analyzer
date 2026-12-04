import pandas as pd

from reviewradar.eda import plot_overview, summarize


def make_frame():
    day = 86400
    return pd.DataFrame(
        {
            "game": ["A", "A", "A", "B"],
            "text": ["great game with a lot of depth", "ok", "bad", "fine game overall really"],
            "voted_up": [1, 1, 0, 1],
            "created_at": [0, day, 40 * day, 80 * day],
        }
    )


def test_summarize_per_game():
    out = summarize(make_frame())

    assert list(out.index) == ["A", "B"]
    assert out.loc["A", "reviews"] == 3
    assert out.loc["A", "positive_share"] == 2 / 3
    assert out.loc["A", "short_share"] == 2 / 3
    assert out.loc["B", "median_words"] == 4


def test_summarize_dates_are_readable():
    out = summarize(make_frame())

    assert str(out.loc["A", "first"]) == "1970-01-01"


def test_plot_overview_writes_a_file(tmp_path):
    path = tmp_path / "plots" / "overview.png"

    plot_overview(make_frame(), path)

    assert path.stat().st_size > 0
