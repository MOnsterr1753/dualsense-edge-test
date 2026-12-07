@echo off
rem Uruchamia test pada. Przy pierwszym starcie tworzy .venv i instaluje biblioteki.
rem %~sdp0 = krotka sciezka 8.3 (przy dlugiej sciezce DLL PortAudio sie nie wczytuje)
cd /d "%~sdp0"

if not exist ".venv\Scripts\pythonw.exe" (
    echo Pierwsze uruchomienie: tworze srodowisko i instaluje biblioteki...
    py -3 -m venv .venv 2>nul || python -m venv .venv || (
        echo Brak Pythona 3. Zainstaluj go z https://www.python.org/downloads/
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || (
        pause
        exit /b 1
    )
)

start "" ".venv\Scripts\pythonw.exe" pad_test.py
