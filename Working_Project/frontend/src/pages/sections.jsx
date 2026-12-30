import { useState } from 'react'
import { Link, useOutletContext } from 'react-router-dom'
import { AlertTriangle, ArrowRight, BadgeCheck, CircleCheck, DollarSign, Download, Globe, Layers, Lightbulb, Radio, Search, ShieldAlert, SlidersHorizontal, Target, TrendingUp, Users, Zap } from 'lucide-react'
import { CartesianGrid, Legend, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from 'recharts'
import { api, money, num, tone } from '../api'
import { Band, Bubbles, C, Card, Empty, ErrorBox, HBars, Lines, Needle, Points, Prov, Ring, Src, VBars } from '../ui'
import { Country, MoneyFields, Num, fromApi, toApi } from '../components/InputsForm'

const useA = () => useOutletContext()
const SW = [['strengths', 'Strengths', Zap], ['weaknesses', 'Weaknesses', AlertTriangle], ['opportunities', 'Opportunities', Lightbulb], ['threats', 'Threats', ShieldAlert]]
export const Swot = ({ a, max }) => <div className="swot">{SW.map(([k, n, I]) => <div key={k} className={k}><h4><I size={17} />{n}</h4><Points items={a.swot[k]} max={max} /></div>)}</div>
const Rejected = ({ a, k }) => a.rejected?.[k]?.length > 0 && <p className="sm muted">{a.rejected[k].length} AI sentence{a.rejected[k].length > 1 ? 's were' : ' was'} removed by the fact check.</p>

export function Overview() {
  const { a } = useA(), s = a.score, live = a.competitors.items.filter((c) => c.status !== 'Inactive')
  return (
    <>
      <div className="g2">
        <Card title={`Market size for ${a.title}`} sub="Number of customers, from your own assumptions" className="mid">{a.market_size.tam ? <Bubbles ms={a.market_size} /> : <Empty title="Insufficient information"><Link to="market#size">Enter your assumptions</Link> to calculate the market size.</Empty>}</Card>
        <Card title={`Feasibility of ${a.title}`} className="mid"><Needle value={s.overall} /><p className="muted sm center">Weighted from market demand, competition, finances, technology, scalability and risk. {s.coverage}% of inputs were available.</p></Card>
      </div>
      <Card className="bottom"><span className="kick">The bottom line</span><h3>{a.narrative.bottom_line}</h3><p>{a.narrative.summary}</p><Prov p={a.provenance.summary} /></Card>
      <div className="g3 kpis"><Card><DollarSign /><b>{a.market_size.tam?.value ? money(a.market_size.tam.value, a.financials.currency) : 'Not set'}</b><span>Total market per year (your assumptions)</span></Card>
        <Card><TrendingUp /><b>{a.industry.share_ratio}x</b><span>{a.industry.industry} share of new startups, 2024-2026 against 2021-2023</span></Card><Card><Users /><b>{live.length}</b><span>Close competitors profiled</span></Card></div>
      <Card title="SWOT analysis" sub="Strengths, weaknesses, opportunities and threats" right={<Prov p={a.provenance.swot} />}><Swot a={a} max={3} /></Card>
      <Card title="What the text analysis found" sub={`${a.profile.word_count} words read, plan ${a.profile.completeness}% complete`}><dl className="defs">
        {[['Problem', a.profile.problem.join(' ')], ['Solution', a.profile.solution.join(' ')], ['Differentiator', a.profile.differentiator.join(' ')], ['Customers', a.profile.segments.map((x) => x.name).join(', ')], ['Revenue model', a.profile.revenue_models.join(', ')], ['Technologies', a.profile.technologies.join(', ')]].map(([k, v]) => <div key={k}><dt>{k}</dt><dd className={v ? '' : 'muted'}>{v || 'Not stated in the description'}</dd></div>)}</dl>
        <div className="chips">{a.profile.keyphrases.map((k) => <span key={k.term} className="chip">{k.term}</span>)}</div></Card>
    </>
  )
}

function useRerun() {
  const { a, setA } = useA(), [f, set] = useState(fromApi({ ...a.inputs, country: a.inputs.country || a.country || '' })), [busy, setBusy] = useState(false), [err, setErr] = useState('')
  async function save(keys) { setErr(''); setBusy(true); try { setA(await api.patch('/analyses/' + a.id, { inputs: toApi(f, keys) })) } catch (e) { setErr(e.message) } setBusy(false) }
  return { f, set, busy, err, save }
}

export function Market() {
  const { a } = useA(), m = a.market_size, cur = a.financials.currency, r = useRerun()
  const [live, setLive] = useState(null), [lb, setLb] = useState(false), [le, setLe] = useState(''), [view, setView] = useState('companies')
  async function fetchLive() { setLe(''); setLb(true); try { setLive(await api.get(`/analyses/${a.id}/live`)) } catch (e) { setLe(e.message) } setLb(false) }
  const box = (k, n, d) => <div className={m[k] ? 'has' : ''}><span>{n}</span>{m[k] ? <><b>{m[k].value ? money(m[k].value, cur) : num(m[k].customers)}</b><small>{m[k].value ? `${num(m[k].customers)} customers, value per year` : 'customers'}</small></> : <><b className="ins">Insufficient information</b><small>{d}</small></>}</div>
  return (
    <>
      <div className="sizing" id="size">
        <Card title="Market sizing" sub="Your assumptions, used for the calculation on the right"><form onSubmit={(e) => { e.preventDefault(); r.save(['country', 'target_count', 'target_pct', 'reach_pct', 'share_pct', 'price_monthly']) }}>
          <ol className="steps"><li><b>Total market (TAM)</b><Num f={r.f} set={r.set} k="target_count" label="Number of customers who fit" hint="e.g. 500000" /><p className="or sm"><span>or use a share of the population</span></p><Country f={r.f} set={r.set} /><Num f={r.f} set={r.set} k="target_pct" max={100} label="Share of people who fit (%)" hint="e.g. 2" /></li>
            <li><b>Serviceable market (SAM)</b><Num f={r.f} set={r.set} k="reach_pct" max={100} label="Share you can serve (%)" hint="e.g. 20" /></li><li><b>Obtainable market (SOM)</b><Num f={r.f} set={r.set} k="share_pct" max={100} label="Share you can win (%)" hint="e.g. 5" /><Num f={r.f} set={r.set} k="price_monthly" label={`Price per customer per month (${cur})`} hint="e.g. 999" /></li></ol>
          {r.err && <p className="err">{r.err}</p>}<button className="btn wide" disabled={r.busy}>{r.busy ? 'Calculating' : 'Save and calculate'}</button></form></Card>
        <div><div className="tam">{box('tam', 'TAM', 'Enter a customer count or a population share.')}{box('sam', 'SAM', 'Enter the share you can serve.')}{box('som', 'SOM', 'Enter the share you can win.')}</div>
          <p className="muted sm">{m.population && !m.inputs.target_count ? `Based on a population of ${num(m.population)} in ${m.country} (World Bank, ${m.population_year}). ` : ''}This is arithmetic on your assumptions, not a market forecast.</p>
          <Card title={`${a.industry.industry} startups over time`} sub="Dataset" right={<select aria-label="Measure" value={view} onChange={(e) => setView(e.target.value)}><option value="companies">New companies</option><option value="share">Share of all new companies (%)</option></select>}><VBars data={a.industry.trend} x="year" y={view} label={view === 'share' ? 'Share (%)' : 'New companies'} /></Card>
          <Card title="Themes gaining ground" sub="Share of the industry's new companies, 2024-2026 against 2021-2023"><HBars data={a.rising.map((t) => ({ name: t.tag, value: t.lift }))} unit="x" /></Card></div>
      </div>
      <div className="g2"><Card title="Market insights" icon={Lightbulb} right={<Prov p={a.provenance.market_insights} />}><Points items={a.narrative.market_insights} /><Rejected a={a} k="market_insights" /></Card>
        <Card title="Customer requirements" icon={Users}><Points items={a.narrative.customer_needs} /></Card></div>
      <div className="g2"><Card title="What happened to similar companies" sub={`Status of the ${a.neighbourhood.size} closest matches`}><HBars data={a.neighbourhood.status} color={C.cat[1]} width={90} /></Card>
        <Card title="Where similar companies are" sub="Regions listed in the directory. A company can appear in several"><HBars data={a.neighbourhood.regions} color={C.cat[1]} width={175} /></Card></div>
      {a.macro?.gdp_usd && <Card title={`Economy: ${a.macro.country}`} sub="World Bank data, current US dollars" icon={Globe}><div className="tiles"><div><span>Population ({a.macro.population_year})</span><b>{num(a.macro.population)}</b></div><div><span>GDP per person ({a.macro.gdp_year})</span><b>${a.macro.gdp_per_capita.toLocaleString()}</b></div><div><span>Yearly GDP growth, 5 years</span><b>{a.macro.gdp_cagr5}%</b></div></div><Lines data={a.macro.series} x="year" y="gdp_bn" label="GDP" fmt={(v) => `$${v.toLocaleString()}bn`} left={6} /></Card>}
      <Card title="Problems described by similar companies" sub="Quoted from public company descriptions"><div className="quotes two">{a.problems.map((p) => <blockquote key={p.text}>{p.text}<cite><a href={p.url} target="_blank" rel="noreferrer">{p.company}</a>{p.year && `, ${p.year}`}</cite></blockquote>)}{!a.problems.length && <Empty title="None found">Similar companies do not describe a problem in their public text.</Empty>}</div></Card>
      <Card title="Live signals" sub="Fetched now from Hacker News search and the World Bank" icon={Radio} right={<button className="btn ghost sm" onClick={fetchLive} disabled={lb}>{lb ? 'Fetching' : live ? 'Refresh' : 'Fetch live data'}</button>}>
        {le && <ErrorBox>{le}</ErrorBox>}{!live && !le && <p className="muted">Nothing has been fetched yet.</p>}
        {live && <><p className="sm muted"><Src s="Live" /> {new Date(live.fetched_at).toLocaleString()}</p>{live.errors.map((e) => <p key={e} className="err">{e}</p>)}
          {live.indicators?.length > 0 && <div className="tiles">{live.indicators.map((i) => <div key={i.label}><span>{i.label}, {i.year}</span><b>{i.value}</b></div>)}</div>}
          {live.discussions && (live.discussions.length ? <div className="rows">{live.discussions.map((d) => <a key={d.url} href={d.url} target="_blank" rel="noreferrer"><div className="grow"><b>{d.title}</b><span>{d.date}, {d.points} points, {d.comments} comments</span></div></a>)}</div> : <p className="muted">No matching discussions.</p>)}</>}</Card>
    </>
  )
}

function Finder({ industry }) {
  const [q, setQ] = useState(''), [r, setR] = useState(null), [busy, setBusy] = useState(false), [err, setErr] = useState('')
  async function go(e) { e.preventDefault(); if (q.trim().length < 2) return; setErr(''); setBusy(true); try { setR(await api.get(`/companies/search?q=${encodeURIComponent(q)}`)) } catch (x) { setErr(x.message) } setBusy(false) }
  return (
    <Card title="Find a competitor" sub="Search by name, website or what it does"><form className="find" onSubmit={go}><input aria-label="Competitor" value={q} onChange={(e) => setQ(e.target.value)} placeholder="e.g. stripe.com or payroll" /><button className="btn" disabled={busy} aria-label="Search"><Search size={16} /></button></form>
      {err && <p className="err">{err}</p>}{r && <div className="rows small">{r.slice(0, 6).map((c) => <a key={c.url} href={c.url} target="_blank" rel="noreferrer"><div className="grow"><b>{c.name}{c.exact && <BadgeCheck size={13} />}</b><span>{c.one_liner}</span></div><em>{c.status}</em></a>)}{!r.length && <p className="muted sm">No match in the dataset.</p>}</div>}</Card>
  )
}
export function Competitors() {
  const { a } = useA(), all = a.competitors.items
  const [st, setSt] = useState('open'), [sort, setSort] = useState('similarity'), [i, setI] = useState(0)
  const list = all.filter((c) => st === 'all' || (st === 'open' ? c.status !== 'Inactive' : c.status === 'Inactive')).sort((x, y) => (y[sort] || 0) - (x[sort] || 0))
  const c = list[Math.min(i, list.length - 1)], live = all.filter((x) => x.status !== 'Inactive').slice(0, 5), terms = a.competitors.gap
  return (
    <>
      <div className="g-2-1 wide">
        <div>
          <Card title="Closest companies" sub="Matched by the meaning of the description. Select one for details" right={<div className="row"><select aria-label="Status" value={st} onChange={(e) => { setSt(e.target.value); setI(0) }}><option value="open">Operating or acquired</option><option value="closed">Inactive</option><option value="all">All</option></select><select aria-label="Sort by" value={sort} onChange={(e) => { setSort(e.target.value); setI(0) }}><option value="similarity">Closest match</option><option value="team_size">Largest team</option></select></div>}>
            {!list.length ? <Empty title="No close company found">This can mean a new niche, or that the dataset does not cover it.</Empty> : <div className="comps">{list.map((x, k) => <button key={x.company_id} className={x === c ? 'on' : ''} onClick={() => setI(k)}><i style={{ background: ['#c0268d', '#0d9488', '#9333ea', '#db2777'][k % 4] }}>{x.name[0]}</i><b>{x.name}</b><span>{x.one_liner}</span><em>{x.similarity}% match</em></button>)}</div>}
          </Card>
          {c && <Card title={c.name} sub={`${c.status}, ${c.batch}${c.team_size ? `, team of ${c.team_size}` : ''}${c.location ? `, ${c.location}` : ''}`} right={<a className="link" href={c.url} target="_blank" rel="noreferrer">Directory page</a>}>
            <p>{c.one_liner}</p><div className="g2 in"><div><h4>Strengths</h4><ul className="ic g">{c.strengths.map((s) => <li key={s}><CircleCheck size={16} />{s}</li>)}</ul></div><div><h4>Weaknesses</h4><ul className="ic r">{c.weaknesses.map((s) => <li key={s}><AlertTriangle size={16} />{s}</li>)}</ul></div></div>
            <dl className="defs"><div><dt>Pricing</dt><dd>{c.pricing || 'Not in the dataset. Check the company website.'}</dd></div><div><dt>Revenue clues</dt><dd>{c.revenue_signals.join(', ') || 'None in the public description'}</dd></div><div><dt>Positioning</dt><dd>{c.tags.join(', ') || '-'}</dd></div></dl></Card>}
        </div>
        <div><Finder /><Card title="Recommended strategy" right={<Prov p={a.provenance.recommendations} />}><ul className="ic a">{a.narrative.recommendations.slice(0, 4).map((r) => <li key={r.text}><CircleCheck size={17} />{r.text}</li>)}</ul></Card>
          <Card title="How crowded is it?"><div className="tiles t2"><div><span>Crowding</span><b>{a.competitors.crowding}%</b></div><div><span>Distinct terms</span><b>{a.competitors.uniqueness}%</b></div></div><p className="sm muted">Crowding is the share of dataset companies whose surroundings are less crowded than this idea. Distinct terms are key terms that a quarter or fewer of close competitors mention.</p></Card></div>
      </div>
      {live.length > 0 && <Card title="Content gap" sub="Which of your key terms close competitors mention in their public descriptions"><div className="tbl"><table className="matrix"><thead><tr><th>Your key term</th><th>You</th>{live.map((x) => <th key={x.company_id}>{x.name}</th>)}<th>Gap</th></tr></thead><tbody>{terms.map((t) => <tr key={t.term}><td>{t.term}</td><td><i className="yes">Yes</i></td>{live.map((x) => <td key={x.company_id}>{x.covers[t.term] ? <i className="yes">Yes</i> : <i className="no">No</i>}</td>)}<td>{t.gap ? <b className="t-good">Gap</b> : ''}</td></tr>)}</tbody></table></div></Card>}
      {a.niches.clusters.length > 0 && <Card title="Competitive map" sub="Similar companies grouped by topic. Closer dots have more similar descriptions" icon={Layers}><div className="g-2-1"><ResponsiveContainer width="100%" height={330}><ScatterChart margin={{ left: -30, right: 10, top: 10 }}><CartesianGrid stroke={C.grid} /><XAxis dataKey="x" type="number" tick={false} axisLine={false} /><YAxis dataKey="y" type="number" tick={false} axisLine={false} />
        <Tooltip cursor={false} content={({ payload }) => payload?.[0] ? <div className="tt"><b>{payload[0].payload.name}</b><br />{payload[0].payload.status}</div> : null} /><Legend wrapperStyle={{ fontSize: 12 }} />{a.niches.clusters.map((k) => <Scatter key={k.id} name={k.label} data={a.niches.points.filter((p) => p.cluster === k.id)} fill={C.cat[k.id]} shape={['circle', 'square', 'triangle', 'diamond'][k.id]} stroke="#1c1222" isAnimationActive={false} />)}</ScatterChart></ResponsiveContainer>
        <div className="rows small">{a.niches.clusters.map((k) => <div key={k.id}><div className="grow"><b>{k.label}</b><span>{k.companies} companies, {k.active_rate}% active. {k.examples.join(', ')}</span></div></div>)}</div></div></Card>}
      <Card title="SWOT analysis" sub="For your idea" right={<Prov p={a.provenance.swot} />}><Swot a={a} /><Rejected a={a} k="swot" /></Card>
    </>
  )
}

export function Feasibility() {
  const { a } = useA(), s = a.score, r = useRerun(), [open, setOpen] = useState(0), [w, setW] = useState(Object.fromEntries(s.parameters.map((p) => [p.key, Math.round(p.weight * 100)]))), [sim, setSim] = useState(null), [e, setE] = useState('')
  async function test() { setE(''); try { setSim(await api.post(`/analyses/${a.id}/reweight`, { weights: w })) } catch (x) { setE(x.message) } }
  const p = s.parameters[open], top = [...s.parameters].sort((x, y) => x.score - y.score).slice(0, 2)
  return (
    <>
      <Card className="verdict"><Ring score={s.overall} size={190} label={s.band} /><div><span className={`big-band ${tone(s.overall)}`}><CircleCheck size={19} />{s.band}</span><h2>{a.narrative.bottom_line}</h2>{top.map((t) => <p key={t.key}><b className={`t-${tone(t.score)}`}>{t.label}</b> scores {t.score}. {[...t.components].filter((c) => c.value != null).sort((x, y) => x.value - y.value)[0].reason}</p>)}{s.improvements[0] && <p><Target size={15} /> <b>Start here:</b> {s.improvements[0].action} <ArrowRight size={13} /> Week 1</p>}<p className="muted sm">{s.explanation}</p></div></Card>
      <div className="feas"><div className="params">{s.parameters.map((q, i) => <button key={q.key} className={i === open ? 'on' : ''} onClick={() => setOpen(i)}><i className={`dot ${tone(q.score)}`} /><span>{q.label}</span><b>{q.score}</b></button>)}</div>
        <Card title={p.label} sub={`Weight ${Math.round(p.weight * 100)}%, ${Math.round(p.coverage * 100)}% of its inputs known`} right={<Band score={p.score} band={`${p.score} / 100`} />}>{p.components.map((c) => <div key={c.name} className="comp"><div className="row"><b className="grow">{c.name}</b><Src s={c.source} /><b className="num">{c.value == null ? 'Unknown' : Math.round(c.value * 100)}</b></div><div className="bar"><i className={c.value == null ? '' : tone(c.value * 100)} style={{ width: `${(c.value || 0) * 100}%` }} /></div><p className="sm muted">{c.reason} This makes up {Math.round(c.weight * 100)}% of the area.</p></div>)}</Card></div>
      <div className="g2"><Card title="All six areas"><HBars data={s.parameters.map((q) => ({ name: q.label, value: q.score }))} byScore domain={[0, 100]} height={260} /></Card>
        <Card title="How to raise the score" sub="Largest possible gain first" icon={TrendingUp}><ul className="gain">{s.improvements.map((t) => <li key={t.component}><b>+{t.max_gain}</b><div>{t.action}<span className="muted sm">{t.parameter}: {t.component.toLowerCase()}</span></div></li>)}{!s.improvements.length && <li>Every known component already scores 70 or more.</li>}</ul></Card></div>
      <div className="g2"><Card title="Update your figures" sub="The full analysis runs again" icon={DollarSign}><form onSubmit={(x) => { x.preventDefault(); r.save(['currency', 'stage', 'technical_team', 'budget', 'monthly_cost', 'price_monthly', 'customers_year1']) }}><MoneyFields f={r.f} set={r.set} />{r.err && <p className="err">{r.err}</p>}<button className="btn" disabled={r.busy}>{r.busy ? 'Scoring again' : 'Save and score again'}</button></form></Card>
        <Card title="Try other weights" sub="See how much the result depends on the weights. Nothing is saved" icon={SlidersHorizontal}>{s.parameters.map((q) => <label key={q.key} className="slide"><span>{q.label}</span><input type="range" min="0" max="50" value={w[q.key]} onChange={(x) => setW({ ...w, [q.key]: Number(x.target.value) })} /><b>{w[q.key]}</b></label>)}{e && <p className="err">{e}</p>}<div className="row"><button className="btn ghost" onClick={test}>Test these weights</button>{sim && <p>Score would be <b>{sim.overall}</b> ({sim.band.toLowerCase()}) instead of {s.overall}.</p>}</div></Card></div>
      <Card title="Risk assessment" icon={ShieldAlert}><div className="tbl"><table><thead><tr><th>Risk</th><th>Level</th><th>Why</th><th>What to do</th></tr></thead><tbody>{a.risks.map((x) => <tr key={x.name}><td><b>{x.name}</b></td><td><span className={`band ${x.level === 'High' ? 'bad' : x.level === 'Medium' ? 'warn' : 'good'}`}>{x.level}</span></td><td>{x.why}</td><td>{x.action}</td></tr>)}</tbody></table></div></Card>
    </>
  )
}

export function Plan() {
  const { a } = useA(), f = a.financials
  return (
    <>
      <Card title="Customer segments" sub="Named in your description, or served by similar companies" icon={Users}><div className="g3 in">{a.segments.map((s) => <div key={s.name} className="seg"><div className="row"><b className="grow">{s.name}</b><span className={`chip ${s.stated ? 'p' : ''}`}>{s.priority}</span></div><p className="sm muted">{s.type}. {s.similar_companies} of {a.neighbourhood.size} similar companies serve them.</p><ul className="ic a">{s.needs.map((n) => <li key={n}><CircleCheck size={14} />{n}</li>)}</ul></div>)}{!a.segments.length && <Empty title="No segment found">Name your target customer in the description.</Empty>}</div></Card>
      <div className="g2"><Card title="Business model options">{a.business_models.map((m) => <div key={m.name} className="comp"><div className="row"><b className="grow">{m.name}</b><b className="num">{m.fit}%</b></div><div className="bar"><i className="acc" style={{ width: m.fit + '%' }} /></div><p className="sm muted">{m.description} {m.why}</p></div>)}<Src s="Rule" /></Card>
        <Card title="Financial view" sub="Only your own figures are used">{f.missing.length > 0 && <Empty title="Some figures are missing">Add {f.missing.join(', ')} on the <Link to="../feasibility">Feasibility page</Link>.</Empty>}<div className="tiles t2"><div><span>Runway without income</span><b>{f.runway_months ? `${f.runway_months} months` : '-'}</b></div><div><span>Customers to break even</span><b>{num(f.break_even_customers)}</b></div></div>{f.projection.length > 0 && <><h4>Cash balance over 12 months</h4><Lines data={f.projection.map((p) => ({ ...p, m: 'M' + p.month }))} x="m" y="cash" label="Cash" fmt={(v) => money(v, f.currency)} left={14} height={210} /><p className="sm muted">{f.assumption}</p></>}</Card></div>
      <Card title="Business model canvas"><div className="canvas">{a.canvas.map((b) => <div key={b.block}><h4>{b.block}</h4>{b.items.map((i) => <p key={i}>{i}</p>)}</div>)}</div></Card>
      <Card title="Action plan" sub="First 12 weeks"><ol className="plan">{a.action_plan.map((s) => <li key={s.title}><span>{s.when}</span><div><b>{s.title}</b><p>{s.detail}</p></div></li>)}</ol></Card>
    </>
  )
}

const PARTS = ['Startup idea overview', 'Executive summary', 'Market intelligence', 'Industry trends', 'Target customers', 'Customer segmentation', 'Competitor analysis', 'SWOT analysis', 'Feasibility assessment', 'Financial considerations', 'Risk assessment', 'Business model suggestions', 'Recommendations', 'Final feasibility score', 'Data sources']
export function Report() {
  const { a, download, dl } = useA(), [t, setT] = useState('Summary')
  return (
    <div className="g-2-1 wide"><div><div className="tabs" role="tablist">{['Summary', 'Recommendations', 'Data quality'].map((x) => <button key={x} role="tab" aria-selected={t === x} className={t === x ? 'on' : ''} onClick={() => setT(x)}>{x}</button>)}</div>
      {t === 'Summary' && <><Card className="verdict sm-v"><Ring score={a.score.overall} size={150} label={a.score.band} /><div><h2>{a.narrative.bottom_line}</h2><p>{a.narrative.summary}</p><Prov p={a.provenance.summary} /></div></Card><Card title="SWOT in brief"><Swot a={a} max={2} /></Card></>}
      {t === 'Recommendations' && <Card title="Recommendations" right={<Prov p={a.provenance.recommendations} />}><Points items={a.narrative.recommendations} /><Rejected a={a} k="recommendations" /></Card>}
      {t === 'Data quality' && <Card title="Data quality"><dl className="defs"><div><dt>Company data</dt><dd>{a.data_meta.companies.toLocaleString()} companies, snapshot of {a.data_meta.snapshot_date}. One accelerator, mostly United States and technology.</dd></div><div><dt>Economic data</dt><dd>World Bank, up to {a.data_meta.macro_last_year}.</dd></div><div><dt>Scoring inputs known</dt><dd>{a.score.coverage}%</dd></div><div><dt>Text written by</dt><dd>{[...new Set(Object.values(a.provenance).map((p) => p.label))].join('; ')}</dd></div><div><dt>Not covered</dt><dd>Market revenue figures, private financials and most local competitors.</dd></div></dl></Card>}</div>
      <div><Card title="Full report" sub={`PDF, ${PARTS.length} sections`}><ol className="toc">{PARTS.map((p) => <li key={p}>{p}</li>)}</ol><button className="btn wide" onClick={download} disabled={dl}><Download size={16} />{dl ? 'Preparing' : 'Download PDF'}</button></Card></div></div>
  )
}
