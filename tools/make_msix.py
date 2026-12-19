"""Microsoft Store 제출용 MSIX를 만든다.

사용법 (저장소 최상위에서):
  python tools/make_msix.py            # 제출용: msix/identity.json 값으로 만들고 서명하지 않는다(스토어가 서명).
  python tools/make_msix.py --test     # 로컬 설치 점검용: 임시 신원 + 자체 서명 인증서로 서명한다.

전제: dist/cbe_pa_summary.exe 가 이미 빌드되어 있고(build.bat), Windows SDK(MakeAppx, SignTool)가 설치되어 있다.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from cbe_pa import __version__  # noqa: E402

OUT = ROOT / "dist" / "msix"
ICON = ROOT / "cbe_pa_summary.ico"
BG = "#1F4E79"
TEST_IDENTITY = {
    "name": "CbePaSummary.LocalTest",
    "publisher": "CN=CbePaSummaryLocalTest",
    "publisher_display_name": "Local Test",
}

# (파일명, 가로, 세로)
ASSETS = [
    ("StoreLogo.png", 50, 50),
    ("Square44x44Logo.png", 44, 44),
    ("Square44x44Logo.targetsize-24_altform-unplated.png", 24, 24),
    ("Square44x44Logo.targetsize-256_altform-unplated.png", 256, 256),
    ("Square71x71Logo.png", 71, 71),
    ("Square150x150Logo.png", 150, 150),
    ("Square310x310Logo.png", 310, 310),
    ("Wide310x150Logo.png", 310, 150),
    ("SplashScreen.png", 620, 300),
]

MANIFEST = """<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
         IgnorableNamespaces="uap rescap">
  <Identity Name="{name}" Publisher="{publisher}" Version="{version}" ProcessorArchitecture="x64"/>
  <Properties>
    <DisplayName>{display_name}</DisplayName>
    <PublisherDisplayName>{publisher_display_name}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
    <Description>{description}</Description>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.17763.0" MaxVersionTested="10.0.26100.0"/>
  </Dependencies>
  <Resources>
    <Resource Language="ko-KR"/>
  </Resources>
  <Applications>
    <Application Id="App" Executable="cbe_pa_summary.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="{display_name}" Description="{description}"
                          BackgroundColor="{bg}"
                          Square150x150Logo="Assets\\Square150x150Logo.png"
                          Square44x44Logo="Assets\\Square44x44Logo.png">
        <uap:DefaultTile Wide310x150Logo="Assets\\Wide310x150Logo.png"
                         Square71x71Logo="Assets\\Square71x71Logo.png"
                         Square310x310Logo="Assets\\Square310x310Logo.png"/>
        <uap:SplashScreen Image="Assets\\SplashScreen.png"/>
      </uap:VisualElements>
    </Application>
  </Applications>
  <Capabilities>
    <rescap:Capability Name="runFullTrust"/>
  </Capabilities>
</Package>
"""


def find_sdk_tool(name: str) -> Path:
    found = shutil.which(name)
    if found:
        return Path(found)
    for base in (Path(r"C:\Program Files (x86)\Windows Kits\10\bin"), Path(r"C:\Program Files\Windows Kits\10\bin")):
        hits = sorted(base.glob(f"*/x64/{name}.exe"), reverse=True)
        if hits:
            return hits[0]
    sys.exit(f"{name}.exe 를 찾지 못했습니다. Windows SDK(Windows 10/11 SDK)를 설치하세요.")


def check_bundled_data(names) -> None:
    """exe에 기본 직제가 없거나 엑셀이 들어 있으면 멈춘다(결과 파일의 실명이 스토어로 나가지 않게)."""
    names = list(names)
    workbooks = sorted(n for n in names if n.lower().endswith(".xlsx"))
    if "orgs.json" not in names or workbooks:
        sys.exit(f"exe에는 orgs.json이 있고 엑셀은 없어야 합니다. orgs.json: {'있음' if 'orgs.json' in names else '없음'}, "
                 f"든 엑셀: {', '.join(workbooks) or '없음'}. 저장소 폴더를 확인한 뒤 build.bat 으로 다시 빌드하세요.")


def make_assets(dest: Path) -> None:
    from PIL import Image

    dest.mkdir(parents=True, exist_ok=True)
    with Image.open(ICON) as ico:
        sizes = ico.info.get("sizes") or {ico.size}
        ico.size = max(sizes)
        base = ico.convert("RGBA")
    for fname, w, h in ASSETS:
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        if w >= 150 or fname == "SplashScreen.png":
            canvas.paste(Image.new("RGBA", (w, h), BG))
        side = int(min(w, h) * (0.6 if canvas.getpixel((0, 0))[3] else 0.95))
        icon = base.resize((side, side), Image.LANCZOS)
        canvas.alpha_composite(icon, ((w - side) // 2, (h - side) // 2))
        canvas.save(dest / fname)


def load_identity(test: bool) -> dict:
    ident = json.loads((ROOT / "msix" / "identity.json").read_text(encoding="utf-8"))
    if test:
        ident.update(TEST_IDENTITY)
    elif "REPLACE" in ident["name"] + ident["publisher"] + ident["publisher_display_name"]:
        sys.exit("msix/identity.json 의 REPLACE 값을 파트너센터의 제품 ID로 바꾼 뒤 다시 실행하세요.")
    return ident


def make_test_cert(publisher: str) -> Path:
    """로컬 점검용 자체 서명 인증서(pfx)를 만든다. 없으면 새로 만든다."""
    pfx = OUT / "test_cert.pfx"
    if pfx.exists():
        return pfx
    ps = (
        f"$c = New-SelfSignedCertificate -Type Custom -Subject '{publisher}' -KeyUsage DigitalSignature "
        "-FriendlyName 'cbe_pa_summary local test' -CertStoreLocation 'Cert:\\CurrentUser\\My' "
        "-TextExtension @('2.5.29.37={text}1.3.6.1.5.5.7.3.3','2.5.29.19={text}'); "
        "$pw = ConvertTo-SecureString -String 'test' -Force -AsPlainText; "
        f"Export-PfxCertificate -Cert $c -FilePath '{pfx}' -Password $pw | Out-Null; "
        f"Export-Certificate -Cert $c -FilePath '{OUT / 'test_cert.cer'}' | Out-Null"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
    return pfx


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="로컬 설치 점검용(자체 서명)")
    args = ap.parse_args()

    exe = ROOT / "dist" / "cbe_pa_summary.exe"
    if not exe.exists():
        sys.exit("dist/cbe_pa_summary.exe 가 없습니다. 먼저 build.bat 을 실행하세요.")
    from PyInstaller.archive.readers import CArchiveReader
    check_bundled_data(CArchiveReader(str(exe)).toc)
    ident = load_identity(args.test)
    version = ".".join((__version__.split(".") + ["0", "0", "0"])[:3]) + ".0"   # 스토어: 마지막 자리는 0

    stage = OUT / "stage"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    shutil.copy2(exe, stage / exe.name)
    shutil.copy2(ROOT / "THIRD_PARTY_NOTICES.txt", stage)   # 오픈소스 고지 의무
    make_assets(stage / "Assets")
    fields = {k: escape(str(v), {'"': "&quot;"}) for k, v in ident.items() if not k.startswith("_")}
    (stage / "AppxManifest.xml").write_text(MANIFEST.format(version=version, bg=BG, **fields), encoding="utf-8")

    name = f"cbe_pa_summary_v{__version__}" + ("_test" if args.test else "")
    msix = OUT / f"{name}.msix"
    msix.unlink(missing_ok=True)
    subprocess.run([str(find_sdk_tool("makeappx")), "pack", "/d", str(stage), "/p", str(msix), "/o"], check=True)

    if args.test:
        pfx = make_test_cert(ident["publisher"])
        subprocess.run([str(find_sdk_tool("signtool")), "sign", "/fd", "SHA256", "/f", str(pfx), "/p", "test", str(msix)], check=True)
    print(f"완료: {msix}")


if __name__ == "__main__":
    main()
