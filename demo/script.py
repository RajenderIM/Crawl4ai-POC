from typing import List
import os
from crawl4ai import *
import asyncio
from pydantic import BaseModel,Field


# JSON SCHEMA
class ExtractedDataOfBid(BaseModel):
    unique_number: str = Field(description="Unique id for which defines bid")
    title: str = Field(description="Bid title")
    description: str = Field(description="Bid description")
    url: str = Field(description="Bid url")
    agency: str = Field(description="Bid agency")
    openDate: str = Field(description="Bid open date")
    closeDate: str = Field(description="Bid close date")
    bidType: str = Field(description="Bid type")
    ContactInfo : str = Field(description="Bid contact info")

class Result(BaseModel):
    url: str = Field(description="Bid url")
    data: List[ExtractedDataOfBid] = Field(description="Bid data")
    next_page: str = Field(description="Bid next page")




# Use C4A-Script for interaction before crawling
script1 = """
SETVAR email = "Rajender.insys@instantsys.com"
SETVAR password = "4bgdYIdaXo"
# GO https://www.instantmarkets.com/signin
WAIT `input[type="email"]` 10
CLICK `input[type="email"]`
WAIT `input[type="email"]` 10
TYPE $email

WAIT `input[type="password"]` 10
CLICK `input[type="password"]`
TYPE $password

CLICK `div[id="loginBtn"]`

WAIT `body` 10
"""

script = """
WAIT `a[id="search"]` 10 CLICK `a[id="search"]` WAIT `input[id="formly_7_radio_keywordRadio_0_0"]` 10 CLICK `input[id="formly_7_radio_keywordRadio_0_0"]` WAIT `.search-list-layout` 10
"""
# LLM strategy
llm = LLMExtractionStrategy(
    llm_config=LLMConfig(
        provider="openai/gpt-4o-mini",
        api_token=os.getenv("OPENAI_API_KEY"),
    ),
    schema=Result.model_json_schema(),
    extraction_type="schema",
    instruction="""
    """,
    input_format="html"
)
config = CrawlerRunConfig(
    c4a_script=script,
    wait_for="body",
    extraction_strategy=llm,
    cache_mode=CacheMode.BYPASS,
)
browser = BrowserConfig(
    headless=False,
    verbose=True,
    enable_stealth=True
)

async def main():
    """Run the crawler with custom script and configuration"""

    async with AsyncWebCrawler(config=browser) as crawler:
        result = await crawler.arun("https://sam.gov/search/?page=1&pageSize=25&sort=-modifiedDate&sfm%5BsimpleSearch%5D%5BkeywordRadio%5D=ANY&sfm%5Bstatus%5D%5Bis_active%5D=true", config=config)
        print(result.markdown)

if __name__ == "__main__":
    asyncio.run(main())