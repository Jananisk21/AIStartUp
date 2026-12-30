"""End-to-end analysis: NLP -> market -> competitors -> score -> insights -> LLM enrichment."""
import time

import numpy as np

from . import competitors, insights, market, nlp, scoring
from .dataset import INDUSTRIES
from .llm import tasks


def _evidence(text, title, industry, inp):
    profile = nlp.extract(text)
    predicted = profile["industry_ranking"][0]
    chosen = industry if industry in INDUSTRIES else predicted["industry"]
    ind = market.industry_stats(chosen)
    nb = market.neighbourhood(text)
    comp = competitors.find(text, profile)
    sc = scoring.aggregate(scoring.components(text, profile, ind, nb, comp, inp))
    return {"title": title, "description": text, "profile": profile, "industry": ind, "industry_source": "user" if industry in INDUSTRIES else "classifier",
            "neighbourhood": nb, "competitors": comp, "score": sc}


def quick(text: str, industry=None, inp=None) -> dict:
    """Profile and score only. Used by the assistant and the opportunity finder."""
    return _evidence(text, "", industry, inp or {})


def run(text: str, title: str, industry: str | None, inp: dict, prefer_llm: str | None = None, use_llm: bool = True) -> dict:
    t = {}
    t0 = time.perf_counter()
    ctx = _evidence(text, title, industry, inp)
    nb = ctx["neighbourhood"]
    idx = nb.pop("_idx"); nb.pop("_sim")
    ctx["rising"] = market.rising_tags(ctx["industry"]["industry"])
    ctx["segments"] = market.customer_segments(ctx["profile"], idx)
    ctx["niches"] = market.niches(idx)
    ctx["problems"] = market.problem_sentences(idx)
    country = inp.get("country") or next((g for g in ctx["profile"]["geographies"] if g != "Global"), None)
    ctx["country"] = country
    ctx["macro"] = market.macro(country) if country else None
    ctx["market_size"] = market.market_size(country, inp.get("target_pct"), inp.get("reach_pct"), inp.get("share_pct"), (inp.get("price_monthly") or 0) * 12 or None, inp.get("target_count"))
    ctx["business_models"] = insights.business_models(ctx["profile"])
    ctx["financials"] = insights.financials(inp)
    ctx["swot"] = insights.swot(ctx)
    ctx["risks"] = insights.risks(ctx)
    ctx["canvas"] = insights.canvas(ctx)
    ctx["action_plan"] = insights.action_plan(ctx)
    ctx["narrative"] = insights.narrative(ctx)
    t["analysis_ms"] = round((time.perf_counter() - t0) * 1000)
    t1 = time.perf_counter()
    tasks.enrich(ctx, prefer_llm if use_llm else "none")
    t["llm_ms"] = round((time.perf_counter() - t1) * 1000)
    ctx["timing"] = t
    return _plain(ctx)


def _plain(o):
    if isinstance(o, dict): return {str(k): _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [_plain(v) for v in o]
    if isinstance(o, np.generic): o = o.item()
    if isinstance(o, float) and o != o: return None
    return o
