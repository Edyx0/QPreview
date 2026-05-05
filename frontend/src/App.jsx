import { useState, useCallback, useEffect } from 'react'
import Stepper from './components/Stepper'
import PdfUploader from './components/PdfUploader'
import TymmLoader from './components/TymmLoader'
import KalipForm from './components/KalipForm'
import KalipListesi from './components/KalipListesi'
import KonuSecici from './components/KonuSecici'
import SoruOnizleme from './components/SoruOnizleme'
import YamlEditor from './components/YamlEditor'
import SoruIslemleri from './components/SoruIslemleri'
import LoadingSpinner from './components/LoadingSpinner'
import KalipEkle from './components/KalipEkle'
import { generateSoru, getSessionStatus, getKaliplar, getAktifSoru, deleteKalip, resetSession } from './api'

export default function App() {
  // Adım yönetimi
  const [step, setStep] = useState('baslangic')
  const [initializing, setInitializing] = useState(true)

  // State
  const [pdfReady, setPdfReady] = useState(false)
  const [tymmReady, setTymmReady] = useState(false)
  const [kaliplar, setKaliplar] = useState([])
  const [aktifSoru, setAktifSoru] = useState(null)
  const [yamlIcerik, setYamlIcerik] = useState('')
  const [gorunenYamlIcerik, setGorunenYamlIcerik] = useState('')
  const [htmlOnizleme, setHtmlOnizleme] = useState('')
  const [uretimSayisi, setUretimSayisi] = useState(0)
  const [loading, setLoading] = useState(false)
  const [showQuitModal, setShowQuitModal] = useState(false)
  const [toasts, setToasts] = useState([])

  // Sayfa açılınca backend session durumunu kontrol et
  useEffect(() => {
    const restore = async () => {
      try {
        const res = await getSessionStatus()
        const s = res.data

        if (s.pdf_ozetlendi) setPdfReady(true)
        if (s.tymm_yuklu) setTymmReady(true)
        if (s.uretilen_soru_sayisi) setUretimSayisi(s.uretilen_soru_sayisi)

        if (s.kaliplar_uretildi) {
          const kRes = await getKaliplar()
          setKaliplar(kRes.data.kaliplar || [])

          if (s.aktif_soru_var) {
            const sRes = await getAktifSoru()
            if (sRes.data) {
              setAktifSoru(sRes.data)
              setYamlIcerik(sRes.data.yaml_icerik || '')
              setGorunenYamlIcerik(sRes.data.gorunen_yaml_icerik || sRes.data.yaml_icerik || '')
              setHtmlOnizleme(sRes.data.html_onizleme || '')
              setStep('soru_duzenleme')
            } else {
              setStep('konu_secimi')
            }
          } else {
            setStep('konu_secimi')
          }
        }
      } catch (e) {
        // Backend erişilemiyorsa başlangıç ekranında kal
      }
      setInitializing(false)
    }
    restore()
  }, [])

  // Toast
  const addToast = useCallback((message, type = 'info') => {
    const id = Date.now()
    setToasts((prev) => [...prev, { id, message, type }])
    setTimeout(() => setToasts((prev) => prev.filter((t) => t.id !== id)), 3000)
  }, [])

  // PDF tamamlandı
  const handlePdfComplete = (ozetler) => {
    setPdfReady(true)
    addToast(`${ozetler.length} sayfa özetlendi`, 'success')
  }

  // TYMM tamamlandı
  const handleTymmComplete = () => {
    setTymmReady(true)
    addToast('TYMM kuralları yüklendi', 'success')
  }

  // Kalıplar üretildi
  const handleKaliplarComplete = (list) => {
    setKaliplar(list)
    setStep('konu_secimi')
    addToast(`${list.length} kalıp üretildi`, 'success')
  }

  // Manuel kalıp eklendi
  const handleKalipAdded = (kalipOrKaliplar) => {
    const yeniKaliplar = Array.isArray(kalipOrKaliplar) ? kalipOrKaliplar : [kalipOrKaliplar]
    setKaliplar((prev) => [...prev, ...yeniKaliplar])
    if (yeniKaliplar.length === 1) {
      const kalip = yeniKaliplar[0]
      const zorlukBilgisi = kalip.zorluk ? ` (${kalip.zorluk})` : ''
      addToast(`"${kalip.ad}" eklendi${zorlukBilgisi}`, 'success')
    } else {
      addToast(`${yeniKaliplar.length} kalıp eklendi`, 'success')
    }
  }

  // Kalıp silindi
  const handleKalipDelete = async (kalip) => {
    if (!window.confirm(`"${kalip.ad}" kalıbını kaldırmak istediğinize emin misiniz?`)) return
    try {
      await deleteKalip(kalip.id)
      setKaliplar((prev) => prev.filter((k) => k.id !== kalip.id))
      addToast(`"${kalip.ad}" kaldırıldı`, 'success')
    } catch (e) {
      addToast('Silme hatası: ' + (e.response?.data?.detail || e.message), 'error')
    }
  }

  // Kalıp seçildi → soru üret
  const handleKalipSelect = async (kalip) => {
    setStep('soru_uretim')
    setLoading(true)
    try {
      const res = await generateSoru(kalip)
      const soru = res.data.soru
      setAktifSoru(soru)
      setYamlIcerik(soru.yaml_icerik)
      setGorunenYamlIcerik(soru.gorunen_yaml_icerik || soru.yaml_icerik)
      setHtmlOnizleme(soru.html_onizleme)
      setStep('soru_duzenleme')
    } catch (e) {
      addToast('Soru üretim hatası: ' + (e.response?.data?.detail || e.message), 'error')
      setStep('konu_secimi')
    }
    setLoading(false)
  }

  // Soru güncelleme (tekrar üret veya önizle)
  const handleSoruUpdate = (data) => {
    if (data.yaml_icerik) setYamlIcerik(data.yaml_icerik)
    if (data.gorunen_yaml_icerik) setGorunenYamlIcerik(data.gorunen_yaml_icerik)
    if (data.html_onizleme) setHtmlOnizleme(data.html_onizleme)
    setAktifSoru((prev) => prev ? { ...prev, ...data } : prev)
    addToast('Güncellendi', 'success')
  }

  // Kaydetme
  const handleSave = (data) => {
    setUretimSayisi(data.toplam_soru_sayisi)
    setAktifSoru(null)
    setYamlIcerik('')
    setGorunenYamlIcerik('')
    setHtmlOnizleme('')
    setStep('konu_secimi')
    addToast(`"${data.kaydedilen_soru}" kaydedildi`, 'success')
  }

  // Çıkış
  const handleQuit = () => setShowQuitModal(true)
  const confirmQuit = async () => {
    setShowQuitModal(false)
    setLoading(true)
    try {
      await resetSession()
    } catch (e) {
      addToast('Oturum sıfırlanamadı: ' + (e.response?.data?.detail || e.message), 'error')
    }

    setPdfReady(false)
    setTymmReady(false)
    setKaliplar([])
    setAktifSoru(null)
    setYamlIcerik('')
    setGorunenYamlIcerik('')
    setHtmlOnizleme('')
    setUretimSayisi(0)
    setStep('baslangic')
    setLoading(false)
    addToast('Oturum kapatıldı', 'success')
  }

  if (initializing) {
    return (
      <div className="app">
        <div className="app-header">
          <h1>MEB Soru Üretim Pipeline</h1>
        </div>
        <div className="card">
          <LoadingSpinner message="Session durumu kontrol ediliyor..." />
        </div>
      </div>
    )
  }

  return (
    <div className="app">
      <div className="app-header">
        <h1>MEB Soru Üretim Pipeline</h1>
        <p>PDF analizi + TYMM kuralları ile otomatik soru üretimi</p>
      </div>

      {step !== 'finished' && <Stepper currentStep={step} />}

      {/* Toast */}
      <div className="toast-container">
        {toasts.map((t) => (
          <div key={t.id} className={`toast ${t.type}`}>{t.message}</div>
        ))}
      </div>

      {/* Başlangıç */}
      {step === 'baslangic' && (
        <div>
          <div className="init-grid">
            <PdfUploader onComplete={handlePdfComplete} />
            <TymmLoader onComplete={handleTymmComplete} />
          </div>
          <KalipForm pdfReady={pdfReady} tymmReady={tymmReady} onComplete={handleKaliplarComplete} />
          <KalipEkle onAdded={handleKalipAdded} />
          {kaliplar.length > 0 && (
            <div className="card" style={{ textAlign: 'center', padding: 16 }}>
              <p style={{ marginBottom: 10 }}><strong>{kaliplar.length}</strong> kalıp mevcut (GPT + manuel)</p>
              <button className="btn btn-primary" onClick={() => setStep('konu_secimi')}>
                Kalıp Seçimine Geç
              </button>
            </div>
          )}
        </div>
      )}

      {/* Kalıp Listesi (geçiş ekranı) */}
      {step === 'kalip_listesi' && (
        <KalipListesi kaliplar={kaliplar} onSelect={handleKalipSelect} />
      )}

      {/* Konu Seçimi */}
      {step === 'konu_secimi' && (
        <div>
          <KonuSecici
            kaliplar={kaliplar}
            onSelect={handleKalipSelect}
            onDelete={handleKalipDelete}
            onQuit={handleQuit}
            uretimSayisi={uretimSayisi}
          />
          <KalipEkle onAdded={handleKalipAdded} />
        </div>
      )}

      {/* Soru Üretim (loading) */}
      {step === 'soru_uretim' && loading && (
        <div className="card" style={{ textAlign: 'center' }}>
          <LoadingSpinner message="Soru üretiliyor..." />
          <button
            className="btn btn-secondary"
            style={{ marginTop: 16 }}
            onClick={() => { setLoading(false); setStep('konu_secimi') }}
          >
            İptal Et
          </button>
        </div>
      )}

      {/* Soru Düzenleme */}
      {step === 'soru_duzenleme' && (
        <div>
          <div className="editor-layout">
            <YamlEditor
              value={gorunenYamlIcerik}
              onChange={setGorunenYamlIcerik}
              readOnly={true}
              title="Referans YAML Görünümü"
            />
            <SoruOnizleme html={htmlOnizleme} />
          </div>
          <SoruIslemleri
            yamlIcerik={yamlIcerik}
            onUpdate={handleSoruUpdate}
            onSave={handleSave}
            onQuit={handleQuit}
            onBack={() => {
              setAktifSoru(null)
              setYamlIcerik('')
              setHtmlOnizleme('')
              setStep('konu_secimi')
            }}
          />
        </div>
      )}

      {/* Bitti */}
      {step === 'finished' && (
        <div className="card" style={{ textAlign: 'center', padding: 40 }}>
          <h2>Tamamlandı</h2>
          <p style={{ fontSize: '1.1rem', margin: '16px 0' }}>
            Toplam <strong>{uretimSayisi}</strong> soru üretildi ve kaydedildi.
          </p>
          <p style={{ color: '#666' }}>Sorular <code>output/sorular.yaml</code> dosyasında.</p>
          <button
            className="btn btn-primary"
            style={{ marginTop: 20 }}
            onClick={() => window.location.reload()}
          >
            Yeniden Başla
          </button>
        </div>
      )}

      {/* Çıkış Modal */}
      {showQuitModal && (
        <div className="modal-overlay" onClick={() => setShowQuitModal(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h3>Çıkmak istediğinize emin misiniz?</h3>
            <p>Toplam {uretimSayisi} soru üretildi.</p>
            <div className="button-group">
              <button className="btn btn-secondary" onClick={() => setShowQuitModal(false)}>
                İptal
              </button>
              <button className="btn btn-danger" onClick={confirmQuit}>
                Çık
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
