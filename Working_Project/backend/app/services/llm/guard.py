"""Grounding gate: checks LLM output against the evidence before anything reaches the user."""
import json
import re

NUM = re.compile(r"(?<![\w.])(?P<cur>[$₹€£]|rs\.?\s?|usd\s?|inr\s?)?(?P<n>\d[\d,]*(?:\.\d+)?)\s?(?P<u>%|percent\b|k\b|thousand\b|m\b|mn\b|million\b|b\b|bn\b|billion\b|t\b|tn\b|trillion\b|lakhs?\b|crores?\b|x\b)?", re.I)
MULT = {"k": 1e3, "thousand": 1e3, "m": 1e6, "mn": 1e6, "million": 1e6, "b": 1e9, "bn": 1e9, "billion": 1e9, "t": 1e12, "tn": 1e12, "trillion": 1e12, "lakh": 1e5, "crore": 1e7}
URL = re.compile(r"https?://\S+|www\.\S+", re.I)
PLACEHOLDER = re.compile(r"(\[[^\]]{2,}\]|lorem ipsum|as an ai\b|insert \w+ here)", re.I)


def numbers(text: str) -> list[tuple[float, bool, str]]:
    """(value, has currency/percent/scale unit, literal)"""
    out = []
    for m in NUM.finditer(text):
        try:
            v = float(m["n"].replace(",", "").rstrip("."))
        except ValueError:
            continue
        u = (m["u"] or "").lower().rstrip("s")
        out.append((v * MULT.get(u, 1), bool(m["cur"] or m["u"]), m.group(0).strip()))
    return out


def allowed_set(evidence: str) -> list[float]:
    return [v for v, _, _ in numbers(evidence)]


def unsupported(text: str, allowed: list[float]) -> list[str]:
    bad = []
    for v, unit, lit in numbers(text):
        if not unit and v <= 12 and v == int(v):  # small counts such as "3 steps" are not market figures
            continue
        if any(abs(v - a) <= max(0.005 * abs(a), 0.051 if unit else 0) or (v == round(a) and abs(a) >= 10) for a in allowed):
            continue
        bad.append(lit)
    return bad


def parse_json(text: str):
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    try:
        return json.loads(text)
    except ValueError:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except ValueError:
                pass
    return None


WORD = re.compile(r"[a-z]{4,}")
COMMON = set("this that with from they their have will your which what when into more than also such these those other about only some very been were would could should there where while each most many much make help idea startup business company market customers product service".split())


def on_topic(text: str, evidence_words: set[str], need: int = 2) -> bool:
    return len({w for w in WORD.findall(text.lower()) if w not in COMMON} & evidence_words) >= need


OK_NAMES = set("ai ml mvp swot api apis saas b2b b2c roi kpi kpis crm iot llm llms ux ui faq i we our you your they the a an this it if in on for to and or but by with as at use start focus".split())
LABEL = re.compile(r"\b(strengths?|weaknesses|opportunit(?:y|ies)|threats?|recommendations?|insights?)\s*[:/]", re.I)


def unknown_names(text: str, evidence_low: str) -> list[str]:
    """Capitalised words inside a sentence that the evidence never mentions: invented companies, places, events."""
    out = []
    for sent in re.split(r"(?<=[.!?:;])\s+", text):
        for w in re.findall(r"[A-Za-z][\w&'-]*", sent)[1:]:
            base = re.sub(r"('s|s)$", "", w.lower())
            if w[0].isupper() and w.lower() not in OK_NAMES and base not in OK_NAMES and base not in evidence_low:
                out.append(w)
    return out


def clean(text: str) -> str:
    """Remove stray punctuation and a leading section label that small models often add."""
    t = re.sub(r"\s+", " ", text).strip().strip(",;:-*• ")
    t = re.sub(r"^(strengths?|weaknesses|opportunities|threats)\s*:\s*", "", t, flags=re.I)
    return t[:1].upper() + t[1:]


def check_text(text: str, evidence: str, allowed: list[float]) -> tuple[bool, str]:
    t = (text or "").strip()
    if len(t) < 15:
        return False, "too short"
    if PLACEHOLDER.search(t):
        return False, "placeholder"
    for u in URL.findall(t):
        if u.rstrip(".,)") not in evidence:
            return False, "unknown link"
    bad = unsupported(t, allowed)
    if bad:
        return False, "unsupported number: " + ", ".join(bad[:3])
    if LABEL.search(t):
        return False, "mixed section labels"
    names = unknown_names(t, evidence.lower())
    if names:
        return False, "unknown name: " + ", ".join(names[:3])
    if len(t.split()) < 5:
        return False, "too short"
    if not on_topic(t, set(WORD.findall(evidence.lower()))):
        return False, "off topic"
    return True, ""


def filter_items(items, evidence: str, seen: set | None = None) -> tuple[list[str], list[dict]]:
    """Split generated statements into kept and rejected (with the reason)."""
    allowed, kept, rejected, seen = allowed_set(evidence), [], [], seen if seen is not None else set()
    for x in items or []:
        t = clean(str(x.get("text", "") if isinstance(x, dict) else x))
        key = re.sub(r"\W+", "", t.lower())[:80]
        ok, why = check_text(t, evidence, allowed)
        if ok and key in seen:
            ok, why = False, "duplicate"
        seen.add(key)
        (kept.append(t) if ok else rejected.append({"text": t[:200], "reason": why}))
    return kept, rejected
