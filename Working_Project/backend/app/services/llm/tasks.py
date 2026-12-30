"""LLM tasks. The model only rewrites and interprets evidence; it never supplies figures."""
from concurrent.futures import ThreadPoolExecutor

from . import guard, router

SYSTEM = ("You are a startup analyst writing for a first-time founder. Use only the facts in EVIDENCE. "
          "Do not add statistics, prices, market sizes, company names, links or sources that are not in EVIDENCE. "
          "Write short plain sentences about this specific startup. Reply with JSON only.")

_list = lambda n=2, m=4: {"type": "array", "items": {"type": "string"}, "minItems": n, "maxItems": m}
_obj = lambda **k: {"type": "object", "properties": k, "required": list(k)}
SCHEMAS = {
    "summary": _obj(summary={"type": "string"}, bottom_line={"type": "string"}),
    "swot": _obj(strengths=_list(), weaknesses=_list(), opportunities=_list(), threats=_list()),
    "market_insights": _obj(market_insights=_list(3, 5), customer_needs=_list(2, 4)),
    "recommendations": _obj(recommendations=_list(3, 6)),
}
ASK = {
    "summary": 'Write "summary" (3 to 4 sentences: what it is, who it serves, the score and why) and "bottom_line" (1 sentence verdict).',
    "swot": 'Write a SWOT analysis with 2 to 4 items for each of "strengths", "weaknesses", "opportunities", "threats".',
    "market_insights": 'Write 3 to 5 "market_insights" and 2 to 4 "customer_needs".',
    "recommendations": 'Write 3 to 6 "recommendations": concrete next steps that fix the weakest scoring components.',
}


def evidence(ctx) -> str:
    p, nb, ind, comp, sc = ctx["profile"], ctx["neighbourhood"], ctx["industry"], ctx["competitors"], ctx["score"]
    L = [f"Startup: {ctx['title']}", f"Description: {ctx['description'][:1200]}", f"Industry: {ind['industry']}",
         "Customer segments: " + ", ".join(s["name"] for s in ctx["segments"][:4]),
         "Revenue models: " + (", ".join(p["revenue_models"]) or "not stated"), "Technologies: " + (", ".join(p["technologies"]) or "not stated"),
         f"Feasibility score: {sc['overall']:g} of 100 ({sc['band']})",
         "Parameter scores: " + ", ".join(f"{q['label']} {q['score']:g}" for q in sc["parameters"]),
         f"Industry trend: {ind['recent_share']}% of new companies in 2024-2026, {ind['previous_share']}% in 2021-2023",
         f"Similar companies: {nb['recent_share']}% started in 2024-2026 (all companies {nb['base_recent_share']}%); {nb['survival']}% of older ones still active or acquired",
         "Growing themes: " + ", ".join(f"{t['tag']} ({t['previous_share']}% to {t['recent_share']}%)" for t in ctx["rising"][:4]),
         "Competitors: " + "; ".join(f"{c['name']} ({c['status']}): {c['one_liner'][:90]}" for c in comp["items"][:5]),
         "Terms few competitors mention: " + (", ".join(g["term"] for g in comp["gap"] if g["gap"]) or "none"),
         "Missing from the plan: " + (", ".join(p["missing"]) or "nothing"),
         "Lowest components: " + "; ".join(f"{t['component']}: {t['action']}" for t in sc["improvements"][:4])]
    return "\n".join(L)


def _run(task, ev, prefer):
    report = {}

    def ok(v):
        if not isinstance(v, dict):
            return False
        rej, out, seen = [], {}, set()
        for k in SCHEMAS[task]["required"]:
            x = v.get(k)
            items = x if isinstance(x, list) else [x] if x else []
            kept, bad = guard.filter_items(items, ev, seen)
            out[k], rej = kept, rej + bad
        report.update(out=out, rejected=rej)
        # every required field needs at least one statement that survived the checks
        return all(out.values())

    v, p = router.call(task, SYSTEM, [{"role": "user", "content": f"EVIDENCE\n{ev}\n\nTASK\n{ASK[task]}"}], SCHEMAS[task], prefer, ok)
    return (report.get("out") if v else None), p, report.get("rejected", [])


def enrich(ctx, prefer=None) -> dict:
    """Run every task. Sections that fail keep the rule-based text; the origin of each section is recorded."""
    prov = {t: {"type": "rules", "label": "Rule-based analysis"} for t in SCHEMAS}
    rejected = {}
    if router.available(prefer):
        ev = evidence(ctx)
        with ThreadPoolExecutor(4) as ex:
            for task, (out, p, rej) in zip(SCHEMAS, ex.map(lambda t: _run(t, ev, prefer), SCHEMAS)):
                if rej:
                    rejected[task] = rej
                if not out:
                    continue
                src = f"AI ({p.label})"
                prov[task] = {"type": "ai", "label": f"AI-generated: {p.label}, {p.model}", "provider": p.name, "model": p.model}
                wrap = lambda xs: [{"text": x, "source": src} for x in xs]
                if task == "swot":
                    ctx["swot"] = {k: wrap(v) for k, v in out.items()}
                elif task == "summary":
                    ctx["narrative"]["summary"], ctx["narrative"]["bottom_line"] = out["summary"][0], out["bottom_line"][0]
                else:
                    for k, v in out.items():
                        ctx["narrative"][k] = wrap(v)
    ctx["provenance"] = prov
    ctx["rejected"] = rejected
    return ctx
