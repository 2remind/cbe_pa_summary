"""config.json 읽기·쓰기. 기존 v2 사용자의 키(remember, region, save_mode)를 그대로 쓴다."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

SAVE_MODES = ("same", "ask")


@dataclass(frozen=True)
class Settings:
    remember: bool = False
    region: str = ""
    save_mode: str = "same"     # "same": 발령서가 있는 폴더, "ask": 직접 선택


def load_settings(path: Path) -> Settings:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return Settings()
    if not isinstance(data, dict) or not data.get("remember"):
        return Settings()
    mode = data.get("save_mode", "same")
    return Settings(True, str(data.get("region", "") or ""), mode if mode in SAVE_MODES else "same")


def save_settings(path: Path, s: Settings) -> None:
    data = {"remember": True, "region": s.region, "save_mode": s.save_mode} if s.remember else {"remember": False}
    try:
        Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass
