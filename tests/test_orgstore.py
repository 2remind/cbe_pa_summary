import json
import os
import shutil
from pathlib import Path

import pytest

from cbe_pa.errors import AppError
from cbe_pa.orgstore import OrgStore, UpdateInfo, apply_update, pending_update

OLD = {"가": ["a"]}
NEW = {"가": ["a", "b"]}


def store(tmp_path, default):
    return OrgStore(tmp_path / "x" / "기관현황.json", default)


def test_no_file_uses_default(tmp_path):
    s = store(tmp_path, OLD)
    assert s.load() == OLD and s.baseline() is None and pending_update(s) is None


def test_load_returns_copy_of_default(tmp_path):
    s = store(tmp_path, {"가": ["a"]})
    s.load()["가"].append("z")
    assert s.default == OLD and s.load() == OLD


def test_save_keeps_baseline(tmp_path):
    store(tmp_path, OLD).save({"가": ["내것"]})
    s = store(tmp_path, NEW)
    assert s.load() == {"가": ["내것"]} and s.baseline() == OLD
    assert pending_update(s) == UpdateInfo(["가 · b"], [], False)


def test_file_format_keeps_region_order(tmp_path):
    s = store(tmp_path, OLD)
    assert s.save({"나": ["b"], "가": []}) is None
    text = s.path.read_text(encoding="utf-8")
    assert "나" in text
    assert json.loads(text) == {"orgs": [["나", ["b"]], ["가", []]], "base": [["가", ["a"]]]}
    assert list(s.load()) == ["나", "가"]
    assert [p.name for p in s.path.parent.iterdir()] == ["기관현황.json"]


@pytest.mark.parametrize("choice,expected", [("add", ["내것", "b"]), ("keep", ["내것"]), ("replace", ["a", "b"])])
def test_apply_update(tmp_path, choice, expected):
    store(tmp_path, OLD).save({"가": ["내것"]})
    s = store(tmp_path, NEW)
    apply_update(s, choice)
    assert s.load()["가"] == expected and s.baseline() == NEW and pending_update(s) is None


@pytest.mark.parametrize("choice,count", [("add", 1), ("keep", 0), ("replace", 1), ("later", 0)])
def test_apply_update_backup(tmp_path, choice, count):
    store(tmp_path, OLD).save({"가": ["내것"]})
    s = store(tmp_path, NEW)
    before = s.path.read_bytes()
    apply_update(s, choice)
    backups = list(s.path.parent.glob("기관현황.backup-*.json"))
    assert len(backups) == count and all(p.read_bytes() == before for p in backups)
    if choice == "later":
        assert s.path.read_bytes() == before


def test_same_as_new_default_updates_baseline_silently(tmp_path):
    store(tmp_path, OLD).save(NEW)
    s = store(tmp_path, NEW)
    assert pending_update(s) is None
    assert s.load() == NEW and s.baseline() == NEW


def test_removed_and_order_only(tmp_path):
    store(tmp_path, NEW).save({"가": ["내것"]})
    assert pending_update(store(tmp_path, OLD)) == UpdateInfo([], ["가 · b"], False)
    reordered = store(tmp_path, {"가": ["b", "a"]})
    assert pending_update(reordered) == UpdateInfo([], [], True)


def test_region_order_change_is_an_update(tmp_path):
    store(tmp_path, {"가": ["a"], "나": ["b"]}).save({"가": ["내것"]})
    s = store(tmp_path, {"나": ["b"], "가": ["a"]})
    assert pending_update(s) == UpdateInfo([], [], True)


@pytest.mark.parametrize("content", [
    "{broken",
    "[]",
    '{"orgs": []}',
    '{"orgs": [], "base": [["가", []]]}',
    '{"orgs": {"가": ["a"]}, "base": []}',
    '{"orgs": [["가", "a"]], "base": []}',
    '{"orgs": [["가", [1]]], "base": []}',
    '{"orgs": [["가", []], ["가", []]], "base": []}',
])
def test_broken_file(tmp_path, content):
    s = store(tmp_path, NEW)
    s.path.parent.mkdir()
    s.path.write_text(content, encoding="utf-8")
    for read in (s.load, s.baseline):
        with pytest.raises(AppError) as e:
            read()
        assert e.value.title == "기관현황 파일 오류" and str(s.path) in str(e.value)
    assert pending_update(s) is None
    assert s.path.read_text(encoding="utf-8") == content

    moved = s.save({"가": ["내것"]})
    assert moved.name.startswith("기관현황.broken-") and moved.suffix == ".json"
    assert moved.read_text(encoding="utf-8") == content
    assert s.load() == {"가": ["내것"]} and s.baseline() == NEW


def test_locked_file_is_not_moved(tmp_path, monkeypatch):
    s = store(tmp_path, OLD)
    s.save({"가": ["내것"]})
    before = s.path.read_bytes()

    def deny(*args, **kwargs):
        raise PermissionError("locked")

    with monkeypatch.context() as m:
        m.setattr(Path, "read_text", deny)
        with pytest.raises(AppError) as e:
            s.load()
        assert e.value.title == "기관현황 파일 오류"
        assert pending_update(s) is None
        with pytest.raises(AppError) as e:
            s.save(NEW)
        assert e.value.title == "저장 실패"
    assert s.path.read_bytes() == before
    assert [p.name for p in s.path.parent.iterdir()] == ["기관현황.json"]


def test_backup_names_do_not_collide(tmp_path):
    s = store(tmp_path, OLD)
    assert s.backup() is None
    s.save({"가": ["내것"]})
    paths = [s.backup() for _ in range(3)]
    assert len(set(paths)) == 3
    assert all(p.name.startswith("기관현황.backup-") and p.read_bytes() == s.path.read_bytes() for p in paths)


@pytest.mark.parametrize("content", [None, "{broken"])
def test_write_failure(tmp_path, monkeypatch, content):
    s = store(tmp_path, OLD)
    s.save({"가": ["내것"]})
    if content:
        s.path.write_text(content, encoding="utf-8")
    before = s.path.read_bytes()

    def deny(*args, **kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(os, "replace", deny)
    with pytest.raises(AppError) as e:
        s.save(NEW)
    assert e.value.title == "저장 실패"
    assert s.path.read_bytes() == before
    assert [p.name for p in s.path.parent.iterdir()] == ["기관현황.json"]


def test_pending_update_ignores_failed_baseline_write(tmp_path, monkeypatch):
    store(tmp_path, OLD).save(NEW)

    def deny(*args, **kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(os, "replace", deny)
    assert pending_update(store(tmp_path, NEW)) is None


def test_failed_rollback_still_raises_app_error(tmp_path, monkeypatch):
    """되돌리기·임시 파일 지우기까지 실패해도 안내할 수 있는 오류가 나와야 한다."""
    s = store(tmp_path, OLD)
    s.path.parent.mkdir()
    s.path.write_text("{broken", encoding="utf-8")
    real_rename = Path.rename

    def rename(self, target):
        if ".broken-" in self.name:      # 옮긴 파일 되돌리기
            raise PermissionError("denied")
        return real_rename(self, target)

    def deny(*args, **kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "rename", rename)
    monkeypatch.setattr(Path, "unlink", deny)
    monkeypatch.setattr(os, "replace", deny)
    with pytest.raises(AppError) as e:
        s.save(NEW)
    assert e.value.title == "저장 실패"
    [moved] = s.path.parent.glob("기관현황.broken-*.json")
    assert moved.read_text(encoding="utf-8") == "{broken"


@pytest.mark.parametrize("choice", ["add", "replace"])
def test_apply_update_failed_backup_changes_nothing(tmp_path, monkeypatch, choice):
    store(tmp_path, OLD).save({"가": ["내것"]})
    s = store(tmp_path, NEW)
    before = s.path.read_bytes()

    def deny(*args, **kwargs):
        raise PermissionError("denied")

    monkeypatch.setattr(shutil, "copyfile", deny)
    with pytest.raises(AppError) as e:
        apply_update(s, choice)
    assert e.value.title == "저장 실패"
    assert s.path.read_bytes() == before
