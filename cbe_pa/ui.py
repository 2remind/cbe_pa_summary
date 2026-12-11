"""화면(설계 10·11절). 구성과 문구는 v2.2.1과 같고, 한글 창 관련 안내가 빠졌다."""

from __future__ import annotations

import os
import queue
import sys
import threading
import tkinter as tk
import traceback
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import __version__
from .agencies import table_from_orgs
from .classify import Summary
from .errors import AppError
from .org_editor import OrgEditorWindow
from .org_update_dialog import TITLE as UPDATE_TITLE, ask_update
from .orgdata import OrgData, read_default
from .orgstore import OrgStore, apply_update, pending_update
from .paths import bundled_orgs, orgs_file, settings_file
from .pipeline import output_path, prepare, save
from .settings import Settings, load_settings, save_settings

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
except Exception:          # 끌어다 놓기 없이도 동작한다
    DND_FILES = None
    TkinterDnD = None

APP_NAME = "충북교육청 지방공무원 인사발령 도우미"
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

STATUS_READY = "인사발령서를 선택하고 지역을 고른 뒤 [정리 시작]을 눌러주세요."
STATUS_STEPS = {
    "notice": "인사발령서를 읽고 있습니다...",
    "classify": "인사발령을 분류·정렬하고 있습니다...",
}
POLL_MS = 100
UPDATE_CHECK_MS = 200   # 창이 뜬 뒤에 직제 업데이트를 묻는다


def finish_message(summary: Summary, out_path: Path) -> str:
    """완료 안내 문구. 확인 필요 줄과 기관현황에 없는 기관을 덧붙인다."""
    parts = [f"'{Path(out_path).name}' 파일을 저장했습니다."]
    if summary.check_count:
        lines = [f"확인 필요 {summary.check_count}건 (노란색 줄)"]
        lines += [f"- {reason}: {n}건" for reason, n in summary.check_reasons.items()]
        parts.append("\n".join(lines))
    if summary.missing_agencies:
        parts.append(f"기관현황에 없는 기관: {', '.join(summary.missing_agencies)}\n"
                     "[기관현황 편집]에서 추가한 뒤 다시 정리해 주세요.")
    return "\n\n".join(parts)


_Base = (ctk.CTk, TkinterDnD.DnDWrapper) if TkinterDnD is not None else (ctk.CTk,)


class App(*_Base):
    def __init__(self, store: OrgStore):
        super().__init__()
        self._dnd = False
        if TkinterDnD is not None:
            try:
                self.TkdndVersion = TkinterDnD._require(self)
                self._dnd = True
            except Exception:
                pass

        self.title(f"{APP_NAME} v{__version__}")
        self.geometry("780x620")
        self.resizable(False, False)
        self.configure(fg_color=C_BG)

        self.store = store
        self.orgs: OrgData = self._load_orgs()
        self.regions = list(self.orgs)
        self.hwp_path = ""
        self._loading = True
        self._events: queue.Queue = queue.Queue()
        self._busy = False
        self._editor: OrgEditorWindow | None = None

        saved = load_settings(settings_file())
        self.var_region = tk.StringVar(value=saved.region)
        self.var_save_mode = tk.StringVar(value=saved.save_mode)

        self.build_ui()
        self._select_region()
        if self._dnd:
            self.register_drop_targets(self)

        self._loading = False
        for v in (self.var_region, self.var_save_mode):
            v.trace_add("write", lambda *a: self.persist())

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self._poll_id = self.after(POLL_MS, self._poll)
        self._update_id = self.after(UPDATE_CHECK_MS, self.check_update)

    # ---------- 화면 만들기 ----------
    def build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self, text=APP_NAME, font=ctk.CTkFont(FONT, 24, "bold"),
                     text_color=C_TEXT).grid(row=0, column=0, padx=28, pady=(22, 0), sticky="w")
        ctk.CTkLabel(self, text="충북교육청 인사발령서에서 선택한 지역의 전입·전출을 정리해 엑셀로 저장합니다.",
                     font=ctk.CTkFont(FONT, 13), text_color=C_SUB).grid(row=1, column=0, padx=28, pady=(2, 14), sticky="w")

        mid = ctk.CTkFrame(self, fg_color="transparent")
        mid.grid(row=2, column=0, padx=28, sticky="ew")
        mid.grid_columnconfigure(0, weight=3, uniform="mid")
        mid.grid_columnconfigure(1, weight=2, uniform="mid")

        # 왼쪽: 끌어다 놓기 영역
        drop = ctk.CTkFrame(mid, fg_color=C_CARD, corner_radius=14, border_width=2, border_color=C_ACCENT)
        drop.grid(row=0, column=0, padx=(0, 10), sticky="nsew")
        ctk.CTkLabel(drop, text="📄", font=ctk.CTkFont(FONT, 38)).pack(pady=(22, 0))
        ctk.CTkLabel(drop, text="충북교육청 인사발령서를\n여기로 끌어다 놓으세요",
                     font=ctk.CTkFont(FONT, 15, "bold"), text_color=C_TEXT).pack(pady=(4, 2))
        ctk.CTkLabel(drop, text="(hwp, hwpx)", font=ctk.CTkFont(FONT, 12), text_color=C_SUB).pack()
        ctk.CTkButton(drop, text="인사발령서 선택", width=170, height=36, corner_radius=10,
                      font=ctk.CTkFont(FONT, 14, "bold"), fg_color=C_ACCENT, hover_color=C_ACCENT_HOVER,
                      command=self.pick_file).pack(pady=(14, 8))
        self.lbl_file = ctk.CTkLabel(drop, text="선택된 파일 없음", font=ctk.CTkFont(FONT, 12),
                                     text_color=C_SUB, wraplength=330)
        self.lbl_file.pack(pady=(0, 18), padx=12)

        # 오른쪽: 지역
        side = ctk.CTkFrame(mid, fg_color=C_CARD, corner_radius=14, border_width=1, border_color=C_BORDER)
        side.grid(row=0, column=1, padx=(10, 0), sticky="nsew")
        ctk.CTkLabel(side, text="지역 선택", font=ctk.CTkFont(FONT, 14, "bold"),
                     text_color=C_TEXT).pack(anchor="w", padx=18, pady=(20, 6))
        row = ctk.CTkFrame(side, fg_color="transparent")
        row.pack(fill="x", padx=18)
        self.menu_region = ctk.CTkOptionMenu(row, values=self.regions or [""], variable=self.var_region, height=36,
                                             font=ctk.CTkFont(FONT, 14), dropdown_font=ctk.CTkFont(FONT, 14),
                                             fg_color=C_SOFT, button_color=C_ACCENT, button_hover_color=C_ACCENT_HOVER,
                                             text_color=C_TEXT)
        self.menu_region.pack(side="left", fill="x", expand=True)
        self.btn_edit = ctk.CTkButton(side, text="기관현황 편집", height=34, corner_radius=10,
                                      font=ctk.CTkFont(FONT, 13, "bold"), fg_color=C_SOFT,
                                      hover_color=C_SOFT_HOVER, text_color=C_TEXT, command=self.open_editor)
        self.btn_edit.pack(fill="x", padx=18, pady=(10, 18))

        # 옵션
        opt = ctk.CTkFrame(self, fg_color=C_CARD, corner_radius=14, border_width=1, border_color=C_BORDER)
        opt.grid(row=3, column=0, padx=28, pady=(14, 0), sticky="ew")
        ctk.CTkLabel(opt, text="옵션", font=ctk.CTkFont(FONT, 14, "bold"),
                     text_color=C_TEXT).grid(row=0, column=0, columnspan=3, padx=18, pady=(14, 6), sticky="w")
        ctk.CTkLabel(opt, text="결과물 저장 위치", font=ctk.CTkFont(FONT, 13, "bold"),
                     text_color=C_TEXT).grid(row=1, column=0, columnspan=3, padx=18, pady=(0, 4), sticky="w")
        ctk.CTkRadioButton(opt, text="충북교육청 인사발령서가 있는 폴더", variable=self.var_save_mode, value="same",
                           font=ctk.CTkFont(FONT, 13), text_color=C_TEXT,
                           fg_color=C_ACCENT, hover_color=C_ACCENT_HOVER).grid(row=2, column=0, columnspan=3, padx=18, pady=3, sticky="w")
        ctk.CTkRadioButton(opt, text="직접 선택하여 저장 ([정리 시작]을 누르면 저장할 폴더를 묻습니다)",
                           variable=self.var_save_mode, value="ask", font=ctk.CTkFont(FONT, 13), text_color=C_TEXT,
                           fg_color=C_ACCENT, hover_color=C_ACCENT_HOVER).grid(row=3, column=0, columnspan=3, padx=18, pady=(3, 14), sticky="w")

        # 실행
        self.btn_run = ctk.CTkButton(self, text="정리 시작", height=48, corner_radius=12,
                                     font=ctk.CTkFont(FONT, 17, "bold"), fg_color=C_ACCENT,
                                     hover_color=C_ACCENT_HOVER, command=self.start)
        self.btn_run.grid(row=4, column=0, padx=28, pady=(16, 6), sticky="ew")
        self.lbl_status = ctk.CTkLabel(self, text=STATUS_READY, font=ctk.CTkFont(FONT, 12), text_color=C_SUB)
        self.lbl_status.grid(row=5, column=0, padx=28, pady=(0, 10))

    # ---------- 끌어다 놓기 ----------
    def register_drop_targets(self, widget) -> None:
        """창 안 어디에 놓아도 받도록 모든 위젯에 등록한다."""
        try:
            widget.drop_target_register(DND_FILES)
            widget.dnd_bind("<<Drop>>", self.on_drop)
        except Exception:
            pass
        for child in widget.winfo_children():
            self.register_drop_targets(child)

    def on_drop(self, event) -> None:
        try:
            files = self.tk.splitlist(event.data)
        except Exception:
            files = [event.data]
        for f in files:
            if str(f).lower().endswith((".hwp", ".hwpx")):
                self.set_hwp(str(f))
                return
        messagebox.showwarning("파일 형식 확인", "한글 파일(hwp, hwpx)만 사용할 수 있습니다.", parent=self)

    # ---------- 단추 동작 ----------
    def set_hwp(self, path: str) -> None:
        self.hwp_path = str(path)
        self.lbl_file.configure(text=os.path.basename(self.hwp_path), text_color=C_TEXT)
        self.set_status("인사발령서가 선택되었습니다. 지역을 확인하고 [정리 시작]을 눌러주세요.")

    def pick_file(self) -> None:
        path = filedialog.askopenfilename(parent=self, title="충북교육청 인사발령서 파일 선택",
                                          filetypes=[("한글 파일", "*.hwp *.hwpx"), ("모든 파일", "*.*")])
        if path:
            self.set_hwp(path)

    # ---------- 직제 ----------
    def _load_orgs(self) -> OrgData:
        """저장한 직제. 파일을 읽지 못하면 알리고 기본 직제를 쓴다(파일은 그대로 둔다)."""
        try:
            return self.store.load()
        except AppError as e:
            messagebox.showerror(e.title, f"{e}\n\n기본 기관현황을 사용합니다.", parent=self)
            return {region: list(names) for region, names in self.store.default.items()}

    def _select_region(self) -> None:
        """고른 지역이 직제에 없으면 첫 지역을 고른다."""
        if self.var_region.get() not in self.regions:
            self.var_region.set(self.regions[0] if self.regions else "")

    def reload_regions(self) -> None:
        self.orgs = self._load_orgs()
        self.regions = list(self.orgs)
        self.menu_region.configure(values=self.regions or [""])
        self._select_region()

    def open_editor(self) -> None:
        """정리 중이 아니면 편집 창을 연다. 창은 모달이라 하나만 뜬다."""
        if self._busy:
            return
        self._editor = OrgEditorWindow(self, self.orgs, self.store.default, self.save_orgs)

    def save_orgs(self, orgs: OrgData) -> bool:
        """편집 창의 [저장]. 바꾸기 전 백업을 남기고 저장한다. 실패하면 알리고 False(창 유지)."""
        parent = self._editor if self._editor is not None and self._editor.winfo_exists() else self
        try:
            self.store.backup()   # 백업을 못 남기면 저장하지 않는다
            moved = self.store.save(orgs)
        except AppError as e:
            messagebox.showerror(e.title, str(e), parent=parent)
            return False
        if moved:
            messagebox.showinfo("기관현황 저장",
                                f"읽지 못한 기관현황 파일은 다음 이름으로 옮겨 두었습니다.\n{moved}", parent=parent)
        self.reload_regions()
        return True

    def check_update(self) -> None:
        """저장한 직제의 바탕이 된 기본 직제가 바뀌었으면 어떻게 반영할지 묻는다."""
        if self._editor is not None and self._editor.winfo_exists():
            # 편집 창은 열 때의 직제를 저장하므로, 지금 반영하면 저장할 때 새 기관이 지워진다
            self._update_id = self.after(UPDATE_CHECK_MS, self.check_update)
            return
        info = pending_update(self.store)
        if info is None:
            return
        choice = ask_update(self, info)
        if choice == "later":   # 창이 닫히며 프로그램이 끝난 때도 여기다
            return
        try:
            apply_update(self.store, choice)
        except AppError as e:
            messagebox.showerror(e.title, str(e), parent=self)
            return
        self.reload_regions()
        if choice == "add" and info.added:
            messagebox.showinfo(UPDATE_TITLE, f"새 기관 {len(info.added)}곳을 추가했습니다.", parent=self)

    def set_status(self, text: str) -> None:
        self.lbl_status.configure(text=text)

    def persist(self) -> None:
        if self._loading:
            return
        save_settings(settings_file(), Settings(self.var_region.get(), self.var_save_mode.get()))

    def on_close(self) -> None:
        self.persist()
        self.destroy()

    def destroy(self) -> None:
        for job in (self._poll_id, self._update_id):
            try:
                self.after_cancel(job)
            except Exception:
                pass
        super().destroy()

    # ---------- 백그라운드 작업 결과 받기 ----------
    def _poll(self) -> None:
        while True:
            try:
                handler, args = self._events.get_nowait()
            except queue.Empty:
                break
            handler(*args)
        self._poll_id = self.after(POLL_MS, self._poll)

    def _post(self, handler, *args) -> None:
        """다른 스레드에서 화면 스레드로 일을 넘긴다."""
        self._events.put((handler, args))

    # ---------- 정리 실행 ----------
    def start(self) -> None:
        if self._busy:
            return
        if not self.hwp_path or not os.path.exists(self.hwp_path):
            messagebox.showwarning("인사발령서 선택", "충북교육청 인사발령서 파일을 먼저 선택해주세요.", parent=self)
            return
        notice = Path(self.hwp_path)
        if self.var_save_mode.get() == "ask":
            chosen = filedialog.askdirectory(parent=self, title="결과물을 저장할 폴더 선택", initialdir=str(notice.parent))
            if not chosen:
                self.set_status("저장할 폴더를 선택하지 않아 작업을 취소했습니다.")
                return
            out_dir = Path(chosen)
        else:
            out_dir = notice.parent

        region = self.var_region.get()
        table = table_from_orgs(self.orgs)
        self._busy = True
        self.btn_run.configure(state="disabled", text="처리 중입니다...")

        def work():
            try:
                summary = prepare(notice, region, table,
                                  progress=lambda step: self._post(self.set_status, STATUS_STEPS[step]))
                self._post(self._finish, summary, out_dir)
            except AppError as e:
                self._post(self._fail, e.title, str(e))
            except Exception as e:
                traceback.print_exc()
                self._post(self._fail, "프로그램 오류", f"데이터 분석 또는 엑셀 생성 중 오류가 발생했습니다.\n\n원인: {e}")

        threading.Thread(target=work, daemon=True).start()

    def _done(self) -> None:
        self._busy = False
        self.btn_run.configure(state="normal", text="정리 시작")

    def _fail(self, title: str, message: str) -> None:
        self._done()
        self.set_status("오류가 발생했습니다.")
        messagebox.showerror(title, message, parent=self)

    def _finish(self, summary: Summary, out_dir: Path) -> None:
        self._done()
        out_path = output_path(summary, out_dir)
        if out_path.exists() and not messagebox.askyesno(
                "덮어쓰기 확인", f"같은 이름의 파일이 이미 있습니다.\n덮어쓰시겠습니까?\n\n{out_path}", parent=self):
            self.set_status("저장을 취소했습니다.")
            return
        try:
            save(summary, out_path)
        except AppError as e:
            self._fail(e.title, str(e))
            return
        except Exception as e:
            traceback.print_exc()
            self._fail("프로그램 오류", f"데이터 분석 또는 엑셀 생성 중 오류가 발생했습니다.\n\n원인: {e}")
            return
        self.last_output = out_path
        self.set_status(f"완료! '{out_path.name}' 파일을 저장했습니다.")
        try:
            os.startfile(out_path)
        except Exception as e:
            messagebox.showwarning("파일 열기 실패", f"저장은 완료되었지만 자동으로 여는 데 실패했습니다.\n{out_path}\n{e}", parent=self)
        if summary.check_count or summary.missing_agencies:
            messagebox.showinfo("정리 완료", finish_message(summary, out_path), parent=self)


def main() -> None:
    try:
        store = OrgStore(orgs_file(), read_default(bundled_orgs()))
    except AppError as e:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(e.title, f"{e}\n\n프로그램을 종료합니다. 다시 설치해 주세요.")
        sys.exit()
    ctk.set_appearance_mode("light")
    App(store).mainloop()
