from pathlib import Path

import pytest

from reviewradar.sample import write_sample


@pytest.fixture(scope="session")
def games_file():
    return Path(__file__).parent.parent / "configs" / "games.toml"


@pytest.fixture(scope="session")
def sample(tmp_path_factory, games_file):
    path = tmp_path_factory.mktemp("sample") / "sample.parquet"
    return write_sample(path, games_file, per_game=100)


@pytest.fixture
def review():
    return {
        "recommendation_id": "1",
        "app_id": 100,
        "game": "Some Game",
        "genre": "rpg",
        "text": "fun",
        "voted_up": 1,
        "created_at": 1_700_000_000,
        "votes_up": 0,
        "playtime_at_review": 10,
    }


@pytest.fixture
def game_stats():
    return {
        "app_id": 100,
        "name": "Some Game",
        "genre": "rpg",
        "release_date": "2020-12-10",
        "is_free": 0,
        "price_usd": 29.99,
        "metacritic": None,
        "reviews_total": 5000,
        "positive_share": 0.9,
        "multiplayer": 1,
        "in_app_purchases": 0,
        "steam_genres": "RPG",
        "current_players": 1234,
    }
