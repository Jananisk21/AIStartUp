import { StrictMode, createContext, useContext, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import '@fontsource-variable/inter'
import './styles.css'
import { api, getToken, setToken } from './api'
import { Spinner } from './ui'
import Layout from './components/Layout'
import Auth from './pages/Auth'
import Dashboard from './pages/Dashboard'
import NewAnalysis from './pages/NewAnalysis'
import Ventures from './pages/Ventures'
import Discover from './pages/Discover'
import Assistant from './pages/Assistant'
import Models from './pages/Models'
import Venture from './pages/Venture'
import { Competitors, Feasibility, Market, Overview, Plan, Report } from './pages/sections'

const Ctx = createContext(null)
export const useApp = () => useContext(Ctx)

function App() {
  const [user, setUser] = useState(null)
  const [meta, setMeta] = useState(null)
  const [ready, setReady] = useState(!getToken())
  useEffect(() => {
    const out = () => setUser(null)
    window.addEventListener('signed-out', out)
    if (getToken()) api.get('/auth/me').then((d) => setUser(d.user)).catch(() => {}).finally(() => setReady(true))
    api.get('/meta').then(setMeta).catch(() => {})
    return () => window.removeEventListener('signed-out', out)
  }, [])
  if (!ready) return <Spinner text="Starting" />
  const signIn = (d) => { setToken(d.token); setUser(d.user); if (!meta) api.get('/meta').then(setMeta).catch(() => {}) }
  const signOut = () => { setToken(null); setUser(null) }
  return (
    <Ctx.Provider value={{ user, meta, signIn, signOut }}>
      <BrowserRouter>
        {!user ? <Routes><Route path="*" element={<Auth />} /></Routes> : (
          <Routes>
            <Route element={<Layout />}>
              <Route index element={<Dashboard />} />
              <Route path="new" element={<NewAnalysis />} />
              <Route path="ventures" element={<Ventures />} />
              <Route path="discover" element={<Discover />} />
              <Route path="models" element={<Models />} />
              <Route path="v/:id" element={<Venture />}>
                <Route index element={<Overview />} /><Route path="market" element={<Market />} /><Route path="competitors" element={<Competitors />} />
                <Route path="feasibility" element={<Feasibility />} /><Route path="plan" element={<Plan />} /><Route path="report" element={<Report />} />
              </Route>
              <Route path="assistant" element={<Assistant />} />
            </Route>
            <Route path="*" element={<Navigate to="/" />} />
          </Routes>)}
      </BrowserRouter>
    </Ctx.Provider>
  )
}
createRoot(document.getElementById('root')).render(<StrictMode><App /></StrictMode>)
