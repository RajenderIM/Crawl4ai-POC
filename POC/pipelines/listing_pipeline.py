import os
import json
from crawl4ai import (
    AsyncWebCrawler,
    BrowserConfig,
    CrawlerRunConfig,
    CacheMode,
    LLMConfig
)
from crawl4ai.extraction_strategy import LLMExtractionStrategy

from models import OpportunityLinks
from utils.merge import merge_listing_chunks
from utils.instruction_builder import GENERIC_LISTING_INSTRUCTION


async def run_listing_pipeline(config: dict) -> dict:
    """
    Crawl listing/directory pages and extract opportunity links.
    """

    page_cfg = next(p for p in config["pages"] if p["page_type"] == "listing")

    llm_strategy = LLMExtractionStrategy(
        llm_config=LLMConfig(
            provider=page_cfg["extraction"]["llm"]["provider"],
            api_token=os.getenv("OPENAI_API_KEY")
        ),
        schema=OpportunityLinks.model_json_schema(),
        instruction=GENERIC_LISTING_INSTRUCTION,
        input_format="html",
        apply_chunking=page_cfg["extraction"]["llm"]["apply_chunking"],
        extra_args=page_cfg["extraction"]["llm"]["extra_args"]
    )

    crawl_cfg = CrawlerRunConfig(
        extraction_strategy=llm_strategy,
        cache_mode=CacheMode.BYPASS,
        c4a_script=page_cfg["c4ascript"]["script"]
        if page_cfg["c4ascript"]["enabled"]
        else None
    )

    browser_cfg = BrowserConfig(headless=True)

    all_chunks = []

    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        for url in config["seed_urls"]:
            result = await crawler.arun(url=url, config=crawl_cfg)
            if result.success:
                all_chunks.extend(json.loads(result.extracted_content))

    return merge_listing_chunks(all_chunks)
