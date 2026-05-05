state = {
    "initialized": False,
    "pdf_ozetleri": [],
    "tymm_kurallari": {},
    "kalip_listesi": [],
    "aktif_soru": None,
    "uretilen_sorular_sayisi": 0,
    "pdf_dosyalari": [],
    "tymm_dosyalari": [],
}


def reset():
    state["initialized"] = False
    state["pdf_ozetleri"] = []
    state["tymm_kurallari"] = {}
    state["kalip_listesi"] = []
    state["aktif_soru"] = None
    state["uretilen_sorular_sayisi"] = 0
    state["pdf_dosyalari"] = []
    state["tymm_dosyalari"] = []


def get_current_step() -> str:
    if not state["pdf_ozetleri"] or not state["tymm_kurallari"]:
        return "baslangic"
    if not state["kalip_listesi"]:
        return "kalip_uretim"
    if state["aktif_soru"]:
        return "soru_duzenleme"
    return "konu_secimi"
