"""Startup assistant: LLM answers grounded in the user's analysis, with a rule-based answer when no LLM is available."""
import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from . import pipeline
from .knowledge import KB
from .llm import guard, router, tasks

SYSTEM = ("You are a friendly startup advisor inside the AI Startup Intelligence app. Answer in at most 150 words, in plain language. "
          "Use the EVIDENCE when it is relevant. Do not invent statistics, prices, company facts, links or sources. "
          "If a figure is not in the evidence, say how the user can find it. For legal, tax or investment matters suggest a qualified professional.")

_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True).fit([a + " " + b for a, b, _ in KB])
_kb = _vec.transform([(a + " ") * 3 + b for a, b, _ in KB])

INTENTS = [
    ("improve", r"\b(improv\w*|better|increase|raise|boost|strengthen|fix|next step|what should i do|suggest\w*|recommend\w*)\b"),
    ("competitors", r"\b(competitors?|competition|rivals?|alternatives?|similar (companies|startups))\b"),
    ("swot", r"\b(swot|strengths?|weakness(es)?|threats?)\b"),
    ("risk", r"\b(risks?|risky|dangers?|fail\w*)\b"),
    ("model", r"\b(business model|revenue model|monetis\w+|monetiz\w+|make money|earn|canvas)\b"),
    ("customers", r"\b(customers?|audience|segments?|users?|target)\b"),
    ("market", r"\b(market|trends?|demand|growth|industry)\b"),
    ("score", r"\b(score|feasib\w*|viab\w*|rating|points)\b"),
    ("summary", r"\b(summar\w+|overview|about my)\b"),
]


STOP = set("how do does did what is are the an to of for in on my our can should would could you me we it this that with and or tell about please find get give when where why who your have has need some any startup startups".split())



def kb_scores(q: str) -> np.ndarray:
    """Topic-word overlap decides, text similarity only breaks ties."""
    words = [w for w in re.findall(r"[a-z-]{2,}", q) if w not in STOP]
    cos = (_kb @ _vec.transform([" ".join(words)]).T).toarray().ravel()
    hits = np.array([sum(any(w == k or (len(w) > 3 and len(k) > 3 and w[:5] == k[:5]) for k in keys.split()) for w in words) for keys, _, _ in KB])
    return hits + cos * (hits > 0)


def _bul(xs):
    return "\n".join(f"- {x}" for x in xs)


def from_analysis(intent: str, a: dict) -> str | None:
    n, sc = a["narrative"], a["score"]
    if intent == "improve":
        return f"These changes would raise the score of {a['title']} most:\n" + _bul(f"{t['action']} (up to {t['max_gain']:g} points, {t['parameter'].lower()})" for t in sc["improvements"][:4])
    if intent == "competitors":
        act = [c for c in a["competitors"]["items"] if c["status"] != "Inactive"][:5]
        if not act:
            return "No close company was found in the dataset. That can mean a new niche, or simply that the dataset does not cover it."
        gaps = [g["term"] for g in a["competitors"]["gap"] if g["gap"]][:4]
        return "The closest companies in the dataset are:\n" + _bul(f"{c['name']} ({c['status'].lower()}): {c['one_liner']}" for c in act) + (f"\n\nFew of them mention {', '.join(gaps)}, so those points could set you apart." if gaps else "")
    if intent == "swot":
        return "\n\n".join(f"**{k.title()}**\n" + _bul(x["text"] for x in v[:3]) for k, v in a["swot"].items())
    if intent == "risk":
        r = sorted(a["risks"], key=lambda x: x["score"])[:3]
        return "The main risks to manage are:\n" + _bul(f"{x['name']} ({x['level'].lower()}): {x['why']} {x['action']}" for x in r)
    if intent == "model":
        return "Business models that fit best:\n" + _bul(f"{m['name']} (fit {m['fit']}%): {m['why']}" for m in a["business_models"][:3])
    if intent == "customers":
        return "Customer groups to consider:\n" + _bul(f"{s['name']} ({s['priority'].lower()}): needs include {', '.join(x.lower() for x in s['needs'])}" for s in a["segments"][:4])
    if intent == "market":
        return "What the data shows about your market:\n" + _bul(x["text"] for x in n["market_insights"][:4])
    if intent == "score":
        return sc["explanation"] + "\n" + _bul(f"{p['label']}: {p['score']:g}" for p in sc["parameters"])
    if intent == "summary":
        return n["summary"]


def looks_like_idea(t: str) -> bool:
    return len(t.split()) >= 14 and not t.strip().endswith("?") and bool(
        re.search(r"\b(app|platform|startup|business|service|marketplace|website|tool|product|system|we (are|want|will|plan)|i (am|want|will|plan)|idea)\b", t, re.I))


def reply(message: str, history: list[dict], analysis: dict | None, prefer: str | None = None) -> dict:
    idea = None
    if looks_like_idea(message):
        q = pipeline._plain({k: v for k, v in pipeline.quick(message).items() if k in ("profile", "score", "industry", "competitors")})
        p = q["profile"]
        idea = {"industry": q["industry"]["industry"], "score": q["score"]["overall"], "band": q["score"]["band"], "segments": [s["name"] for s in p["segments"]],
                "revenue_models": p["revenue_models"], "technologies": p["technologies"], "missing": p["missing"],
                "improvements": [t["action"] for t in q["score"]["improvements"][:3]], "description": message,
                "competitors": [c["name"] for c in q["competitors"]["items"] if c["status"] != "Inactive"][:3]}
    ev = tasks.evidence(analysis) if analysis else ""
    if idea:
        ev += (f"\nNew idea from the user: industry {idea['industry']}, first score {idea['score']:g} of 100 ({idea['band']}), customers {', '.join(idea['segments']) or 'not stated'}, "
               f"missing: {', '.join(idea['missing']) or 'nothing'}, close companies: {', '.join(idea['competitors']) or 'none'}")
    if router.available(prefer):
        sys_ = SYSTEM + (f"\n\nEVIDENCE\n{ev}" if ev else "")
        text, prov = router.call("assistant", sys_, history[-8:] + [{"role": "user", "content": message}], prefer=prefer)
        if text:
            known = guard.allowed_set(ev + " " + message + " " + " ".join(h["content"] for h in history[-8:] if h["role"] == "user"))
            bad = guard.unsupported(text, known)
            return {"text": text, "meta": {"type": "ai", "label": f"AI-generated: {prov.label}, {prov.model}", "unverified": bad[:6], "idea": idea}}
    return {"text": _rules(message, analysis, idea), "meta": {"type": "rules", "label": "Rule-based answer (no AI model used)", "unverified": [], "idea": idea}}


def _rules(message: str, a: dict | None, idea: dict | None) -> str:
    low = message.lower().strip()
    if idea:
        t = f"I read this as a {idea['industry']} idea" + (f" for {', '.join(s.lower() for s in idea['segments'][:2])}" if idea["segments"] else "") + f". A first check gives {idea['score']:g} out of 100 ({idea['band'].lower()})."
        if idea["missing"]:
            t += f" The description does not mention: {', '.join(m.lower() for m in idea['missing'])}."
        return t + "\n\nTo make it stronger:\n" + _bul(idea["improvements"]) + "\n\nRun the full analysis for competitors, SWOT and a report."
    if re.fullmatch(r"(hi|hello|hey|good (morning|evening|afternoon))\W*", low):
        return "Hello! Describe your startup idea in a few sentences, or ask me about pricing, customers, funding or competitors."
    if a:
        about_me = re.search(r"\b(my|our|this|the) ", low) or len(low.split()) <= 4
        for name, pat in INTENTS:
            if about_me and re.search(pat, low):
                return from_analysis(name, a)
    s = kb_scores(low)
    if s.max() >= 1:
        _, title, body = KB[int(s.argmax())]
        return f"**{title}**\n{body}"
    if a:
        for name, pat in INTENTS:
            if re.search(pat, low):
                return from_analysis(name, a)
    return ("I can't answer that without an AI model connected. I can help with testing an idea, pricing, first customers, funding, business models, market size and competitors. "
            "You can also describe your idea in a few sentences and I will check it. AI models are connected on the AI models page.")
