from fastapi import APIRouter, UploadFile, File
from fastapi.responses import StreamingResponse
from typing import List
import json

from backend.session_state import state
from backend.services.pdf_service import (
    get_pdf_files, save_uploaded_pdfs, summarize_all_pdfs,
    load_cached_ozetler,
)
from backend.config import PDF_DIR

router = APIRouter(prefix="/api/pdf", tags=["pdf"])


def _unique_keep_order(items: list[str]) -> list[str]:
    seen = set()
    result = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        result.append(item)
    return result


@router.post("/yukle")
async def pdf_yukle(files: List[UploadFile] = File(default=[])):
    if files:
        saved = await save_uploaded_pdfs(files)
        state["pdf_dosyalari"] = _unique_keep_order(state["pdf_dosyalari"] + saved)
    else:
        found = get_pdf_files()
        state["pdf_dosyalari"] = _unique_keep_order(found)

    # Eğer bellekte özetler yoksa diskten yüklemeyi dene
    if not state["pdf_ozetleri"]:
        cached = load_cached_ozetler()
        if cached:
            state["pdf_ozetleri"] = cached

    toplam_sayfa = 0
    import fitz
    for f in state["pdf_dosyalari"]:
        doc = fitz.open(str(PDF_DIR / f))
        toplam_sayfa += len(doc)
        doc.close()

    return {
        "dosyalar": state["pdf_dosyalari"],
        "toplam_sayfa": toplam_sayfa,
    }


@router.post("/ozetle")
async def pdf_ozetle():
    # 1) Bellekte varsa direkt dön
    if state["pdf_ozetleri"]:
        return {
            "durum": "zaten_tamamlandi",
            "toplam_sayfa": len(state["pdf_ozetleri"]),
            "ozetler": state["pdf_ozetleri"],
        }

    # 2) Diskte cache varsa yükle ve dön
    cached = load_cached_ozetler()
    if cached:
        state["pdf_ozetleri"] = cached
        return {
            "durum": "zaten_tamamlandi",
            "toplam_sayfa": len(cached),
            "ozetler": cached,
        }

    # 3) Hiç yoksa GPT ile özetle (SSE stream)
    async def event_stream():
        async for event in summarize_all_pdfs(state["pdf_dosyalari"]):
            if event["type"] == "progress":
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            elif event["type"] == "done":
                state["pdf_ozetleri"] = event["ozetler"]
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            elif event["type"] == "error":
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/durum")
async def pdf_durum():
    # Session boşsa diskten yüklemeyi dene
    if not state["pdf_ozetleri"]:
        cached = load_cached_ozetler()
        if cached:
            state["pdf_ozetleri"] = cached
    if not state["pdf_dosyalari"]:
        state["pdf_dosyalari"] = get_pdf_files()

    return {
        "yuklu": len(state["pdf_dosyalari"]) > 0,
        "ozetlendi": len(state["pdf_ozetleri"]) > 0,
        "dosya_sayisi": len(state["pdf_dosyalari"]),
        "ozet_sayisi": len(state["pdf_ozetleri"]),
    }
