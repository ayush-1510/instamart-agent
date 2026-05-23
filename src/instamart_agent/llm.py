import json
import httpx
from dotenv import load_dotenv

load_dotenv()

OLLAMA_URL = "http://localhost:11434/api/generate"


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
6. NEVER pick items marked "SOLD OUT".

You MUST respond with ONLY a JSON object in this exact format, nothing else:
{{"selected_index": <int>, "reason": "<1 sentence>"}}"""


async def pick_best_item(
    user_query: str, candidates: list[dict], preferences: dict, model: str
) -> tuple[int | None, str]:
    """Uses local Ollama to pick the best item from search results."""
    system_prompt = build_system_prompt(preferences)

    formatted = [
        f"[{i}] {c['name']} — {c['price']} | {c['extra_info']}"
        for i, c in enumerate(candidates)
    ]
    user_prompt = f"User wants: '{user_query}'\n\nAvailable items:\n" + "\n".join(formatted)

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                OLLAMA_URL,
                json={
                    "model": model,
                    "prompt": system_prompt + "\n\n" + user_prompt,
                    "stream": False,
                    "format": "json",
                    "options": {"temperature": 0.1},
                },
            )
            response.raise_for_status()
            data = response.json()
            result = json.loads(data["response"])
            return result.get("selected_index"), result.get("reason", "")
    except Exception as e:
        print(f"  LLM error: {e}. Falling back to first item.")
        return 0, "Fallback: LLM unavailable, picking first result."
