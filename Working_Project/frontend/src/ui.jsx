import { useEffect, useState } from 'react'
import { AlertCircle, Database, PenLine, Radio, Ruler, Sparkles } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, Cell, LabelList, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { tone } from './api'

export const C = { accent: '#e040a0', good: '#34d399', warn: '#fbbf24', bad: '#f87171', grid: '#35213d', ink: '#b39fb9', cat: ['#e040a0', '#2dd4bf', '#fbbf24', '#c084fc'] }

export function useLoad(fn, deps = []) {
  const [s, set] = useState({ loading: true })
  const [n, bump] = useState(0)
  useEffect(() => {
    let on = true
    set((p) => ({ ...p, loading: true, error: null }))
    fn().then((data) => on && set({ data })).catch((e) => on && set({ error: e.message }))
    return () => { on = false }
  }, [...deps, n])
  return { ...s, reload: () => bump((x) => x + 1), setData: (data) => set({ data }) }
}

export const Card = ({ title, sub, icon: I, right, children, className = '' }) => (
  <section className={`card ${className}`}>
    {(title || right) && <header className="card-h">{I && <span className="ico"><I size={17} /></span>}<div className="grow">{title && <h3>{title}</h3>}{sub && <p className="muted sm">{sub}</p>}</div>{right}</header>}
    {children}
  </section>
)
export const Spinner = ({ text = 'Loading' }) => <div className="spin" role="status"><i />{text}</div>
export const ErrorBox = ({ children, retry }) => <div className="err" role="alert"><AlertCircle size={17} /><span>{children}</span>{retry && <button className="btn ghost sm" onClick={retry}>Try again</button>}</div>
export const Empty = ({ title, children }) => <div className="empty"><b>{title}</b><p className="muted">{children}</p></div>
export const Band = ({ score, band }) => <span className={`band ${tone(score)}`}>{band}</span>

const SRC = { Dataset: [Database, 'data'], Rule: [Ruler, 'rule'], Score: [Ruler, 'rule'], 'Your description': [PenLine, 'you'], 'Your inputs': [PenLine, 'you'], Live: [Radio, 'live'] }
export function Src({ s }) {
  const [I, k] = s?.startsWith('AI') ? [Sparkles, 'ai'] : SRC[s] || [Database, 'data']
  return <span className={`src ${k}`}><I size={11} />{s}</span>
}
export const Prov = ({ p }) => p && <span className={`src ${p.type === 'ai' ? 'ai' : 'rule'}`}>{p.type === 'ai' ? <Sparkles size={11} /> : <Ruler size={11} />}{p.label}</span>
export const Points = ({ items, max }) => <ul className="points">{items.slice(0, max).map((x, i) => <li key={i}><span>{x.text}</span><Src s={x.source} /></li>)}</ul>

export function Ring({ score, size = 168, label }) {
  const r = 42, len = 2 * Math.PI * r
  return (
    <div className={`ring ${tone(score)}`} style={{ width: size, height: size }} role="img" aria-label={`Score ${score} out of 100`}>
      <svg viewBox="0 0 100 100"><circle cx="50" cy="50" r={r} className="track" /><circle cx="50" cy="50" r={r} className="val" strokeDasharray={`${(len * score) / 100} ${len}`} transform="rotate(-90 50 50)" /></svg>
      <div><b>{score}</b><span>/100</span>{label && <em>{label}</em>}</div>
    </div>
  )
}

export function Gauge({ value, label, segments = 17 }) {
  const on = Math.round((value ?? 0) / 100 * segments)
  return (
    <div className="gauge" role="img" aria-label={`${label}: ${value ?? 'no value yet'}`}>
      <svg viewBox="0 0 220 122">{Array.from({ length: segments }, (_, i) => (
        <rect key={i} x="104" y="8" width="11.5" height="32" rx="5" fill={i < on ? `var(--${tone(value)})` : '#2b1c33'} transform={`rotate(${-84 + (168 / (segments - 1)) * i} 110 112)`} />))}</svg>
      <div><span className="muted sm">{label}</span><b>{value ?? '-'}</b></div>
    </div>
  )
}

/* three-zone needle gauge: high risk, needs work to promising, strong */
export function Needle({ value }) {
  const pt = (d, r) => [100 + r * Math.cos(Math.PI * (1 - d / 100)), 100 - r * Math.sin(Math.PI * (1 - d / 100))]
  const arc = (a, b, r) => { const [x1, y1] = pt(a, r), [x2, y2] = pt(b, r), [x3, y3] = pt(b, 38), [x4, y4] = pt(a, 38); return `M${x1} ${y1}A${r} ${r} 0 0 1 ${x2} ${y2}L${x3} ${y3}A38 38 0 0 0 ${x4} ${y4}Z` }
  const zone = value < 45 ? 0 : value < 75 ? 1 : 2, [nx, ny] = pt(value, 76)
  return (
    <div className="needle" role="img" aria-label={`Feasibility ${value} percent`}>
      <svg viewBox="0 0 200 112">
        <path d={arc(0, 45, zone === 0 ? 98 : 90)} fill="#6b164e" /><path d={arc(45, 75, zone === 1 ? 98 : 90)} fill="#a62678" /><path d={arc(75, 100, zone === 2 ? 98 : 90)} fill="#e040a0" />
        <line x1="100" y1="100" x2={nx} y2={ny} stroke="#1c1222" strokeWidth="5" strokeLinecap="round" /><line x1="100" y1="100" x2={nx} y2={ny} stroke="#f9a8d4" strokeWidth="2.6" strokeLinecap="round" /><circle cx="100" cy="100" r="5" fill="#f9a8d4" />
        <text x="20" y="110">0</text><text x="180" y="110" textAnchor="end">100</text>
      </svg>
      <b>{value}%</b>
    </div>
  )
}

const tip = { contentStyle: { borderRadius: 10, background: '#22152a', border: '1px solid #592e5f', color: '#f5eef7', fontSize: 12.5, boxShadow: '0 6px 20px rgba(0,0,0,.45)' }, itemStyle: { color: '#f9a8d4' }, labelStyle: { color: '#f5eef7' }, cursor: { fill: 'rgba(219,39,119,.12)' } }
const axis = { tick: { fontSize: 11.5, fill: C.ink }, axisLine: false, tickLine: false }
export function HBars({ data, x = 'value', y = 'name', height, color = C.accent, unit = '', byScore, domain, width = 150 }) {
  return (
    <ResponsiveContainer width="100%" height={height || data.length * 34 + 28}>
      <BarChart data={data} layout="vertical" margin={{ left: 0, right: 46, top: 2, bottom: 0 }}>
        <CartesianGrid horizontal={false} stroke={C.grid} /><XAxis type="number" {...axis} domain={domain} unit={unit} /><YAxis type="category" dataKey={y} width={width} {...axis} />
        <Tooltip {...tip} formatter={(v) => [`${v}${unit}`, '']} separator="" />
        <Bar dataKey={x} barSize={15} radius={[0, 4, 4, 0]} fill={color} isAnimationActive={false}>{byScore && data.map((d, i) => <Cell key={i} fill={C[tone(d[x])]} />)}<LabelList dataKey={x} position="right" formatter={(v) => `${v}${unit}`} style={{ fontSize: 11.5, fill: '#f0e4f4' }} /></Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}
export function VBars({ data, x, y, label, height = 240, color = C.accent }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ left: -18, right: 6, top: 8 }}><CartesianGrid vertical={false} stroke={C.grid} /><XAxis dataKey={x} {...axis} /><YAxis {...axis} />
        <Tooltip {...tip} formatter={(v) => [v, label]} /><Bar dataKey={y} fill={color} radius={[4, 4, 0, 0]} maxBarSize={26} isAnimationActive={false} /></BarChart>
    </ResponsiveContainer>
  )
}
export function Lines({ data, x, y, label, height = 240, fmt = (v) => v, left = -10 }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ left, right: 14, top: 10 }}><CartesianGrid vertical={false} stroke={C.grid} /><XAxis dataKey={x} {...axis} /><YAxis {...axis} tickFormatter={fmt} width={66} />
        <Tooltip {...tip} cursor={{ stroke: '#8f3977' }} formatter={(v) => [fmt(v), label]} /><Line dataKey={y} stroke={C.accent} strokeWidth={2.2} dot={{ r: 3, fill: C.accent }} activeDot={{ r: 5 }} isAnimationActive={false} /></LineChart>
    </ResponsiveContainer>
  )
}
export function Bubbles({ ms }) {
  if (!ms?.tam) return null
  const l = [['TAM', ms.tam, 'Everyone who fits', '#db2777', 92], ['SAM', ms.sam, 'Those you can serve', '#9d1f6f', 74], ['SOM', ms.som, 'Those you can win', '#6b164e', 56]]
  const short = (n) => (n >= 1e9 ? `${(n / 1e9).toFixed(1)}B` : n >= 1e6 ? `${(n / 1e6).toFixed(1)}M` : n >= 1e3 ? `${(n / 1e3).toFixed(n >= 1e5 ? 0 : 1)}K` : n)
  return (
    <div className="bubbles">{l.map(([k, v, d, bg, s]) => (
      <figure key={k}><div style={{ background: v ? bg : '#2b1c33', color: v ? '#fff' : '#b39fb9', width: s * 1.6, height: s * 1.6 }}><b>{v ? short(v.customers) : '?'}</b><span>{k}</span></div><figcaption>{v ? d : 'Not enough information'}</figcaption></figure>))}</div>
  )
}
export const Bot = ({ size = 130 }) => (
  <svg width={size} height={size} viewBox="0 0 140 140" aria-hidden="true">
    <defs><linearGradient id="bg1" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#e879f9" /><stop offset="1" stopColor="#b42684" /></linearGradient></defs>
    <ellipse cx="70" cy="130" rx="34" ry="5" fill="#db2777" opacity=".28" /><path d="M70 26V12" stroke="#e040a0" strokeWidth="4" strokeLinecap="round" /><circle cx="70" cy="10" r="6" fill="#f9a8d4" />
    <rect x="24" y="26" width="92" height="74" rx="30" fill="url(#bg1)" /><rect x="35" y="40" width="70" height="42" rx="20" fill="#170e1c" /><circle cx="56" cy="60" r="6.5" fill="#f9a8d4" /><circle cx="84" cy="60" r="6.5" fill="#f9a8d4" /><path d="M62 72q8 6 16 0" stroke="#f9a8d4" strokeWidth="3" fill="none" strokeLinecap="round" />
    <rect x="12" y="52" width="10" height="24" rx="5" fill="#c0268d" /><rect x="118" y="52" width="10" height="24" rx="5" fill="#c0268d" /><path d="M50 122V110M70 122V104M90 122V114" stroke="#c0268d" strokeWidth="8" strokeLinecap="round" />
  </svg>
)
