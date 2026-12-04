import json

import pytest
import requests

from reviewradar import steam
from reviewradar.steam import SteamError

GAME = {"app_id": 100, "name": "Some Game", "genre": "rpg"}


class Reply:
    def __init__(self, payload=None, status=200, text=""):
        self.payload = payload
        self.status_code = status
        self.text = text

    def json(self):
        if self.payload is None:
            raise ValueError("not json")
        return self.payload


@pytest.fixture
def serve(monkeypatch):
    def install(*replies):
        queue = list(replies)
        calls = []

        def get(url, params=None, timeout=None):
            calls.append(params)
            reply = queue.pop(0)
            if isinstance(reply, Exception):
                raise reply
            return reply

        monkeypatch.setattr(steam.requests, "get", get)
        monkeypatch.setattr(steam.time, "sleep", lambda seconds: None)
        return calls

    return install


def raw_review(rec_id, text="fun game", voted_up=True):
    return {
        "recommendationid": str(rec_id),
        "review": text,
        "voted_up": voted_up,
        "timestamp_created": 1_700_000_000 + rec_id,
        "votes_up": 3,
        "author": {"playtime_at_review": 300},
    }


def page(reviews, cursor="next"):
    return Reply({"reviews": reviews, "cursor": cursor})


def sent(calls):
    return [json.loads(params["input_json"]) for params in calls]


def test_follows_cursor_until_empty_page(serve):
    calls = serve(page([raw_review(1), raw_review(2)], "c1"), page([raw_review(3)], "c2"), page([]))

    reviews = steam.fetch_window(GAME, 0, 100, limit=10)

    assert [r["recommendation_id"] for r in reviews] == ["1", "2", "3"]
    assert [request["cursor"] for request in sent(calls)] == ["*", "c1", "c2"]


def test_asks_for_english_reviews_in_the_given_window(serve):
    calls = serve(page([]))

    steam.fetch_window(GAME, 10, 20, limit=50)

    request = sent(calls)[0]
    assert request["appid"] == 100
    assert request["languages"] == ["english"]
    assert (request["date_range_start"], request["date_range_end"]) == (10, 20)
    assert request["num_per_page"] == 50


def test_stops_at_the_limit(serve):
    serve(page([raw_review(i) for i in range(1, 6)]))

    assert len(steam.fetch_window(GAME, 0, 100, limit=3)) == 3


def test_stops_when_the_cursor_does_not_change(serve):
    serve(page([raw_review(1)], "*"), page([raw_review(2)], "*"))

    assert len(steam.fetch_window(GAME, 0, 100, limit=10)) == 1


def test_reads_reviews_wrapped_in_response(serve):
    serve(Reply({"response": {"reviews": [raw_review(1)], "cursor": "c1"}}), page([]))

    assert len(steam.fetch_window(GAME, 0, 100, limit=10)) == 1


def test_skips_reviews_with_blank_text(serve):
    serve(page([raw_review(1, text="   "), raw_review(2)]), page([]))

    reviews = steam.fetch_window(GAME, 0, 100, limit=10)

    assert [r["recommendation_id"] for r in reviews] == ["2"]


def test_review_has_the_columns_we_store(serve):
    serve(page([raw_review(1, text=" great ", voted_up=False)]), page([]))

    review = steam.fetch_window(GAME, 0, 100, limit=10)[0]

    assert review["text"] == "great"
    assert review["voted_up"] == 0
    assert review["game"] == "Some Game"
    assert review["playtime_at_review"] == 300


def test_months_are_adjacent_windows_going_back(serve):
    calls = serve(*[page([raw_review(i)]) for i in range(3)])

    windows = list(steam.fetch_months(GAME, months=3, per_month=1))

    requests_sent = sent(calls)
    assert len(windows) == 3
    for newer, older in zip(requests_sent, requests_sent[1:], strict=False):
        assert older["date_range_end"] == newer["date_range_start"]
    assert all(r["date_range_end"] - r["date_range_start"] == 30 * 24 * 3600 for r in requests_sent)


def test_retries_on_rate_limit(serve):
    serve(Reply(status=429), page([raw_review(1)]), page([]))

    assert len(steam.fetch_window(GAME, 0, 100, limit=10)) == 1


def test_retries_on_connection_error(serve):
    serve(requests.ConnectionError("boom"), page([raw_review(1)]), page([]))

    assert len(steam.fetch_window(GAME, 0, 100, limit=10)) == 1


def test_gives_up_after_all_retries(serve):
    serve(*[Reply(status=503)] * steam.RETRIES)

    with pytest.raises(SteamError, match="status 503"):
        steam.fetch_window(GAME, 0, 100, limit=10)


def test_client_error_is_not_retried(serve):
    calls = serve(Reply(status=403))

    with pytest.raises(SteamError, match="403"):
        steam.fetch_window(GAME, 0, 100, limit=10)
    assert len(calls) == 1


def test_html_instead_of_json_is_an_error_with_a_preview(serve):
    serve(Reply(text="<!DOCTYPE html><html>store page</html>"))

    with pytest.raises(SteamError, match="DOCTYPE"):
        steam.fetch_window(GAME, 0, 100, limit=10)


def details(**data):
    base = {"name": "Some Game", "is_free": False, "genres": [{"description": "RPG"}]}
    return Reply({"100": {"success": True, "data": {**base, **data}}})


def players(count=1234):
    return Reply({"response": {"player_count": count, "result": 1}})


def summary(total=5000, positive=4500):
    return Reply({"query_summary": {"total_reviews": total, "total_positive": positive}})


def test_game_stats(serve):
    serve(
        details(
            release_date={"date": "10 Dec, 2020"},
            price_overview={"initial": 2999, "final": 1499},
            metacritic={"score": 86},
            categories=[{"description": "Multi-player"}, {"description": "In-App Purchases"}],
        ),
        players(),
        summary(),
    )

    stats = steam.fetch_game_stats(GAME)

    assert stats == {
        "app_id": 100,
        "name": "Some Game",
        "genre": "rpg",
        "release_date": "2020-12-10",
        "is_free": 0,
        "price_usd": 29.99,
        "metacritic": 86,
        "reviews_total": 5000,
        "positive_share": 0.9,
        "multiplayer": 1,
        "in_app_purchases": 1,
        "steam_genres": "RPG",
        "current_players": 1234,
    }


def test_free_game_without_optional_fields(serve):
    serve(details(is_free=True), players(), Reply({}))

    stats = steam.fetch_game_stats(GAME)

    assert stats["price_usd"] == 0.0
    assert stats["reviews_total"] is None
    assert stats["positive_share"] is None
    assert stats["metacritic"] is None
    assert stats["release_date"] is None
    assert stats["multiplayer"] == 0


def test_unknown_app_is_an_error(serve):
    serve(Reply({"100": {"success": False}}))

    with pytest.raises(SteamError, match="no app"):
        steam.fetch_game_stats(GAME)


def test_release_date_formats():
    assert steam.parse_release_date("Dec 10, 2020") == "2020-12-10"
    assert steam.parse_release_date("10 Dec, 2020") == "2020-12-10"
    assert steam.parse_release_date("Coming soon") is None


def test_simplify_ignores_symbols_and_case():
    assert steam.simplify("Battlefield™ 2042") == steam.simplify("battlefield 2042")


def test_games_file_is_valid(games_file):
    games = steam.read_game_list(games_file)
    ids = [game["app_id"] for game in games]

    assert 12 <= len(games) <= 20
    assert len(ids) == len(set(ids))
    assert sum(game["genre"] in {"shooter", "f2p"} for game in games) >= 5
