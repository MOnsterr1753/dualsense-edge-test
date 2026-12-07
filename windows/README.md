# Wersja Windows

1. Zainstaluj Pythona 3 z [python.org](https://www.python.org/downloads/) (zaznacz „Add python.exe to PATH”).
2. Uruchom `Uruchom test pada.bat`. Pierwszy start instaluje biblioteki do `.venv` i trwa chwilę.

Jeśli folder ma bardzo długą ścieżkę, biblioteka PortAudio może się nie wczytać. Plik `.bat` używa krótkiej ścieżki 8.3, a gdy to nie wystarczy, przenieś folder wyżej (np. na Pulpit).

| Plik | Co robi |
| --- | --- |
| `pad_test.py` | Program główny (pad + audio, log do `pad_log.txt`). |
| `pad_status.py` | Odczyt stanu gniazda i wyciszenia dla USB i Bluetooth. |
| `przegladarka/` | Prostsza wersja w przeglądarce (bez touchpada i żyroskopu). |
