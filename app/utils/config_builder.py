"""
Interactive configuration builder
"""

import json
from typing import Optional, Dict, Any, List
from pathlib import Path

from app.core.models import (
    WebsiteConfig, PageConfig, PageType, ExtractionConfig, ExtractionMethodType,
    save_website_config
)


class ConfigBuilder:
    """Interactive builder for creating website configurations"""

    def __init__(self):
        self.config_data: Dict[str, Any] = {}

    def _prompt(self, message: str, default: Optional[str] = None):
        prompt_text = message
        if default:
            prompt_text += f" [{default}]"
        prompt_text += ": "

        value = input(prompt_text).strip()
        return value if value else default

    def _prompt_list(self, message: str) -> List[str]:
        user_input = input(f"{message} (comma-separated): ").strip()
        return [x.strip() for x in user_input.split(",") if x.strip()]

    def build_basic_config(self) -> Dict[str, Any]:
        print("\n--- BASIC CONFIGURATION ---\n")

        name = self._prompt("Website name", "my_website")
        domain = self._prompt("Website domain", "example.com")
        description = self._prompt("Description", "")

        seed_urls = self._prompt_list("Seed URLs")
        if not seed_urls:
            print("At least one seed URL is required")
            return {}

        self.config_data = {
            "name": name,
            "domain": domain,
            "description": description,
            "seed_urls": seed_urls
        }

        return self.config_data

    def build_page_config(self) -> PageConfig:
        print("\n--- PAGE CONFIG ---\n")

        page_type_input = self._prompt("Page type (directory/detail)", "directory")
        page_type = PageType.DIRECTORY if page_type_input.lower() == "directory" else PageType.DETAIL

        url_pattern = self._prompt("URL pattern", "https://example.com/*")

        print("\nExtraction Method:")
        print("1. CSS Selector")
        print("2. XPath")
        print("3. Regex")

        method_choice = self._prompt("Choose method", "1")
        method_map = {
            "1": ExtractionMethodType.CSS_SELECTOR,
            "2": ExtractionMethodType.XPATH,
            "3": ExtractionMethodType.REGEX
        }
        method = method_map.get(method_choice, ExtractionMethodType.CSS_SELECTOR)

        extraction_config = {"method": method.value}

        selectors = {}
        while True:
            field = self._prompt("Field name (or 'done')", "done")
            if field == "done":
                break
            selector = self._prompt(f"Selector for {field}")
            selectors[field] = selector

        if method == ExtractionMethodType.CSS_SELECTOR:
            extraction_config["css_selectors"] = selectors
        elif method == ExtractionMethodType.XPATH:
            extraction_config["xpath_expressions"] = selectors
        elif method == ExtractionMethodType.REGEX:
            extraction_config["regex_patterns"] = selectors

        extraction = ExtractionConfig(**extraction_config)

        return PageConfig(
            page_type=page_type,
            url_pattern=url_pattern,
            extraction=extraction
        )

    def build_full_config(self) -> Optional[WebsiteConfig]:
        if not self.build_basic_config():
            return None

        pages = []
        while True:
            pages.append(self.build_page_config())
            more = self._prompt("Add another page? (yes/no)", "no")
            if more.lower() != "yes":
                break

        config = WebsiteConfig(
            name=self.config_data["name"],
            domain=self.config_data["domain"],
            description=self.config_data["description"],
            seed_urls=self.config_data["seed_urls"],
            pages=pages
        )

        return config

    def save_config(self, config: WebsiteConfig, output_path: str):
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        save_website_config(config, output_path)
        print(f"\n✓ Configuration saved to: {output_path}")


def interactive_config_builder():
    builder = ConfigBuilder()
    config = builder.build_full_config()

    if not config:
        return

    print("\nCONFIGURATION:")
    print(json.dumps(config.model_dump(exclude_none=True), indent=2))

    save = input("\nSave configuration? (yes/no): ").strip().lower()
    if save == "yes":
        filename = input("Filename (without extension): ").strip()
        if filename:
            path = f"configs/{filename}.json"
            builder.save_config(config, path)
