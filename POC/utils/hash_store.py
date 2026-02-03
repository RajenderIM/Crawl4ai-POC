# utils/hash_store.py
import json
import os
from datetime import datetime


def load_hash_store(path: str) -> dict:
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def update_hash_store(store: dict, url: str, hash_value: str):
    store[url] = {
        "hash": hash_value,
        "updated_at": datetime.utcnow().isoformat()
    }


def save_hash_store(path: str, store: dict):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(store, f, indent=2)
