import random
from pathlib import Path

import pandas as pd

from reviewradar.schema import ASPECTS, DATASET_COLUMNS, LABEL_COLUMNS
from reviewradar.steam import read_game_list

SAMPLE_APP_IDS = [1091500, 413150, 892970, 730, 570, 230410]
SAMPLE_SPLITS = ["train", "train", "train", "train", "val", "test"]
ONLINE_GENRES = {"shooter", "f2p"}
END = pd.Timestamp("2026-10-31", tz="UTC")
DAYS = 730
SPIKE_DAYS = range(450, 480)

PHRASES = {
    ("gameplay", "pos"): [
        "Combat feels great and every fight is fun",
        "Addictive gameplay loop, I lost track of time",
        "Controls are tight and the mechanics have real depth",
    ],
    ("gameplay", "neg"): [
        "Gameplay gets repetitive after a few hours",
        "Combat is clunky and honestly boring",
        "Mechanics feel shallow and the grind never ends",
    ],
    ("technical", "pos"): [
        "Runs smooth at 144 fps with no crashes",
        "Well optimized, I haven't hit a single bug",
        "Loading times are short and performance is stable",
    ],
    ("technical", "neg"): [
        "Constant crashes and fps drops to 20",
        "Full of bugs and stuttering, needs a patch",
        "Terrible optimization, almost unplayable on my PC",
    ],
    ("story", "pos"): [
        "The story and characters are the best part",
        "Great writing, I cared about every quest",
        "The plot kept me hooked until the credits",
    ],
    ("story", "neg"): [
        "The story is predictable and the writing is weak",
        "Characters are flat and the plot goes nowhere",
        "Quests are filler and the narrative is a mess",
    ],
    ("audio_visual", "pos"): [
        "Graphics are gorgeous and the soundtrack is amazing",
        "Beautiful art style and great sound design",
        "The visuals are stunning and the music fits perfectly",
    ],
    ("audio_visual", "neg"): [
        "Graphics look dated and the sound is muddy",
        "Ugly textures and a forgettable soundtrack",
        "Visuals are bland and the audio keeps glitching",
    ],
    ("price", "pos"): [
        "Totally worth the price",
        "Great value for the money",
        "Cheap for how many hours of content you get",
    ],
    ("price", "neg"): [
        "Way too expensive for what you get",
        "Not worth the money at full price",
        "Wait for a sale, the price is not justified",
    ],
    ("multiplayer", "pos"): [
        "Playing with friends is a blast",
        "Co-op modes are great fun",
        "The pvp is balanced and matches feel fair",
    ],
    ("multiplayer", "neg"): [
        "Multiplayer is dead and matchmaking takes forever",
        "Co-op is broken and teams are badly balanced",
        "Finding a match takes ages and pvp is unbalanced",
    ],
    ("servers", "pos"): [
        "Servers are stable and the ping is low",
        "Netcode is solid, no disconnects at all",
        "Matchmaking is quick and the connection is rock solid",
    ],
    ("servers", "neg"): [
        "Servers keep going down and the lag is awful",
        "Constant disconnects and the ping is terrible",
        "Cheaters everywhere and the netcode is a joke",
    ],
    ("monetization", "pos"): [
        "Only cosmetics in the shop, no pay to win",
        "Fair monetization and the battle pass is reasonable",
        "You can unlock everything without spending a cent",
    ],
    ("monetization", "neg"): [
        "Total pay to win, you can't progress without paying",
        "Microtransactions everywhere and the lootboxes are a scam",
        "The cash shop ruins the game, the dlc is overpriced",
    ],
    ("community", "pos"): [
        "The community is friendly and helpful",
        "Players are chill and new people get help",
        "Great community, almost no toxic players",
    ],
    ("community", "neg"): [
        "The community is toxic and chat is full of insults",
        "Griefers and toxic players ruin every match",
        "Reports do nothing, the players are racist and toxic",
    ],
}


ENDINGS_UP = ["10/10 would recommend", "Highly recommended", "Buy it"]
ENDINGS_DOWN = ["Not recommended", "Refunded it", "Cannot recommend this"]


def aspect_odds(genre: str) -> dict[str, float]:
    odds = {
        "gameplay": 0.6,
        "technical": 0.3,
        "story": 0.3,
        "audio_visual": 0.25,
        "price": 0.2,
        "multiplayer": 0.02,
        "servers": 0.02,
        "monetization": 0.03,
        "community": 0.02,
    }
    if genre in ONLINE_GENRES:
        odds.update(story=0.05, multiplayer=0.4, servers=0.3, monetization=0.25, community=0.25)
    if genre == "f2p":
        odds["monetization"] = 0.4
    return odds


def make_review(rng: random.Random, genre: str, spike: bool) -> tuple[str, bool, dict[str, int]]:
    voted_up = rng.random() < (0.55 if genre == "f2p" else 0.78)
    odds = aspect_odds(genre)
    if spike:
        odds["technical"] = 0.8
        voted_up = voted_up and rng.random() < 0.3

    labels = dict.fromkeys(LABEL_COLUMNS, 0)
    parts = []
    for aspect in ASPECTS:
        if rng.random() >= odds[aspect]:
            continue
        positive = voted_up if rng.random() < 0.85 else not voted_up
        if spike and aspect == "technical":
            positive = False
        sign = "pos" if positive else "neg"
        parts.append(rng.choice(PHRASES[aspect, sign]))
        labels[f"{aspect}_{sign}"] = 1
    parts.append(rng.choice(ENDINGS_UP if voted_up else ENDINGS_DOWN))
    return ". ".join(parts), voted_up, labels


def generate_sample(games: list[dict], per_game: int = 300, seed: int = 7) -> pd.DataFrame:
    rng = random.Random(seed)
    start = END - pd.Timedelta(days=DAYS)
    rows = []
    for index, (game, split) in enumerate(zip(games, SAMPLE_SPLITS, strict=True)):
        for _ in range(per_game):
            day = rng.randrange(DAYS)
            if index == 0 and rng.random() < 0.2:
                day = rng.choice(SPIKE_DAYS)
            created = start + pd.Timedelta(days=day, seconds=rng.randrange(86400))
            spike = index == 0 and day in SPIKE_DAYS
            text, voted_up, labels = make_review(rng, game["genre"], spike)
            rows.append(
                {
                    "recommendation_id": str(len(rows) + 1),
                    "app_id": game["app_id"],
                    "game": game["name"],
                    "genre": game["genre"],
                    "text": text,
                    "voted_up": int(voted_up),
                    "created_at": int(created.timestamp()),
                    "split": split,
                    **labels,
                }
            )
    return pd.DataFrame(rows, columns=DATASET_COLUMNS)


def write_sample(out: str | Path, games_file: str | Path, per_game: int = 300) -> pd.DataFrame:
    by_id = {game["app_id"]: game for game in read_game_list(games_file)}
    df = generate_sample([by_id[app_id] for app_id in SAMPLE_APP_IDS], per_game)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out, index=False)
    return df
