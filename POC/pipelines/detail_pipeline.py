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

from models import Opportunity
from utils.instruction_builder import GENERIC_DETAIL_INSTRUCTION


async def run_detail_pipeline(config: dict, urls: list) -> list:
    """
    Crawl opportunity detail pages and extract structured data.
    """

    page_cfg = next(p for p in config["pages"] if p["page_type"] == "detail")


    llm_strategy = LLMExtractionStrategy(
        llm_config=LLMConfig(
            provider=page_cfg["extraction"]["llm"]["provider"],
            api_token=os.getenv("OPENAI_API_KEY")
        ),
        schema=Opportunity.model_json_schema(),
        instruction=GENERIC_DETAIL_INSTRUCTION,
        input_format="html",
        apply_chunking=False,
        extra_args=page_cfg["extraction"]["llm"]["extra_args"],
        verbose=True
    )

    crawl_cfg = CrawlerRunConfig(
        extraction_strategy=llm_strategy,
        cache_mode=CacheMode.BYPASS,
        c4a_script=page_cfg["c4ascript"]["script"]
        if page_cfg["c4ascript"]["enabled"]
        else None
    )

    browser_cfg = BrowserConfig(**config.get("browser", {}))

    results = []
    end = 10
    if end>10:
        end=page_cfg["max_link"]


    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        for url in urls[:end]:
            result = await crawler.arun(url=url, config=crawl_cfg)
            if result.success:
                results.append(json.loads(result.extracted_content))

    return results
