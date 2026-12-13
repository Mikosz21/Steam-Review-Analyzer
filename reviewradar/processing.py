from langdetect import detect, DetectorFactory, LangDetectException
import pandas as pd
from sklearn.model_selection import train_test_split

from reviewradar.data import load_reviews

DetectorFactory.seed = 0


def detect_language(text):
    try:
        return detect(text)
    except LangDetectException:
        return None


def clean_data(data: pd.DataFrame) -> pd.DataFrame:
    df = data.drop(columns=["votes_up", "playtime_at_review"])

    df = df.dropna(subset=["text"])

    df["text"] = df["text"].astype(str).str.strip()
    df = df[df["text"] != ""]

    df["text"] = df["text"].str.replace(r"\s+", " ", regex=True)

    df["text_len"] = df["text"].str.split().str.len()
    df = df[df["text_len"] >= 9]

    df["text_lower"] = df["text"].str.lower()
    df = df.drop_duplicates(subset=["text_lower"])

    df["text_language"] = df["text"].apply(detect_language)
    df = df[df["text_language"] == "en"]

    df["text_alphanumeric_ratio"] = df["text"].str.count(r"[a-zA-Z0-9]") / df["text"].str.len().clip(lower=1)
    df = df[df["text_alphanumeric_ratio"] >= 0.7]

    df = df.drop(columns=["text_len", "text_lower", "text_language", "text_alphanumeric_ratio"])

    df = df.reset_index(drop=True)

    return df


def split_data(data: pd.DataFrame) -> pd.DataFrame:
    data["split"] = "train"

    train_idx, temp_idx = train_test_split(data.index, test_size=2 / 6, stratify=data["app_id"], random_state=42)
    val_idx, test_idx = train_test_split(temp_idx, test_size=0.5, stratify=data.loc[temp_idx, "app_id"], random_state=42)

    data.loc[val_idx, "split"] = "val"
    data.loc[test_idx, "split"] = "test"

    return data


def process_data(path) -> pd.DataFrame:
    data = load_reviews(path=path)

    data = clean_data(data=data)

    data = split_data(data=data)

    return data
