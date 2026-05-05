import { useState } from 'react'
import { addKalip, addKalipBulk } from '../api'

export default function KalipEkle({ onAdded }) {
  const [girdi, setGirdi] = useState('')
  const [varsayilanZorluk, setVarsayilanZorluk] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const handleAdd = async () => {
    setError('')
    setSuccess('')

    const text = girdi.trim()
    if (!text) {
      setError('Kalıp metni boş olamaz.')
      return
    }

    const topluSatirlar = text
      .split('\n')
      .filter((line) => /^\s*(?:[KOZkoz]\d{1,3}|\d{1,3}\.)\s*(?:[—\-–]\s*)?/.test(line))

    if (topluSatirlar.length >= 2) {
      setLoading(true)
      try {
        const res = await addKalipBulk(text, varsayilanZorluk)
        const eklenenler = res.data.eklenenler || []
        const kaliplar = eklenenler.map((item) => item.kalip)
        const adlar = kaliplar.map((item) => item.ad).slice(0, 4).join(', ')
        setSuccess(
          `${kaliplar.length} kalıp eklendi${adlar ? `: ${adlar}${kaliplar.length > 4 ? '...' : ''}` : ''}`
        )
        setGirdi('')
        onAdded(kaliplar)
      } catch (e) {
        setError(e.response?.data?.detail || e.message)
      }
      setLoading(false)
      return
    }

    let kod = ''
    let aciklama = text

    const match = text.match(/^([KOZkoz]\d{1,3})\s*[—\-–]\s*/i)
    if (match) {
      kod = match[1].toUpperCase()
      aciklama = text.slice(match[0].length).trim()
    } else {
      const spaceMatch = text.match(/^([KOZkoz]\d{1,3})\s+/i)
      if (spaceMatch) {
        kod = spaceMatch[1].toUpperCase()
        aciklama = text.slice(spaceMatch[0].length).trim()
      } else {
        setError('Kalıp kodu bulunamadı. K01, O03, Z03 gibi bir kodla başlayın.')
        return
      }
    }

    setLoading(true)
    try {
      const res = await addKalip(kod, `${kod} — ${aciklama}`)
      const yamlInfo = res.data.yaml_dosya
        ? ` (YAML: ${res.data.yaml_dosya.split(/[\\/]/).pop()})`
        : ''
      const zorlukBilgisi = res.data.kalip.zorluk ? ` (${res.data.kalip.zorluk})` : ''
      setSuccess(`"${res.data.kalip.ad}" eklendi${zorlukBilgisi}${yamlInfo}`)
      setGirdi('')
      onAdded(res.data.kalip)
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    }
    setLoading(false)
  }

  return (
    <div className="card">
      <h3>Kalıp Ekle</h3>
      <p style={{ fontSize: '0.82rem', color: '#666', marginBottom: 12 }}>
        <strong>K</strong> (kolay), <strong>O</strong> (orta) veya <strong>Z</strong> (zor) harfiyle başlayan bir kodla girin.
        Aynı metinde satır başında <strong>K02</strong>, <strong>O11</strong>, <strong>Z56</strong> veya <strong>45.</strong> gibi ifadeler varsa ayrı kalıplar olarak toplu eklenir.
        <strong> 45.</strong> veya <strong>60.</strong> gibi kodsuz satırlar için zorluk aşağıdan seçilir; boş seçilirse zorluk atanmaz.
      </p>

      <div style={{ marginBottom: 12 }}>
        <label
          htmlFor="bulk-default-difficulty"
          style={{ display: 'block', fontSize: '0.82rem', color: '#666', marginBottom: 6 }}
        >
          Kodsuz toplu şablonlar için zorluk
        </label>
        <select
          id="bulk-default-difficulty"
          value={varsayilanZorluk}
          onChange={(e) => setVarsayilanZorluk(e.target.value)}
          style={{
            width: '100%',
            padding: 10,
            border: '1px solid #d1d5db',
            borderRadius: 8,
            fontSize: '0.9rem',
            background: '#fff',
          }}
        >
          <option value="">Boş bırak</option>
          <option value="kolay">Kolay</option>
          <option value="orta">Orta</option>
          <option value="zor">Zor</option>
        </select>
      </div>

      <textarea
        value={girdi}
        onChange={(e) => setGirdi(e.target.value)}
        placeholder={`K01 — Eş Grupları Say ve Toplamı Bul\nGörselde aynı tür nesneler eş gruplar hâlinde verilir...\n\nO11 — Modelden Sonucu Bul\nİki model birlikte okunur ve sonuç bulunur...\n\n45. Görselden Toplamı Bul\nÖğrenci görseldeki eş grupları sayarak toplamı belirler...`}
        style={{
          width: '100%',
          minHeight: 120,
          padding: 12,
          border: '1px solid #d1d5db',
          borderRadius: 8,
          fontSize: '0.9rem',
          fontFamily: 'inherit',
          resize: 'vertical',
          marginBottom: 12,
        }}
      />

      {error && <div className="error" style={{ marginBottom: 10 }}>{error}</div>}
      {success && <div className="status-badge success" style={{ marginBottom: 10 }}>{success}</div>}

      <button className="btn btn-success" onClick={handleAdd} disabled={loading || !girdi.trim()}>
        {loading ? 'Kalıp YAML üretiliyor...' : 'Kalıp Ekle / Toplu Ekle'}
      </button>
      {loading && (
        <p style={{ fontSize: '0.82rem', color: '#666', marginTop: 8 }}>
          GPT ile tam kalıp YAML dosyası üretiliyor, bu biraz sürebilir...
        </p>
      )}
    </div>
  )
}
