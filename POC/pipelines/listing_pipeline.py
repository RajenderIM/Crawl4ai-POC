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
from utils.instruction_builder import GENERIC_LISTING_INSTRUCTION
from utils.storage import append_json_line


# ---------- helpers for cross-run deduplication ----------

def load_seen_links(path: str) -> set:
    if not os.path.exists(path):
        return set()
    with open(path, "r", encoding="utf-8") as f:
        return set(json.load(f))


def save_seen_links(path: str, links: set):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(sorted(links), f, indent=2)


# ---------- main listing pipeline ----------

async def run_listing_pipeline_stream(config: dict, output_path: str):
    page_cfg = next(p for p in config["pages"] if p["page_type"] == "listing")
    domain = config["site"]["domain"]

    # persistent dedupe index
    seen_links_path = f"data/{domain}/listing/seen_links.json"
    seen_links = load_seen_links(seen_links_path)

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

    newly_added = 0

    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        for seed_url in config["seed_urls"]:
            result = await crawler.arun(url=seed_url, config=crawl_cfg)
            if not result.success or not result.extracted_content:
                continue

            chunks = json.loads(result.extracted_content)

            for chunk in chunks:
                for link in chunk.get("opportunityLinks", []):
                    if not link or link in seen_links:
                        continue

                    append_json_line(output_path, {"url": link})
                    seen_links.add(link)
                    newly_added += 1

                    print(f"➕ stored listing link: {link}")

    # persist dedupe index at the end
    save_seen_links(seen_links_path, seen_links)

    print(f"✔ Listing done. New links added: {newly_added}")
