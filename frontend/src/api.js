import axios from 'axios'

const currentHost = typeof window !== 'undefined' ? window.location.hostname : '127.0.0.1'
const apiBaseURL = import.meta.env.DEV
  ? `http://${currentHost}:8000/api`
  : '/api'

const api = axios.create({
  baseURL: apiBaseURL,
  timeout: 600000,
})

// PDF
export const uploadPdf = (files) => {
  const formData = new FormData()
  files.forEach((f) => formData.append('files', f))
  return api.post('/pdf/yukle', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export const scanPdfs = () => api.post('/pdf/yukle')
export const getPdfStatus = () => api.get('/pdf/durum')

// PDF özetleme — SSE stream veya JSON (cache'den gelirse)
export const summarizePdfs = (onProgress, onDone, onError) => {
  return fetch(`${apiBaseURL}/pdf/ozetle`, { method: 'POST' }).then(async (response) => {
    const contentType = response.headers.get('content-type') || ''

    // Cache'den geliyorsa normal JSON döner
    if (contentType.includes('application/json')) {
      const data = await response.json()
      if (data.durum === 'zaten_tamamlandi') {
        onDone({ ozetler: data.ozetler, toplam_sayfa: data.toplam_sayfa })
      }
      return
    }

    // SSE stream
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
            if (data.type === 'progress') onProgress(data)
            else if (data.type === 'done') onDone(data)
            else if (data.type === 'error') onError(data)
          } catch (e) {
            // JSON parse hatası — atla
          }
        }
      }
    }
  })
}

// TYMM
export const loadTymm = () => api.post('/tymm/yukle')
export const getTymmStatus = () => api.get('/tymm/durum')

// Kalıp
export const generateKaliplar = (kolay, orta, zor) =>
  api.post('/kalip/uret', { kolay_sayi: kolay, orta_sayi: orta, zor_sayi: zor })
export const getKaliplar = (filters) => api.get('/kalip/liste', { params: filters })
export const addKalip = (kod, aciklama) => api.post('/kalip/ekle', { kod, aciklama })
export const addKalipBulk = (metin, varsayilanZorluk = '') =>
  api.post('/kalip/ekle-toplu', { metin, varsayilan_zorluk: varsayilanZorluk })
export const deleteKalip = (kalipId) => api.delete(`/kalip/sil/${kalipId}`)

// Soru
export const generateSoru = (kalip, ekTalimatlar = '') =>
  api.post('/soru/uret', { kalip_id: kalip.id, kalip: kalip, ek_talimatlar: ekTalimatlar })
export const regenerateSoru = (yamlIcerik, ekTalimatlar = '') =>
  api.post('/soru/tekrar-uret', { yaml_icerik: yamlIcerik, ek_talimatlar: ekTalimatlar })
export const updatePreview = (yamlIcerik, ekTalimatlar = '') =>
  api.post('/soru/yaml-guncelle', { yaml_icerik: yamlIcerik, ek_talimatlar: ekTalimatlar })
export const saveSoru = () => api.post('/soru/kaydet')
export const getAktifSoru = () => api.get('/soru/aktif')

// Session
export const getSessionStatus = () => api.get('/session/durum')
export const resetSession = () => api.post('/session/sifirla')
