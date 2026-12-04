import pandas as pd

from reviewradar.schema import ASPECT_NAMES, ASPECTS, LABEL_COLUMNS

KEYWORDS = {
    "gameplay": ["gameplay", "combat", "mechanics", "controls", "grind"],
    "technical": ["bug", "crash", "fps", "optimiz", "stutter", "performance"],
    "story": ["story", "plot", "characters", "writing", "quest"],
    "audio_visual": ["graphics", "visuals", "soundtrack", "sound", "music", "textures"],
    "price": ["price", "money", "expensive", "cheap", "sale", "value"],
    "multiplayer": ["multiplayer", "co-op", "friends", "pvp", "matchmaking"],
    "servers": ["server", "disconnect", "ping", "netcode", "cheater", "lag"],
    "monetization": ["pay to win", "p2w", "microtransaction", "lootbox", "dlc", "battle pass"],
    "community": ["toxic", "community", "chat", "griefer", "racist"],
}

NEGATIVE_WORDS = [
    "bad",
    "terrible",
    "awful",
    "boring",
    "broken",
    "unplayable",
    "constant",
    "ruin",
    "scam",
    "toxic",
    "dead",
    "weak",
    "clunky",
    "repetitive",
    "ugly",
    "dated",
    "expensive",
    "too",
    "not ",
    "lag",
    "crash",
    "bugs",
]


def predict_aspects(texts: list[str]) -> pd.DataFrame:
    rows = []
    for text in texts:
        lower = text.lower()
        sign = "neg" if any(word in lower for word in NEGATIVE_WORDS) else "pos"
        row = dict.fromkeys(LABEL_COLUMNS, 0.0)
        for aspect, words in KEYWORDS.items():
            if any(word in lower for word in words):
                row[f"{aspect}_{sign}"] = 1.0
        rows.append(row)
    return pd.DataFrame(rows, columns=LABEL_COLUMNS)


def cluster_negative(df: pd.DataFrame, n_clusters: int) -> pd.DataFrame:
    negative = df[[f"{aspect}_neg" for aspect in ASPECTS]].to_numpy()
    return df.assign(cluster_id=negative.argmax(axis=1))


def aspect_trend(df: pd.DataFrame, aspect: str, freq: str) -> pd.DataFrame:
    dates = pd.to_datetime(df["created_at"], unit="s")
    mentioned = df[(df[f"{aspect}_pos"] == 1) | (df[f"{aspect}_neg"] == 1)]
    grouped = mentioned.groupby(dates[mentioned.index].dt.to_period(freq))
    out = pd.DataFrame(
        {"mentions": grouped.size(), "negative_share": grouped[f"{aspect}_neg"].mean()}
    )
    out.index = out.index.to_timestamp()
    return out.rename_axis("date").reset_index()


def name_clusters(df: pd.DataFrame) -> dict[int, str]:
    return {int(cid): ASPECT_NAMES[ASPECTS[int(cid)]] for cid in df["cluster_id"].unique()}


def write_report(summary: dict) -> str:
    worst = sorted(summary["aspects"], key=lambda a: a["negative"], reverse=True)[:3]
    lines = [
        f"### {summary['game']}",
        "",
        f"Przeanalizowano {summary['reviews']} recenzji, {summary['positive_share']:.0%} z nich "
        "jest pozytywnych.",
        "",
        "Najczęściej krytykowane aspekty:",
    ]
    lines += [f"- {a['name']}: {a['negative']} negatywnych opinii" for a in worst if a["negative"]]
    return "\n".join(lines)
