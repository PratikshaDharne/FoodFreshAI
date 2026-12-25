"""Transparent (non-ML) rules: shelf life, Eat-First priority and environmental impact."""
import math
from datetime import date, timedelta

# Reference quality days: (countertop, refrigerated)
REFERENCE_DAYS = {
    "apple": (7, 15), "avocado": (5, 7), "banana": (5, 7), "carrot": (7, 15), "cauliflower": (3, 7),
    "cherry": (3, 7), "corn": (3, 7), "cucumber": (5, 7), "eggplant": (5, 7), "grape": (5, 7),
    "guava": (3, 7), "kiwi": (5, 10), "lemon": (7, 15), "mango": (5, 7), "mushroom": (2, 7),
    "onion": (7, 15), "orange": (7, 15), "papaya": (3, 7), "peach": (3, 7), "pear": (5, 7),
    "pepper": (5, 7), "pineapple": (5, 7), "plum": (3, 7), "pomegranate": (7, 15), "potato": (7, 15),
    "strawberry": (2, 5), "tomato": (5, 7), "watermelon": (5, 7), "spinach": (2, 5), "bread": (5, 5),
}
DEFAULT_DAYS = (4, 7)

# food: (kg per item, kg CO2e per kg, litres water per kg). Poore & Nemecek 2018 / FAO style benchmarks.
IMPACT = {
    "apple": (0.18, 0.43, 822), "banana": (0.12, 0.86, 790), "mango": (0.25, 1.15, 1800),
    "orange": (0.15, 0.39, 560), "strawberry": (0.25, 1.40, 320), "tomato": (0.12, 1.42, 214),
    "potato": (0.20, 0.46, 287), "onion": (0.15, 0.40, 272), "spinach": (0.20, 0.53, 290),
    "carrot": (0.10, 0.37, 257), "cucumber": (0.20, 0.90, 353), "bread": (0.25, 1.25, 1608),
}
DEFAULT_IMPACT = (0.18, 0.55, 350)


def freshness_from_probability(p_rotten: float) -> tuple[str, float]:
    label = "Fresh" if p_rotten < 0.2 else "Semi-Fresh" if p_rotten < 0.6 else "Rotten"
    return label, round(100 * (1 - p_rotten), 1)


def estimate_expiry(food: str, storage: str, purchased: date, label: str | None) -> date:
    counter, fridge = REFERENCE_DAYS.get(food.lower(), DEFAULT_DAYS)
    reference = fridge if storage == "refrigerated" else counter
    expiry = purchased + timedelta(days=reference)
    today = date.today()
    if label == "Rotten":
        return min(expiry, today)
    if label == "Semi-Fresh":
        return min(expiry, today + timedelta(days=max(1, math.ceil(reference * 0.25))))
    return expiry


def priority(expiry: date | None, label: str | None) -> dict:
    if label == "Rotten":
        return {"tier": "DISCARD", "rank": 5, "days_left": 0, "badge": "⛔ Do Not Eat",
                "reason": "The model sees signs of spoilage. Inspect it and discard if in doubt."}
    if expiry is None:
        return {"tier": "UNKNOWN", "rank": 0, "days_left": None, "badge": "⚪ No Date",
                "reason": "Add an expiry date to rank this item."}
    days = (expiry - date.today()).days
    if days < 0:
        return {"tier": "EXPIRED", "rank": 4.5, "days_left": days, "badge": "⛔ Past Date",
                "reason": f"Passed its estimated quality window {-days} day(s) ago."}
    if days <= 1 or label == "Semi-Fresh" and days <= 2:
        tier, rank, badge = "VERY_HIGH", 4, "🔴 Eat First"
    elif days <= 2:
        tier, rank, badge = "HIGH", 3, "🟠 Eat Soon"
    elif days <= 5:
        tier, rank, badge = "MEDIUM", 2, "🟡 Next Up"
    else:
        tier, rank, badge = "LOW", 1, "🟢 Can Wait"
    return {"tier": tier, "rank": rank, "days_left": days, "badge": badge,
            "reason": f"About {days} day(s) of estimated quality left."}


def impact(food: str) -> dict:
    name = food.lower()
    kg, co2, water = next((v for k, v in IMPACT.items() if k in name), DEFAULT_IMPACT)
    return {"kg": kg, "co2_kg": kg * co2, "water_l": kg * water}
