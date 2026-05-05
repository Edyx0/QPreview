import logging
import re
from copy import deepcopy
from pathlib import Path

import yaml

from backend.config import (
    ADAPTED_TEMPLATES_DIR,
    EXTRA_TEMPLATES_DIR,
    REFERENCE_TEMPLATE_DIR,
    REFERENCE_TEMPLATE_MASTER_FILE,
)

logger = logging.getLogger(__name__)

REFERENCE_ROOT_KEYS = {
    "meta",
    "context",
    "format",
    "dogru_cevap",
    "distractors",
    "gorsel",
    "tymm_uyum_kurallari",
    "izinli_icerikler",
}


def _normalize(name: str) -> str:
    """Kalıp adını dosya adıyla eşleştirmek için normalize et (Türkçe -> ASCII)."""
    tr_map = str.maketrans("şğüöçıİŞĞÜÖÇ", "sguociISGUOC")
    name = (name or "").translate(tr_map).lower()
    name = re.sub(r"[^a-z0-9]+", "_", name).strip("_")
    return name


def _to_slug(value: str) -> str:
    return _normalize(value).replace("__", "_")


def _snake_case(value: str) -> str:
    return _normalize(value)


def _dedupe(items: list) -> list:
    seen = set()
    result = []
    for item in items:
        if item is None:
            continue
        text = str(item).strip()
        if not text:
            continue
        key = text.casefold()
        if key in seen:
            continue
        seen.add(key)
        result.append(text)
    return result


def _flatten_strings(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value.strip()] if value.strip() else []
    if isinstance(value, list):
        result = []
        for item in value:
            result.extend(_flatten_strings(item))
        return result
    if isinstance(value, dict):
        result = []
        for item in value.values():
            result.extend(_flatten_strings(item))
        return result
    return [str(value).strip()]


def _parse_range(text: str, default_min: int, default_max: int) -> tuple[int, int]:
    if not text:
        return default_min, default_max
    match = re.search(r"(\d+)\s*[-–]\s*(\d+)", str(text))
    if not match:
        return default_min, default_max
    first, second = int(match.group(1)), int(match.group(2))
    return (first, second) if first <= second else (second, first)


def _word_range_from_sentences(sentence_min: int, sentence_max: int) -> tuple[int, int]:
    return max(20, sentence_min * 6), max(40, sentence_max * 12)


def _difficulty_to_reference(value: str) -> str:
    if not value or not str(value).strip():
        return ""
    normalized = _normalize(value)
    mapping = {
        "kolay": "kolay",
        "orta": "orta",
        "zor": "zor",
        "easy": "kolay",
        "medium": "orta",
        "hard": "zor",
    }
    return mapping.get(normalized, value.lower() if value else "orta")


def _difficulty_to_frequency(value: str) -> str:
    if not value or not str(value).strip():
        return ""
    return {
        "kolay": "Low",
        "orta": "Medium",
        "zor": "High",
    }.get(_difficulty_to_reference(value), "Medium")


def _is_reference_schema(parsed: object) -> bool:
    return isinstance(parsed, dict) and {"meta", "context", "format"}.issubset(parsed.keys())


def _extract_question_roots(legacy: dict) -> list[str]:
    roots = []
    roots.extend(_flatten_strings(((legacy.get("context") or {}).get("questions") or [{}])[0].get("soru_kokleri") if legacy.get("context") else []))
    roots.extend(_flatten_strings((((legacy.get("format") or {}).get("soru_koku") or {}).get("ornek_sablonlar"))))
    roots.extend(
        [
            text
            for text in _flatten_strings(((legacy.get("soru_yazim_kurallari") or {}).get("kabul_edilen_soru_kokleri")))
            if "?" in text
        ]
    )
    return _dedupe(roots)


def _extract_human_skills(legacy: dict) -> list[str]:
    skills = []
    skills.extend(_flatten_strings(legacy.get("olculen_beceriler")))
    skills.extend(_flatten_strings((legacy.get("kalip_tanimi") or {}).get("ana_beceri")))
    skills.extend(_flatten_strings((((legacy.get("tymm_ortak_kurallar") or {}).get("izinli_icerik") or {}).get("beceriler"))))
    skills.extend(_flatten_strings((((legacy.get("tymm_uyum_kurallari") or {}).get("izinli_icerik") or {}).get("beceriler"))))
    return _dedupe(skills)


def _extract_machine_skills(legacy: dict) -> list[str]:
    machine = []
    machine.extend(
        _flatten_strings((((legacy.get("context") or {}).get("questions") or [{}])[0].get("beceri", {}).get("bilesenler") if legacy.get("context") else []))
    )
    machine.extend([_snake_case(item) for item in _extract_human_skills(legacy)])
    return _dedupe(machine)


def _extract_kavramlar(legacy: dict) -> list[str]:
    kavramlar = []
    degisken_havuzlari = legacy.get("degisken_havuzlari") or {}
    kavramlar.extend(_flatten_strings((((legacy.get("tymm_ortak_kurallar") or {}).get("izinli_icerik") or {}).get("kavramlar"))))
    kavramlar.extend(_flatten_strings((((legacy.get("tymm_uyum_kurallari") or {}).get("izinli_icerik") or {}).get("kavramlar"))))
    kavramlar.extend(_flatten_strings((legacy.get("izinli_icerikler") or {}).get("kavramlar")))
    for key in ("nesneler", "mekanlar", "kisiler"):
        kavramlar.extend(_flatten_strings(degisken_havuzlari.get(key)))
    return _dedupe(kavramlar)


def _extract_question_ops(legacy: dict) -> list[str]:
    ops = []
    ops.extend(_flatten_strings((legacy.get("izinli_icerikler") or {}).get("soru_islemleri")))
    ops.extend(_flatten_strings((((legacy.get("kalip_ozel_sinirlar") or {}).get("islem_siniri") or {}).get("izinli_islemler"))))
    for root in _extract_question_roots(legacy):
        ops.append(_snake_case(root))
    return _dedupe(ops)


def _build_reference_title(normalized: dict) -> str:
    meta = normalized.get("meta") or {}
    title = meta.get("ad", "").strip()
    sinif = meta.get("sinif_seviyesi")
    if not title:
        return ""
    if sinif:
        return f"# {title} - {sinif}. Sinif"
    return f"# {title}"


def _dump_reference_yaml(normalized: dict, add_title_comment: bool = True) -> str:
    body = yaml.safe_dump(
        normalized,
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
        width=1000,
    ).strip()
    if not add_title_comment:
        return body + "\n"
    title = _build_reference_title(normalized)
    return f"{title}\n\n{body}\n" if title else body + "\n"


def _legacy_to_reference_schema(parsed: dict, source_name: str = "") -> dict | None:
    legacy = deepcopy(parsed.get("soru_kalibi")) if isinstance(parsed.get("soru_kalibi"), dict) else deepcopy(parsed)
    if not isinstance(legacy, dict):
        return None

    meta_old = legacy.get("meta") or {}
    kalip_tanimi = legacy.get("kalip_tanimi") or {}
    anlam = legacy.get("anlam_netligi_kurallari") or {}
    format_old = legacy.get("format") or {}
    giris = format_old.get("giris_metni") or {}
    soru_koku_old = format_old.get("soru_koku") or {}
    secenekler_old = format_old.get("secenekler") or {}
    gorsel_old = legacy.get("gorsel") or {}
    visual_layout = legacy.get("visual_layout") or {}
    gorsel_tasarim = legacy.get("gorsel_tasarim_kurallari") or {}
    senaryo = legacy.get("senaryo_yazim_kurallari") or {}
    soru_yazim = legacy.get("soru_yazim_kurallari") or {}
    dogru_old = legacy.get("dogru_cevap_kurali") or {}
    distractor_old = legacy.get("celdirici_uretme_kurallari") or {}
    tymm_ortak = legacy.get("tymm_ortak_kurallar") or {}
    tymm_ozel = legacy.get("tymm_kalip_ozel_uygulama") or {}
    tymm_uyum = legacy.get("tymm_uyum_kurallari") or {}

    difficulty = _difficulty_to_reference(meta_old.get("zorluk", ""))
    soru_kokleri = _extract_question_roots(legacy)
    sentence_min, sentence_max = _parse_range(str(giris.get("uzunluk", "")), 4, 6)
    word_min, word_max = _word_range_from_sentences(sentence_min, sentence_max)
    kazanim_odagi = _dedupe(_flatten_strings(meta_old.get("kazanim_odagi")))
    human_skills = _extract_human_skills(legacy)
    machine_skills = _extract_machine_skills(legacy)
    kavramlar = _extract_kavramlar(legacy)
    soru_islemleri = _extract_question_ops(legacy)

    distractor_rules = _flatten_strings(distractor_old.get("temel_prensip"))
    for item in distractor_old.get("celdirici_tipleri") or []:
        if isinstance(item, dict):
            distractor_rules.extend(_flatten_strings(item.get("ad")))
            distractor_rules.extend(_flatten_strings(item.get("sablon")))
        else:
            distractor_rules.extend(_flatten_strings(item))

    image_rules = []
    image_rules.extend(_flatten_strings((format_old.get("gorsel") or {}).get("kurallar")))
    image_rules.extend(_flatten_strings(gorsel_tasarim.get("genel")))
    image_rules.extend(_flatten_strings(visual_layout.get("kurallar")))
    image_rules.extend(
        [
            f"Zorunlu bilesen: {item}"
            for item in _flatten_strings((format_old.get("gorsel") or {}).get("zorunlu_bilesenler"))
        ]
    )
    image_rules.extend(
        [
            f"Zorunlu bilesen: {item}"
            for item in _flatten_strings(visual_layout.get("zorunlu_bilesenler"))
        ]
    )

    tymm_meta = tymm_ortak.get("meta") or {}
    tymm_izinli = (tymm_ortak.get("izinli_icerik") or tymm_uyum.get("izinli_icerik") or {})
    theme_boundary = (
        tymm_uyum.get("tema_siniri")
        or tymm_meta.get("tema")
        or meta_old.get("tema")
        or (((legacy.get("kalip_ozel_sinirlar") or {}).get("islem_siniri") or {}).get("resmi_duzey"))
        or ""
    )
    learning_output = (
        tymm_uyum.get("ogrenme_ciktisi")
        or kalip_tanimi.get("ozet")
        or " ".join(_flatten_strings(tymm_ozel.get("ana_amac")))
        or " ".join(_flatten_strings((tymm_ortak.get("tema_ozu") or {}).get("ana_amac")))
    )

    dogru_cevap_tanimi_adaylari = []
    if dogru_old.get("ornekler"):
        first_ornek = (dogru_old.get("ornekler") or [{}])[0]
        if isinstance(first_ornek, dict):
            dogru_cevap_tanimi_adaylari.extend(_flatten_strings(first_ornek.get("aciklama")))
        else:
            dogru_cevap_tanimi_adaylari.extend(_flatten_strings(first_ornek))
    dogru_cevap_tanimi = (
        dogru_cevap_tanimi_adaylari[0]
        if dogru_cevap_tanimi_adaylari
        else kalip_tanimi.get("ozet", "")
    )

    normalized = {
        "meta": {
            "id": _to_slug(meta_old.get("id") or meta_old.get("ad") or source_name or "kalip"),
            "ad": meta_old.get("ad") or Path(source_name).stem or "Adsiz Kalip",
            "sinif_seviyesi": int(meta_old.get("sinif", 2) or 2),
            "aciklama": kalip_tanimi.get("ozet") or meta_old.get("aciklama") or "",
            "kaynak": Path(source_name).name if source_name else "",
            "frequency": _difficulty_to_frequency(difficulty),
            "difficulty": difficulty,
        },
        "context": {
            "type": _to_slug(meta_old.get("id") or meta_old.get("ad") or source_name or "kalip"),
            "question_count": 1,
            "generation": {
                "word_count_min": word_min,
                "word_count_max": word_max,
                "image_type": "tek_gorsel",
                "structure": _dedupe(
                    _flatten_strings(giris.get("kurallar"))
                    + _flatten_strings(senaryo.get("icerik"))
                    + _flatten_strings(senaryo.get("dil"))
                ),
                "kurallar": _dedupe(
                    _flatten_strings(anlam.get("genel_kural"))
                    + _flatten_strings(soru_yazim.get("kabul_edilen_yapilar"))
                    + _flatten_strings(legacy.get("kalite_kontrol_listesi"))
                ),
            },
            "questions": [
                {
                    "slot": 1,
                    "type": _to_slug(meta_old.get("id") or meta_old.get("ad") or source_name or "soru"),
                    "soru_kokleri": soru_kokleri,
                    "beceri": {
                        "katman": kazanim_odagi[0] if kazanim_odagi else "",
                        "bilesenler": machine_skills,
                        "surec_bileseni": _snake_case(
                            anlam.get("bu_kalipta_olculen_bilinmeyen")
                            or (human_skills[0] if human_skills else "uygulama")
                        ),
                    },
                }
            ],
        },
        "format": {
            "type": "llm_generated_html",
            "soru_koku": soru_kokleri[0] if soru_kokleri else "Buna gore dogru cevap hangisidir?",
            "paragraph": {
                "required": True,
                "word_count_min": word_min,
                "word_count_max": word_max,
                "sentence_count_min": sentence_min,
                "sentence_count_max": sentence_max,
            },
            "options": {
                "count": int(meta_old.get("secenek_sayisi", 3) or 3),
                "labels": [chr(ord("A") + idx) for idx in range(int(meta_old.get("secenek_sayisi", 3) or 3))],
                "style": "text_only",
                "word_count_min": 1,
                "word_count_max": 8,
                "correct_count": int(meta_old.get("dogru_cevap_sayisi", 1) or 1),
            },
        },
        "dogru_cevap": {
            "tanim": dogru_cevap_tanimi or kalip_tanimi.get("ozet", ""),
            "kurallar": _dedupe(_flatten_strings(dogru_old.get("mantik"))),
        },
        "distractors": {
            "kurallar": _dedupe(distractor_rules),
            "yasaklar": _dedupe(_flatten_strings(distractor_old.get("yasak_celdiriciler"))),
        },
        "gorsel": {
            "ana_gorsel": {
                "kurallar": _dedupe(image_rules),
                "yasaklar": _dedupe(_flatten_strings(senaryo.get("yasaklar"))),
                "stil": _to_slug(meta_old.get("ad") or source_name or "gorsel"),
                "boyut": "orta",
            },
            "sik_gorseli": {
                "gerekli": False,
                "kurallar": _dedupe(_flatten_strings(secenekler_old.get("kurallar"))),
            },
        },
        "tymm_uyum_kurallari": {
            "ogrenme_ciktisi": learning_output,
            "tema_siniri": theme_boundary,
            "izinli_icerik": {
                "kavramlar": _dedupe(_flatten_strings(tymm_izinli.get("kavramlar")) or kavramlar),
                "beceriler": _dedupe(_flatten_strings(tymm_izinli.get("beceriler")) or human_skills),
            },
            "yasaklar": _dedupe(
                _flatten_strings(tymm_uyum.get("yasaklar"))
                + _flatten_strings(senaryo.get("yasaklar"))
                + _flatten_strings(soru_yazim.get("kabul_edilmeyen_yapilar"))
            ),
        },
        "izinli_icerikler": {
            "kavramlar": kavramlar,
            "beceriler": machine_skills,
            "soru_islemleri": soru_islemleri,
        },
    }

    # Legacy veriden gelen boş ama var sayılan alanları temizle.
    if kazanim_odagi:
        normalized["meta"]["kazanim_odagi"] = kazanim_odagi

    return normalized


def normalize_kalip_yaml_data(parsed: object, source_name: str = "") -> dict | None:
    """Ham YAML içeriğini referans `meta/context/...` şemasına indirger."""
    if not isinstance(parsed, dict):
        return None

    if _is_reference_schema(parsed):
        normalized = deepcopy(parsed)
        meta = normalized.setdefault("meta", {})
        if meta.get("difficulty"):
            meta["difficulty"] = _difficulty_to_reference(meta.get("difficulty"))
        elif meta.get("zorluk"):
            meta["difficulty"] = _difficulty_to_reference(meta.get("zorluk"))
        if not meta.get("frequency"):
            meta["frequency"] = _difficulty_to_frequency(meta.get("difficulty", ""))
        if not meta.get("kaynak") and source_name:
            meta["kaynak"] = Path(source_name).name
        if meta.get("sinif") and not meta.get("sinif_seviyesi"):
            meta["sinif_seviyesi"] = meta.pop("sinif")
        return normalized

    return _legacy_to_reference_schema(parsed, source_name=source_name)


def normalize_kalip_yaml_content(content: str, source_name: str = "") -> str:
    """Ham YAML içeriğini normalize edip referans şemada metin olarak döndürür."""
    parsed = yaml.safe_load(content)
    if _is_reference_schema(parsed):
        original = (content or "").strip()
        return original + "\n" if original else ""
    normalized = normalize_kalip_yaml_data(parsed, source_name=source_name)
    if not normalized:
        raise ValueError("Gecerli bir kalip YAML yapisi bulunamadi.")
    return _dump_reference_yaml(normalized, add_title_comment=True)


def _iter_yaml_sources() -> list[Path]:
    candidates: list[Path] = []

    if REFERENCE_TEMPLATE_MASTER_FILE.exists():
        candidates.append(REFERENCE_TEMPLATE_MASTER_FILE)

    for root in (REFERENCE_TEMPLATE_DIR, ADAPTED_TEMPLATES_DIR, EXTRA_TEMPLATES_DIR):
        if not root.exists():
            continue
        for path in sorted(root.rglob("*.yaml")):
            if path.name.startswith("."):
                continue
            if path.parent.name == "sablon":
                continue
            candidates.append(path)
        for path in sorted(root.rglob("*.yml")):
            if path.name.startswith("."):
                continue
            if path.parent.name == "sablon":
                continue
            candidates.append(path)

    unique = []
    seen = set()
    for path in candidates:
        resolved = str(path.resolve())
        if resolved in seen:
            continue
        seen.add(resolved)
        unique.append(path)
    return unique


def _get_all_yaml_files() -> list[Path]:
    return _iter_yaml_sources()


def get_all_kalip_yaml_files() -> list[Path]:
    return _get_all_yaml_files()


def read_normalized_kalip_yaml(path: Path) -> tuple[str, dict] | tuple[None, None]:
    """Dosyayı okuyup normalize edilmiş YAML metni ve parse edilmiş verisini döndürür."""
    try:
        original_text = path.read_text(encoding="utf-8")
        parsed = yaml.safe_load(original_text)
        normalized_data = normalize_kalip_yaml_data(parsed, source_name=path.name)
        if not normalized_data:
            return None, None
        if _is_reference_schema(parsed):
            return original_text.strip() + "\n", normalized_data
        return _dump_reference_yaml(normalized_data, add_title_comment=True), normalized_data
    except Exception:
        return None, None


def extract_kalip_yaml_meta(parsed_or_text) -> dict:
    """Farklı şemalardan meta alanını tek biçimde çıkar."""
    if isinstance(parsed_or_text, str):
        try:
            parsed_or_text = yaml.safe_load(parsed_or_text)
        except Exception:
            return {}

    normalized = normalize_kalip_yaml_data(parsed_or_text or {})
    if not normalized:
        return {}

    meta = deepcopy(normalized.get("meta") or {})
    if not meta.get("kazanim_odagi"):
        questions = ((normalized.get("context") or {}).get("questions") or [])
        if questions:
            katman = (((questions[0] or {}).get("beceri") or {}).get("katman"))
            if katman:
                meta["kazanim_odagi"] = [katman]
    return meta


def find_kalip_yaml_str(kalip_adi: str) -> str | None:
    """
    Öncelik sırasıyla referans klasörleri ve yerel kalıp havuzlarında eşleşen YAML'ı bulur.
    Bulunan içerik referans `meta/context/...` şemasına normalize edilerek döndürülür.
    """
    if not kalip_adi:
        return None

    yaml_files = _get_all_yaml_files()
    if not yaml_files:
        return None

    normalized_name = _normalize(kalip_adi)

    for file_path in yaml_files:
        if _normalize(file_path.stem) == normalized_name:
            logger.info("Kalıp YAML eşleşti (dosya adı): %s", file_path)
            normalized_text, _ = read_normalized_kalip_yaml(file_path)
            return normalized_text

    for file_path in yaml_files:
        normalized_text, parsed = read_normalized_kalip_yaml(file_path)
        if not normalized_text or not parsed:
            continue
        meta = extract_kalip_yaml_meta(parsed)
        if _normalize(meta.get("ad", "")) == normalized_name:
            logger.info("Kalıp YAML eşleşti (meta.ad): %s", file_path)
            return normalized_text
        if _normalize(meta.get("id", "")) == normalized_name:
            logger.info("Kalıp YAML eşleşti (meta.id): %s", file_path)
            return normalized_text

    kalip_words = set(normalized_name.split("_")) - {"ve", "ile", "bir", "bu", "icin", "olan", "gore"}
    if len(kalip_words) >= 2:
        best_path = None
        best_score = 0
        for file_path in yaml_files:
            file_words = set(_normalize(file_path.stem).split("_"))
            score = len(kalip_words & file_words)
            if score > best_score:
                best_path = file_path
                best_score = score
        if best_path and best_score >= 2:
            logger.info("Kalıp YAML eşleşti (anahtar kelime, skor=%s): %s", best_score, best_path)
            normalized_text, _ = read_normalized_kalip_yaml(best_path)
            return normalized_text

    logger.info("Kalıp YAML bulunamadı: %s", kalip_adi)
    return None


def list_kalip_yamls() -> list[dict]:
    """Mevcut kalıp YAML dosyalarını listeler."""
    result = []
    for path in _get_all_yaml_files():
        try:
            _, parsed = read_normalized_kalip_yaml(path)
            meta = extract_kalip_yaml_meta(parsed)
            if REFERENCE_TEMPLATE_DIR.exists() and path.is_relative_to(REFERENCE_TEMPLATE_DIR):
                relative_path = path.relative_to(REFERENCE_TEMPLATE_DIR)
            elif ADAPTED_TEMPLATES_DIR.exists() and path.is_relative_to(ADAPTED_TEMPLATES_DIR):
                relative_path = Path("adapted") / path.relative_to(ADAPTED_TEMPLATES_DIR)
            elif EXTRA_TEMPLATES_DIR.exists() and path.is_relative_to(EXTRA_TEMPLATES_DIR):
                relative_path = Path("extra") / path.relative_to(EXTRA_TEMPLATES_DIR)
            else:
                relative_path = path.name
            result.append(
                {
                    "dosya": str(relative_path),
                    "ad": meta.get("ad", path.stem),
                    "id": meta.get("id", path.stem),
                }
            )
        except Exception:
            result.append({"dosya": path.name, "ad": path.stem, "id": path.stem})
    return result
