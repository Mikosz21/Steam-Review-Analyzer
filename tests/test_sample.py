import pandas as pd

from reviewradar.sample import PHRASES, SAMPLE_APP_IDS, generate_sample, write_sample
from reviewradar.schema import DATASET_COLUMNS, LABEL_COLUMNS
from reviewradar.steam import read_game_list


def test_columns_follow_the_contract(sample):
    assert list(sample.columns) == DATASET_COLUMNS
    assert len(sample) == 100 * len(SAMPLE_APP_IDS)


def test_labels_are_binary(sample):
    assert sample[LABEL_COLUMNS].isin([0, 1]).all().all()


def test_each_game_is_in_one_split(sample):
    assert (sample.groupby("game")["split"].nunique() == 1).all()
    assert set(sample["split"]) == {"train", "val", "test"}


def test_test_split_has_an_online_game(sample):
    genres = set(sample.loc[sample["split"] == "test", "genre"])

    assert genres & {"shooter", "f2p"}


def test_labels_match_text(sample):
    rows = sample[sample["technical_neg"] == 1]

    assert len(rows) > 0
    assert all(any(p in text for p in PHRASES["technical", "neg"]) for text in rows["text"])


def test_same_seed_gives_same_data(games_file):
    by_id = {game["app_id"]: game for game in read_game_list(games_file)}
    games = [by_id[app_id] for app_id in SAMPLE_APP_IDS]

    first = generate_sample(games, per_game=20, seed=1)
    second = generate_sample(games, per_game=20, seed=1)

    pd.testing.assert_frame_equal(first, second)


def test_first_game_has_a_technical_spike(sample):
    game = sample[sample["game"] == "Cyberpunk 2077"]
    dates = pd.to_datetime(game["created_at"], unit="s")
    start = pd.Timestamp("2026-10-31") - pd.Timedelta(days=730)
    in_spike = (dates >= start + pd.Timedelta(days=450)) & (dates < start + pd.Timedelta(days=480))

    assert game[in_spike]["technical_neg"].mean() > 0.5
    assert game[~in_spike]["technical_neg"].mean() < 0.3


def test_written_file_is_read_back(tmp_path, games_file):
    out = tmp_path / "nested" / "sample.parquet"
    write_sample(out, games_file, per_game=10)

    assert list(pd.read_parquet(out).columns) == DATASET_COLUMNS
