const STEPS = [
  { key: 'baslangic', label: 'Başlangıç' },
  { key: 'kalip_listesi', label: 'Kalıp Listesi' },
  { key: 'konu_secimi', label: 'Konu Seçimi' },
  { key: 'soru_uretim', label: 'Soru Üretim' },
  { key: 'soru_duzenleme', label: 'Düzenleme' },
]

export default function Stepper({ currentStep }) {
  const currentIndex = STEPS.findIndex((s) => s.key === currentStep)

  return (
    <div className="stepper">
      {STEPS.map((step, i) => {
        let cls = 'stepper-item'
        if (i < currentIndex) cls += ' completed'
        else if (i === currentIndex) cls += ' active'

        return (
          <div key={step.key} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            {i > 0 && <span className="stepper-arrow">›</span>}
            <div className={cls}>
              {i < currentIndex ? '✓ ' : ''}
              {step.label}
            </div>
          </div>
        )
      })}
    </div>
  )
}
