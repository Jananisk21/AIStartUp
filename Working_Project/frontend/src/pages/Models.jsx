import { useState } from 'react'
import { CheckCircle2, CircleDashed, Cpu, Database, History, Radio } from 'lucide-react'
import { api } from '../api'
import { useApp } from '../main'
import { Card, Empty, ErrorBox, Spinner, Src, useLoad } from '../ui'

export default function Models() {
  const { meta } = useApp(), { data, error, reload } = useLoad(() => api.get('/llm')), [res, setRes] = useState({})
  async function test(n) { setRes((r) => ({ ...r, [n]: { busy: true } })); try { const d = await api.post(`/llm/${n}/test`); setRes((r) => ({ ...r, [n]: d })) } catch (e) { setRes((r) => ({ ...r, [n]: { ok: false, message: e.message } })) } reload() }
  if (error) return <ErrorBox retry={reload}>{error}</ErrorBox>
  if (!data) return <Spinner />
  return (
    <div className="page"><div className="hero"><div><h1>AI models and data</h1><p className="muted">Models are tried in order. If none answers, the rule-based writer is used and labelled as such.</p></div></div>
      <div className="g3">{data.providers.map((p) => <div key={p.name} className="card model"><div className="row"><span className="ico"><Cpu size={17} /></span><div className="grow"><h3>{p.label}</h3><span className="muted sm">{p.model}</span></div>{p.configured ? <CheckCircle2 size={19} className="t-good" /> : <CircleDashed size={19} className="muted" />}</div>
        <p className="sm">{p.configured ? (p.ready ? 'Connected' : 'Paused for a minute after an error') : `Not connected. ${p.note}`}</p>
        {res[p.name] && !res[p.name].busy && <p className={`sm ${res[p.name].ok ? 't-good' : 't-bad'}`}>{res[p.name].ok ? `Replied in ${(res[p.name].latency_ms / 1000).toFixed(1)} s: “${res[p.name].message}”` : res[p.name].message}</p>}
        <button className="btn ghost sm" disabled={!p.configured || res[p.name]?.busy} onClick={() => test(p.name)}>{res[p.name]?.busy ? 'Testing' : 'Test connection'}</button></div>)}</div>
      <div className="g2">
        <Card title="Where facts come from" icon={Database}><dl className="defs">
          <dt><Src s="Dataset" /></dt><dd>Counted from {meta?.dataset.companies.toLocaleString()} companies in the public Y Combinator directory (snapshot {meta?.dataset.snapshot_date}) or World Bank population and GDP up to {meta?.dataset.macro_last_year}. The directory covers one accelerator and leans towards the United States.</dd>
          <dt><Src s="Live" /></dt><dd>Fetched when you ask, from Hacker News search and the World Bank API. {meta?.live_enabled ? '' : 'Switched off on this server.'}</dd>
          <dt><Src s="Your inputs" /></dt><dd>Figures and text you entered. Market size and cash projections use only these.</dd>
          <dt><Src s="Rule" /></dt><dd>Fixed rules in the application, such as how demanding a technology is to build.</dd>
          <dt><Src s="AI" /></dt><dd>Written by a language model from the evidence above. Sentences with figures or names that are not in the evidence are removed.</dd></dl></Card>
        <Card title="Recent AI calls" icon={History}>{!data.calls.length ? <Empty title="No calls yet">Calls to AI models are listed here with their result.</Empty> : <div className="tbl"><table><thead><tr><th>Model</th><th>Task</th><th>Result</th><th>Time</th></tr></thead><tbody>{data.calls.map((c, i) => <tr key={i} title={c.detail}><td>{c.model}</td><td>{c.task.replace('_', ' ')}</td><td>{c.status === 'ok' ? 'Used' : c.status === 'rejected' ? 'Rejected by checks' : 'Failed'}</td><td>{(c.latency_ms / 1000).toFixed(1)} s</td></tr>)}</tbody></table></div>}</Card>
      </div>
    </div>
  )
}
