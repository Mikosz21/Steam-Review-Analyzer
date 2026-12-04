from pathlib import Path

from streamlit.testing.v1 import AppTest

from reviewradar.data import save_game_stats, save_reviews
from reviewradar.sample import write_sample

APP_FILE = Path(__file__).parent.parent / "app.py"


def start_app(path):
    app = AppTest.from_file(str(APP_FILE), default_timeout=30)
    app.run()
    app.sidebar.text_input[0].set_value(str(path)).run()
    return app


def test_shows_an_error_when_the_file_is_missing(tmp_path):
    app = start_app(tmp_path / "missing.parquet")

    assert not app.exception
    assert "Nie ma pliku" in app.error[0].value


def test_shows_the_analysis_for_the_first_game(tmp_path, games_file):
    path = tmp_path / "sample.parquet"
    write_sample(path, games_file, per_game=50)

    app = start_app(path)

    assert not app.exception
    assert not app.error
    assert len(app.sidebar.selectbox[0].options) == 6
    assert app.metric[0].value == "50"
    assert "Raport" in [h.value for h in app.subheader]


def test_changing_the_game_updates_the_numbers(tmp_path, games_file):
    path = tmp_path / "sample.parquet"
    write_sample(path, games_file, per_game=50)
    app = start_app(path)

    app.sidebar.selectbox[0].select("Warframe").run()

    assert not app.exception
    assert any("Warframe" in element.value for element in app.markdown)


def test_aspect_without_enough_mentions_shows_a_message_instead_of_a_chart(tmp_path, games_file):
    path = tmp_path / "sample.parquet"
    write_sample(path, games_file, per_game=10)

    app = start_app(path)

    assert not app.exception
    assert "Za mało wzmianek" in app.info[0].value


def test_database_shows_the_game_card(tmp_path, review, game_stats):
    db = tmp_path / "steam.db"
    save_reviews(db, [review])
    save_game_stats(db, game_stats)

    app = start_app(db)

    labels = [metric.label for metric in app.metric]
    assert not app.exception
    assert labels[3:] == ["Premiera", "Cena", "Gracze teraz", "Metacritic"]
    assert app.metric[3].value == "2020-12-10"
    assert app.metric[5].value == "1,234"
    assert app.metric[6].value == "brak"


def test_quarterly_trend_window(tmp_path, games_file):
    path = tmp_path / "sample.parquet"
    write_sample(path, games_file, per_game=50)
    app = start_app(path)

    app.sidebar.radio[0].set_value("kwartał").run()

    assert not app.exception
