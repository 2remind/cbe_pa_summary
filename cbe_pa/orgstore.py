"""사용자 직제를 파일 하나(JSON)에 보관하고, 기본 직제가 바뀌었는지 판단한다(설계 3~4절).

파일에는 내 직제(orgs)와 그 바탕이 된 기본 직제(base)를 함께 둔다. 파일이 없으면 기본 직제를 쓴다.
"""

from __future__ import annotations

import json
import os
import shutil
from contextlib import suppress
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .errors import AppError
from .orgdata import OrgData, merge, missing, same


def _copy(orgs: OrgData) -> OrgData:
    return {region: list(names) for region, names in orgs.items()}


def _parse_orgs(value: object) -> OrgData:
    """[[지역, [이름...]], ...] 구조가 아니면 ValueError."""
    if not (isinstance(value, list) and all(
            isinstance(row, list) and len(row) == 2 and isinstance(row[0], str)
            and isinstance(row[1], list) and all(isinstance(n, str) for n in row[1])
            for row in value)):
        raise ValueError("직제 목록 형식이 아닙니다.")
    orgs = dict(value)
    if len(orgs) != len(value):
        raise ValueError("같은 지역이 두 번 있습니다.")
    return orgs


class OrgStore:
    def __init__(self, path: Path, default: OrgData):
        self.path = Path(path)
        self.default = default

    def load(self) -> OrgData:
        data = self._read_or_error()
        return _copy(self.default) if data is None else data[0]

    def baseline(self) -> OrgData | None:
        data = self._read_or_error()
        return None if data is None else data[1]

    def save(self, orgs: OrgData, baseline: OrgData | None = None) -> Path | None:
        """baseline을 생략하면 저장된 기준을 그대로 두고, 처음이면 기본 직제가 기준이다.

        내용이 망가진 파일은 옆으로 옮기고 그 경로를 돌려준다. 읽지 못하는(잠김·권한) 파일은 건드리지 않는다.
        """
        broken = False
        try:
            data = self._read()
        except OSError as e:
            raise self._save_error() from e
        except ValueError:
            data, broken = None, True
        if baseline is None:
            baseline = self.default if data is None else data[1]
        text = json.dumps({"orgs": list(orgs.items()), "base": list(baseline.items())},
                          ensure_ascii=False, indent=1)

        temp = self.path.with_name(self.path.name + ".tmp")
        moved = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp.write_text(text, encoding="utf-8")   # 쓰다가 끊겨도 이전 파일이 남는다
            if broken:
                target = self._free_name("broken")
                self.path.rename(target)
                moved = target
            os.replace(temp, self.path)
        except OSError as e:
            # 되돌리기·정리가 실패해도 아래의 안내 오류를 낸다
            if moved:
                with suppress(OSError):
                    moved.rename(self.path)
            with suppress(OSError):
                temp.unlink(missing_ok=True)
            raise self._save_error() from e
        return moved

    def backup(self) -> Path | None:
        if not self.path.exists():
            return None
        target = self._free_name("backup")
        try:
            shutil.copyfile(self.path, target)
        except OSError as e:
            raise self._save_error() from e
        return target

    def _read(self) -> tuple[OrgData, OrgData] | None:
        """(내 직제, 기준). 파일이 없으면 None. 못 열면 OSError, 내용이 망가졌으면 ValueError."""
        try:
            text = self.path.read_text(encoding="utf-8-sig")
        except FileNotFoundError:
            return None
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("직제 파일 형식이 아닙니다.")
        orgs = _parse_orgs(data.get("orgs"))
        if not orgs:   # 편집 창은 지역 없이 저장하지 않는다
            raise ValueError("직제가 비어 있습니다.")
        return orgs, _parse_orgs(data.get("base"))

    def _read_or_error(self) -> tuple[OrgData, OrgData] | None:
        try:
            return self._read()
        except (OSError, ValueError) as e:
            raise AppError("기관현황 파일 오류", f"저장한 기관현황 파일을 읽지 못했습니다.\n{self.path}") from e

    def _save_error(self) -> AppError:
        return AppError("저장 실패", f"기관현황 파일을 저장할 수 없습니다.\n{self.path}")

    def _free_name(self, kind: str) -> Path:
        """이미 있는 파일을 덮어쓰지 않는 '기관현황.종류-날짜-시각.json' 경로."""
        stem = f"{self.path.stem}.{kind}-{datetime.now():%Y%m%d-%H%M%S}"
        target = self.path.with_name(stem + self.path.suffix)
        i = 2
        while target.exists():
            target = self.path.with_name(f"{stem}-{i}{self.path.suffix}")
            i += 1
        return target


@dataclass(frozen=True)
class UpdateInfo:
    added: list[str]     # 내 직제에 새로 들어갈 "지역 · 이름"
    removed: list[str]   # 기본 직제에서 없어진 "지역 · 이름"
    order_only: bool     # 기본 직제의 순서만 바뀜


def pending_update(store: OrgStore) -> UpdateInfo | None:
    """저장한 직제의 기준과 지금 기본 직제가 달라 사용자에게 물어야 하면 그 내용을 돌려준다."""
    try:
        base = store.baseline()
        if base is None or same(base, store.default):
            return None
        mine = store.load()
        if same(mine, store.default):
            store.save(mine, store.default)   # 물을 것이 없으니 기준만 올린다
            return None
    except AppError:
        return None
    new = store.default
    return UpdateInfo(missing(merge(mine, new, base), mine), missing(base, new),
                      not missing(base, new) and not missing(new, base))


def apply_update(store: OrgStore, choice: str) -> None:
    """choice: "add"(새 기관만 추가), "keep"(내 직제 유지), "replace"(새 직제로). "later"는 아무것도 안 한다."""
    if choice == "add":
        orgs = merge(store.load(), store.default, store.baseline())
        store.backup()
    elif choice == "keep":
        orgs = store.load()
    elif choice == "replace":
        orgs = store.default
        store.backup()
    else:
        return
    store.save(orgs, store.default)
