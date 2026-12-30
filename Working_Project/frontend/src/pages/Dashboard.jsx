import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowUpRight, BarChart3, Bot, Compass, FileText, Gauge as G, LineChart, Sparkles, Swords } from 'lucide-react'
import { api, day } from '../api'
import { Band, Card, Empty, ErrorBox, Gauge, Lines, Spinner, useLoad } from '../ui'
import { useApp } from '../main'

export default function Dashboard() {
  const { user, meta } = useApp()
  const { data: d, error, reload } = useLoad(() => api.get('/dashboard'))
  const [ind, setInd] = useState('Fintech')
  const t = useLoad(() => api.get('/industries/' + encodeURIComponent(ind)), [ind])
  if (error) return <ErrorBox retry={reload}>{error}</ErrorBox>
  if (!d) return <Spinner />
  const last = d.recent[0], to = (s) => (last ? `/v/${last.id}/${s}` : '/new')
  const mods = [['Market intelligence', 'Trends and market size', LineChart, to('market'), 'a'], ['Competitors and SWOT', 'Who is already there', Swords, to('competitors'), 'b'], ['Feasibility', 'Six-part score', G, to('feasibility'), 'a'], ['Final report', 'Download as PDF', FileText, to('report'), 'b']]
  return (
    <div className="page">
      <div className="hero"><div><h1>{user.is_guest ? 'Welcome' : `Hello, ${user.name.split(' ')[0]}`}</h1><p className="muted">Evaluate a startup idea, or find one, using data from {d.companies.toLocaleString()} real companies.</p></div><Link to="/new" className="btn"><Sparkles size={16} />Analyse an idea</Link></div>
      {user.is_guest && <div className="note">You are in a guest session. Your work is lost when you sign out. Create an account to keep it.</div>}
      <div className="g4">{mods.map(([n, s, I, u, k]) => <Link key={n} to={u} className="mod"><div><b>{n}</b><span>{s}</span></div><i className={k}><I size={18} /></i><em>{last ? 'Open' : 'Start with an idea'}<ArrowUpRight size={14} /></em></Link>)}</div>
      <div className="g-2-1">
        <Card title="Startup activity by industry" sub="New companies per year in the dataset" icon={BarChart3} right={<select aria-label="Industry" value={ind} onChange={(e) => setInd(e.target.value)}>{(meta?.industries || [ind]).map((x) => <option key={x}>{x}</option>)}</select>}>
          {t.error ? <ErrorBox retry={t.reload}>{t.error}</ErrorBox> : !t.data ? <Spinner /> : <>
            <div className="tiles"><div className="on"><span>Companies</span><b>{t.data.companies.toLocaleString()}</b></div><div><span>Share 2024-2026</span><b>{t.data.recent_share}%</b></div><div><span>Share 2021-2023</span><b>{t.data.previous_share}%</b></div><div><span>Still active</span><b>{t.data.active_rate}%</b></div></div>
            <Lines data={t.data.trend} x="year" y="companies" label="New companies" height={215} left={-22} /></>}
        </Card>
        <Card title="Average feasibility" sub="Across your ventures" icon={G}><Gauge value={d.average} label="Average score" /><div className="mini"><div><span>Ideas analysed</span><b>{d.analyses}</b></div><div><span>Concepts found</span><b>{d.opportunities}</b></div></div>{d.best && <p className="sm muted center">Best so far: <Link to={`/v/${d.best.id}`}>{d.best.title}</Link> ({d.best.score})</p>}</Card>
      </div>
      <div className="g-2-1">
        <Card title="Recent ventures" right={d.analyses > 0 && <Link className="link" to="/ventures">See all</Link>}>
          {!d.recent.length ? <Empty title="No ideas analysed yet">Describe an idea in a few sentences to see its market, competitors and score. <Link to="/new">Start now</Link></Empty> :
            <div className="rows">{d.recent.map((r) => <Link key={r.id} to={`/v/${r.id}`}><div className="grow"><b>{r.title}</b><span>{r.industry}, {day(r.created_at)}</span></div><Band score={r.score} band={r.band} /><b className="num">{r.score}</b></Link>)}</div>}
        </Card>
        <Card title="Other ways to start"><div className="rows"><Link to="/discover"><Compass size={19} /><div className="grow"><b>Find an opportunity</b><span>Browse growing themes by industry</span></div></Link><Link to="/assistant"><Bot size={19} /><div className="grow"><b>Ask the assistant</b><span>{d.models_ready ? `${d.models_ready} AI model${d.models_ready > 1 ? 's' : ''} connected` : 'Built-in guidance, no AI model connected'}</span></div></Link></div></Card>
      </div>
    </div>
  )
}
