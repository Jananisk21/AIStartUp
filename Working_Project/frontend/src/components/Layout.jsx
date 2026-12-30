import { useEffect, useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useMatch } from 'react-router-dom'
import { Bot, ChevronRight, ClipboardList, Compass, Cpu, FileText, Gauge, Home, LayoutDashboard, LineChart, LogOut, Menu, PanelLeft, Plus, Search, Swords, FolderOpen, Info } from 'lucide-react'
import { useApp } from '../main'

export const SECTIONS = [['', 'Overview', LayoutDashboard], ['market', 'Market intelligence', LineChart], ['competitors', 'Competitors and SWOT', Swords], ['feasibility', 'Feasibility', Gauge], ['plan', 'Business plan', ClipboardList], ['report', 'Final report', FileText]]
const Item = ({ to, icon: I, children, end }) => <NavLink to={to} end={end} className="nav"><I size={17} /><span>{children}</span></NavLink>

export default function Layout() {
  const { user, signOut } = useApp()
  const [open, setOpen] = useState(false)
  const [slim, setSlim] = useState(false)
  const [crumb, setCrumb] = useState(null)
  const loc = useLocation(), m = useMatch('/v/:id/*'), vid = m?.params.id
  useEffect(() => { setOpen(false); document.querySelector('main')?.scrollTo(0, 0) }, [loc.pathname])
  const page = vid ? SECTIONS.find(([p]) => p === (m.params['*'] || ''))?.[1] : { '/': 'Dashboard', '/new': 'New analysis', '/ventures': 'Your ventures', '/discover': 'Opportunity finder', '/assistant': 'AI assistant', '/models': 'AI models and data' }[loc.pathname]
  return (
    <div className={`shell ${slim ? 'slim' : ''} ${open ? 'open' : ''}`}>
      <aside aria-label="Main navigation">
        <Link to="/" className="brand"><img src="/icon.svg" alt="" width="34" height="34" /><div><b>AI Startup</b><span>Intelligence</span></div></Link>
        <Link to="/assistant" className="ask"><Search size={15} /><span>Ask anything</span></Link>
        <nav>
          <h6>Platform</h6>
          <Item to="/" end icon={Home}>Dashboard</Item><Item to="/new" icon={Plus}>Analyse a new idea</Item><Item to="/discover" icon={Compass}>Opportunity finder</Item>
          <Item to="/ventures" icon={FolderOpen}>Your ventures</Item><Item to="/assistant" icon={Bot}>AI assistant</Item>
          {vid && <><h6>Venture</h6><div className="sub">{SECTIONS.map(([p, n, I]) => <Item key={n} to={`/v/${vid}${p && '/' + p}`} end={!p} icon={I}>{n}</Item>)}</div></>}
          <h6>System</h6><Item to="/models" icon={Cpu}>AI models and data</Item>
        </nav>
        <div className="me"><i>{user.name[0]?.toUpperCase()}</i><div><b>{user.name}</b><span>{user.email || 'Guest session'}</span></div><button onClick={signOut} aria-label="Sign out" title="Sign out"><LogOut size={16} /></button></div>
      </aside>
      <div className="scrim" onClick={() => setOpen(false)} />
      <div className="body">
        <header className="top">
          <button className="only-m" onClick={() => setOpen(true)} aria-label="Open menu"><Menu size={19} /></button>
          <button className="no-m" onClick={() => setSlim(!slim)} aria-label="Toggle sidebar"><PanelLeft size={18} /></button>
          <div className="crumbs"><Link to="/" aria-label="Dashboard"><Home size={15} /></Link>{vid && <><ChevronRight size={13} /><Link to={`/v/${vid}`}>{crumb || 'Venture'}</Link></>}<ChevronRight size={13} /><b>{page}</b></div>
          <span className="grow" /><div id="top-actions" />{!vid && loc.pathname !== '/new' && <Link className="btn sm" to="/new"><Plus size={15} />New analysis</Link>}
        </header>
        <main><Outlet context={{ setCrumb }} />{loc.pathname !== '/assistant' && <footer className="foot"><Info size={13} />Decision support only. Check important facts, and speak to a professional about legal, tax and investment matters.</footer>}</main>
      </div>
    </div>
  )
}
