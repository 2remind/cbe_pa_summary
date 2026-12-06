"""화면(설계 10·11절). 구성과 문구는 v2.2.1과 같고, 한글 창 관련 안내가 빠졌다."""

from __future__ import annotations

import os
import queue
import sys
import threading
import tkinter as tk
import traceback
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import __version__
from .agencies import load_agency_table
from .classify import Summary
from .errors import AppError
from .agency_sync import sync_agency_file
from .paths import agency_file, is_packaged, settings_file
from .pipeline import output_path, prepare, save
from .settings import Settings, load_settings, save_settings
from .updater import check_update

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
    "agency": "기관현황.xlsx를 읽고 있습니다...",
    "notice": "인사발령서를 읽고 있습니다...",
    "classify": "인사발령을 분류·정렬하고 있습니다...",
}
POLL_MS = 100


def finish_message(summary: Summary, out_path: Path) -> str:
    """완료 안내 문구. 확인 필요 줄과 기관현황에 없는 기관을 덧붙인다."""
    parts = [f"'{Path(out_path).name}' 파일을 저장했습니다."]
    if summary.check_count:
        lines = [f"확인 필요 {summary.check_count}건 (노란색 줄)"]
        lines += [f"- {reason}: {n}건" for reason, n in summary.check_reasons.items()]
        parts.append("\n".join(lines))
    if summary.missing_agencies:
        parts.append(f"기관현황에 없는 기관: {', '.join(summary.missing_agencies)}\n"
                     "기관현황.xlsx에 추가한 뒤 다시 정리해 주세요.")
    return "\n\n".join(parts)


def update_message(current: str, latest: str, notes: str) -> str:
    msg = f"새 버전이 나왔습니다.\n\n현재 버전: {current}\n최신 버전: {latest}\n"
    if notes:
        msg += f"\n[변경 내용]\n{notes}\n"
    return msg + "\n지금 다운로드 페이지를 여시겠습니까?\n(예를 누르면 프로그램이 종료됩니다.)"


_Base = (ctk.CTk, TkinterDnD.DnDWrapper) if TkinterDnD is not None else (ctk.CTk,)


class App(*_Base):
    def __init__(self, regions: list[str]):
        super().__init__()
        self._dnd = False
        if TkinterDnD is not None:
            try:
                self.TkdndVersion = TkinterDnD._require(self)
                self._dnd = True
            except Exception:
                pass

        self.title(f"{APP_NAME} v{__version__}")
        self.geometry("780x660")
        self.resizable(False, False)
        self.configure(fg_color=C_BG)

        self.regions = list(regions)
        self.hwp_path = ""
        self._loading = True
        self._events: queue.Queue = queue.Queue()
        self._busy = False

        saved = load_settings(settings_file())
        region0 = saved.region if saved.region in self.regions else (self.regions[0] if self.regions else "")
        self.var_region = tk.StringVar(value=region0)
        self.var_remember = tk.BooleanVar(value=saved.remember)
        self.var_save_mode = tk.StringVar(value=saved.save_mode)

        self.build_ui()
        if self._dnd:
            self.register_drop_targets(self)

        self._loading = False
        for v in (self.var_region, self.var_remember, self.var_save_mode):
            v.trace_add("write", lambda *a: self.persist())

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self._poll_id = self.after(POLL_MS, self._poll)
        self._update_id = self.after(600, self._start_update_check)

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

        # 오른쪽: 지역 + 기관현황 열기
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
        ctk.CTkButton(row, text="↻", width=36, height=36, corner_radius=8, font=ctk.CTkFont(FONT, 16, "bold"),
                      fg_color=C_SOFT, hover_color=C_SOFT_HOVER, text_color=C_ACCENT,
                      command=self.refresh_regions).pack(side="left", padx=(6, 0))
        ctk.CTkLabel(side, text="↻ : 기관현황.xlsx를 고친 뒤\n지역 목록 새로고침", justify="left",
                     font=ctk.CTkFont(FONT, 11), text_color=C_SUB).pack(anchor="w", padx=18, pady=(6, 0))
        ctk.CTkButton(side, text="기관현황 열기", height=36, corner_radius=10, font=ctk.CTkFont(FONT, 14, "bold"),
                      fg_color=C_SOFT, hover_color=C_SOFT_HOVER, text_color=C_ACCENT,
                      command=self.open_agency_file).pack(fill="x", padx=18, pady=(14, 0))
        ctk.CTkButton(side, text="기관현황 폴더 열기", height=36, corner_radius=10, font=ctk.CTkFont(FONT, 14, "bold"),
                      fg_color=C_SOFT, hover_color=C_SOFT_HOVER, text_color=C_ACCENT,
                      command=self.open_agency_folder).pack(fill="x", padx=18, pady=(8, 20))

        # 옵션
        opt = ctk.CTkFrame(self, fg_color=C_CARD, corner_radius=14, border_width=1, border_color=C_BORDER)
        opt.grid(row=3, column=0, padx=28, pady=(14, 0), sticky="ew")
        ctk.CTkLabel(opt, text="옵션", font=ctk.CTkFont(FONT, 14, "bold"),
                     text_color=C_TEXT).grid(row=0, column=0, columnspan=3, padx=18, pady=(14, 6), sticky="w")
        ctk.CTkCheckBox(opt, text="현재 상태 기억하기 (지역과 옵션값을 저장했다가 다음 실행 때 불러옵니다)",
                        variable=self.var_remember, font=ctk.CTkFont(FONT, 13), text_color=C_TEXT,
                        fg_color=C_ACCENT, hover_color=C_ACCENT_HOVER).grid(row=1, column=0, columnspan=3, padx=18, pady=(0, 8), sticky="w")
        ctk.CTkLabel(opt, text="결과물 저장 위치", font=ctk.CTkFont(FONT, 13, "bold"),
                     text_color=C_TEXT).grid(row=2, column=0, columnspan=3, padx=18, pady=(4, 4), sticky="w")
        ctk.CTkRadioButton(opt, text="충북교육청 인사발령서가 있는 폴더", variable=self.var_save_mode, value="same",
                           font=ctk.CTkFont(FONT, 13), text_color=C_TEXT,
                           fg_color=C_ACCENT, hover_color=C_ACCENT_HOVER).grid(row=3, column=0, columnspan=3, padx=18, pady=3, sticky="w")
        ctk.CTkRadioButton(opt, text="직접 선택하여 저장 ([정리 시작]을 누르면 저장할 폴더를 묻습니다)",
                           variable=self.var_save_mode, value="ask", font=ctk.CTkFont(FONT, 13), text_color=C_TEXT,
                           fg_color=C_ACCENT, hover_color=C_ACCENT_HOVER).grid(row=4, column=0, columnspan=3, padx=18, pady=(3, 14), sticky="w")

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

    def open_agency_file(self) -> None:
        path = agency_file()
        if not path.exists():
            messagebox.showerror("파일 없음", "기관현황.xlsx 파일이 존재하지 않습니다.\n프로그램(exe)과 같은 폴더에 넣어주세요.", parent=self)
            return
        try:
            os.startfile(path)
        except Exception as e:
            messagebox.showerror("열기 실패", f"기관현황.xlsx를 여는 데 실패했습니다.\n{e}", parent=self)

    def open_agency_folder(self) -> None:
        folder = agency_file().parent
        try:
            os.startfile(folder)
        except Exception as e:
            messagebox.showerror("열기 실패", f"기관현황.xlsx가 있는 폴더를 여는 데 실패했습니다.\n{folder}\n{e}", parent=self)

    def refresh_regions(self) -> bool:
        try:
            regions = load_agency_table(agency_file()).regions
        except AppError as e:
            messagebox.showerror(e.title, str(e), parent=self)
            return False
        self.regions = regions
        self.menu_region.configure(values=regions)
        if self.var_region.get() not in regions:
            self.var_region.set(regions[0])
        return True

    def set_status(self, text: str) -> None:
        self.lbl_status.configure(text=text)

    def persist(self) -> None:
        if self._loading:
            return
        save_settings(settings_file(), Settings(self.var_remember.get(), self.var_region.get(), self.var_save_mode.get()))

    def on_close(self) -> None:
        self.persist()
        self.destroy()

    def destroy(self) -> None:
        for attr in ("_poll_id", "_update_id"):
            try:
                self.after_cancel(getattr(self, attr))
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

    # ---------- 새 버전 확인 ----------
    def _start_update_check(self) -> None:
        if is_packaged():   # 스토어 앱은 스토어가 업데이트를 알린다
            return

        def work():
            info = check_update(__version__)
            if info is not None:
                self._post(self._show_update, info)
        threading.Thread(target=work, daemon=True).start()

    def _show_update(self, info) -> None:
        if messagebox.askyesno("업데이트 안내", update_message(__version__, info.version, info.notes), parent=self):
            if info.download_url:
                webbrowser.open(info.download_url)
            self.on_close()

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
        self._busy = True
        self.btn_run.configure(state="disabled", text="처리 중입니다...")

        def work():
            try:
                summary = prepare(notice, region, agency_file(),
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
    if is_packaged():
        from .sync_dialog import ask_overwrite
        sync_agency_file(ask=ask_overwrite)
    try:
        regions = load_agency_table(agency_file()).regions
    except AppError as e:
        root = tk.Tk()
        root.withdraw()
        if e.title == "파일 없음":
            messagebox.showerror("파일 없음", "기관현황.xlsx 파일이 없어 프로그램을 종료합니다.\n\n"
                                            "프로그램(exe)과 같은 폴더에 기관현황.xlsx를 넣고 다시 실행해주세요.")
        else:
            messagebox.showerror(e.title, f"{e}\n\n프로그램을 종료합니다.")
        sys.exit()
    ctk.set_appearance_mode("light")
    App(regions).mainloop()
