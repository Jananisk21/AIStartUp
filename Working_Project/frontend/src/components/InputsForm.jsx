import { useApp } from '../main'

export const BLANK = { currency: 'INR', country: '', stage: '', technical_team: '', budget: '', monthly_cost: '', price_monthly: '', customers_year1: '', target_count: '', target_pct: '', reach_pct: '', share_pct: '' }
export const fromApi = (i = {}) => Object.fromEntries(Object.keys(BLANK).map((k) => [k, i[k] == null ? BLANK[k] : k === 'technical_team' ? (i[k] ? 'yes' : 'no') : String(i[k])]))
export function toApi(f, keys = Object.keys(BLANK)) {
  const o = {}
  for (const k of keys) {
    const v = f[k]
    o[k] = v === '' ? null : k === 'technical_team' ? v === 'yes' : ['currency', 'country', 'stage'].includes(k) ? v : Number(v)
  }
  if ('currency' in o && !o.currency) o.currency = 'INR'
  return o
}
export const Num = ({ f, set, k, label, hint, max }) => <label>{label}<input type="number" min="0" max={max} step="any" inputMode="decimal" value={f[k]} onChange={(e) => set({ ...f, [k]: e.target.value })} placeholder={hint} /></label>
export const Sel = ({ f, set, k, label, opts }) => <label>{label}<select value={f[k]} onChange={(e) => set({ ...f, [k]: e.target.value })}>{opts.map(([v, n]) => <option key={v} value={v}>{n}</option>)}</select></label>
export const Country = ({ f, set }) => { const { meta } = useApp(); return <Sel f={f} set={set} k="country" label="Main country" opts={[['', 'Not chosen'], ...(meta?.countries || []).map((c) => [c, c])]} /> }

export function MoneyFields({ f, set }) {
  return (
    <div className="fields">
      <Sel f={f} set={set} k="currency" label="Currency" opts={[['INR', 'Indian rupee (₹)'], ['USD', 'US dollar ($)'], ['EUR', 'Euro (€)'], ['GBP', 'British pound (£)']]} />
      <Sel f={f} set={set} k="stage" label="Current stage" opts={[['', 'Not chosen'], ['idea', 'Idea only'], ['prototype', 'Prototype'], ['mvp', 'First version in use'], ['revenue', 'Earning revenue']]} />
      <Sel f={f} set={set} k="technical_team" label="Technical person on the team?" opts={[['', 'Not chosen'], ['yes', 'Yes'], ['no', 'No']]} />
      <Num f={f} set={set} k="budget" label="Starting budget" hint="e.g. 1500000" /><Num f={f} set={set} k="monthly_cost" label="Monthly cost" hint="e.g. 120000" />
      <Num f={f} set={set} k="price_monthly" label="Price per customer per month" hint="e.g. 999" /><Num f={f} set={set} k="customers_year1" label="Customers expected in year one" hint="e.g. 300" />
    </div>
  )
}
