import openpyxl

from cbe_pa.agency_sync import BACKUP_NAME, SEED_MARK, diff_agency_files, sync_agency_file


def _xlsx(path, rows):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "기관현황"
    for r in rows:
        ws.append(r)
    wb.save(path)


BASE = [["지역", "기관", "부서"], ["충주", "가흥초", "행정실"], [None, "목행초", "행정실"], ["청주", "청주교육지원청", "총무과"]]


def test_같으면_차이가_없다(tmp_path):
    a, b = tmp_path / "a.xlsx", tmp_path / "b.xlsx"
    _xlsx(a, BASE)
    _xlsx(b, BASE)
    assert diff_agency_files(a, b).same


def test_빈_지역칸은_위_지역으로_본다(tmp_path):
    a, b = tmp_path / "a.xlsx", tmp_path / "b.xlsx"
    _xlsx(a, BASE)
    _xlsx(b, [BASE[0], BASE[1], ["충주", "목행초", "행정실"], BASE[3]])
    assert diff_agency_files(a, b).same


def test_차이를_설명한다(tmp_path):
    a, b = tmp_path / "a.xlsx", tmp_path / "b.xlsx"
    _xlsx(a, BASE + [["청주", "내가 넣은 학교", "행정실"]])
    _xlsx(b, BASE + [["충주", "새 학교", "행정실"]])
    d = diff_agency_files(a, b)
    assert d.added == ["[기관현황] 충주 | 새 학교 | 행정실"]
    assert d.removed == ["[기관현황] 청주 | 내가 넣은 학교 | 행정실"]
    assert "새 학교" in d.as_text() and "내가 넣은 학교" in d.as_text()


def test_순서만_다르면_알려준다(tmp_path):
    a, b = tmp_path / "a.xlsx", tmp_path / "b.xlsx"
    _xlsx(a, [BASE[0], BASE[3], BASE[1]])
    _xlsx(b, [BASE[0], BASE[1], BASE[3]])
    d = diff_agency_files(a, b)
    assert d.reordered and not d.same and "순서" in d.as_text()


def _setup(tmp_path, mine, new):
    src, folder = tmp_path / "src.xlsx", tmp_path / "data"
    _xlsx(src, new)
    folder.mkdir()
    if mine is not None:
        _xlsx(folder / "기관현황.xlsx", mine)
    return src, folder


def test_처음에는_복사한다(tmp_path):
    src, folder = _setup(tmp_path, None, BASE)
    sync_agency_file(src, folder, ask=lambda d: 1 / 0)
    assert (folder / "기관현황.xlsx").exists()


def test_내용이_같으면_묻지_않고_덮어쓴다(tmp_path):
    src, folder = _setup(tmp_path, BASE, BASE)
    sync_agency_file(src, folder, ask=lambda d: 1 / 0)
    assert (folder / SEED_MARK).exists()


def test_다르고_덮어쓰기를_고르면_이전_파일을_남긴다(tmp_path):
    src, folder = _setup(tmp_path, BASE + [["청주", "내 학교", "행정실"]], BASE)
    seen = []
    sync_agency_file(src, folder, ask=lambda d: seen.append(d) or True)
    assert len(seen) == 1 and seen[0].removed
    assert diff_agency_files(folder / "기관현황.xlsx", src).same
    assert any("내 학교" in l for l in __import__("cbe_pa.agency_sync", fromlist=["x"])._read_lines(folder / BACKUP_NAME))


def test_유지를_고르면_같은_버전에서는_다시_묻지_않는다(tmp_path):
    src, folder = _setup(tmp_path, BASE + [["청주", "내 학교", "행정실"]], BASE)
    sync_agency_file(src, folder, ask=lambda d: False)
    assert not diff_agency_files(folder / "기관현황.xlsx", src).same
    sync_agency_file(src, folder, ask=lambda d: 1 / 0)
