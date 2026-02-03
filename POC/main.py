import asyncio
import traceback
import os

from pipelines.listing_pipeline import run_listing_pipeline_stream
from utils.config_loader import load_all_configs
from utils.storage import ensure_dir
from pipelines.detail_pipeline import run_detail_pipeline_from_dir


async def run_single_job(config: dict):
    site = config["site"]["domain"]
    job_name = config["site"]["name"]

    print(f"\n▶ Starting job: {job_name} ({site})")

    listing_path = f"data/{site}/listing/links.ndjson"
    detail_path = f"data/{site}/detail/details.ndjson"

    ensure_dir(os.path.dirname(listing_path))
    ensure_dir(os.path.dirname(detail_path))

    # ---------- LISTING (STREAMING) ----------
    # await run_listing_pipeline_stream(config, listing_path)


    # ---------- DETAIL (STREAMING READ) ----------
    await run_detail_pipeline_from_dir(
        config=config,
        listing_path=listing_path,
        output_path=detail_path,
        max_links=5  # limit for POC
    )

    print("✔ Job completed")



async def main():
    configs = load_all_configs("configs")

    if not configs:
        print("❌ No config files found in configs/")
        return

    print(f"🚀 Loaded {len(configs)} config(s)\n")


    for config in configs:
        try:
            await run_single_job(config)
        except Exception as e:
            print(f"❌ Job failed for {config.get('_config_file')}")
            traceback.print_exc()
            continue  # move to next config


if __name__ == "__main__":
    asyncio.run(main())
