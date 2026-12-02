import React, { useEffect, useState } from 'react'
import { get } from './api'
import { Bars, Stat } from './ui'
import Estimate from './Estimate'

const money = (v) => (v == null ? '-' : `$${Math.round(v).toLocaleString()}`)
const MIN_GROUP = 30
const tooSmall = (what) => `No ${what} has ${MIN_GROUP} or more responses in this selection, so there is no reliable median to show. Try a wider filter.`
const rows = (list) => list.map((r) => ({ label: `${r.label} (${r.responses})`, value: r.median_salary }))

export default function App() {
  const [filters, setFilters] = useState({ countries: [], dev_types: [] })
  const [country, setCountry] = useState('')
  const [devType, setDevType] = useState('')
  const [report, setReport] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => { get('/filters').then(setFilters).catch((e) => setError(e.message)) }, [])
  useEffect(() => {
    const q = new URLSearchParams()
    if (country) q.set('country', country)
    if (devType) q.set('dev_type', devType)
    get(`/report?${q}`).then(setReport).catch((e) => setError(e.message))
  }, [country, devType])

  return (
    <div className="page">
      <h1>Developer Salary Explorer</h1>
      <p className="sub">Median yearly pay in US dollars. Numbers in brackets are response counts.</p>
      {filters.is_sample && <p className="banner">Synthetic sample data: these numbers are invented. Point SURVEY_CSV at the real survey file to see real results.</p>}
      {error && <p className="error">{error}</p>}
      <div className="card row">
        <label>Country <select value={country} onChange={(e) => setCountry(e.target.value)}>
          <option value="">All countries</option>
          {filters.countries.map((c) => <option key={c}>{c}</option>)}
        </select></label>
        <label>Role <select value={devType} onChange={(e) => setDevType(e.target.value)}>
          <option value="">All roles</option>
          {filters.dev_types.map((c) => <option key={c}>{c}</option>)}
        </select></label>
      </div>
      {report && (
        <>
          <div className="card row">
            <Stat label="Responses" value={report.summary.responses.toLocaleString()} />
            <Stat label="Median salary" value={money(report.summary.median_salary)} />
            <Stat label="Middle half earns" value={`${money(report.summary.p25)} to ${money(report.summary.p75)}`} />
          </div>
          <div className="grid">
            <div className="card"><h2>By years of experience</h2><Bars rows={rows(report.by_experience)} format={money} /></div>
            <div className="card"><h2>By language</h2><Bars rows={rows(report.by_language)} format={money} empty={tooSmall('language')} /></div>
          </div>
          <div className="card"><h2>By country{devType ? ` for ${devType}` : ''}</h2><Bars rows={rows(report.by_country)} format={money} empty={tooSmall('country')} /></div>
          <Estimate country={country} devType={devType} money={money} />
        </>
      )}
    </div>
  )
}
