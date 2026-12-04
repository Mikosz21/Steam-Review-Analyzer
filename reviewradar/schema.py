ASPECTS = [
    "gameplay",
    "technical",
    "story",
    "audio_visual",
    "price",
    "multiplayer",
    "servers",
    "monetization",
    "community",
]

ASPECT_NAMES = {
    "gameplay": "Rozgrywka",
    "technical": "Wydajność i błędy",
    "story": "Fabuła",
    "audio_visual": "Grafika i dźwięk",
    "price": "Cena",
    "multiplayer": "Multiplayer",
    "servers": "Serwery i sieć",
    "monetization": "Monetyzacja (p2w)",
    "community": "Społeczność",
}

RAW_COLUMNS = ["recommendation_id", "app_id", "game", "genre", "text", "voted_up", "created_at"]
META_COLUMNS = [*RAW_COLUMNS, "split"]
LABEL_COLUMNS = [f"{aspect}_{sign}" for aspect in ASPECTS for sign in ("pos", "neg")]
DATASET_COLUMNS = META_COLUMNS + LABEL_COLUMNS
