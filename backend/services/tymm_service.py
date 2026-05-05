from pathlib import Path
import yaml

from backend.config import TYMM_DIR


def get_tymm_files() -> list[Path]:
    return [f for f in TYMM_DIR.iterdir() if f.suffix.lower() in (".yaml", ".yml")]


def parse_tymm_file(file_path: Path) -> dict:
    with open(file_path, "r", encoding="utf-8") as f:
        content = yaml.safe_load(f)
    return content if content else {}


def load_all_tymm(files: list[Path]) -> dict:
    merged = {}
    for f in files:
        parsed = parse_tymm_file(f)
        if isinstance(parsed, dict):
            merged[f.name] = parsed
        elif isinstance(parsed, list):
            merged[f.name] = parsed
    return merged
