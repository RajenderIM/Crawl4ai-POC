import asyncio
import datetime
import json
import os
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed

from crawl4ai import AsyncWebCrawler, LLMExtractionStrategy, CacheMode
from crawl4ai.async_configs import BrowserConfig, CrawlerRunConfig, LLMConfig
from pydantic import BaseModel


# -----------------------------
# Schema
# -----------------------------

class Opportunity(BaseModel):
    unique_number: str
    title: str
    description: str
    url: str
    agency: str
    openDate: str
    closeDate: str
    dueDate: str


# -----------------------------
# Helpers
# -----------------------------

def get_domain(url: str) -> str:
    parsed = urlparse(url)
    return parsed.netloc.replace("www.", "")


def read_urls_from_links(domain: str) -> list:
    """
    Read all opportunityLinks from links/<domain>/*.json
    """
    base_dir = os.path.join("links", domain)
    urls = []

    for file in os.listdir(base_dir):
        if not file.endswith(".json"):
            continue

        file_path = os.path.join(base_dir, file)
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            urls.extend(data.get("opportunityLinks", []))

    return list(set(urls))


# -----------------------------
# Crawl single URL (NO FILE WRITE)
# -----------------------------

async def crawl_single_url(url, llm_strategy, crawl_config, browser_config):
    try:
        async with AsyncWebCrawler(config=browser_config) as crawler:
            result = await crawler.arun(url=url, config=crawl_config)

            if not result.success or not result.extracted_content:
                return None

            extracted = json.loads(result.extracted_content)

            return {
                "source_url": url,
                "crawled_at": datetime.datetime.utcnow().isoformat(),
                "data": extracted
            }

    except Exception:
        return None


# -----------------------------
# Parallel Crawl (Aggregate)
# -----------------------------

def crawl_urls_parallel(urls, llm_strategy, crawl_config, browser_config, max_workers=3):
    aggregated_results = []

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [
            executor.submit(
                asyncio.run,
                crawl_single_url(url, llm_strategy, crawl_config, browser_config)
            )
            for url in urls[:5]
        ]

        for future in as_completed(futures):
            result = future.result()
            if result:
                aggregated_results.append(result)

    return aggregated_results


# -----------------------------
# Main
# -----------------------------

async def main():

    DOMAIN = "merx.com"
    # DOMAIN = "canadabuys.canada.ca"

    # 1️⃣ Read URLs dynamically
    urls = read_urls_from_links(DOMAIN)
    print(f"Loaded {len(urls)} URLs from links/{DOMAIN}")

    llm_strategy = LLMExtractionStrategy(
        llm_config=LLMConfig(
            provider="openai/gpt-4o-mini",
            api_token=os.getenv("OPENAI_API_KEY")
        ),
        schema=Opportunity.model_json_schema(),
        input_format="html",
        apply_chunking=False,
        extra_args={"temperature": 0.1},
        verbose=True
    )

    crawl_config = CrawlerRunConfig(
        extraction_strategy=llm_strategy,
        cache_mode=CacheMode.BYPASS
    )

    browser_config = BrowserConfig()

    # 2️⃣ Crawl & aggregate
    results = crawl_urls_parallel(
        urls,
        llm_strategy,
        crawl_config,
        browser_config,
        max_workers=3
    )

    # 3️⃣ Save single aggregated file
    output_dir = os.path.join("data", DOMAIN)
    os.makedirs(output_dir, exist_ok=True)

    output_path = os.path.join(output_dir, "merx.json")

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    print(f"Saved {len(results)} records to {output_path}")


if __name__ == "__main__":
    asyncio.run(main())
