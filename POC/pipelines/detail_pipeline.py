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
from utils.content_hash import select_content_for_hash, compute_hash
from utils.hash_store import load_hash_store, update_hash_store, save_hash_store
from utils.instruction_builder import GENERIC_DETAIL_INSTRUCTION
from utils.storage import read_ndjson, append_json_line


# ---------- content snapshot utility (markdown/text) ----------

def save_content_by_hash(base_dir: str, hash_value: str, content: str) -> str:
    """
    Save markdown/text content using hash as filename.
    Written only once (immutable snapshot).
    """
    content_dir = os.path.join(base_dir, "contents")
    os.makedirs(content_dir, exist_ok=True)

    file_path = os.path.join(content_dir, f"{hash_value}.md")

    if not os.path.exists(file_path):
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)

    return file_path


# ---------- main detail pipeline ----------

async def run_detail_pipeline_from_dir(
        config: dict,
        listing_path: str,
        output_path: str,
        max_links: int | None = None,   # 🔹 NEW
):
    """
    Crawl opportunity detail pages and extract structured data
    using streamed listing input and hash-based deduplication.
    """

    page_cfg = next(p for p in config["pages"] if p["page_type"] == "detail")
    domain = config["site"]["domain"]

    HASH_STORE_PATH = f"data/{domain}/hashes/content_hashes.json"
    HASH_BASE_DIR = f"data/{domain}/hashes"

    hash_store = load_hash_store(HASH_STORE_PATH)

    skipped = 0
    extracted_count = 0
    processed = 0   # 🔹 NEW counter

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
    )

    crawl_cfg = CrawlerRunConfig(
        extraction_strategy=llm_strategy,
        cache_mode=CacheMode.BYPASS,
        c4a_script=page_cfg["c4ascript"]["script"]
        if page_cfg["c4ascript"]["enabled"]
        else None,
    )

    fetch_cfg = CrawlerRunConfig(
        cache_mode=CacheMode.BYPASS,
        c4a_script=page_cfg["c4ascript"]["script"]
        if page_cfg["c4ascript"]["enabled"]
        else None,
    )

    browser_cfg = BrowserConfig(verbose=True, headless=False)

    async with AsyncWebCrawler(config=browser_cfg) as crawler:
        for record in read_ndjson(listing_path):

            # ---------- MAX LINK STOP ----------
            if max_links is not None and processed >= max_links:
                print(f"🛑 max_links={max_links} reached. Stopping execution.")
                break

            url = record.get("url")
            if not url:
                continue

            processed += 1   # 🔹 increment as soon as URL is taken

            # ---------- STEP 1: FETCH ----------
            fetch_result = await crawler.arun(url=url, config=fetch_cfg)
            if not fetch_result.success:
                continue

            content = select_content_for_hash(fetch_result)
            current_hash = compute_hash(content)
            previous = hash_store.get(url)

            # ---------- STEP 2: HASH CHECK ----------
            if previous and previous["hash"] == current_hash:
                print(f"🔁 Hash match, skipping: {url}")
                skipped += 1
                continue

            # ---------- STEP 3: CONTENT SNAPSHOT ----------
            if previous:
                print("🆕 CONTENT CHANGED")
                print(f"   URL      : {url}")
                print(f"   OLD FILE : {previous['hash']}.md")
                print(f"   NEW FILE : {current_hash}.md")
            else:
                print(f"✨ New content detected: {url}")

            save_content_by_hash(
                base_dir=HASH_BASE_DIR,
                hash_value=current_hash,
                content=content
            )

            # ---------- STEP 4: EXTRACTION ----------
            extract_result = await crawler.arun(url=url, config=crawl_cfg)
            if not extract_result.success or not extract_result.extracted_content:
                continue

            extracted = json.loads(extract_result.extracted_content)
            items = extracted if isinstance(extracted, list) else [extracted]

            for item in items:
                if not isinstance(item, dict):
                    continue
                item["url"] = url
                append_json_line(output_path, item)
                extracted_count += 1

            # ---------- STEP 5: HASH UPDATE ----------
            update_hash_store(hash_store, url, current_hash)
            save_hash_store(HASH_STORE_PATH, hash_store)

    print(f"✔ Processed URLs : {processed}")
    print(f"✔ Extracted     : {extracted_count}")
    print(f"⏭ Skipped (hash): {skipped}")
