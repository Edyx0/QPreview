import json
import logging
import re
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from backend.session_state import state
from backend.services.kalip_service import generate_kalip_listesi
from backend.services.kalip_yaml_generator import generate_and_save_kalip_yaml

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/kalip", tags=["kalip"])


class KalipUretRequest(BaseModel):
    kolay_sayi: int = 25
    orta_sayi: int = 35
    zor_sayi: int = 90


class KalipEkleRequest(BaseModel):
    kod: str          # "K01", "O03", "Z03" gibi
    aciklama: str     # Kalıp açıklaması (kullanıcının yazdığı metin)


class KalipTopluEkleRequest(BaseModel):
    metin: str
    varsayilan_zorluk: str = ""


def _extract_zorluk(kod: str) -> str:
    zorluk_map = {"K": "kolay", "O": "orta", "Z": "zor"}
    zorluk_char = kod[0]
    if zorluk_char not in zorluk_map:
        raise HTTPException(status_code=400, detail="Kod K, O veya Z ile başlamalı (Kolay/Orta/Zor)")
    return zorluk_map[zorluk_char]


def _zorluk_to_prefix(zorluk: str) -> str:
    zorluk_map = {
        "kolay": "K",
        "orta": "O",
        "zor": "Z",
    }
    normalized = (zorluk or "").strip().lower()
    if not normalized:
        return ""
    if normalized not in zorluk_map:
        raise HTTPException(status_code=400, detail="Varsayılan zorluk kolay, orta veya zor olmalı.")
    return zorluk_map[normalized]


def _next_available_numeric_code(preferred_number: int | None = None) -> str:
    existing_codes = {str(k.get("kod", "")).strip() for k in state["kalip_listesi"]}

    if preferred_number is not None:
        preferred = str(preferred_number)
        if preferred not in existing_codes:
            return preferred

    for number in range(1, 1000):
        candidate = str(number)
        if candidate not in existing_codes:
            return candidate

    raise HTTPException(status_code=400, detail="Yeni sayısal kalıp kodu üretilemedi.")


def _parse_ad_ve_detay(aciklama: str) -> tuple[str, str]:
    aciklama = aciklama.strip()
    if " — " in aciklama:
        ad = aciklama.split(" — ", 1)[0].strip()
        detay = aciklama.split(" — ", 1)[1].strip()
    elif "\n" in aciklama:
        ad = aciklama.split("\n", 1)[0].strip()
        detay = aciklama.split("\n", 1)[1].strip()
    else:
        ad = aciklama[:60]
        detay = aciklama
    return ad, detay


def _next_available_code(prefix: str, preferred_number: int | None = None) -> str:
    existing_codes = {str(k.get("kod", "")).upper() for k in state["kalip_listesi"]}

    if preferred_number is not None:
        preferred = f"{prefix}{preferred_number:02d}"
        if preferred not in existing_codes:
            return preferred

    for number in range(1, 1000):
        candidate = f"{prefix}{number:02d}"
        if candidate not in existing_codes:
            return candidate

    raise HTTPException(status_code=400, detail="Yeni kalıp kodu üretilemedi.")


async def _add_single_kalip(kod: str, aciklama: str, zorluk_override: str | None = None) -> tuple[dict, str | None]:
    zorluk = zorluk_override if zorluk_override is not None else _extract_zorluk(kod)
    ad, detay = _parse_ad_ve_detay(aciklama)

    max_id = max((k["id"] for k in state["kalip_listesi"]), default=0)
    new_kalip = {
        "id": max_id + 1,
        "kod": kod,
        "ad": ad,
        "zorluk": zorluk,
        "aciklama": detay,
        "ogrenme_amaci": "",
        "konu": "",
    }

    yaml_path = None
    try:
        yaml_path = await generate_and_save_kalip_yaml(
            kod=kod, zorluk=zorluk, ad=ad, aciklama=detay
        )
        new_kalip["yaml_dosya"] = str(yaml_path.name)
        logger.info(f"Kalıp YAML üretildi: {yaml_path}")
    except Exception as e:
        logger.warning(f"Kalıp YAML üretim hatası (kalıp yine de eklendi): {e}")
        new_kalip["yaml_dosya"] = None

    state["kalip_listesi"].append(new_kalip)
    return new_kalip, str(yaml_path) if yaml_path else None


def _parse_bulk_kalip_entries(metin: str) -> list[dict]:
    marker_re = re.compile(r"^\s*(?:(?P<kod>[KOZkoz]\d{1,3})|(?P<num>\d{1,3})\.)\s*(?:[—\-–]\s*)?(?P<rest>.*)$")
    entries: list[dict] = []
    current: dict | None = None

    for raw_line in metin.splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            if current is not None:
                current["content_lines"].append("")
            continue

        match = marker_re.match(line)
        if match:
            if current and any(part.strip() for part in current["content_lines"]):
                entries.append(current)
            current = {
                "kod": match.group("kod").upper() if match.group("kod") else None,
                "num": int(match.group("num")) if match.group("num") else None,
                "content_lines": [match.group("rest").strip()] if match.group("rest").strip() else [],
            }
            continue

        if current is None:
            current = {"kod": None, "num": None, "content_lines": [line.strip()]}
        else:
            current["content_lines"].append(line.strip())

    if current and any(part.strip() for part in current["content_lines"]):
        entries.append(current)

    return entries


@router.post("/uret")
async def kalip_uret(req: KalipUretRequest):
    if state["kalip_listesi"]:
        return {
            "durum": "zaten_uretildi",
            "toplam": len(state["kalip_listesi"]),
            "kaliplar": state["kalip_listesi"],
        }

    if not state["pdf_ozetleri"]:
        raise HTTPException(status_code=400, detail="Önce PDF'ler özetlenmelidir.")
    if not state["tymm_kurallari"]:
        raise HTTPException(status_code=400, detail="Önce TYMM kuralları yüklenmelidir.")

    async def event_stream():
        async for event in generate_kalip_listesi(
            ozetler=state["pdf_ozetleri"],
            kurallar=state["tymm_kurallari"],
            kolay=req.kolay_sayi,
            orta=req.orta_sayi,
            zor=req.zor_sayi,
        ):
            if event["type"] == "done":
                state["kalip_listesi"] = event["kaliplar"]
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.post("/ekle")
async def kalip_ekle(req: KalipEkleRequest):
    """Manuel kalıp ekleme. Kod formatı: K01, O03, Z03 (K=kolay, O=orta, Z=zor).
    Otomatik olarak tam kalıp YAML dosyası üretilir ve templates/extra klasörüne kaydedilir."""
    kod = req.kod.strip().upper()
    if not kod or len(kod) < 2:
        raise HTTPException(status_code=400, detail="Geçersiz kod formatı. Örnek: K01, O03, Z03")
    new_kalip, yaml_path = await _add_single_kalip(kod=kod, aciklama=req.aciklama.strip())

    return {
        "durum": "eklendi",
        "kalip": new_kalip,
        "toplam": len(state["kalip_listesi"]),
        "yaml_dosya": yaml_path,
    }


@router.post("/ekle-toplu")
async def kalip_toplu_ekle(req: KalipTopluEkleRequest):
    metin = req.metin.strip()
    if not metin:
        raise HTTPException(status_code=400, detail="Toplu kalıp metni boş olamaz.")

    varsayilan_prefix = _zorluk_to_prefix(req.varsayilan_zorluk)
    entries = _parse_bulk_kalip_entries(metin)
    if not entries:
        raise HTTPException(
            status_code=400,
            detail="Satır başında K02, O11, Z56 veya 45. gibi ayraçlarla en az bir kalıp bulunamadı.",
        )

    eklenenler = []
    for entry in entries:
        kod = entry["kod"]
        zorluk_override = None
        if not kod:
            preferred_number = entry["num"]
            if varsayilan_prefix:
                kod = _next_available_code(varsayilan_prefix, preferred_number=preferred_number)
            else:
                kod = _next_available_numeric_code(preferred_number=preferred_number)
                zorluk_override = ""

        aciklama = "\n".join(line for line in entry["content_lines"]).strip()
        if not aciklama:
            raise HTTPException(status_code=400, detail=f"{kod} için açıklama boş olamaz.")

        kalip, yaml_path = await _add_single_kalip(
            kod=kod,
            aciklama=f"{kod} — {aciklama}",
            zorluk_override=zorluk_override,
        )
        eklenenler.append({
            "kalip": kalip,
            "yaml_dosya": yaml_path,
        })

    return {
        "durum": "toplu_eklendi",
        "eklenenler": eklenenler,
        "toplam": len(state["kalip_listesi"]),
        "eklenen_sayi": len(eklenenler),
    }


@router.delete("/sil/{kalip_id}")
async def kalip_sil(kalip_id: int):
    before = len(state["kalip_listesi"])
    state["kalip_listesi"] = [k for k in state["kalip_listesi"] if k["id"] != kalip_id]
    if len(state["kalip_listesi"]) == before:
        raise HTTPException(status_code=404, detail="Kalıp bulunamadı.")
    return {"durum": "silindi", "toplam": len(state["kalip_listesi"])}


@router.get("/liste")
async def kalip_liste(zorluk: str = None, konu: str = None):
    kaliplar = state["kalip_listesi"]
    if zorluk:
        kaliplar = [k for k in kaliplar if k["zorluk"] == zorluk]
    if konu:
        kaliplar = [k for k in kaliplar if konu.lower() in k["konu"].lower()]
    return {"kaliplar": kaliplar, "toplam": len(kaliplar)}
