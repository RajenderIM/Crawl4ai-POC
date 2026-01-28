import asyncio
from crawl4ai import AsyncWebCrawler, CrawlerRunConfig, BrowserConfig

script = """
SETVAR email = "Rajender.insys@instantsys.com"
SETVAR password = "12345"
# GO https://www.instantmarkets.com/signin
WAIT `input[type="email"]` 10
CLICK `input[type="email"]`
TYPE $email
WAIT `input[type="password"]` 10
CLICK `input[type="password"]`
TYPE $password
CLICK `div.button[id="loginBtn"]`
"""

run_config = CrawlerRunConfig(
    c4a_script=script,
    wait_for="body",
)

async def main():
    browser_config = BrowserConfig(
        headless=False,   # visible browser for debugging
        verbose=False,     # enable logs
    )

    async with AsyncWebCrawler(
            config=browser_config
    ) as crawler:

        result = await crawler.arun(
            url="https://sam.gov/search/?page=1&pageSize=25&sort=-modifiedDate&sfm%5BsimpleSearch%5D%5BkeywordRadio%5D=ANY&sfm%5Bstatus%5D%5Bis_active%5D=true",
            run_config=run_config,
        )

        # print("Page title:", result.metadata.get("title"))
        # print("Final URL:", result.metadata.get("url"))
        print(result.markdown)

if __name__ == "__main__":
    asyncio.run(main())
