const KEY = 'asi_token'
let token = null
try { token = localStorage.getItem(KEY) } catch { /* storage may be blocked */ }

export const getToken = () => token
export function setToken(t) {
  token = t
  try { t ? localStorage.setItem(KEY, t) : localStorage.removeItem(KEY) } catch { /* keep it in memory */ }
}

async function request(method, url, body, raw) {
  let r
  try {
    r = await fetch('/api' + url, {
      method,
      headers: { ...(body ? { 'Content-Type': 'application/json' } : {}), ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch { throw new Error('The server could not be reached. Check that the backend is running.') }
  if (r.status === 401 && token) { setToken(null); window.dispatchEvent(new Event('signed-out')) }
  if (!r.ok) {
    let msg = `Something went wrong (error ${r.status}).`
    try { const d = await r.json(); if (typeof d.detail === 'string') msg = d.detail } catch { /* no JSON body */ }
    throw new Error(msg)
  }
  if (r.status === 204) return null
  return raw ? r : r.json()
}

export const api = {
  get: (u) => request('GET', u),
  post: (u, b = {}) => request('POST', u, b),
  patch: (u, b) => request('PATCH', u, b),
  del: (u) => request('DELETE', u),
  async download(u) {
    const r = await request('GET', u, null, true)
    const name = /filename="(.+?)"/.exec(r.headers.get('Content-Disposition') || '')?.[1] || 'report.pdf'
    const href = URL.createObjectURL(await r.blob())
    const a = Object.assign(document.createElement('a'), { href, download: name })
    a.click()
    setTimeout(() => URL.revokeObjectURL(href), 5000)
  },
}

export function money(v, cur = 'INR') {
  if (v == null) return '-'
  const s = { INR: '₹', USD: '$', EUR: '€', GBP: '£' }[cur]
  const n = (x) => x.toLocaleString('en-IN', { maximumFractionDigits: 2 })
  const a = Math.abs(v)
  if (cur === 'INR') return a >= 1e7 ? `${s}${n(v / 1e7)} crore` : a >= 1e5 ? `${s}${n(v / 1e5)} lakh` : s + n(Math.round(v))
  return a >= 1e9 ? `${s}${n(v / 1e9)}bn` : a >= 1e6 ? `${s}${n(v / 1e6)}m` : s + Math.round(v).toLocaleString('en-US')
}
export const num = (v) => (v == null ? '-' : Math.round(v).toLocaleString('en-IN'))
export const tone = (s) => (s >= 60 ? 'good' : s >= 45 ? 'warn' : 'bad')
export const day = (s) => new Date(s).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
