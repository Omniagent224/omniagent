@echo off
echo ========================================
echo   AnadoluAI - Akilli Tarim Kooperatifi
echo   Kurulum ve Calistirma Scripti
echo ========================================
echo.

REM Python kontrolu
py --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [HATA] Python bulunamadi! Lutfen Python 3.9+ yukleyin.
    echo https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/3] Bagimliliklar yukleniyor...
py -m pip install streamlit plotly python-dotenv httpx pandas --quiet

echo [2/3] Veritabani hazirlaniyor...
py -c "from database import init_database, seed_database; init_database(); seed_database()"

echo [3/3] Uygulama baslatiliyor...
echo.
echo ==========================================
echo   Tarayicinizda acilacak:
echo   http://localhost:8501
echo ==========================================
echo.
py -m streamlit run app.py --server.port 8501
pause
