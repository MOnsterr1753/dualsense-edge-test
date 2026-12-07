# DualSense Edge: test pada i audio na Windows 11

Okienkowy program do sprawdzania pada DualSense Edge i toru audio (mikrofon → wyjście).

## Najważniejszy wniosek

**Mikrofon pada działa tylko po kablu USB i tylko wtedy, gdy pad nie jest równocześnie połączony przez Bluetooth.**
Gdy oba łącza były aktywne, Windows widział mikrofon, ale dostawał idealną ciszę
(mimo braku wyciszenia i poprawnego sterownika).

Naprawa:

1. Wyłącz Bluetooth (albo usuń pada z listy urządzeń Bluetooth).
2. Odłącz kabel i wyłącz pada (przytrzymaj PS ok. 10 s).
3. Podłącz kabel i naciśnij PS.

## Pozostałe ustalenia

- Po Bluetooth pad nie udostępnia w Windows ani mikrofonu, ani głośnika.
- Po USB działa na sterownikach Microsoftu, nic od Sony nie trzeba instalować.
- Słuchawki Bluetooth: wybieraj wyjście „Headphones” (stereo), nie „Hands-Free” (tryb rozmów, słaba jakość).
- Parowanie przez Bluetooth: na wyłączonym padzie przytrzymaj Create + PS, aż pasek zacznie szybko migać.
- Windows sam nie robi z touchpada myszy. Opcje: Steam Input, DS4Windows (fork schmaldeo), DSX.

## Pliki

| Plik | Co robi |
| --- | --- |
| `pad_test.py` | Główny program: przyciski, gałki, triggery, touchpad, żyroskop, wibracje, LED, odsłuch mikrofonu. Zapisuje log do `pad_log.txt`. |
| `pad_status.py` | Tylko odczyt: stan gniazda słuchawkowego i wyciszenia dla każdego łącza (USB / Bluetooth). |
| `Uruchom test pada.bat` | Uruchamia program z `.venv`. |
| `pad-test.html`, `serve.js` | Wcześniejsza, prostsza wersja przeglądarkowa. |

## Instalacja

Wymagany Windows i Python 3 (sprawdzone na 3.14).

```bash
python -m venv .venv
```

```bash
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

```bash
.venv\Scripts\pythonw.exe pad_test.py
```

Przy bardzo długiej ścieżce folderu biblioteka PortAudio może się nie wczytać. Przenieś wtedy projekt wyżej.
