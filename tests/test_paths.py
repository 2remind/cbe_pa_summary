from cbe_pa.paths import ensure_agency_file


def _put(path, data):
    path.write_bytes(data)


def test_처음에는_복사한다(tmp_path):
    src, dest = tmp_path / "src.xlsx", tmp_path / "data"
    _put(src, b"v1")
    ensure_agency_file(src, dest)
    assert (dest / "기관현황.xlsx").read_bytes() == b"v1"


def test_고치지_않았으면_새_버전으로_바꾼다(tmp_path):
    src, dest = tmp_path / "src.xlsx", tmp_path / "data"
    _put(src, b"v1")
    ensure_agency_file(src, dest)
    _put(src, b"v2")
    ensure_agency_file(src, dest)
    assert (dest / "기관현황.xlsx").read_bytes() == b"v2"


def test_사용자가_고쳤으면_보존하고_새것은_옆에_둔다(tmp_path):
    src, dest = tmp_path / "src.xlsx", tmp_path / "data"
    _put(src, b"v1")
    ensure_agency_file(src, dest)
    _put(dest / "기관현황.xlsx", b"mine")
    _put(src, b"v2")
    ensure_agency_file(src, dest)
    assert (dest / "기관현황.xlsx").read_bytes() == b"mine"
    assert (dest / "기관현황_새버전.xlsx").read_bytes() == b"v2"
