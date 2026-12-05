"""exe(또는 저장소 최상위) 옆에 두는 파일들의 경로."""

from __future__ import annotations

import sys
from pathlib import Path


def app_dir() -> Path:
    """exe로 실행 중이면 exe가 있는 폴더, 아니면 저장소 최상위."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def agency_file() -> Path:
    return app_dir() / "기관현황.xlsx"


def settings_file() -> Path:
    return app_dir() / "config.json"
