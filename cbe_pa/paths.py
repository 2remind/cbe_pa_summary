"""파일 경로: 사용자 파일은 %APPDATA%, 기본 직제는 exe 안에 둔다."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def data_dir() -> Path:
    """사용자가 고쳐 쓰는 파일(직제, 설정)을 두는 폴더.

    스토어 앱은 Windows가 앱 전용 공간으로 돌려 주며, 앱을 삭제하면 함께 지워진다.
    """
    appdata = os.environ.get("APPDATA")
    return (Path(appdata) if appdata else Path.home() / "AppData" / "Roaming") / "cbe_pa_summary"


def orgs_file() -> Path:
    return data_dir() / "기관현황.json"


def settings_file() -> Path:
    return data_dir() / "config.json"


def bundled_orgs() -> Path:
    """기본 직제(공통 직제 데이터). exe로 실행 중이면 exe 안에서 풀린 파일, 아니면 저장소 최상위의 파일."""
    base = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent
    return base / "orgs.json"
