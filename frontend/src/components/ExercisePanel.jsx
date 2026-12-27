import { useEffect, useState } from 'react'
import axios from 'axios'
import { X } from 'lucide-react'

const LIMIT_COLOR = { low: 'var(--accent3)', medium: 'var(--accent)', high: 'var(--success)' }

// Side panel for exercise suggestions. `athlete` is a name, or null for a general search.
export default function ExercisePanel({ api, athlete, equipmentOptions, onClose }) {
  const [need, setNeed] = useState('')
  const [injuries, setInjuries] = useState('')
  const [limited, setLimited] = useState(false)
  const [equipment, setEquipment] = useState([])
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    const onKey = e => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  const canSubmit = !loading && (athlete || need.trim() || injuries.trim())

  const submit = async (e) => {
    e.preventDefault()
    if (!canSubmit) return
    setLoading(true)
    setError('')
    setData(null)
    try {
      const res = await axios.post(`${api}/recommend`, {
        athlete, need, injuries, equipment: limited ? equipment : null,
      })
      setData(res.data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Could not reach the server. Try again in a moment.')
    } finally {
      setLoading(false)
    }
  }

  const toggle = item => setEquipment(prev =>
    prev.includes(item) ? prev.filter(i => i !== item) : [...prev, item])

  const who = data?.athlete

  return (
    <aside className="exercise-panel" role="dialog" aria-label="Exercise suggestions">
      <div className="exercise-head">
        <h2>{athlete ? `Exercises for ${athlete}` : 'Find exercises'}</h2>
        <button type="button" className="icon-btn" onClick={onClose} aria-label="Close"><X size={16} /></button>
      </div>

      <form onSubmit={submit}>
        <label>
          {athlete ? 'Goal (optional)' : 'What do you need?'}
          <input autoFocus value={need} maxLength={300} onChange={e => setNeed(e.target.value)}
            placeholder={athlete ? 'Leave blank to use their latest scores' : 'e.g. explosive drills for a winger'} />
        </label>
        <label>
          Injury or pain (optional)
          <input value={injuries} maxLength={300} onChange={e => setInjuries(e.target.value)} placeholder="e.g. sore left knee" />
        </label>
        <label className="check">
          <input type="checkbox" checked={limited} onChange={e => setLimited(e.target.checked)} />
          Only use equipment I have
        </label>
        {limited && (
          <div className="equipment">
            {equipmentOptions.map(item => (
              <label key={item} className="check">
                <input type="checkbox" checked={equipment.includes(item)} onChange={() => toggle(item)} />
                {item}
              </label>
            ))}
          </div>
        )}
        <button type="submit" className="primary" disabled={!canSubmit}>
          {loading ? 'Finding exercises...' : 'Get exercises'}
        </button>
      </form>

      {error && <p className="exercise-error" role="alert">{error}</p>}

      {data && (
        <div aria-live="polite">
          {who && who.fatigue_score !== null && (
            <p className="snapshot">
              {who.position} · Fatigue {who.fatigue_score} · Sleep {who.sleep_score} · {who.date}
            </p>
          )}
          <p className="limit" style={{ borderColor: LIMIT_COLOR[data.max_intensity] }}>
            <strong>Up to {data.max_intensity} intensity.</strong> {data.limit_reason}.
          </p>
          {data.ranked_by === 'search' && (
            <p className="snapshot">AI ranking is unavailable, so these are the closest search matches.</p>
          )}
          {data.exercises.length === 0 && <p className="snapshot">Nothing fits. Try allowing more equipment.</p>}
          <ol className="exercise-list">
            {data.exercises.map(ex => (
              <li key={ex.id}>
                <h3>{ex.title}</h3>
                <p>{ex.reason || ex.description}</p>
                <span>{ex.intensity} intensity · {ex.difficulty} · {ex.equipment === 'none' ? 'no equipment' : ex.equipment}</span>
              </li>
            ))}
          </ol>
          <p className="snapshot">Suggestions only, not medical advice.</p>
        </div>
      )}
    </aside>
  )
}
