import json
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent


def resolve_path(path: str) -> Path:
    return BASE_DIR / path


def load_json(path: str) -> Any:
    file_path = resolve_path(path)
    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path: str, data: Any) -> None:
    file_path = resolve_path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
