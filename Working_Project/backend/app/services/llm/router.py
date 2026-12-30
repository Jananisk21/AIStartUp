"""Provider routing: preferred order, fallback on failure, short cool-down, audit log."""
import time

from ...config import LLM_ORDER
from ...db import SessionLocal
from ...models import LLMCall
from . import guard
from .providers import Provider, ProviderError, build

COOLDOWN = 60
_providers: dict[str, Provider] = build()
_down: dict[str, float] = {}


def providers() -> dict[str, Provider]:
    return _providers


def reload():
    global _providers
    _providers = build()
    _down.clear()


def available(prefer: str | None = None) -> list[Provider]:
    if prefer == "none":
        return []
    order = [n for n in LLM_ORDER if n in _providers]
    if prefer in _providers:
        order = [prefer] + [n for n in order if n != prefer]
    t = time.time()
    return [_providers[n] for n in order if _providers[n].configured and _down.get(n, 0) < t]


def _log(p, task, status, t0, detail=""):
    with SessionLocal() as db:
        db.add(LLMCall(provider=p.name, model=p.model, task=task, status=status, latency_ms=int((time.time() - t0) * 1000), detail=detail[:300]))
        db.commit()


def call(task: str, system: str, messages: list[dict], schema: dict | None = None, prefer: str | None = None, validate=None):
    """Try providers in order. Returns (value, provider) or (None, None) when every provider failed."""
    for p in available(prefer):
        t0 = time.time()
        try:
            text = p.generate(system, messages, schema)
        except ProviderError as e:
            _down[p.name] = time.time() + COOLDOWN
            _log(p, task, "error", t0, str(e))
            continue
        value = guard.parse_json(text) if schema else text
        if value is None or (validate and not validate(value)):
            _log(p, task, "rejected", t0, "invalid structure" if value is None else "failed grounding check")
            continue
        _log(p, task, "ok", t0)
        return value, p
    return None, None


def test(name: str) -> dict:
    p = _providers.get(name)
    if not p:
        return {"ok": False, "message": "Unknown provider"}
    if not p.configured:
        return {"ok": False, "message": p.note}
    t0 = time.time()
    try:
        text = p.generate("You are a helpful assistant.", [{"role": "user", "content": "Reply with one short sentence about startups."}], max_tokens=300)
    except ProviderError as e:
        _log(p, "connection test", "error", t0, str(e))
        return {"ok": False, "message": str(e)}
    _down.pop(name, None)
    _log(p, "connection test", "ok", t0)
    return {"ok": True, "message": text[:200], "latency_ms": int((time.time() - t0) * 1000)}
