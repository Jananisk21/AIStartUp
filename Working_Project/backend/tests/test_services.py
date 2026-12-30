import json

import httpx
import pytest

from app.services import live, market, nlp, scoring
from app.services.dataset import store
from app.services.llm import guard, router
from app.services.llm.providers import Provider, ProviderError

from .conftest import IDEA


def test_nlp_extracts_plan_elements():
    p = nlp.extract(IDEA)
    assert p["completeness"] == 100 and p["geographies"] == ["India"]
    assert p["segments"][0]["name"] == "Restaurants & food outlets" and "Subscription" in p["revenue_models"]
    assert "Artificial intelligence" in p["technologies"]


def test_nlp_reports_missing_parts():
    p = nlp.extract("I want to build an app that makes life better for everyone by using new technology in exciting ways.")
    assert {"Problem", "Target customer", "Revenue model", "Differentiator"} <= set(p["missing"])


def test_industry_counts_match_the_file():
    s = market.industry_stats("Fintech")
    d = store().df
    assert s["companies"] == int((d.industry == "Fintech").sum())
    y = next(t for t in s["trend"] if t["year"] == 2021)
    assert y["companies"] == int(((d.industry == "Fintech") & (d.year == 2021)).sum())


def test_market_size_needs_inputs():
    assert market.market_size("India", None, None, None, None)["tam"] is None
    m = market.market_size("India", 1, 10, None, 1200)
    assert m["tam"]["customers"] == round(m["population"] * .01) and m["som"] is None and m["missing"] == ["share you can win"]


def test_score_is_weighted_mean_and_unknown_is_skipped():
    c = lambda v, w: scoring._c("x", v, w, "r")
    r = scoring.aggregate({k: [c(.5, .5), c(None, .5)] for k in scoring.WEIGHTS})
    assert r["overall"] == 50 and r["coverage"] == 50
    assert abs(sum(scoring.WEIGHTS.values()) - 1) < 1e-9


def test_vague_idea_is_capped():
    from app.services import pipeline
    s = pipeline.quick("I want to build an app that makes life better for everyone by using new technology in exciting ways.")["score"]
    assert s["capped"] and s["overall"] == 44 and s["band"] == "High risk"


def test_ratio_score_shape():
    assert scoring.ratio_score(1) == .5 and scoring.ratio_score(2) > .7 and scoring.ratio_score(.5) < .3


EV = "Startup: MenuSense for restaurants\nScore: 69.2 of 100\nIndustry trend: 6.8% of new companies\nCompetitors: Kaso (Active)\nfood waste demand forecast mobile app"


@pytest.mark.parametrize("text,reason", [
    ("The food waste market for restaurants is worth $4.5 billion today.", "unsupported number"),
    ("Restaurants lose 23% of their food to waste every year.", "unsupported number"),
    ("The mobile app for restaurants competes with Zomato and Swiggy.", "unknown name"),
    ("Restaurants can read more about food waste at https://example.org/report today.", "unknown link"),
    ("The mobile app helps [customer name] reduce food waste in restaurants.", "placeholder"),
    ("Our team enjoys long walks on sunny beaches with friends.", "off topic"),
])
def test_guard_rejects(text, reason):
    ok, why = guard.check_text(text, EV, guard.allowed_set(EV))
    assert not ok and why.startswith(reason)


def test_guard_accepts_grounded_text():
    for t in ("The mobile app scores 69.2 because food waste is a clear problem for restaurants.", "Kaso already serves restaurants, so the demand forecast must stand out."):
        assert guard.check_text(t, EV, guard.allowed_set(EV)) == (True, "")


def test_guard_number_units():
    assert guard.numbers("₹1.5 crore and 20 lakh users")[0][0] == 1.5e7
    assert guard.unsupported("about 2,000,000 users", [2e6]) == []


def fake(handler, name="openai", kind="openai", model="m"):
    p = Provider(name, name.title(), kind, model, "https://api.test/v1", "k", True)
    p.transport = httpx.MockTransport(handler)
    return p


def test_openai_adapter():
    def h(r):
        b = json.loads(r.content)
        assert r.url.path == "/v1/chat/completions" and r.headers["authorization"] == "Bearer k" and b["messages"][0]["role"] == "system" and b["response_format"]["type"] == "json_object"
        return httpx.Response(200, json={"choices": [{"message": {"content": "{}"}}]})
    assert fake(h).generate("s", [{"role": "user", "content": "u"}], {"type": "object"}) == "{}"


def test_gemini_adapter():
    def h(r):
        b = json.loads(r.content)
        assert r.url.path == "/v1/models/m:generateContent" and r.headers["x-goog-api-key"] == "k" and [c["role"] for c in b["contents"]] == ["user", "model", "user"]
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "hel"}, {"text": "lo"}]}}]})
    m = [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}, {"role": "user", "content": "c"}]
    assert fake(h, "gemini", "gemini").generate("s", m) == "hello"


def test_anthropic_adapter():
    def h(r):
        b = json.loads(r.content)
        assert r.url.path == "/v1/messages" and r.headers["x-api-key"] == "k" and r.headers["anthropic-version"] and b["system"] == "s"
        return httpx.Response(200, json={"content": [{"type": "text", "text": "ok"}]})
    assert fake(h, "anthropic", "anthropic").generate("s", [{"role": "user", "content": "u"}]) == "ok"


def test_adapter_errors_are_reported():
    p = fake(lambda r: httpx.Response(429, json={"error": {"message": "quota"}}))
    with pytest.raises(ProviderError, match="429: quota"):
        p.generate("s", [])


@pytest.fixture()
def pool(client, monkeypatch):
    def use(**ps):
        monkeypatch.setattr(router, "_providers", ps)
        monkeypatch.setattr(router, "_down", {})
    return use


GOOD = {"summary": "The mobile app helps restaurants reduce food waste by predicting daily orders.", "bottom_line": "Restaurants need proof that the forecast reduces food waste."}


def test_fallback_to_second_provider(pool):
    pool(openai=fake(lambda r: httpx.Response(500, text="down")), gemini=fake(lambda r: httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(GOOD)}]}}]}), "gemini", "gemini"))
    v, p = router.call("summary", "s", [], {"type": "object"})
    assert v == GOOD and p.name == "gemini"
    assert [x.name for x in router.available()] == ["gemini"]  # the failed provider is paused


def test_ai_text_is_labelled_and_bad_sections_fall_back(client, auth, pool):
    def h(r):
        ask = json.loads(r.content)["messages"][1]["content"]
        out = GOOD if '"bottom_line"' in ask else {k: ["The global market is worth $900 billion."] for k in ("strengths", "weaknesses", "opportunities", "threats", "market_insights", "customer_needs", "recommendations")}
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(out)}}]})
    pool(openai=fake(h, model="test-model"))
    r = client.post("/api/analyses", headers=auth, json={"description": IDEA}).json()
    assert r["provenance"]["summary"]["type"] == "ai" and r["narrative"]["summary"] == GOOD["summary"]
    assert r["provenance"]["swot"]["type"] == "rules" and "900 billion" not in json.dumps({k: r[k] for k in ("swot", "narrative")})
    assert r["rejected"]["swot"][0]["reason"].startswith("unsupported number")


def test_no_provider_is_labelled_rules(analysis):
    assert {p["type"] for p in analysis["provenance"].values()} == {"rules"}


def test_chat_flags_unverified_numbers(client, auth, pool):
    pool(openai=fake(lambda r: httpx.Response(200, json={"choices": [{"message": {"content": "Expect 45% growth next year."}}]})))
    m = client.post("/api/chat", headers=auth, json={"message": "Will my market grow?"}).json()["message"]
    assert m["meta"]["type"] == "ai" and m["meta"]["unverified"] == ["45%"]


def test_live_data_parsing():
    def h(r):
        if "algolia" in r.url.host:
            return httpx.Response(200, json={"hits": [{"title": "Food waste startup", "url": None, "objectID": "1", "points": 5, "num_comments": 2, "created_at": "2026-01-02T00:00:00Z"}]})
        return httpx.Response(200, json=[{"page": 1}, [{"value": 7.123, "date": "2025"}]])
    d = live.fetch("food waste", "India", httpx.MockTransport(h))
    assert d["discussions"][0]["url"].endswith("id=1") and d["indicators"][0] == {"label": "GDP growth (annual %)", "value": 7.12, "year": "2025"} and not d["errors"]


def test_live_data_failure_is_reported_not_invented():
    def h(r):
        raise httpx.ConnectError("no network")
    d = live.fetch("x", "India", httpx.MockTransport(h))
    assert d["discussions"] is None and d["indicators"] is None and len(d["errors"]) == 2
