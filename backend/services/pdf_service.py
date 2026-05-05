import asyncio
import json
import logging
import fitz  # PyMuPDF
from typing import AsyncGenerator
from fastapi import UploadFile

from backend.config import PDF_DIR, OUTPUT_DIR, client, OPENAI_MODEL
from backend.prompts.pdf_ozet_prompt import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE

logger = logging.getLogger(__name__)

CACHE_FILE = OUTPUT_DIR / "pdf_ozetleri_cache.json"


# ── Cache işlemleri ──────────────────────────────────────────

def load_cached_ozetler() -> list[dict] | None:
    """Diske kaydedilmiş özetleri yükle. Yoksa None döner."""
    if not CACHE_FILE.exists():
        return None
    try:
        data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        if isinstance(data, list) and len(data) > 0:
            logger.info(f"Diskten {len(data)} özet yüklendi.")
            return data
    except Exception as e:
        logger.warning(f"Cache okuma hatası: {e}")
    return None


def save_ozetler_to_cache(ozetler: list[dict]):
    """Özetleri diske kaydet."""
    try:
        CACHE_FILE.write_text(
            json.dumps(ozetler, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        logger.info(f"{len(ozetler)} özet diske kaydedildi: {CACHE_FILE}")
    except Exception as e:
        logger.warning(f"Cache yazma hatası: {e}")


# ── PDF işlemleri ────────────────────────────────────────────

def get_pdf_files() -> list[str]:
    return [f.name for f in PDF_DIR.iterdir() if f.suffix.lower() == ".pdf"]


async def save_uploaded_pdfs(files: list[UploadFile]) -> list[str]:
    saved = []
    for f in files:
        path = PDF_DIR / f.filename
        content = await f.read()
        path.write_bytes(content)
        saved.append(f.filename)
    return saved


def extract_page_text(pdf_path: str, page_no: int) -> str:
    doc = fitz.open(pdf_path)
    if page_no < 0 or page_no >= len(doc):
        doc.close()
        return ""
    text = doc[page_no].get_text()
    doc.close()
    return text


async def summarize_page(page_text: str, page_no: int, pdf_name: str) -> dict:
    if not page_text.strip():
        return {
            "dosya": pdf_name,
            "sayfa_no": page_no + 1,
            "ozet": "Bu sayfa görsel içeriklidir, metin bulunmamaktadır.",
            "ogrenme_amaclari": [],
            "anahtar_kavramlar": [],
        }

    prompt = USER_PROMPT_TEMPLATE.format(
        sayfa_no=page_no + 1,
        kitap_adi=pdf_name,
        sayfa_metni=page_text[:4000],
    )

    try:
        response = await client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
            response_format={"type": "json_object"},
        )
        result = json.loads(response.choices[0].message.content)
        result["dosya"] = pdf_name
        result["sayfa_no"] = page_no + 1
        return result
    except Exception as e:
        return {
            "dosya": pdf_name,
            "sayfa_no": page_no + 1,
            "ozet": f"Özetleme hatası: {str(e)}",
            "ogrenme_amaclari": [],
            "anahtar_kavramlar": [],
        }


async def summarize_all_pdfs(pdf_files: list[str]) -> AsyncGenerator[dict, None]:
    all_ozetler = []
    total_pages = 0

    page_info = []
    for pdf_name in pdf_files:
        pdf_path = str(PDF_DIR / pdf_name)
        doc = fitz.open(pdf_path)
        num_pages = len(doc)
        total_pages += num_pages
        page_info.append((pdf_name, pdf_path, num_pages))
        doc.close()

    current = 0
    for pdf_name, pdf_path, num_pages in page_info:
        for page_no in range(num_pages):
            current += 1
            text = extract_page_text(pdf_path, page_no)
            ozet = await summarize_page(text, page_no, pdf_name)
            all_ozetler.append(ozet)

            yield {
                "type": "progress",
                "current": current,
                "total": total_pages,
                "dosya": pdf_name,
                "sayfa_no": page_no + 1,
            }

            await asyncio.sleep(0.3)

    # Bittiğinde diske kaydet
    save_ozetler_to_cache(all_ozetler)

    yield {
        "type": "done",
        "ozetler": all_ozetler,
        "toplam_sayfa": total_pages,
    }
