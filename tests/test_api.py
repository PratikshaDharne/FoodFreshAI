"""API tests. They use a throwaway SQLite file unless TEST_DATABASE_URL points at a MySQL test database."""
import io
import os
import tempfile
import uuid
from datetime import date, timedelta

os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db")
os.environ["JWT_SECRET"] = "test-secret-test-secret-test-secret"
os.environ["GROQ_API_KEY"] = ""

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from backend.app.main import app
from backend.app.services import packaged, rules
from ml.common import ARTIFACTS, source_id


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def account(client):
    email = f"{uuid.uuid4().hex[:10]}@example.com"
    r = client.post("/api/auth/register", json={"full_name": "Test Chef", "email": email, "password": "password123"})
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['token']}"}, email


def test_auth(client):
    headers, email = account(client)
    assert client.get("/api/auth/me", headers=headers).json()["email"] == email
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/login", json={"email": email, "password": "wrong-password"}).status_code == 401


def test_pantry_flow_and_isolation(client):
    mine, _ = account(client)
    other, _ = account(client)
    item = client.post("/api/pantry", headers=mine, json={
        "food_name": "Banana", "days_since_purchase": 4, "storage": "countertop"}).json()
    assert item["priority"]["tier"] in ("VERY_HIGH", "HIGH")
    assert client.get("/api/pantry", headers=other).json() == []
    assert client.delete(f"/api/pantry/{item['id']}", headers=other).status_code == 404
    assert client.get("/api/notifications", headers=mine).json()
    assert client.get("/api/recipes", headers=mine).json()[0]["matched"] == ["banana"]
    client.post(f"/api/pantry/{item['id']}/outcome", headers=mine, json={"outcome": "consumed"})
    again = client.post(f"/api/pantry/{item['id']}/outcome", headers=mine, json={"outcome": "wasted"})
    assert again.status_code == 409
    stats = client.get("/api/analytics", headers=mine).json()
    assert stats["saved"] == 1 and stats["co2_kg"] > 0


def test_chat_and_bad_upload(client):
    headers, _ = account(client)
    reply = client.post("/api/chat", headers=headers, json={"message": "How do I store apples?"}).json()["reply"]
    assert "Refrigerate apples" in reply
    r = client.post("/api/analyze", headers=headers, files={"file": ("x.jpg", b"not an image")})
    assert r.status_code == 400


@pytest.mark.skipif(not (ARTIFACTS / "food_resnet18.pt").exists(), reason="models not trained")
def test_both_models_run(client):
    headers, _ = account(client)
    buf = io.BytesIO()
    Image.new("RGB", (300, 300), (200, 40, 30)).save(buf, "JPEG")
    r = client.post("/api/analyze", headers=headers, files={"file": ("a.jpg", buf.getvalue())})
    assert r.status_code == 200, r.text
    body = r.json()
    assert 0 <= body["freshness"]["p_rotten"] <= 1 and len(body["predictions"]) == 3
    assert body["heatmap"].startswith("data:image/jpeg")


def test_rules_and_helpers():
    today = date.today()
    assert rules.estimate_expiry("Apple", "refrigerated", today, "Fresh") == today + timedelta(days=15)
    assert rules.estimate_expiry("Apple", "refrigerated", today, "Rotten") == today
    assert rules.priority(today, "Rotten")["tier"] == "DISCARD"
    assert packaged.find_dates("EXP 05/03/2027") == ["2027-03-05"]
    assert source_id("rotated_by_15_Screen Shot 1.png") == source_id("saltandpepper_Screen Shot 1.png")
