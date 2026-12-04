import pytest

from reviewradar import cli
from reviewradar.cli import build_parser
from reviewradar.data import load_game_stats, load_reviews, save_game_stats, save_reviews
from reviewradar.steam import SteamError


def run(*argv):
    args = build_parser().parse_args(argv)
    args.func(args)


def test_sample_command(tmp_path, games_file, capsys):
    out = tmp_path / "sample.parquet"

    run("sample", "--games", str(games_file), "--out", str(out))

    assert out.exists()
    assert "1800 reviews" in capsys.readouterr().out


def test_fetch_saves_stats_and_reviews(
    tmp_path, games_file, review, game_stats, monkeypatch, capsys
):
    db = tmp_path / "steam.db"
    monkeypatch.setattr(cli, "fetch_game_stats", lambda game: game_stats)
    monkeypatch.setattr(cli, "fetch_months", lambda game, months, per_month: [[review]])

    run("--db", str(db), "fetch", "--games", str(games_file), "--app-id", "1091500")

    assert len(load_reviews(db)) == 1
    assert len(load_game_stats(db)) == 1
    assert "+1 new reviews" in capsys.readouterr().out


def test_fetch_goes_on_after_a_steam_error(tmp_path, games_file, review, game_stats, monkeypatch):
    db = tmp_path / "steam.db"

    def fetch_stats(game):
        if game["app_id"] == 1091500:
            raise SteamError("boom")
        return game_stats

    monkeypatch.setattr(cli, "fetch_game_stats", fetch_stats)
    monkeypatch.setattr(cli, "fetch_months", lambda game, months, per_month: [[review]])

    run("--db", str(db), "fetch", "--games", str(games_file), "--app-id", "1091500", "413150")

    assert len(load_reviews(db)) == 1


def test_fetch_with_unknown_app_id_exits(tmp_path, games_file):
    with pytest.raises(SystemExit):
        run(
            "--db", str(tmp_path / "steam.db"), "fetch", "--games", str(games_file), "--app-id", "1"
        )


def test_eda_command(tmp_path, review, game_stats, capsys):
    db = tmp_path / "steam.db"
    save_reviews(db, [review])
    save_game_stats(db, game_stats)

    run("--db", str(db), "eda", "--out", str(tmp_path / "plots"))

    output = capsys.readouterr().out
    assert (tmp_path / "plots" / "overview.png").exists()
    assert "Some Game" in output
    assert "2020-12-10" in output


def test_eda_without_database_exits(tmp_path):
    with pytest.raises(SystemExit):
        run("--db", str(tmp_path / "missing.db"), "eda")


def test_eda_with_empty_database_exits(tmp_path, game_stats):
    db = tmp_path / "steam.db"
    save_game_stats(db, game_stats)

    with pytest.raises(SystemExit):
        run("--db", str(db), "eda")
