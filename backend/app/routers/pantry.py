from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db import PantryItem, Prediction, User, get_db
from backend.app.schemas import Outcome, PantryCreate
from backend.app.security import current_user
from backend.app.services.recipes import recommend
from backend.app.services.rules import estimate_expiry, impact, priority

router = APIRouter(prefix="/api", tags=["pantry"])


def serialise(item: PantryItem) -> dict:
    return {"id": item.id, "food_name": item.food_name, "source": item.source, "storage": item.storage,
            "purchase_date": item.purchase_date, "expiry_date": item.expiry_date,
            "freshness_label": item.freshness_label, "freshness_score": item.freshness_score,
            "confidence": item.confidence, "thumbnail": item.thumbnail, "details": item.details or {},
            "status": item.status, "saved_in_time": item.saved_in_time, "created_at": item.created_at,
            "resolved_at": item.resolved_at, "priority": priority(item.expiry_date, item.freshness_label)}


def user_items(db: Session, user: User, status: str | None = None) -> list[dict]:
    query = select(PantryItem).where(PantryItem.user_id == user.id).order_by(PantryItem.id.desc())
    if status:
        query = query.where(PantryItem.status == status)
    return [serialise(i) for i in db.scalars(query)]


def owned(db: Session, user: User, item_id: int) -> PantryItem:
    item = db.get(PantryItem, item_id)
    if not item or item.user_id != user.id:
        raise HTTPException(404, "Item not found.")
    return item


@router.get("/pantry")
def list_items(status: str | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return user_items(db, user, status)


@router.post("/pantry", status_code=201)
def add_item(body: PantryCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    purchased = date.today() - timedelta(days=body.days_since_purchase)
    expiry = body.expiry_date
    if expiry is None and body.source != "packaged":
        expiry = estimate_expiry(body.food_name, body.storage, purchased, body.freshness_label)
    data = body.model_dump(exclude={"days_since_purchase", "expiry_date", "prediction_id"})
    item = PantryItem(user_id=user.id, purchase_date=purchased, expiry_date=expiry, **data)
    db.add(item)
    if body.prediction_id:
        prediction = db.get(Prediction, body.prediction_id)
        if prediction and prediction.user_id == user.id and prediction.predicted_food != body.food_name:
            prediction.corrected_food = body.food_name
    db.commit()
    return serialise(item)


@router.post("/pantry/{item_id}/outcome")
def record_outcome(item_id: int, body: Outcome, user: User = Depends(current_user),
                   db: Session = Depends(get_db)):
    item = owned(db, user, item_id)
    if item.status != "active":
        raise HTTPException(409, "This item already has an outcome.")
    rank = priority(item.expiry_date, item.freshness_label)
    item.saved_in_time = body.outcome == "consumed" and rank["tier"] not in ("EXPIRED", "DISCARD")
    item.status, item.resolved_at = body.outcome, datetime.now()
    db.commit()
    return serialise(item)


@router.delete("/pantry/{item_id}", status_code=204)
def delete_item(item_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(owned(db, user, item_id))
    db.commit()


@router.get("/eat-first")
def eat_first(user: User = Depends(current_user), db: Session = Depends(get_db)):
    items = user_items(db, user, "active")
    return sorted(items, key=lambda i: (-i["priority"]["rank"], i["expiry_date"] or date.max))


@router.get("/notifications")
def notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    out = []
    for item in user_items(db, user, "active"):
        rank = item["priority"]
        if rank["rank"] >= 3:
            level = "critical" if rank["rank"] >= 4 else "soon"
            out.append({"item_id": item["id"], "food_name": item["food_name"], "level": level,
                        "message": rank["reason"], "badge": rank["badge"], "rank": rank["rank"]})
    return sorted(out, key=lambda n: -n["rank"])


@router.get("/recipes")
def recipes(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return recommend(user_items(db, user, "active"))


@router.get("/analytics")
def analytics(user: User = Depends(current_user), db: Session = Depends(get_db)):
    items = user_items(db, user)
    consumed = [i for i in items if i["status"] == "consumed"]
    wasted = [i for i in items if i["status"] == "wasted"]
    saved = [i for i in consumed if i["saved_in_time"]]
    totals = {"kg": 0.0, "co2_kg": 0.0, "water_l": 0.0}
    for item in saved:
        for key, value in impact(item["food_name"]).items():
            totals[key] += value
    active = [i for i in items if i["status"] == "active"]
    distribution = {}
    for item in active:
        label = item["freshness_label"] or "Not scanned"
        distribution[label] = distribution.get(label, 0) + 1
    daily = {}
    for item in consumed + wasted:
        day = item["resolved_at"].date().isoformat()
        daily.setdefault(day, {"consumed": 0, "wasted": 0})[item["status"]] += 1
    resolved = len(consumed) + len(wasted)
    return {"active": len(active), "consumed": len(consumed), "wasted": len(wasted), "saved": len(saved),
            "save_rate": round(100 * len(saved) / resolved) if resolved else 0,
            "kg": round(totals["kg"], 2), "co2_kg": round(totals["co2_kg"], 2),
            "water_l": round(totals["water_l"], 1), "distribution": distribution,
            "daily": dict(sorted(daily.items()))}
