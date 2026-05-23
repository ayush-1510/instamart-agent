"""Browser automation: search, extract products, add to cart."""

from playwright.async_api import Page


async def clear_cart(page: Page):
    """Clear all items from the Swiggy Instamart cart."""
    await page.goto("https://www.swiggy.com/instamart/cart", wait_until="domcontentloaded")
    await page.wait_for_timeout(2000)

    # The minus button is: <button aria-label="Remove 1 item from cart">
    # Keep clicking until no more remain
    for _ in range(50):
        remove_btn = page.locator("button[aria-label='Remove 1 item from cart']").first
        if await remove_btn.count() == 0:
            break
        await remove_btn.click()
        await page.wait_for_timeout(300)

    await page.goto("https://www.swiggy.com/instamart", wait_until="domcontentloaded")
    await page.wait_for_timeout(1500)


async def dismiss_popups(page: Page):
    """Dismiss common Swiggy overlays/modals that block interaction."""
    dismiss_selectors = [
        "button:has-text('Got it')",
        "button:has-text('Got it!')",
        "button:has-text('OK, got it')",
        "button:has-text('Allow')",
        "button:has-text('ALLOW')",
        "[aria-label='close']",
        "button:has-text('Not now')",
    ]
    for sel in dismiss_selectors:
        try:
            btn = page.locator(sel).first
            if await btn.is_visible(timeout=500):
                await btn.click()
                await page.wait_for_timeout(300)
        except Exception:
            pass


async def search_and_parse(page: Page, query: str, search_wait_ms: int = 3000) -> list[dict]:
    """Search for an item and extract candidate results."""
    # Step 1: Click the search container to open search page
    search_btn = page.locator("[data-testid='search-container']").first
    if await search_btn.count() > 0:
        await search_btn.click()
        await page.wait_for_timeout(1500)
    else:
        if "/search" not in page.url:
            await page.goto("https://www.swiggy.com/instamart/search", wait_until="domcontentloaded")
            await page.wait_for_timeout(1500)

    # Step 2: Find and fill the search input
    search_input = page.locator("input[type='search']").first
    if await search_input.count() == 0:
        search_input = page.locator("input:visible").first

    if await search_input.count() == 0:
        print("  Could not find search input!")
        return []

    await search_input.click()
    await search_input.fill("")
    await search_input.fill(query)
    await page.wait_for_timeout(800)
    await search_input.press("Enter")
    await page.wait_for_timeout(search_wait_ms)

    # Step 3: Extract product cards
    candidates = await _extract_products(page)
    return candidates


async def _extract_products(page: Page) -> list[dict]:
    """Extract product info from Swiggy Instamart search results."""
    try:
        items = await page.evaluate("""
            () => {
                const results = [];
                const cards = document.querySelectorAll('[data-testid="item-collection-card-full"]');

                for (let cardIndex = 0; cardIndex < Math.min(cards.length, 10); cardIndex++) {
                    const card = cards[cardIndex];
                    const text = card.innerText || '';
                    const lines = text.split('\\n').map(l => l.trim()).filter(l => l.length > 0);

                    // Skip items already in cart (they have buttonpair-remove/count)
                    if (card.querySelector('[data-testid="buttonpair-count"]')) continue;

                    // Skip items without an add button
                    if (!card.querySelector('[data-testid="buttonpair-add"]')) continue;

                    // Filter out noise to find product name
                    const skipWords = ['Previously Bought', 'Ad', 'Sponsored'];
                    const nameLines = lines.filter(l =>
                        l.length > 2 && l.length < 80
                        && !skipWords.some(w => l === w || l === w.toUpperCase())
                        && !l.match(/^\\d+\\s*MINS?$/)
                        && !l.match(/^\\d+$/)
                    );

                    const name = nameLines[0] || 'Unknown';
                    if (name === 'SOLD OUT' || name === 'Unknown') continue;

                    const description = nameLines[1] || '';
                    const quantityLine = lines.find(l => l.match(/^\\d+\\s*(g|kg|ml|ltr|l|pack|pcs|gm)/i)) || '';
                    const timeLine = lines.find(l => l.match(/MINS?/)) || '';

                    const bareNumbers = lines.filter(l => l.match(/^\\d+$/) && parseInt(l) > 5);
                    const priceLine = bareNumbers.length > 0 ? bareNumbers[bareNumbers.length - 1] : '';
                    const price = priceLine ? '\\u20b9' + priceLine : 'N/A';

                    if (results.some(r => r.name === name)) continue;

                    results.push({
                        name: name.substring(0, 80),
                        price: price,
                        extra_info: [description, quantityLine, timeLine].filter(Boolean).join(' | ').substring(0, 120),
                        card_index: cardIndex
                    });
                }
                return results;
            }
        """)
        return items if items else []
    except Exception as e:
        print(f"  Extraction failed: {e}")
        return []


async def add_item_to_cart(page: Page, card_index: int) -> bool:
    """Click the add-to-cart button inside the product card at the given DOM index."""
    try:
        cards = page.locator("[data-testid='item-collection-card-full']")
        count = await cards.count()

        if card_index >= count:
            print(f"  Card index {card_index} out of range (found {count})")
            return False

        card = cards.nth(card_index)
        await card.scroll_into_view_if_needed()
        await page.wait_for_timeout(300)

        add_btn = card.locator("[data-testid='buttonpair-add']").first
        if await add_btn.count() == 0:
            print(f"  No add button found in card {card_index}")
            return False

        await add_btn.click()
        await page.wait_for_timeout(1500)

        # After clicking, a variant picker modal may appear with "ADD" text buttons.
        # If so, click the last "ADD" (cheapest single unit, typically at the bottom).
        modal_add = page.locator("text='ADD'").last
        if await modal_add.is_visible(timeout=1000):
            await modal_add.click()
            await page.wait_for_timeout(800)
            # Close the modal if "Confirm" button is visible
            confirm_btn = page.locator("text='Confirm'").first
            if await confirm_btn.is_visible(timeout=500):
                await confirm_btn.click()
                await page.wait_for_timeout(500)
            return True

        # No modal appeared — item was added directly
        # Check if the card now shows a quantity counter
        has_count = await card.locator("[data-testid='buttonpair-count']").count()
        if has_count > 0:
            return True

        # Might have been added via direct click (no variants)
        return True
    except Exception as e:
        print(f"  Failed to click ADD: {e}")
        return False
