"""기관현황.xlsx가 새 버전과 다를 때 차이를 보여 주고 덮어쓸지 묻는 창."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from .agency_sync import AgencyDiff, BACKUP_NAME

FONT = "맑은 고딕"


def ask_overwrite(diff: AgencyDiff) -> bool:
    """True: 새 버전으로 덮어쓴다. False: 내 파일을 유지한다(창을 닫아도 유지)."""
    root = tk.Tk()
    root.withdraw()
    win = tk.Toplevel(root)
    win.title("기관현황.xlsx 새 버전 안내")
    win.geometry("760x560")
    win.minsize(560, 400)
    result = {"overwrite": False}

    head = ("프로그램에 들어 있는 새 기관현황.xlsx가 내가 쓰던 기관현황.xlsx와 다릅니다.\n"
            "아래는 두 파일의 차이입니다. 새 버전으로 덮어쓸지 선택해 주세요.")
    tk.Label(win, text=head, font=(FONT, 11), justify="left", anchor="w").pack(fill="x", padx=16, pady=(14, 6))

    frame = tk.Frame(win)
    frame.pack(fill="both", expand=True, padx=16)
    text = tk.Text(frame, wrap="none", font=(FONT, 10), height=10)
    ys = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
    xs = ttk.Scrollbar(frame, orient="horizontal", command=text.xview)
    text.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
    ys.pack(side="right", fill="y")
    xs.pack(side="bottom", fill="x")
    text.pack(side="left", fill="both", expand=True)
    text.insert("1.0", diff.as_text())
    text.configure(state="disabled")

    tip = ("내가 직접 추가·수정한 줄을 새 파일에도 넣어야 한다면, [차이 내용 복사]를 누른 뒤\n"
           "메모장에 붙여넣어 보관해 두세요. 덮어써도 이전 파일은 "
           f"'{BACKUP_NAME}'로 남습니다.")
    tk.Label(win, text=tip, font=(FONT, 10), fg="#6B7280", justify="left", anchor="w").pack(fill="x", padx=16, pady=(8, 0))
    status = tk.Label(win, text="", font=(FONT, 10), fg="#2563EB", anchor="w")
    status.pack(fill="x", padx=16)

    def copy_diff() -> None:
        win.clipboard_clear()
        win.clipboard_append(diff.as_text())
        win.update()
        status.configure(text="차이 내용을 복사했습니다. 메모장에 붙여넣으세요.")

    def choose(overwrite: bool) -> None:
        result["overwrite"] = overwrite
        win.destroy()

    bar = tk.Frame(win)
    bar.pack(fill="x", padx=16, pady=(4, 14))
    tk.Button(bar, text="차이 내용 복사", font=(FONT, 11), width=14, command=copy_diff).pack(side="left")
    tk.Button(bar, text="내 파일 유지", font=(FONT, 11), width=12, command=lambda: choose(False)).pack(side="right")
    tk.Button(bar, text="새 버전으로 덮어쓰기", font=(FONT, 11, "bold"), width=18,
              command=lambda: choose(True)).pack(side="right", padx=(0, 8))

    win.protocol("WM_DELETE_WINDOW", lambda: choose(False))
    win.lift()
    win.focus_force()
    win.grab_set()
    win.wait_window()
    root.destroy()
    return result["overwrite"]
