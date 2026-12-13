from reviewradar.data import load_reviews

from langdetect import detect, DetectorFactory, LangDetectException

def detect_language(text):
    try:
        return detect(text)
    except LangDetectException:
        return None


DetectorFactory.seed = 0

PATH = "../data/steam.db"

df = load_reviews(PATH)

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
