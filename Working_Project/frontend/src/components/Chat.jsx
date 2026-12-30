import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowUp, TriangleAlert } from 'lucide-react'
import { api } from '../api'
import { Prov } from '../ui'

/* Small, safe renderer for bold text and lists. No HTML from the model is ever inserted. */
function Rich({ t }) {
  const bold = (s) => s.split(/(\*\*[^*]+\*\*)/).map((p, i) => (p.startsWith('**') ? <b key={i}>{p.slice(2, -2)}</b> : p))
  const out = []
  t.split('\n').forEach((l, i) => {
    const m = /^\s*(?:[-*•]|\d+[.)])\s+(.*)/.exec(l)
    if (m) { const last = out[out.length - 1]; const li = <li key={i}>{bold(m[1])}</li>; Array.isArray(last) ? last.push(li) : out.push([li]) } else if (l.trim()) out.push(<p key={i}>{bold(l.replace(/^#+\s*/, ''))}</p>)
  })
  return out.map((x, i) => (Array.isArray(x) ? <ul key={i}>{x}</ul> : x))
}

export function useChat(analysisId, onSession) {
  const [msgs, setMsgs] = useState([]), [busy, setBusy] = useState(false), [sid, setSid] = useState(null)
  async function send(text) {
    if (!text.trim() || busy) return
    setMsgs((m) => [...m, { role: 'user', content: text }]); setBusy(true)
    try { const r = await api.post('/chat', { message: text, session_id: sid, analysis_id: analysisId || null }); setSid(r.session_id); setMsgs((m) => [...m, r.message]); onSession?.(r) } catch (e) { setMsgs((m) => [...m, { role: 'error', content: e.message }]) }
    setBusy(false)
  }
  const load = async (id) => { const d = await api.get('/chats/' + id); setSid(id); setMsgs(d.messages); return d }
  return { msgs, busy, send, load, sid, reset: () => { setMsgs([]); setSid(null) } }
}
export function Messages({ chat }) {
  const end = useRef(null), nav = useNavigate()
  useEffect(() => { end.current?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }) }, [chat.msgs, chat.busy])
  return (
    <div className="msgs" aria-live="polite">{chat.msgs.map((m, i) => (
      <div key={i} className={`msg ${m.role}`}><div className="bub"><Rich t={m.content} />
        {m.meta?.idea && <div className="idea"><span>First score <b>{m.meta.idea.score}</b> ({m.meta.idea.band.toLowerCase()}), {m.meta.idea.industry}</span><button className="btn sm" onClick={() => nav('/new', { state: { description: m.meta.idea.description, industry: m.meta.idea.industry } })}>Run full analysis</button></div>}
        {m.meta?.unverified?.length > 0 && <p className="unv"><TriangleAlert size={13} />Not found in your analysis data, check before use: {m.meta.unverified.join(', ')}</p>}</div>
        {m.role === 'assistant' && <Prov p={m.meta} />}</div>))}
      {chat.busy && <div className="msg assistant"><div className="bub dots"><i /><i /><i /></div></div>}<div ref={end} /></div>
  )
}
export function Composer({ chat, placeholder = 'Ask a question or describe an idea' }) {
  const [t, setT] = useState('')
  const go = (e) => { e?.preventDefault(); if (t.trim() && !chat.busy) { chat.send(t.trim()); setT('') } }
  return <form className="composer" onSubmit={go}><textarea rows={1} maxLength={2000} value={t} aria-label="Message" placeholder={placeholder} onChange={(e) => setT(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) go(e) }} /><button aria-label="Send" disabled={!t.trim() || chat.busy}><ArrowUp size={18} /></button></form>
}
