import { useState, useCallback, useEffect, useRef } from 'react'
import axios from 'axios'
import QueryPanel from './components/QueryPanel'

// Auto-detects local vs deployed environment
const API = import.meta.env.VITE_API_URL || ''
import ResultPanel from './components/ResultPanel'
import ExercisePanel from './components/ExercisePanel'

const SUGGESTED_QUERIES = [
  'Who had the highest workload?',
  'Avg sprint distance by position',
  'Show fatigue scores for all athletes',
  'Match vs training distance comparison',
  'Which athletes have low sleep scores?',
  'Total high intensity efforts per athlete',
  'Top 5 athletes by sprint distance',
  'Who is trending above baseline?',
]

const STATUS = {
  connecting: { label: 'Connecting', color: 'var(--accent3)' },
  connected: { label: 'Connected', color: 'var(--accent2)' },
  offline: { label: 'Offline', color: 'var(--danger)' },
}

const LOADING_STEPS = [
  'Classifying intent...',
  'Retrieving relevant KPIs...',
  'Generating SQL with Claude...',
  'Validating & executing query...',
  'Verifying result & building chart...',
]

export default function App() {
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [loadingStep, setLoadingStep] = useState(0)
  const [history, setHistory] = useState([])
  const [question, setQuestion] = useState('')
  const [roster, setRoster] = useState({ athletes: [], equipment: [] })
  const [status, setStatus] = useState('connecting')
  const splitRef = useRef(null)
  // On phones the answer sits below the question, so bring it into view.
  useEffect(() => {
    const split = splitRef.current
    if (loading && split) split.scrollTo({ top: split.scrollHeight })
  }, [loading])

  // null: closed. { athlete: name or null }: open.
  const [exercises, setExercises] = useState(null)
  const closeExercises = useCallback(() => setExercises(null), [])

  useEffect(() => {
    // Without the roster, names are simply not clickable
    axios.get(`${API}/athletes`)
      .then(({ data }) => { setRoster(data); setStatus('connected') })
      .catch(e => { console.warn('Roster failed', e); setStatus('offline') })
  }, [])

  const submitQuery = useCallback(async (q) => {
    const query = q || question
    if (!query.trim()) return

    setLoading(true)
    setResult(null)
    setLoadingStep(0)

    // Animate loading steps
    const interval = setInterval(() => {
      setLoadingStep(prev => Math.min(prev + 1, LOADING_STEPS.length - 1))
    }, 700)

    try {
      const { data } = await axios.post(`${API}/query`, { question: query })
      setResult(data)
      setStatus('connected')
      setHistory(prev => [{ question: query, rowCount: data.row_count, hasError: !!data.error }, ...prev.slice(0, 19)])
    } catch (err) {
      if (!err.response) setStatus('offline')
      setResult({
        question: query, sql: '', columns: [], rows: [], row_count: 0,
        error: err.response?.status === 429
          ? err.response.data.detail
          : err.response
          ? 'The AI service is not available right now. Try again in a moment.'
          : 'Could not reach the server. Check your connection and try again.'
      })
      setHistory(prev => [{ question: query, rowCount: 0, hasError: true }, ...prev.slice(0, 19)])
    } finally {
      clearInterval(interval)
      setLoading(false)
    }
  }, [question])

  const sendFeedback = useCallback(async (rating) => {
    if (!result) return
    try {
      await axios.post(`${API}/feedback`, {
        question: result.question,
        sql: result.sql,
        verdict: result.verification?.verdict || 'unknown',
        rating
      })
    } catch (e) {
      console.warn('Feedback failed', e)
    }
  }, [result])

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* Topbar */}
      <header className="topbar" style={{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '0 1.5rem', height: '52px',
        borderBottom: '1px solid var(--border)', background: 'var(--bg2)',
        flexShrink: 0,
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{
            width: '8px', height: '8px', borderRadius: '50%',
            background: 'var(--accent2)',
            animation: 'pulse 2s ease-in-out infinite',
          }} />
          <span className="app-name" style={{ fontFamily: 'Syne, sans-serif', fontWeight: 700, color: '#fff', letterSpacing: '-0.01em' }}>
            Athlete Training Assistant
          </span>
        </div>
        <div style={{ fontFamily: 'IBM Plex Mono, monospace', fontSize: '11px', color: 'var(--dim)', display: 'flex', gap: '1.5rem', alignItems: 'center' }}>
          <button type="button" className="top-btn" onClick={() => setExercises({ athlete: null })}>Find exercises</button>
          <span style={{ display: 'flex', alignItems: 'center', gap: '5px' }}>
            <span style={{ width: '6px', height: '6px', borderRadius: '50%', background: STATUS[status].color, display: 'inline-block' }} />
            <span className="status-label">{STATUS[status].label}</span>
          </span>
          <span className="stack-label">SQLite · Claude Sonnet · RAG</span>
        </div>
      </header>

      {/* Main split */}
      <div className="main-split" ref={splitRef}>
        <QueryPanel
          question={question}
          setQuestion={setQuestion}
          onSubmit={submitQuery}
          loading={loading}
          history={history}
          suggestedQueries={SUGGESTED_QUERIES}
        />
        <ResultPanel
          result={result}
          loading={loading}
          loadingStep={loadingStep}
          loadingSteps={LOADING_STEPS}
          onFeedback={sendFeedback}
          onFollowup={submitQuery}
          athletes={roster.athletes}
          onAthlete={name => setExercises({ athlete: name })}
        />
      </div>

      {exercises && (
        <ExercisePanel key={exercises.athlete || 'general'} api={API} athlete={exercises.athlete}
          equipmentOptions={roster.equipment} onClose={closeExercises} />
      )}

      <style>{`
        @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.3} }
        @keyframes spin { to{transform:rotate(360deg)} }
      `}</style>
    </div>
  )
}