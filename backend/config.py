import os
from pathlib import Path
from dotenv import load_dotenv
from openai import AsyncOpenAI

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

PDF_DIR = BASE_DIR / "kitapPdf"
TYMM_DIR = BASE_DIR / "TYMM"
TEMPLATES_DIR = BASE_DIR / "templates"
ADAPTED_TEMPLATES_DIR = TEMPLATES_DIR / "adapted"
EXTRA_TEMPLATES_DIR = TEMPLATES_DIR / "extra"
REFERENCE_TEMPLATE_DIR = Path(
    "/Users/edizy/Documents/GitHub/Pingula/pingulacore/orta_template/eslesen_yamllar_0704_no_cift_yildiz"
)
REFERENCE_TEMPLATE_MASTER_FILE = Path(
    "/Users/edizy/Documents/GitHub/Pingula/pingulacore/geometrik_cisimlere_benzeyen_kutularla_olusan_yapiyi_bulma.yaml"
)
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_FILE = OUTPUT_DIR / "sorular.yaml"

client = AsyncOpenAI(api_key=OPENAI_API_KEY)

# Klasörlerin var olduğundan emin ol
PDF_DIR.mkdir(exist_ok=True)
TYMM_DIR.mkdir(exist_ok=True)
ADAPTED_TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
EXTRA_TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)
