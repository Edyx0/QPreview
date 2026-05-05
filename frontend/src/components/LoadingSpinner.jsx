export default function LoadingSpinner({ message = 'Yükleniyor...' }) {
  return (
    <div className="loading-overlay">
      <div className="spinner"></div>
      <div className="loading-text">{message}</div>
    </div>
  )
}
