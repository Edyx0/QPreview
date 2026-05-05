import { useState } from 'react'
import LoadingSpinner from './LoadingSpinner'

export default function KalipForm({ pdfReady, tymmReady, onComplete }) {
  const [kolay, setKolay] = useState(25)
  const [orta, setOrta] = useState(35)
  const [zor, setZor] = useState(90)
  const [loading, setLoading] = useState(false)
  const [progress, setProgress] = useState(null)
  const [error, setError] = useState('')

  const toplam = kolay + orta + zor
  const canGenerate = pdfReady && tymmReady && toplam > 0

  const handleGenerate = async () => {
    setLoading(true)
    setError('')
    setProgress(null)

    try {
      const response = await fetch('/api/kalip/uret', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ kolay_sayi: kolay, orta_sayi: orta, zor_sayi: zor }),
      })

      if (!response.ok) {
        const err = await response.json()
        setError(err.detail || 'Kalıp üretim hatası')
        setLoading(false)
        return
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n\n')
        buffer = lines.pop() || ''

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6))
              if (data.type === 'progress') {
                setProgress(data)
              } else if (data.type === 'done') {
                onComplete(data.kaliplar)
              }
            } catch (e) { /* JSON parse hatası - atla */ }
          }
        }
      }
    } catch (e) {
      setError('Kalıp üretim hatası: ' + e.message)
    }

    setLoading(false)
  }

  if (loading) {
    const pct = progress
      ? Math.round((progress.uretilen / progress.toplam) * 100)
      : 0

    return (
      <div className="card">
        <h2>Kalıp Üretimi</h2>
        <LoadingSpinner message={progress?.mesaj || `${toplam} soru kalıbı üretiliyor...`} />
        <div className="progress-bar">
          <div className="progress-bar-fill" style={{ width: `${pct}%` }} />
        </div>
        <div className="progress-text">
          {progress
            ? `${progress.uretilen} / ${progress.toplam} kalıp`
            : 'Başlatılıyor...'}
        </div>
      </div>
    )
  }

  return (
    <div className="card">
      <h2>Soru Kalıbı Üretimi</h2>

      {!pdfReady && <span className="status-badge pending">PDF özetlenmeli</span>}
      {!tymmReady && <span className="status-badge pending" style={{ marginLeft: 8 }}>TYMM yüklenmeli</span>}

      <div className="grid-3" style={{ marginTop: 16, marginBottom: 16 }}>
        <div className="input-group">
          <label>Kolay (X)</label>
          <input type="number" min="0" value={kolay} onChange={(e) => setKolay(Number(e.target.value))} />
        </div>
        <div className="input-group">
          <label>Orta (Y)</label>
          <input type="number" min="0" value={orta} onChange={(e) => setOrta(Number(e.target.value))} />
        </div>
        <div className="input-group">
          <label>Zor (Z)</label>
          <input type="number" min="0" value={zor} onChange={(e) => setZor(Number(e.target.value))} />
        </div>
      </div>

      <p style={{ marginBottom: 12, color: '#666' }}>Toplam: <strong>{toplam}</strong> kalıp</p>

      {error && <div className="error" style={{ marginBottom: 12 }}>{error}</div>}

      <button className="btn btn-success" onClick={handleGenerate} disabled={!canGenerate}>
        Kalıpları Üret
      </button>
    </div>
  )
}
