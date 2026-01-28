"""
Persistent storage layer for crawl results and extracted items
"""

import os
import json
import csv
import datetime
from pathlib import Path
from typing import List

from app.core.models import CrawlResult, ExtractedItem, CrawlSession


class DataStore:
    """
    Storage manager for crawler output

    Supports:
    - Crawl result storage
    - Item storage
    - CSV export
    - JSONL export
    - Session summaries
    """

    def __init__(self, output_dir: str = "data", output_format: str = "json"):
        self.output_dir = output_dir
        self.output_format = output_format

        self.results_dir = os.path.join(output_dir, "results")
        self.items_dir = os.path.join(output_dir, "items")
        self.sessions_dir = os.path.join(output_dir, "sessions")

        self._init_directories()

    # ----------------------------------
    # INITIALIZATION
    # ----------------------------------

    def _init_directories(self):
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        Path(self.results_dir).mkdir(parents=True, exist_ok=True)
        Path(self.items_dir).mkdir(parents=True, exist_ok=True)
        Path(self.sessions_dir).mkdir(parents=True, exist_ok=True)

    def _timestamp(self) -> str:
        return datetime.datetime.utcnow().strftime("%Y-%m-%d_%H-%M-%S")

    # ----------------------------------
    # CRAWL RESULTS
    # ----------------------------------

    def save_crawl_results(self, results: List[CrawlResult], website: str) -> str:
        filename = f"{website}_results_{self._timestamp()}.json"
        filepath = os.path.join(self.results_dir, filename)

        payload = {
            "website": website,
            "timestamp": self._timestamp(),
            "total": len(results),
            "successful": sum(1 for r in results if r.success),
            "failed": sum(1 for r in results if not r.success),
            "results": [r.model_dump() for r in results]
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

        print(f"✓ Results saved → {filepath}")
        return filepath

    # ----------------------------------
    # EXTRACTED ITEMS
    # ----------------------------------

    def save_items(self, items: List[ExtractedItem], website: str) -> str:
        timestamp = self._timestamp()
        batch_dir = os.path.join(self.items_dir, f"{website}_{timestamp}")
        Path(batch_dir).mkdir(parents=True, exist_ok=True)

        for i, item in enumerate(items):
            filename = f"item_{i:05d}.json"
            filepath = os.path.join(batch_dir, filename)

            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(item.model_dump(), f, indent=2, ensure_ascii=False)

        index_file = os.path.join(batch_dir, "_index.json")
        index = {
            "website": website,
            "timestamp": timestamp,
            "total_items": len(items),
            "files": [f"item_{i:05d}.json" for i in range(len(items))]
        }

        with open(index_file, "w", encoding="utf-8") as f:
            json.dump(index, f, indent=2)

        print(f"✓ Items saved → {batch_dir}")
        return batch_dir

    # ----------------------------------
    # CSV EXPORT
    # ----------------------------------

    def export_items_csv(self, items: List[ExtractedItem], website: str) -> str:
        filename = f"{website}_items_{self._timestamp()}.csv"
        filepath = os.path.join(self.output_dir, filename)

        if not items:
            return ""

        rows = []
        for item in items:
            row = {
                "website": item.website,
                "page_type": item.page_type.value,
                "source_url": item.source_url,
                "extracted_at": item.extracted_at
            }
            row.update(item.data)
            rows.append(row)

        fieldnames = set()
        for row in rows:
            fieldnames.update(row.keys())

        fieldnames = sorted(fieldnames)

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

        print(f"✓ CSV exported → {filepath}")
        return filepath

    # ----------------------------------
    # JSONL EXPORT
    # ----------------------------------

    def export_items_jsonl(self, items: List[ExtractedItem], website: str) -> str:
        filename = f"{website}_items_{self._timestamp()}.jsonl"
        filepath = os.path.join(self.output_dir, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            for item in items:
                f.write(json.dumps(item.model_dump()) + "\n")

        print(f"✓ JSONL exported → {filepath}")
        return filepath

    # ----------------------------------
    # SESSION SUMMARY
    # ----------------------------------

    def save_session(self, session: CrawlSession) -> str:
        filename = f"{session.website}_session_{self._timestamp()}.json"
        filepath = os.path.join(self.sessions_dir, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(session.model_dump(), f, indent=2, ensure_ascii=False)

        print(f"✓ Session saved → {filepath}")
        return filepath
