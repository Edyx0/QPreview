import { useState } from 'react'
import { regenerateSoru, updatePreview, saveSoru } from '../api'

export default function SoruIslemleri({ yamlIcerik, onUpdate, onSave, onQuit, onBack }) {
  const [loading, setLoading] = useState('')
  const [ekTalimat, setEkTalimat] = useState('')
  const [error, setError] = useState('')

  const handleRegenerate = async () => {
    setLoading('regenerate')
    setError('')
    try {
      const res = await regenerateSoru(yamlIcerik, ekTalimat)
      onUpdate(res.data.soru)
    } catch (e) {
      setError('Tekrar üretim hatası: ' + (e.response?.data?.detail || e.message))
    }
    setLoading('')
  }

  const handlePreview = async () => {
    setLoading('preview')
    setError('')
    try {
      const res = await updatePreview(yamlIcerik, ekTalimat)
      onUpdate({
        yaml_icerik: res.data.yaml_icerik,
        html_onizleme: res.data.html_onizleme,
        svg_gorsel: res.data.svg_gorsel,
      })
    } catch (e) {
      setError('Önizleme hatası: ' + (e.response?.data?.detail || e.message))
    }
    setLoading('')
  }

  const handleSave = async () => {
    setLoading('save')
    setError('')
    try {
      const res = await saveSoru()
      onSave(res.data)
    } catch (e) {
      setError('Kaydetme hatası: ' + (e.response?.data?.detail || e.message))
    }
    setLoading('')
  }

  return (
    <div>
      <div className="input-group" style={{ marginBottom: 12 }}>
        <label>Ek Talimat (opsiyonel)</label>
        <input
          type="text"
          placeholder="Örn: Görseli daha renkli yap, sayıları büyüt..."
          value={ekTalimat}
          onChange={(e) => setEkTalimat(e.target.value)}
        />
      </div>

      {error && <div className="error" style={{ marginBottom: 12 }}>{error}</div>}

      <div className="button-group">
        <button
          className="btn btn-secondary"
          onClick={onBack}
          disabled={!!loading}
        >
          Geri Dön
        </button>
        <button
          className="btn btn-warning"
          onClick={handleRegenerate}
          disabled={!!loading}
        >
          {loading === 'regenerate' ? 'Yeniden Oluşturuluyor...' : 'Soruyu Yeniden Oluştur'}
        </button>
        <button
          className="btn btn-primary"
          onClick={handlePreview}
          disabled={!!loading}
        >
          {loading === 'preview' ? "YAML'dan Oluşturuluyor..." : "YAML'ı Yeniden Oluştur"}
        </button>
        <button
          className="btn btn-success"
          onClick={handleSave}
          disabled={!!loading}
        >
          {loading === 'save' ? 'Kaydediliyor...' : 'Kaydet ve Sonraki'}
        </button>
        <button
          className="btn btn-danger"
          onClick={onQuit}
          disabled={!!loading}
        >
          Çık
        </button>
      </div>
    </div>
  )
}
