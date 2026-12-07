"""기본 직제가 바뀌었을 때 어떻게 반영할지 고르는 창(설계 4절 '업데이트 후'). 반영은 orgstore.apply_update가 한다."""

from __future__ import annotations

import tkinter as tk
from typing import Callable

import customtkinter as ctk

from .org_editor import (C_ACCENT, C_ACCENT_HOVER, C_BORDER, C_CARD, C_TEXT, _button, _font, _run, _Window)
from .orgstore import UpdateInfo

TITLE = "직제 업데이트"
HEAD = "기본 직제가 바뀌었습니다."
CHOICES = (("add", "새 기관만 추가 (내 순서·수정은 그대로)"),
           ("keep", "내 직제 유지"),
           ("replace", "새 직제로 바꾸기 (내가 고친 내용은 사라집니다)"))


def summary_text(info: UpdateInfo) -> str:
    if info.order_only:
        return "기관 순서가 바뀌었습니다."
    if not info.added and not info.removed:
        return "추가할 새 기관이 없습니다."
    return f"새 기관 {len(info.added)}곳 · 없어진 기관 {len(info.removed)}곳"


class _UpdateDialog(_Window):
    def __init__(self, owner, info: UpdateInfo):
        super().__init__(owner, TITLE)
        self.resizable(False, False)
        self.result = "later"
        self.var = tk.StringVar(self, value="add")

        self.lbl_head = ctk.CTkLabel(self, text=HEAD, font=_font(13, "bold"), text_color=C_TEXT)
        self.lbl_head.pack(anchor="w", padx=16, pady=(14, 0))
        self.lbl_summary = ctk.CTkLabel(self, text=summary_text(info), font=_font(13), text_color=C_TEXT)
        self.lbl_summary.pack(anchor="w", padx=16, pady=(0, 6))

        # [자세히]를 누르면 단추 아래에 목록이 펼쳐진다
        detail = tk.Frame(self, bg=self["bg"])
        detail.pack(fill="x", padx=16)
        self.btn_detail = _button(detail, "자세히", self.toggle_detail, 64)
        self.txt_detail = ctk.CTkTextbox(detail, width=360, height=180, font=_font(12), border_width=1,
                                         border_color=C_BORDER, fg_color=C_CARD, text_color=C_TEXT, wrap="none")
        self.txt_detail.insert("1.0", "\n".join(["[새 기관]", *info.added, "", "[없어진 기관]", *info.removed]))
        self.txt_detail.configure(state="disabled")
        if info.added or info.removed:
            self.btn_detail.pack(anchor="w", pady=(0, 6))
        else:
            detail.configure(height=1)

        self.radios: dict[str, ctk.CTkRadioButton] = {}
        for value, text in CHOICES:
            radio = ctk.CTkRadioButton(self, text=text, variable=self.var, value=value, font=_font(13),
                                       text_color=C_TEXT, fg_color=C_ACCENT, hover_color=C_ACCENT_HOVER)
            radio.pack(anchor="w", padx=16, pady=3)
            self.radios[value] = radio

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(anchor="e", padx=16, pady=(14, 14))
        self.btn_ok = _button(row, "확인", self.ok, 72, primary=True)
        self.btn_ok.pack(side="left", padx=(0, 6))
        self.btn_later = _button(row, "나중에", self.destroy, 72)
        self.btn_later.pack(side="left")
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.bind("<Return>", lambda e: self.ok())
        self.bind("<Escape>", lambda e: self.destroy())
        self.show()

    def toggle_detail(self) -> None:
        if self.txt_detail.winfo_manager():
            self.txt_detail.pack_forget()
        else:
            self.txt_detail.pack(fill="x", pady=(0, 8))
        self.geometry("")   # 처음 정한 크기를 풀어 내용에 맞춘다

    def ok(self) -> None:
        self.result = self.var.get()
        self.destroy()


def ask_update(parent, info: UpdateInfo, on_ready: Callable | None = None) -> str:
    """"add" / "keep" / "replace". [나중에]를 누르거나 창을 닫으면 "later"."""
    dialog = _UpdateDialog(parent, info)
    _run(dialog, on_ready)
    return dialog.result
