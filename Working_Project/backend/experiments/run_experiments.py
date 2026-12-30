"""Reproduces every number in the project report and the two papers.

python experiments/run_experiments.py            # E1 to E6, about 5 minutes, no network
python experiments/run_experiments.py --llm      # E7, local language model, about 30 minutes on 2 CPU cores
Results are written to experiments/results.json
"""
import argparse, json, os, platform, random, re, sys, time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("LIVE_DATA_ENABLED", "false")
ap = argparse.ArgumentParser(); ap.add_argument("--llm", action="store_true"); ARGS = ap.parse_args()
if ARGS.llm:
    os.environ["LOCAL_LLM_ENABLED"] = "true"

import numpy as np
from scipy.stats import spearmanr
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score, roc_auc_score, confusion_matrix
from sklearn.model_selection import StratifiedKFold
from sklearn.naive_bayes import ComplementNB
from sklearn.svm import LinearSVC

from app.db import Base, engine
from app import models  # noqa
from app.services import lexicons as lx, market, competitors, nlp, pipeline, report_pdf, scoring
from app.services.dataset import INDUSTRIES, make_vectorizer, store
from app.services.llm import guard, providers, router, tasks
from sklearn.preprocessing import normalize

OUT = Path(__file__).parent / "results.json"
RES = json.loads(OUT.read_text()) if OUT.exists() else {}
Base.metadata.create_all(engine)
st = store(); df = st.df
IDEAS = json.loads((ROOT / "data" / "sample_ideas.json").read_text(encoding="utf-8"))
rng = np.random.default_rng(42)
r3 = lambda v: round(float(v), 3)


def save(k, v):
    RES.update(json.loads(OUT.read_text()) if OUT.exists() else {}); RES[k] = v
    RES["environment"] = {"python": platform.python_version(), "cpu_count": os.cpu_count(), "machine": platform.machine(), "dataset": st.meta}
    OUT.write_text(json.dumps(RES, indent=1, ensure_ascii=False)); print(k, json.dumps(v, ensure_ascii=False)[:900], flush=True)


def boot(vals, n=2000):
    v = np.asarray(vals, float); b = rng.choice(v, (n, len(v))).mean(1)
    return [r3(np.percentile(b, 2.5)), r3(np.percentile(b, 97.5))]


def e1():
    d = df[df.industry.isin(INDUSTRIES)]
    X, y, yr = d.text.values, d.industry.values, d.year.values
    M = {"Majority class": lambda: DummyClassifier(), "Complement naive Bayes": lambda: ComplementNB(), "Linear SVM": lambda: LinearSVC(class_weight="balanced", C=.3),
         "Logistic regression (used)": lambda: LogisticRegression(C=8, max_iter=2000, class_weight="balanced")}
    cv = {m: {"acc": [], "f1": []} for m in M}
    top3 = []; allp = np.empty(len(y), object)
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=42).split(X, y):
        v = make_vectorizer(); A, B = v.fit_transform(X[tr]), v.transform(X[te])
        for m, f in M.items():
            c = f().fit(A, y[tr]); p = c.predict(B)
            cv[m]["acc"].append(accuracy_score(y[te], p)); cv[m]["f1"].append(f1_score(y[te], p, average="macro"))
            if "used" in m:
                pr = c.predict_proba(B); top3 += [t in c.classes_[np.argsort(-q)[:3]] for t, q in zip(y[te], pr)]; allp[te] = p
    tr, te = yr <= 2023, yr >= 2024
    v = make_vectorizer(); A, B = v.fit_transform(X[tr]), v.transform(X[te]); tmp = {}
    for m, f in M.items():
        p = f().fit(A, y[tr]).predict(B); tmp[m] = {"accuracy": r3(accuracy_score(y[te], p)), "macro_f1": r3(f1_score(y[te], p, average="macro"))}
    rep = classification_report(y, allp, output_dict=True, zero_division=0)
    save("e1_industry", {"n": len(y), "cv": {m: {"accuracy": r3(np.mean(s["acc"])), "accuracy_sd": r3(np.std(s["acc"])), "macro_f1": r3(np.mean(s["f1"])), "macro_f1_sd": r3(np.std(s["f1"]))} for m, s in cv.items()},
                         "top3_accuracy": r3(np.mean(top3)), "temporal": {"train": int(tr.sum()), "test": int(te.sum()), **tmp},
                         "per_class": {k: {"precision": r3(rep[k]["precision"]), "recall": r3(rep[k]["recall"]), "f1": r3(rep[k]["f1-score"]), "support": int(rep[k]["support"])} for k in INDUSTRIES},
                         "confusion": {"labels": INDUSTRIES, "matrix": confusion_matrix(y, allp, labels=INDUSTRIES).tolist()}})


def e2():
    """Rule extraction compared with the tags that companies carry in the directory (weak labels made independently of our rules)."""
    G = {"Artificial intelligence": {"AI", "Machine Learning", "Generative AI", "Artificial Intelligence", "AI Assistant", "Deep Learning"}, "Robotics & drones": {"Robotics", "Drones"}, "Blockchain": {"Crypto / Web3"},
         "Payments": {"Payments"}, "Computer vision": {"Computer Vision"}, "Biotech": {"Biotech", "Biotechnology", "Synthetic Biology", "Drug discovery", "Therapeutics"}, "Hardware": {"Hardware"}, "Marketplace (delivery model)": {"Marketplace"}}
    low, out = df.text.str.lower(), {}
    for n, tags in G.items():
        pat = lx.DELIVERY["Marketplace"][0] if n.startswith("Marketplace") else lx.TECHNOLOGIES[n][0]
        p = low.map(lambda t: bool(re.search(pat, t))).values; g = df.taglist.map(lambda t: bool(tags & set(t))).values
        tp = int((p & g).sum()); pr, rc = tp / p.sum(), tp / g.sum()
        out[n] = {"tagged": int(g.sum()), "found": int(p.sum()), "precision": r3(pr), "recall": r3(rc), "f1": r3(2 * pr * rc / (pr + rc))}
    out["_macro_f1"] = r3(np.mean([v["f1"] for k, v in out.items() if k[0] != "_"]))
    save("e2_extraction", out)


def e3(n=600):
    sub = df.subindustry.values; cnt = Counter(sub)
    ok = np.where([("->" in s or s in ("Education", "Government")) and cnt[s] >= 20 and len(t) > 120 for s, t in zip(sub, df.text)])[0]
    q = rng.choice(ok, n, replace=False)
    M = {k: {"p5": [], "p10": [], "rr": []} for k in ("Random", "TF-IDF", "LSA", "Blend (used)")}
    for i in q:
        v = st.vec.transform([df.text[i]])
        lex = (st.X @ v.T).toarray().ravel(); lat = np.clip(st.L @ normalize(st.svd.transform(v)).ravel(), 0, 1)
        for m, s in (("Random", rng.random(len(df))), ("TF-IDF", lex), ("LSA", lat), ("Blend (used)", .5 * lex + .5 * lat)):
            s = s.copy(); s[i] = -9; rel = sub[np.argsort(-s)[:10]] == sub[i]
            M[m]["p5"].append(rel[:5].mean()); M[m]["p10"].append(rel.mean()); M[m]["rr"].append(1 / (np.argmax(rel) + 1) if rel.any() else 0)
    out = {m: {"p5": r3(np.mean(v["p5"])), "p10": r3(np.mean(v["p10"])), "p10_ci": boot(v["p10"]), "mrr10": r3(np.mean(v["rr"]))} for m, v in M.items()}
    d = np.array(M["Blend (used)"]["p10"]) - np.array(M["TF-IDF"]["p10"])
    save("e3_retrieval", {"queries": n, "subindustries": len({sub[i] for i in q}), "methods": out, "blend_minus_tfidf_p10": {"mean": r3(d.mean()), "ci": boot(d)}})


def score_text(text, industry=None):
    p = nlp.extract(text); ind = market.industry_stats(industry or p["industry_ranking"][0]["industry"])
    return scoring.components(text, p, ind, market.neighbourhood(text), competitors.find(text, p), {})


def e4():
    """Sensitivity: random weight changes of up to 50 percent, and the effect of removing one parameter."""
    P = [score_text(i["description"]) for i in IDEAS]
    base = np.array([scoring.aggregate(p)["overall"] for p in P]); rho, dev, flips = [], [], []
    bands = [scoring.band(b) for b in base]
    cap = np.array([scoring.aggregate(p)["capped"] for p in P]); S = np.array([[q["score"] for q in scoring.aggregate(p)["parameters"]] for p in P]); w0 = np.array(list(scoring.WEIGHTS.values()))
    for _ in range(2000):
        w = w0 * rng.uniform(.5, 1.5, 6); s = S @ (w / w.sum()); s = np.where(cap, np.minimum(s, scoring.CAP), s)
        rho.append(spearmanr(base, s)[0]); dev.append(np.abs(s - base).mean()); flips.append(np.mean([scoring.band(a) != b for a, b in zip(s, bands)]))
    loo = {}
    for j, k in enumerate(scoring.WEIGHTS):
        w = w0.copy(); w[j] = 0; s = S @ (w / w.sum()); loo[k] = r3(spearmanr(base, np.where(cap, np.minimum(s, scoring.CAP), s))[0])
    c = np.corrcoef(S.T); iu = np.triu_indices(6, 1)
    save("e4_sensitivity", {"ideas": len(IDEAS), "score_min": r3(base.min()), "score_max": r3(base.max()), "score_mean": r3(base.mean()), "score_sd": r3(base.std()), "bands": dict(Counter(bands)),
                            "spearman_mean": r3(np.mean(rho)), "spearman_p5": r3(np.percentile(rho, 5)), "mean_abs_change": r3(np.mean(dev)), "band_change_rate": r3(np.mean(flips)), "capped": int(cap.sum()), "leave_one_out_spearman": loo,
                            "max_abs_parameter_correlation": r3(np.abs(c[iu]).max()), "per_idea": [{"title": i["title"], "score": float(b)} for i, b in zip(IDEAS, base)]})


def auc_ci(y, s, n=1000):
    b = []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        if 0 < y[i].sum() < len(y): b.append(roc_auc_score(y[i], s[i]))
    return [r3(np.percentile(b, 2.5)), r3(np.percentile(b, 97.5))]


def e5(n=700):
    """Does the score relate to what happened? Older companies are scored from their public text, with the company itself removed from the data."""
    pool = np.where((df.year <= 2021) & (df.year >= 2010) & (df.text.str.len() > 120) & df.industry.isin(INDUSTRIES))[0]
    pick = rng.choice(pool, n, replace=False); y = (df.status.values[pick] != "Inactive").astype(int)
    real = st.top; tot, comp, early = [], {}, []
    alive = (df.status != "Inactive").values
    for i in pick:
        st.top = lambda t, k, mask=None, i=i: real(t, k, (np.arange(len(df)) != i) & (True if mask is None else mask))
        P = score_text(df.text[i], df.industry[i]); a = scoring.aggregate(P); tot.append(a["overall"])
        for q in a["parameters"]: comp.setdefault(q["key"], []).append(q["score"])
        comp.setdefault("survival_component", []).append(P["risk"][0]["value"])
        st.top = real
        m = (df.year.values < df.year.values[i])  # only companies that started earlier
        idx, _ = real(df.text[i], 40, m); early.append((alive[idx].sum() + 7) / (len(idx) + 10))
    out = {"n": n, "alive_rate": r3(y.mean()), "overall_auc": r3(roc_auc_score(y, tot)), "overall_ci": auc_ci(y, np.array(tot)), "score_mean": r3(np.mean(tot)), "score_sd": r3(np.std(tot)),
           "parameters": {k: {"auc": r3(roc_auc_score(y, v)), "ci": auc_ci(y, np.array(v))} for k, v in comp.items()},
           "earlier_neighbours_only": {"auc": r3(roc_auc_score(y, early)), "ci": auc_ci(y, np.array(early))}}
    yr = df.year.values[pick]; out["cohort_year_alone_auc"] = r3(roc_auc_score(y, yr))
    save("e5_outcomes", out)


def contexts():
    return [pipeline.run(i["description"], i["title"], None, {}, use_llm=False) for i in IDEAS]


def e6():
    """Grounding gate on controlled edits: one known error is inserted into otherwise supported sentences."""
    random.seed(42); C = contexts(); clean, bad = [], {k: [] for k in ("Invented number", "Invented company or place", "Invented link", "Placeholder", "Changed number")}
    names = ["Zentrolix", "Marvandi", "Quillory", "Brastone", "Novapeak", "Ferrowick", "Lumenta", "Oakridge", "Tavistel", "Corvanta"]
    nums = ["$4.2 billion", "37%", "₹850 crore", "18.6 million", "63%", "$125", "2,400", "41x"]
    for c in C:
        ev = tasks.evidence(c); al = guard.allowed_set(ev); top = [x["name"] for x in c["competitors"]["items"][:2]]; q = c["score"]["parameters"]; seg = (c["segments"] or [{"name": "customers"}])[0]["name"].lower()
        S = [f"The idea scores {c['score']['overall']:g} of 100, and {q[0]['label'].lower()} stands at {q[0]['score']:g}.",
             f"New companies in this industry made up {c['industry']['recent_share']}% of the total in 2024-2026, compared with {c['industry']['previous_share']}% in 2021-2023.",
             f"{top[0]} already works on a similar product, so the description must show a clear difference." if top else "No competitors were found in the evidence for this industry description.",
             f"The plan should confirm the revenue model with {seg} before the first version is built.",
             f"Similar companies are often still active: {c['neighbourhood']['survival']}% of the older ones operate or were acquired."]
        for s in S:
            clean.append(guard.check_text(s, ev, al))
            t = s.rstrip(".")
            bad["Invented number"].append(guard.check_text(f"{t}, in a market worth {random.choice(nums)}.", ev, al))
            bad["Invented company or place"].append(guard.check_text(f"{t}, and {random.choice(names)} is the leader.", ev, al))
            bad["Invented link"].append(guard.check_text(f"{t} (see www.{random.choice(names).lower()}.com).", ev, al))
            bad["Placeholder"].append(guard.check_text(f"{t} for [target customer].", ev, al))
            m = re.search(r"\d+\.\d+", s)
            if m:
                new = f"{float(m[0]) * random.choice([.6, 1.4, 1.7]):.1f}"
                bad["Changed number"].append(guard.check_text(s.replace(m[0], new, 1), ev, al))
    tot = [x for v in bad.values() for x in v]; tp, fp = sum(not o for o, _ in tot), sum(not o for o, _ in clean)
    save("e6_gate", {"clean": len(clean), "clean_rejected": fp, "clean_reasons": dict(Counter(w.split(":")[0] for o, w in clean if not o)), "corrupted": len(tot), "corrupted_rejected": tp,
                     "recall": r3(tp / len(tot)), "false_rejection": r3(fp / len(clean)), "precision": r3(tp / (tp + fp)), "by_type": {k: {"n": len(v), "rejected": r3(np.mean([not o for o, _ in v]))} for k, v in bad.items()}})
    t, tp_ = [], []
    from datetime import datetime
    for i, c in zip(IDEAS, C):
        a = time.perf_counter(); pipeline.run(i["description"], i["title"], None, {}, use_llm=False); t.append(1000 * (time.perf_counter() - a))
        c["data_meta"] = {k: st.meta[k] for k in ("snapshot_date", "companies", "macro_last_year")}
        a = time.perf_counter(); report_pdf.build(c, datetime(2026, 12, 29)); tp_.append(1000 * (time.perf_counter() - a))
    save("e6_latency", {"n": len(t), "analysis_ms_median": round(np.median(t)), "analysis_ms_p95": round(np.percentile(t, 95)), "pdf_ms_median": round(np.median(tp_)), "pdf_ms_p95": round(np.percentile(tp_, 95))})


def e7(n=30):
    """A real language model (SmolLM2-135M-Instruct, 4-bit, CPU) through the same adapter, prompts and gate as the application."""
    p = router.providers()["local"]; rows = []
    for mode in ("schema", "free"):
        for i, c in list(zip(IDEAS, contexts()))[:n]:
            ev = tasks.evidence(c)
            for task in tasks.SCHEMAS:
                a = time.perf_counter()
                try:
                    txt = p.generate(tasks.SYSTEM, [{"role": "user", "content": f"EVIDENCE\n{ev}\n\nTASK\n{tasks.ASK[task]}"}], tasks.SCHEMAS[task] if mode == "schema" else None)
                except providers.ProviderError as e:
                    txt = ""
                ms = 1000 * (time.perf_counter() - a); v = guard.parse_json(txt); kept, rej, seen, full = [], [], set(), isinstance(v, dict)
                if full:
                    for k in tasks.SCHEMAS[task]["required"]:
                        x = v.get(k); g, b = guard.filter_items(x if isinstance(x, list) else [x] if x else [], ev, seen); kept += g; rej += b; full = full and bool(g)
                rows.append({"mode": mode, "idea": i["title"], "task": task, "ms": ms, "json": isinstance(v, dict), "accepted": full, "kept": kept, "rejected": rej, "raw": txt[:1500]})
        R = [r for r in rows if r["mode"] == mode]; print(mode, len(R), flush=True)
        (Path(__file__).parent / "llm_outputs.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    out = {"model": p.model, "ideas": n}
    for mode in ("schema", "free"):
        R = [r for r in rows if r["mode"] == mode]; k, j = sum(len(r["kept"]) for r in R), sum(len(r["rejected"]) for r in R)
        out[mode] = {"calls": len(R), "json_valid": r3(np.mean([r["json"] for r in R])), "sections_accepted": r3(np.mean([r["accepted"] for r in R])), "accepted_by_task": {t: r3(np.mean([r["accepted"] for r in R if r["task"] == t])) for t in tasks.SCHEMAS},
                     "statements": k + j, "statements_kept": k, "reject_reasons": dict(Counter(x["reason"].split(":")[0] for r in R for x in r["rejected"]).most_common()), "seconds_median": round(np.median([r["ms"] for r in R]) / 1000, 1), "seconds_p95": round(np.percentile([r["ms"] for r in R], 95) / 1000, 1)}
    save("e7_llm", out)


if __name__ == "__main__":
    for f in ([e7] if ARGS.llm else [e1, e2, e3, e4, e5, e6]):
        t = time.time(); f(); print(f.__name__, round(time.time() - t), "s", flush=True)
