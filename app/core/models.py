"""
Domain models for the crawl engine platform
"""

from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field
from enum import Enum
import json


# -------------------------------
# ENUMS
# -------------------------------

class ExtractionMethodType(str, Enum):
    """Supported extraction strategies"""
    LLM = "llm"
    XPATH = "xpath"
    CSS_SELECTOR = "css_selector"
    REGEX = "regex"
    CUSTOM = "custom"


class PageType(str, Enum):
    """Page roles in crawl workflow"""
    DIRECTORY = "directory"
    DETAIL = "detail"
    PAGINATION = "pagination"
    CUSTOM = "custom"


# -------------------------------
# EXTRACTION CONFIG
# -------------------------------

class ExtractionConfig(BaseModel):
    """Extraction configuration for a page"""

    method: ExtractionMethodType = Field(..., description="Extraction method")

    # LLM extraction
    instruction: Optional[str] = Field(None, description="LLM extraction instruction")
    schema: Optional[Dict[str, Any]] = Field(None, description="LLM extraction schema")

    # XPath extraction
    xpath_expressions: Optional[Dict[str, str]] = Field(None, description="XPath selectors")

    # CSS extraction
    css_selectors: Optional[Dict[str, str]] = Field(None, description="CSS selectors")

    # Regex extraction
    regex_patterns: Optional[Dict[str, str]] = Field(None, description="Regex patterns")

    # Custom handler
    custom_handler: Optional[str] = Field(None, description="Custom handler reference")

    # Extra parameters
    parameters: Optional[Dict[str, Any]] = Field(None, description="Extra parameters")


# -------------------------------
# PAGINATION
# -------------------------------

class PaginationConfig(BaseModel):
    """Pagination configuration"""

    enabled: bool = Field(default=False)
    next_page_selector: Optional[str] = None
    next_page_url_pattern: Optional[str] = None
    max_pages: int = 10
    page_delay_seconds: float = 1.0


# -------------------------------
# PAGE CONFIG
# -------------------------------

class PageConfig(BaseModel):
    """Configuration for one page type"""

    page_type: PageType
    url_pattern: str
    extraction: ExtractionConfig

    pagination: Optional[PaginationConfig] = None

    wait_for_selector: Optional[str] = None
    wait_timeout_seconds: int = 10
    javascript_enabled: bool = True


# -------------------------------
# LINK EXTRACTION
# -------------------------------

class LinkExtraction(BaseModel):
    """Detail page link extraction configuration"""

    url_pattern: Optional[str] = None
    selector: Optional[str] = None
    attribute: str = "href"
    max_links: Optional[int] = None
    data_attributes: Optional[Dict[str, str]] = None


# -------------------------------
# WEBSITE CONFIG
# -------------------------------

class WebsiteConfig(BaseModel):
    """Complete website crawl configuration"""

    name: str
    domain: str
    description: Optional[str] = None

    seed_urls: List[str]
    pages: List[PageConfig]

    link_extraction: Optional[LinkExtraction] = None

    # Crawling params
    max_workers: int = 2
    request_timeout_seconds: int = 30
    rate_limit_seconds: float = 1.0
    retry_attempts: int = 3
    retry_delay_seconds: float = 5.0

    # Browser
    headless: bool = False
    browser_args: Optional[List[str]] = None

    # Storage
    output_format: str = "json"
    output_directory: str = "data"

    # Metadata
    tags: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


# -------------------------------
# EXTRACTION RESULT
# -------------------------------

class ExtractedItem(BaseModel):
    """Single extracted record"""

    data: Dict[str, Any]
    source_url: str
    extracted_at: str
    website: str
    page_type: PageType
    metadata: Optional[Dict[str, Any]] = None


class CrawlResult(BaseModel):
    """Result of crawling one URL"""

    success: bool
    url: str
    page_type: PageType

    items: List[ExtractedItem] = []
    error: Optional[str] = None

    response_time_ms: float
    links_found: int = 0
    extracted_links: List[str] = []


class CrawlSession(BaseModel):
    """Summary of one crawl run"""

    website: str
    started_at: str
    ended_at: Optional[str] = None

    total_urls_crawled: int = 0
    successful_crawls: int = 0
    failed_crawls: int = 0
    total_items_extracted: int = 0

    results: List[CrawlResult] = []


# -------------------------------
# CONFIG LOADER
# -------------------------------

def load_website_config(config_path: str) -> WebsiteConfig:
    """Load website configuration from JSON"""

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config_dict = json.load(f)

        return WebsiteConfig(**config_dict)

    except Exception as e:
        raise ValueError(f"Failed to load config: {str(e)}")


def save_website_config(config: WebsiteConfig, output_path: str) -> None:
    """Save website configuration to JSON"""

    try:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(config.model_dump(exclude_none=True), f, indent=2)

    except Exception as e:
        raise ValueError(f"Failed to save config: {str(e)}")
