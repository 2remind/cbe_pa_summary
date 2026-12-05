"""새 버전 확인(설계 11절). 인터넷이 안 되거나 응답이 이상하면 조용히 None."""

from __future__ import annotations

import json
import re
import urllib.request
from dataclasses import dataclass
from typing import Callable

UPDATE_URL = "https://raw.githubusercontent.com/2remind/cbe_pa_summary/main/version.json"
TIMEOUT_SECONDS = 5


@dataclass(frozen=True)
class UpdateInfo:
    version: str
    download_url: str
    notes: str


def parse_version(s: str) -> tuple[int, ...]:
    nums = re.findall(r"\d+", str(s))
    return tuple(int(n) for n in nums) if nums else (0,)


def _fetch() -> bytes:
    req = urllib.request.Request(UPDATE_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT_SECONDS) as res:
        return res.read()


def check_update(current: str, fetch: Callable[[], bytes] | None = None) -> UpdateInfo | None:
    try:
        data = json.loads((fetch or _fetch)().decode("utf-8"))
        latest = str(data.get("version", "")).strip()
        if not latest or parse_version(latest) <= parse_version(current):
            return None
        return UpdateInfo(latest, str(data.get("download_url", "")).strip(), str(data.get("notes", "")).strip())
    except Exception:
        return None
