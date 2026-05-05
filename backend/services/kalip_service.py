import json
from typing import AsyncGenerator

from backend.config import client, OPENAI_MODEL
from backend.prompts.kalip_listesi_prompt import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE


async def generate_kalip_listesi(
    ozetler: list[dict],
    kurallar: dict,
    kolay: int,
    orta: int,
    zor: int,
) -> AsyncGenerator[dict, None]:
    toplam = kolay + orta + zor
    batch_size = 50
    all_kaliplar = []
    current_id = 1

    kisa_ozetler = []
    for o in ozetler:
        kisa_ozetler.append({
            "dosya": o.get("dosya", ""),
            "sayfa_no": o.get("sayfa_no", 0),
            "ozet": o.get("ozet", "")[:200],
            "ogrenme_amaclari": o.get("ogrenme_amaclari", []),
            "anahtar_kavramlar": o.get("anahtar_kavramlar", []),
        })

    remaining = {"kolay": kolay, "orta": orta, "zor": zor}
    batch_no = 0
    total_batches = -(-toplam // batch_size)  # ceil division

    while sum(remaining.values()) > 0:
        batch_kolay = min(remaining["kolay"], batch_size // 3 + 1)
        batch_orta = min(remaining["orta"], batch_size // 3 + 1)
        batch_zor = min(remaining["zor"], batch_size - batch_kolay - batch_orta)

        batch_toplam = batch_kolay + batch_orta + batch_zor
        if batch_toplam == 0:
            break

        batch_no += 1

        yield {
            "type": "progress",
            "batch": batch_no,
            "total_batches": total_batches,
            "uretilen": len(all_kaliplar),
            "toplam": toplam,
            "mesaj": f"Batch {batch_no}/{total_batches} üretiliyor... ({len(all_kaliplar)}/{toplam} kalıp)",
        }

        prompt = USER_PROMPT_TEMPLATE.format(
            tum_ozetler_json=json.dumps(kisa_ozetler, ensure_ascii=False, indent=2),
            tymm_kurallari_json=json.dumps(kurallar, ensure_ascii=False, indent=2),
            kolay_sayi=batch_kolay,
            orta_sayi=batch_orta,
            zor_sayi=batch_zor,
            toplam=batch_toplam,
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
                    response_format={"type": "json_object"},
                )
                content = response.choices[0].message.content
                parsed = json.loads(content)

                if isinstance(parsed, dict):
                    items = parsed.get("kaliplar", parsed.get("items", list(parsed.values())[0]))
                else:
                    items = parsed

                for item in items:
                    item["id"] = current_id
                    current_id += 1
                    all_kaliplar.append(item)

                remaining["kolay"] -= batch_kolay
                remaining["orta"] -= batch_orta
                remaining["zor"] -= batch_zor
                break
            except Exception:
                if attempt == 2:
                    raise

    yield {
        "type": "done",
        "kaliplar": all_kaliplar,
        "toplam": len(all_kaliplar),
    }
