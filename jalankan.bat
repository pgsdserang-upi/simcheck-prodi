@echo off
setlocal
cd /d "%~dp0"

echo ============================================
echo   SimCheck Prodi - Menjalankan Aplikasi
echo ============================================
echo.

REM 1. Periksa Python
where python >nul 2>nul
if errorlevel 1 (
    echo [GAGAL] Python tidak ditemukan. Instal Python 3.12+ dari python.org
    echo         dan centang "Add Python to PATH" saat instalasi.
    pause
    exit /b 1
)
python --version

REM 2. Buat virtual environment jika belum ada
if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Membuat virtual environment .venv ...
    python -m venv .venv
    if errorlevel 1 (
        echo [GAGAL] Tidak dapat membuat virtual environment.
        pause
        exit /b 1
    )
)

REM 3. Aktifkan virtual environment
call ".venv\Scripts\activate.bat"

REM 4. Instal requirements jika diperlukan
if not exist ".venv\.requirements-terpasang" (
    echo [INFO] Menginstal dependensi ^(hanya pertama kali, mohon tunggu^) ...
    python -m pip install --upgrade pip >nul
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo [GAGAL] Instalasi dependensi gagal. Periksa koneksi internet.
        pause
        exit /b 1
    )
    echo ok > ".venv\.requirements-terpasang"
)

REM 5. Salin .env.example menjadi .env jika belum ada (tidak menimpa)
if not exist ".env" (
    copy ".env.example" ".env" >nul
    echo [INFO] File .env dibuat dari .env.example.
    echo        Sunting .env untuk mengatur SECRET_KEY dan akun admin.
)

REM 6. Inisialisasi / migrasi database
set FLASK_APP=run.py
if exist "migrations\env.py" (
    echo [INFO] Menjalankan migrasi database ...
    flask db upgrade
) else (
    echo [INFO] Menyiapkan database ...
    flask init-db
)
if errorlevel 1 (
    echo [GAGAL] Inisialisasi database gagal.
    pause
    exit /b 1
)

REM Buat admin pertama bila belum ada (aman diulang)
flask create-admin
if errorlevel 1 (
    echo [GAGAL] Admin belum siap. Sunting konfigurasi admin di file .env,
    echo         lalu jalankan kembali jalankan.bat.
    pause
    exit /b 1
)

REM 7-8. Tampilkan alamat dan jalankan aplikasi
echo.
echo ============================================
echo   Aplikasi berjalan di: http://127.0.0.1:5000
echo   Tekan CTRL+C untuk berhenti.
echo ============================================
echo.
flask run --host=127.0.0.1 --port=5000

endlocal
