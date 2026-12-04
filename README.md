# Steam Review Analyzer

Pick a game and see what players praise and complain about (gameplay, performance and bugs, story,
graphics and sound, price, multiplayer, servers, monetization and p2w, community), how it changes
over time, and what topics the negative reviews are about.

Parts: 1. data and app (done), 2. cleaning, LLM labeling and report, 3. TF-IDF baseline and
fine-tuned Hugging Face model, 4. clustering, trends and per-game statistics.

## Setup

Python 3.11 or newer.

```
python -m venv .venv
.venv\Scripts\activate        # Linux/Mac: source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Run

```
streamlit run app.py
```

In the sidebar enter `data/steam.db` (real data) or leave the default `data/sample_dataset.parquet`
(fake data).

## Data

Two datasets live in `data/steam.db`:

- reviews, one row per review: `load_reviews(path)`
- game stats, one row per game: `load_game_stats(path)`

Both functions are in `reviewradar/data.py`. Game stats have `app_id`, `name`, `genre`,
`release_date`, `is_free`, `price_usd`, `metacritic`, `reviews_total`, `positive_share`,
`multiplayer`, `in_app_purchases`, `steam_genres` and `current_players`. Join them with reviews on
`app_id`.

The database is committed, so do not run `fetch` unless the data is meant to change:

```
reviewradar fetch      # reviews and game stats for all games in configs/games.toml
reviewradar eda        # summary tables and plots
```

## Dataset format

`dataset.parquet` is what parts 2, 3 and 4 exchange: `recommendation_id`, `app_id`, `game`,
`genre`, `text`, `voted_up`, `created_at`, `split` (`train`, `val`, `test`) and 18 label columns
`<aspect>_pos` and `<aspect>_neg` with values 0 or 1. The nine aspects are `gameplay`, `technical`,
`story`, `audio_visual`, `price`, `multiplayer`, `servers`, `monetization` and `community`
(see `reviewradar/schema.py`). `reviewradar sample` generates a fake dataset in this format.

## Pipeline

`pipeline.analyze(df, game)` uses five functions grouped in `Components`. `reviewradar/stubs.py`
has simple placeholders, so the app works end to end. Replace them with the real ones:

- `predict_aspects(texts)`, probabilities for the 18 label columns (part 3)
- `cluster_negative(df, n_clusters)`, the same frame plus `cluster_id` (part 4)
- `aspect_trend(df, aspect, freq)`, columns `date`, `mentions`, `negative_share` (part 4)
- `name_clusters(df)`, `{cluster_id: name}` (part 2)
- `write_report(summary)`, report text (part 2)

If the dataframe already has the label columns, `predict_aspects` is skipped.

## Development

```
pytest
ruff check .
ruff format .
```
