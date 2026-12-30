"""Startup opportunity discovery for users who have no idea yet."""
import re

from . import lexicons as lx, market, pipeline
from .dataset import RECENT, store
from .llm import guard, router

HORIZONTAL = {"B2B", "SaaS", "Consumer", "Enterprise", "Enterprise Software", "Marketplace", "Fintech", "Healthcare", "Education", "Generative AI", "AI", "Hard Tech", "Hardware",
              "Real Estate", "Machine Learning", "API", "Artificial Intelligence", "Industrial", "Infrastructure", "Health Tech", "Government", "Finance", "Productivity", "Automation", "SMB"}
FORM = {"B2B": ("software tool", "a monthly subscription"), "B2C": ("mobile app", "a free plan with paid premium features")}


# customer groups that make sense as a first market in each industry
FIT = {
    "B2B": ["Small businesses", "Developers", "Sales & marketing teams", "HR & recruiters", "Finance teams", "Lawyers & legal teams", "Logistics & fleets", "Retailers & online sellers", "Restaurants & food outlets", "Manufacturers", "Freelancers & creators", "Working professionals"],
    "Consumer": ["Students", "Parents & families", "Freelancers & creators", "Travellers & commuters", "Fitness & wellness users", "Gamers", "Restaurants & food outlets", "Retailers & online sellers", "Working professionals", "Farmers"],
    "Education": ["Students", "Teachers & schools", "Parents & families", "Working professionals", "HR & recruiters"],
    "Fintech": ["Small businesses", "Banks & lenders", "Finance teams", "Freelancers & creators", "Students", "Working professionals", "Retailers & online sellers", "Developers", "Property & construction"],
    "Government": ["Government & NGOs", "Teachers & schools", "Small businesses", "Lawyers & legal teams", "Property & construction", "Logistics & fleets"],
    "Healthcare": ["Patients", "Doctors & clinics", "Parents & families", "Fitness & wellness users", "Working professionals"],
    "Industrials": ["Manufacturers", "Logistics & fleets", "Property & construction", "Farmers", "Government & NGOs"],
    "Real Estate and Construction": ["Property & construction", "Banks & lenders", "Small businesses", "Travellers & commuters", "Students"],
}


def discover(industry: str, audience: str | None = None, interest: str = "", country: str | None = None, n: int = 6, prefer: str | None = None) -> dict:
    st = store()
    d = st.df[st.df.industry == industry]
    recent = d[d.year.between(*RECENT)]
    tags = [t for t in market.rising_tags(industry, 40, 5) if t["tag"] not in HORIZONTAL]
    seen = set()  # "Biotech" and "Biotechnology" are the same theme
    tags = [t for t in tags if not (t["tag"].lower()[:7] in seen or seen.add(t["tag"].lower()[:7]))]
    if len(tags) < 4:
        tags += [t for t in market.rising_tags(industry, 40, 2) if t["tag"] not in HORIZONTAL and t["tag"] not in {x["tag"] for x in tags}]
    if interest.strip():
        q = st.vec.transform([interest])
        rel = {t["tag"]: float((st.vec.transform([t["tag"] + " " + " ".join(recent[recent.taglist.map(lambda x: t["tag"] in x)].one_liner)]) @ q.T).toarray()[0, 0]) for t in tags}
        tags.sort(key=lambda t: -(rel[t["tag"]] * 10 + min(t["lift"], 3) / 10))
    segs = [x for x in FIT[industry] if audience in (None, "", "Any") or lx.SEGMENTS[x][1] == audience]
    out, used_seg, used_prob, used_pair = [], {}, set(), set()
    in_ind = (st.df.industry == industry).values
    order = lambda t: st.top(f"{t} {interest}", 400, mask=in_ind & st.df.taglist.map(lambda x: t in x).values)[0]
    # the second pass adds another customer group for the strongest themes, the third no longer needs a quoted problem
    for k, t in enumerate(tags[:16] + tags[:8] + tags[:8]):
        if len(out) == n:
            break
        rows = order(t["tag"])
        pick = None
        # anchor every concept on a problem that a real company in this theme describes for this customer group
        for prob in market.problem_sentences(rows, 60):
            if not prob["plain"]:
                continue
            hit = [x for x in segs if st.seg[x][prob["row"]] and used_seg.get(x, 0) < 2 and (t["tag"], x) not in used_pair]
            if hit and prob["text"] not in used_prob:
                s = min(hit, key=lambda x: (not re.search(lx.SEGMENTS[x][0], prob["text"].lower()), used_seg.get(x, 0)))
                pick = (prob, s)
                break
        if not pick and k >= len(tags[:16]) + len(tags[:8]):
            count = {x: int((st.df.taglist.map(lambda v: t["tag"] in v).values & st.seg[x]).sum()) for x in segs if used_seg.get(x, 0) < 3 and (t["tag"], x) not in used_pair}
            best = max(count, key=count.get, default=None)
            if best and count[best]:
                pick = (None, best)
        if not pick:
            continue
        prob, s = pick
        dt_mask = st.df.taglist.map(lambda x: t["tag"] in x).values
        dt, seg_rows = st.df[dt_mask], st.df[dt_mask & st.seg[s]]
        both = len(seg_rows)
        typ = lx.SEGMENTS[s][1]
        form, rev = FORM[typ]
        if "Robotics" in t["tag"] or "Drones" in t["tag"]:
            form, rev = "device with software", "a service contract"
        need = lx.SEGMENTS[s][2]
        title = f"{t['tag']} for {s.lower()}"
        desc = (f"{s} face difficulty with {t['tag'].lower()} because current options lack {need[0].lower()}. "
                f"We are building a {form} that provides {t['tag'].lower()} for {s.lower()}, designed for {need[0].lower()} and {need[1].lower()}. "
                f"Unlike general {t['tag'].lower()} products, it focuses only on {s.lower()}. Customers pay {rev}." + (f" The first market is {country}." if country else ""))
        q = pipeline.quick(desc, industry)
        used_seg[s] = used_seg.get(s, 0) + 1
        if prob:
            used_prob.add(prob["text"])
        used_pair.add((t["tag"], s))
        prob = {f: v for f, v in prob.items() if f not in ("row", "plain")} if prob else None
        out.append({"title": title, "description": desc, "industry": industry, "theme": t["tag"], "audience": s, "audience_type": typ, "needs": need,
                    "problem": prob, "revenue": rev[0].upper() + rev[1:],
                    "potential": {"level": "High" if t["lift"] >= 1.8 else "Medium" if t["lift"] >= 1.1 else "Low", "lift": t["lift"], "recent": t["recent"],
                                  "reason": f"{t['recent_share']}% of new {industry} companies in 2024-2026 work on this theme, against {t['previous_share']}% in 2021-2023. {both} of {len(dt)} companies with this tag mention {s.lower()}."},
                    "score": q["score"]["overall"], "band": q["score"]["band"], "parameters": [{"label": p["label"], "score": p["score"]} for p in q["score"]["parameters"]],
                    "examples": seg_rows.name.head(3).tolist(), "source": {"type": "rules", "label": "Concept assembled by rules from dataset trends"}})
    out.sort(key=lambda o: -o["score"])
    if router.available(prefer) and out:
        _polish(out, prefer)
    gen = st.top(f"{industry} {interest}", 80, mask=(st.df.industry == industry).values)[0] if interest else recent.sample(min(200, len(recent)), random_state=7).index
    return pipeline._plain({"industry": industry, "themes": tags[:8], "problems": market.problem_sentences(gen, 5), "opportunities": out,
                            "stats": {k: v for k, v in market.industry_stats(industry).items() if k in ("companies", "recent_share", "previous_share", "share_ratio", "trend")}})


def _polish(items, prefer):
    """Ask the LLM for a sharper name and pitch. Items whose text fails the grounding gate keep the rule-based wording."""
    ev = "\n".join(f"{i}. {o['title']}. {o['description']} Problem seen in the market: {o['problem']['text'] if o['problem'] else 'n/a'}" for i, o in enumerate(items))
    schema = {"type": "object", "required": ["ideas"], "properties": {"ideas": {"type": "array", "minItems": len(items), "maxItems": len(items), "items": {
        "type": "object", "required": ["title", "pitch"], "properties": {"title": {"type": "string"}, "pitch": {"type": "string"}}}}}}
    v, p = router.call("opportunities", "You name and describe startup concepts. Use only the facts given. Do not add statistics or company names. Reply with JSON only.",
                       [{"role": "user", "content": f"CONCEPTS\n{ev}\n\nTASK\nReturn \"ideas\": one entry per concept in the same order, each with a specific \"title\" (max 8 words, no invented brand) and a two-sentence \"pitch\" covering customer, problem and solution."}],
                       schema, prefer, lambda x: isinstance(x, dict) and isinstance(x.get("ideas"), list))
    if not v:
        return
    allowed = guard.allowed_set(ev)
    for o, x in zip(items, v["ideas"]):
        if not isinstance(x, dict):
            continue
        ok, _ = guard.check_text(str(x.get("pitch", "")), ev, allowed)
        if ok:
            o["pitch"] = guard.clean(x["pitch"])
            t = str(x.get("title", "")).strip()
            if 2 <= len(t.split()) <= 9 and not guard.unsupported(t, allowed):
                o["title"] = t
            o["source"] = {"type": "ai", "label": f"Concept from dataset trends, wording by {p.label}, {p.model}"}
