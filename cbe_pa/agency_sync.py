"""스토어 앱: 설치본에 든 기관현황.xlsx와 사용자 폴더의 기관현황.xlsx를 맞춘다.

- 사용자 폴더에 파일이 없으면 복사한다.
- 내용이 모두 같으면 바로 덮어쓴다.
- 다르면 차이를 보여 주고 덮어쓸지 묻는다. 덮어써도 이전 파일은 '기관현황_이전.xlsx'로 남긴다.
- 같은 새 버전에 대해서는 한 번만 묻는다. (새 프로그램 버전이 오면 다시 묻는다.)
"""

from __future__ import annotations

import hashlib
import shutil
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import openpyxl

from .paths import AGENCY_NAME, app_dir, data_dir, is_packaged

SEED_MARK = ".agency_seed"
BACKUP_NAME = "기관현황_이전.xlsx"


@dataclass(frozen=True)
class AgencyDiff:
    added: list[str] = field(default_factory=list)      # 새 버전에만 있는 줄
    removed: list[str] = field(default_factory=list)    # 내 파일에만 있는 줄
    reordered: bool = False                              # 줄은 같은데 순서만 다름

    @property
    def same(self) -> bool:
        return not (self.added or self.removed or self.reordered)

    def as_text(self) -> str:
        """화면에 보여 주고 메모장에 붙여넣을 설명."""
        parts: list[str] = []
        if self.added:
            parts.append(f"■ 새 버전에만 있는 줄 ({len(self.added)}줄)")
            parts += [f"  {line}" for line in self.added]
        if self.removed:
            if parts:
                parts.append("")
            parts.append(f"■ 내 파일에만 있는 줄 ({len(self.removed)}줄) - 내가 추가·수정했거나 새 버전에서 빠진 줄")
            parts += [f"  {line}" for line in self.removed]
        if self.reordered and not (self.added or self.removed):
            parts.append("■ 줄의 내용은 같고 순서만 다릅니다.")
        return "\n".join(parts)


def _read_lines(path: Path) -> list[str]:
    """모든 시트의 줄을 '시트 | 칸 | 칸' 글자로 읽는다. 지역(A열)이 빈 줄은 위 줄의 지역으로 채운다."""
    lines: list[str] = []
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        for ws in wb.worksheets:
            ws.reset_dimensions()
            first = ""
            for row in ws.iter_rows(values_only=True):
                cells = ["" if v is None else str(v).strip() for v in row]
                while cells and not cells[-1]:
                    cells.pop()
                if not cells:
                    continue
                if cells[0]:
                    first = cells[0]
                else:
                    cells[0] = first
                lines.append(f"[{ws.title}] " + " | ".join(cells))
    finally:
        wb.close()
    return lines


def diff_agency_files(mine: Path, new: Path) -> AgencyDiff:
    a, b = _read_lines(mine), _read_lines(new)
    if a == b:
        return AgencyDiff()
    ca, cb = Counter(a), Counter(b)
    added = list((cb - ca).elements())
    removed = list((ca - cb).elements())
    order_new = {line: i for i, line in enumerate(b)}
    order_mine = {line: i for i, line in enumerate(a)}
    added.sort(key=lambda x: order_new[x])
    removed.sort(key=lambda x: order_mine[x])
    return AgencyDiff(added, removed, reordered=not (added or removed))


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sync_agency_file(bundled: Path | None = None, dest_dir: Path | None = None,
                     ask: Callable[[AgencyDiff], bool] | None = None) -> None:
    """ask(diff)가 True를 돌려주면 덮어쓴다. ask가 없으면 내 파일을 유지한다."""
    if bundled is None and dest_dir is None and not is_packaged():
        return
    src = bundled or app_dir() / AGENCY_NAME
    folder = dest_dir or data_dir()
    if not src.exists():
        return
    try:
        folder.mkdir(parents=True, exist_ok=True)
        dest, mark = folder / AGENCY_NAME, folder / SEED_MARK
        new_hash = _sha(src)
        if not dest.exists():
            shutil.copy2(src, dest)
        else:
            if mark.exists() and mark.read_text(encoding="utf-8").strip() == new_hash:
                return
            try:
                diff = diff_agency_files(dest, src)
            except Exception:     # 내 파일을 읽을 수 없으면 비교할 수 없다
                diff = AgencyDiff(reordered=True)
            if diff.same:
                shutil.copy2(src, dest)
            elif ask is not None and ask(diff):
                shutil.copy2(dest, folder / BACKUP_NAME)
                shutil.copy2(src, dest)
        mark.write_text(new_hash, encoding="utf-8")
    except OSError:
        pass
