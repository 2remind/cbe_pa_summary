"""창 없는 직제 편집 동작(설계 4절). 문자열을 돌려주는 동작은 안내 문구를 돌려주며 ""이면 성공이다."""

from __future__ import annotations

from .orgdata import OrgData, clean_name


class OrgEdit:
    def __init__(self, orgs: OrgData):
        self.orgs: OrgData = {region: list(names) for region, names in orgs.items()}

    # ---------- 지역 ----------
    def add_region(self, name: str) -> str:
        name = clean_name(name)
        if not name:
            return "지역 이름을 입력하세요."
        if name in self.orgs:
            return f"이미 있는 지역입니다: {name}"
        self.orgs[name] = []
        return ""

    def rename_region(self, old: str, new: str) -> str:
        """이름만 바꾸고 순서는 그대로 둔다."""
        new = clean_name(new)
        if not new:
            return "지역 이름을 입력하세요."
        if new != old and new in self.orgs:
            return f"이미 있는 지역입니다: {new}"
        self.orgs = {new if region == old else region: names for region, names in self.orgs.items()}
        return ""

    def delete_region(self, name: str) -> None:
        self.orgs.pop(name, None)

    def move_region(self, name: str, delta: int) -> bool:
        regions = list(self.orgs)
        if name not in regions:
            return False
        i = regions.index(name)
        j = i + delta
        if not 0 <= j < len(regions):
            return False
        regions[i], regions[j] = regions[j], regions[i]
        self.orgs = {region: self.orgs[region] for region in regions}
        return True

    # ---------- 기관·부서 ----------
    def add_names(self, region: str, text: str, selected: list[int]) -> tuple[list[int], int]:
        """한 줄에 하나씩 고른 줄 중 가장 아래 다음에(없으면 맨 끝에) 넣는다. (넣은 자리, 건너뛴 중복 수)"""
        names = self.orgs[region]
        first = max(selected) + 1 if selected else len(names)
        added: list[int] = []
        skipped = 0
        for line in text.replace("\r", "").split("\n"):
            name = clean_name(line)
            if not name:
                continue
            if name in names:
                skipped += 1
                continue
            at = first + len(added)
            names.insert(at, name)
            added.append(at)
        return added, skipped

    def edit_name(self, region: str, index: int, new: str) -> str:
        names = self.orgs[region]
        new = clean_name(new)
        if not new:
            return "기관 이름을 입력하세요."
        if new in names and names.index(new) != index:
            return f"이 지역에 이미 있는 기관입니다: {new}"
        names[index] = new
        return ""

    def delete_names(self, region: str, indices: list[int]) -> list[int]:
        """지운 뒤 고를 자리: 지운 것 중 가장 위 자리(끝을 넘으면 마지막 줄). 남은 줄이 없으면 []."""
        names = self.orgs[region]
        if not indices:
            return []
        for i in sorted(indices, reverse=True):
            del names[i]
        nxt = min(min(indices), len(names) - 1)
        return [nxt] if nxt >= 0 else []

    def move_names(self, region: str, indices: list[int], delta: int) -> list[int]:
        """고른 줄을 한 칸씩 옮긴다. 하나라도 끝에 닿아 있으면 그대로 둔다."""
        names = self.orgs[region]
        idx = sorted(indices, reverse=delta > 0)
        if not idx or delta not in (-1, 1) or any(not 0 <= i + delta < len(names) for i in idx):
            return sorted(indices)
        for i in idx:
            names[i], names[i + delta] = names[i + delta], names[i]
        return sorted(i + delta for i in idx)

    def move_names_to(self, region: str, indices: list[int], target: int) -> list[int]:
        """고른 줄을 순서대로 모아 target(옮기기 전 목록의 끼울 자리 0..len)으로 옮긴다."""
        names = self.orgs[region]
        idx = sorted(indices)
        if not idx or not 0 <= target <= len(names):
            return idx
        moving = [names[i] for i in idx]
        at = target - sum(1 for i in idx if i < target)
        for i in reversed(idx):
            del names[i]
        names[at:at] = moving
        return list(range(at, at + len(moving)))
