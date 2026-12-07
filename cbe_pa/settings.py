"""config.json 읽기·쓰기. 지역과 저장 방식을 항상 기억한다(v2 파일의 remember 키는 무시한다)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

SAVE_MODES = ("same", "ask")


@dataclass(frozen=True)
class Settings:
    region: str = ""
    save_mode: str = "same"     # "same": 발령서가 있는 폴더, "ask": 직접 선택


def load_settings(path: Path) -> Settings:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return Settings()
    if not isinstance(data, dict):
        return Settings()
    mode = data.get("save_mode", "same")
    return Settings(str(data.get("region", "") or ""), mode if mode in SAVE_MODES else "same")


def save_settings(path: Path, s: Settings) -> None:
    data = {"region": s.region, "save_mode": s.save_mode}
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass
