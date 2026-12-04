from collections.abc import Callable
from dataclasses import dataclass

import pandas as pd

from reviewradar import stubs
from reviewradar.schema import ASPECT_NAMES, ASPECTS, LABEL_COLUMNS

EXAMPLES_PER_CLUSTER = 3


@dataclass
class Components:
    predict_aspects: Callable[[list[str]], pd.DataFrame]
    cluster_negative: Callable[[pd.DataFrame, int], pd.DataFrame]
    aspect_trend: Callable[[pd.DataFrame, str, str], pd.DataFrame]
    name_clusters: Callable[[pd.DataFrame], dict[int, str]]
    write_report: Callable[[dict], str]


@dataclass
class Analysis:
    reviews: pd.DataFrame
    aspects: pd.DataFrame
    trends: dict[str, pd.DataFrame]
    negatives: pd.DataFrame
    cluster_names: dict[int, str]
    report: str


def stub_components() -> Components:
    return Components(
        predict_aspects=stubs.predict_aspects,
        cluster_negative=stubs.cluster_negative,
        aspect_trend=stubs.aspect_trend,
        name_clusters=stubs.name_clusters,
        write_report=stubs.write_report,
    )


def add_labels(df: pd.DataFrame, predict) -> pd.DataFrame:
    if all(column in df.columns for column in LABEL_COLUMNS):
        return df
    probabilities = predict(df["text"].tolist())[LABEL_COLUMNS].to_numpy()
    labels = (probabilities >= 0.5).astype(int)
    return df.assign(**dict(zip(LABEL_COLUMNS, labels.T, strict=True)))


def summarize_aspects(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for aspect in ASPECTS:
        positive = int(df[f"{aspect}_pos"].sum())
        negative = int(df[f"{aspect}_neg"].sum())
        mentions = positive + negative
        rows.append(
            {
                "aspect": aspect,
                "name": ASPECT_NAMES[aspect],
                "positive": positive,
                "negative": negative,
                "negative_share": negative / mentions if mentions else float("nan"),
            }
        )
    return pd.DataFrame(rows)


def analyze(
    df: pd.DataFrame,
    game: str,
    components: Components | None = None,
    n_clusters: int = 5,
    trend_freq: str = "W",
) -> Analysis:
    components = components or stub_components()
    reviews = df[df["game"] == game]
    if reviews.empty:
        raise ValueError(f"no reviews for game: {game}")
    reviews = add_labels(reviews, components.predict_aspects)

    aspects = summarize_aspects(reviews)
    trends = {a: components.aspect_trend(reviews, a, trend_freq) for a in ASPECTS}

    negatives = reviews[reviews[[f"{a}_neg" for a in ASPECTS]].any(axis=1)]
    if negatives.empty:
        negatives = negatives.assign(cluster_id=pd.Series(dtype=int))
        names = {}
    else:
        negatives = components.cluster_negative(negatives, n_clusters)
        names = components.name_clusters(negatives)

    clusters = [
        {
            "name": names.get(cluster_id, str(cluster_id)),
            "size": len(group),
            "examples": group["text"].head(EXAMPLES_PER_CLUSTER).tolist(),
        }
        for cluster_id, group in negatives.groupby("cluster_id")
    ]
    summary = {
        "game": game,
        "reviews": len(reviews),
        "positive_share": float(reviews["voted_up"].mean()),
        "aspects": aspects.to_dict("records"),
        "clusters": clusters,
    }
    return Analysis(
        reviews=reviews,
        aspects=aspects,
        trends=trends,
        negatives=negatives,
        cluster_names=names,
        report=components.write_report(summary),
    )
