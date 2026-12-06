"""실행 파일 옆(또는 스토어 앱의 사용자 데이터 폴더)에 두는 파일들의 경로."""

from __future__ import annotations

import sys
from pathlib import Path

AGENCY_NAME = "기관현황.xlsx"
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


def documents_dir() -> Path:
    """사용자의 '문서' 폴더(OneDrive로 옮겨 둔 경우도 반영)."""
    try:
        import ctypes
        import uuid
        guid = (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID("FDD39AD0-238F-46AF-ADB4-6C85480369C7").bytes_le)
        out = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(out)) == 0:
            path = out.value
            ctypes.windll.ole32.CoTaskMemFree(out)
            if path:
                return Path(path)
    except Exception:
        pass
    return Path.home() / "Documents"


def data_dir() -> Path:
    """고쳐 쓰는 파일(기관현황, 설정)을 두는 폴더.

    스토어 앱은 설치 폴더가 읽기 전용이고, AppData는 앱 전용 공간으로 바뀌어 보여서
    사용자가 찾기 쉬운 '문서' 폴더 아래에 둔다.
    """
    if is_packaged():
        return documents_dir() / "충북교육청 인사발령 도우미"
    return app_dir()


def agency_file() -> Path:
    return data_dir() / AGENCY_NAME


def settings_file() -> Path:
    return data_dir() / "config.json"
