import React, { useEffect, useState } from 'react'
import { get } from './api'
import { Stat } from './ui'

const percent = (v) => `${(v * 100).toFixed(0)}%`

// Salary model card: one predicted salary for the page's country and role plus a few extra details.
export default function Estimate({ country, devType, money }) {
  const [info, setInfo] = useState(null)
  const [years, setYears] = useState('5')
  const [remote, setRemote] = useState('')
  const [seniority, setSeniority] = useState('')
  const [orgSize, setOrgSize] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => { get('/model').then(setInfo).catch((e) => setError(e.message)) }, [])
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

  const pick = (label, value, set, list) => (
    <label>{label} <select value={value} onChange={(e) => set(e.target.value)}>
      <option value="">Any</option>
      {list.map((o) => <option key={o}>{o}</option>)}
    </select></label>
  )

  return (
    <div className="card">
      <h2>Salary estimate</h2>
      <p className="sub">A model's estimate for the country and role chosen at the top of the page, plus the details below.</p>
      {error && <p className="error">{error}</p>}
      {info && (
        <>
          <div className="row">
            <label>Years of experience <input type="number" min="0" max="50" value={years} style={{ width: 80 }}
              onChange={(e) => setYears(e.target.value)} /></label>
            {pick('Work setting', remote, setRemote, info.options.remote)}
            {pick('Seniority', seniority, setSeniority, info.options.seniority)}
            {pick('Organisation size', orgSize, setOrgSize, info.options.org_size)}
          </div>
          {country
            ? result && (
              <div className="estimate">
                <Stat label={`Estimated yearly pay${devType ? `, ${devType}` : ''} in ${country}`} value={money(result.predicted_salary)} />
                <Stat label={`Typical error, about ${money(result.predicted_salary * result.typical_error_pct)}`}
                  value={`± ${percent(result.typical_error_pct)}`} />
              </div>
            )
            : <p className="sub">Pick a country at the top of the page to get an estimate.</p>}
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
