"""
Queue-based crawler engine for scalable crawling
Streams extracted items directly to storage
"""

import asyncio
import os
import json
import datetime
from typing import Set, Optional
from pathlib import Path

from app.core.models import WebsiteConfig, PageType, CrawlSession, ExtractedItem
from app.core.engine import WebCrawlerEngine


class QueueBasedCrawler:
    """
    High-throughput queue-based crawler

    Architecture:
    Directory Pages → Link Queue → Detail Workers → Storage
    """

    def __init__(
            self,
            website_config: WebsiteConfig,
            api_key: Optional[str] = None,
            output_dir: str = "data"
    ):
        self.config = website_config
        self.api_key = api_key
        self.output_dir = output_dir

        self.engine = WebCrawlerEngine(website_config, api_key)

        self.visited_urls: Set[str] = set()
        self.detail_queue: asyncio.Queue = asyncio.Queue()

        self.total_crawled = 0
        self.total_items = 0

        Path(output_dir).mkdir(parents=True, exist_ok=True)

    # ----------------------------------
    # INTERNAL HELPERS
    # ----------------------------------

    def _mark_visited(self, url: str):
        self.visited_urls.add(url)

    def _is_visited(self, url: str) -> bool:
        return url in self.visited_urls

    async def _save_item(self, item: ExtractedItem):
        timestamp = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"item_{self.config.name}_{timestamp}.json"
        filepath = os.path.join(self.output_dir, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(item.model_dump(), f, indent=2, ensure_ascii=False)

        self.total_items += 1
        print(f"✓ Saved item → {filename}")

    # ----------------------------------
    # DIRECTORY CRAWLING
    # ----------------------------------

    async def crawl_directory(self, url: str):
        if self._is_visited(url):
            return

        self._mark_visited(url)

        print(f"\n📂 DIRECTORY → {url}")
        result = await self.engine._crawl_url(url, PageType.DIRECTORY)
        self.total_crawled += 1

        if result.success:
            for link in result.extracted_links:
                if not self._is_visited(link):
                    await self.detail_queue.put(link)

    # ----------------------------------
    # DETAIL WORKER
    # ----------------------------------

    async def crawl_detail(self, url: str):
        if self._is_visited(url):
            return

        self._mark_visited(url)

        print(f"📄 DETAIL → {url}")
        result = await self.engine._crawl_url(url, PageType.DETAIL)
        self.total_crawled += 1

        if result.success:
            for item in result.items:
                await self._save_item(item)

    # ----------------------------------
    # WORKER LOOP
    # ----------------------------------

    async def _worker(self, semaphore: asyncio.Semaphore):
        async with semaphore:
            while not self.detail_queue.empty():
                try:
                    url = await self.detail_queue.get()
                    await self.crawl_detail(url)
                    self.detail_queue.task_done()

                    await asyncio.sleep(self.config.rate_limit_seconds)
                except Exception:
                    pass

    # ----------------------------------
    # EXECUTION
    # ----------------------------------

    async def execute(self) -> CrawlSession:
        start = datetime.datetime.utcnow()

        print("\n" + "=" * 80)
        print(f"QUEUE CRAWLER STARTED → {self.config.name}")
        print("=" * 80)

        # Step 1 — Crawl directories
        for seed in self.config.seed_urls:
            await self.crawl_directory(seed)
            await asyncio.sleep(self.config.rate_limit_seconds)

        print(f"\n✓ Detail queue populated: {self.detail_queue.qsize()} URLs")

        # Step 2 — Process detail queue
        semaphore = asyncio.Semaphore(self.config.max_workers)
        workers = [
            asyncio.create_task(self._worker(semaphore))
            for _ in range(self.config.max_workers)
        ]

        await asyncio.gather(*workers)

        end = datetime.datetime.utcnow()

        session = CrawlSession(
            website=self.config.name,
            started_at=start.isoformat(),
            ended_at=end.isoformat(),
            total_urls_crawled=self.total_crawled,
            successful_crawls=self.total_crawled,
            failed_crawls=0,
            total_items_extracted=self.total_items,
            results=[]
        )

        print("\n" + "=" * 80)
        print("QUEUE CRAWL COMPLETED")
        print("=" * 80)
        print(f"URLs crawled: {self.total_crawled}")
        print(f"Items extracted: {self.total_items}")

        return session
