import json
import yaml
import logging
import re
from datetime import date

from backend.config import client, OPENAI_MODEL, OUTPUT_FILE
from backend.prompts.soru_uretim_prompt import (
    SYSTEM_PROMPT,
    USER_PROMPT_WITH_KALIP_YAML,
    USER_PROMPT_GENERIC,
    REGENERATE_PROMPT_TEMPLATE,
)
from backend.services.kalip_yaml_service import (
    extract_kalip_yaml_meta as extract_reference_kalip_yaml_meta,
    find_kalip_yaml_str,
    normalize_kalip_yaml_content,
)
from backend.services.kitap_analiz_service import (
    get_or_create_book_question_type_analysis,
    select_best_question_types_for_kalip,
    summarize_selected_question_types,
)

logger = logging.getLogger(__name__)


def _extract_kalip_yaml_meta(kalip_yaml_str: str | None) -> dict:
    if not kalip_yaml_str:
        return {}
    return extract_reference_kalip_yaml_meta(kalip_yaml_str)


def _senaryo_soru_cumlesi_iceriyor_mu(yaml_icerik: str) -> bool:
    """Senaryo alanında soru cümlesi oluşursa yeniden üretim tetiklemek için basit koruma."""
    try:
        parsed = yaml.safe_load(yaml_icerik) or {}
    except Exception:
        return False

    soru = parsed.get("soru", parsed) if isinstance(parsed, dict) else {}
    if not isinstance(soru, dict):
        return False

    senaryo = str(soru.get("senaryo", "") or "")
    if not senaryo:
        return False

    if "?" in senaryo:
        return True

    satirlar = [satir.strip() for satir in senaryo.splitlines() if satir.strip()]
    soru_baslangiclari = (
        "kaç ",
        "hangi ",
        "neden ",
        "nasıl ",
        "mı ",
        "mi ",
        "mu ",
        "mü ",
    )
    return any(re.match(r"^(acaba\s+)?(" + "|".join(soru_baslangiclari) + ")", satir.lower()) for satir in satirlar)


def build_frontend_yaml_view(yaml_icerik: str) -> str:
    """
    Frontend'de gösterilecek YAML görünümünü referans `meta/context/...` şemasında üret.
    - Birleşik içerikte yalnızca kalıp bölümünü alır
    - Referans klasördeki dosya biçimine benzer başlık yorumunu korur
    - Legacy şemaları görünüm katmanında dönüştürür
    """
    kaynak = yaml_icerik or ""
    if "# ÜRETİLEN SORU" in kaynak:
        kaynak = kaynak.split("# ÜRETİLEN SORU", 1)[0].rstrip()

    try:
        return normalize_kalip_yaml_content(kaynak)
    except Exception:
        return kaynak


def _enrich_question_yaml_with_book_analysis(
    yaml_icerik: str,
    kalip: dict,
    secilen_tipler: list[dict],
) -> str:
    try:
        parsed = yaml.safe_load(yaml_icerik)
    except yaml.YAMLError:
        return yaml_icerik

    if not isinstance(parsed, dict):
        return yaml_icerik

    soru = parsed.get("soru")
    if not isinstance(soru, dict):
        return yaml_icerik

    soru["kitap_analizi"] = {
        "kalip_baglantisi": {
            "kalip_id": kalip.get("id"),
            "kalip_adi": kalip.get("ad"),
            "ogrenme_amaci": kalip.get("ogrenme_amaci", ""),
            "konu": kalip.get("konu", ""),
        },
        "secilen_soru_tipleri": secilen_tipler,
        "yorum": "Bu alan kitap analizi servisinden otomatik dolduruldu. Uretim sirasinda kaliba en yakin soru tipleri prompta dahil edildi.",
    }

    return yaml.safe_dump(parsed, allow_unicode=True, sort_keys=False)


async def generate_soru(
    kalip: dict,
    ozetler: list[dict],
    kurallar: dict,
    ek_talimatlar: str = "",
) -> dict:
    # İlgili özetleri filtrele (aynı konu/öğrenme amacı)
    ilgili = [
        o for o in ozetler
        if kalip.get("ogrenme_amaci", "") in str(o.get("ogrenme_amaclari", []))
        or kalip.get("konu", "").lower() in str(o.get("ozet", "")).lower()
    ]
    if not ilgili:
        ilgili = ozetler[:10]

    # Kalıp YAML dosyası var mı kontrol et
    kalip_yaml_str = find_kalip_yaml_str(kalip.get("ad", ""))
    kalip_yaml_meta = _extract_kalip_yaml_meta(kalip_yaml_str)
    kitap_analizi = get_or_create_book_question_type_analysis(ozetler)
    secilen_tipler = select_best_question_types_for_kalip(
        kalip=kalip,
        analiz=kitap_analizi,
        kalip_yaml_meta=kalip_yaml_meta,
    )
    secilen_tipler_ozeti = summarize_selected_question_types(secilen_tipler)

    if kalip_yaml_str:
        # Detaylı kalıp YAML dosyası bulundu — zengin prompt kullan
        logger.info(f"Kalıp YAML dosyası bulundu: {kalip['ad']}")
        prompt = USER_PROMPT_WITH_KALIP_YAML.format(
            kalip_yaml=kalip_yaml_str,
            ilgili_ozetler=json.dumps(ilgili[:5], ensure_ascii=False, indent=2),
            kalip_id=kalip["id"],
            kalip_adi=kalip["ad"],
            zorluk=kalip["zorluk"],
            ogrenme_amaci=kalip.get("ogrenme_amaci", ""),
            konu=kalip.get("konu", ""),
            tarih=date.today().isoformat(),
            kitap_analizi=secilen_tipler_ozeti,
            ek_talimatlar=f"## EK TALİMATLAR\n{ek_talimatlar}" if ek_talimatlar else "",
        )
    else:
        # Kalıp YAML dosyası yok — genel prompt kullan
        logger.info(f"Kalıp YAML dosyası bulunamadı, genel prompt kullanılıyor: {kalip['ad']}")
        prompt = USER_PROMPT_GENERIC.format(
            kalip_adi=kalip["ad"],
            zorluk=kalip["zorluk"],
            kalip_aciklamasi=kalip.get("aciklama", ""),
            ogrenme_amaci=kalip.get("ogrenme_amaci", ""),
            konu=kalip.get("konu", ""),
            ilgili_ozetler=json.dumps(ilgili[:5], ensure_ascii=False, indent=2),
            ilgili_kurallar=json.dumps(kurallar, ensure_ascii=False, indent=2),
            kalip_id=kalip["id"],
            tarih=date.today().isoformat(),
            kitap_analizi=secilen_tipler_ozeti,
            ek_talimatlar=f"## EK TALİMATLAR\n{ek_talimatlar}" if ek_talimatlar else "",
        )

    for attempt in range(3):
        try:
            response = await client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.8,
            )
            yaml_icerik = response.choices[0].message.content.strip()
            # Bazen GPT ```yaml ... ``` ile sarar, temizle
            if yaml_icerik.startswith("```"):
                lines = yaml_icerik.split("\n")
                yaml_icerik = "\n".join(lines[1:-1]) if lines[-1].strip() == "```" else "\n".join(lines[1:])
            if _senaryo_soru_cumlesi_iceriyor_mu(yaml_icerik):
                raise ValueError("Senaryo alanında soru cümlesi bulundu")
            yaml_icerik = _enrich_question_yaml_with_book_analysis(
                yaml_icerik=yaml_icerik,
                kalip=kalip,
                secilen_tipler=secilen_tipler,
            )

            # Kalıp YAML varsa soru YAML'ını kalıp YAML'ının sonuna ekle
            if kalip_yaml_str:
                birlesik = (
                    kalip_yaml_str.rstrip()
                    + "\n\n# ═══════════════════════════════════════════════════════════════\n# ÜRETİLEN SORU\n# ═══════════════════════════════════════════════════════════════\n"
                    + yaml_icerik
                )
            else:
                birlesik = yaml_icerik

            result = yaml_to_html(yaml_icerik)
            result["yaml_icerik"] = birlesik
            result["soru_yaml"] = yaml_icerik  # saf soru YAML'ı (önizleme için)
            result["gorunen_yaml_icerik"] = build_frontend_yaml_view(birlesik)
            return result
        except Exception as e:
            logger.warning(f"Soru üretim denemesi {attempt + 1}/3 başarısız: {e}")
            if attempt == 2:
                raise


async def regenerate_soru(
    yaml_icerik: str,
    ek_talimatlar: str,
    kurallar: dict,
    kalip_ad: str = "",
) -> dict:
    # Birleşik YAML'dan sadece soru kısmını çıkar (ÜRETİLEN SORU ayracından sonrası)
    soru_yaml = yaml_icerik
    kalip_yaml_str = None
    if "# ÜRETİLEN SORU" in yaml_icerik:
        parts = yaml_icerik.split("# ÜRETİLEN SORU")
        kalip_yaml_str = parts[0].rstrip().rstrip("#").rstrip("═").rstrip().rstrip("#").rstrip()
        soru_yaml = parts[1].lstrip("#").lstrip("═").lstrip().lstrip("\n")
        # Eski ek talimat yorumlarını soru YAML'ından temizle
        soru_lines = soru_yaml.split("\n")
        soru_lines = [line for line in soru_lines if not line.startswith("# EK TALİMAT:")]
        soru_yaml = "\n".join(soru_lines).lstrip("\n")
    elif kalip_ad:
        kalip_yaml_str = find_kalip_yaml_str(kalip_ad)

    prompt = REGENERATE_PROMPT_TEMPLATE.format(
        yaml_icerik=soru_yaml,
        ilgili_kurallar=json.dumps(kurallar, ensure_ascii=False, indent=2),
        ek_talimatlar=ek_talimatlar if ek_talimatlar else "Soruyu iyileştir ve farklı bir versiyon üret.",
    )

    for attempt in range(3):
        try:
            response = await client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.8,
            )
            new_yaml = response.choices[0].message.content.strip()
            if new_yaml.startswith("```"):
                lines = new_yaml.split("\n")
                new_yaml = "\n".join(lines[1:-1]) if lines[-1].strip() == "```" else "\n".join(lines[1:])
            if _senaryo_soru_cumlesi_iceriyor_mu(new_yaml):
                raise ValueError("Senaryo alanında soru cümlesi bulundu")

            # Kalıp YAML varsa birleştir
            if kalip_yaml_str:
                birlesik = (
                    kalip_yaml_str.rstrip()
                    + "\n\n# ═══════════════════════════════════════════════════════════════\n# ÜRETİLEN SORU\n# ═══════════════════════════════════════════════════════════════\n"
                    + new_yaml
                )
            else:
                birlesik = new_yaml

            result = yaml_to_html(new_yaml)
            result["yaml_icerik"] = birlesik
            result["gorunen_yaml_icerik"] = build_frontend_yaml_view(birlesik)
            return result
        except Exception as e:
            logger.warning(f"Tekrar üretim denemesi {attempt + 1}/3 başarısız: {e}")
            if attempt == 2:
                raise


def yaml_to_html(yaml_icerik: str) -> dict:
    try:
        parsed = yaml.safe_load(yaml_icerik)
    except yaml.YAMLError as e:
        return {
            "html_onizleme": f'<div class="error">YAML parse hatası: {str(e)[:200]}</div>',
            "svg_gorsel": "",
        }

    if not parsed:
        return {"html_onizleme": '<div class="error">Boş YAML</div>', "svg_gorsel": ""}

    soru = parsed.get("soru", parsed) if isinstance(parsed, dict) else parsed

    zorluk = soru.get("zorluk", "")
    kalip_adi = soru.get("kalip_adi", "")
    senaryo = soru.get("senaryo", "")
    gorsel = soru.get("gorsel", {})

    # Görsel key uyumluluğu: html_kodu, svg_kodu, icerik gibi varyantları destekle
    gorsel_kodu = ""
    if isinstance(gorsel, dict):
        gorsel_kodu = gorsel.get("html_kodu", "") or gorsel.get("svg_kodu", "") or gorsel.get("icerik", "") or gorsel.get("html", "") or gorsel.get("svg", "")
    elif isinstance(gorsel, str):
        gorsel_kodu = gorsel

    soru_koku = soru.get("soru_koku", "")
    secenekler = soru.get("secenekler", [])
    celdirici = soru.get("celdirici_analizi", {})
    dogru_cevap = soru.get("dogru_cevap", "")
    kitap_analizi = soru.get("kitap_analizi", {})

    zorluk_class = {"kolay": "easy", "orta": "medium", "zor": "hard"}.get(zorluk, "")
    zorluk_label = zorluk.capitalize() if zorluk else ""

    secenekler_html = ""
    for s in secenekler:
        if isinstance(s, dict):
            dogru_class = " dogru" if s.get("dogru") else ""
            check = " ✓" if s.get("dogru") else ""
            secenekler_html += f'<div class="secenek{dogru_class}">{s.get("id", "")}{") "}{s.get("metin", "")}{check}</div>\n'

    celdirici_html = ""
    if isinstance(celdirici, dict):
        for key, val in celdirici.items():
            celdirici_html += f"<p><strong>{key}:</strong> {val}</p>\n"

    kitap_analizi_html = ""
    secilen_tipler = kitap_analizi.get("secilen_soru_tipleri", []) if isinstance(kitap_analizi, dict) else []
    if secilen_tipler:
        satirlar = []
        for tip in secilen_tipler:
            satirlar.append(
                f"<li><strong>{tip.get('tip_id', '')} - {tip.get('ad', '')}</strong>: "
                f"{tip.get('gerekce', '')}</li>"
            )
        kitap_analizi_html = (
            "<div class=\"kitap-analizi\"><h4>Kitap Analizinden Secilen Soru Tipleri</h4>"
            f"<ul>{''.join(satirlar)}</ul></div>"
        )

    # Doğru cevap gösterimi
    dogru_cevap_html = ""
    if dogru_cevap:
        dogru_cevap_html = f'<div class="dogru-cevap"><strong>Doğru Cevap:</strong> {dogru_cevap}</div>'

    html = f"""<div class="soru-container">
  <div class="soru-header">
    <span class="zorluk-badge {zorluk_class}">{zorluk_label}</span>
    <span class="kalip-adi">{kalip_adi}</span>
  </div>
  <div class="senaryo"><p>{senaryo}</p></div>
  <div class="gorsel">{gorsel_kodu}</div>
  <div class="soru-koku"><strong>{soru_koku}</strong></div>
  <div class="secenekler">{secenekler_html}</div>
  {dogru_cevap_html}
  <div class="celdirici-analizi"><h4>Çeldirici Analizi</h4>{celdirici_html}</div>
  {kitap_analizi_html}
</div>"""

    return {"html_onizleme": html, "svg_gorsel": gorsel_kodu}


def save_soru(yaml_icerik: str, kalip_adi: str = "", soru_no: int = 0):
    OUTPUT_FILE.parent.mkdir(exist_ok=True)

    # 1) Her soruyu ayrı YAML dosyası olarak kaydet (üzerine yazılabilir)
    import re
    slug = re.sub(r"[^a-z0-9]+", "_", kalip_adi.lower().translate(
        str.maketrans("şğüöçıİŞĞÜÖÇ", "sguociISGUOC")
    )).strip("_") if kalip_adi else "soru"
    
    filename = f"{slug}_soru_{soru_no}.yaml"
    filepath = OUTPUT_FILE.parent / filename
    filepath.write_text(yaml_icerik, encoding="utf-8")
    logger.info(f"Soru ayrı dosya olarak kaydedildi / güncellendi: {filepath}")

    # 2) Ana dosyayı (sorular.yaml) tüm tekil sorulardan baştan oluştur (tekrarları önler)
    # OUTPUT_FILE.parent içindeki tüm "*_soru_*.yaml" dosyalarını bul
    tum_icerikler = []
    tum_dosyalar = sorted(OUTPUT_FILE.parent.glob("*_soru_*.yaml"))
    for f in tum_dosyalar:
        tum_icerikler.append(f.read_text(encoding="utf-8").strip())
    
    if tum_icerikler:
        birlestirilmis_yazi = "\n\n---\n\n".join(tum_icerikler) + "\n"
        OUTPUT_FILE.write_text(birlestirilmis_yazi, encoding="utf-8")
        logger.info(f"Ana sorular listesi {len(tum_dosyalar)} soru ile güncellendi: {OUTPUT_FILE}")
