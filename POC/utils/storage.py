import json
import os


def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def save_json(path: str, data: dict | list):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
