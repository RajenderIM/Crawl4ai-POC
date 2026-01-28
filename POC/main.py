import asyncio
import traceback

from utils.config_loader import load_all_configs
from utils.storage import ensure_dir, save_json
from pipelines.listing_pipeline import run_listing_pipeline
from pipelines.detail_pipeline import run_detail_pipeline


async def run_single_job(config: dict):
    """
    Run crawler for a single config file.
    """

    site = config["site"]["domain"]
    job_name = config["site"]["name"]

    print(f"\n▶ Starting job: {job_name} ({site})")


    # ---------- LISTING ----------
    listing_data = await run_listing_pipeline(config)

    ensure_dir(f"data/{site}/listing")
    save_json(f"data/{site}/listing/links.json", listing_data)

    print(f"✔ Listing completed: {len(listing_data['opportunityLinks'])} links found")


    # ---------- DETAIL ----------
    detail_data = await run_detail_pipeline(
        config,
        listing_data["opportunityLinks"]
    )

    ensure_dir(f"data/{site}/detail")
    save_json(f"data/{site}/detail/details.json", detail_data)

    print(f"✔ Detail completed: {len(detail_data)} records extracted")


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
