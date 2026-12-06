"""실행 파일 옆(또는 스토어 앱의 사용자 데이터 폴더)에 두는 파일들의 경로."""

from __future__ import annotations

import hashlib
import os
import shutil
import sys
from pathlib import Path

_AGENCY_NAME = "기관현황.xlsx"
_SEED_MARK = ".agency_seed"
_NO_PACKAGE = 15700   # APPMODEL_ERROR_NO_PACKAGE


def is_packaged() -> bool:
    """Microsoft Store(MSIX)로 설치되어 실행 중이면 True."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        length = ctypes.c_uint32(0)
        return ctypes.windll.kernel32.GetCurrentPackageFullName(ctypes.byref(length), None) != _NO_PACKAGE
    except Exception:
        return False


def app_dir() -> Path:
    """exe로 실행 중이면 exe가 있는 폴더, 아니면 저장소 최상위."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    """고쳐 쓰는 파일(기관현황, 설정)을 두는 폴더. 스토어 앱은 설치 폴더가 읽기 전용이라 따로 둔다."""
    if is_packaged():
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / "cbe_pa_summary"
    return app_dir()


def agency_file() -> Path:
    return data_dir() / _AGENCY_NAME


def settings_file() -> Path:
    return data_dir() / "config.json"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ensure_agency_file(bundled: Path | None = None, dest_dir: Path | None = None) -> None:
    """스토어 앱: 설치본에 든 기관현황.xlsx를 사용자 폴더로 옮겨 둔다.

    - 사용자 폴더에 파일이 없으면 복사한다.
    - 새 버전의 기관현황이 들어왔고 사용자가 고친 적이 없으면 새 것으로 바꾼다.
    - 사용자가 고쳤으면 그대로 두고, 새 것은 '기관현황_새버전.xlsx'로 옆에 둔다.
    """
    if bundled is None and dest_dir is None and not is_packaged():
        return
    src = bundled or app_dir() / _AGENCY_NAME
    folder = dest_dir or data_dir()
    if not src.exists():
        return
    try:
        folder.mkdir(parents=True, exist_ok=True)
        dest, mark = folder / _AGENCY_NAME, folder / _SEED_MARK
        new_hash = _sha(src)
        if not dest.exists():
            shutil.copy2(src, dest)
        else:
            seeded = mark.read_text(encoding="utf-8").strip() if mark.exists() else ""
            if seeded == new_hash:
                return
            if seeded and _sha(dest) == seeded:
                shutil.copy2(src, dest)
            else:
                shutil.copy2(src, folder / "기관현황_새버전.xlsx")
        mark.write_text(new_hash, encoding="utf-8")
    except OSError:
        pass
