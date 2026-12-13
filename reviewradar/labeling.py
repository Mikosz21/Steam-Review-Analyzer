import os

from sklearn.model_selection import train_test_split

from reviewradar.processing import process_data
from reviewradar.schema import LABEL_COLUMNS

PATH = "../data/steam.db"

data = process_data(path=PATH)

data[LABEL_COLUMNS] = 0

data_sample, _ = train_test_split(data, train_size=200, stratify=data["app_id"], random_state=42)

data_sample = data_sample.drop(columns=["app_id", "game", "genre", "voted_up", "created_at", "split"])

if not os.path.exists("../data_labels/data_sample.json"):
    data_sample.to_json("../data_labels/data_sample.json", orient="records", indent=2)
