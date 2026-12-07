@echo off
rem Build a single exe: dist\cbe_pa_summary.exe
rem The default agency list workbook (.xlsx) is packed into the exe; nothing is needed next to it.
rem Its name has 4 characters. A wider pattern could pack a result workbook or an Excel lock file.
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --onefile --windowed --name cbe_pa_summary ^
  --icon cbe_pa_summary.ico --collect-all customtkinter --collect-all tkinterdnd2 ^
  --add-data "????.xlsx;." ^
  --exclude-module pytest --exclude-module lxml --exclude-module pandas --exclude-module numpy ^
  --exclude-module win32com --exclude-module pythoncom cbe_pa_summary.py
