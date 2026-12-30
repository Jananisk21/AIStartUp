"""Competitor discovery and comparison over the company dataset."""
import re

from . import lexicons as lx
from .dataset import store


def _facts(r, med_team) -> tuple[list[str], list[str]]:
    s, w = [], []
    team = r.team_size if r.team_size == r.team_size else None
    if r.top_company: s.append("Listed among the accelerator's top companies")
    if r.status == "Public": s.append("Publicly listed company")
    if r.status == "Acquired": s.append("Was acquired, so it may have a larger owner behind it")
    if team and team >= 50: s.append(f"Large team ({int(team)} people)")
    elif team and team > med_team: s.append(f"Team of {int(team)}, above the dataset median of {int(med_team)}")
    if r.year == r.year and r.year <= 2020 and r.status == "Active": s.append(f"Operating since its {int(r.year)} cohort")
    if r.is_hiring: s.append("Currently hiring")
    if r.status == "Inactive": w.append("No longer active")
    if team and team <= 3: w.append(f"Very small team ({int(team)})")
    if r.year == r.year and r.year >= 2025: w.append(f"New entrant ({int(r.year)} cohort), short track record")
    if r.stage == "Early" and r.status == "Active" and r.year == r.year and r.year <= 2021: w.append("Still marked early stage after several years")
    if not r.website: w.append("No website listed")
    n = len([x for x in r.regions.split("|") if x and "emote" not in x])
    if n <= 2 and r.location: w.append(f"Listed in one market ({r.location.split(';')[0].strip()})")
    return s[:4] or ["No distinguishing strength visible in the dataset"], w[:4] or ["No weakness visible in the dataset"]


def find(text: str, profile: dict, n: int = 8) -> dict:
    st = store()
    idx, sim = st.top(text, 60)
    med = st.df.team_size.median()
    listed, rows = [i for i in range(len(idx)) if sim[i] >= 0.12], []
    # active companies compete today, inactive ones are kept as lessons
    order = [k for k in listed if st.df.status[idx[k]] != "Inactive"][:n] + [k for k in listed if st.df.status[idx[k]] == "Inactive"][:3]
    terms = [k["term"] for k in profile["keyphrases"]][:8]
    caps = profile["technologies"][:5]
    for k in order:
        i = idx[k]; r = st.df.loc[i]
        s, w = _facts(r, med)
        low = (r.text + " " + r.tags.replace("|", " ")).lower()
        rev = [m for m, p in lx.REVENUE_MODELS.items() if re.search(p, low)]
        prices = re.findall(r"\$\s?\d[\d,.]*\s?(?:/|per |a )\s?(?:month|mo|year|user|seat|unit)", low)
        rows.append({
            "company_id": int(r.id), "name": r["name"], "one_liner": r.one_liner or r.description[:140], "similarity": round(float(sim[k]) * 100, 1),
            "status": r.status, "stage": r.stage, "team_size": int(r.team_size) if r.team_size == r.team_size else None,
            "batch": r.batch, "location": r.location.split(";")[0], "industry": r.industry, "subindustry": r.subindustry.split("->")[-1].strip(),
            "tags": r.taglist[:5], "website": r.website, "url": r.url, "top_company": bool(r.top_company),
            "strengths": s, "weaknesses": w, "pricing": prices[0] if prices else None, "revenue_signals": rev,
            "covers": {t: (t in low) for t in terms} | {c: bool(re.search(lx.TECHNOLOGIES[c][0], low)) for c in caps},
        })
    direct = [r for r in rows if r["status"] != "Inactive"]
    gap = []
    for t in terms + caps:
        c = sum(r["covers"][t] for r in direct)
        gap.append({"term": t, "covered_by": c, "of": len(direct), "gap": bool(direct) and c / len(direct) <= 0.25})
    crowd = 0.0
    act = st.df.status.values[idx] == "Active"
    top10 = sim[act][:10]
    if len(top10):
        crowd = float((st.crowd_ref < top10.mean()).mean())
    uniq = sum(g["gap"] for g in gap) / len(gap) if gap else 0.5
    return {"items": rows, "direct": len(direct), "inactive": len(rows) - len(direct), "gap": sorted(gap, key=lambda g: g["covered_by"]),
            "crowding": round(100 * crowd), "uniqueness": round(100 * uniq)}


def search(q: str, industry: str | None = None, n: int = 12) -> list[dict]:
    """Free search used by the competitor search box: exact name or website first, then text similarity."""
    st = store()
    q = q.strip()
    host = re.sub(r"^https?://(www\.)?", "", q.lower()).split("/")[0]
    d = st.df
    exact = d[(d.name.str.lower() == q.lower()) | (d.website.str.lower().str.contains(re.escape(host), regex=True) if "." in host else False)]
    ids = list(exact.index[:3])
    query = st.df.text[ids[0]] if ids else q  # a known company: show it, then the companies most like it
    idx, sim = st.top(query, n + 3, mask=(d.industry == industry).values if industry else None)
    score = dict(zip(idx, sim))
    ids += [i for i in idx if i not in ids]
    keep = ["name", "one_liner", "status", "batch", "industry", "website", "url", "location"]
    return [{**{k: d.loc[i, k] for k in keep}, "tags": d.taglist[i][:4], "team_size": int(d.team_size[i]) if d.team_size[i] == d.team_size[i] else None,
             "exact": i in set(exact.index), "similarity": round(100 * float(score.get(i, 1.0)), 1)} for i in ids[:n]]
