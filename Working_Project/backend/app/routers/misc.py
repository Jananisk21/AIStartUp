import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import DATA_DIR, LIVE_DATA_ENABLED
from ..db import get_db
from ..models import Analysis, ChatMessage, ChatSession, LLMCall, Opportunity, User
from ..schemas import Chat, Discover
from ..security import current_user
from ..services import assistant, competitors, discovery, market
from ..services.dataset import INDUSTRIES, store
from ..services.llm import router as llm

router = APIRouter(prefix="/api", tags=["app"])


@router.get("/health")
def health():
    return {"status": "ok", "companies": len(store().df)}


@router.get("/meta")
def meta():
    st = store()
    return {"industries": INDUSTRIES, "countries": st.countries, "dataset": {k: v for k, v in st.meta.items()}, "live_enabled": LIVE_DATA_ENABLED}


@router.get("/samples")
def samples():
    """Example ideas written for this project (not real companies)."""
    return json.loads((DATA_DIR / "sample_ideas.json").read_text(encoding="utf-8"))[:8]


@router.get("/dashboard")
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(Analysis).where(Analysis.user_id == user.id).order_by(Analysis.id.desc())))
    chats = db.scalar(select(func.count(ChatSession.id)).where(ChatSession.user_id == user.id))
    ops = db.scalar(select(func.count(Opportunity.id)).where(Opportunity.user_id == user.id))
    st = store()
    return {"analyses": len(rows), "chats": chats, "opportunities": ops, "average": round(sum(a.score for a in rows) / len(rows), 1) if rows else None,
            "best": max(({"id": a.id, "title": a.title, "score": a.score} for a in rows), key=lambda x: x["score"], default=None),
            "recent": [{"id": a.id, "title": a.title, "industry": a.industry, "score": a.score, "band": a.band, "created_at": a.created_at.isoformat() + "Z"} for a in rows[:5]],
            "companies": len(st.df), "models_ready": len(llm.available())}


@router.get("/industries/{name}")
def industry(name: str, _: User = Depends(current_user)):
    if name not in INDUSTRIES:
        raise HTTPException(404, "Unknown industry")
    return market.industry_stats(name) | {"rising": market.rising_tags(name, 8)}


@router.get("/companies/search")
def company_search(q: str = Query(min_length=2, max_length=200), industry: str | None = None, _: User = Depends(current_user)):
    return competitors.search(q, industry if industry in INDUSTRIES else None)


@router.post("/discover")
def discover(body: Discover, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if body.industry not in INDUSTRIES:
        raise HTTPException(422, "Unknown industry")
    r = discovery.discover(body.industry, body.audience, body.interest, body.country, prefer=body.llm)
    for o in r["opportunities"]:
        db.add(Opportunity(user_id=user.id, industry=body.industry, title=o["title"], score=o["score"], payload=o))
    db.commit()
    return r


@router.get("/chats")
def chats(user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = select(ChatSession).where(ChatSession.user_id == user.id).order_by(ChatSession.id.desc()).limit(30)
    return [{"id": s.id, "title": s.title, "analysis_id": s.analysis_id} for s in db.scalars(q)]


def _chat(db, user, sid):
    s = db.get(ChatSession, sid)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Chat not found")
    return s


@router.get("/chats/{sid}")
def chat(sid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = _chat(db, user, sid)
    return {"id": s.id, "title": s.title, "analysis_id": s.analysis_id, "messages": [{"role": m.role, "content": m.content, "meta": m.meta} for m in s.messages]}


@router.delete("/chats/{sid}", status_code=204)
def chat_delete(sid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(_chat(db, user, sid))
    db.commit()


@router.post("/chat")
def send(body: Chat, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = _chat(db, user, body.session_id) if body.session_id else None
    aid = body.analysis_id if body.analysis_id is not None else (s.analysis_id if s else None)
    a = db.get(Analysis, aid) if aid else None
    if aid and (not a or a.user_id != user.id):
        raise HTTPException(404, "Analysis not found")
    if not s:
        s = ChatSession(user_id=user.id, analysis_id=aid, title=body.message.strip()[:60])
        db.add(s)
    s.analysis_id = aid
    hist = [{"role": m.role, "content": m.content} for m in s.messages]
    r = assistant.reply(body.message.strip(), hist, a.result if a else None, body.llm)
    s.messages += [ChatMessage(role="user", content=body.message.strip(), meta={}), ChatMessage(role="assistant", content=r["text"], meta=r["meta"])]
    db.commit()
    return {"session_id": s.id, "title": s.title, "message": {"role": "assistant", "content": r["text"], "meta": r["meta"]}}


@router.get("/llm")
def llm_status(_: User = Depends(current_user), db: Session = Depends(get_db)):
    ready = {p.name for p in llm.available()}
    return {"providers": [{"name": p.name, "label": p.label, "model": p.model, "configured": p.configured, "ready": p.name in ready, "note": p.note} for p in llm.providers().values()],
            "calls": [{"provider": c.provider, "model": c.model, "task": c.task, "status": c.status, "latency_ms": c.latency_ms, "detail": c.detail, "at": c.created_at.isoformat() + "Z"} for c in db.scalars(select(LLMCall).order_by(LLMCall.id.desc()).limit(15))]}


@router.post("/llm/{name}/test")
def llm_test(name: str, _: User = Depends(current_user)):
    return llm.test(name)
