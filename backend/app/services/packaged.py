"""Barcode decoding (OpenCV), Open Food Facts lookup and label OCR (Tesseract, optional)."""
import re
from datetime import date

import httpx
import numpy as np
from PIL import Image

MONTHS = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}


def decode_barcode(image: Image.Image) -> str | None:
    import cv2

    ok, values, *_ = cv2.barcode.BarcodeDetector().detectAndDecodeWithType(np.asarray(image)[:, :, ::-1])
    return next((v for v in values if v), None) if ok else None


def lookup_barcode(code: str) -> dict | None:
    """Raises httpx.HTTPError when Open Food Facts cannot be reached."""
    r = httpx.get(f"https://world.openfoodfacts.org/api/v2/product/{code}.json", timeout=12,
                  headers={"User-Agent": "FoodFreshAI/2.0"})
    if r.status_code == 404:
        return None
    r.raise_for_status()
    data = r.json()
    if data.get("status") != 1:
        return None
    p, n = data["product"], data["product"].get("nutriments", {})
    return {"barcode": code, "product_name": p.get("product_name") or "Unknown product",
            "brand": p.get("brands", ""), "ingredients": p.get("ingredients_text", ""),
            "nutrition": {"calories": n.get("energy-kcal_100g"), "protein": n.get("proteins_100g"),
                          "carbs": n.get("carbohydrates_100g"), "fat": n.get("fat_100g")}}


def find_dates(text: str) -> list[str]:
    found = set()
    patterns = [(r"\b(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2,4})\b", "dmy"),
                (r"\b(\d{4})[/\-.](\d{1,2})[/\-.](\d{1,2})\b", "ymd"),
                (r"\b(\d{1,2})[\s\-]([A-Za-z]{3})[A-Za-z]*[\s\-,]*(\d{2,4})\b", "dMy")]
    for pattern, order in patterns:
        for a, b, c in re.findall(pattern, text):
            try:
                if order == "ymd":
                    y, m, d = int(a), int(b), int(c)
                else:
                    d, m, y = int(a), MONTHS[b.lower()] if order == "dMy" else int(b), int(c)
                found.add(date(y + 2000 if y < 100 else y, m, d).isoformat())
            except (ValueError, KeyError):
                pass
    return sorted(found)


def read_label(image: Image.Image) -> dict:
    import pytesseract

    text = pytesseract.image_to_string(image)
    return {"text": text.strip(), "dates": find_dates(text)}
