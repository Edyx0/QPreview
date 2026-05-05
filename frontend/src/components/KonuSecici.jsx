import { useState } from 'react'

export default function KonuSecici({ kaliplar, onSelect, onDelete, onQuit, uretimSayisi }) {
  const [zorlukFilter, setZorlukFilter] = useState('')
  const [search, setSearch] = useState('')

  const filtered = kaliplar.filter((k) => {
    if (zorlukFilter && k.zorluk !== zorlukFilter) return false
    if (search) {
      const s = search.toLowerCase()
      return k.ad.toLowerCase().includes(s) || k.konu?.toLowerCase().includes(s)
    }
    return true
  })

  return (
    <div className="card">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <h2>Kalıp Seçimi</h2>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          <span style={{ fontSize: '0.85rem', color: '#666' }}>
            Üretilen: <strong>{uretimSayisi}</strong> soru
          </span>
          <button className="btn btn-danger" onClick={onQuit}>
            Çık
          </button>
        </div>
      </div>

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
      </div>

      <div className="kalip-grid">
        {filtered.map((k) => (
          <div key={k.id} className="kalip-card" onClick={() => onSelect(k)}>
            <span className={`zorluk-badge ${k.zorluk}`}>{k.zorluk}</span>
            <h4>{k.ad}</h4>
            <p>{k.aciklama?.slice(0, 100)}...</p>
            <div className="meta">{k.konu}</div>
            <div style={{ display: 'flex', gap: 8, marginTop: 10 }}>
              <button
                className="btn btn-primary"
                style={{ fontSize: '0.8rem', padding: '6px 12px' }}
                onClick={(e) => {
                  e.stopPropagation()
                  onSelect(k)
                }}
              >
                Bu kalıptan soru üret
              </button>
              <button
                className="btn btn-danger"
                style={{ fontSize: '0.8rem', padding: '6px 12px' }}
                onClick={(e) => {
                  e.stopPropagation()
                  onDelete(k)
                }}
              >
                Kaldır
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
