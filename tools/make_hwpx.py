"""개발 PC 전용: 한글로 tests/fixtures/sample.hwp를 열어 sample.hwpx로 저장한다.

한컴오피스 한글과 pywin32가 필요하다(requirements-dev.txt). 프로그램 본체(cbe_pa)는 쓰지 않는다.
"""

from __future__ import annotations

import sys
import threading
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "tests" / "fixtures" / "sample.hwp"
DST = ROOT / "tests" / "fixtures" / "sample.hwpx"


def _dismiss_security_popup(stop: threading.Event) -> None:
    """한글 보안 승인 창(파일 접근 확인)이 뜨면 Enter로 기본 단추를 눌러 넘긴다."""
    import win32con
    import win32gui

    def handle(hwnd, _):
        title = win32gui.GetWindowText(hwnd)
        if win32gui.IsWindowVisible(hwnd) and ("보안" in title or "접근" in title):
            win32gui.SetForegroundWindow(hwnd)
            win32gui.PostMessage(hwnd, win32con.WM_KEYDOWN, win32con.VK_RETURN, 0)

    while not stop.is_set():
        try:
            win32gui.EnumWindows(handle, None)
        except Exception:
            pass
        time.sleep(0.3)


def main() -> int:
    import win32com.client.dynamic

    stop = threading.Event()
    watcher = threading.Thread(target=_dismiss_security_popup, args=(stop,), daemon=True)
    watcher.start()
    hwp = win32com.client.dynamic.Dispatch("HWPFrame.HwpObject")
    try:
        try:
            hwp.RegisterModule("FilePathCheckDLL", "SecurityModule")
        except Exception:
            pass
        if not hwp.Open(str(SRC), "HWP", "forceopen:true"):
            print("열기 실패", file=sys.stderr)
            return 1
        if DST.exists():
            DST.unlink()
        if not hwp.SaveAs(str(DST), "HWPX", ""):
            print("저장 실패", file=sys.stderr)
            return 1
    finally:
        try:
            hwp.Clear(1)
            hwp.Quit()
        finally:
            stop.set()
    with zipfile.ZipFile(DST) as z:
        names = z.namelist()
    if "Contents/section0.xml" not in names:
        print("section0.xml 없음:", names, file=sys.stderr)
        return 1
    print(f"저장함: {DST}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
