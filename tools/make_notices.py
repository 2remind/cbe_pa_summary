"""배포 파일에 함께 넣는 오픈소스 고지문(THIRD_PARTY_NOTICES.txt)을 만든다.

사용법 (저장소 최상위에서):  python tools/make_notices.py
파이썬이나 라이브러리 버전을 바꾸면 다시 실행해 커밋한다. 설치된 패키지의 라이선스 파일을 그대로 옮긴다.
"""

from __future__ import annotations

import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "THIRD_PARTY_NOTICES.txt"
PACKAGES = ["customtkinter", "darkdetect", "tkinterdnd2", "openpyxl", "et_xmlfile",
            "olefile", "pillow", "packaging", "typing_extensions"]

MIT = """Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE."""

BSD2 = """Redistribution and use in source and binary forms, with or without modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this list of conditions and the following disclaimer.
2. Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution.

THIS SOFTWARE IS PROVIDED BY THE AUTHOR AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE AUTHOR OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE."""

TKDND = """This software is copyrighted by:
   Georgios Petasis, Athens, Greece.
   e-mail: petasisg@yahoo.gr, petasis@iit.demokritos.gr

   Mac portions (c) 2009-2014 Kevin Walzer/WordTech Communications LLC,
   kw@codebykevin.com

The following terms apply to all files associated with the
software unless explicitly disclaimed in individual files.

The authors hereby grant permission to use, copy, modify, distribute,
and license this software and its documentation for any purpose, provided
that existing copyright notices are retained in all copies and that this
notice is included verbatim in any distributions. No written agreement,
license, or royalty fee is required for any of the authorized uses.
Modifications to this software may be copyrighted by their authors
and need not follow the licensing terms described here, provided that
the new terms are clearly indicated on the first page of each file where
they apply.

IN NO EVENT SHALL THE AUTHORS OR DISTRIBUTORS BE LIABLE TO ANY PARTY
FOR DIRECT, INDIRECT, SPECIAL, INCIDENTAL, OR CONSEQUENTIAL DAMAGES
ARISING OUT OF THE USE OF THIS SOFTWARE, ITS DOCUMENTATION, OR ANY
DERIVATIVES THEREOF, EVEN IF THE AUTHORS HAVE BEEN ADVISED OF THE
POSSIBILITY OF SUCH DAMAGE.

THE AUTHORS AND DISTRIBUTORS SPECIFICALLY DISCLAIM ANY WARRANTIES,
INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE, AND NON-INFRINGEMENT.  THIS SOFTWARE
IS PROVIDED ON AN "AS IS" BASIS, AND THE AUTHORS AND DISTRIBUTORS HAVE
NO OBLIGATION TO PROVIDE MAINTENANCE, SUPPORT, UPDATES, ENHANCEMENTS, OR
MODIFICATIONS.

GOVERNMENT USE: If you are acquiring this software on behalf of the
U.S. government, the Government shall have only "Restricted Rights"
in the software and related documentation as defined in the Federal
Acquisition Regulations (FARs) in Clause 52.227.19 (c) (2).  If you
are acquiring the software on behalf of the Department of Defense, the
software shall be classified as "Commercial Computer Software" and the
Government shall have only "Restricted Rights" as defined in Clause
252.227-7013 (c) (1) of DFARs.  Notwithstanding the foregoing, the
authors grant the U.S. Government and others acting in its behalf
permission to use and distribute the software in accordance with the
terms specified in this license."""


def read(path: Path) -> str:
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8").strip()
    except UnicodeDecodeError:
        return raw.decode("cp1252").strip()


def package_texts(name: str) -> tuple[str, list[str]]:
    dist = metadata.distribution(name)
    texts = []
    for f in dist.files or []:
        parts = f.parts
        if parts[0].endswith(".dist-info") and f.name.upper().startswith(("LICENSE", "LICENCE", "COPYING")):
            texts.append(read(Path(f.locate())))
    if not texts:
        sys.exit(f"{name}: 라이선스 파일을 찾지 못했습니다.")
    return f"{dist.metadata['Name']} {dist.version}", texts


def main() -> None:
    base = Path(sys.base_prefix)
    sections = [
        (f"Python {sys.version.split()[0]} (bzip2, libffi, Zstandard, Microsoft runtime 고지 포함)",
         [read(base / "LICENSE.txt")]),
        ("Tcl/Tk", [read(base / "tcl" / "tk8.6" / "license.terms")]),
        ("tkdnd (tkinterdnd2에 포함)", [TKDND]),
        ("Expat", ["Copyright (c) 1998-2000 Thai Open Source Software Center Ltd and Clark Cooper\n"
                   "Copyright (c) 2001-2025 Expat maintainers\n\n" + MIT]),
        ("libmpdec", ["Copyright (c) 2008-2024 Stefan Krah. All rights reserved.\n\n" + BSD2]),
    ]
    sections += [(title, texts) for title, texts in map(package_texts, PACKAGES)]
    apache = [t for t in package_texts("packaging")[1] if "Apache License" in t[:200]]
    sections.append(("OpenSSL 3, CustomTkinter에 포함된 Roboto 글꼴 (Apache License 2.0)", apache))

    head = ("충북교육청 지방공무원 인사발령 도우미에 함께 들어 있는 오픈소스 소프트웨어의 고지입니다.\n"
            "Third-party software notices.\n")
    body = [f"{'=' * 78}\n{title}\n{'=' * 78}\n\n" + "\n\n".join(texts) for title, texts in sections]
    OUT.write_text(head + "\n" + "\n\n".join(body) + "\n", encoding="utf-8", newline="\n")
    print(f"완료: {OUT} ({len(sections)}개 항목)")


if __name__ == "__main__":
    main()
