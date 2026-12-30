import { useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { Check, ChevronDown, Sparkles, X } from 'lucide-react'
import { api } from '../api'
import { useApp } from '../main'
import { BLANK, Country, MoneyFields, toApi } from '../components/InputsForm'

const STEPS = ['Reading your description', 'Measuring the market', 'Matching competitors', 'Scoring feasibility', 'Writing the insights']
export default function NewAnalysis() {
  const { meta } = useApp(), nav = useNavigate(), st = useLocation().state || {}
  const [title, setTitle] = useState(st.title || ''), [text, setText] = useState(st.description || ''), [ind, setInd] = useState(st.industry || '')
  const [f, setF] = useState({ ...BLANK, country: st.country || '' }), [llm, setLlm] = useState(''), [prov, setProv] = useState([])
  const [more, setMore] = useState(false), [x, setX] = useState(null), [busy, setBusy] = useState(false), [step, setStep] = useState(0), [err, setErr] = useState('')
  useEffect(() => { api.get('/llm').then((d) => setProv(d.providers.filter((p) => p.configured))).catch(() => {}) }, [])
  useEffect(() => {
    if (text.trim().length < 50) { setX(null); return }
    let on = true
    const t = setTimeout(() => api.post('/analyses/extract', { description: text }).then((d) => on && setX(d)).catch(() => {}), 500)
    return () => { on = false; clearTimeout(t) }
  }, [text])
  useEffect(() => { if (!busy) return; const t = setInterval(() => setStep((s) => Math.min(s + 1, 4)), 900); return () => clearInterval(t) }, [busy])
  async function example() {
    try { const all = await api.get('/samples'), s = all.filter((x) => x.description !== text)[Math.floor(Math.random() * (all.length - 1))]; setTitle(s.title); setText(s.description); setInd('') } catch (e) { setErr(e.message) }
  }
  async function submit(e) {
    e.preventDefault(); setErr(''); setBusy(true); setStep(0)
    try { const r = await api.post('/analyses', { title, description: text, industry: ind || null, inputs: toApi(f), llm: llm || null }); nav('/v/' + r.id) } catch (e2) { setErr(e2.message); setBusy(false) }
  }
  const left = 50 - text.trim().length
  return (
    <div className="page narrow">
      <div className="lead"><span className="lead-i"><Sparkles size={30} /></span><h1>Turn your idea into a data-backed plan</h1><p>The more detail you give, the more of the score can be calculated.</p></div>
      {busy ? <div className="card working" role="status"><h3>Analysing your idea</h3>{STEPS.map((s, i) => <p key={s} className={i < step ? 'done' : i === step ? 'now' : ''}>{i < step ? <Check size={16} /> : <i />}{s}</p>)}<p className="muted sm">This takes a few seconds, or longer when an AI model writes the text.</p></div> :
        <form className="card pad" onSubmit={submit}>
          {err && <p className="err" role="alert">{err}</p>}
          <p className="sm muted">Want to see how it works first? <button type="button" className="link" onClick={example}>Fill in an example</button></p>
          <label>Title (optional)<input maxLength={120} value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Demand planner for restaurants" /></label>
          <label><span>Describe your business idea <u>*</u></span><textarea required rows={7} maxLength={2000} value={text} onChange={(e) => setText(e.target.value)} placeholder="What problem are you solving? Who is your target customer? What makes your solution different? How will it make money?" /></label>
          <div className={`count ${left > 0 ? 'bad' : ''}`}><span>{text.length} / 2000 characters</span>{left > 0 && <span>{left} more characters needed</span>}</div>
          {x && <div className="read"><b>What we understand so far</b><div>{Object.entries(x.checks).map(([k, v]) => <span key={k} className={v ? 'yes' : 'no'}>{v ? <Check size={13} /> : <X size={13} />}{k}</span>)}</div><p className="sm muted">Likely industry: {x.industry_ranking[0].industry} ({Math.round(x.industry_ranking[0].probability * 100)}%).{x.segments.length > 0 && ` Customers: ${x.segments.map((s) => s.name.toLowerCase()).join(', ')}.`}</p></div>}
          <div className="fields"><label>Industry<select value={ind} onChange={(e) => setInd(e.target.value)}><option value="">Detect from the text</option>{meta?.industries.map((i) => <option key={i}>{i}</option>)}</select></label><Country f={f} set={setF} />
            <label>Insights written by<select value={llm} onChange={(e) => setLlm(e.target.value)}><option value="">{prov.length ? 'First available AI model' : 'Rule-based writer (no AI model connected)'}</option>{prov.map((p) => <option key={p.name} value={p.name}>{p.label}: {p.model}</option>)}{prov.length > 0 && <option value="none">Rule-based writer only</option>}</select></label></div>
          <button type="button" className={`more ${more ? 'on' : ''}`} aria-expanded={more} onClick={() => setMore(!more)}>Add team and money details (optional)<ChevronDown size={17} /></button>
          {more && <MoneyFields f={f} set={setF} />}
          <button className="btn wide big" disabled={left > 0}><Sparkles size={17} />Analyse my idea</button>
        </form>}
    </div>
  )
}
