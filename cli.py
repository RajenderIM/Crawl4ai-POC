#!/usr/bin/env python3
"""
Crawl Engine CLI
Production-grade command line interface
"""

import asyncio
import argparse
import os
import sys

from app.services.orchestrator import run_crawler_from_config
from app.services.batch_crawler import run_batch_crawl
from app.services.schema_generator import SchemaGenerator
from app.utils.config_builder import interactive_config_builder
from app.utils.common_utils import EnvironmentHelper, ConfigManager
from dotenv import load_dotenv
load_dotenv()
print("OPENAI_API_KEY:", "FOUND" if os.getenv("OPENAI_API_KEY") else "MISSING")

# ----------------------------------------
# CLI SETUP
# ----------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        description="Crawl Engine — Configuration Driven Web Crawler"
    )

    sub = parser.add_subparsers(dest="command")

    # crawl
    crawl = sub.add_parser("crawl", help="Run single crawler")
    crawl.add_argument("config", help="Path to config file")
    crawl.add_argument("--api-key")
    crawl.add_argument("--output", default="data")

    # batch
    batch = sub.add_parser("batch", help="Run batch crawler")
    batch.add_argument("--config-dir", default="configs")
    batch.add_argument("--api-key")
    batch.add_argument("--output", default="data")
    batch.add_argument("--sequential", action="store_true")
    batch.add_argument("--max-concurrent", type=int, default=2)

    # schema
    schema = sub.add_parser("schema", help="Generate crawler schema from sample page")
    schema.add_argument("domain")
    schema.add_argument("default_schema")
    schema.add_argument("--url", required=True)
    schema.add_argument("--api-key")
    schema.add_argument("--output")

    # build-config
    sub.add_parser("build-config", help="Interactive config builder")

    # validate
    validate = sub.add_parser("validate", help="Validate config file")
    validate.add_argument("config")

    # check-env
    sub.add_parser("check-env", help="Check environment")

    return parser


# ----------------------------------------
# COMMAND HANDLERS
# ----------------------------------------

async def handle_crawl(args):
    await run_crawler_from_config(
        config_path=args.config,
        api_key=args.api_key,
        output_dir=args.output
    )


async def handle_batch(args):
    await run_batch_crawl(
        config_dir=args.config_dir,
        api_key=args.api_key,
        output_dir=args.output,
        sequential=args.sequential,
        max_concurrent=args.max_concurrent
    )


async def handle_schema(args):
    api_key = args.api_key or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise Exception("OpenAI API key required")

    generator = SchemaGenerator(api_key, args.default_schema)
    await generator.generate_schema(
        domain=args.domain,
        sample_url=args.url,
        output_path=args.output
    )


def handle_validate(args):
    valid, msg = ConfigManager.validate_config_file(args.config)
    print(msg)
    if not valid:
        sys.exit(1)


def handle_check_env():
    EnvironmentHelper.print_environment_status()


# ----------------------------------------
# MAIN
# ----------------------------------------

async def main():
    parser = build_parser()
    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    if args.command == "crawl":
        await handle_crawl(args)

    elif args.command == "batch":
        await handle_batch(args)

    elif args.command == "schema":
        await handle_schema(args)

    elif args.command == "build-config":
        interactive_config_builder()

    elif args.command == "validate":
        handle_validate(args)

    elif args.command == "check-env":
        handle_check_env()


if __name__ == "__main__":
    asyncio.run(main())
