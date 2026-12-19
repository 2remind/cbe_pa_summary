@echo off
rem Build a single exe: dist\cbe_pa_summary.exe
rem The default agency list (orgs.json) is packed into the exe; nothing is needed next to it.
rem orgs.json is a copy from the cbe_orgs repository. Do not edit it here.
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --onefile --windowed --name cbe_pa_summary ^
  --icon cbe_pa_summary.ico --collect-all customtkinter --collect-all tkinterdnd2 ^
  --add-data "orgs.json;." --add-data "THIRD_PARTY_NOTICES.txt;." ^
  --exclude-module pytest --exclude-module lxml --exclude-module pandas --exclude-module numpy ^
  --exclude-module win32com --exclude-module pythoncom cbe_pa_summary.py
