@echo off
pushd "%~dp0"

if not exist ".venv\Scripts\streamlit.exe" (
    echo [ERROR] Virtual environment belum disiapkan. Jalankan setup.bat terlebih dahulu.
    popd
    exit /b 1
)

if not exist "xianxia_dwh.db" (
    echo [INFO] Database xianxia_dwh.db belum ada. Menjalankan setup.bat...
    call setup.bat
    if errorlevel 1 (
        popd
        exit /b 1
    )
)

echo Menjalankan XianxiaUniverse BI Dashboard...
".venv\Scripts\streamlit.exe" run streamlit_app.py

popd
