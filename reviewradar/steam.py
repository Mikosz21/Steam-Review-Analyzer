import json
import logging
import re
import time
import tomllib
from datetime import datetime

import requests

log = logging.getLogger(__name__)

REVIEWS_URL = "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/"
PLAYERS_URL = "https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/"
DETAILS_URL = "https://store.steampowered.com/api/appdetails"
RETRY_STATUSES = {429, 500, 502, 503, 504}
DATE_FORMATS = ["%d %b, %Y", "%b %d, %Y"]
MONTH_SECONDS = 30 * 24 * 3600
PAGE_SIZE = 100
RETRIES = 4
BACKOFF = 2
DELAY = 0.5


class SteamError(Exception):
    pass


def read_game_list(path):
    with open(path, "rb") as f:
        return tomllib.load(f)["game"]


def read_json(response, url):
    if response.status_code >= 400:
        raise SteamError(f"{url} answered with status {response.status_code}")
    try:
        return response.json()
    except ValueError:
        raise SteamError(f"{url} did not return json: {response.text[:100]!r}") from None


def get_json(url, params):
    problem = ""
    for attempt in range(RETRIES):
        try:
            response = requests.get(url, params=params, timeout=20)
        except (requests.ConnectionError, requests.Timeout) as error:
            problem = str(error)
        else:
            if response.status_code not in RETRY_STATUSES:
                return read_json(response, url)
            problem = f"status {response.status_code}"
        log.warning("%s, retrying", problem)
        time.sleep(BACKOFF * 2**attempt)
    raise SteamError(f"giving up on {url} after {RETRIES} attempts: {problem}")


def parse_review(raw, game):
    return {
        "recommendation_id": str(raw["recommendationid"]),
        "app_id": game["app_id"],
        "game": game["name"],
        "genre": game["genre"],
        "text": raw["review"].strip(),
        "voted_up": int(bool(raw.get("voted_up"))),
        "created_at": raw.get("timestamp_created", 0),
        "votes_up": raw.get("votes_up", 0),
        "playtime_at_review": raw.get("author", {}).get("playtime_at_review", 0),
    }


def review_request(app_id, per_page, cursor="*", **window):
    return {
        "appid": app_id,
        "filter": 1,
        "languages": ["english"],
        "purchase_type": 1,
        "filter_offtopic_activity": False,
        "num_per_page": per_page,
        "cursor": cursor,
        **window,
    }


def get_reviews(request):
    data = get_json(REVIEWS_URL, {"input_json": json.dumps(request)})
    return data.get("response", data)


def fetch_window(game, start, end, limit):
    reviews = []
    cursor = "*"
    while len(reviews) < limit:
        per_page = min(PAGE_SIZE, limit - len(reviews))
        window = {"date_range_start": start, "date_range_end": end}
        data = get_reviews(review_request(game["app_id"], per_page, cursor, **window))

        page = data.get("reviews", [])
        reviews += [parse_review(raw, game) for raw in page if raw.get("review", "").strip()]

        next_cursor = data.get("cursor")
        if not page or not next_cursor or next_cursor == cursor:
            break
        cursor = next_cursor
        time.sleep(DELAY)
    return reviews[:limit]


def fetch_months(game, months, per_month):
    end = int(time.time())
    for _ in range(months):
        start = end - MONTH_SECONDS
        yield fetch_window(game, start, end, per_month)
        end = start


def simplify(name):
    return re.sub(r"[^a-z0-9]", "", name.lower())


def parse_release_date(text):
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(text, date_format).date().isoformat()
        except ValueError:
            continue
    return None


def fetch_game_stats(game):
    app_id = game["app_id"]
    details = get_json(DETAILS_URL, {"appids": app_id, "cc": "us", "l": "english"})
    entry = details.get(str(app_id), {})
    if not entry.get("success"):
        raise SteamError(f"steam has no app with id {app_id}")
    data = entry["data"]
    if simplify(game["name"]) not in simplify(data["name"]):
        log.warning("app %s is '%s' on steam, config says '%s'", app_id, data["name"], game["name"])

    players = get_json(PLAYERS_URL, {"appid": app_id}).get("response", {})
    summary = get_reviews(review_request(app_id, 1)).get("query_summary", {})
    total = summary.get("total_reviews")
    positive = summary.get("total_positive")
    categories = {category["description"] for category in data.get("categories", [])}
    price = data.get("price_overview")
    if price:
        price_usd = price["initial"] / 100
    else:
        price_usd = 0.0 if data.get("is_free") else None

    return {
        "app_id": app_id,
        "name": game["name"],
        "genre": game["genre"],
        "release_date": parse_release_date(data.get("release_date", {}).get("date", "")),
        "is_free": int(bool(data.get("is_free"))),
        "price_usd": price_usd,
        "metacritic": data.get("metacritic", {}).get("score"),
        "reviews_total": total,
        "positive_share": positive / total if total and positive is not None else None,
        "multiplayer": int("Multi-player" in categories),
        "in_app_purchases": int("In-App Purchases" in categories),
        "steam_genres": ", ".join(genre["description"] for genre in data.get("genres", [])),
        "current_players": players.get("player_count"),
    }
