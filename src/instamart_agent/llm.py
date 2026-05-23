import json
import os

from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

_client: AsyncOpenAI | None = None


def get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "OPENAI_API_KEY not set. Copy .env.example to .env and add your key."
            )
        _client = AsyncOpenAI(api_key=api_key)
    return _client


def build_system_prompt(preferences: dict) -> str:
    brand_note = ""
    if preferences.get("brand_priority") == "premium":
        brand_note = "Strongly prefer premium/trusted brands (Amul, Mother Dairy, Epigamia, Cadbury, Surf Excel, etc.)."
    elif preferences.get("brand_priority") == "value":
        brand_note = "Prefer good value-for-money brands that balance quality and price."

    organic_note = ""
    if preferences.get("prefer_organic"):
        organic_note = "Prefer organic/natural options when available at reasonable price."

    budget_note = ""
    if preferences.get("budget_conscious"):
        budget_note = "Be budget-conscious — prefer cheaper options unless quality difference is significant."

    return f"""You are an expert personal shopping assistant for Swiggy Instamart in India.
Your goal is to look at a list of available items matching a user query and select the BEST single item.

Selection Rules:
1. {brand_note or "Prioritize trusted, well-known brands over unknown or generic ones."}
2. Prefer items with high ratings or "Bestseller" indicators.
3. Choose the most sensible quantity/pack size for a typical household need.
4. {budget_note or "If all items seem equivalent, pick the one with the best price-to-value ratio."}
5. {organic_note or "Consider freshness and quality indicators."}

Return ONLY a JSON object: {{"selected_index": <int>, "reason": "<1 sentence>"}}"""


async def pick_best_item(
    user_query: str, candidates: list[dict], preferences: dict, model: str
) -> tuple[int | None, str]:
    """Uses LLM to pick the best item from search results."""
    client = get_client()
    system_prompt = build_system_prompt(preferences)

    formatted = [
        f"[{i}] {c['name']} — {c['price']} | {c['extra_info']}"
        for i, c in enumerate(candidates)
    ]
    prompt = f"User wants: '{user_query}'\n\nAvailable items:\n" + "\n".join(formatted)

    try:
        response = await client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
        )
        result = json.loads(response.choices[0].message.content)
        return result.get("selected_index"), result.get("reason", "")
    except Exception as e:
        print(f"  LLM error: {e}. Falling back to first item.")
        return 0, "Fallback: LLM unavailable, picking first result."
