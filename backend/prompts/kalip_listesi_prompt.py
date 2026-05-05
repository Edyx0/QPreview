SYSTEM_PROMPT = """Sen bir eğitim ölçme-değerlendirme uzmanısın. MEB müfredatına uygun soru kalıpları
tasarlıyorsun. Verilen öğrenme amaçlarını ve kuralları dikkate alarak soru kalıbı
listesi oluşturman gerekiyor."""

USER_PROMPT_TEMPLATE = """## GÖREV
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
  {{
    "id": 1,
    "ad": "Kalıp Adı",
    "zorluk": "kolay",
    "aciklama": "50-100 kelimelik açıklama...",
    "ogrenme_amaci": "MAT_2_1_1",
    "konu": "Sayılar ve Nicelikler"
  }}
]

## KURALLAR
1. Öğrenme amaçlarını TAMAMEN kapsayacak şekilde kalıplar oluştur.
2. Aynı öğrenme amacı birden fazla kalıpta kullanılabilir ama her kalıp farklı olmalı.
3. Kalıp açıklamaları spesifik ve uygulanabilir olmalı, genel cümleler kullanma.
4. Zorluk seviyesi tanımlarına kesinlikle uy.
5. TYMM kurallarındaki yasaklara kesinlikle uy.
6. Sadece JSON döndür, başka hiçbir şey yazma."""
