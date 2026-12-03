import React, { useEffect, useState } from 'react'
import { get } from './api'
import { Stat } from './ui'

const percent = (v) => `${(v * 100).toFixed(0)}%`

// Salary model card: one predicted salary for a profile. It starts on the most common country and
// follows the page's country and role filters when those are set.
export default function Estimate({ country: pageCountry, devType: pageDevType, money }) {
  const [info, setInfo] = useState(null)
  const [country, setCountry] = useState('')
  const [devType, setDevType] = useState('')
  const [years, setYears] = useState('5')
  const [remote, setRemote] = useState('')
  const [seniority, setSeniority] = useState('')
  const [orgSize, setOrgSize] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    get('/model').then((m) => { setInfo(m); setCountry((c) => c || m.options.country[0] || '') }).catch((e) => setError(e.message))
  }, [])
  useEffect(() => { if (pageCountry) setCountry(pageCountry) }, [pageCountry])
  useEffect(() => { setDevType(pageDevType) }, [pageDevType])
  useEffect(() => {
    if (!country) { setResult(null); return }
    const q = new URLSearchParams({ country })
    if (devType) q.set('dev_type', devType)
    if (years !== '') q.set('years', years)
    if (remote) q.set('remote', remote)
    if (seniority) q.set('seniority', seniority)
    if (orgSize) q.set('org_size', orgSize)
    let current = true
    get(`/predict?${q}`).then((r) => { if (current) { setResult(r); setError('') } }).catch((e) => current && setError(e.message))
    return () => { current = false }
  }, [country, devType, years, remote, seniority, orgSize])

  const pick = (label, value, set, list, any = 'Any') => (
    <label>{label} <select value={value} onChange={(e) => set(e.target.value)}>
      {any && <option value="">{any}</option>}
      {(list.includes(value) || !value ? list : [value, ...list]).map((o) => <option key={o}>{o}</option>)}
    </select></label>
  )
  const sorted = (list) => [...list].sort((a, b) => a.localeCompare(b))

  return (
    <div className="card">
      <h2>Salary estimate</h2>
      <p className="sub">A model's estimate of yearly pay for the profile you describe here.</p>
      {error && <p className="error">{error}</p>}
      {info && (
        <>
          <div className="row">
            {pick('Country', country, setCountry, sorted(info.options.country), null)}
            {pick('Role', devType, setDevType, sorted(info.options.dev_type), 'Any role')}
            <label>Years of experience <input type="number" min="0" max="50" value={years} style={{ width: 80 }}
              onChange={(e) => setYears(e.target.value)} /></label>
            {pick('Work setting', remote, setRemote, info.options.remote)}
            {pick('Seniority', seniority, setSeniority, info.options.seniority)}
            {pick('Organisation size', orgSize, setOrgSize, info.options.org_size)}
          </div>
          {result && (
            <div className="estimate">
              <Stat label={`Estimated yearly pay${devType ? `, ${devType}` : ''} in ${country}`} value={money(result.predicted_salary)} />
              <Stat label={`Typical error, about ${money(result.predicted_salary * result.typical_error_pct)}`}
                value={`± ${percent(result.typical_error_pct)}`} />
            </div>
          )}
          <p className="sub">
            How good is it? Tested on {info.test_rows.toLocaleString()} responses the model had not seen, half of its
            estimates were within {money(info.model.median_abs_error)} ({percent(info.model.median_abs_pct_error)}) of
            the real salary, and the average miss was {money(info.model.mae)}. Guessing the median of the country
            instead gives {money(info.baseline_country_median.median_abs_error)} and {money(info.baseline_country_median.mae)}.
          </p>
        </>
      )}
    </div>
  )
}
