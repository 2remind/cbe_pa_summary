"""기관현황 편집 창(설계 4절). 동작은 org_edit.OrgEdit에 있고, 이 모듈은 화면과 대화상자만 맡는다.

대화상자는 속성(confirm, notify, ask_text, show_import_guide, ask_import_mode, pick_xlsx,
pick_save_path)으로 두어 시험에서 바꿔 끼운다.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Callable

import customtkinter as ctk

from .errors import AppError
from .org_edit import OrgEdit
from .orgdata import OrgData, is_dept, merge, missing, read_xlsx, write_xlsx

TITLE = "기관현황 편집"
IMPORT_TITLE = "엑셀에서 불러오기"
FONT = "맑은 고딕"
C_BG = "#F3F5F9"
C_CARD = "#FFFFFF"
C_BORDER = "#D5DBE6"
C_ACCENT = "#2563EB"
C_ACCENT_HOVER = "#1D4ED8"
C_TEXT = "#1F2937"
C_SUB = "#6B7280"
C_SOFT = "#E8EEFB"
C_SOFT_HOVER = "#D6E1F8"
C_ERROR = "#B91C1C"

DEPT_INDENT = "    "
PASTE_NOTE = "고른 줄 아래에 들어갑니다(없으면 맨 아래). 한 줄에 하나씩, 엑셀에서 복사해도 됩니다."
GUIDE_TEXT = ("1행은 제목, A열은 지역, B열은 기관·부서 이름입니다. "
              "위에서부터 직제순(교육지원청 → 부서 → 기관)으로 적어 주세요.")
GUIDE_EXAMPLE = (("지역", "기관·부서"), ("청주", "청주교육지원청"), ("청주", "행정과"), ("청주", "○○초"))
NO_REGION = "지역이 하나도 없습니다. 지역을 추가한 뒤 저장해 주세요."
TEMPLATE_EXAMPLE = {"청주": ["청주교육지원청", "행정과", "○○초"]}

_SHIFT, _CONTROL = 0x0001, 0x0004
_DRAG_START = 4       # 이만큼(px) 움직여야 끌기로 본다
_SCROLL_MS = 60


def _font(size: int = 12, weight: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(FONT, size, weight)


def _button(master, text: str, command, width: int = 56, primary: bool = False) -> ctk.CTkButton:
    colors = (dict(fg_color=C_ACCENT, hover_color=C_ACCENT_HOVER, text_color="#FFFFFF") if primary
              else dict(fg_color=C_SOFT, hover_color=C_SOFT_HOVER, text_color=C_TEXT))
    return ctk.CTkButton(master, text=text, command=command, width=width, height=30, corner_radius=8,
                         font=_font(12, "bold" if primary else "normal"), **colors)


def display_name(name: str) -> str:
    """목록에 보일 문자열. 부서는 들여 써서 어떻게 읽혔는지 보여 준다."""
    return DEPT_INDENT + name if is_dept(name) else name


class _Window(tk.Toplevel):
    """customtkinter 위젯을 담는 모달 창."""

    def __init__(self, owner, title: str):
        super().__init__(owner)
        self.owner = owner
        self.withdraw()
        self.title(title)
        self.configure(bg=C_BG)
        self.transient(owner)
        self.bind("<Map>", self._on_map, add="+")

    def scale(self) -> float:
        """이 창의 화면 배율. customtkinter 위젯을 담은 뒤에야 알 수 있다."""
        tracked = self in ctk.ScalingTracker.window_dpi_scaling_dict
        return ctk.ScalingTracker.get_window_scaling(self) if tracked else 1

    def show(self, width: int | None = None, height: int | None = None) -> None:
        """부모 가운데에 띄운다. 크기는 화면 배율에 맞춘다."""
        self.update_idletasks()
        scale = self.scale()
        w = int(width * scale) if width else self.winfo_reqwidth()
        h = int(height * scale) if height else self.winfo_reqheight()
        owner = self.owner.winfo_toplevel()
        x = owner.winfo_rootx() + (owner.winfo_width() - w) // 2
        y = owner.winfo_rooty() + (owner.winfo_height() - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.deiconify()

    def _on_map(self, event) -> None:
        if event.widget is self:
            try:
                self.grab_set()
            except tk.TclError:   # 다른 창이 잡고 있으면 모달 없이 둔다
                pass
            self.focus_set()

    # 창이 다른 배율의 화면으로 옮겨질 때 customtkinter가 부른다
    def block_update_dimensions_event(self) -> None:
        pass

    def unblock_update_dimensions_event(self) -> None:
        pass

    def destroy(self) -> None:
        owner = self.owner
        super().destroy()
        # 겹친 모달 창을 닫으면 아래 창이 다시 잡는다
        try:
            if isinstance(owner, _Window) and owner.winfo_exists() and owner.winfo_viewable():
                owner.grab_set()
        except tk.TclError:
            pass


def _run(dialog: _Window, on_ready: Callable | None) -> None:
    if on_ready is not None:
        dialog.after(10, lambda: on_ready(dialog))
    dialog.wait_window()


# ---------- 작은 대화상자 ----------
class _AskText(_Window):
    def __init__(self, owner, prompt: str, initial: str):
        super().__init__(owner, TITLE)
        self.resizable(False, False)
        self.result: str | None = None
        ctk.CTkLabel(self, text=prompt, font=_font(13), text_color=C_TEXT).pack(anchor="w", padx=16, pady=(14, 4))
        self.entry = ctk.CTkEntry(self, width=300, height=32, font=_font(13))
        self.entry.pack(padx=16)
        self.entry.insert(0, initial)
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(anchor="e", padx=16, pady=(12, 14))
        _button(row, "확인", self.ok, 72, primary=True).pack(side="left", padx=(0, 6))
        _button(row, "취소", self.destroy, 72).pack(side="left")
        self.bind("<Return>", lambda e: self.ok())
        self.bind("<Escape>", lambda e: self.destroy())
        self.show()
        self.entry.focus_set()
        self.entry.select_range(0, "end")

    def ok(self) -> None:
        self.result = self.entry.get()
        self.destroy()


def ask_text(owner, prompt: str, initial: str = "", on_ready: Callable | None = None) -> str | None:
    """입력값. 취소하면 None."""
    dialog = _AskText(owner, prompt, initial)
    _run(dialog, on_ready)
    return dialog.result


class _ImportGuide(_Window):
    def __init__(self, owner, save_template: Callable[[], None]):
        super().__init__(owner, IMPORT_TITLE)
        self.resizable(False, False)
        self.result = False
        ctk.CTkLabel(self, text=GUIDE_TEXT, font=_font(13), text_color=C_TEXT, justify="left",
                     wraplength=440).pack(anchor="w", padx=16, pady=(14, 8))
        table = tk.Frame(self, bg=C_BORDER)
        table.pack(anchor="w", padx=16)
        for r, row in enumerate(GUIDE_EXAMPLE):
            for c, text in enumerate(row):
                tk.Label(table, text=text, bg=C_SOFT if r == 0 else C_CARD, fg=C_TEXT, anchor="w",
                         font=(FONT, 10, "bold" if r == 0 else "normal"), padx=8, pady=3,
                         width=6 if c == 0 else 16).grid(row=r, column=c, padx=1, pady=1, sticky="nsew")
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(anchor="e", padx=16, pady=(14, 14))
        _button(row, "양식 저장", save_template, 84).pack(side="left", padx=(0, 6))
        _button(row, "파일 고르기", self.pick, 92, primary=True).pack(side="left", padx=(0, 6))
        _button(row, "취소", self.destroy, 72).pack(side="left")
        self.bind("<Escape>", lambda e: self.destroy())
        self.show()

    def pick(self) -> None:
        self.result = True
        self.destroy()


def show_import_guide(owner, save_template: Callable[[], None], on_ready: Callable | None = None) -> bool:
    """작성 안내. [파일 고르기]면 True."""
    dialog = _ImportGuide(owner, save_template)
    _run(dialog, on_ready)
    return dialog.result


class _ImportMode(_Window):
    def __init__(self, owner, added: int):
        super().__init__(owner, IMPORT_TITLE)
        self.resizable(False, False)
        self.result: str | None = None
        self.var = tk.StringVar(value="add")
        ctk.CTkLabel(self, text=f"엑셀에 새 기관 {added}곳이 있습니다.", font=_font(13, "bold"),
                     text_color=C_TEXT).pack(anchor="w", padx=16, pady=(14, 8))
        for value, text in (("add", "새 기관만 추가"), ("replace", "전체 바꾸기 (엑셀에 없는 지역·기관은 사라집니다)")):
            ctk.CTkRadioButton(self, text=text, variable=self.var, value=value, font=_font(13), text_color=C_TEXT,
                               fg_color=C_ACCENT, hover_color=C_ACCENT_HOVER).pack(anchor="w", padx=16, pady=3)
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(anchor="e", padx=16, pady=(14, 14))
        _button(row, "확인", self.ok, 72, primary=True).pack(side="left", padx=(0, 6))
        _button(row, "취소", self.destroy, 72).pack(side="left")
        self.bind("<Return>", lambda e: self.ok())
        self.bind("<Escape>", lambda e: self.destroy())
        self.show()

    def ok(self) -> None:
        self.result = self.var.get()
        self.destroy()


def ask_import_mode(owner, added: int, on_ready: Callable | None = None) -> str | None:
    """"add"(새 기관만 추가) / "replace"(전체 바꾸기). 답하지 않고 닫으면 None."""
    dialog = _ImportMode(owner, added)
    _run(dialog, on_ready)
    return dialog.result


# ---------- 편집 창 ----------
class OrgEditorWindow(_Window):
    def __init__(self, parent, orgs: OrgData, default: OrgData, on_save: Callable[[OrgData], bool]):
        super().__init__(parent, TITLE)
        self.edit = OrgEdit(orgs)
        self.default = {region: list(names) for region, names in default.items()}
        self.on_save = on_save
        self._shown: str | None = None      # 기관 목록에 채워 둔 지역
        self._drag: dict | None = None
        self._scroll_job = None
        self._dialog: tk.Misc | None = None   # 떠 있는 안내 창(파일 대화상자의 부모)

        self.confirm = lambda question: messagebox.askyesno(TITLE, question, parent=self._owner())
        self.notify = lambda message: messagebox.showwarning(TITLE, message, parent=self._owner())
        self.ask_text = lambda prompt, initial: ask_text(self, prompt, initial)
        self.show_import_guide = self._show_import_guide
        self.ask_import_mode = lambda added: ask_import_mode(self, added)
        self.pick_xlsx = lambda: filedialog.askopenfilename(
            parent=self, title="기관현황 엑셀 파일 고르기", filetypes=[("엑셀 파일", "*.xlsx")])
        self.pick_save_path = lambda: filedialog.asksaveasfilename(
            parent=self._owner(), title="기관현황 엑셀 양식 저장", defaultextension=".xlsx",
            initialfile="기관현황 양식.xlsx", filetypes=[("엑셀 파일", "*.xlsx")])

        self._build()
        self.minsize(int(700 * self.scale()), int(540 * self.scale()))
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.bind("<Escape>", lambda e: self.cancel())
        self._refill_regions(0)
        self.show(700, 540)

    # ---------- 화면 만들기 ----------
    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        body = tk.Frame(self, bg=C_BG)
        body.grid(row=0, column=0, padx=12, pady=(12, 0), sticky="nsew")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=42, uniform="body")
        body.grid_columnconfigure(1, weight=58, uniform="body")

        # 왼쪽: 지역
        left = self._card(body, "지역")
        left.grid(row=0, column=0, padx=(0, 6), sticky="nsew")
        self.lst_regions = self._listbox(left, "browse")
        self.lst_regions.bind("<<ListboxSelect>>", lambda e: self._on_region_select())
        self.lst_regions.bind("<Double-Button-1>", lambda e: self.rename_region())
        row = self._row(left)
        _button(row, "추가", self.add_region, 44).pack(side="left", padx=(0, 4))
        _button(row, "이름 바꾸기", self.rename_region, 76).pack(side="left", padx=(0, 4))
        _button(row, "삭제", self.delete_region, 44).pack(side="left", padx=(0, 4))
        _button(row, "▲", lambda: self.move_region(-1), 28).pack(side="left", padx=(0, 4))
        _button(row, "▼", lambda: self.move_region(1), 28).pack(side="left")

        # 오른쪽: 기관·부서
        right = self._card(body, "기관·부서 (위에서부터 직제순)")
        right.grid(row=0, column=1, padx=(6, 0), sticky="nsew")
        self.lst_orgs = self._listbox(right, "extended")
        self.lst_orgs.bind("<ButtonPress-1>", self._on_press)
        self.lst_orgs.bind("<B1-Motion>", self._on_motion)
        self.lst_orgs.bind("<B1-Leave>", lambda e: "break")   # Tk의 자동 굴림은 범위를 골라 버린다
        self.lst_orgs.bind("<ButtonRelease-1>", self._on_release)
        self.lst_orgs.bind("<Double-Button-1>", lambda e: self.edit_name())
        self.lst_orgs.bind("<Delete>", lambda e: self.delete_names())
        self._drop_line = tk.Frame(self.lst_orgs, height=2, bg=C_ACCENT)
        row = self._row(right)
        _button(row, "고치기", self.edit_name, 56).pack(side="left", padx=(0, 4))
        _button(row, "삭제", self.delete_names, 44).pack(side="left", padx=(0, 4))
        _button(row, "▲", lambda: self.move_names(-1), 28).pack(side="left", padx=(0, 4))
        _button(row, "▼", lambda: self.move_names(1), 28).pack(side="left")
        self.txt_paste = ctk.CTkTextbox(right, height=64, font=_font(12), border_width=1, border_color=C_BORDER,
                                        fg_color=C_CARD, text_color=C_TEXT, wrap="none")
        self.txt_paste.pack(fill="x", padx=12, pady=(8, 0))
        row = self._row(right)
        _button(row, "추가", self.add_names, 56).pack(side="left")
        self.lbl_note = ctk.CTkLabel(row, text=PASTE_NOTE, font=_font(11), text_color=C_SUB,
                                     justify="left", anchor="w", wraplength=330)
        self.lbl_note.pack(side="left", padx=(8, 0), fill="x", expand=True)

        # 아래
        self.lbl_message = ctk.CTkLabel(self, text="", font=_font(12), text_color=C_ERROR, anchor="w", height=24)
        self.lbl_message.grid(row=1, column=0, padx=14, pady=(4, 0), sticky="ew")
        bottom = tk.Frame(self, bg=C_BG)
        bottom.grid(row=2, column=0, padx=12, pady=(2, 12), sticky="ew")
        _button(bottom, "엑셀에서 불러오기", self.import_xlsx, 120).pack(side="left", padx=(0, 6))
        _button(bottom, "기본값으로 되돌리기", self.reset_default, 130).pack(side="left")
        _button(bottom, "취소", self.cancel, 72).pack(side="right")
        _button(bottom, "저장", self.save, 72, primary=True).pack(side="right", padx=(0, 6))

    def _card(self, master, title: str) -> ctk.CTkFrame:
        card = ctk.CTkFrame(master, fg_color=C_CARD, corner_radius=12, border_width=1, border_color=C_BORDER)
        ctk.CTkLabel(card, text=title, font=_font(13, "bold"), text_color=C_TEXT).pack(anchor="w", padx=12, pady=(8, 4))
        return card

    def _listbox(self, card, mode: str) -> tk.Listbox:
        frame = tk.Frame(card, bg=C_CARD)
        frame.pack(fill="both", expand=True, padx=12)
        lst = tk.Listbox(frame, selectmode=mode, exportselection=False, activestyle="none", font=(FONT, 10),
                         relief="flat", borderwidth=0, highlightthickness=1, highlightbackground=C_BORDER,
                         highlightcolor=C_ACCENT, fg=C_TEXT,
                         selectbackground=C_ACCENT, selectforeground="#FFFFFF")
        bar = tk.Scrollbar(frame, orient="vertical", command=lst.yview)
        lst.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        lst.pack(side="left", fill="both", expand=True)
        return lst

    def _row(self, card) -> ctk.CTkFrame:
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(8, 10))
        return row

    def _owner(self) -> tk.Misc:
        return self._dialog if self._dialog is not None and self._dialog.winfo_exists() else self

    # ---------- 목록 채우기 ----------
    def _region(self) -> str | None:
        sel = self.lst_regions.curselection()
        regions = list(self.edit.orgs)
        return regions[sel[0]] if sel and sel[0] < len(regions) else None

    def _selected(self) -> list[int]:
        return list(self.lst_orgs.curselection())

    def say(self, text: str) -> None:
        self.lbl_message.configure(text=text)

    def _refill_regions(self, select: int) -> None:
        self.lst_regions.delete(0, "end")
        for region in self.edit.orgs:
            self.lst_regions.insert("end", region)
        if self.edit.orgs:
            i = max(0, min(select, len(self.edit.orgs) - 1))
            self.lst_regions.selection_set(i)
            self.lst_regions.activate(i)
            self.lst_regions.see(i)
        self._refill_orgs(None)

    def _on_region_select(self) -> None:
        if self._region() != self._shown:
            self._refill_orgs(None)

    def _refill_orgs(self, select: list[int] | None) -> None:
        region = self._region()
        top = self.lst_orgs.nearest(0) if region == self._shown and self.lst_orgs.size() else 0   # 같은 지역이면 보던 위치 유지
        self._shown = region
        self.lst_orgs.delete(0, "end")
        for name in self.edit.orgs.get(region, []) if region is not None else []:
            self.lst_orgs.insert("end", display_name(name))
        for i in select or []:
            if 0 <= i < self.lst_orgs.size():
                self.lst_orgs.selection_set(i)
        if select:
            self._set_anchor(select[0], select[-1])
            self.lst_orgs.activate(select[0])
        self.lst_orgs.yview(max(0, min(top, self.lst_orgs.size() - 1)))

    def _ensure_visible(self, first: int, last: int) -> None:
        """first~last 줄이 화면 밖일 때만 최소한으로 스크롤한다. 화면보다 길면 first를 맨 위에 둔다."""
        lst = self.lst_orgs
        lst.update_idletasks()
        top = lst.nearest(0)
        bbox = lst.bbox(top)
        rows = max(1, lst.winfo_height() // bbox[3]) if bbox else 1
        if first < top or last - first >= rows:
            lst.yview(first)
        elif last >= top + rows:
            lst.yview(last - rows + 1)

    # ---------- 지역 ----------
    def add_region(self) -> None:
        name = self.ask_text("새 지역 이름", "")
        if name is None:
            return
        message = self.edit.add_region(name)
        self.say(message)
        if not message:
            self._refill_regions(len(self.edit.orgs) - 1)

    def rename_region(self) -> None:
        region = self._region()
        if region is None:
            return
        name = self.ask_text("지역 이름", region)
        if name is None:
            return
        i = list(self.edit.orgs).index(region)
        message = self.edit.rename_region(region, name)
        self.say(message)
        if not message:
            self._refill_regions(i)

    def delete_region(self) -> None:
        region = self._region()
        if region is None:
            return
        count = len(self.edit.orgs[region])
        if count and not self.confirm(f"'{region}' 지역과 기관 {count}곳을 지웁니다. 계속할까요?"):
            return
        self.say("")
        i = list(self.edit.orgs).index(region)
        self.edit.delete_region(region)
        self._refill_regions(i)

    def move_region(self, delta: int) -> None:
        region = self._region()
        if region is not None and self.edit.move_region(region, delta):
            self._refill_regions(list(self.edit.orgs).index(region))

    # ---------- 기관·부서 ----------
    def add_names(self) -> None:
        region = self._region()
        if region is None:
            self.say("먼저 지역을 고르세요.")
            return
        added, skipped = self.edit.add_names(region, self.txt_paste.get("1.0", "end"), self._selected())
        self.txt_paste.delete("1.0", "end")
        self.say(f"이미 있는 기관 {skipped}곳은 건너뛰었습니다." if skipped else "")
        if added:
            self._refill_orgs(added)
            self._ensure_visible(added[0], added[-1])   # 새로 넣은 줄이 보이게

    def edit_name(self) -> None:
        region = self._region()
        sel = self._selected()
        if region is None or len(sel) != 1:
            self.say("고칠 기관을 하나만 고르세요.")
            return
        name = self.ask_text("기관 이름", self.edit.orgs[region][sel[0]])
        if name is None:
            return
        message = self.edit.edit_name(region, sel[0], name)
        self.say(message)
        if not message:
            self._refill_orgs(sel)

    def delete_names(self) -> None:
        region = self._region()
        sel = self._selected()
        if region is None or not sel:
            return
        self.say("")
        self._refill_orgs(self.edit.delete_names(region, sel))

    def move_names(self, delta: int) -> None:
        region = self._region()
        sel = self._selected()
        if region is None or not sel:
            return
        moved = self.edit.move_names(region, sel, delta)
        if moved != sel:
            self._refill_orgs(moved)
            self._ensure_visible(moved[0], moved[-1])

    def move_names_to(self, target: int) -> None:
        region = self._region()
        sel = self._selected()
        if region is None or not sel:
            return
        moved = self.edit.move_names_to(region, sel, target)
        self._refill_orgs(moved)
        self._ensure_visible(moved[0], moved[-1])

    # ---------- 끌어 옮기기 ----------
    # 끌기는 옮기기에만 쓴다. 여러 줄 고르기는 Shift·Ctrl 클릭으로 한다.
    def _set_anchor(self, anchor: int, end: int) -> None:
        """코드로 고른 뒤에도 Shift 클릭이 이어지게 한다. Tk는 마지막으로 늘린 줄을 따로 기억한다."""
        self.lst_orgs.selection_anchor(anchor)
        self.lst_orgs.tk.call("set", "::tk::Priv(listboxPrev)", end)

    def _on_press(self, event):
        self._drag = None
        lst = self.lst_orgs
        i = lst.nearest(event.y)
        bbox = lst.bbox(i) if i >= 0 else None
        if bbox is None or event.y >= bbox[1] + bbox[3] or event.state & (_SHIFT | _CONTROL):
            return None
        self._drag = {"index": i, "y0": event.y, "y": event.y, "moved": False}
        if lst.selection_includes(i):   # 고른 줄을 누르면 선택을 유지하고 끌기를 기다린다
            lst.focus_set()
            return "break"
        return None   # 안 고른 줄은 Tk가 그 줄만 고른 뒤 바로 끌 수 있다

    def _on_motion(self, event):
        if self._drag is None:
            return "break"   # Tk의 끌어서 범위 고르기를 막는다
        self._drag["y"] = event.y
        if not self._drag["moved"] and abs(event.y - self._drag["y0"]) < _DRAG_START:
            return "break"
        self._drag["moved"] = True
        self._show_drop_line(event.y)
        if self._scroll_job is None:
            self._autoscroll()
        return "break"

    def _on_release(self, event):
        drag, self._drag = self._drag, None
        self._stop_drag_feedback()
        if drag is None:
            return None
        if drag["moved"]:
            self.move_names_to(self._drop_index(event.y))
        else:   # 끌지 않고 놓았으면 그 줄만 고른다
            lst = self.lst_orgs
            lst.selection_clear(0, "end")
            lst.selection_set(drag["index"])
            self._set_anchor(drag["index"], drag["index"])
            lst.activate(drag["index"])
        return "break"

    def _drop_index(self, y: int) -> int:
        """y에 놓으면 끼울 자리(0..줄 수). 줄의 아래 절반이면 그 줄 다음이다."""
        lst = self.lst_orgs
        if lst.size() == 0:
            return 0
        i = lst.nearest(y)
        bbox = lst.bbox(i)
        return i + 1 if bbox and y >= bbox[1] + bbox[3] / 2 else i

    def _show_drop_line(self, y: int) -> None:
        lst = self.lst_orgs
        target = self._drop_index(y)
        above = lst.bbox(target) if target < lst.size() else None
        below = lst.bbox(target - 1) if target > 0 else None
        if above:
            line_y = above[1] - 1
        elif below:
            line_y = below[1] + below[3]
        else:
            self._drop_line.place_forget()
            return
        self._drop_line.place(x=0, y=max(0, line_y - 1), relwidth=1)
        self._drop_line.lift()

    def _autoscroll(self) -> None:
        """끌면서 목록 위·아래로 나가면 그쪽으로 굴린다."""
        self._scroll_job = None
        if self._drag is None:
            return
        y = self._drag["y"]
        if y < 0:
            self.lst_orgs.yview_scroll(-1, "units")
        elif y > self.lst_orgs.winfo_height():
            self.lst_orgs.yview_scroll(1, "units")
        else:
            return
        self._show_drop_line(y)
        self._scroll_job = self.after(_SCROLL_MS, self._autoscroll)

    def _stop_drag_feedback(self) -> None:
        if self._scroll_job is not None:
            self.after_cancel(self._scroll_job)
            self._scroll_job = None
        self._drop_line.place_forget()

    # ---------- 전체 ----------
    def _show_import_guide(self) -> bool:
        def ready(dialog):
            self._dialog = dialog
        try:
            return show_import_guide(self, self.save_template, on_ready=ready)
        finally:
            self._dialog = None

    def import_xlsx(self) -> None:
        if not self.show_import_guide():
            return
        path = self.pick_xlsx()
        if not path:
            return
        try:
            loaded = read_xlsx(path)
        except AppError as e:
            self.notify(str(e))
            return
        added = len(missing(loaded, self.edit.orgs))
        choice = self.ask_import_mode(added)
        if choice == "add":
            viewed = self._region()
            self.edit.orgs = merge(self.edit.orgs, loaded, None)
            regions = list(self.edit.orgs)
            self._refill_regions(regions.index(viewed) if viewed in regions else 0)
            self.say(f"새 기관 {added}곳을 추가했습니다.")
        elif choice == "replace":
            self.say("")
            self.edit = OrgEdit(loaded)
            self._refill_regions(0)

    def save_template(self) -> None:
        """편집 중인 직제를 채운 엑셀 양식을 저장한다."""
        path = self.pick_save_path()
        if not path:
            return
        try:
            write_xlsx(path, self.edit.orgs or TEMPLATE_EXAMPLE)
        except AppError as e:
            self.notify(str(e))

    def reset_default(self) -> None:
        if not self.confirm("기본 직제로 되돌립니다. 저장해야 반영됩니다. 계속할까요?"):
            return
        self.say("")
        self.edit = OrgEdit(self.default)
        self._refill_regions(0)

    def save(self) -> None:
        if not self.edit.orgs:
            self.notify(NO_REGION)
            return
        if self.on_save({region: list(names) for region, names in self.edit.orgs.items()}):
            self.destroy()

    def cancel(self) -> None:
        self.destroy()

    def destroy(self) -> None:
        if self._scroll_job is not None:
            try:
                self.after_cancel(self._scroll_job)
            except tk.TclError:
                pass
        super().destroy()
