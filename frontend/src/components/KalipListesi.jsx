import { useState } from 'react'

export default function KalipListesi({ kaliplar, onSelect }) {
  const [zorlukFilter, setZorlukFilter] = useState('')
  const [search, setSearch] = useState('')

  const filtered = kaliplar.filter((k) => {
    if (zorlukFilter && k.zorluk !== zorlukFilter) return false
    if (search) {
      const s = search.toLowerCase()
      return k.ad.toLowerCase().includes(s) || k.aciklama?.toLowerCase().includes(s) || k.konu?.toLowerCase().includes(s)
    }
    return true
  })

  const konular = [...new Set(kaliplar.map((k) => k.konu).filter(Boolean))]

  return (
    <div className="card">
      <h2>Soru Kalıpları ({kaliplar.length} adet)</h2>

      <div className="filter-bar">
        <select value={zorlukFilter} onChange={(e) => setZorlukFilter(e.target.value)}>
          <option value="">Tüm Zorluklar</option>
          <option value="kolay">Kolay</option>
          <option value="orta">Orta</option>
          <option value="zor">Zor</option>
        </select>
        <input
          type="text"
          placeholder="Kalıp ara..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <span style={{ color: '#999', fontSize: '0.85rem' }}>{filtered.length} sonuç</span>
      </div>

      <div className="kalip-grid">
        {filtered.map((k) => (
          <div key={k.id} className="kalip-card" onClick={() => onSelect(k)}>
            <span className={`zorluk-badge ${k.zorluk}`}>{k.zorluk}</span>
            <h4>{k.ad}</h4>
            <p>{k.aciklama?.slice(0, 120)}...</p>
            <div className="meta">
              {k.konu} | {k.ogrenme_amaci}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
