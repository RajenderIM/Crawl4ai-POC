import os
import json
import asyncio
from typing import List
from datetime import datetime
from urllib.parse import urlparse

from pydantic import BaseModel, Field
from crawl4ai import (
    AsyncWebCrawler,
    BrowserConfig,
    CrawlerRunConfig,
    CacheMode
)
from crawl4ai.extraction_strategy import LLMExtractionStrategy
from crawl4ai.async_configs import LLMConfig


# -----------------------------
# Schemas
# -----------------------------

class OpportunityLinks(BaseModel):
    opportunityLinks: List[str]
    nextPageLink: str


class ExtractedDataOfBid(BaseModel):
    unique_number: str
    title: str
    description: str
    url: str
    agency: str
    openDate: str
    closeDate: str
    bidType: str
    ContactInfo: str


# -----------------------------
# SCRIPT (UNCHANGED)
# -----------------------------

script = """
WAIT `a[id="search"]` 10
CLICK `a[id="search"]` 

WAIT `input[id="formly_7_radio_keywordRadio_0_0"]` 10
CLICK `input[id="formly_7_radio_keywordRadio_0_0"]`

WAIT `.search-list-layout` 10
"""


# -----------------------------
# Helpers
# -----------------------------

def domain(url):
    return urlparse(url).netloc.replace("www.", "")


# -----------------------------
# Main
# -----------------------------

async def main():

    start_url = "https://sam.gov/search/?page=1&pageSize=25&sort=-modifiedDate&sfm%5BsimpleSearch%5D%5BkeywordRadio%5D=ANY&sfm%5Bstatus%5D%5Bis_active%5D=true"

    browser = BrowserConfig(
        headless=False,
        enable_stealth=True
    )

    async with AsyncWebCrawler(config=browser) as crawler:

        # -------- STEP 1: Extract links --------
        link_strategy = LLMExtractionStrategy(
            llm_config=LLMConfig(
                provider="openai/gpt-4o-mini",
                api_token=os.getenv("OPENAI_API_KEY")
            ),
            schema=OpportunityLinks.model_json_schema(),
            instruction="""
            Extract ONLY solicitation opportunity links.
            Ignore navigation, filters, pagination UI.
            Return valid HTTPS URLs only.
            """,
            input_format="html",
            apply_chunking=True,
            extra_args={"temperature": 0}
        )

        link_config = CrawlerRunConfig(
            c4a_script=script,
            extraction_strategy=link_strategy,
            cache_mode=CacheMode.BYPASS
        )

        link_result = await crawler.arun(start_url, link_config)

        if not link_result.extracted_content:
            print("❌ No links found")
            return

        links_data = json.loads(link_result.extracted_content)
        links = set()

        for chunk in links_data:
            links.update(chunk.get("opportunityLinks", []))

        print(f"✅ Found {len(links)} opportunity links")

        # -------- STEP 2: Extract bid details --------
        bid_strategy = LLMExtractionStrategy(
            llm_config=LLMConfig(
                provider="openai/gpt-4o-mini",
                api_token=os.getenv("OPENAI_API_KEY")
            ),
            schema=ExtractedDataOfBid.model_json_schema(),
            instruction="""
            Extract bid details from this page.
            Do not hallucinate.
            Return empty strings for missing fields.
            """,
            input_format="html",
            extra_args={"temperature": 0}
        )

        bid_config = CrawlerRunConfig(
            extraction_strategy=bid_strategy,
            cache_mode=CacheMode.BYPASS
        )

        results = []

        for url in list(links)[:10]:  # limit for safety
            res = await crawler.arun(url, bid_config)
            if res.extracted_content:
                results.append({
                    "url": url,
                    "data": json.loads(res.extracted_content)
                })

        # -------- SAVE --------
        out_dir = os.path.join("data", domain(start_url))
        os.makedirs(out_dir, exist_ok=True)

        path = os.path.join(out_dir, "sam_bids.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)

        print(f"✅ Saved {len(results)} bids to {path}")


if __name__ == "__main__":
    asyncio.run(main())
