@echo off
setlocal enabledelayedexpansion
pushd "%~dp0"

echo ============================================================
echo   XianxiaUniverse DWH & BI - Environment Setup
echo ============================================================
echo.

REM 1. Check Python installation
where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python tidak ditemukan di PATH. Silakan install Python 3.10+ terlebih dahulu.
    popd
    exit /b 1
)

REM 2. Create virtual environment if it does not exist
if not exist ".venv\Scripts\python.exe" (
    echo [1/4] Membuat virtual environment ^(.venv^)...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Gagal membuat virtual environment.
        popd
        exit /b 1
    )
) else (
    echo [1/4] Virtual environment ^(.venv^) sudah ada, melewati pembuatan.
)

REM 3. Upgrade pip and install dependencies
echo [2/4] Memperbarui pip dan menginstall dependensi dari requirements.txt...
".venv\Scripts\python.exe" -m pip install --upgrade pip --quiet
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Gagal menginstall dependensi.
    popd
    exit /b 1
)

REM 4. Execute notebook to build xianxia_dwh.db and data_raw/
echo [3/4] Menjalankan XianxiaUniverse_DWH_BI.ipynb untuk membangun Data Warehouse...
".venv\Scripts\python.exe" -m jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=180 XianxiaUniverse_DWH_BI.ipynb
if errorlevel 1 (
    echo [ERROR] Gagal mengeksekusi notebook XianxiaUniverse_DWH_BI.ipynb.
    popd
    exit /b 1
)

REM 5. Verify generated database
if not exist "xianxia_dwh.db" (
    echo [ERROR] File xianxia_dwh.db tidak ditemukan setelah eksekusi notebook.
    popd
    exit /b 1
)

echo [4/4] Setup selesai. Database xianxia_dwh.db siap digunakan.
echo.
echo Jalankan dashboard dengan perintah:
echo   run.bat
echo   atau: .venv\Scripts\streamlit.exe run streamlit_app.py
echo.

if /i "%~1"=="--run" (
    call run.bat
)

popd
endlocal
