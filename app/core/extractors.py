"""
Extraction strategies for the crawl engine
"""

import re
import json
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List

from lxml import html as lxml_html
from crawl4ai import LLMExtractionStrategy
from crawl4ai.async_configs import LLMConfig

from .models import ExtractionConfig, ExtractionMethodType


# --------------------------------
# BASE STRATEGY
# --------------------------------

class ExtractionStrategy(ABC):
    """Base interface for all extraction strategies"""

    def __init__(self, config: ExtractionConfig):
        self.config = config

    @abstractmethod
    async def extract(self, html_content: str, url: str) -> Optional[Dict[str, Any]]:
        """Extract structured data from HTML"""
        pass


# --------------------------------
# LLM STRATEGY
# --------------------------------

class LLMExtractionStrategyImpl(ExtractionStrategy):
    """LLM-based extraction strategy"""

    def __init__(self, config: ExtractionConfig, api_key: str):
        super().__init__(config)

        if not config.instruction or not config.schema:
            raise ValueError("LLM extraction requires instruction and schema")

        self.llm_strategy = LLMExtractionStrategy(
            llm_config=LLMConfig(
                provider="openai/gpt-4o-mini",
                api_token=api_key
            ),
            instruction=config.instruction,
            schema=config.schema,
            overlap_rate=0.1,
            apply_chunking=True,
            input_format="html",
            extra_args={
                "temperature": config.parameters.get("temperature", 0.1)
                if config.parameters else 0.1
            },
            verbose=config.parameters.get("verbose", False)
            if config.parameters else False
        )

    def get_crawl4ai_strategy(self):
        """Expose Crawl4AI compatible strategy"""
        return self.llm_strategy

    async def extract(self, html_content: str, url: str) -> Optional[Dict[str, Any]]:
        """
        LLM extraction is handled by Crawl4AI internally.
        This method exists for interface consistency.
        """
        return None


# --------------------------------
# XPATH STRATEGY
# --------------------------------

class XPathExtractionStrategy(ExtractionStrategy):
    """XPath-based extraction"""

    def __init__(self, config: ExtractionConfig):
        super().__init__(config)

        if not config.xpath_expressions:
            raise ValueError("XPath extraction requires xpath_expressions")

    async def extract(self, html_content: str, url: str) -> Optional[Dict[str, Any]]:
        try:
            tree = lxml_html.fromstring(html_content)
            result = {}

            for field, xpath_expr in self.config.xpath_expressions.items():
                elements = tree.xpath(xpath_expr)

                if elements:
                    if len(elements) == 1:
                        elem = elements[0]
                        result[field] = (
                            elem.strip() if isinstance(elem, str)
                            else elem.text_content().strip()
                        )
                    else:
                        result[field] = [
                            e.strip() if isinstance(e, str)
                            else e.text_content().strip()
                            for e in elements
                        ]

            return result if result else None

        except Exception as e:
            print(f"[XPathExtraction] Error: {str(e)}")
            return None


# --------------------------------
# CSS STRATEGY
# --------------------------------

class CSSExtractionStrategy(ExtractionStrategy):
    """CSS selector-based extraction"""

    def __init__(self, config: ExtractionConfig):
        super().__init__(config)

        if not config.css_selectors:
            raise ValueError("CSS extraction requires css_selectors")

    async def extract(self, html_content: str, url: str) -> Optional[Dict[str, Any]]:
        try:
            tree = lxml_html.fromstring(html_content)
            result = {}

            for field, selector in self.config.css_selectors.items():
                elements = tree.cssselect(selector)

                if elements:
                    if len(elements) == 1:
                        result[field] = elements[0].text_content().strip()
                    else:
                        result[field] = [e.text_content().strip() for e in elements]

            return result if result else None

        except Exception as e:
            print(f"[CSSExtraction] Error: {str(e)}")
            return None


# --------------------------------
# REGEX STRATEGY
# --------------------------------

class RegexExtractionStrategy(ExtractionStrategy):
    """Regex-based extraction"""

    def __init__(self, config: ExtractionConfig):
        super().__init__(config)

        if not config.regex_patterns:
            raise ValueError("Regex extraction requires regex_patterns")

    async def extract(self, html_content: str, url: str) -> Optional[Dict[str, Any]]:
        try:
            result = {}

            for field, pattern in self.config.regex_patterns.items():
                matches = re.findall(pattern, html_content)

                if matches:
                    if len(matches) == 1:
                        result[field] = matches[0]
                    else:
                        result[field] = matches

            return result if result else None

        except Exception as e:
            print(f"[RegexExtraction] Error: {str(e)}")
            return None


# --------------------------------
# COMPOSITE STRATEGY
# --------------------------------

class CompositeExtractionStrategy(ExtractionStrategy):
    """Combine multiple extraction strategies"""

    def __init__(self, strategies: List[ExtractionStrategy]):
        self.strategies = strategies
        self.config = None

    async def extract(self, html_content: str, url: str) -> Optional[Dict[str, Any]]:
        combined = {}

        for strategy in self.strategies:
            try:
                data = await strategy.extract(html_content, url)
                if data:
                    combined.update(data)
            except Exception as e:
                print(f"[CompositeExtraction] Error: {str(e)}")

        return combined if combined else None


# --------------------------------
# FACTORY
# --------------------------------

def create_extraction_strategy(
        config: ExtractionConfig,
        api_key: Optional[str] = None
) -> ExtractionStrategy:
    """Factory for extraction strategies"""

    if config.method == ExtractionMethodType.LLM:
        if not api_key:
            raise ValueError("API key required for LLM extraction")
        return LLMExtractionStrategyImpl(config, api_key)

    if config.method == ExtractionMethodType.XPATH:
        return XPathExtractionStrategy(config)

    if config.method == ExtractionMethodType.CSS_SELECTOR:
        return CSSExtractionStrategy(config)

    if config.method == ExtractionMethodType.REGEX:
        return RegexExtractionStrategy(config)

    if config.method == ExtractionMethodType.CUSTOM:
        raise NotImplementedError("Custom extraction handlers not implemented yet")

    raise ValueError(f"Unsupported extraction method: {config.method}")
