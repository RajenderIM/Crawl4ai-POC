"""
Batch crawler service for running multiple website crawlers
"""

import asyncio
import os
import json
from pathlib import Path
from datetime import datetime
from typing import List, Optional

from app.core.models import CrawlSession
from .orchestrator import run_crawler_from_config


class BatchCrawler:
    """
    Run multiple crawlers in batch
    """

    def __init__(
            self,
            config_dir: str = "configs",
            api_key: Optional[str] = None,
            output_dir: str = "data",
            max_concurrent: int = 2
    ):
        self.config_dir = config_dir
        self.api_key = api_key
        self.output_dir = output_dir
        self.max_concurrent = max_concurrent

        self.sessions: List[CrawlSession] = []

    # ----------------------------------
    # CONFIG DISCOVERY
    # ----------------------------------

    def find_configs(self, pattern: str = "*.json") -> List[str]:
        configs = []
        if os.path.isdir(self.config_dir):
            for file in os.listdir(self.config_dir):
                if file.endswith(".json"):
                    configs.append(os.path.join(self.config_dir, file))
        return sorted(configs)

    # ----------------------------------
    # EXECUTION MODES
    # ----------------------------------

    async def run_sequential(self, configs: List[str]) -> List[CrawlSession]:
        for config in configs:
            session = await run_crawler_from_config(
                config,
                api_key=self.api_key,
                output_dir=self.output_dir
            )
            self.sessions.append(session)

        return self.sessions

    async def run_concurrent(self, configs: List[str]) -> List[CrawlSession]:
        semaphore = asyncio.Semaphore(self.max_concurrent)

        async def run_one(config):
            async with semaphore:
                return await run_crawler_from_config(
                    config,
                    api_key=self.api_key,
                    output_dir=self.output_dir
                )

        tasks = [run_one(cfg) for cfg in configs]
        results = await asyncio.gather(*tasks)

        self.sessions = results
        return results

    # ----------------------------------
    # BATCH EXECUTION
    # ----------------------------------

    async def run(self, sequential: bool = False) -> List[CrawlSession]:
        configs = self.find_configs()

        if not configs:
            print("No config files found.")
            return []

        print("\n" + "=" * 80)
        print("BATCH CRAWLER STARTED")
        print("=" * 80)
        print(f"Configs: {len(configs)}")
        print(f"Sequential: {sequential}")
        print(f"Max concurrent: {self.max_concurrent}")

        if sequential:
            sessions = await self.run_sequential(configs)
        else:
            sessions = await self.run_concurrent(configs)

        self._save_report(sessions)
        self._print_summary(sessions)

        return sessions

    # ----------------------------------
    # REPORTING
    # ----------------------------------

    def _save_report(self, sessions: List[CrawlSession]):
        timestamp = datetime.utcnow().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"batch_report_{timestamp}.json"
        filepath = os.path.join(self.output_dir, filename)

        Path(self.output_dir).mkdir(parents=True, exist_ok=True)

        payload = {
            "timestamp": timestamp,
            "total_websites": len(sessions),
            "total_urls": sum(s.total_urls_crawled for s in sessions),
            "total_items": sum(s.total_items_extracted for s in sessions),
            "sessions": [s.model_dump() for s in sessions]
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

        print(f"✓ Batch report saved → {filepath}")

    def _print_summary(self, sessions: List[CrawlSession]):
        print("\n" + "=" * 80)
        print("BATCH SUMMARY")
        print("=" * 80)

        for session in sessions:
            print(f"• {session.website}")
            print(f"  URLs: {session.total_urls_crawled}")
            print(f"  Items: {session.total_items_extracted}")

        print("=" * 80)


# ----------------------------------
# CONVENIENCE FUNCTION
# ----------------------------------

async def run_batch_crawl(
        config_dir: str = "configs",
        api_key: Optional[str] = None,
        output_dir: str = "data",
        sequential: bool = False,
        max_concurrent: int = 2
) -> List[CrawlSession]:
    crawler = BatchCrawler(
        config_dir=config_dir,
        api_key=api_key,
        output_dir=output_dir,
        max_concurrent=max_concurrent
    )
    return await crawler.run(sequential=sequential)
