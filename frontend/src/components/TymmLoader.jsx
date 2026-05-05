import { useState, useEffect } from 'react'
import { loadTymm } from '../api'

export default function TymmLoader({ onComplete }) {
  const [loading, setLoading] = useState(false)
  const [done, setDone] = useState(false)
  const [files, setFiles] = useState([])
  const [error, setError] = useState('')

  const handleLoad = async () => {
    setLoading(true)
    setError('')
    try {
      const res = await loadTymm()
      if (res.data.durum === 'hata') {
        setError(res.data.mesaj)
      } else {
        setFiles(res.data.dosyalar || [])
        setDone(true)
        onComplete()
      }
    } catch (e) {
      setError('TYMM yükleme hatası: ' + (e.response?.data?.detail || e.message))
    }
    setLoading(false)
  }

  useEffect(() => {
    handleLoad()
  }, [])

  if (done) {
    return (
      <div className="card">
        <h2>TYMM Kuralları</h2>
        <span className="status-badge success">Yüklendi</span>
        <ul className="file-list" style={{ marginTop: 8 }}>
          {files.map((f) => (
            <li key={f}>📋 {f}</li>
          ))}
        </ul>
      </div>
    )
  }

  return (
    <div className="card">
      <h2>TYMM Kuralları</h2>
      {loading && <span className="status-badge pending">Yükleniyor...</span>}
      {error && (
        <div>
          <div className="error" style={{ marginBottom: 10 }}>{error}</div>
          <button className="btn btn-secondary" onClick={handleLoad}>
            Tekrar Dene
          </button>
        </div>
      )}
      {!loading && !error && (
        <button className="btn btn-primary" onClick={handleLoad}>
          TYMM Yükle
        </button>
      )}
    </div>
  )
}
