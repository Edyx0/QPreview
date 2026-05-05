export default function SoruOnizleme({ html }) {
  if (!html) {
    return (
      <div className="card preview-panel">
        <h3>Önizleme</h3>
        <p style={{ color: '#999' }}>Soru üretildiğinde burada görünecek.</p>
      </div>
    )
  }

  return (
    <div className="card preview-panel">
      <h3>Soru Önizleme</h3>
      <div dangerouslySetInnerHTML={{ __html: html }} />
    </div>
  )
}
