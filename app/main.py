#!/usr/bin/env python3

import asyncio
import argparse

from app.services.orchestrator import run_crawler_from_config
from app.services.batch_crawler import run_batch_crawl


def setup_cli():
    parser = argparse.ArgumentParser(description="Crawl Engine CLI")

    sub = parser.add_subparsers(dest="command")

    crawl = sub.add_parser("crawl", help="Run single crawler")
    crawl.add_argument("config", help="Config file path")
    crawl.add_argument("--output", default="data", help="Output directory")
    crawl.add_argument("--api-key", help="OpenAI API key")

    batch = sub.add_parser("batch", help="Run batch crawler")
    batch.add_argument("--config-dir", default="configs")
    batch.add_argument("--output", default="data")
    batch.add_argument("--api-key")
    batch.add_argument("--sequential", action="store_true")

    return parser


async def main():
    parser = setup_cli()
    args = parser.parse_args()

    if args.command == "crawl":
        await run_crawler_from_config(
            config_path=args.config,
            api_key=args.api_key,
            output_dir=args.output
        )

    elif args.command == "batch":
        await run_batch_crawl(
            config_dir=args.config_dir,
            api_key=args.api_key,
            output_dir=args.output,
            sequential=args.sequential
        )

    else:
        parser.print_help()


if __name__ == "__main__":
    asyncio.run(main())
