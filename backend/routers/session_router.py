from fastapi import APIRouter
from backend.session_state import state, reset, get_current_step

router = APIRouter(prefix="/api/session", tags=["session"])


@router.get("/durum")
async def session_durum():
    return {
        "pdf_yuklu": len(state["pdf_dosyalari"]) > 0,
        "pdf_ozetlendi": len(state["pdf_ozetleri"]) > 0,
        "tymm_yuklu": bool(state["tymm_kurallari"]),
        "kaliplar_uretildi": len(state["kalip_listesi"]) > 0,
        "aktif_soru_var": state["aktif_soru"] is not None,
        "uretilen_soru_sayisi": state["uretilen_sorular_sayisi"],
        "mevcut_adim": get_current_step(),
    }


@router.post("/sifirla")
async def session_sifirla():
    reset()
    return {"durum": "sifirlandi"}
