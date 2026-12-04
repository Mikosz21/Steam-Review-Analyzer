from pathlib import Path

import pandas as pd
import streamlit as st

from reviewradar.data import GAME_COLUMNS, load_game_stats, read_dataset
from reviewradar.pipeline import analyze
from reviewradar.schema import ASPECT_NAMES, ASPECTS

DEFAULT_DATA = "data/sample_dataset.parquet"
FREQUENCIES = {"tydzień": "W", "miesiąc": "M", "kwartał": "Q"}
MIN_MENTIONS = 5

st.set_page_config(page_title="Steam Review Analyzer", layout="wide")


@st.cache_data
def load(path: str, modified: float):
    return read_dataset(path)


@st.cache_data
def load_stats(path: str, modified: float):
    return load_game_stats(path) if path.endswith(".db") else pd.DataFrame(columns=GAME_COLUMNS)


@st.cache_data
def run(path: str, modified: float, game: str, n_clusters: int, freq: str):
    return analyze(load(path, modified), game, n_clusters=n_clusters, trend_freq=freq)


def fmt(value, spec: str = "") -> str:
    return format(value, spec) if pd.notna(value) else "brak"


st.title("Steam Review Analyzer")

path = st.sidebar.text_input("Plik z danymi (.parquet lub .db)", DEFAULT_DATA)
if not Path(path).exists():
    st.error(
        f"Nie ma pliku {path}. Pobierz dane komendą `reviewradar fetch` "
        "albo wygeneruj próbkę komendą `reviewradar sample`."
    )
    st.stop()

modified = Path(path).stat().st_mtime
try:
    df = load(path, modified)
except ValueError as error:
    st.error(str(error))
    st.stop()

game = st.sidebar.selectbox("Gra", sorted(df["game"].unique()))
n_clusters = st.sidebar.slider("Liczba tematów", 2, 10, 5)
freq_name = st.sidebar.radio("Okno trendu", list(FREQUENCIES), index=1)

result = run(path, modified, game, n_clusters, FREQUENCIES[freq_name])

criticized = result.aspects.sort_values("negative", ascending=False).iloc[0]
col_reviews, col_positive, col_criticized = st.columns(3)
col_reviews.metric("Recenzje", len(result.reviews))
col_positive.metric("Pozytywne", f"{result.reviews['voted_up'].mean():.0%}")
col_criticized.metric(
    "Najczęściej krytykowany aspekt",
    criticized["name"] if criticized["negative"] else "brak",
)

stats = load_stats(path, modified)
stats = stats[stats["name"] == game]
if not stats.empty:
    info = stats.iloc[0]
    price = "darmowa" if info["is_free"] else fmt(info["price_usd"], ".2f") + " USD"
    col_release, col_price, col_players, col_metacritic = st.columns(4)
    col_release.metric("Premiera", fmt(info["release_date"]))
    col_price.metric("Cena", price)
    col_players.metric("Gracze teraz", fmt(info["current_players"], ",.0f"))
    col_metacritic.metric("Metacritic", fmt(info["metacritic"], ".0f"))

st.subheader("Aspekty")
counts = result.aspects.set_index("name")[["positive", "negative"]]
counts.columns = ["pozytywne", "negatywne"]
st.bar_chart(counts, color=["#2e9e5b", "#d64545"])

st.subheader("Trend opinii negatywnych")
aspect = st.selectbox("Aspekt", ASPECTS, format_func=ASPECT_NAMES.get)
trend = result.trends[aspect].set_index("date")
share = trend["negative_share"].where(trend["mentions"] >= MIN_MENTIONS)
if share.notna().any():
    st.line_chart(share)
    st.caption(
        "Udział opinii negatywnych wśród recenzji, które wspominają o aspekcie. "
        f"Okna z mniej niż {MIN_MENTIONS} wzmiankami są pominięte."
    )
else:
    st.info(f"Za mało wzmianek o tym aspekcie: żadne okno nie ma ich co najmniej {MIN_MENTIONS}.")

st.subheader("Tematy negatywnych recenzji")
for cluster_id, group in result.negatives.groupby("cluster_id"):
    name = result.cluster_names.get(cluster_id, str(cluster_id))
    with st.expander(f"{name} ({len(group)})"):
        for text in group["text"].head(3):
            st.caption(text)

st.subheader("Raport")
st.markdown(result.report)
st.download_button("Pobierz raport", result.report, file_name=f"raport_{game}.md")
