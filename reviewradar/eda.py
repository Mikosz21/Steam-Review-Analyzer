from pathlib import Path

import pandas as pd

SHORT_REVIEW_WORDS = 5
MAX_WORDS_SHOWN = 300


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    words = df["text"].str.split().str.len()
    grouped = df.assign(words=words, short=words < SHORT_REVIEW_WORDS).groupby("game")
    out = grouped.agg(
        reviews=("text", "size"),
        positive_share=("voted_up", "mean"),
        median_words=("words", "median"),
        short_share=("short", "mean"),
        first=("created_at", "min"),
        last=("created_at", "max"),
    )
    out["first"] = pd.to_datetime(out["first"], unit="s").dt.date
    out["last"] = pd.to_datetime(out["last"], unit="s").dt.date
    return out.sort_values("reviews", ascending=False)


def plot_overview(df: pd.DataFrame, path: str | Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    words = df["text"].str.split().str.len().clip(upper=MAX_WORDS_SHOWN)
    positive = df.groupby("game")["voted_up"].mean().sort_values()
    months = pd.to_datetime(df["created_at"], unit="s").dt.to_period("M")
    per_month = months.value_counts().sort_index()

    fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))
    axes[0].hist(words, bins=40)
    axes[0].set(title="Długość recenzji", xlabel="liczba słów (ucięte do 300)", ylabel="recenzje")
    axes[1].barh(positive.index, positive.to_numpy())
    axes[1].set(title="Udział pozytywnych recenzji", xlim=(0, 1))
    axes[2].plot(per_month.index.to_timestamp(), per_month.to_numpy())
    axes[2].set(title="Recenzje w czasie", ylabel="recenzje na miesiąc")
    axes[2].tick_params(axis="x", rotation=45)
    fig.tight_layout()

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
