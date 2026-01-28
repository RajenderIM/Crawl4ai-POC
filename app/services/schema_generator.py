"""
Schema Generator
Analyzes sample page and auto-generates crawler configuration using LLM
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional
from urllib.parse import urlparse

from crawl4ai import AsyncWebCrawler
from crawl4ai.async_configs import BrowserConfig, CrawlerRunConfig


class SchemaGenerator:
    """
    Auto-generates crawler configuration from a sample page
    """

    def __init__(self, api_key: str, default_schema_path: str):
        self.api_key = api_key
        self.default_schema_path = default_schema_path
        self.default_schema = self._load_default_schema()

    # ----------------------------------
    # LOAD DEFAULT SCHEMA
    # ----------------------------------

    def _load_default_schema(self) -> Dict[str, Any]:
        with open(self.default_schema_path, "r", encoding="utf-8") as f:
            return json.load(f)

    # ----------------------------------
    # FETCH SAMPLE PAGE
    # ----------------------------------

    async def fetch_page(self, url: str) -> Dict[str, Any]:
        print("\nFetching sample page...")
        browser = BrowserConfig(headless=False, verbose=True)
        crawler_cfg = CrawlerRunConfig()

        async with AsyncWebCrawler(config=browser) as crawler:
            result = await crawler.arun(url=url, config=crawler_cfg)

        if not result.success:
            raise Exception(f"Failed to fetch page: {result.error_message}")

        return {
            "url": url,
            "html": result.html,
            "markdown": getattr(result, "markdown", None)
        }

    # ----------------------------------
    # ANALYZE PAGE VIA LLM
    # ----------------------------------

    async def analyze_page(self, page_data: Dict[str, Any]) -> Dict[str, Any]:
        import openai

        openai.api_key = self.api_key

        fields = self.default_schema.get("fields", [])

        prompt = f"""
You are a web scraping expert.

Analyze the following HTML page and identify how to extract the following fields:

{json.dumps(fields, indent=2)}

HTML SAMPLE (truncated):
{page_data["html"][:12000]}

Return JSON with:
- page_title
- detected_fields with:
    - name
    - found
    - selector
    - extraction_method
    - sample_value
"""

        response = openai.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a web scraping expert."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,
            response_format={"type": "json_object"}
        )

        return json.loads(response.choices[0].message.content)

    # ----------------------------------
    # GENERATE CONFIG
    # ----------------------------------

    def build_config(self, domain: str, analysis: Dict[str, Any], sample_url: str) -> Dict[str, Any]:
        parsed = urlparse(sample_url)
        domain_key = parsed.netloc.replace(".", "_")

        detail_schema = {}
        for field in self.default_schema["fields"]:
            detail_schema[field["name"]] = f'{field["type"]} - {field["description"]}'

        config = {
            "name": f"{domain_key}_crawler",
            "domain": parsed.netloc,
            "description": f"Auto-generated crawler for {domain}",
            "seed_urls": [f"https://{parsed.netloc}/"],
            "pages": [
                {
                    "page_type": "directory",
                    "url_pattern": f"https://{parsed.netloc}/",
                    "extraction": {
                        "method": "llm",
                        "instruction": "Extract listing items and their detail page URLs",
                        "schema": {
                            "title": "string - title",
                            "link": "string - detail page url"
                        }
                    }
                },
                {
                    "page_type": "detail",
                    "url_pattern": f"https://{parsed.netloc}/",
                    "extraction": {
                        "method": "llm",
                        "instruction": "Extract all details from the page",
                        "schema": detail_schema
                    }
                }
            ],
            "link_extraction": {
                "selector": "a",
                "attribute": "href",
                "max_links": 20
            },
            "rate_limit_seconds": 2,
            "max_workers": 3,
            "output_directory": f"data/{domain_key}",
            "output_format": "both"
        }

        return config

    # ----------------------------------
    # MAIN ENTRYPOINT
    # ----------------------------------

    async def generate_schema(self, domain: str, sample_url: str, output_path: Optional[str] = None) -> str:
        page = await self.fetch_page(sample_url)
        analysis = await self.analyze_page(page)
        config = self.build_config(domain, analysis, sample_url)

        if not output_path:
            output_path = f"{domain.replace('.', '_')}_config.json"

        Path(output_path).parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)

        print(f"\n✓ Config generated → {output_path}")
        return output_path
