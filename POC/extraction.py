import os
from crawl4ai import LLMExtractionStrategy, LLMConfig

llm = LLMExtractionStrategy(
    llm_config= LLMConfig(
        provider="openai/gpt-4o-mini",
        api_token= os.getenv("OPENAI_API_KEY"),
    ),
    instruction="Extract the title and publication date from the HTML content.",
)