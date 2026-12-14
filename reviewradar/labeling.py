import json
import re
from pathlib import Path

import pandas as pd
import torch
from sklearn.model_selection import train_test_split
from transformers import AutoModelForCausalLM, AutoTokenizer

from reviewradar.processing import process_data
from reviewradar.prompt import LABELING_PROMPT
from reviewradar.schema import LABEL_COLUMNS

PATH_DATA = Path("../data/steam.db")
PATH_SAMPLE_MANUAL = Path("../data_labels/data_sample_manual.json")
PATH_SAMPLE_LLM = Path("../data_labels/data_sample_llm.json")

MODEL_NAME = "Qwen/Qwen3-4B-Instruct-2507"

BATCH_SIZE = 2
REVIEWS_PER_RUN = 4


def prepare_sample(data):
    if PATH_SAMPLE_MANUAL.exists():
        return pd.read_json(PATH_SAMPLE_MANUAL, orient="records")

    data_sample, _ = train_test_split(data, train_size=200, stratify=data["app_id"], random_state=42)

    data_sample = data_sample.drop(columns=["app_id", "game", "genre", "voted_up", "created_at", "split"]).copy()

    data_sample[LABEL_COLUMNS] = 0

    data_sample.to_json(PATH_SAMPLE_MANUAL, orient="records", indent=2)

    return data_sample


def load_model():
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

    model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, torch_dtype=torch.float16)

    model.to("cuda")
    model.eval()

    return model, tokenizer


def classify_review(review, model, tokenizer):
    messages = [
        {"role": "system", "content": LABELING_PROMPT},
        {"role": "user", "content": f"Review:\n{review}"}
    ]

    inputs = tokenizer.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=True,
        return_tensors="pt",
        return_dict=True
    ).to(model.device)

    with torch.inference_mode():
        outputs = model.generate(**inputs, max_new_tokens=200, do_sample=False, pad_token_id=tokenizer.eos_token_id)

    generated_tokens = outputs[0][inputs["input_ids"].shape[-1]:]

    response = tokenizer.decode(generated_tokens, skip_special_tokens=True).strip()

    match = re.search(r"\{.*\}", response, re.DOTALL)

    return json.loads(match.group())


def label_reviews(data, output_path, reviews_per_run=None):
    data = data.copy().reset_index(drop=True)
    data[LABEL_COLUMNS] = 0

    if output_path.exists():
        data_llm = pd.read_json(output_path, orient="records")
    else:
        data_llm = data.iloc[:0].copy()

    start = len(data_llm)
    stop = len(data)

    if reviews_per_run is not None:
        stop = min(start + reviews_per_run, stop)

    if start >= stop:
        return data_llm

    model, tokenizer = load_model()

    for batch_start in range(start, stop, BATCH_SIZE):
        batch_end = min(batch_start + BATCH_SIZE, stop)

        batch = data.iloc[batch_start:batch_end].copy()

        for index, row in batch.iterrows():
            print(f"Classifying review {index + 1}/{len(data)}")

            labels = classify_review(row["text"], model, tokenizer)

            for col in LABEL_COLUMNS:
                batch.at[index, col] = labels[col]

        data_llm = pd.concat([data_llm, batch], ignore_index=True)

        data_llm.to_json(output_path, orient="records", indent=2)

    return data_llm


def label_sample(data):
    data_sample = prepare_sample(data)

    return label_reviews(data_sample, PATH_SAMPLE_LLM, reviews_per_run=REVIEWS_PER_RUN)


def label_dataset(data):
    return label_reviews(data, None, reviews_per_run=REVIEWS_PER_RUN)


data = process_data(path=PATH_DATA)

label_sample(data)
# label_dataset(data)
