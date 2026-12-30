import uuid

from .conftest import IDEA


def test_health(client):
    d = client.get("/api/health").json()
    assert d["status"] == "ok" and d["companies"] > 6000


def test_register_login_and_duplicate(client):
    b = {"name": "Asha", "email": f"{uuid.uuid4().hex}@example.com", "password": "secret-pass"}
    assert client.post("/api/auth/register", json=b).status_code == 201
    assert client.post("/api/auth/register", json=b).status_code == 409
    assert client.post("/api/auth/login", json={**b, "password": "wrong-pass"}).status_code == 401
    t = client.post("/api/auth/login", json=b).json()["token"]
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {t}"}).json()["user"]["name"] == "Asha"


def test_password_is_hashed(client):
    from sqlalchemy import select
    from app.db import SessionLocal
    from app.models import User
    e = f"{uuid.uuid4().hex}@example.com"
    client.post("/api/auth/register", json={"name": "A", "email": e, "password": "plain-secret"})
    with SessionLocal() as db:
        h = db.scalar(select(User).where(User.email == e)).password_hash
    assert h.startswith("scrypt$") and "plain-secret" not in h


def test_weak_password_and_bad_email(client):
    assert client.post("/api/auth/register", json={"name": "A", "email": "a@b.co", "password": "short"}).status_code == 422
    assert client.post("/api/auth/register", json={"name": "A", "email": "nope", "password": "long-enough"}).status_code == 422


def test_requires_sign_in(client):
    assert client.get("/api/analyses").status_code == 401
    assert client.get("/api/analyses", headers={"Authorization": "Bearer bad"}).status_code == 401


def test_analysis_has_every_section(analysis):
    for k in ("profile", "industry", "neighbourhood", "competitors", "score", "swot", "risks", "segments", "business_models", "canvas", "action_plan", "narrative", "provenance", "financials", "market_size"):
        assert analysis[k], k
    assert len(analysis["score"]["parameters"]) == 6
    assert 0 <= analysis["score"]["overall"] <= 100
    assert all(analysis["swot"][k] for k in ("strengths", "weaknesses", "opportunities", "threats"))


def test_analysis_is_stored_in_tables(client, analysis):
    from sqlalchemy import func, select
    from app.db import SessionLocal
    from app.models import Competitor, FeasibilityScore
    with SessionLocal() as db:
        n = db.scalar(select(func.count(Competitor.id)).where(Competitor.analysis_id == analysis["id"]))
        m = db.scalar(select(func.count(FeasibilityScore.id)).where(FeasibilityScore.analysis_id == analysis["id"]))
    assert n == len(analysis["competitors"]["items"]) and m == 6


def test_input_validation(client, auth):
    p = lambda **k: client.post("/api/analyses", headers=auth, json={"description": IDEA, **k}).status_code
    assert client.post("/api/analyses", headers=auth, json={"description": "too short"}).status_code == 422
    assert client.post("/api/analyses", headers=auth, json={"description": "1234 5678 " * 10}).status_code == 422
    assert p(description="x " * 1500) == 422
    assert p(industry="Nonsense") == 422
    assert p(inputs={"budget": -5}) == 422


def test_users_cannot_see_each_other(client, analysis):
    other = {"Authorization": "Bearer " + client.post("/api/auth/guest").json()["token"]}
    u = f"/api/analyses/{analysis['id']}"
    assert client.get(u, headers=other).status_code == 404
    assert client.delete(u, headers=other).status_code == 404
    assert client.get(u + "/report.pdf", headers=other).status_code == 404
    assert client.post("/api/chat", headers=other, json={"message": "hi", "analysis_id": analysis["id"]}).status_code == 404


def test_update_changes_score_and_market_size(client, auth, analysis):
    r = client.patch(f"/api/analyses/{analysis['id']}", headers=auth, json={"inputs": {"budget": 1_800_000, "monthly_cost": 100_000, "price_monthly": 999, "customers_year1": 300, "target_count": 500_000, "reach_pct": 20, "share_pct": 5}}).json()
    fin = next(p for p in r["score"]["parameters"] if p["key"] == "financial")
    assert fin["coverage"] == 1.0
    assert r["inputs"]["country"] == "India"  # a partial update keeps earlier values
    assert r["market_size"]["som"] == {"customers": 5000, "value": 59_940_000}
    assert r["financials"]["runway_months"] == 18 and r["financials"]["break_even_customers"] == 101


def test_rename_keeps_result(client, auth, analysis):
    r = client.patch(f"/api/analyses/{analysis['id']}", headers=auth, json={"title": "New name"}).json()
    assert r["title"] == "New name" and r["score"] == analysis["score"]


def test_reweight(client, auth, analysis):
    u = f"/api/analyses/{analysis['id']}/reweight"
    only = {k: 0 for k in ("market_demand", "competition", "financial", "technical", "risk")}
    r = client.post(u, headers=auth, json={"weights": {**only, "scalability": 1}}).json()
    assert r["overall"] == next(p["score"] for p in analysis["score"]["parameters"] if p["key"] == "scalability")
    assert client.post(u, headers=auth, json={"weights": {**only, "scalability": 0}}).status_code == 422


def test_pdf_report(client, auth, analysis):
    r = client.get(f"/api/analyses/{analysis['id']}/report.pdf", headers=auth)
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF") and len(r.content) > 30_000
    assert 'filename="MenuSense_report.pdf"' in r.headers["content-disposition"]


def test_pdf_escapes_markup(client, auth):
    r = client.post("/api/analyses", headers=auth, json={"title": "<b>A & B</b>", "description": "We build a <para> tool & app for small shops that struggle with stock. " + IDEA}).json()
    assert client.get(f"/api/analyses/{r['id']}/report.pdf", headers=auth).status_code == 200


def test_delete_cascades(client, auth, analysis):
    from sqlalchemy import func, select
    from app.db import SessionLocal
    from app.models import Competitor
    assert client.delete(f"/api/analyses/{analysis['id']}", headers=auth).status_code == 204
    assert client.get(f"/api/analyses/{analysis['id']}", headers=auth).status_code == 404
    with SessionLocal() as db:
        assert db.scalar(select(func.count(Competitor.id)).where(Competitor.analysis_id == analysis["id"])) == 0


def test_discovery_every_industry(client, auth):
    for ind in client.get("/api/meta").json()["industries"]:
        r = client.post("/api/discover", headers=auth, json={"industry": ind}).json()
        assert r["opportunities"], ind
        for o in r["opportunities"]:
            assert 0 <= o["score"] <= 100 and o["audience"] and o["description"]
    assert client.post("/api/discover", headers=auth, json={"industry": "Nope"}).status_code == 422


def test_discovery_audience_filter(client, auth):
    r = client.post("/api/discover", headers=auth, json={"industry": "Consumer", "audience": "B2C"}).json()
    assert {o["audience_type"] for o in r["opportunities"]} == {"B2C"}


def test_chat_general_idea_and_context(client, auth, analysis):
    a = client.post("/api/chat", headers=auth, json={"message": "How do I set a price?"}).json()
    assert "price" in a["message"]["content"].lower() and a["message"]["meta"]["type"] == "rules"
    b = client.post("/api/chat", headers=auth, json={"message": "Who are my competitors?", "analysis_id": analysis["id"]}).json()
    assert analysis["competitors"]["items"][0]["name"] in b["message"]["content"]
    c = client.post("/api/chat", headers=auth, json={"message": IDEA}).json()
    assert c["message"]["meta"]["idea"]["score"] > 0
    assert len(client.get(f"/api/chats/{a['session_id']}", headers=auth).json()["messages"]) == 2


def test_company_search(client, auth):
    r = client.get("/api/companies/search?q=stripe.com", headers=auth).json()
    assert r[0]["name"] == "Stripe" and r[0]["exact"]
