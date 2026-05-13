@echo off
echo ========================================
echo   AnadoluAI - Akilli Tarim Kooperatifi
echo   Kurulum ve Calistirma Scripti
echo ========================================
echo.

REM Bir ust dizine (root) cikarak Python'un modulleri gormesini sagliyoruz
cd ..

REM Python kontrolu
py --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [HATA] Python bulunamadi! Lutfen Python 3.9+ yukleyin.
    pause
    exit /b 1
)

echo [1/3] Bagimliliklar yukleniyor...
py -m pip install streamlit plotly python-dotenv httpx pandas --quiet

echo [2/3] Veritabani hazirlaniyor...
REM Artık ana dizinde oldugumuz icin 'database' klasoru erisilebilir durumda
py -c "from database.database import init_database, seed_database; init_database(); seed_database()"

echo [3/3] Uygulama baslatiliyor...
echo.
echo ==========================================
echo   Tarayicinizda acilacak:
echo   http://localhost:8501
echo ==========================================
echo.
REM Uygulamayi ana dizinden, yol belirterek baslatiyoruz
py -m streamlit run streamlit_app/app.py --server.port 8501
pause