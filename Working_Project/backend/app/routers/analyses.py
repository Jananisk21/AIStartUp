import re

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Analysis, Competitor, FeasibilityScore, User
from ..schemas import Extract, NewAnalysis, UpdateAnalysis, Weights
from ..security import current_user
from ..services import live, nlp, pipeline, report_pdf, scoring
from ..services.dataset import INDUSTRIES, store

router = APIRouter(prefix="/api/analyses", tags=["analyses"])


def _get(db, user, aid) -> Analysis:
    a = db.get(Analysis, aid)
    if not a or a.user_id != user.id:
        raise HTTPException(404, "Analysis not found")
    return a


def _brief(a):
    return {"id": a.id, "title": a.title, "industry": a.industry, "score": a.score, "band": a.band, "created_at": a.created_at.isoformat() + "Z", "updated_at": a.updated_at.isoformat() + "Z",
            "description": a.description[:180], "parameters": [{"key": s.parameter, "score": s.score} for s in a.scores]}


def _full(a):
    return {"id": a.id, "created_at": a.created_at.isoformat() + "Z", "updated_at": a.updated_at.isoformat() + "Z", "inputs": a.inputs, **a.result}


def _store(a: Analysis, r: dict):
    a.result, a.score, a.band, a.industry = r, r["score"]["overall"], r["score"]["band"], r["industry"]["industry"]
    a.competitors = [Competitor(company_id=c["company_id"], name=c["name"], similarity=c["similarity"], status=c["status"]) for c in r["competitors"]["items"]]
    a.scores = [FeasibilityScore(parameter=p["key"], score=p["score"], weight=p["weight"], coverage=p["coverage"]) for p in r["score"]["parameters"]]


def _title(text: str) -> str:
    words = [k["term"] for k in nlp.keyphrases(text, 2)]
    return (" and ".join(words) or "Untitled idea").capitalize()[:110]


def _check(industry):
    if industry and industry not in INDUSTRIES:
        raise HTTPException(422, "Unknown industry")


def _run(text, title, industry, inputs, llm):
    r = pipeline.run(text, title, industry, inputs, llm)
    r["data_meta"] = {k: store().meta[k] for k in ("snapshot_date", "companies", "macro_last_year")}
    return r


@router.post("/extract")
def extract(body: Extract, _: User = Depends(current_user)):
    """Live preview while the user types: what the NLP stage understands so far."""
    return nlp.extract(body.description)


@router.post("", status_code=201)
def create(body: NewAnalysis, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _check(body.industry)
    text = body.description.strip()
    if len(re.findall(r"[^\W\d_]{2,}", text)) < 8:
        raise HTTPException(422, "Describe the idea in a few full sentences so it can be analysed")
    title = body.title.strip() or _title(text)
    inp = body.inputs.model_dump()
    a = Analysis(user_id=user.id, title=title, description=text, inputs=inp, industry="", score=0, band="")
    _store(a, _run(text, title, body.industry, inp, body.llm))
    db.add(a)
    db.commit()
    return _full(a)


@router.get("")
def index(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [_brief(a) for a in db.scalars(select(Analysis).where(Analysis.user_id == user.id).order_by(Analysis.id.desc()))]


@router.get("/{aid}")
def show(aid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _full(_get(db, user, aid))


@router.patch("/{aid}")
def update(aid: int, body: UpdateAnalysis, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Change text or figures and run the analysis again."""
    a = _get(db, user, aid)
    _check(body.industry)
    if body.title:
        a.title = body.title.strip()
    if body.description:
        a.description = body.description.strip()
    if body.inputs is not None:
        a.inputs = {**a.inputs, **body.inputs.model_dump(exclude_unset=True)}
    only_title = body.description is None and body.inputs is None and body.industry is None and body.llm is None
    if only_title:
        a.result = {**a.result, "title": a.title}
    else:
        keep = a.industry if a.result.get("industry_source") == "user" else None
        _store(a, _run(a.description, a.title, body.industry or keep, a.inputs, body.llm))
    db.commit()
    return _full(a)


@router.delete("/{aid}", status_code=204)
def delete(aid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(_get(db, user, aid))
    db.commit()


@router.post("/{aid}/reweight")
def reweight(aid: int, body: Weights, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """What-if: recompute the overall score with other parameter weights. Nothing is stored."""
    a = _get(db, user, aid)
    w = {k: body.weights.get(k, scoring.WEIGHTS[k]) for k in scoring.WEIGHTS}
    if any(v < 0 for v in w.values()) or sum(w.values()) <= 0:
        raise HTTPException(422, "Weights must be zero or more and not all zero")
    return scoring.aggregate({p["key"]: p["components"] for p in a.result["score"]["parameters"]}, w)


@router.get("/{aid}/live")
def live_data(aid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    a = _get(db, user, aid)
    terms = " ".join(k["term"] for k in a.result["profile"]["keyphrases"][:2]) or a.title
    return live.fetch(terms, a.result.get("country"))


@router.get("/{aid}/report.pdf")
def report(aid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    a = _get(db, user, aid)
    pdf = report_pdf.build(a.result, a.updated_at)
    name = re.sub(r"[^A-Za-z0-9]+", "_", a.title).strip("_") or "startup"
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}_report.pdf"'})
