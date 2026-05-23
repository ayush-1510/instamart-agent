"""Command-line interface for the Instamart agent."""

import argparse
import asyncio
import sys
from pathlib import Path

from .config import load_config, create_default_config
from .agent import run_agent


def main():
    parser = argparse.ArgumentParser(
        description="Swiggy Instamart AI Shopping Agent - automatically adds the best items to your cart.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  instamart-agent                      Run with shopping_list.json
  instamart-agent --config my_list.json   Use custom config file
  instamart-agent --init               Create a default shopping_list.json
  instamart-agent --items "Milk 1L" "Eggs 12 pack" "Bread"
  instamart-agent --dry-run            Show what would be picked without adding
        """,
    )
    parser.add_argument(
        "--config", "-c",
        type=Path,
        default=None,
        help="Path to config JSON file (default: shopping_list.json)",
    )
    parser.add_argument(
        "--init",
        action="store_true",
        help="Create a default shopping_list.json and exit",
    )
    parser.add_argument(
        "--items", "-i",
        nargs="+",
        help="Override shopping list from command line",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser in headless mode (no visible window)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Search and pick items but don't actually click ADD",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="OpenAI model to use (default: gpt-4o-mini)",
    )

    args = parser.parse_args()

    if args.init:
        create_default_config(args.config)
        return

    config = load_config(args.config)

    if args.items:
        config["shopping_list"] = args.items
    if args.headless:
        config["settings"]["headless"] = True
    if args.dry_run:
        config["settings"]["dry_run"] = True
    if args.model:
        config["settings"]["model"] = args.model

    if not config["shopping_list"]:
        print("Error: No items in shopping list.")
        print("Run with --init to create a config file, or use --items to specify items.")
        sys.exit(1)

    asyncio.run(run_agent(config))


if __name__ == "__main__":
    main()
