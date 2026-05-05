from fastapi import APIRouter
from backend.session_state import state
from backend.services.tymm_service import get_tymm_files, load_all_tymm

router = APIRouter(prefix="/api/tymm", tags=["tymm"])


@router.post("/yukle")
async def tymm_yukle():
    if state["tymm_kurallari"]:
        return {
            "durum": "zaten_yuklendi",
            "dosyalar": state["tymm_dosyalari"],
            "kural_ozeti": "Kurallar zaten yüklü.",
        }

    files = get_tymm_files()
    if not files:
        return {"durum": "hata", "mesaj": "TYMM klasöründe .yaml dosyası bulunamadı."}

    kurallar = load_all_tymm(files)
    state["tymm_kurallari"] = kurallar
    state["tymm_dosyalari"] = [f.name for f in files]

    return {
        "durum": "tamamlandi",
        "dosyalar": state["tymm_dosyalari"],
        "kural_ozeti": f"{len(state['tymm_dosyalari'])} dosya yüklendi.",
    }


@router.get("/durum")
async def tymm_durum():
    return {
        "yuklu": bool(state["tymm_kurallari"]),
        "dosya_sayisi": len(state["tymm_dosyalari"]),
        "dosyalar": state["tymm_dosyalari"],
    }
