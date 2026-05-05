import { useState, useRef } from 'react'
import { uploadPdf, scanPdfs, summarizePdfs } from '../api'
import LoadingSpinner from './LoadingSpinner'

export default function PdfUploader({ onComplete }) {
  const [files, setFiles] = useState([])
  const [scanning, setScanning] = useState(false)
  const [summarizing, setSummarizing] = useState(false)
  const [progress, setProgress] = useState({ current: 0, total: 0 })
  const [done, setDone] = useState(false)
  const [error, setError] = useState('')
  const fileInputRef = useRef()

  const handleScan = async () => {
    setScanning(true)
    setError('')
    try {
      const res = await scanPdfs()
      setFiles(res.data.dosyalar || [])
    } catch (e) {
      setError('PDF tarama hatası: ' + (e.response?.data?.detail || e.message))
    }
    setScanning(false)
  }

  const handleUpload = async (e) => {
    const selected = Array.from(e.target.files)
    if (!selected.length) return
    setError('')
    try {
      const res = await uploadPdf(selected)
      setFiles(res.data.dosyalar || [])
    } catch (e) {
      setError('Yükleme hatası: ' + (e.response?.data?.detail || e.message))
    }
  }

  const handleSummarize = async () => {
    setSummarizing(true)
    setError('')
    try {
      await summarizePdfs(
        (data) => setProgress({ current: data.current, total: data.total }),
        (data) => {
          setDone(true)
          setSummarizing(false)
          onComplete(data.ozetler)
        },
        (data) => {
          setError('Özetleme hatası: ' + (data.mesaj || 'Bilinmeyen hata'))
          setSummarizing(false)
        }
      )
    } catch (e) {
      setError('Özetleme hatası: ' + e.message)
      setSummarizing(false)
    }
  }

  if (done) {
    return (
      <div className="card">
        <h2>PDF Özetleme</h2>
        <span className="status-badge success">Tamamlandı - {progress.total} sayfa özetlendi</span>
      </div>
    )
  }

  return (
    <div className="card">
      <h2>PDF Yükleme & Özetleme</h2>

      <div style={{ display: 'flex', gap: 10, marginBottom: 16 }}>
        <button className="btn btn-secondary" onClick={handleScan} disabled={scanning}>
          {scanning ? 'Taranıyor...' : 'kitapPdf/ Tara'}
        </button>
        <button className="btn btn-primary" onClick={() => fileInputRef.current?.click()}>
          PDF Yükle
        </button>
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf"
          multiple
          style={{ display: 'none' }}
          onChange={handleUpload}
        />
      </div>

      {files.length > 0 && (
        <ul className="file-list">
          {files.map((f) => (
            <li key={f}>📄 {f}</li>
          ))}
        </ul>
      )}

      {error && <div className="error">{error}</div>}

      {summarizing ? (
        <div>
          <LoadingSpinner message={`Sayfa ${progress.current}/${progress.total} özetleniyor...`} />
          <div className="progress-bar">
            <div
              className="progress-bar-fill"
              style={{ width: progress.total ? `${(progress.current / progress.total) * 100}%` : '0%' }}
            />
          </div>
        </div>
      ) : (
        files.length > 0 && (
          <button className="btn btn-success" onClick={handleSummarize}>
            Özetle ({files.length} dosya)
          </button>
        )
      )}
    </div>
  )
}
