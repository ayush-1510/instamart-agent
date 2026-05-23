# Instamart Agent

AI-powered shopping agent for **Swiggy Instamart** that searches for items, uses an LLM to pick the best brand/variant, and adds them to your cart automatically.

## How It Works

```
Shopping List → Search Instamart → LLM picks best item → Click ADD → Repeat
```

1. Opens a Chromium browser with your saved Swiggy session
2. For each item in your list, searches Instamart
3. Extracts product cards (name, price, brand info) from search results
4. Sends candidates to GPT-4o-mini which picks the best one based on brand quality, ratings, and value
5. Clicks the ADD button for the chosen item
6. Holds the browser open so you can review and checkout

## Quick Start

```bash
# Clone and setup
git clone https://github.com/sriayus/instamart-agent.git
cd instamart-agent
python3 -m venv venv
source venv/bin/activate

# Install
pip install -e .
playwright install chromium

# Configure
cp .env.example .env
# Edit .env and add your OpenAI API key

# Create your shopping list
instamart-agent --init
# Edit shopping_list.json with your items

# Run
instamart-agent
```

## Installation

**Requirements:** Python 3.11+, an OpenAI API key

```bash
python3 -m venv venv
source venv/bin/activate
pip install -e .
playwright install chromium
```

## Configuration

### Environment Variables

Copy `.env.example` to `.env`:

```
OPENAI_API_KEY=sk-proj-your-key-here
```

### Shopping List (`shopping_list.json`)

Create one with `instamart-agent --init`, then customize:

```json
{
  "shopping_list": [
    "Toned Milk 1L",
    "Greek Yogurt",
    "Organic Bananas 1kg",
    "Dark Chocolate 70%",
    "Eggs 12 pack",
    "Whole Wheat Bread"
  ],
  "preferences": {
    "brand_priority": "premium",
    "prefer_organic": false,
    "budget_conscious": false
  },
  "settings": {
    "headless": false,
    "hold_open_seconds": 60,
    "model": "gpt-4o-mini"
  }
}
```

**Preference options:**
- `brand_priority`: `"premium"` (Amul, Epigamia, Cadbury) | `"value"` (best bang for buck)
- `prefer_organic`: prioritize organic variants
- `budget_conscious`: pick cheaper options unless quality gap is large

## Usage

```bash
# Basic run with config file
instamart-agent

# Custom config file
instamart-agent --config weekly_groceries.json

# Quick run with inline items
instamart-agent --items "Milk 1L" "Curd 400g" "Paneer 200g"

# Preview what the agent would pick without adding to cart
instamart-agent --dry-run

# Headless mode (after you've logged in once)
instamart-agent --headless

# Use a different model
instamart-agent --model gpt-4o
```

## First Run: Login

On first run, a browser window opens. You need to:

1. **Log in** to Swiggy (phone + OTP)
2. **Set delivery address**

Your session is saved in `./swiggy_user_data/` for future runs. If Swiggy logs you out, delete that folder and re-run.

## Project Structure

```
instamart-agent/
├── src/instamart_agent/
│   ├── __init__.py       # Package metadata
│   ├── agent.py          # Main agent loop
│   ├── browser.py        # Playwright automation (search, extract, click)
│   ├── cli.py            # Command-line interface
│   ├── config.py         # Config loading/defaults
│   └── llm.py            # OpenAI integration & prompt engineering
├── shopping_list.json    # Your shopping list (git-ignored)
├── pyproject.toml        # Package definition
├── .env.example          # API key template
├── .gitignore
├── LICENSE
└── README.md
```

## Troubleshooting

| Problem | Fix |
|---------|-----|
| "Could not find search input" | Swiggy may have changed their UI. Inspect the page and update selectors in `browser.py` |
| "No results found" for everything | Your session may have expired. Delete `swiggy_user_data/` and re-login |
| LLM errors | Check your `OPENAI_API_KEY` is valid and has credits |
| Items not getting added | Item might be out of stock, or the ADD button selector changed |
| Browser closes too fast | Increase `hold_open_seconds` in config |

## Limitations

- **Swiggy's DOM is not stable** — class names change on deploys. The JS extraction is heuristic-based and may need occasional tweaks.
- **No payment automation** — the agent only adds to cart. You always checkout manually.
- **Single quantity** — adds 1 of each item. Quantity support is not yet implemented.
- **Availability varies by location** — results depend on your delivery address and time of day.

## Cost

Each item = 1 GPT-4o-mini API call ≈ $0.001. A 10-item grocery list costs about 1 cent.

## License

MIT
