"""FreshoBuddy: answers from the user's pantry and a small storage knowledge base.

If GROQ_API_KEY is set, open questions are sent to an LLM with the pantry as context.
"""
import logging
import re

import httpx

from backend.app.config import GROQ_API_KEY, GROQ_MODEL
from backend.app.services.recipes import recommend
from backend.app.services.rules import DEFAULT_DAYS, REFERENCE_DAYS

log = logging.getLogger("foodfresh.buddy")

TIPS = {
    "apple": "Refrigerate apples in the crisper. They release ethylene, so keep them away from leafy greens.",
    "banana": "Keep bananas on the counter away from other fruit. Freeze peeled ripe ones for smoothies.",
    "tomato": "Ripen tomatoes on the counter, stem side down. Refrigerate only once very ripe.",
    "potato": "Store potatoes somewhere cool, dark and airy, away from onions.",
    "onion": "Keep onions dry and ventilated, away from potatoes.",
    "mango": "Ripen mangoes at room temperature, then refrigerate.",
    "strawberry": "Refrigerate strawberries unwashed, on a paper towel. Wash just before eating.",
    "orange": "Oranges last about a week on the counter and longer in the fridge.",
    "carrot": "Remove the green tops and refrigerate carrots in a bag or container.",
    "cucumber": "Cucumbers prefer the warmest part of the fridge; wrap them in a towel.",
}
SAFETY = "When food smells off, is slimy or has mould, don't taste it to check. Throw it away."


def answer(message: str, items: list[dict], history: list[dict]) -> str:
    text = message.lower()
    food = next((f for f in REFERENCE_DAYS if re.search(rf"\b{f}(es|s)?\b", text)), None)
    if re.search(r"eat first|expir|urgent|use soon|going bad", text):
        urgent = [i for i in items if i["priority"]["rank"] >= 2]
        if not urgent:
            return "Nothing in your pantry needs urgent attention right now. 🌿"
        return "Here is your Eat-First list:\n" + "\n".join(
            f"- {i['priority']['badge']} **{i['food_name']}**: {i['priority']['reason']}" for i in urgent[:6])
    if re.search(r"recipe|cook|make|dish", text):
        found = [r for r in recommend(items) if not food or food in r["required_ingredients"]][:3]
        if found:
            return "Try these:\n" + "\n".join(
                f"- {r['image_emoji']} **{r['name']}** ({r['prep_time_minutes']} min): {r['steps'][0]}" for r in found)
    if re.search(r"my pantry|what do i have|inventory", text):
        return ("You have: " + ", ".join(i["food_name"] for i in items) + ".") if items else \
            "Your pantry is empty. Scan something on the Analyze Food page."
    if food and re.search(r"store|keep|storage|last|long|fridge|fresh", text):
        counter, fridge = REFERENCE_DAYS.get(food, DEFAULT_DAYS)
        return (f"{TIPS.get(food, 'Keep it dry and check it every day or two.')}\n\n"
                f"Typical quality window: about **{counter} days** on the counter, **{fridge} days** refrigerated.")
    if re.search(r"mou?ld|rotten|safe|smell|slim", text):
        return SAFETY
    if GROQ_API_KEY:
        reply = _llm(message, items, history)
        if reply:
            return reply
    return ("I can help with storage, shelf life, what to eat first and recipes. "
            "Try: *How should I store apples?* or *What should I eat first?*")


def _llm(message, items, history):
    pantry = "; ".join(f"{i['food_name']} ({i['priority']['reason']})" for i in items) or "empty"
    system = ("You are FreshoBuddy, a concise kitchen assistant that helps reduce food waste. "
              f"Never call visibly spoiled food safe. User pantry: {pantry}")
    try:
        r = httpx.post("https://api.groq.com/openai/v1/chat/completions", timeout=20,
                       headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                       json={"model": GROQ_MODEL, "messages": [{"role": "system", "content": system},
                             *history[-6:], {"role": "user", "content": message}]})
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        log.warning("LLM call failed: %s", exc)
        return None
