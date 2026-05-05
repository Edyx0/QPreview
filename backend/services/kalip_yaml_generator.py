import json
import re
import logging
from pathlib import Path

from backend.config import (
    ADAPTED_TEMPLATES_DIR,
    client,
    EXTRA_TEMPLATES_DIR,
    OPENAI_MODEL,
    REFERENCE_TEMPLATE_DIR,
    REFERENCE_TEMPLATE_MASTER_FILE,
)
from backend.session_state import state
from backend.services.kalip_yaml_service import normalize_kalip_yaml_content

logger = logging.getLogger(__name__)

def _slugify(text: str) -> str:
    tr_map = str.maketrans("şğüöçıİŞĞÜÖÇ", "sguociISGUOC")
    text = text.translate(tr_map).lower()
    text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")
    return text


def _load_sablon_yaml() -> str | None:
    if REFERENCE_TEMPLATE_MASTER_FILE.exists():
        return REFERENCE_TEMPLATE_MASTER_FILE.read_text(encoding="utf-8")

    if REFERENCE_TEMPLATE_DIR.exists():
        yaml_files = sorted(REFERENCE_TEMPLATE_DIR.rglob("*.yaml")) + sorted(REFERENCE_TEMPLATE_DIR.rglob("*.yml"))
        if yaml_files:
            return yaml_files[0].read_text(encoding="utf-8")

    if ADAPTED_TEMPLATES_DIR.exists():
        yaml_files = sorted(ADAPTED_TEMPLATES_DIR.rglob("*.yaml")) + sorted(ADAPTED_TEMPLATES_DIR.rglob("*.yml"))
        if yaml_files:
            return yaml_files[0].read_text(encoding="utf-8")

    return None


def _build_pdf_ozetleri_str() -> str:
    if not state.get("pdf_ozetleri"):
        return "(PDF özeti yok — genel MEB 2. sınıf matematik bağlamı kullan)"
    ozetler = []
    for o in state["pdf_ozetleri"][:15]:
        ozet_text = o.get("ozet", "")
        if len(ozet_text) > 500:
            ozet_text = ozet_text[:500] + "…"
        ozetler.append({
            "dosya": o.get("dosya", ""),
            "sayfa_no": o.get("sayfa_no", 0),
            "konu_basligi": o.get("konu_basligi", ""),
            "ozet": ozet_text,
        })
    return json.dumps(ozetler, ensure_ascii=False, indent=2)


SYSTEM_PROMPT = """Sen bir eğitim ölçme-değerlendirme uzmanısın. MEB 2. sınıf matematik müfredatına
uygun soru kalıbı YAML dosyaları üretiyorsun.

Sana bir ÖRNEK YAML ŞABLONU ve bir KALIP TANIMI verilecek.

SENİN GÖREVİN:
1. Referans YAML'ın ANA YAPISINI koru: `meta`, `context`, `format`, `dogru_cevap`,
   `distractors`, `gorsel`, `tymm_uyum_kurallari`, `izinli_icerikler`.
2. Ancak şablondaki içerikleri kopyalama; verilen kalıp tanımına göre SIFIRDAN yaz.
3. Referans YAML'daki ifade tarzını, alan isimlerini ve genel düzeni koru.
4. Şablondaki eski örneğe ait konu, nesne, bağlam veya soru tipi kalıntısı bırakma.

ÖNEMLİ: Çıktı doğrudan referans klasördeki YAML'lara benzemeli.

Sadece geçerli YAML döndür. Açıklama, giriş veya çıkış cümlesi ekleme."""


def _build_user_prompt(
    kod: str,
    zorluk: str,
    ad: str,
    aciklama: str,
    ozetler_str: str,
    sablon_str: str,
) -> str:
    return f"""## KALIP TANIMI (üretilecek yeni kalıp)
Kod: {kod}
Zorluk: {zorluk}
Ad: {ad}
Açıklama: {aciklama}

## KİTAP PDF ÖZETLERİ (müfredat bağlamı)
{ozetler_str}

## ÖRNEK YAML ŞABLONU (sadece YAPI referansı — içeriği KOPYALAMA)
Aşağıdaki YAML bir ÖRNEK kalıp dosyasıdır. Bu dosyanın:
- Bölüm başlıklarını (`meta`, `context`, `format`, `dogru_cevap`, `distractors`, `gorsel`, `tymm_uyum_kurallari`, `izinli_icerikler`) AYNEN kullan
- Ancak içindeki DEĞERLERİ tamamen yenile
- Yerine yukarıdaki kalıp tanımına uygun YENİ değerler yaz

```yaml
{sablon_str}
```

## TALİMATLAR
1. `meta` bölümünü yeni kalıba göre doldur: `id`, `ad`, `sinif_seviyesi`, `aciklama`, `kaynak`, `frequency`, `difficulty`.
2. `context` bölümünde üretim yapısını, soru tipini, soru kökü örneklerini ve becerileri tanımla.
3. `format` bölümünde paragraf ve seçenek kurallarını net ver.
4. `dogru_cevap`, `distractors` ve `gorsel` bölümleri kalıba özel, uygulanabilir ve somut olsun.
5. `tymm_uyum_kurallari` bölümünde öğrenme çıktısı, tema sınırı, izinli içerik ve yasakları açık yaz.
6. `izinli_icerikler` bölümünde kavramlar, beceriler ve soru işlemlerini snake_case / kısa liste biçiminde ver.
7. Referans dosyadaki yorum satırı başlığını (`# Baslik - 2. Sinif`) aynı üslupla koru.
8. Çıktıda legacy alanlar kullanma: `soru_kalibi`, `kalip_tanimi`, `anlam_netligi_kurallari`, `visual_layout`,
   `generation_logic`, `validation_checklist`, `tymm_ortak_kurallar`, `tymm_kalip_ozel_uygulama` yazma.

Sadece YAML döndür."""


async def generate_kalip_yaml(
    kod: str,
    zorluk: str,
    ad: str,
    aciklama: str,
) -> str:
    sablon_str = _load_sablon_yaml()
    if not sablon_str:
        raise ValueError("Referans YAML şablonu bulunamadı.")

    ozetler_str = _build_pdf_ozetleri_str()
    prompt = _build_user_prompt(
        kod=kod, zorluk=zorluk, ad=ad, aciklama=aciklama,
        ozetler_str=ozetler_str, sablon_str=sablon_str,
    )

    for attempt in range(3):
        try:
            response = await client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
            )
            yaml_content = response.choices[0].message.content.strip()

            # Markdown ``` temizliği
            if yaml_content.startswith("```"):
                lines = yaml_content.split("\n")
                if len(lines) > 1 and lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].strip() == "```":
                    lines = lines[:-1]
                yaml_content = "\n".join(lines)

            return normalize_kalip_yaml_content(yaml_content, source_name=f"{_slugify(ad)}.yaml")

        except Exception as e:
            logger.warning(f"Kalıp YAML üretim denemesi {attempt + 1}/3 başarısız: {e}")
            if attempt == 2:
                raise


async def generate_and_save_kalip_yaml(
    kod: str,
    zorluk: str,
    ad: str,
    aciklama: str,
) -> Path:
    yaml_content = await generate_kalip_yaml(kod, zorluk, ad, aciklama)
    filename = f"{_slugify(ad)}.yaml"
    filepath = EXTRA_TEMPLATES_DIR / filename
    filepath.write_text(yaml_content, encoding="utf-8")
    logger.info(f"Kalıp YAML kaydedildi: {filepath}")
    return filepath
