import json
import os
import re

from sklearn.model_selection import train_test_split
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from reviewradar.processing import process_data
from reviewradar.prompt import LABELING_PROMPT
from reviewradar.schema import LABEL_COLUMNS

# PATH = "../data/steam.db"
#
# data = process_data(path=PATH)
#
# data[LABEL_COLUMNS] = 0
#
# data_sample, _ = train_test_split(data, train_size=200, stratify=data["app_id"], random_state=42)
#
# data_sample = data_sample.drop(columns=["app_id", "game", "genre", "voted_up", "created_at", "split"])

# if not os.path.exists("../data_labels/data_sample.json"):
#     data_sample.to_json("../data_labels/data_sample.json", orient="records", indent=2)

model_name = "Qwen/Qwen3-4B-Instruct-2507"

device = torch.device("cpu")

tokenizer = AutoTokenizer.from_pretrained(model_name)

model = AutoModelForCausalLM.from_pretrained(model_name, torch_dtype=torch.float32, low_cpu_mem_usage=True)

model.to(device)
model.eval()


def classify_review(review):
    messages = [
        {"role": "system", "content": LABELING_PROMPT},
        {"role": "user", "content": f"Review:\n{review}"}
    ]

    inputs = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, return_tensors="pt", return_dict=True).to(device)

    with torch.inference_mode():
        outputs = model.generate(**inputs, max_new_tokens=200, do_sample=False, pad_token_id=tokenizer.eos_token_id)

    generated_tokens = outputs[0][inputs["input_ids"].shape[-1]:]

    response = tokenizer.decode(generated_tokens, skip_special_tokens=True).strip()

    match = re.search(r"\{.*\}", response, re.DOTALL)

    if match is None:
        raise ValueError(f"No JSON found. Response: {response}")

    labels = json.loads(match.group())

    if set(labels.keys()) != set(LABEL_COLUMNS):
        raise ValueError("Missing or unexpected label keys")

    for col in LABEL_COLUMNS:
        value = labels[col]

        if type(value) is not int or value not in (0, 1):
            raise ValueError(f"Invalid value for {col}: {value}")

    return labels


test_review = ("The gameplay is amazing, but the servers are awful.")

result = classify_review(test_review)

print(json.dumps(result, indent=4))
