import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { Outlet, useLocation, useOutletContext, useParams, Link } from 'react-router-dom'
import { Check, Download, Info, Pencil, X } from 'lucide-react'
import { api } from '../api'
import { ErrorBox, Spinner, useLoad } from '../ui'
import { SECTIONS } from '../components/Layout'
import ChatWidget from '../components/ChatWidget'

export default function Venture() {
  const { id } = useParams(), { setCrumb } = useOutletContext(), path = useLocation().pathname.split('/')[3] || ''
  const { data: a, error, reload, setData } = useLoad(() => api.get('/analyses/' + id), [id])
  const [edit, setEdit] = useState(null), [dl, setDl] = useState(false), [err, setErr] = useState(''), [slot, setSlot] = useState(null)
  useEffect(() => { setSlot(document.getElementById('top-actions')) }, [])
  useEffect(() => { if (a) setCrumb(a.title); return () => setCrumb(null) }, [a?.title])
  if (error) return <ErrorBox retry={reload}>{error}</ErrorBox>
  if (!a) return <Spinner text="Opening analysis" />
  async function rename(e) { e.preventDefault(); if (!edit.trim()) return; try { setData(await api.patch('/analyses/' + id, { title: edit.trim() })); setEdit(null) } catch (x) { setErr(x.message) } }
  async function download() { setErr(''); setDl(true); try { await api.download(`/analyses/${id}/report.pdf`) } catch (x) { setErr(x.message) } setDl(false) }
  const i = SECTIONS.findIndex(([p]) => p === path), next = SECTIONS[i + 1]
  return (
    <>
      {slot && createPortal(<button className="btn ghost sm" onClick={download} disabled={dl}><Download size={15} />{dl ? 'Preparing' : 'Download PDF'}</button>, slot)}
      <div className="banner"><div>{edit == null ? <h1>{a.title}<button onClick={() => setEdit(a.title)} aria-label="Rename"><Pencil size={14} /></button></h1> :
        <form onSubmit={rename}><input autoFocus aria-label="Title" maxLength={120} value={edit} onChange={(e) => setEdit(e.target.value)} /><button aria-label="Save"><Check size={15} /></button><button type="button" aria-label="Cancel" onClick={() => setEdit(null)}><X size={15} /></button></form>}
        <span className="tag"><Info size={13} />Industry: <b>{a.industry.industry}</b>{a.industry_source === 'classifier' && ' (detected)'}</span></div><p>{a.description}</p></div>
      <div className="page">{err && <ErrorBox>{err}</ErrorBox>}
        <div className="row sect-h"><h1 className="grow">{SECTIONS[i]?.[1]}</h1>{next && <Link className="link" to={`/v/${id}/${next[0]}`}>Next: {next[1]}</Link>}</div>
        <Outlet context={{ a, setA: setData, download, dl }} /></div>
      <ChatWidget key={a.id} venture={a} />
    </>
  )
}
