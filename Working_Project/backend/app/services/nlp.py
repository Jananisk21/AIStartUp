"""NLP stage: turns a free-text startup description into a structured profile."""
import re

import numpy as np

from . import lexicons as lx
from .dataset import store

GENERIC = set("""startup business idea company solution platform app apps product products service services users user people customers customer
want help helps using use used uses make makes build building built provide provides offer offers new way ways based need needs like get gets give
unlike generic existing connect connects suggest pay pays paying monthly month year yearly day daily per small large big better best easy simple allow allows
enable enables lets let create creates creating struggle struggling manually manual problem difficult hard time works work working many different available
want plan planning start starting first single also across within without instead charge fee free cost costs""".split())


def split_sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9₹$\"'])", text) if len(s.strip()) > 2]


def keyphrases(text: str, n: int = 12) -> list[dict]:
    """Rank uni/bi-grams by TF-IDF weight, with document frequencies learned from the company corpus."""
    st = store()
    row = st.vec.transform([text]).tocoo()
    names = _names()
    items = sorted(((names[j], float(v)) for j, v in zip(row.col, row.data)), key=lambda x: -x[1] * (1.35 if " " in x[0] else 1))
    out: list[dict] = []
    for term, w in items:
        words = term.split()
        if any(x in GENERIC for x in words) or len(term) < 3:
            continue
        if any(term in o["term"] or o["term"] in term for o in out):
            continue
        out.append({"term": term, "weight": round(w, 3)})
        if len(out) == n:
            break
    return out


_cache = {}


def _names():
    if "n" not in _cache:
        _cache["n"] = store().vec.get_feature_names_out()
    return _cache["n"]


def match_lexicon(text: str, lex: dict) -> list[tuple[str, int]]:
    low = text.lower()
    hits = []
    for name, spec in lex.items():
        pat = spec if isinstance(spec, str) else spec[0]
        n = len(re.findall(pat, low))
        if n:
            hits.append((name, n))
    return sorted(hits, key=lambda x: -x[1])


def classify_industry(text: str) -> list[dict]:
    st = store()
    p = st.clf.predict_proba(st.vec.transform([text]))[0]
    order = np.argsort(-p)
    return [{"industry": str(st.clf.classes_[i]), "probability": round(float(p[i]), 3)} for i in order[:3]]


def find_geographies(text: str) -> list[str]:
    st, low, found = store(), text.lower(), []
    for c in st.countries:
        if len(c) > 3 and re.search(rf"\b{re.escape(c.lower())}\b", low):
            found.append(c)
    for k, v in lx.CITY_COUNTRY.items():
        if v not in found and re.search(rf"(?<!\w){re.escape(k)}(?!\w)", low):
            found.append(v)
    if re.search(r"\b(global(ly)?|worldwide|international(ly)?)\b", low):
        found.append("Global")
    return found


def extract(text: str) -> dict:
    sents = split_sentences(text)
    pick = lambda cue, k=2: [s for s in sents if re.search(cue, s, re.I)][:k]
    problem, usp = pick(lx.PROBLEM_CUE), pick(lx.USP_CUE)
    solution = [s for s in pick(lx.SOLUTION_CUE, 4) if s not in problem][:2] or pick(lx.SOLUTION_CUE, 1)
    segs = match_lexicon(text, lx.SEGMENTS)
    if len(segs) > 1:
        segs = [s for s in segs if s[0] != "General consumers"]
    segments = [{"name": n, "mentions": c, "type": lx.SEGMENTS[n][1]} for n, c in segs[:5]]
    revenue = [n for n, _ in match_lexicon(text, lx.REVENUE_MODELS)]
    techs = [n for n, _ in match_lexicon(text, lx.TECHNOLOGIES)]
    delivery = [n for n, _ in match_lexicon(text, lx.DELIVERY)]
    # the most specific delivery type wins: it limits how fast the venture can scale
    main_delivery = next((d for d in lx.DELIVERY if d in delivery), "Not stated")
    money = re.findall(r"(?:₹|rs\.?\s?|inr\s?|\$|usd\s?|€|£)\s?\d[\d,.]*\s?(?:k|m|bn|lakhs?|crores?|million|billion)?", text, re.I)
    geo = find_geographies(text)
    checks = {
        "Problem": bool(problem), "Solution": bool(solution), "Target customer": bool(segments and segments[0]["name"] != "General consumers"),
        "Revenue model": bool(revenue), "Differentiator": bool(usp), "Geography": bool(geo),
    }
    return {
        "word_count": len(re.findall(r"\w+", text)), "sentences": len(sents),
        "industry_ranking": classify_industry(text), "keyphrases": keyphrases(text),
        "problem": problem, "solution": solution, "differentiator": usp,
        "segments": segments, "revenue_models": revenue, "technologies": techs,
        "delivery": main_delivery, "geographies": geo, "money_mentions": [m.strip() for m in money][:5],
        "completeness": round(100 * sum(checks.values()) / len(checks)), "checks": checks,
        "missing": [k for k, v in checks.items() if not v],
    }
