@echo off
rem Build a single exe: dist\cbe_pa_summary.exe
rem The program needs the agency list workbook (.xlsx) in the same folder as the exe.
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --onefile --windowed --name cbe_pa_summary ^
  --icon cbe_pa_summary.ico --collect-all customtkinter --collect-all tkinterdnd2 ^
  --exclude-module pytest --exclude-module lxml --exclude-module pandas --exclude-module numpy ^
  --exclude-module win32com --exclude-module pythoncom cbe_pa_summary.py
