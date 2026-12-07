#!/usr/bin/env sh
# Uruchamia test pada. Przy pierwszym starcie tworzy .venv i instaluje biblioteki.
set -e
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ]; then
    echo "Pierwsze uruchomienie: tworzę środowisko i instaluję biblioteki..."
    python3 -m venv .venv || {
        echo "Brak modułu venv. Debian/Ubuntu: sudo apt install python3-venv python3-tk libportaudio2"
        exit 1
    }
    .venv/bin/python -m pip install -r requirements.txt
fi

if ! .venv/bin/python -c "import tkinter" 2>/dev/null; then
    echo "Brak tkinter. Debian/Ubuntu: sudo apt install python3-tk  |  Fedora: sudo dnf install python3-tkinter  |  Arch: sudo pacman -S tk"
    exit 1
fi

exec .venv/bin/python pad_test.py "$@"
