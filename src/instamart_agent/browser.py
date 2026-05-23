"""Browser automation: search, extract products, add to cart."""

from playwright.async_api import Page, BrowserContext


async def dismiss_popups(page: Page):
    """Dismiss common Swiggy overlays/modals that block interaction."""
    dismiss_selectors = [
        "button:has-text('Got it')",
        "button:has-text('OK, got it')",
        "button:has-text('Allow')",
        "[aria-label='close']",
        "button:has-text('Not now')",
        "button:has-text('ALLOW')",
    ]
    for sel in dismiss_selectors:
        try:
            btn = page.locator(sel).first
            if await btn.is_visible(timeout=500):
                await btn.click()
                await page.wait_for_timeout(300)
        except Exception:
            pass


async def find_search_input(page: Page):
    """Locate the search input, clicking through trigger elements if needed."""
    search_selectors = [
        "input[placeholder*='Search']",
        "input[placeholder*='search']",
        "input[type='search']",
        "[data-testid='search-input']",
        "input[name='search']",
    ]

    for sel in search_selectors:
        loc = page.locator(sel).first
        if await loc.count() > 0:
            return loc

    # Search might be behind a clickable trigger
    trigger = page.locator(
        "a[href*='search'], [class*='search'], [data-testid*='search']"
    ).first
    if await trigger.count() > 0:
        await trigger.click()
        await page.wait_for_timeout(1000)
        for sel in search_selectors:
            loc = page.locator(sel).first
            if await loc.count() > 0:
                return loc

    return None


async def search_and_parse(page: Page, query: str, search_wait_ms: int = 3000) -> list[dict]:
    """Search for an item and extract candidate results from the page."""
    search_input = await find_search_input(page)

    if not search_input:
        print("  Could not find search input!")
        return []

    await search_input.click()
    await search_input.fill("")
    await search_input.fill(query)
    await page.wait_for_timeout(500)
    await search_input.press("Enter")
    await page.wait_for_timeout(search_wait_ms)

    candidates = await _extract_with_js(page)
    if not candidates:
        candidates = await _extract_with_locators(page)

    return candidates


async def _extract_with_js(page: Page) -> list[dict]:
    """Extract product info via JavaScript for reliability against DOM changes."""
    try:
        items = await page.evaluate("""
            () => {
                const results = [];
                const addButtons = document.querySelectorAll('button');
                const productButtons = Array.from(addButtons).filter(
                    btn => btn.textContent.trim().toUpperCase() === 'ADD'
                );

                for (const btn of productButtons.slice(0, 8)) {
                    let container = btn.closest('[class*="product"], [class*="item"], [class*="card"]')
                                   || btn.parentElement?.parentElement?.parentElement?.parentElement;
                    if (!container) continue;

                    const text = container.innerText || '';
                    const lines = text.split('\\n').map(l => l.trim()).filter(Boolean);

                    const name = lines.find(l => l.length > 3 && !l.match(/^(ADD|\\d+$|\\u20b9)/i)) || 'Unknown';
                    const priceLine = lines.find(l => l.includes('\\u20b9') || l.match(/^\\d+$/)) || '';
                    const extraLines = lines.filter(l => l !== name && l !== 'ADD' && l.length > 1).slice(0, 3);

                    results.push({
                        name: name.substring(0, 80),
                        price: priceLine || 'Price N/A',
                        extra_info: extraLines.join(' | ').substring(0, 100)
                    });
                }
                return results;
            }
        """)
        return items if items else []
    except Exception as e:
        print(f"  JS extraction failed: {e}")
        return []


async def _extract_with_locators(page: Page) -> list[dict]:
    """Fallback: extract products using Playwright locators."""
    candidates = []
    card_selectors = [
        "[class*='productContainer']",
        "[class*='product-card']",
        "[class*='itemCard']",
        "[class*='Product']",
    ]

    cards = None
    for sel in card_selectors:
        loc = page.locator(sel)
        if await loc.count() > 0:
            cards = await loc.all()
            break

    if not cards:
        return []

    for card in cards[:8]:
        try:
            text = await card.inner_text()
            lines = [l.strip() for l in text.split("\n") if l.strip()]
            name = next(
                (l for l in lines if len(l) > 3 and "ADD" not in l and "₹" not in l),
                "Unknown",
            )
            price = next((l for l in lines if "₹" in l), "N/A")
            candidates.append({
                "name": name[:80],
                "price": price,
                "extra_info": " | ".join(lines[:4]),
            })
        except Exception:
            continue

    return candidates


async def add_item_to_cart(page: Page, item_index: int) -> bool:
    """Click the ADD button for the nth product in search results."""
    try:
        add_buttons = page.locator("button").filter(has_text="ADD")
        all_buttons = await add_buttons.all()

        visible_buttons = []
        for btn in all_buttons:
            if await btn.is_visible():
                text = (await btn.text_content()).strip().upper()
                if text == "ADD":
                    visible_buttons.append(btn)

        if item_index < len(visible_buttons):
            await visible_buttons[item_index].scroll_into_view_if_needed()
            await visible_buttons[item_index].click()
            return True
        else:
            print(f"  Button index {item_index} out of range (found {len(visible_buttons)} ADD buttons)")
            return False
    except Exception as e:
        print(f"  Failed to click ADD: {e}")
        return False
