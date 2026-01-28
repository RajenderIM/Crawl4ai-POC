import os
import json
import sys
import asyncio
from typing import List
from pydantic import BaseModel, Field
from urllib.parse import urlparse

from crawl4ai import (
    AsyncWebCrawler,
    BrowserConfig,
    CrawlerRunConfig,
    CacheMode,
    LLMConfig
)
from crawl4ai.extraction_strategy import LLMExtractionStrategy


# -----------------------------
# JSON Schema
# -----------------------------

class OpportunityLinks(BaseModel):
    opportunityLinks: List[str] = Field(description="List of solicitation opportunity URLs")
    nextPageLink: str = Field(description="Next page pagination URL")


# -----------------------------
# Merge helper
# -----------------------------

def merge_chunked_results(chunked_json):
    merged_links = set()
    next_page = ""

    for chunk in chunked_json:
        for link in chunk.get("opportunityLinks", []):
            merged_links.add(link)

        if not next_page and chunk.get("nextPageLink"):
            next_page = chunk["nextPageLink"]

    return {
        "opportunityLinks": sorted(list(merged_links)),
        "nextPageLink": next_page
    }


# -----------------------------
# Helpers for saving
# -----------------------------

def sanitize_folder_name(url: str) -> str:
    parsed = urlparse(url)
    return parsed.netloc.replace("www.", "")


def sanitize_filename(url: str) -> str:
    name = url.replace("https://", "").replace("http://", "")
    name = name.replace("/", "_").replace("?", "_").replace("&", "_")
    return name + ".json"


# -----------------------------
# Main crawler
# -----------------------------

async def main():

    # url = "https://canadabuys.canada.ca/en/tender-opportunities"
    url = "https://www.merx.com/public/solicitations/open"
    # url = "https://sam.gov/search/?page=1&pageSize=25&sort=-modifiedDate&sfm%5BsimpleSearch%5D%5BkeywordRadio%5D=ANY&sfm%5Bstatus%5D%5Bis_active%5D=true"

    llm_strategy = LLMExtractionStrategy(
        llm_config=LLMConfig(
            provider="openai/gpt-4o-mini",
            api_token=os.getenv("OPENAI_API_KEY")
        ),
        schema=OpportunityLinks.model_json_schema(),
        extraction_type="schema",
        instruction="""
        Extract ONLY:
        1. Solicitation opportunity links (individual bid/tender pages)
        2. The Next page pagination link

        Rules:
        - Ignore login, filters, navigation, footer, social links
        - Only return valid HTTPS URLs
        - Page contains about 25 opportunity links

        Return valid JSON strictly matching the schema.
        """,
        chunk_token_threshold=1800,
        apply_chunking=True,
        input_format="html",
        extra_args={
            "temperature": 0,
            "max_tokens": 1500
        }
    )

    crawl_config = CrawlerRunConfig(
        extraction_strategy=llm_strategy,
        cache_mode=CacheMode.BYPASS
    )

    browser_config = BrowserConfig(headless=True)

    async with AsyncWebCrawler(config=browser_config) as crawler:

        result = await crawler.arun(url=url, config=crawl_config)

        print("\n====== RAW LLM RESPONSE ======\n")
        print("\n====== END RAW RESPONSE ======\n")

        if not result.success or not result.extracted_content:
            print("❌ Crawl failed:", result.error_message)
            return

        chunked_data = json.loads(result.extracted_content)
        final_data = merge_chunked_results(chunked_data)

        print("\n====== FINAL MERGED JSON ======\n")
        print(json.dumps(final_data, indent=2))

        # -----------------------------
        # SAVE LOGIC
        # -----------------------------

        base_output_dir = "links"
        site_folder = sanitize_folder_name(url)
        site_output_dir = os.path.join(base_output_dir, site_folder)
        os.makedirs(site_output_dir, exist_ok=True)

        filename = sanitize_filename(url)
        filepath = os.path.join(site_output_dir, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(final_data, f, indent=2)

        print(f"\n✅ Final structured JSON saved to {filepath}")

        llm_strategy.show_usage()


if __name__ == "__main__":
    asyncio.run(main())
