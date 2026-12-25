import base64
import io
import json
import time

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy.orm import Session

from backend.app.config import MAX_UPLOAD_BYTES
from backend.app.db import Prediction, User, get_db
from backend.app.security import current_user
from backend.app.services.rules import estimate_expiry, freshness_from_probability, priority
from ml.common import ARTIFACTS, FOODS
from ml.inference import VALIDATED_FRUITS, ModelsUnavailable, analyze_image

router = APIRouter(prefix="/api", tags=["deep learning"])


def read_image(upload: UploadFile) -> Image.Image:
    raw = upload.file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Image is larger than 8 MB.")
    try:
        return ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(400, "That file is not a readable image.")


def thumbnail(image: Image.Image) -> str:
    copy = image.copy()
    copy.thumbnail((360, 360))
    buf = io.BytesIO()
    copy.save(buf, "JPEG", quality=80)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


@router.post("/analyze")
def analyze(file: UploadFile = File(...), storage: str = Form("countertop"),
            days_since_purchase: int = Form(0, ge=0, le=365), food_override: str | None = Form(None),
            user: User = Depends(current_user), db: Session = Depends(get_db)):
    from datetime import date, timedelta

    image = read_image(file)
    start = time.perf_counter()
    try:
        result = analyze_image(image)
    except ModelsUnavailable as exc:
        raise HTTPException(503, str(exc))
    latency = int(1000 * (time.perf_counter() - start))

    food = food_override if food_override in FOODS else result["food"]
    label, score = freshness_from_probability(result["p_rotten"])
    expiry = rank = None
    if food:
        expiry = estimate_expiry(food, storage, date.today() - timedelta(days=days_since_purchase), label)
        rank = priority(expiry, label)

    record = Prediction(user_id=user.id, predicted_food=result["predictions"][0]["food"],
                        food_confidence=result["predictions"][0]["confidence"], p_rotten=result["p_rotten"],
                        corrected_food=food_override if food_override in FOODS else None, latency_ms=latency)
    db.add(record)
    db.commit()
    return {"prediction_id": record.id, "food": food, "predictions": result["predictions"],
            "freshness": {"label": label, "score": score, "p_rotten": result["p_rotten"],
                          "validated": food in VALIDATED_FRUITS},
            "expiry_date": expiry, "priority": rank, "heatmap": result["heatmap"],
            "thumbnail": thumbnail(image), "latency_ms": latency}


@router.get("/models")
def model_report():
    """Training and test metrics written by the training scripts."""
    def load(name):
        path = ARTIFACTS / name
        return json.loads(path.read_text()) if path.exists() else None

    return {"food": load("food_metrics.json"), "freshness": load("freshness_metrics.json"), "foods": FOODS}
