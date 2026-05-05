from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from backend.session_state import state
from backend.services.soru_service import (
    generate_soru,
    regenerate_soru,
    yaml_to_html,
    save_soru,
    build_frontend_yaml_view,
)

router = APIRouter(prefix="/api/soru", tags=["soru"])


class SoruUretRequest(BaseModel):
    kalip_id: int
    kalip: dict = {}          # Tüm kalıp objesi (fallback)
    ek_talimatlar: str = ""


class TekrarUretRequest(BaseModel):
    yaml_icerik: str
    ek_talimatlar: str = ""


class YamlGuncelleRequest(BaseModel):
    yaml_icerik: str
    ek_talimatlar: str = ""


@router.post("/uret")
async def soru_uret(req: SoruUretRequest):
    # Önce state'den ara, bulamazsan frontend'den gelen kalıp objesini kullan
    kalip = next((k for k in state["kalip_listesi"] if k["id"] == req.kalip_id), None)
    if not kalip:
        if req.kalip:
            kalip = req.kalip
        else:
            raise HTTPException(status_code=404, detail="Kalıp bulunamadı.")

    result = await generate_soru(
        kalip=kalip,
        ozetler=state["pdf_ozetleri"],
        kurallar=state["tymm_kurallari"],
        ek_talimatlar=req.ek_talimatlar,
    )

    state["aktif_soru"] = {
        "kalip_id": kalip["id"],
        "kalip_adi": kalip["ad"],
        "zorluk": kalip["zorluk"],
        "yaml_icerik": result["yaml_icerik"],
        "gorunen_yaml_icerik": result.get("gorunen_yaml_icerik", build_frontend_yaml_view(result["yaml_icerik"])),
        "html_onizleme": result["html_onizleme"],
        "svg_gorsel": result["svg_gorsel"],
        "versiyon": 1,
    }

    return {"durum": "tamamlandi", "soru": state["aktif_soru"]}


@router.post("/tekrar-uret")
async def soru_tekrar_uret(req: TekrarUretRequest):
    if not state["aktif_soru"]:
        raise HTTPException(status_code=400, detail="Aktif soru bulunmuyor.")

    result = await regenerate_soru(
        yaml_icerik=req.yaml_icerik,
        ek_talimatlar=req.ek_talimatlar,
        kurallar=state["tymm_kurallari"],
        kalip_ad=state["aktif_soru"].get("kalip_adi", ""),
    )

    state["aktif_soru"]["yaml_icerik"] = result["yaml_icerik"]
    state["aktif_soru"]["gorunen_yaml_icerik"] = result.get("gorunen_yaml_icerik", build_frontend_yaml_view(result["yaml_icerik"]))
    state["aktif_soru"]["html_onizleme"] = result["html_onizleme"]
    state["aktif_soru"]["svg_gorsel"] = result["svg_gorsel"]
    state["aktif_soru"]["versiyon"] += 1

    # OTOMATİK KAYDET (eski dosyanın üzerine yazmak için)
    if "soru_no" not in state["aktif_soru"] or not state["aktif_soru"]["soru_no"]:
        state["uretilen_sorular_sayisi"] += 1
        state["aktif_soru"]["soru_no"] = state["uretilen_sorular_sayisi"]

    save_soru(
        yaml_icerik=state["aktif_soru"]["yaml_icerik"],
        kalip_adi=state["aktif_soru"].get("kalip_adi", "soru"),
        soru_no=state["aktif_soru"]["soru_no"],
    )

    return {"durum": "tamamlandi", "soru": state["aktif_soru"]}


@router.post("/yaml-guncelle")
async def soru_yaml_guncelle(req: YamlGuncelleRequest):
    if req.ek_talimatlar.strip() and state["aktif_soru"]:
        result = await regenerate_soru(
            yaml_icerik=req.yaml_icerik,
            ek_talimatlar=req.ek_talimatlar,
            kurallar=state["tymm_kurallari"],
            kalip_ad=state["aktif_soru"].get("kalip_adi", ""),
        )
        state["aktif_soru"]["yaml_icerik"] = result["yaml_icerik"]
        state["aktif_soru"]["gorunen_yaml_icerik"] = result.get("gorunen_yaml_icerik", build_frontend_yaml_view(result["yaml_icerik"]))
        state["aktif_soru"]["html_onizleme"] = result["html_onizleme"]
        state["aktif_soru"]["svg_gorsel"] = result["svg_gorsel"]
        state["aktif_soru"]["versiyon"] += 1
        return result

    result = yaml_to_html(req.yaml_icerik)
    if state["aktif_soru"]:
        state["aktif_soru"]["yaml_icerik"] = req.yaml_icerik
        state["aktif_soru"]["gorunen_yaml_icerik"] = build_frontend_yaml_view(req.yaml_icerik)
        state["aktif_soru"]["html_onizleme"] = result["html_onizleme"]
        state["aktif_soru"]["svg_gorsel"] = result["svg_gorsel"]
    result["yaml_icerik"] = req.yaml_icerik
    result["gorunen_yaml_icerik"] = build_frontend_yaml_view(req.yaml_icerik)
    return result


@router.post("/kaydet")
async def soru_kaydet():
    if not state["aktif_soru"]:
        raise HTTPException(status_code=400, detail="Kaydedilecek aktif soru yok.")

    kaydedilen = state["aktif_soru"]["kalip_adi"]
    
    # Eğer daha önce Tekrar Üret ile otomatik kaydedildiyse aynı soru_no'yu kullan
    if "soru_no" not in state["aktif_soru"] or not state["aktif_soru"]["soru_no"]:
        state["uretilen_sorular_sayisi"] += 1
        state["aktif_soru"]["soru_no"] = state["uretilen_sorular_sayisi"]

    save_soru(
        yaml_icerik=state["aktif_soru"]["yaml_icerik"],
        kalip_adi=kaydedilen,
        soru_no=state["aktif_soru"]["soru_no"],
    )
    state["aktif_soru"] = None

    return {
        "durum": "kaydedildi",
        "dosya": "output/sorular.yaml",
        "toplam_soru_sayisi": state["uretilen_sorular_sayisi"],
        "kaydedilen_soru": kaydedilen,
    }


@router.get("/aktif")
async def soru_aktif():
    return state["aktif_soru"]
