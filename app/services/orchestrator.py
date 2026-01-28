"""
Application orchestrator for the crawl engine
Controls full crawl lifecycle
"""

import datetime
from typing import Optional, List

from app.core.models import WebsiteConfig, CrawlSession, ExtractedItem, load_website_config
from app.core.engine import WebCrawlerEngine
from app.storage.datastore import DataStore


class CrawlOrchestrator:
    """
    Main application orchestrator
    """

    def __init__(
            self,
            config_path: str,
            api_key: Optional[str] = None,
            output_dir: str = "data"
    ):
        self.config: WebsiteConfig = load_website_config(config_path)
        self.api_key = api_key
        self.output_dir = output_dir

        self.engine = WebCrawlerEngine(self.config, api_key=api_key)
        self.store = DataStore(output_dir=output_dir, output_format=self.config.output_format)

    # ----------------------------------
    # MAIN EXECUTION
    # ----------------------------------

    async def run(self) -> CrawlSession:
        session = CrawlSession(
            website=self.config.name,
            started_at=datetime.datetime.utcnow().isoformat()
        )

        try:
            print("\n" + "=" * 80)
            print(f"CRAWL STARTED → {self.config.name}")
            print("=" * 80)

            results = await self.engine.execute()

            session.total_urls_crawled = len(results)
            session.successful_crawls = sum(1 for r in results if r.success)
            session.failed_crawls = sum(1 for r in results if not r.success)
            session.results = results

            items: List[ExtractedItem] = []
            for result in results:
                items.extend(result.items)

            session.total_items_extracted = len(items)

            # Save everything
            self.store.save_crawl_results(results, self.config.name)

            if items:
                self.store.save_items(items, self.config.name)

                if self.config.output_format in ["csv", "both"]:
                    self.store.export_items_csv(items, self.config.name)

                if self.config.output_format in ["jsonl", "both"]:
                    self.store.export_items_jsonl(items, self.config.name)

            session.ended_at = datetime.datetime.utcnow().isoformat()
            self.store.save_session(session)

            print("\n" + "=" * 80)
            print("CRAWL COMPLETED SUCCESSFULLY")
            print("=" * 80)

        except Exception as e:
            print(f"\n❌ Crawl failed: {str(e)}")
            session.ended_at = datetime.datetime.utcnow().isoformat()
            self.store.save_session(session)
            raise

        return session


# ----------------------------------
# CONVENIENCE FUNCTION
# ----------------------------------

async def run_crawler_from_config(
        config_path: str,
        api_key: Optional[str] = None,
        output_dir: str = "data"
) -> CrawlSession:
    orchestrator = CrawlOrchestrator(config_path, api_key, output_dir)
    return await orchestrator.run()
