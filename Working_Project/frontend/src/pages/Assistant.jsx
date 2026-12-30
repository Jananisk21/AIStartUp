import { useState } from 'react'
import { BadgeIndianRupee, MessageSquare, Plus, Search, Swords, Trash2, TrendingUp, Users } from 'lucide-react'
import { api } from '../api'
import { Bot, useLoad } from '../ui'
import { Composer, Messages, useChat } from '../components/Chat'

const ASK = [['How do I set a price?', BadgeIndianRupee], ['How do I test demand before building?', TrendingUp], ['How do I get my first customers?', Users], ['How do I stand out from competitors?', Swords]]
export default function Assistant() {
  const hist = useLoad(() => api.get('/chats')), vs = useLoad(() => api.get('/analyses'))
  const [aid, setAid] = useState(''), [q, setQ] = useState(''), [err, setErr] = useState('')
  const chat = useChat(aid ? Number(aid) : null, () => hist.reload())
  const pick = async (c) => { setErr(''); try { const d = await chat.load(c.id); setAid(d.analysis_id ? String(d.analysis_id) : '') } catch (e) { setErr(e.message) } }
  const del = async (id) => { try { await api.del('/chats/' + id); if (chat.sid === id) chat.reset(); hist.reload() } catch (e) { setErr(e.message) } }
  return (
    <div className="asst"><aside className="hist"><button className="pill" onClick={chat.reset}><Plus size={16} />New chat</button><label className="pill"><Search size={15} /><input aria-label="Search chats" placeholder="Search" value={q} onChange={(e) => setQ(e.target.value)} /></label>
        <h6>Chat history</h6>{(hist.data || []).filter((c) => c.title.toLowerCase().includes(q.toLowerCase())).map((c) => <div key={c.id} className={`h ${chat.sid === c.id ? 'on' : ''}`}><button onClick={() => pick(c)}><MessageSquare size={14} /><span>{c.title}</span></button><button aria-label={`Delete chat ${c.title}`} onClick={() => del(c.id)}><Trash2 size={14} /></button></div>)}{hist.data && !hist.data.length && <p className="sm muted">Your chats appear here.</p>}</aside>
      <section><div className="asst-top"><label>Talk about<select value={aid} onChange={(e) => setAid(e.target.value)}><option value="">Startups in general</option>{(vs.data || []).map((v) => <option key={v.id} value={v.id}>{v.title}</option>)}</select></label></div>
        {err && <p className="err">{err}</p>}
        {chat.msgs.length ? <div className="scroll"><Messages chat={chat} /></div> : <div className="welcome"><Bot size={138} /><h1>How can I help you today?</h1><p className="muted">Describe an idea in a few sentences, or ask a question.</p></div>}
        <Composer chat={chat} />{!chat.msgs.length && <div className="chips c">{ASK.map(([t, I]) => <button key={t} className="chip" onClick={() => chat.send(t)}><I size={14} />{t}</button>)}</div>}
      </section></div>
  )
}
