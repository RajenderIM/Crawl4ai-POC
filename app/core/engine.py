"""
Core crawling engine built on top of Crawl4AI
"""

import asyncio
import time
import json
import datetime
from typing import List, Optional, Dict, Any, Set
from urllib.parse import urljoin, urlparse

from lxml import html as lxml_html
from crawl4ai import AsyncWebCrawler
from crawl4ai.async_configs import BrowserConfig, CrawlerRunConfig

from .models import (
    WebsiteConfig,
    PageConfig,
    PageType,
    CrawlResult,
    ExtractedItem,
    LinkExtraction
)
from .extractors import create_extraction_strategy, ExtractionStrategy


class WebCrawlerEngine:
    """
    Core crawler engine that executes crawl workflows
    """

    def __init__(self, website_config: WebsiteConfig, api_key: Optional[str] = None):
        self.config = website_config
        self.api_key = api_key

        self.visited_urls: Set[str] = set()
        self.extraction_strategies: Dict[str, ExtractionStrategy] = {}

        self._initialize_strategies()

    # ----------------------------------
    # INITIALIZATION
    # ----------------------------------

    def _initialize_strategies(self):
        """Initialize extraction strategies for all configured pages"""

        for page in self.config.pages:
            try:
                strategy = create_extraction_strategy(page.extraction, api_key=self.api_key)
                self.extraction_strategies[page.page_type.value] = strategy
            except Exception as e:
                print(f"[Engine] Failed to initialize strategy for {page.page_type}: {str(e)}")

    def _get_page_config(self, page_type: PageType) -> Optional[PageConfig]:
        for page in self.config.pages:
            if page.page_type == page_type:
                return page
        return None

    def _get_browser_config(self) -> BrowserConfig:
        return BrowserConfig(
            headless=self.config.headless,
            extra_args=self.config.browser_args or [],
            verbose=True
        )

    def _get_crawler_config(self, page_config: PageConfig) -> CrawlerRunConfig:
        args = {}

        strategy = self.extraction_strategies.get(page_config.page_type.value)
        if strategy and hasattr(strategy, "get_crawl4ai_strategy"):
            args["extraction_strategy"] = strategy.get_crawl4ai_strategy()

        return CrawlerRunConfig(**args)

    # ----------------------------------
    # LINK EXTRACTION
    # ----------------------------------

    async def _extract_links_from_html(
            self,
            html_content: str,
            base_url: str,
            link_config: LinkExtraction
    ) -> List[str]:

        try:
            tree = lxml_html.fromstring(html_content)
            links = []

            try:
                elements = tree.cssselect(link_config.selector)
            except Exception:
                elements = tree.xpath(link_config.selector)

            for elem in elements:
                href = elem.get(link_config.attribute)
                if href:
                    url = urljoin(base_url, href)
                    parsed = urlparse(url)
                    if parsed.scheme in ("http", "https"):
                        links.append(url)

            if link_config.max_links:
                links = links[:link_config.max_links]

            return links

        except Exception as e:
            print(f"[LinkExtractor] Error: {str(e)}")
            return []

    # ----------------------------------
    # SINGLE URL CRAWL
    # ----------------------------------

    async def crawl_url(self, url: str, page_type: PageType) -> CrawlResult:

        if url in self.visited_urls:
            return CrawlResult(
                success=False,
                url=url,
                page_type=page_type,
                error="Already visited",
                response_time_ms=0
            )

        self.visited_urls.add(url)
        start_time = time.time()

        try:
            print(f"[Crawl] {page_type.value.upper()} → {url}")

            page_config = self._get_page_config(page_type)
            if not page_config:
                raise ValueError(f"No config for page type: {page_type}")

            browser_config = self._get_browser_config()
            crawler_config = self._get_crawler_config(page_config)

            async with AsyncWebCrawler(config=browser_config) as crawler:
                result = await crawler.arun(url=url, config=crawler_config)

                if not result.success:
                    raise Exception(result.error_message or "Crawl failed")

                html_content = result.html or ""
                strategy = self.extraction_strategies.get(page_type.value)

                items: List[ExtractedItem] = []
                extracted_links: List[str] = []

                # ----------------------------
                # DIRECTORY PAGE
                # ----------------------------
                if page_type == PageType.DIRECTORY:
                    if result.links and isinstance(result.links, dict):
                        extracted_links = result.links.get("internal", [])

                    if not extracted_links and self.config.link_extraction:
                        extracted_links = await self._extract_links_from_html(
                            html_content, url, self.config.link_extraction
                        )

                # ----------------------------
                # DETAIL PAGE
                # ----------------------------
                elif page_type == PageType.DETAIL:
                    if strategy and hasattr(strategy, "get_crawl4ai_strategy"):
                        if result.extracted_content:
                            parsed = result.extracted_content
                            if isinstance(parsed, str):
                                try:
                                    parsed = json.loads(parsed)
                                except Exception:
                                    parsed = None

                            if isinstance(parsed, dict):
                                parsed = [parsed]

                            if isinstance(parsed, list):
                                for data in parsed:
                                    item = ExtractedItem(
                                        data=data,
                                        source_url=url,
                                        extracted_at=datetime.datetime.utcnow().isoformat(),
                                        website=self.config.name,
                                        page_type=page_type
                                    )
                                    items.append(item)

                    elif strategy:
                        extracted_data = await strategy.extract(html_content, url)
                        if extracted_data:
                            items.append(
                                ExtractedItem(
                                    data=extracted_data,
                                    source_url=url,
                                    extracted_at=datetime.datetime.utcnow().isoformat(),
                                    website=self.config.name,
                                    page_type=page_type
                                )
                            )

                response_time = (time.time() - start_time) * 1000

                return CrawlResult(
                    success=True,
                    url=url,
                    page_type=page_type,
                    items=items,
                    links_found=len(extracted_links),
                    extracted_links=extracted_links,
                    response_time_ms=response_time
                )

        except Exception as e:
            response_time = (time.time() - start_time) * 1000
            print(f"[Crawl] ERROR → {url} → {str(e)}")

            return CrawlResult(
                success=False,
                url=url,
                page_type=page_type,
                error=str(e),
                response_time_ms=response_time
            )

    # ----------------------------------
    # WORKFLOW EXECUTION
    # ----------------------------------

    async def crawl_directory_pages(self) -> List[CrawlResult]:
        results = []

        for seed_url in self.config.seed_urls:
            result = await self.crawl_url(seed_url, PageType.DIRECTORY)
            results.append(result)

            await asyncio.sleep(self.config.rate_limit_seconds)

        return results

    async def crawl_detail_pages(self, detail_urls: List[str]) -> List[CrawlResult]:

        semaphore = asyncio.Semaphore(self.config.max_workers)

        async def crawl_one(url: str):
            async with semaphore:
                result = await self.crawl_url(url, PageType.DETAIL)
                await asyncio.sleep(self.config.rate_limit_seconds)
                return result

        tasks = [crawl_one(url) for url in detail_urls]
        return await asyncio.gather(*tasks)

    async def execute(self) -> List[CrawlResult]:
        """
        Execute full crawl workflow:
        - Crawl directory pages
        - Extract detail URLs
        - Crawl detail pages
        """

        print(f"\n{'='*70}")
        print(f"STARTING CRAWL: {self.config.name}")
        print(f"{'='*70}\n")

        all_results: List[CrawlResult] = []

        # Step 1: Crawl directory pages
        directory_results = await self.crawl_directory_pages()
        all_results.extend(directory_results)

        # Step 2: Collect detail URLs
        detail_urls: List[str] = []
        for result in directory_results:
            if result.success and result.extracted_links:
                detail_urls.extend(result.extracted_links)

        detail_urls = list(set(detail_urls))

        print(f"\nFound {len(detail_urls)} unique detail URLs")

        # Step 3: Crawl detail pages
        if detail_urls:
            detail_results = await self.crawl_detail_pages(detail_urls)
            all_results.extend(detail_results)

        return all_results
