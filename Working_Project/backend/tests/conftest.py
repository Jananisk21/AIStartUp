import os
import tempfile

# tests never touch the real database, keys or network
os.environ.update(VAR_DIR=os.environ.get("TEST_VAR_DIR") or tempfile.mkdtemp(prefix="asi_test_"), LIVE_DATA_ENABLED="true", LOCAL_LLM_ENABLED="false", OLLAMA_BASE_URL="")
if os.environ.get("TEST_DATABASE_URL"):
    os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
else:
    os.environ["DATABASE_URL"] = ""
for k in ("OPENAI_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY", "GROQ_API_KEY"):
    os.environ[k] = ""

import pytest
from fastapi.testclient import TestClient

IDEA = ("Small restaurants in India struggle with food waste because they cannot forecast demand and order ingredients manually. We are building a mobile app that uses AI "
        "to predict daily orders and suggest purchase quantities. Unlike generic inventory tools, it works in local languages. Restaurants pay a monthly subscription of ₹999.")


@pytest.fixture(scope="session")
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def auth(client):
    return {"Authorization": "Bearer " + client.post("/api/auth/guest").json()["token"]}


@pytest.fixture()
def analysis(client, auth):
    r = client.post("/api/analyses", headers=auth, json={"title": "MenuSense", "description": IDEA, "inputs": {"country": "India"}})
    assert r.status_code == 201, r.text
    return r.json()
