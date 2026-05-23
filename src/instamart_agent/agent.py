"""Core agent loop: iterate shopping list, search, pick, add to cart."""

import asyncio
from playwright.async_api import async_playwright

from .browser import clear_cart, dismiss_popups, search_and_parse, add_item_to_cart
from .llm import pick_best_item
from .config import load_config


async def run_agent(config: dict | None = None):
    if config is None:
        config = load_config()

    shopping_list = config["shopping_list"]
    preferences = config["preferences"]
    settings = config["settings"]

    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            settings["user_data_dir"],
            headless=settings["headless"],
            args=[
                "--start-maximized",
                "--disable-blink-features=AutomationControlled",
            ],
            ignore_default_args=["--enable-automation"],
            viewport={"width": 1280, "height": 900},
        )

        page = context.pages[0] if context.pages else await context.new_page()
        await page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => false})")
        await page.goto("https://www.swiggy.com/instamart", wait_until="domcontentloaded")

        print("\n--- Swiggy Instamart Agent ---")
        print(f"Items to add: {len(shopping_list)}")
        print("If not logged in, please sign in and set your delivery address now.")
        print(f"Waiting {settings['login_wait_seconds']}s for you to verify...\n")
        await page.wait_for_timeout(settings["login_wait_seconds"] * 1000)

        await dismiss_popups(page)

        print("Clearing cart from previous runs...")
        await clear_cart(page)
        await dismiss_popups(page)
        print("Cart cleared. Starting shopping...\n")

        results = []

        for raw_item in shopping_list:
            print(f"[Search] '{raw_item}'...")

            candidates = await search_and_parse(
                page, raw_item, settings["search_wait_ms"]
            )
            candidates = candidates[: settings["max_candidates"]]

            if not candidates:
                print(f"  No results found. Skipping.\n")
                results.append({"query": raw_item, "status": "not_found"})
                continue

            print(f"  Found {len(candidates)} candidates:")
            for i, c in enumerate(candidates):
                print(f"    [{i}] {c['name']} — {c['price']}")

            best_idx, reason = await pick_best_item(
                raw_item, candidates, preferences, settings["model"]
            )

            if best_idx is not None and 0 <= best_idx < len(candidates):
                chosen = candidates[best_idx]
                print(f"  -> Picking: {chosen['name']}")
                print(f"     Reason: {reason}")

                dry_run = settings.get("dry_run", False)
                if dry_run:
                    added = True
                    status = "would_add"
                    print(f"  [DRY RUN] Would add to cart.\n")
                else:
                    added = await add_item_to_cart(page, chosen["card_index"])
                    status = "added" if added else "add_failed"
                    print(f"  {'Added to cart!' if added else 'Could not add (may be out of stock).'}\n")

                results.append({
                    "query": raw_item,
                    "chosen": chosen["name"],
                    "reason": reason,
                    "status": status,
                })
            else:
                print(f"  LLM returned invalid index. Skipping.\n")
                results.append({"query": raw_item, "status": "llm_error"})

            await page.goto(
                "https://www.swiggy.com/instamart", wait_until="domcontentloaded"
            )
            await page.wait_for_timeout(1500)
            await dismiss_popups(page)

        _print_summary(results, settings["hold_open_seconds"])
        try:
            await page.wait_for_timeout(settings["hold_open_seconds"] * 1000)
        except Exception:
            pass


def _print_summary(results: list[dict], hold_seconds: int):
    icons = {"added": "+", "not_found": "?", "add_failed": "!", "llm_error": "!"}
    print("\n" + "=" * 50)
    print("CART SUMMARY")
    print("=" * 50)
    added_count = sum(1 for r in results if r["status"] == "added")
    for r in results:
        icon = icons.get(r["status"], "?")
        label = r.get("chosen", r["status"])
        print(f"  [{icon}] {r['query']}: {label}")
    print(f"\n  Total added: {added_count}/{len(results)}")
    print("=" * 50)
    print(f"\nBrowser stays open for {hold_seconds}s — review your cart and checkout.")
