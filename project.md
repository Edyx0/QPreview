# MEB Soru Üretim Pipeline — Proje Dokümanı

> Bu doküman, projenin tüm gereksinimlerini, mimarisini, dosya yapısını, her modülün
> detaylı açıklamasını, API kontratlarını, frontend bileşenlerini, prompt şablonlarını,
> veri yapılarını ve akış döngüsünü eksiksiz biçimde tanımlar.
> Claude Code bu dokümanı okuyarak projeyi sıfırdan inşa edebilmelidir.

---

## 1. PROJE ÖZET

### 1.1 Amaç
MEB müfredat kitaplarının PDF'lerini analiz ederek, TYMM (Türkiye Yeterlilik ve
Müfredat Modeli) kurallarına uygun, zorluk seviyesine göre sınıflandırılmış soru
kalıpları üretmek ve bu kalıplardan tek tek HTML önizlemeli, SVG görselli, düzenlenebilir
sorular oluşturmak için bir web tabanlı pipeline uygulaması geliştirmek.

### 1.2 Kullanıcı Profili
- Tek kullanıcı (yerel geliştirme ortamında çalışacak)
- Eğitim içerik geliştiricisi
- Teknik bilgisi orta düzey

### 1.3 Temel Akış (Pipeline)

```
[Başlangıç — 1 kez çalışır]
  │
  ├── Adım 1: PDF Yükleme & Sayfa Sayfa Özetleme (GPT)
  ├── Adım 2: TYMM Kuralları Yükleme (YAML parse)
  ├── Adım 3: Soru Kalıbı Listesi Üretimi (özetler + kurallar + X/Y/Z)
  │
  ▼
[Ana Döngü — kullanıcı "çık" diyene kadar tekrarlar]
  │
  ├── Adım 4: Konu & Kalıp Seçimi (listeden)
  ├── Adım 5: Tek Soru Üretimi (GPT → metin + SVG görsel + seçenekler)
  ├── Adım 6: YAML Düzenleme & Tekrar Üretme (düzenle → önizle → beğenene kadar)
  ├── Adım 7: Kaydet (YAML dosyasına append) → Adım 4'e geri dön
  │
  └── [Kullanıcı "çık" diyene kadar Adım 4-7 tekrar eder]
```

### 1.4 Kritik Kurallar
- PDF özetleme ve TYMM yükleme sadece 1 KEZ çalışır, sonuç hafızada (session state) kalır
- Soru kalıbı listesi de 1 kez üretilir ve hafızada kalır
- Her soru kaydedildikten sonra Adım 4'e (konu seçimi) geri dönülür
- Kullanıcı her seferinde farklı veya aynı konuyu seçebilir
- Döngü kullanıcı "çık" diyene kadar devam eder
- Tüm üretilen sorular TEK bir YAML dosyasında birikir

---

## 2. TECH STACK

### 2.1 Backend
- **Python 3.11+**
- **FastAPI** — REST API framework
- **Uvicorn** — ASGI server
- **PyMuPDF (fitz)** — PDF okuma ve sayfa çıkarma
- **PyYAML** — YAML parse/serialize
- **OpenAI Python SDK (openai>=1.0)** — GPT API çağrıları
- **python-dotenv** — .env dosyasından API key okuma
- **python-multipart** — dosya yükleme desteği

### 2.2 Frontend
- **React 18** (Vite ile scaffold)
- **Monaco Editor** (@monaco-editor/react) — YAML düzenleme
- **Axios** — HTTP istekleri
- **React Router** — sayfa yönlendirme (opsiyonel, tek sayfa da olabilir)
- **Tailwind CSS** — stil (opsiyonel, minimal CSS de olabilir)

### 2.3 AI
- **OpenAI GPT-4o** (veya gpt-4o-mini) — tüm üretim işlemleri
- API key `.env` dosyasından okunur

### 2.4 Çalışma Ortamı
- Lokal geliştirme (localhost)
- Backend: http://localhost:8000
- Frontend: http://localhost:5173
- Veritabanı YOK — tüm state bellekte (in-memory dict)

---

## 3. KLASÖR YAPISI

```
ProjeDeneme/
│
├── backend/
│   ├── main.py                    # FastAPI app, CORS, tüm router'ları mount eder
│   ├── config.py                  # Ayarlar, OpenAI client init, dosya yolları
│   ├── session_state.py           # In-memory session state yönetimi
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── pdf_router.py          # PDF yükleme ve özetleme endpoint'leri
│   │   ├── tymm_router.py         # TYMM kuralları yükleme endpoint'leri
│   │   ├── kalip_router.py        # Soru kalıbı listesi üretim endpoint'leri
│   │   ├── soru_router.py         # Tek soru üretim, düzenleme, kaydetme endpoint'leri
│   │   └── session_router.py      # Session durumu sorgulama
│   ├── services/
│   │   ├── __init__.py
│   │   ├── pdf_service.py         # PDF okuma + GPT ile sayfa sayfa özetleme
│   │   ├── tymm_service.py        # TYMM YAML parse etme
│   │   ├── kalip_service.py       # Soru kalıbı listesi üretme (GPT)
│   │   ├── soru_service.py        # Tek soru üretme (GPT → metin + SVG)
│   │   └── yaml_service.py        # YAML okuma/yazma/append işlemleri
│   ├── prompts/
│   │   ├── __init__.py
│   │   ├── pdf_ozet_prompt.py     # PDF sayfa özetleme prompt şablonu
│   │   ├── kalip_listesi_prompt.py # Soru kalıbı listesi üretme prompt şablonu
│   │   └── soru_uretim_prompt.py  # Tek soru üretme prompt şablonu
│   └── requirements.txt
│
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   ├── index.html
│   └── src/
│       ├── App.jsx                # Ana uygulama, adım yönetimi
│       ├── main.jsx               # React entry point
│       ├── api.js                 # Axios instance ve API çağrıları
│       ├── components/
│       │   ├── Stepper.jsx        # Pipeline adım göstergesi
│       │   ├── PdfUploader.jsx    # PDF yükleme bileşeni
│       │   ├── TymmLoader.jsx     # TYMM durumu gösterme
│       │   ├── KalipForm.jsx      # X/Y/Z sayı girişi formu
│       │   ├── KalipListesi.jsx   # Üretilen kalıp listesi görünümü
│       │   ├── KonuSecici.jsx     # Konu ve kalıp seçme arayüzü
│       │   ├── SoruOnizleme.jsx   # HTML/SVG soru önizleme paneli
│       │   ├── YamlEditor.jsx     # Monaco Editor ile YAML düzenleme
│       │   ├── SoruIslemleri.jsx  # Tekrar Üret / Kaydet / Çık butonları
│       │   └── LoadingSpinner.jsx # Yükleme animasyonu
│       └── styles/
│           └── index.css          # Global stiller
│
├── kitapPdf/                      # Kullanıcının PDF yükleyeceği klasör
│   └── (boş — kullanıcı buraya PDF koyar veya UI'dan yükler)
│
├── TYMM/                          # TYMM kural dosyalarının bulunduğu klasör
│   └── (kullanıcı buraya .yaml koyar)
│
├── output/                        # Üretilen soru YAML'larının kaydedileceği klasör
│   └── (uygulama çalışınca burada dosyalar oluşur)
│
├── .env                           # OpenAI API key
├── .gitignore
└── README.md
```

---

## 4. BACKEND DETAYLARI

### 4.1 config.py

```python
"""
Sorumluluklar:
- .env dosyasından OPENAI_API_KEY okuma
- OpenAI client oluşturma
- Dosya yollarını tanımlama
- Model adını tanımlama
"""

# Sabitler:
OPENAI_MODEL = "gpt-4o"  # veya "gpt-4o-mini" (maliyet/hız dengesi)
PDF_DIR = "../kitapPdf"
TYMM_DIR = "../TYMM"
OUTPUT_DIR = "../output"
OUTPUT_FILE = "../output/sorular.yaml"  # Tüm sorular bu tek dosyada birikir

# OpenAI client:
# from openai import OpenAI
# client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
```

### 4.2 session_state.py

```python
"""
In-memory session state. Tek kullanıcı olduğu için basit bir dict yeterli.
Uygulama yeniden başlatılırsa state sıfırlanır (PDF'ler tekrar özetlenir).

State yapısı:
{
    "initialized": False,          # Başlangıç adımları tamamlandı mı?
    "pdf_ozetleri": [],            # Her sayfanın özeti (list of dict)
    "tymm_kurallari": {},          # Parse edilmiş TYMM kuralları
    "kalip_listesi": [],           # Üretilen soru kalıbı listesi
    "aktif_soru": None,            # Şu an düzenlenmekte olan soru (dict)
    "uretilen_sorular_sayisi": 0,  # Kaç soru kaydedildi
    "pdf_dosyalari": [],           # Yüklenen PDF dosya adları
    "tymm_dosyalari": [],          # Yüklenen TYMM dosya adları
}
"""
```

State alanlarının detaylı açıklamaları:

#### pdf_ozetleri (list of dict)
```python
[
    {
        "dosya": "matematik_2sinif.pdf",
        "sayfa_no": 1,
        "ozet": "Bu sayfada ... anlatılmaktadır.",
        "ogrenme_amaclari": ["MAT_2_1_1", "MAT_2_1_2"],
        "anahtar_kavramlar": ["toplama", "çıkarma", "doğal sayılar"]
    },
    # ... her sayfa için bir kayıt
]
```

#### tymm_kurallari (dict)
```python
{
    "dosya_adi": "kurallar.yaml",
    "icerik": { ... }  # YAML'dan parse edilen ham içerik (dict/list)
}
```

#### kalip_listesi (list of dict)
```python
[
    {
        "id": 1,
        "ad": "Tekrarlı Artışı Ritmik Sayma ile Bulma",
        "zorluk": "kolay",
        "aciklama": "Bu kalıpta öğrenciye kısa bir günlük yaşam durumu verilir...",
        "ogrenme_amaci": "MAT_2_1_1",
        "konu": "Sayılar ve Nicelikler"
    },
    # ... X + Y + Z adet kalıp
]
```

#### aktif_soru (dict veya None)
```python
{
    "kalip_id": 1,
    "kalip_adi": "Tekrarlı Artışı Ritmik Sayma ile Bulma",
    "zorluk": "kolay",
    "yaml_icerik": "... üretilen YAML string ...",
    "html_onizleme": "... render edilmiş HTML string ...",
    "svg_gorsel": "... SVG kodu ...",
    "versiyon": 1  # Her düzenleme/tekrar üretimde artar
}
```

### 4.3 Routers (API Endpoint'leri)

#### 4.3.1 pdf_router.py

```
POST /api/pdf/yukle
  - Açıklama: kitapPdf/ klasöründeki PDF'leri okur VEYA upload edilen PDF'leri alır
  - Request: multipart/form-data (opsiyonel — klasördekiler de otomatik okunabilir)
  - Response: { "dosyalar": ["kitap1.pdf", "kitap2.pdf"], "toplam_sayfa": 85 }
  - Not: Dosyalar kitapPdf/ klasörüne kaydedilir

POST /api/pdf/ozetle
  - Açıklama: Yüklenen PDF'lerin tüm sayfalarını GPT ile özetler
  - Request: {} (body gerekmez, session'daki PDF'leri kullanır)
  - Response: {
      "durum": "tamamlandi",
      "toplam_sayfa": 85,
      "ozetler": [
        { "dosya": "kitap1.pdf", "sayfa_no": 1, "ozet": "...", "ogrenme_amaclari": [...] },
        ...
      ]
    }
  - ÖNEMLI: Bu endpoint uzun sürer (her sayfa için GPT çağrısı).
    Frontend'de progress göstermek için SSE (Server-Sent Events) kullanılabilir.
  - State'e yazar: session_state["pdf_ozetleri"]
  - 1 KEZ ÇALIŞIR: Eğer session_state["pdf_ozetleri"] doluysa tekrar çalıştırmaz,
    mevcut veriyi döner.

GET /api/pdf/durum
  - Açıklama: PDF özetleme durumunu sorgular
  - Response: {
      "yuklu": true/false,
      "ozetlendi": true/false,
      "dosya_sayisi": 2,
      "sayfa_sayisi": 85,
      "ozet_sayisi": 85
    }
```

#### 4.3.2 tymm_router.py

```
POST /api/tymm/yukle
  - Açıklama: TYMM/ klasöründeki .yaml dosyalarını okur ve parse eder
  - Request: {} (body gerekmez, klasördeki dosyaları otomatik okur)
  - Response: {
      "durum": "tamamlandi",
      "dosyalar": ["kurallar.yaml"],
      "kural_ozeti": "... kuralların kısa özeti ..."
    }
  - State'e yazar: session_state["tymm_kurallari"]
  - 1 KEZ ÇALIŞIR: Eğer zaten yüklüyse mevcut veriyi döner.

GET /api/tymm/durum
  - Açıklama: TYMM yükleme durumunu sorgular
  - Response: {
      "yuklu": true/false,
      "dosya_sayisi": 1,
      "dosyalar": ["kurallar.yaml"]
    }
```

#### 4.3.3 kalip_router.py

```
POST /api/kalip/uret
  - Açıklama: PDF özetleri + TYMM kuralları kullanarak soru kalıbı listesi üretir
  - Request: {
      "kolay_sayi": 25,
      "orta_sayi": 35,
      "zor_sayi": 90
    }
  - Response: {
      "durum": "tamamlandi",
      "toplam": 150,
      "kaliplar": [
        {
          "id": 1,
          "ad": "Tekrarlı Artışı Ritmik Sayma ile Bulma",
          "zorluk": "kolay",
          "aciklama": "Bu kalıpta öğrenciye kısa bir günlük yaşam durumu verilir...",
          "ogrenme_amaci": "MAT_2_1_1",
          "konu": "Sayılar ve Nicelikler"
        },
        ...
      ]
    }
  - Ön koşul: pdf_ozetleri ve tymm_kurallari session'da mevcut olmalı
  - State'e yazar: session_state["kalip_listesi"]
  - 1 KEZ ÇALIŞIR: Eğer zaten üretilmişse mevcut listeyi döner.

GET /api/kalip/liste
  - Açıklama: Mevcut kalıp listesini döner (filtreleme ile)
  - Query params: ?zorluk=kolay&konu=Sayılar
  - Response: { "kaliplar": [...], "toplam": 150 }
```

#### 4.3.4 soru_router.py

```
POST /api/soru/uret
  - Açıklama: Seçilen kalıp için tek bir soru üretir (metin + SVG görsel + seçenekler)
  - Request: {
      "kalip_id": 1,
      "ek_talimatlar": ""  # Opsiyonel: kullanıcının ek yönlendirmesi
    }
  - Response: {
      "durum": "tamamlandi",
      "soru": {
        "kalip_id": 1,
        "kalip_adi": "Tekrarlı Artışı Ritmik Sayma ile Bulma",
        "zorluk": "kolay",
        "yaml_icerik": "... YAML string ...",
        "html_onizleme": "... render edilmiş HTML ...",
        "svg_gorsel": "... SVG kodu ...",
        "versiyon": 1
      }
    }
  - State'e yazar: session_state["aktif_soru"]
  - Bu endpoint her çağrıldığında YENİ soru üretir.

POST /api/soru/tekrar-uret
  - Açıklama: Düzenlenmiş YAML ile soruyu yeniden üretir
  - Request: {
      "yaml_icerik": "... düzenlenmiş YAML string ...",
      "ek_talimatlar": ""  # Opsiyonel
    }
  - Response: (aynı format, versiyon +1)
  - State günceller: session_state["aktif_soru"]

POST /api/soru/kaydet
  - Açıklama: Aktif soruyu output/sorular.yaml dosyasına append eder
  - Request: {} (aktif soruyu session'dan alır)
  - Response: {
      "durum": "kaydedildi",
      "dosya": "output/sorular.yaml",
      "toplam_soru_sayisi": 5,
      "kaydedilen_soru": "Tekrarlı Artışı Ritmik Sayma ile Bulma"
    }
  - State günceller:
    - session_state["aktif_soru"] = None
    - session_state["uretilen_sorular_sayisi"] += 1

GET /api/soru/aktif
  - Açıklama: Şu an düzenlenmekte olan soruyu döner
  - Response: session_state["aktif_soru"] veya null

POST /api/soru/yaml-guncelle
  - Açıklama: Kullanıcı YAML'ı manuel düzenlediğinde HTML önizlemeyi günceller
    (GPT çağrısı YAPMAZ — sadece YAML'dan HTML render eder)
  - Request: { "yaml_icerik": "..." }
  - Response: { "html_onizleme": "...", "svg_gorsel": "..." }
```

#### 4.3.5 session_router.py

```
GET /api/session/durum
  - Açıklama: Tüm session durumunu özetler
  - Response: {
      "pdf_yuklu": true/false,
      "pdf_ozetlendi": true/false,
      "tymm_yuklu": true/false,
      "kaliplar_uretildi": true/false,
      "aktif_soru_var": true/false,
      "uretilen_soru_sayisi": 5,
      "mevcut_adim": "kalip_secimi"  # veya "baslangic", "soru_uretim", vb.
    }

POST /api/session/sifirla
  - Açıklama: Tüm session'ı sıfırlar (yeniden başlamak için)
  - Response: { "durum": "sifirlandi" }
```

### 4.4 Services (İş Mantığı)

#### 4.4.1 pdf_service.py

```python
"""
Sorumluluklar:
1. kitapPdf/ klasöründeki PDF dosyalarını bul
2. PyMuPDF ile her sayfanın metnini çıkar
3. Her sayfa için GPT'ye özetleme prompt'u gönder
4. Yanıtları yapılandırılmış formatta topla

Fonksiyonlar:
- get_pdf_files() -> list[str]
    kitapPdf/ klasöründeki .pdf dosyalarının listesi
    
- extract_page_text(pdf_path: str, page_no: int) -> str
    Tek bir sayfanın ham metnini çıkarır
    
- summarize_page(page_text: str, page_no: int, pdf_name: str) -> dict
    GPT ile tek bir sayfayı özetler
    Dönen dict: {
        "dosya": str,
        "sayfa_no": int,
        "ozet": str,
        "ogrenme_amaclari": list[str],
        "anahtar_kavramlar": list[str]
    }
    
- summarize_all_pdfs() -> list[dict]
    Tüm PDF'lerin tüm sayfalarını sırayla özetler
    İlerleme bilgisini loglar
    
NOTLAR:
- Her sayfa bağımsız olarak özetlenir (sayfa bağlamı prompt'a eklenir)
- Rate limiting: GPT çağrıları arasında kısa bekleme (0.5s)
- Hata yönetimi: Bir sayfa başarısız olursa atlanır, loga yazılır
- Boş sayfalar (görsel-only) için özel işlem: "Bu sayfa görsel içeriklidir" notu
"""
```

#### 4.4.2 tymm_service.py

```python
"""
Sorumluluklar:
1. TYMM/ klasöründeki .yaml dosyalarını bul
2. YAML dosyalarını parse et
3. Kuralları yapılandırılmış formatta session'a yaz

Fonksiyonlar:
- get_tymm_files() -> list[str]
    TYMM/ klasöründeki .yaml dosyalarının listesi
    
- parse_tymm_file(file_path: str) -> dict
    Tek bir YAML dosyasını parse eder
    
- load_all_tymm() -> dict
    Tüm TYMM dosyalarını yükler ve birleştirir
    
NOTLAR:
- YAML parse hatalarını yakalayıp anlamlı hata mesajı döner
- Birden fazla YAML dosyası varsa hepsini tek dict'te birleştirir
- Dosya yolu: TYMM/ klasörü backend'den göreceli olarak "../TYMM"
"""
```

#### 4.4.3 kalip_service.py

```python
"""
Sorumluluklar:
1. PDF özetlerini ve TYMM kurallarını alarak GPT'ye soru kalıbı listesi ürettirmek
2. Kullanıcının belirttiği X (kolay), Y (orta), Z (zor) sayılarına göre üretim
3. Yapılandırılmış kalıp listesi döndürmek

Fonksiyonlar:
- generate_kalip_listesi(
    ozetler: list[dict],
    kurallar: dict,
    kolay: int,
    orta: int,
    zor: int
  ) -> list[dict]
    GPT'ye tek bir büyük prompt göndererek tüm kalıp listesini üretir.
    
    YAKLAŞIM:
    - Toplam T = X + Y + Z kalıp üretilecek
    - GPT'ye özetler + kurallar + zorluk tanımları verilir
    - GPT JSON formatında yanıt döner
    - Yanıt parse edilip list[dict] olarak döner
    
    HER KALIP DICT:
    {
        "id": int,
        "ad": str,           # Kalıp adı (ör: "Tekrarlı Artışı Ritmik Sayma ile Bulma")
        "zorluk": str,        # "kolay" | "orta" | "zor"
        "aciklama": str,      # 50-100 kelime açıklama
        "ogrenme_amaci": str, # İlgili öğrenme amacı kodu
        "konu": str           # Tema/konu adı
    }
    
NOTLAR:
- Prompt çok uzun olabilir (tüm özetler + tüm kurallar). Gerekirse özetleri
  önce kısaltıp sonra gönder.
- GPT yanıtı JSON olmalı. Prompt'ta JSON formatı zorunlu kıl.
- Eğer toplam çok fazlaysa (150+), batch halinde üret (50'şer).
- Zorluk seviyeleri tanımları:
    kolay: Öğrenci okuyacak ve cevaplayacak
    orta: Öğrenci okuyacak, anlayacak, hesaplayacak ve cevaplayacak
    zor: Öğrenci okuyacak, anlayacak, iki öğrenme amacını birleştirecek,
         hesaplayacak ve cevaplayacak
"""
```

#### 4.4.4 soru_service.py

```python
"""
Sorumluluklar:
1. Seçilen kalıp için tek bir soru üretmek (metin + SVG görsel + seçenekler)
2. Üretilen soruyu YAML formatına dönüştürmek
3. YAML'dan HTML önizleme render etmek
4. Düzenlenmiş YAML ile tekrar üretim yapmak

Fonksiyonlar:
- generate_soru(kalip: dict, ozetler: list, kurallar: dict) -> dict
    GPT'ye kalıp bilgisi + ilgili özetler + kurallar gönderir
    GPT'den YAML formatında soru döner
    Dönen dict: {
        "yaml_icerik": str,
        "html_onizleme": str,
        "svg_gorsel": str
    }
    
- regenerate_soru(yaml_icerik: str, ek_talimatlar: str) -> dict
    Düzenlenmiş YAML + ek talimatlarla GPT'den yeni versiyon ister
    
- yaml_to_html(yaml_icerik: str) -> dict
    YAML'ı parse edip HTML önizleme oluşturur (GPT ÇAĞIRMAZ)
    Dönen dict: { "html_onizleme": str, "svg_gorsel": str }
    
- save_soru(yaml_icerik: str, output_file: str) -> None
    YAML'ı dosyaya append eder
    Dosya yoksa oluşturur
    Her soru arasına "---" ayracı koyar (YAML multi-document)

SORU YAML ÇIKTI FORMATI (GPT'nin üreteceği format):
Aşağıdaki yapıda YAML üretilecek. Bu yapı, verdiğin örnek YAML şablonunun
(farkli_varlik_turlerini_ayri_ayri_sayma.yaml) soru-seviyesi çıktısıdır.
Kalıp-seviyesi YAML (meta, tymm_uyumu, generation_logic vb.) zaten
kalıp üretim aşamasında oluşturulmuştur. Burada üretilen, o kalıba uygun
TEK BİR SORUDUR.

---
soru:
  kalip_id: 1
  kalip_adi: "Tekrarlı Artışı Ritmik Sayma ile Bulma"
  zorluk: "kolay"
  konu: "Sayılar ve Nicelikler"
  ogrenme_amaci: "MAT_2_1_1"
  
  senaryo: |
    Elif, bahçedeki kelebekleri saymak istiyor.
    Her çiçeğin üzerinde kelebekler var.
    Görsele dikkatle bak ve kelebekleri say.
    
  gorsel:
    tur: "svg"
    aciklama: "Bahçede 5 çiçek, her çiçekte 3 kelebek"
    svg_kodu: |
      <svg viewBox="0 0 600 400" xmlns="http://www.w3.org/2000/svg">
        <!-- GPT burada SVG üretecek -->
      </svg>
      
  soru_koku: "Görselde toplam kaç kelebek vardır?"
  
  secenekler:
    - id: "A"
      metin: "12 kelebek"
      dogru: false
    - id: "B"
      metin: "15 kelebek"
      dogru: true
    - id: "C"
      metin: "18 kelebek"
      dogru: false
      
  dogru_cevap: "B"
  
  celdirici_analizi:
    A: "Öğrenci 4 çiçek saymış olabilir (4×3=12)"
    C: "Öğrenci 6 çiçek saymış olabilir (6×3=18)"
    
  meta:
    olusturma_tarihi: "2025-01-15"
    versiyon: 1
    kalip_yaml_ref: "farkli_varlik_turlerini_ayri_ayri_sayma.yaml"
---

HTML ÖNİZLEME RENDER MANTIĞI:
yaml_to_html() fonksiyonu şu yapıyı üretir:

<div class="soru-container">
  <div class="soru-header">
    <span class="zorluk-badge kolay">Kolay</span>
    <span class="kalip-adi">Tekrarlı Artışı Ritmik Sayma ile Bulma</span>
  </div>
  
  <div class="senaryo">
    <p>Elif, bahçedeki kelebekleri saymak istiyor...</p>
  </div>
  
  <div class="gorsel">
    <!-- SVG buraya inline olarak yerleşir -->
    <svg viewBox="0 0 600 400">...</svg>
  </div>
  
  <div class="soru-koku">
    <strong>Görselde toplam kaç kelebek vardır?</strong>
  </div>
  
  <div class="secenekler">
    <div class="secenek">A) 12 kelebek</div>
    <div class="secenek dogru">B) 15 kelebek ✓</div>
    <div class="secenek">C) 18 kelebek</div>
  </div>
  
  <div class="celdirici-analizi">
    <p><strong>A:</strong> Öğrenci 4 çiçek saymış olabilir</p>
    <p><strong>C:</strong> Öğrenci 6 çiçek saymış olabilir</p>
  </div>
</div>
"""
```

#### 4.4.5 yaml_service.py

```python
"""
Sorumluluklar:
1. YAML dosyası okuma
2. YAML dosyasına append etme (multi-document format)
3. YAML validasyon

Fonksiyonlar:
- read_yaml(file_path: str) -> dict | list
- append_to_yaml(file_path: str, content: str) -> None
    Dosya yoksa oluşturur
    Var olan dosyanın sonuna "---\n" + yeni içerik ekler
- validate_yaml(yaml_str: str) -> tuple[bool, str]
    YAML syntax kontrolü yapar
    Döner: (geçerli_mi, hata_mesaji)
    
NOTLAR:
- output/sorular.yaml dosyası YAML multi-document formatında olacak
- Her soru "---" ayracıyla ayrılır
- yaml.safe_load_all() ile tüm dokümanlar okunabilir
"""
```

### 4.5 Prompts (GPT Prompt Şablonları)

#### 4.5.1 pdf_ozet_prompt.py

```python
"""
Her sayfa için GPT'ye gönderilecek prompt.

SYSTEM PROMPT:
Sen bir eğitim içerik analiz uzmanısın. MEB müfredat kitaplarını analiz ediyorsun.
Verilen sayfa metnini analiz ederek aşağıdaki bilgileri çıkarman gerekiyor.

USER PROMPT ŞABLONU:

Aşağıda bir MEB kitabının {sayfa_no}. sayfasının metni verilmiştir.
Kitap adı: {kitap_adi}

--- SAYFA METNİ BAŞLANGIÇ ---
{sayfa_metni}
--- SAYFA METNİ BİTİŞ ---

Lütfen bu sayfayı analiz ederek aşağıdaki bilgileri JSON formatında döndür:

{
  "sayfa_no": <sayfa numarası>,
  "ozet": "<bu sayfada anlatılanların 3-5 cümlelik paragraf özeti>",
  "ogrenme_amaclari": [
    "<bu sayfanın hedeflediği öğrenme amaçları listesi>",
    "<MEB müfredat kodlarıyla birlikte (varsa)>"
  ],
  "anahtar_kavramlar": [
    "<sayfada geçen temel matematik kavramları>"
  ],
  "konu_basligi": "<sayfanın ait olduğu ana konu başlığı>",
  "alt_konu": "<varsa alt konu>",
  "sayfa_turu": "<anlatım | örnek | alıştırma | değerlendirme | görsel>"
}

KURALLAR:
1. Özet, sayfadaki içeriği sadık biçimde yansıtmalıdır.
2. Öğrenme amaçları MEB müfredat formatına uygun olmalıdır.
3. Eğer sayfa büyük ölçüde görsel içerikliyse, görselin ne anlattığını tahmin et.
4. Anahtar kavramlar sadece matematiksel terimler olmalıdır.
5. Sadece JSON döndür, başka hiçbir şey yazma.
"""
```

#### 4.5.2 kalip_listesi_prompt.py

```python
"""
Soru kalıbı listesi üretmek için GPT'ye gönderilecek prompt.

SYSTEM PROMPT:
Sen bir eğitim ölçme-değerlendirme uzmanısın. MEB müfredatına uygun soru kalıpları
tasarlıyorsun. Verilen öğrenme amaçlarını ve kuralları dikkate alarak soru kalıbı
listesi oluşturman gerekiyor.

USER PROMPT ŞABLONU:

## GÖREV
Aşağıda bir MEB kitabının sayfa özetleri ve TYMM kuralları verilmiştir.
Bu bilgileri kullanarak soru kalıbı listesi oluşturmanı istiyorum.

## SAYFA ÖZETLERİ
{tum_ozetler_json}

## TYMM KURALLARI
{tymm_kurallari_json}

## ZORLUK SEVİYELERİ VE SAYILAR
- Kolay ({kolay_sayi} adet): Öğrenci okuyacak soruyu ve cevaplayacak.
  Tek adım, tek işlem, doğrudan sonuç.
- Orta ({orta_sayi} adet): Öğrenci okuyacak, anlayacak, hesaplayacak ve cevaplayacak.
  İki adım, işlem seçimi, metin yorumlama gerektirir.
- Zor ({zor_sayi} adet): Öğrenci okuyacak, anlayacak, iki öğrenme amacını birleştirecek,
  hesaplayacak ve cevaplayacak. Çok adımlı, kavram birleştirme, analiz gerektirir.

## İSTENEN ÇIKTI
Toplam {toplam} adet soru kalıbı üret. Her kalıp için:
1. Kalıba özgün bir isim ver
2. 50-100 kelimelik açıklama yaz (ne sorulabilir, nasıl sorulur, neyi ölçer)
3. İlgili öğrenme amacını belirt
4. Konuyu belirt

## ÇIKTI FORMATI (SADECE JSON)
[
  {
    "id": 1,
    "ad": "Kalıp Adı",
    "zorluk": "kolay",
    "aciklama": "50-100 kelimelik açıklama...",
    "ogrenme_amaci": "MAT_2_1_1",
    "konu": "Sayılar ve Nicelikler"
  },
  ...
]

## KURALLAR
1. Öğrenme amaçlarını TAMAMEN kapsayacak şekilde kalıplar oluştur.
2. Aynı öğrenme amacı birden fazla kalıpta kullanılabilir ama her kalıp farklı olmalı.
3. Kalıp açıklamaları spesifik ve uygulanabilir olmalı, genel cümleler kullanma.
4. Zorluk seviyesi tanımlarına kesinlikle uy.
5. TYMM kurallarındaki yasaklara kesinlikle uy.
6. Sadece JSON döndür, başka hiçbir şey yazma.
"""
```

#### 4.5.3 soru_uretim_prompt.py

```python
"""
Tek bir soru üretmek için GPT'ye gönderilecek prompt.

SYSTEM PROMPT:
Sen bir eğitim içerik üreticisisin. MEB müfredatına uygun, 2. sınıf düzeyinde
sorular üretiyorsun. Soruları YAML formatında, SVG görselleriyle birlikte üretmen
gerekiyor.

USER PROMPT ŞABLONU:

## GÖREV
Aşağıdaki soru kalıbına uygun TEK BİR SORU üret.

## SORU KALIBI
Ad: {kalip_adi}
Zorluk: {zorluk}
Açıklama: {kalip_aciklamasi}
Öğrenme Amacı: {ogrenme_amaci}
Konu: {konu}

## İLGİLİ SAYFA ÖZETLERİ
{ilgili_ozetler}

## TYMM KURALLARI
{ilgili_kurallar}

## KALIP YAML ŞABLONU (varsa)
{kalip_yaml_sablonu}

## ÜRETİM KURALLARI

### Senaryo Kuralları:
- 3-5 cümle, kısa-orta uzunlukta, yaratıcı
- Sayıları doğrudan metinde VERME
- Görsele bakmadan çözülemeyecek şekilde yaz
- 2. sınıf düzeyinde sade Türkçe
- Hayatın doğal akışına uygun sahne
- Senaryo soru sormaz; soru kökü ayrı yazılır
- Senaryoda kişi/amaç/görev varsa ve yapı doğal duruyorsa soru kökü bunu devralarak üstteki metne bağlanabilir

### Görsel Kuralları (SVG):
- SVG formatında üret (viewBox="0 0 600 400")
- 2. sınıf çocuğunun anlayacağı basit, renkli, net görseller
- Nesneler sayılabilecek açıklıkta
- Doğal sahne (beyaz zemin üzerinde bağlamsız nesneler YASAK)
- Görselde yazı veya sayı OLMASIN
- Nesneler üst üste binmesin
- Her nesne türü farklı renkte olsun
- SVG temiz ve valid olsun

### Seçenek Kuralları:
- 3 seçenek (A, B, C)
- Sadece 1 doğru cevap
- Yanlış seçenekler makul hata türlerinden üretilsin
- Seçenekler sayı + nesne adı formatında

### Çeldirici Kuralları:
- Her yanlış seçenek için neden yanlış seçilebileceğini açıkla
- Makul öğrenci hataları: yanlış sayma, tür karıştırma, hızlı bakış hatası

## ÇIKTI FORMATI (SADECE YAML)

soru:
  kalip_id: {kalip_id}
  kalip_adi: "{kalip_adi}"
  zorluk: "{zorluk}"
  konu: "{konu}"
  ogrenme_amaci: "{ogrenme_amaci}"
  
  senaryo: |
    <3-5 cümle senaryo>
    
  gorsel:
    tur: "svg"
    aciklama: "<görselin kısa açıklaması>"
    svg_kodu: |
      <svg viewBox="0 0 600 400" xmlns="http://www.w3.org/2000/svg">
        <-- SVG içeriği -->
      </svg>
      
  soru_koku: "<tam soru cümlesi; mümkünse senaryodaki kişi/amaçla bağlantılı soru kökü>"
  
  secenekler:
    - id: "A"
      metin: "<seçenek metni>"
      dogru: false
    - id: "B"
      metin: "<seçenek metni>"
      dogru: true
    - id: "C"
      metin: "<seçenek metni>"
      dogru: false
      
  dogru_cevap: "<doğru şık harfi>"
  
  celdirici_analizi:
    <yanlış şık>: "<neden yanlış seçilebileceği>"
    <yanlış şık>: "<neden yanlış seçilebileceği>"
    
  meta:
    olusturma_tarihi: "<bugünün tarihi>"
    versiyon: 1

## EK TALİMATLAR (varsa)
{ek_talimatlar}

Sadece YAML döndür, başka hiçbir şey yazma. YAML'ın geçerli ve parse edilebilir olmasına dikkat et.
"""
```

Soru kökü notu:
- Kök yalnızca işlemi soran kopuk bir ifade olmamalıdır.
- Üst metin güçlü ve doğal bir hikâye bağı kuruyorsa `... istediğine göre ... hangisi olmalıdır?` gibi yapı kullanılabilir.
- Bu yapı her soruda zorunlu değildir; çoğu durumda doğal bir `Buna göre ...` kökü yeterlidir.
- Örnek: `Gizli Ajanlar Kulübü'ne girmek isteyen Can'ın sonuçları küçükten büyüğe sıralaması istendiğine göre doğru sıralama hangisi olmalıdır?`

---

## 5. FRONTEND DETAYLARI

### 5.1 App.jsx — Ana Uygulama Yapısı

```
Uygulama tek sayfa (SPA) olarak çalışır.
Adım bazlı ilerleme gösterir.
State yönetimi: React useState + useEffect (Redux gereksiz)

ADIMLAR:
1. "baslangic" — PDF yükleme + TYMM yükleme + Kalıp üretim formu
2. "kalip_listesi" — Üretilen kalıpları göster
3. "konu_secimi" — Kullanıcı konu/kalıp seçer
4. "soru_uretim" — Soru üretilir, önizleme + YAML editör gösterilir
5. "soru_duzenleme" — Düzenleme, tekrar üretim, kaydetme

Not: Adım 3-5 arası döngü halinde çalışır.
"Kaydet" sonrası otomatik Adım 3'e döner.
"Çık" butonu ile uygulama döngüsü sonlanır.
```

### 5.2 Bileşen Detayları

#### Stepper.jsx
```
Pipeline'ın hangi adımında olunduğunu gösteren üst bar.
Tamamlanan adımlar yeşil tik, aktif adım mavi, bekleyen gri.
Adımlar: Başlangıç → Kalıp Listesi → Konu Seçimi → Soru Üretim → Düzenleme
```

#### PdfUploader.jsx
```
- kitapPdf/ klasöründeki PDF'leri listeler
- Yeni PDF yükleme butonu (drag & drop veya file picker)
- "Özetle" butonu — tıklanınca POST /api/pdf/ozetle çağırır
- Progress bar gösterir (sayfa sayfa ilerleme)
- Tamamlandığında özet sayısını ve başarı mesajı gösterir
- Eğer zaten özetlenmişse "Özetler hazır ✓" gösterir
```

#### TymmLoader.jsx
```
- TYMM/ klasöründeki .yaml dosyalarını listeler
- Otomatik yükleme (sayfa açılınca)
- Yükleme durumunu gösterir
- Hata varsa hata mesajı gösterir
```

#### KalipForm.jsx
```
- 3 adet sayı girişi: Kolay (X), Orta (Y), Zor (Z)
- Toplam göstergesi: T = X + Y + Z
- "Kalıpları Üret" butonu
- Varsayılan değerler: Kolay=25, Orta=35, Zor=90
- Validasyon: Hepsi > 0 olmalı
```

#### KalipListesi.jsx
```
- Üretilen kalıpları tablo/kart formatında listeler
- Zorluk seviyesine göre renk kodlaması (yeşil/sarı/kırmızı)
- Filtreleme: zorluk seviyesi, konu
- Arama: kalıp adı veya açıklamasında arama
- Her kalıpta: id, ad, zorluk, konu, kısa açıklama
- Tıklanınca soru üretimine geçer
```

#### KonuSecici.jsx
```
- Kalıp listesinin etkileşimli versiyonu
- Daha önce hangi kalıplardan soru üretildiğini gösterir (sayaç)
- "Bu kalıptan soru üret" butonu
- Geri dön / Çık butonları
```

#### SoruOnizleme.jsx
```
- HTML render paneli (sağ taraf)
- Sorunun görsel önizlemesi:
  - Zorluk rozeti
  - Kalıp adı
  - Senaryo metni
  - SVG görsel (inline render)
  - Soru kökü
  - Seçenekler (doğru olan işaretli)
  - Çeldirici analizi
- dangerouslySetInnerHTML ile render (SVG için gerekli)
- Responsive tasarım
```

#### YamlEditor.jsx
```
- Monaco Editor entegrasyonu
- YAML syntax highlighting
- Sol panel (soru önizleme sağda)
- Otomatik YAML validasyon (kırmızı çizgi hata gösterimi)
- "Değişiklikleri Önizle" butonu — POST /api/soru/yaml-guncelle çağırır
  (GPT çağırmaz, sadece YAML'dan HTML render eder)
- Editor yüksekliği: ekranın %60'ı
- Font: monospace, 14px
```

#### SoruIslemleri.jsx
```
Buton grubu (YAML editörün altında):

1. "Tekrar Üret" (turuncu) — POST /api/soru/tekrar-uret
   Mevcut YAML'ı GPT'ye gönderip yeni versiyon ister
   Opsiyonel: ek talimat text input'u

2. "Önizlemeyi Güncelle" (mavi) — POST /api/soru/yaml-guncelle
   YAML'ı parse edip HTML önizlemeyi günceller (GPT çağırmaz)
   Kullanıcı YAML'da manuel değişiklik yaptığında kullanır

3. "Kaydet ve Sonraki" (yeşil) — POST /api/soru/kaydet
   Soruyu output/sorular.yaml'a append eder
   Başarılı olursa Adım 3'e (konu seçimi) geri döner

4. "Çık" (kırmızı) — Döngüyü sonlandırır
   Onay dialogu gösterir
   Session istatistiklerini gösterir (kaç soru üretildin)
```

#### LoadingSpinner.jsx
```
GPT çağrıları sırasında gösterilen yükleme animasyonu.
Mesajlar:
- "PDF sayfaları özetleniyor... (sayfa 12/85)"
- "Soru kalıpları üretiliyor..."
- "Soru üretiliyor..."
- "Tekrar üretiliyor..."
```

### 5.3 Sayfa Düzeni (Layout)

```
┌─────────────────────────────────────────────────┐
│  [Stepper: Başlangıç → Kalıplar → Seçim → Üretim → Düzenle]  │
├─────────────────────────────────────────────────┤
│                                                 │
│  BAŞLANGIÇ ADIMI:                               │
│  ┌──────────────────────────────────────────┐   │
│  │ PDF Yükleme        │ TYMM Durumu        │   │
│  │ [kitap1.pdf ✓]     │ [kurallar.yaml ✓]  │   │
│  │ [kitap2.pdf ✓]     │                    │   │
│  │ [Özetle] butonu    │                    │   │
│  └──────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────┐   │
│  │ Kalıp Üretim Formu                      │   │
│  │ Kolay: [25]  Orta: [35]  Zor: [90]      │   │
│  │ Toplam: 150                              │   │
│  │ [Kalıpları Üret]                         │   │
│  └──────────────────────────────────────────┘   │
│                                                 │
│  SORU ÜRETIM/DÜZENLEME ADIMI:                   │
│  ┌────────────────────┬─────────────────────┐   │
│  │ YAML Editor (sol)  │ HTML Önizleme (sağ) │   │
│  │                    │                     │   │
│  │ soru:              │ ┌─────────────────┐ │   │
│  │   kalip_id: 1      │ │ [Kolay] Kalıp   │ │   │
│  │   senaryo: |       │ │                 │ │   │
│  │     Elif bahçe...  │ │ Senaryo metni   │ │   │
│  │   gorsel:          │ │                 │ │   │
│  │     svg_kodu: |    │ │ [SVG Görsel]    │ │   │
│  │       <svg>...</svg│ │                 │ │   │
│  │   soru_koku: ...   │ │ Soru kökü       │ │   │
│  │   secenekler:      │ │ A) ...          │ │   │
│  │     - id: A        │ │ B) ... ✓        │ │   │
│  │       metin: ...   │ │ C) ...          │ │   │
│  │                    │ │                 │ │   │
│  │                    │ │ Çeldirici anal. │ │   │
│  │                    │ └─────────────────┘ │   │
│  ├────────────────────┴─────────────────────┤   │
│  │ [Tekrar Üret] [Önizle] [Kaydet ✓] [Çık] │   │
│  └──────────────────────────────────────────┘   │
│                                                 │
└─────────────────────────────────────────────────┘
```

### 5.4 api.js — API Çağrıları

```javascript
/*
Axios instance:
  baseURL: "http://localhost:8000/api"
  timeout: 120000  (GPT çağrıları uzun sürebilir)

Fonksiyonlar:
  // PDF
  uploadPdf(files) -> POST /pdf/yukle
  summarizePdfs() -> POST /pdf/ozetle
  getPdfStatus() -> GET /pdf/durum
  
  // TYMM
  loadTymm() -> POST /tymm/yukle
  getTymmStatus() -> GET /tymm/durum
  
  // Kalıp
  generateKaliplar(kolay, orta, zor) -> POST /kalip/uret
  getKaliplar(filters) -> GET /kalip/liste
  
  // Soru
  generateSoru(kalipId, ekTalimatlar) -> POST /soru/uret
  regenerateSoru(yamlIcerik, ekTalimatlar) -> POST /soru/tekrar-uret
  updatePreview(yamlIcerik) -> POST /soru/yaml-guncelle
  saveSoru() -> POST /soru/kaydet
  getAktifSoru() -> GET /soru/aktif
  
  // Session
  getSessionStatus() -> GET /session/durum
  resetSession() -> POST /session/sifirla
*/
```

---

## 6. SVG GÖRSEL ÜRETİM DETAYLARI

### 6.1 GPT'den SVG Üretim Kuralları

GPT'ye gönderilecek SVG üretim kuralları (soru_uretim_prompt'a dahil):

```
SVG ÜRETİM KURALLARI:
1. ViewBox: viewBox="0 0 600 400" (sabit)
2. Arka plan: açık, doğal sahne rengi (gökyüzü, çimen, su vb.)
3. Nesneler:
   - Basit geometrik şekillerle çizilmeli (circle, rect, ellipse, path)
   - Her nesne türü FARKLI RENKTE olmalı
   - Nesneler sayılabilecek büyüklükte (min 20x20px)
   - Nesneler arası min 10px boşluk
   - Üst üste binme YASAK
4. Sahne:
   - Doğal ve çocuk dostu
   - Beyaz zemin üzerinde bağlamsız nesneler YASAK
   - Arka plan basit ama bağlamsal (bahçe, göl, park vb.)
5. Yazı/Sayı:
   - SVG içinde HİÇBİR metin veya sayı OLMAMALI
   - Etiket, başlık, numara YASAK
6. Stiller:
   - stroke-width: 1-2px
   - Doygun, canlı renkler (çocuk görseli)
   - Yuvarlatılmış köşeler (rx, ry)
7. Boyut:
   - Toplam nesne sayısı 50'yi geçmemeli
   - Her nesne en az 20x20px alanda görünmeli
```

### 6.2 SVG Nesne Şablonları

GPT'nin kullanabileceği basit nesne şablonları (prompt'a dahil edilebilir):

```svg
<!-- Kelebek -->
<g transform="translate(x,y)">
  <ellipse cx="0" cy="-8" rx="8" ry="12" fill="#FF69B4" opacity="0.8"/>
  <ellipse cx="0" cy="8" rx="8" ry="12" fill="#FF69B4" opacity="0.8"/>
  <line x1="0" y1="-15" x2="0" y2="15" stroke="#333" stroke-width="1.5"/>
  <line x1="0" y1="-15" x2="-5" y2="-22" stroke="#333" stroke-width="1"/>
  <line x1="0" y1="-15" x2="5" y2="-22" stroke="#333" stroke-width="1"/>
</g>

<!-- Çiçek -->
<g transform="translate(x,y)">
  <circle cx="0" cy="0" r="6" fill="#FFD700"/>
  <circle cx="8" cy="0" r="5" fill="#FF6347"/>
  <circle cx="-8" cy="0" r="5" fill="#FF6347"/>
  <circle cx="0" cy="8" r="5" fill="#FF6347"/>
  <circle cx="0" cy="-8" r="5" fill="#FF6347"/>
  <line x1="0" y1="12" x2="0" y2="35" stroke="#228B22" stroke-width="2"/>
</g>

<!-- Elma -->
<g transform="translate(x,y)">
  <circle cx="0" cy="0" r="12" fill="#FF0000"/>
  <line x1="0" y1="-12" x2="2" y2="-18" stroke="#8B4513" stroke-width="2"/>
  <ellipse cx="4" cy="-14" rx="4" ry="2" fill="#228B22"/>
</g>

<!-- Ördek -->
<g transform="translate(x,y)">
  <ellipse cx="0" cy="0" rx="18" ry="12" fill="#FFD700"/>
  <circle cx="16" cy="-8" r="8" fill="#FFD700"/>
  <ellipse cx="22" cy="-6" rx="6" ry="3" fill="#FF8C00"/>
  <circle cx="18" cy="-10" r="2" fill="#000"/>
</g>

<!-- Yıldız -->
<polygon points="x,y-12 x+4,y-4 x+12,y-4 x+6,y+2 x+8,y+10 x,y+6 x-8,y+10 x-6,y+2 x-12,y-4 x-4,y-4" fill="#FFD700"/>
```

---

## 7. ÇALIŞMA AKIŞI (KULLANICI PERSPEKTİFİ)

### 7.1 İlk Açılış

1. Kullanıcı `npm run dev` (frontend) ve `uvicorn main:app` (backend) çalıştırır
2. Tarayıcıda http://localhost:5173 açılır
3. Uygulama session durumunu kontrol eder (GET /api/session/durum)
4. Eğer hiçbir şey hazır değilse "Başlangıç" adımı gösterilir

### 7.2 Başlangıç Adımı (1 kez)

1. **PDF Yükleme:**
   - kitapPdf/ klasöründeki dosyalar otomatik listelenir
   - Kullanıcı istererse UI'dan da yükleyebilir
   - "Özetle" butonuna basar
   - Progress bar: "Sayfa 1/85 özetleniyor..."
   - Tamamlanınca: "85 sayfa özetlendi ✓"
   - Sonuçlar session state'e yazılır

2. **TYMM Yükleme:**
   - TYMM/ klasöründeki .yaml dosyaları otomatik okunur
   - Parse edilip session state'e yazılır
   - "Kurallar yüklendi ✓" gösterilir

3. **Kalıp Üretimi:**
   - Kullanıcı X, Y, Z sayılarını girer
   - "Kalıpları Üret" butonuna basar
   - GPT tüm kalıpları üretir
   - Liste session state'e yazılır

4. Tüm başlangıç adımları tamamlanınca otomatik olarak "Konu Seçimi" adımına geçilir

### 7.3 Ana Döngü

1. **Konu Seçimi (Adım 4):**
   - Kalıp listesi gösterilir (filtrelenebilir)
   - Kullanıcı bir kalıp seçer
   - "Bu kalıptan soru üret" butonuna basar

2. **Soru Üretimi (Adım 5):**
   - Loading: "Soru üretiliyor..."
   - GPT soruyu üretir (metin + SVG + seçenekler)
   - Sol panel: YAML editör açılır
   - Sağ panel: HTML önizleme gösterilir

3. **Düzenleme Döngüsü (Adım 6):**
   - Kullanıcı YAML'ı inceleyebilir
   - Beğenmediyse YAML'da değişiklik yapabilir:
     a. Manuel düzenleme → "Önizlemeyi Güncelle" (GPT çağırmaz)
     b. "Tekrar Üret" → GPT'den yeni versiyon ister
   - Beğenene kadar bu döngü devam eder

4. **Kaydetme (Adım 7):**
   - "Kaydet ve Sonraki" butonuna basar
   - YAML dosyasına append edilir
   - Başarı mesajı gösterilir
   - Otomatik olarak Adım 4'e (Konu Seçimi) geri döner

5. **Çıkış:**
   - "Çık" butonuna basınca onay dialogu
   - "Toplam X soru ürettiniz" bilgisi
   - Session sonlanır

### 7.4 Tekrar Açılış

- Eğer uygulama kapatılıp tekrar açılırsa session sıfırlanır
- PDF'ler tekrar özetlenmeli (in-memory state kaybolur)
- TYMM kuralları tekrar yüklenmeli
- Kalıplar tekrar üretilmeli
- Ancak output/sorular.yaml dosyası korunur (diskte)

---

## 8. HATA YÖNETİMİ

### 8.1 Backend Hataları

```python
# Her endpoint'te try-except ile hata yakalama
# Standart hata response formatı:

{
    "durum": "hata",
    "hata_kodu": "PDF_PARSE_ERROR",
    "mesaj": "PDF dosyası okunamadı: kitap1.pdf",
    "detay": "Dosya bozuk veya şifreli olabilir."
}

# HTTP status kodları:
# 200 — Başarılı
# 400 — Geçersiz istek (eksik parametre, hatalı YAML vb.)
# 404 — Dosya bulunamadı
# 500 — Sunucu hatası (GPT timeout, parse hatası vb.)
# 503 — GPT API erişilemiyor
```

### 8.2 GPT Hata Yönetimi

```python
"""
1. Rate Limit: 429 hatası gelirse 5 saniye bekle, tekrar dene (max 3 deneme)
2. Timeout: 120 saniye timeout, aşılırsa hata döndür
3. Geçersiz JSON/YAML yanıt: Parse hatası olursa tekrar üretmeyi dene (max 2 deneme)
4. Boş yanıt: Tekrar dene
5. Token limiti: Prompt çok uzunsa özetleri kısaltarak tekrar gönder
"""
```

### 8.3 Frontend Hata Gösterimi

```
- Toast notification ile hata mesajları
- Loading durumunda hata olursa kırmızı uyarı
- YAML validasyon hataları editörde inline gösterim
- "Tekrar Dene" butonu her hata durumunda
```

---

## 9. .env DOSYASI

```
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o
# veya gpt-4o-mini (daha ucuz ama daha az kaliteli)
```

---

## 10. ÇALIŞTIRMA TALİMATLARI

### 10.1 Backend Kurulum

```bash
cd ProjeDeneme/backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 10.2 Frontend Kurulum

```bash
cd ProjeDeneme/frontend
npm install
npm run dev
```

### 10.3 requirements.txt

```
fastapi==0.115.0
uvicorn[standard]==0.30.0
python-dotenv==1.0.1
openai>=1.40.0
PyMuPDF==1.24.0
pyyaml==6.0.2
python-multipart==0.0.9
```

### 10.4 package.json (temel bağımlılıklar)

```json
{
  "dependencies": {
    "react": "^18.3.0",
    "react-dom": "^18.3.0",
    "@monaco-editor/react": "^4.6.0",
    "axios": "^1.7.0"
  },
  "devDependencies": {
    "vite": "^5.4.0",
    "@vitejs/plugin-react": "^4.3.0"
  }
}
```

---

## 11. ÖNCELİK SIRASI (GELİŞTİRME PLANI)

### Faz 1: İskelet (önce çalışan boş yapı)
1. Klasör yapısını oluştur
2. Backend: main.py + config.py + session_state.py + boş router'lar
3. Frontend: Vite + React scaffold + boş bileşenler
4. CORS ayarı, backend-frontend bağlantı testi

### Faz 2: PDF Pipeline
5. pdf_service.py — PDF okuma (PyMuPDF)
6. pdf_ozet_prompt.py — Prompt şablonu
7. pdf_router.py — Endpoint'ler
8. PdfUploader.jsx — Frontend bileşeni
9. Test: PDF yükle → özetle → sonuç gör

### Faz 3: TYMM Pipeline
10. tymm_service.py — YAML parse
11. tymm_router.py — Endpoint'ler
12. TymmLoader.jsx — Frontend bileşeni
13. Test: TYMM yükle → parse → sonuç gör

### Faz 4: Kalıp Üretimi
14. kalip_service.py — GPT ile kalıp listesi üretimi
15. kalip_listesi_prompt.py — Prompt şablonu
16. kalip_router.py — Endpoint'ler
17. KalipForm.jsx + KalipListesi.jsx — Frontend
18. Test: X/Y/Z gir → kalıplar üret → listele

### Faz 5: Soru Üretimi (Core)
19. soru_service.py — Tek soru üretimi + SVG
20. soru_uretim_prompt.py — Prompt şablonu
21. soru_router.py — Endpoint'ler
22. KonuSecici.jsx — Konu seçme
23. SoruOnizleme.jsx — HTML/SVG önizleme
24. Test: Kalıp seç → soru üret → önizle

### Faz 6: Düzenleme & Kaydetme
25. YamlEditor.jsx — Monaco Editor entegrasyonu
26. yaml_service.py — YAML append/validasyon
27. SoruIslemleri.jsx — Butonlar
28. yaml_to_html() render fonksiyonu
29. Test: Düzenle → önizle → tekrar üret → kaydet

### Faz 7: Döngü & Polish
30. Ana döngü akışı (Kaydet → Konu Seçimi geri dönüş)
31. Session yönetimi
32. Hata yönetimi ve toast notifications
33. Loading durumları
34. Stepper bileşeni
35. Son test: Tam akış (baştan sona 3-4 soru üret)

---

## 12. ÖRNEK YAML ŞABLONU REFERANSı

Bu proje kapsamında kullanılan örnek kalıp YAML'ı
(farkli_varlik_turlerini_ayri_ayri_sayma.yaml) aşağıdaki ana bölümlerden oluşur:

```yaml
# KALIP-SEVİYE YAML (soru üretim aşamasında GPT'ye referans olarak verilir):
meta:                    # Kalıp kimlik bilgileri
tymm_uyumu:             # Müfredat uyumu ve sınırlar
sahne_havuzlari:        # Kullanılabilecek sahneler
uygun_varlik_gruplari:  # Her sahne için uygun nesneler
varlik_secim_kurali:    # Nesne seçim kuralları
senaryo_kurali:         # Senaryo yazım kuralları
gorsel_kurali:          # Görsel tasarım kuralları
sayisal_dagilim_kurali: # Sayı aralıkları ve limitleri
varyant_kurali:         # Soru yapısı kuralları
format:                 # Çıktı format tanımı
correct_answer_logic:   # Doğru cevap mantığı
difficulty_logic:       # Zorluk seviyesi kıstasları
soru_kokleri:           # Kullanılabilecek soru kökleri
beceri:                 # Ölçülen beceriler
celdirici_stratejileri: # Çeldirici üretim stratejileri
generation_logic:       # Adım adım üretim mantığı
validation_checklist:   # Doğrulama kontrol listesi
kisa_ozet:             # Özet ve yasaklar
```

Bu YAML, pipeline'ın Adım 3'ünde (kalıp üretimi) oluşturulur ve
Adım 5'te (soru üretimi) GPT'ye referans olarak verilir.

---

## 13. KRİTİK NOTLAR

1. **Session State = Volatile**: Uygulama yeniden başlatılırsa tüm in-memory
   state kaybolur. output/sorular.yaml dosyası kalıcı tek çıktıdır.

2. **GPT Maliyet**: Her sayfa özetleme ~500 token, kalıp üretimi ~5000 token,
   her soru üretimi ~2000 token. 85 sayfalık bir kitap için yaklaşık toplam
   maliyet: ~$2-5 (gpt-4o) veya ~$0.5-1 (gpt-4o-mini).

3. **SVG Kalitesi**: GPT'nin ürettiği SVG'ler her zaman mükemmel olmayabilir.
   Bu yüzden YAML düzenleme + tekrar üretme döngüsü kritik.

4. **YAML Multi-Document**: output/sorular.yaml dosyası "---" ayracıyla
   ayrılan çoklu YAML dokümanı formatındadır. yaml.safe_load_all() ile okunur.

5. **Tek Kullanıcı**: Veritabanı, authentication, session token YOK.
   Basit in-memory dict yeterli.

6. **CORS**: Frontend localhost:5173, Backend localhost:8000.
   Backend'de CORS middleware gerekli.

7. **Long-Running Requests**: PDF özetleme uzun sürer.
   SSE veya polling ile ilerleme gösterilmeli.
   Frontend'de timeout 120 saniye olmalı.
