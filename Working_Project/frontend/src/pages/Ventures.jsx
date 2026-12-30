import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Search, Trash2 } from 'lucide-react'
import { api, day } from '../api'
import { Band, Empty, ErrorBox, Spinner, useLoad } from '../ui'

export default function Ventures() {
  const { data, error, reload } = useLoad(() => api.get('/analyses'))
  const [q, setQ] = useState(''), [ind, setInd] = useState(''), [sort, setSort] = useState('new'), [ask, setAsk] = useState(null), [err, setErr] = useState('')
  if (error) return <ErrorBox retry={reload}>{error}</ErrorBox>
  if (!data) return <Spinner />
  const list = data.filter((a) => (!ind || a.industry === ind) && (a.title + a.description).toLowerCase().includes(q.toLowerCase())).sort((a, b) => (sort === 'score' ? b.score - a.score : b.id - a.id))
  async function del(id) { setErr(''); try { await api.del('/analyses/' + id); setAsk(null); reload() } catch (e) { setErr(e.message) } }
  return (
    <div className="page"><div className="hero"><div><h1>Your ventures</h1><p className="muted">{data.length} idea{data.length === 1 ? '' : 's'} analysed</p></div></div>
      {err && <ErrorBox>{err}</ErrorBox>}
      {!data.length ? <Empty title="Nothing here yet"><Link to="/new">Analyse your first idea</Link> or <Link to="/discover">find an opportunity</Link>.</Empty> : <>
        <div className="filters"><label className="search"><Search size={15} /><input aria-label="Search ventures" placeholder="Search" value={q} onChange={(e) => setQ(e.target.value)} /></label>
          <select aria-label="Industry" value={ind} onChange={(e) => setInd(e.target.value)}><option value="">All industries</option>{[...new Set(data.map((a) => a.industry))].map((i) => <option key={i}>{i}</option>)}</select>
          <select aria-label="Sort" value={sort} onChange={(e) => setSort(e.target.value)}><option value="new">Newest first</option><option value="score">Highest score</option></select></div>
        {!list.length && <Empty title="No match">Change the search or the filter.</Empty>}
        <div className="g3">{list.map((a) => <article key={a.id} className="card vcard"><div className="row"><span className="chip">{a.industry}</span><span className="grow" /><b className="num">{a.score}</b></div><h3><Link to={`/v/${a.id}`}>{a.title}</Link></h3><p className="muted sm clamp">{a.description}</p>
          <div className="row"><Band score={a.score} band={a.band} /><span className="muted sm grow">{day(a.created_at)}</span>{ask === a.id ? <><button className="btn danger sm" onClick={() => del(a.id)}>Delete</button><button className="btn ghost sm" onClick={() => setAsk(null)}>Keep</button></> : <button className="iconb" aria-label={`Delete ${a.title}`} onClick={() => setAsk(a.id)}><Trash2 size={16} /></button>}</div></article>)}</div></>}
    </div>
  )
}
