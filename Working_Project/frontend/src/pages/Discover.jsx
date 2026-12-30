import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, Compass, Flame, MessageSquareWarning, TrendingUp, Users } from 'lucide-react'
import { api } from '../api'
import { useApp } from '../main'
import { Band, Card, Empty, ErrorBox, HBars, Prov, Ring, Spinner } from '../ui'

export default function Discover() {
  const { meta } = useApp(), nav = useNavigate()
  const [f, set] = useState({ industry: 'Healthcare', audience: 'Any', interest: '', country: '' }), [r, setR] = useState(null), [busy, setBusy] = useState(false), [err, setErr] = useState(''), [min, setMin] = useState('')
  async function go(e) { e.preventDefault(); setErr(''); setBusy(true); try { setR(await api.post('/discover', { ...f, country: f.country || null })) } catch (x) { setErr(x.message) } setBusy(false) }
  const use = (o) => nav('/new', { state: { title: o.title, description: o.description, industry: o.industry, country: f.country } })
  const list = r?.opportunities.filter((o) => !min || o.potential.level === min) || []
  return (
    <div className="page"><div className="hero"><div><h1>Opportunity finder</h1><p className="muted">No idea yet? Choose an industry to see growing themes, customer problems and startup concepts.</p></div></div>
      <form className="card finder" onSubmit={go}>
        <label>Industry<select value={f.industry} onChange={(e) => set({ ...f, industry: e.target.value })}>{meta?.industries.map((i) => <option key={i}>{i}</option>)}</select></label>
        <label>Customer type<select value={f.audience} onChange={(e) => set({ ...f, audience: e.target.value })}><option value="Any">Any</option><option value="B2C">People (B2C)</option><option value="B2B">Businesses (B2B)</option></select></label>
        <label>Country<select value={f.country} onChange={(e) => set({ ...f, country: e.target.value })}><option value="">Any</option>{meta?.countries.map((c) => <option key={c}>{c}</option>)}</select></label>
        <label>Your interests (optional)<input maxLength={200} value={f.interest} onChange={(e) => set({ ...f, interest: e.target.value })} placeholder="e.g. rural health, diabetes" /></label>
        <button className="btn" disabled={busy}><Compass size={16} />{busy ? 'Searching' : 'Find opportunities'}</button>
      </form>
      {err && <ErrorBox>{err}</ErrorBox>}{busy && <Spinner text="Looking for opportunities" />}
      {r && !busy && <>
        <div className="g2">
          <Card title="Growing themes" sub={`Growth in share of new ${r.industry} companies, 2024-2026 against 2021-2023`} icon={Flame}>{r.themes.length ? <HBars data={r.themes.slice(0, 7).map((t) => ({ name: t.tag, value: t.lift }))} unit="x" width={165} /> : <Empty title="No theme data">There are too few recent companies in this industry.</Empty>}</Card>
          <Card title="Problems customers face" sub="Quoted from public company descriptions" icon={MessageSquareWarning}><div className="quotes">{r.problems.map((p) => <blockquote key={p.text}>{p.text}<cite><a href={p.url} target="_blank" rel="noreferrer">{p.company}</a>{p.year && `, ${p.year}`}</cite></blockquote>)}{!r.problems.length && <Empty title="None found">Try another industry or interest.</Empty>}</div></Card>
        </div>
        <div className="row sect"><h2 className="grow">Startup concepts</h2><select aria-label="Business potential" value={min} onChange={(e) => setMin(e.target.value)}><option value="">Any potential</option><option>High</option><option>Medium</option><option>Low</option></select></div>
        <p className="muted sm">The first score assumes the plan already names a customer, a price and a differentiator, so a real idea may score lower. Validate the problem with customers first.</p>
        {!list.length && <Empty title="No concepts to show">Change the filters or pick another industry.</Empty>}
        <div className="g2">{list.map((o) => <article key={o.theme + o.audience} className="card opp"><div className="row top-a"><div className="grow"><h3>{o.title}</h3><div className="chips"><span className="chip">{o.theme}</span><span className="chip"><Users size={12} />{o.audience} ({o.audience_type})</span></div></div><Ring score={o.score} size={82} /></div>
          <p>{o.pitch || o.description}</p>
          {o.problem && <p className="prob"><b>Problem in the market</b>{o.problem.text} <a href={o.problem.url} target="_blank" rel="noreferrer">({o.problem.company})</a></p>}
          <p className="sm"><TrendingUp size={14} /> <b>{o.potential.level} potential.</b> {o.potential.reason}</p>
          <p className="sm muted">Revenue: {o.revenue.toLowerCase()}. Similar companies: {o.examples.join(', ')}.</p>
          <div className="row"><Band score={o.score} band={o.band} /><Prov p={o.source} /><span className="grow" /><button className="btn sm" onClick={() => use(o)}>Analyse this<ArrowRight size={14} /></button></div></article>)}</div></>}
      {!r && !busy && <Empty title="Start with an industry">Already have an idea? <Link to="/new">Analyse it instead</Link>.</Empty>}
    </div>
  )
}
