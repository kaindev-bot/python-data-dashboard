import { useEffect, useState } from 'react'

const API_URL = import.meta.env.VITE_API_URL || ''

const METRIC_LABELS = {
  temperature_c: 'Temperature (°C)',
  humidity_pct: 'Humidity (%)',
  energy_kwh: 'Energy (kWh)',
}

const COLORS = {
  temperature_c: '#e07a5f',
  humidity_pct: '#3d8bfd',
  energy_kwh: '#2a9d8f',
}

function fetchJson(path) {
  return fetch(`${API_URL}${path}`).then((res) => {
    if (!res.ok) throw new Error(`Request failed: ${path}`)
    return res.json()
  })
}

/** Simple bar chart rendered with plain SVG. */
function BarChart({ data, height = 220 }) {
  if (!data.length) return <p>No data.</p>
  const max = Math.max(...data.map((d) => d.value))
  const width = 640
  const barWidth = Math.min(48, (width - 40) / data.length - 8)
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Bar chart">
      {data.map((d, i) => {
        const barHeight = max ? (d.value / max) * (height - 60) : 0
        const x = 20 + i * ((width - 40) / data.length) + ((width - 40) / data.length - barWidth) / 2
        const y = height - 30 - barHeight
        return (
          <g key={`${d.label}-${d.metric ?? ''}`}>
            <rect x={x} y={y} width={barWidth} height={barHeight} fill={d.color || '#3d8bfd'} rx={4} />
            <text x={x + barWidth / 2} y={y - 6} textAnchor="middle" fontSize="12" fill="#333">
              {d.value}
            </text>
            <text x={x + barWidth / 2} y={height - 10} textAnchor="middle" fontSize="11" fill="#555">
              {d.label}
            </text>
          </g>
        )
      })}
    </svg>
  )
}

/** Simple multi-series line chart rendered with plain SVG. */
function LineChart({ months, series, height = 240 }) {
  const allValues = series.flatMap((s) => s.points.map((p) => p.value))
  if (!allValues.length) return <p>No data.</p>
  const max = Math.max(...allValues)
  const min = Math.min(...allValues)
  const width = 640
  const pad = { left: 40, right: 16, top: 16, bottom: 28 }
  const xStep = (width - pad.left - pad.right) / Math.max(months.length - 1, 1)
  const yFor = (v) =>
    pad.top + (1 - (v - min) / Math.max(max - min, 0.001)) * (height - pad.top - pad.bottom)

  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" role="img" aria-label="Line chart">
      {[0, 0.5, 1].map((f) => {
        const v = min + (max - min) * f
        return (
          <g key={f}>
            <line x1={pad.left} x2={width - pad.right} y1={yFor(v)} y2={yFor(v)} stroke="#eee" />
            <text x={pad.left - 6} y={yFor(v) + 4} textAnchor="end" fontSize="11" fill="#777">
              {v.toFixed(1)}
            </text>
          </g>
        )
      })}
      {series.map((s) => (
        <g key={s.metric}>
          <polyline
            fill="none"
            stroke={s.color}
            strokeWidth="2"
            points={s.points.map((p, i) => `${pad.left + i * xStep},${yFor(p.value)}`).join(' ')}
          />
          {s.points.map((p, i) => (
            <circle key={p.month} cx={pad.left + i * xStep} cy={yFor(p.value)} r="4" fill={s.color} />
          ))}
        </g>
      ))}
      {months.map((m, i) => (
        <text key={m} x={pad.left + i * xStep} y={height - 8} textAnchor="middle" fontSize="11" fill="#555">
          {m}
        </text>
      ))}
    </svg>
  )
}

export default function App() {
  const [summary, setSummary] = useState(null)
  const [byMonth, setByMonth] = useState([])
  const [byCategory, setByCategory] = useState([])
  const [error, setError] = useState(null)

  useEffect(() => {
    Promise.all([fetchJson('/api/summary'), fetchJson('/api/by-month'), fetchJson('/api/by-category')])
      .then(([s, m, c]) => {
        setSummary(s)
        setByMonth(m)
        setByCategory(c)
      })
      .catch((err) => setError(err.message))
  }, [])

  if (error) {
    return (
      <main className="container">
        <h1>Sensor Data Dashboard</h1>
        <p className="error">Could not load data from the API ({error}). Is the backend running on port 8000?</p>
      </main>
    )
  }
  if (!summary) {
    return (
      <main className="container">
        <h1>Sensor Data Dashboard</h1>
        <p>Loading…</p>
      </main>
    )
  }

  const months = [...new Set(byMonth.map((r) => r.month))].sort()
  const series = Object.keys(METRIC_LABELS)
    .filter((metric) => byMonth.some((r) => r.metric === metric))
    .map((metric) => ({
      metric,
      color: COLORS[metric],
      points: months.map((month) => {
        const row = byMonth.find((r) => r.month === month && r.metric === metric)
        return { month, value: row ? row.mean : 0 }
      }),
    }))

  const energyByRoom = byCategory
    .filter((r) => r.metric === 'energy_kwh')
    .map((r) => ({ label: r.location.replace('_', ' '), value: r.total, color: COLORS.energy_kwh }))

  return (
    <main className="container">
      <header>
        <h1>Sensor Data Dashboard</h1>
        <p className="subtitle">
          Fictional sample data from a home IoT sensor network ·{' '}
          {summary.date_range.start} to {summary.date_range.end} · {summary.total_readings} readings
        </p>
      </header>

      <section className="cards">
        {Object.entries(summary.by_metric).map(([metric, stats]) => (
          <article className="card" key={metric}>
            <h2>{METRIC_LABELS[metric] ?? metric}</h2>
            <p className="big">{stats.mean} {stats.unit}</p>
            <p>avg · min {stats.min} · max {stats.max}</p>
            <p>{stats.count} readings · total {stats.total}</p>
          </article>
        ))}
      </section>

      <section className="chart-block">
        <h2>Monthly average by metric</h2>
        <LineChart months={months} series={series} />
        <div className="legend">
          {series.map((s) => (
            <span key={s.metric}>
              <i style={{ background: s.color }} /> {METRIC_LABELS[s.metric]}
            </span>
          ))}
        </div>
      </section>

      <section className="chart-block">
        <h2>Total energy use by room (kWh)</h2>
        <BarChart data={energyByRoom} />
      </section>

      <section className="chart-block">
        <h2>Breakdown by room and metric</h2>
        <table>
          <thead>
            <tr>
              <th>Room</th>
              <th>Metric</th>
              <th>Readings</th>
              <th>Average</th>
              <th>Total</th>
            </tr>
          </thead>
          <tbody>
            {byCategory.map((row) => (
              <tr key={`${row.location}-${row.metric}`}>
                <td>{row.location.replace('_', ' ')}</td>
                <td>{METRIC_LABELS[row.metric] ?? row.metric}</td>
                <td>{row.count}</td>
                <td>{row.mean}</td>
                <td>{row.total}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <footer>
        <p>Sample / fictional dataset — see <code>data/sensor_readings.csv</code> and the README.</p>
      </footer>
    </main>
  )
}
