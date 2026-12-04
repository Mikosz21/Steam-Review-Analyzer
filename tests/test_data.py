import pytest

from reviewradar import data
from reviewradar.sample import write_sample


def test_saved_reviews_can_be_loaded(tmp_path, review):
    db = tmp_path / "steam.db"

    added = data.save_reviews(db, [review, {**review, "recommendation_id": "2", "voted_up": 0}])

    assert added == 2
    assert list(data.load_reviews(db)["voted_up"]) == [1, 0]


def test_saving_the_same_review_twice_adds_nothing(tmp_path, review):
    db = tmp_path / "steam.db"
    data.save_reviews(db, [review])

    assert data.save_reviews(db, [review]) == 0
    assert len(data.load_reviews(db)) == 1


def test_game_stats_are_replaced_on_refresh(tmp_path, game_stats):
    db = tmp_path / "steam.db"
    data.save_game_stats(db, game_stats)
    data.save_game_stats(db, {**game_stats, "current_players": 99})

    stats = data.load_game_stats(db)

    assert list(stats["current_players"]) == [99]
    assert stats["metacritic"].isna().all()


def test_reads_parquet(tmp_path, games_file):
    path = tmp_path / "sample.parquet"
    write_sample(path, games_file, per_game=10)

    assert len(data.read_dataset(path)) == 60


def test_parquet_without_labels_is_rejected(tmp_path, games_file):
    path = tmp_path / "sample.parquet"
    write_sample(path, games_file, per_game=10).drop(columns=["price_neg"]).to_parquet(path)

    with pytest.raises(ValueError, match="price_neg"):
        data.read_dataset(path)


def test_reads_sqlite(tmp_path, review):
    db = tmp_path / "steam.db"
    data.save_reviews(db, [review])

    assert list(data.read_dataset(db)["game"]) == ["Some Game"]


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        data.read_dataset(tmp_path / "nope.parquet")


def test_unsupported_file_type(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("a,b")

    with pytest.raises(ValueError, match="unsupported"):
        data.read_dataset(path)
