from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

Storage = Literal["countertop", "refrigerated", "pantry", "freezer"]


class Register(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=190)
    password: str = Field(min_length=8, max_length=72)


class Login(BaseModel):
    email: str
    password: str


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(None, min_length=2, max_length=120)
    avatar_id: str | None = Field(None, max_length=60)
    settings: dict | None = None


class PantryCreate(BaseModel):
    food_name: str = Field(min_length=1, max_length=160)
    source: Literal["scan", "packaged", "manual"] = "manual"
    storage: Storage = "countertop"
    days_since_purchase: int = Field(0, ge=0, le=365)
    expiry_date: date | None = None
    freshness_label: Literal["Fresh", "Semi-Fresh", "Rotten"] | None = None
    freshness_score: float | None = None
    confidence: float | None = None
    thumbnail: str | None = Field(None, max_length=400_000)
    prediction_id: int | None = None
    details: dict = {}


class Outcome(BaseModel):
    outcome: Literal["consumed", "wasted"]


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
