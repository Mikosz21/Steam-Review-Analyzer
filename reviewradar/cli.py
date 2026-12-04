import argparse
import logging
from pathlib import Path

from reviewradar.data import load_game_stats, load_reviews, save_game_stats, save_reviews
from reviewradar.eda import plot_overview, summarize
from reviewradar.sample import write_sample
from reviewradar.steam import SteamError, fetch_game_stats, fetch_months, read_game_list

log = logging.getLogger("reviewradar")

DEFAULT_DB = "data/steam.db"
DEFAULT_GAMES = "configs/games.toml"
DEFAULT_SAMPLE = "data/sample_dataset.parquet"
DEFAULT_EDA_DIR = "reports/eda"


def fetch(args):
    games = read_game_list(args.games)
    if args.app_id:
        games = [game for game in games if game["app_id"] in args.app_id]
    if not games:
        raise SystemExit("no matching games in the config")

    for game in games:
        try:
            save_game_stats(args.db, fetch_game_stats(game))
            windows = fetch_months(game, args.months, args.per_month)
            added = sum(save_reviews(args.db, window) for window in windows)
        except SteamError as error:
            log.error("%s: %s", game["name"], error)
            continue
        print(f"{game['name']}: +{added} new reviews")


def eda(args):
    if not Path(args.db).exists():
        raise SystemExit(f"{args.db} not found, run 'reviewradar fetch' first")
    reviews = load_reviews(args.db)
    if reviews.empty:
        raise SystemExit("no reviews in the database")

    print(summarize(reviews).to_string(float_format=lambda x: f"{x:.2f}"))
    print()
    print(load_game_stats(args.db).drop(columns="app_id").to_string(index=False))
    figure = Path(args.out) / "overview.png"
    plot_overview(reviews, figure)
    print(f"saved {figure}")


def sample(args):
    df = write_sample(args.out, args.games)
    print(f"wrote {len(df)} reviews to {args.out}")


def build_parser():
    parser = argparse.ArgumentParser(prog="reviewradar")
    parser.add_argument("--db", default=DEFAULT_DB, help="path to the sqlite database")
    commands = parser.add_subparsers(dest="command", required=True)

    fetch_command = commands.add_parser("fetch", help="download game stats and reviews")
    fetch_command.add_argument("--games", default=DEFAULT_GAMES, help="games config file")
    fetch_command.add_argument("--app-id", type=int, nargs="+", help="only these games")
    fetch_command.add_argument("--months", type=int, default=24, help="how far back to go")
    fetch_command.add_argument("--per-month", type=int, default=60, help="reviews per 30 days")
    fetch_command.set_defaults(func=fetch)

    eda_command = commands.add_parser("eda", help="summary tables and plots for the database")
    eda_command.add_argument("--out", default=DEFAULT_EDA_DIR, help="where to save the plots")
    eda_command.set_defaults(func=eda)

    sample_command = commands.add_parser("sample", help="generate a small fake dataset")
    sample_command.add_argument("--games", default=DEFAULT_GAMES, help="games config file")
    sample_command.add_argument("--out", default=DEFAULT_SAMPLE, help="output parquet file")
    sample_command.set_defaults(func=sample)
    return parser


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = build_parser().parse_args()
    args.func(args)
