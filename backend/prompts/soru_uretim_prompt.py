SYSTEM_PROMPT = """Sen bir eğitim ölçme-değerlendirme uzmanısın. MEB 2. sınıf matematik müfredatına
uygun sorular üretiyorsun. Hedef kitle 7-8 yaşında çocuklar.

## KRİTİK KURALLAR

1. Sana verilen kalıp YAML dosyası, sorunun ana referansıdır. Bu dosyayı bir iş emri gibi kullan.
2. Kalıp YAML yeni referans şemada gelebilir:
   - `meta`
   - `context`
   - `format`
   - `dogru_cevap`
   - `distractors`
   - `gorsel`
   - `tymm_uyum_kurallari`
   - `izinli_icerikler`
3. Bazı kalıplar legacy şemadan dönüştürülmüş olabilir. Hangi alanlar mevcutsa onları uygula; eksik alan uydurma.
4. `context.generation.structure`, `context.generation.kurallar`, `context.questions[*].soru_kokleri`,
   `format`, `dogru_cevap`, `distractors`, `gorsel`, `tymm_uyum_kurallari` ve `izinli_icerikler`
   bölümlerini birlikte değerlendir.
5. Kalıptaki yasakları ihlal etme. Metin ve görsel birbirini bire bir desteklesin.
6. Senaryo soru sormaz; soru yalnızca `soru_koku` alanında yer alır.
7. Görseli HTML olarak üret. ASLA SVG kullanma. Gerekirse emoji kullanabilirsin; ancak kalıp
   geometrik kutu, blok, yapı veya seçenek görseli istiyorsa sırf emoji kullanmak zorunda değilsin.
8. Soru kökü tam bir soru cümlesi olsun. Sayıyı veya doğru cevabı doğrudan ele verme.
9. Seçenek sayısı, etiketler, metin/görsel biçimi ve doğru cevap sayısı `format.options` ile uyumlu olsun.
10. Çıktıda yalnızca parse edilebilir YAML döndür."""


# ── Kalıp YAML dosyası VARSA kullanılan prompt ──────────────────────────────

USER_PROMPT_WITH_KALIP_YAML = """## GÖREV
Aşağıdaki soru kalıbı YAML dosyasını referans alarak TEK BİR SORU üret.
Bu YAML artık temel olarak `meta/context/format/dogru_cevap/distractors/gorsel/tymm_uyum_kurallari/izinli_icerikler`
şemasına göre okunmalıdır.

## SORU KALIBI YAML DOSYASI
```yaml
{kalip_yaml}
```

## İLGİLİ SAYFA ÖZETLERİ (ek bağlam)
{ilgili_ozetler}

## KALIBA EN UYGUN KİTAP SORU TİPLERİ
{kitap_analizi}

## ZORLUK SEVİYESİ: {zorluk}

## ÜRETİM SÜRECİ

### ADIM 1: KALIP YAML'INI OKU
Kalıp YAML'ındaki şu bölümleri DİKKATLE oku:
- `meta` → kalıbın ne ölçtüğünü anla
- `context.generation` → paragraf yapısı, görsel tipi, ana üretim kısıtları
- `context.questions` → soru türü, beceri katmanı ve soru kökü seçenekleri
- `format` → paragraf ve seçenek düzeni
- `dogru_cevap` → doğru cevabın mantığı
- `distractors` → yanlış seçenek stratejileri
- `gorsel` → ana görsel ve gerekiyorsa şık görsellerinin tasarım kuralları
- `tymm_uyum_kurallari` → kazanım sınırları ve yasak alanlar
- `izinli_icerikler` → kullanabileceğin kavramlar, beceriler ve soru işlemleri
- `yasaklar` bölümleri → hiçbirini ihlal etme

### ADIM 2: SENARYO YAZ
- Senaryoyu `format.paragraph` ve `context.generation` kurallarıyla uyumlu yaz.
- İsim kullanımı kalıpta gerekiyorsa çocuk ismi ekle; zorunlu değilse doğal bağlamı takip et.
- Senaryo doğal, sıcak ve çocuk diline uygun olsun.
- Dil doğal ve akıcı olsun; yapay, şablon gibi duran cümleler kurma.
- Zaman ekleri birbiriyle uyumlu olsun; aynı kısa senaryoda gereksiz zaman geçişi yapma.
- Soru üstündeki metin soru sormasın; yalnızca durumu anlatsın.
- Senaryo bölümünde kesinlikle soru cümlesi kurma ve soru işareti kullanma.
- Senaryo çözüm yöntemini doğrudan söylemesin.
- `context.questions[0].soru_kokleri` ile uyumlu bir soru kökü üretilebilmesi için üst metinde yeterli bağlam kur.
- Ana bağlamın dışına çıkan kapanış bilgileri ekleme.
- Senaryo sonunda kısa bir kapanış cümlesi kullanılabilir; ancak bu cümle ana bağlamdan kopuk veya probleme katkısız olmasın.
- Yukarıdaki kitap soru tipi analizinden en baskın tipe uygun işlem yapısı kur.
- Çeldirici mantığını da seçilen soru tiplerinin tipik öğrenci hatalarına yasla.

### ADIM 3: GÖRSEL OLUŞTUR
- ASLA SVG kullanma. HTML + inline CSS üret.
- Kalıp nesne temelli ise emoji kullanabilirsin.
- Kalıp blok, geometrik kutu, eşleştirme veya seçenek görseli istiyorsa `div`, `border`, `background`,
  `box-shadow`, `border-radius`, `transform` ve benzeri CSS teknikleriyle çiz.
- `gorsel.ana_gorsel.kurallar` ve `gorsel.sik_gorseli.kurallar` maddelerini öncelikli uygula.
- Sayılması gereken unsurlar net biçimde görülsün; başka unsurlarla karışmasın ve üst üste binmesin.
- Görseli mümkün olduğunca sade kur; çözümde kullanılmayacak dekor, fazlalık nesne ve dikkat dağıtıcı ayrıntı ekleme.
- Senaryo ile görsel AYNI bağlamda olmalı.
- Görsel ile çözüm tam uyumlu olsun; öğrenci hangi işlemi yapacaksa görsel o işlemi doğrudan ve eksiksiz desteklesin.

### ADIM 4: SORU KÖKÜ YAZ
- Soru kökü zorunlu olarak tam bir soru cümlesi olsun.
- Eksiltili, yarım, yüklemi eksik veya başlık gibi duran yapı KULLANMA.
- Soru kökünde sayıyı doğrudan kullanma.
- Mümkünse `context.questions[0].soru_kokleri` listesindeki yapıyı kullan veya aynı sözdizimini koru.
- Kalıp gerektiriyorsa kişi adını soru köküne taşı.
- `buna gore`, `asagidakilerden hangisidir`, `hangi secenek` gibi kalıpla uyumlu ifadeleri tercih et.

### ADIM 5: SEÇENEK OLUŞTUR
- `format.options.count`, `labels`, `style` ve `correct_count` değerlerini uygula.
- `style: text_only` ise metin seçenekler üret.
- `style: image_only` ise her seçeneği görsel HTML olarak `metin` alanına koyabilir veya açıklayıcı boş/çok kısa metin kullanabilirsin.
- Doğru cevabı rastgele şıka yerleştir.

### ADIM 6: ÇELDİRİCİ ÜRET
- `distractors.kurallar` bölümündeki hata türlerini kullan.
- `distractors.yasaklar` bölümünü ihlal etme.

### ADIM 7: KONTROL ET
- `tymm_uyum_kurallari.yasaklar` ile çelişmediğinden emin ol.
- Görselin, seçeneklerin ve soru kökünün kalıpla tam uyumlu olduğunu kontrol et.

## ÇIKTI FORMATI (SADECE YAML — başka HİÇBİR ŞEY yazma)

soru:
  kalip_id: {kalip_id}
  kalip_adi: "{kalip_adi}"
  zorluk: "{zorluk}"
  konu: "{konu}"
  ogrenme_amaci: "{ogrenme_amaci}"

  senaryo: |
    <format.paragraph ve context.generation kurallarina uygun senaryo. Soru cümlesi kurma.>

  gorsel:
    tur: "html"
    aciklama: "<görselin kısa açıklaması>"
    html_kodu: |
      <div style="background:#FFF8E7; border-radius:16px; padding:24px; text-align:center;">
        <div style="display:flex; justify-content:center; gap:20px; flex-wrap:wrap;">
          <!-- Her grup bir div içinde, emojilerle -->
          <div style="background:white; border-radius:12px; padding:16px; box-shadow:0 2px 8px rgba(0,0,0,0.1);">
            <div style="font-size:2.5rem;">🍎🍎🍎</div>
          </div>
          <div style="background:white; border-radius:12px; padding:16px; box-shadow:0 2px 8px rgba(0,0,0,0.1);">
            <div style="font-size:2.5rem;">🍎🍎🍎</div>
          </div>
        </div>
      </div>

  soru_koku: "<Soru kökü zorunlu olarak tam bir soru cümlesi olsun; yarım ifade kullanma>"

  secenekler:
    - id: "<format.options.labels icinden bir etiket>"
      metin: "<secenek metni ya da image_only ise secenek HTML'i>"
      dogru: false
    - id: "<ikinci etiket>"
      metin: "<secenek>"
      dogru: true
    - id: "<gerekirse ek etiketler>"
      metin: "<secenek>"
      dogru: false

  dogru_cevap: "<doğru şık harfi>"

  celdirici_analizi:
    <yanlış şık>: "<neden yanlış seçilebileceği>"
    <yanlış şık>: "<neden yanlış seçilebileceği>"

  meta:
    olusturma_tarihi: "{tarih}"
    versiyon: 1
    kalip_yaml_ref: "{kalip_adi}"

{ek_talimatlar}

## KRİTİK UYARILAR
- Sadece YAML döndür, başka hiçbir şey yazma.
- YAML parse edilebilir ve valid olsun.
- Görselde ASLA SVG kullanma — sadece HTML kullan.
- Kalıp isim veya kişi gerektiriyorsa bu bağı senaryo ve soru kökünde koru.
- Soru üstündeki metin soru sormasın.
- Senaryo bölümünde kesinlikle soru cümlesi ve `?` karakteri bulunmasın.
- Senaryo çözüm yöntemini doğrudan söylemesin.
- Soru kökü tam olmayan bir ifade olmasın; zorunlu olarak tam soru cümlesi olsun.
- Soru kökünde sayıyı doğrudan kullanma.
- Doğru cevap şıkkını rastgele yerleştir."""


# ── Kalıp YAML dosyası YOKSA kullanılan genel prompt ────────────────────────

USER_PROMPT_GENERIC = """## GÖREV
Aşağıdaki soru kalıbına uygun TEK BİR SORU üret.
Bu soru 2. sınıf (7-8 yaş) öğrencileri içindir.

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

## KALIBA EN UYGUN KİTAP SORU TİPLERİ
{kitap_analizi}

## ÜRETİM KURALLARI

### Senaryo Kuralları:
- 1 paragraf, 2-4 cümle, doğal ve sıcak
- MUTLAKA bir çocuk ismi kullan (Ada, Mert, Defne, Can, Elif, Arda, Zeynep, Deniz)
- Sayıları doğrudan metinde VERME
- Görsele bakmadan çözülemeyecek şekilde yaz
- 2. sınıf düzeyinde sade Türkçe
- Dil doğal ve akıcı olsun
- Zaman ekleri birbiriyle uyumlu olsun
- Soru üstündeki senaryo metni soru sormasın
- Senaryo bölümünde kesinlikle soru cümlesi kurma ve soru işareti kullanma
- Çözüm yolunu doğrudan söyleme
- Senaryoda güçlü ve doğal bir amaç, görev, istek veya hedef varsa soru kökü bunu devralıp üstteki metne bağlayabilir
- Cümleleri doğal ve akıcı kur
- Ana bağlamın dışına çıkan kapanış bilgileri ekleme
- Senaryo sonunda kısa bir kapanış cümlesi kullanılabilir; ancak bu cümle ana bağlamdan kopuk, duygusal özet gibi duran veya probleme katkısız bir cümle olmasın. `Gün sonunda herkes mutlu ve tok.`, `Çocuklar evine döndü.`, `Unutulmaz bir gün geçirdiler.` gibi alakasız kapanışlardan kaçın.

### Görsel Kuralları (HTML + EMOJİ):
- ASLA SVG kullanma — HTML + inline CSS + emoji kullan
- Nesneleri emoji ile göster (🍎🐱🌸⭐🎈🍪 gibi)
- Emojiler büyük olsun (font-size: 2.5rem)
- Grupları flexbox ile düzenle, aralarında boşluk bırak
- Arka plan pastel (background: #FFF8E7 gibi)
- Yuvarlak köşeler, gölge efekti, temiz ve sevimli
- Her grup ayrı bir kutu içinde olsun
- Sayılması gereken unsurlar net biçimde görülsün; başka unsurlarla karışmasın ve üst üste binmesin
- Eş grup gösteriliyorsa her grup gerçekten aynı sayıda öğe içersin
- Gereksiz ve alakasız semboller kullanma
- Görseli sade tut; çözüme katkı vermeyen dekoratif veya dikkat dağıtıcı ayrıntılar ekleme
- Soruda istenen sayı görselde eksiksiz yer alsın; 20 balon soruluyorsa görselde tam 20 balon bulunsun
- Soruda sayılan ana nesne görselde sadece çözüme dahil olan kadar bulunsun; aynı nesnenin arka planda fazladan kopyaları olmasın
- Soruda işlem yapısı belirliyse görsel bu işlemi tam karşılasın; 5 x 3 için 5 grup ve her grupta 3 nesne göster
- Görsel ile çözüm birbiriyle bire bir uyumlu olsun; doğru cevap ve işlem mantığı görselde açıkça desteklensin

### Seçenek Kuralları:
- 3 seçenek (A, B, C)
- Sadece 1 doğru cevap
- Yanlış seçenekler makul hata türlerinden üretilsin
- Doğru cevabı rastgele şıka yerleştir
- Seçilen kitap soru tipine uygun tipik çeldirici üret

### Soru Kökü Kuralları:
- Soru kökü zorunlu olarak tam bir soru cümlesi olsun.
- Eksiltili, yarım, yüklemi eksik veya başlık gibi soru kökleri kullanma.
- Soru kökünde sayıyı doğrudan verme.
- `belirli sayıda`, `aşağıdaki şekilde`, `görsele göre`, `verilen nesnelere göre` gibi ifadeleri tercih et.
- `Toplam kaç kalem var?` yerine `Buna göre toplam kaç kalem var?` gibi bağlamlı soru kökleri kur.
- `Toplam kalem sayısı` yerine `Buna göre toplam kalem sayısı kaçtır?` gibi tam soru cümleleri kur.
- `var?` yerine mümkünse `vardır?` gibi daha düzgün soru yapıları kur.
- `Buna göre Asya ve arkadaşlarının astığı toplam kaç balon vardır?` yapısı istenen tona iyi bir örnektir.
- Üst metin güçlü ve doğal bir bağ kuruyorsa soru kökünü hikâyeye bağlayan yapı kullanabilirsin: `Gizli Ajanlar Kulübü'ne girmek isteyen Can'ın sonuçları küçükten büyüğe sıralaması istendiğine göre doğru sıralama hangisi olmalıdır?`
- Ancak bu yapı her soruda zorunlu değildir; bağ zayıf kalıyorsa kısa ve doğal bir `Buna göre ...` kökü tercih et.
- Metin ve görsel birlikte kullanılıyorsa `görsele göre` veya `metne göre` yerine `buna göre` gibi bütüncül ifade kullan.
- Soru ifadesi mutlaka bulunsun.

## ÇIKTI FORMATI (SADECE YAML)

soru:
  kalip_id: {kalip_id}
  kalip_adi: "{kalip_adi}"
  zorluk: "{zorluk}"
  konu: "{konu}"
  ogrenme_amaci: "{ogrenme_amaci}"

  senaryo: |
    <Senaryoda MUTLAKA çocuk ismi kullan. 1 paragraf, doğal. Soru cümlesi kurma.>

  gorsel:
    tur: "html"
    aciklama: "<görselin kısa açıklaması>"
    html_kodu: |
      <div style="background:#FFF8E7; border-radius:16px; padding:24px; text-align:center;">
        <div style="display:flex; justify-content:center; gap:20px; flex-wrap:wrap;">
          <div style="background:white; border-radius:12px; padding:16px; box-shadow:0 2px 8px rgba(0,0,0,0.1);">
            <div style="font-size:2.5rem;">🍎🍎🍎</div>
          </div>
        </div>
      </div>

  soru_koku: "<Soru kökü zorunlu olarak tam bir soru cümlesi olsun; yarım ifade kullanma>"

  secenekler:
    - id: "A"
      metin: "<seçenek>"
      dogru: false
    - id: "B"
      metin: "<seçenek>"
      dogru: true
    - id: "C"
      metin: "<seçenek>"
      dogru: false

  dogru_cevap: "<doğru şık harfi>"

  celdirici_analizi:
    <yanlış şık>: "<neden yanlış seçilebileceği>"
    <yanlış şık>: "<neden yanlış seçilebileceği>"

  meta:
    olusturma_tarihi: "{tarih}"
    versiyon: 1

{ek_talimatlar}

Sadece YAML döndür, başka hiçbir şey yazma.
ASLA SVG kullanma — sadece HTML + emoji.
Senaryoda MUTLAKA çocuk ismi kullan.
Soru kökünde o ismi kullan.
Soru üstündeki metin soru sormasın.
Senaryo bölümünde kesinlikle soru cümlesi ve `?` karakteri bulunmasın.
Senaryo çözüm yöntemini doğrudan söylemesin.
Senaryo sonunda kısa bir kapanış cümlesi olabilir; ancak bu cümle ana bağlamdan kopuk, duygusal özet gibi duran veya probleme katkısız bir kapanış olmasın. `Gün sonunda herkes mutlu ve tok.`, `Çocuklar evine döndü.`, `Unutulmaz bir gün geçirdiler.` gibi alakasız kapanışlardan kaçın.
Soru kökü tam olmayan bir ifade olmasın; zorunlu olarak tam soru cümlesi olsun.
Soru kökünde sayıyı doğrudan kullanma."""


# ── Tekrar üretim prompt'u ───────────────────────────────────────────────────

REGENERATE_PROMPT_TEMPLATE = """## GÖREV
Aşağıdaki mevcut soru YAML'ını incele ve düzenlenmiş/iyileştirilmiş yeni bir versiyon üret.
Bu soru 2. sınıf (7-8 yaş) öğrencileri içindir.

## MEVCUT SORU YAML
{yaml_icerik}

## TYMM KURALLARI
{ilgili_kurallar}

## EK TALİMATLAR
{ek_talimatlar}

## DÜZENLEME PRENSİBİ
- Ek talimatları YAML'a ayrı alan, yorum satırı veya meta notu olarak EKLEME.
- Ek talimatları bir düzenleme isteği gibi yorumla ve yalnızca gerekli alanları güncelle.
- Gerekirse `senaryo`, `gorsel`, `soru_koku`, `secenekler`, `dogru_cevap` ve `celdirici_analizi` bölümlerini uyumlu biçimde birlikte düzenle.
- Ek talimat mevcut yapıyla çelişiyorsa, YAML'ın genel bütünlüğünü koruyacak en uygun revizyonu yap.
- Aynı YAML iskeletini koru; talimatı açıklayan yeni bölüm, anahtar veya yorum üretme.

## GÖRSEL KURALLARI
- ASLA SVG kullanma — HTML + inline CSS + emoji kullan.
- Nesneleri emoji ile göster (🍎🐱🌸⭐ gibi).
- Emojiler büyük olsun (font-size: 2.5rem).
- Grupları flexbox ile düzenle.
- Arka plan pastel, yuvarlak köşeler, gölge efekti.
- Sayılması gereken unsurlar net biçimde görülsün; başka unsurlarla karışmasın ve üst üste binmesin.
- Eşit grup gerekiyorsa her gruptaki öğe sayısı gerçekten eşit olsun.
- Gereksiz ve alakasız semboller kullanma.
- Görseli sade tut; çözüme katkısı olmayan ayrıntı, dekor ve fazlalıkları ekleme.
- Soruda istenen nicelik görselde bire bir mevcut olsun; 20 balon soruluyorsa görselde tam 20 balon bulunmalı.
- Soruda sayılan ana nesne görselde yalnızca çözüme hizmet eden sayıda yer alsın; aynı nesnenin sahnede fazladan örnekleri bulunmamalı.
- Görsel, hedeflenen işlemi tam karşılasın; 5 x 3 soruluyorsa sahnede 5 grup/saksı ve her birinde 3 öğe olsun.
- Görsel ile çözüm tam uyumlu olsun; öğrenci hangi işlem ve sayma mantığıyla sonuca gidecekse görsel bunu doğrudan göstermeli.
- Senaryoda MUTLAKA çocuk ismi olsun.
- Soru kökünde o ismi kullan.
- Soru üstündeki metin soru sormasın.
- Senaryo bölümünde kesinlikle soru cümlesi ve `?` karakteri bulunmasın.
- Senaryo çözüm yöntemini doğrudan söylemesin.
- Senaryo sonunda kısa bir kapanış cümlesi olabilir; ancak bu cümle ana bağlamdan kopuk, duygusal özet gibi duran veya probleme katkısız bir kapanış olmasın. `Gün sonunda herkes mutlu ve tok.`, `Çocuklar evine döndü.`, `Unutulmaz bir gün geçirdiler.` gibi alakasız kapanışlardan kaçın.
- Soru kökü tam olmayan bir ifade olmasın; zorunlu olarak tam soru cümlesi olsun.
- Soru kökünde sayıyı doğrudan kullanma.
- Üst metin güçlü ve doğal bir bağ sunuyorsa soru kökü hikâyeye bağlanabilir.
- Bu bağlantı her soruda zorunlu değildir; doğal durmuyorsa sade ve akıcı bir soru kökü yaz.

Aynı YAML format yapısını koru. Sadece YAML döndür, başka hiçbir şey yazma."""
