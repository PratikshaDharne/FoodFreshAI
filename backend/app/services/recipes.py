import json
from pathlib import Path

RECIPES = json.loads((Path(__file__).resolve().parents[1] / "data" / "recipes.json").read_text(encoding="utf-8"))


def recommend(items: list[dict]) -> list[dict]:
    """items: serialised pantry items. Ranks recipes that use what is at home, urgent first."""
    usable = [i for i in items if i["priority"]["tier"] not in ("DISCARD", "EXPIRED")]
    out = []
    for recipe in RECIPES:
        needed = recipe["required_ingredients"]
        hits = {ing: i for ing in needed for i in usable if ing.lower() in i["food_name"].lower()}
        score = len(hits) / len(needed)
        urgent = any(i["priority"]["rank"] >= 3 for i in hits.values())
        category = "use_soon" if urgent else "best_match" if score >= 0.5 else \
            "quick" if recipe["prep_time_minutes"] <= 15 else "idea"
        names = ", ".join(sorted({i["food_name"] for i in hits.values()})) or "fresh ingredients"
        out.append({**recipe, "category": category, "matched": sorted(hits),
                    "missing": [n for n in needed if n not in hits], "match_percent": round(100 * score),
                    "urgent": urgent, "reason": recipe["reason_template"].replace("{matched}", names)})
    out.sort(key=lambda r: (-r["urgent"], -r["match_percent"], r["prep_time_minutes"]))
    return out
