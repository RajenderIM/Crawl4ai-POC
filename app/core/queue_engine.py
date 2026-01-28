"""
High-performance queue-based crawler engine
"""

import asyncio
import os
import json
import datetime
from typing import Set, List, Optional
from pathlib import Path

from .engine import WebCrawlerEngine
from .models import WebsiteConfig, PageType, ExtractedItem, CrawlSession


class QueueBasedCrawler:
    """
    Queue-based crawler with streaming extraction and persistence.

    Optimized for:
    - Large sites
    - High concurrency
    - Continuous crawling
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

        self.crawled_count = 0
        self.items_extracted = 0

        Path(self.output_dir).mkdir(parents=True, exist_ok=True)

    # ----------------------------------
    # URL TRACKING
    # ----------------------------------

    def _is_visited(self, url: str) -> bool:
        return url in self.visited_urls

    def _mark_visited(self, url: str):
        self.visited_urls.add(url)

    # ----------------------------------
    # STREAMING PERSISTENCE
    # ----------------------------------

    async def _save_item(self, item: ExtractedItem):
        """Save extracted item immediately"""

        timestamp = datetime.datetime.utcnow().strftime("%Y%m%d_%H%M%S_%f")
        filename = f"{self.config.name}_{timestamp}.json"
        filepath = os.path.join(self.output_dir, filename)

        try:
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(item.model_dump(), f, indent=2, ensure_ascii=False)

            self.items_extracted += 1
            print(f"💾 Saved item → {filename}")

        except Exception as e:
            print(f"[QueueCrawler] Save error: {str(e)}")

    # ----------------------------------
    # DIRECTORY CRAWL
    # ----------------------------------

    async def crawl_directory_page(self, url: str) -> List[str]:
        """Crawl directory page and extract detail links"""

        if self._is_visited(url):
            return []

        self._mark_visited(url)

        print(f"\n📂 DIRECTORY → {url}")

        result = await self.engine.crawl_url(url, PageType.DIRECTORY)
        self.crawled_count += 1

        if result.success and result.extracted_links:
            print(f"✓ Found {len(result.extracted_links)} detail links")
            return result.extracted_links

        return []

    # ----------------------------------
    # DETAIL CRAWL
    # ----------------------------------

    async def crawl_detail_page(self, url: str):
        """Crawl detail page and extract item"""

        if self._is_visited(url):
            return

        self._mark_visited(url)

        print(f"📄 DETAIL → {url}")

        result = await self.engine.crawl_url(url, PageType.DETAIL)
        self.crawled_count += 1

        if result.success and result.items:
            for item in result.items:
                await self._save_item(item)

    # ----------------------------------
    # QUEUE PROCESSOR
    # ----------------------------------

    async def process_queue(self, max_concurrent: int):
        """Process detail queue with concurrency"""

        semaphore = asyncio.Semaphore(max_concurrent)

        async def worker():
            async with semaphore:
                try:
                    url = await asyncio.wait_for(self.detail_queue.get(), timeout=0.2)
                    await self.crawl_detail_page(url)
                    self.detail_queue.task_done()
                    await asyncio.sleep(self.config.rate_limit_seconds)
                except asyncio.TimeoutError:
                    pass

        while not self.detail_queue.empty():
            tasks = []
            for _ in range(min(max_concurrent, self.detail_queue.qsize())):
                tasks.append(worker())

            await asyncio.gather(*tasks)

    # ----------------------------------
    # EXECUTION PIPELINE
    # ----------------------------------

    async def execute(self) -> CrawlSession:
        """Execute full crawl pipeline"""

        start_time = datetime.datetime.utcnow()

        print(f"\n{'='*70}")
        print(f"QUEUE CRAWL STARTED: {self.config.name}")
        print(f"{'='*70}")

        # Step 1 — Crawl directory pages
        all_detail_urls = []

        for seed_url in self.config.seed_urls:
            detail_urls = await self.crawl_directory_page(seed_url)
            all_detail_urls.extend(detail_urls)
            await asyncio.sleep(self.config.rate_limit_seconds)

        # Deduplicate
        unique_urls = list(set(all_detail_urls))

        print(f"\nFound {len(unique_urls)} unique detail URLs")

        # Step 2 — Queue detail URLs
        for url in unique_urls:
            if not self._is_visited(url):
                await self.detail_queue.put(url)

        print(f"Queued {self.detail_queue.qsize()} URLs")

        # Step 3 — Process queue
        await self.process_queue(self.config.max_workers)

        end_time = datetime.datetime.utcnow()

        duration = (end_time - start_time).total_seconds()

        print(f"\n{'='*70}")
        print("QUEUE CRAWL COMPLETE")
        print(f"Total URLs crawled: {self.crawled_count}")
        print(f"Items extracted: {self.items_extracted}")
        print(f"Duration: {duration:.2f} seconds")
        print(f"{'='*70}\n")

        return CrawlSession(
            website=self.config.name,
            started_at=start_time.isoformat(),
            ended_at=end_time.isoformat(),
            total_urls_crawled=self.crawled_count,
            successful_crawls=self.crawled_count,
            failed_crawls=0,
            total_items_extracted=self.items_extracted,
            results=[]
        )
