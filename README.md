# DualSense Edge: test pada i audio

Okienkowy program do sprawdzania pada DualSense Edge (i zwykłego DualSense) oraz toru audio: mikrofon → wyjście.

## Pobierz

[![Pobierz dla Windows](https://img.shields.io/badge/Pobierz-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/MOnsterr1753/dualsense-edge-test/releases/latest/download/dualsense-edge-test-windows.zip)
&nbsp;
[![Pobierz dla Linuksa](https://img.shields.io/badge/Pobierz-Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black)](https://github.com/MOnsterr1753/dualsense-edge-test/releases/latest/download/dualsense-edge-test-linux.zip)

| Wersja | Folder w repo | Uruchomienie |
| --- | --- | --- |
| Windows 10/11 | [`windows/`](windows/) | `Uruchom test pada.bat` |
| Linux | [`linux/`](linux/) | `./run.sh` |

Przy pierwszym starcie skrypt sam tworzy środowisko `.venv` i instaluje biblioteki. Potrzebny jest Python 3.

## Co pokazuje program

- **Pad:** wszystkie przyciski (z Mute, PS, kliknięciem touchpada i łopatkami Edge), gałki, siła wciśnięcia L2/R2, palce na touchpadzie, żyroskop i akcelerometr, stan baterii i typ połączenia. Przyciski do testu wibracji i koloru LED.
- **Audio:** wybór mikrofonu i wyjścia, odsłuch na żywo ze wskaźnikiem poziomu, ton testowy 440 Hz.
- **Log:** każde zdarzenie i co sekundę poziom mikrofonu w dBFS trafiają do `pad_log.txt`.

`pad_status.py` odczytuje z pada stan gniazda słuchawkowego i wyciszenia mikrofonu, osobno dla każdego łącza (USB i Bluetooth).

## Najważniejszy wniosek

**Mikrofon pada działa tylko po kablu USB i tylko wtedy, gdy pad nie jest równocześnie połączony przez Bluetooth.**
Gdy oba łącza były aktywne, system widział mikrofon, ale dostawał idealną ciszę (0,0000), mimo braku wyciszenia i poprawnego sterownika.

Naprawa:

1. Wyłącz Bluetooth albo usuń pada z listy urządzeń Bluetooth.
2. Odłącz kabel i wyłącz pada (przytrzymaj PS ok. 10 s).
3. Podłącz kabel i naciśnij PS.

## Pozostałe ustalenia

- Po Bluetooth pad nie udostępnia komputerowi ani mikrofonu, ani głośnika. Dźwięk bezprzewodowy działa tylko z PS5.
- Po USB pad działa na standardowych sterownikach audio systemu, nic od Sony nie trzeba instalować.
- Słuchawki Bluetooth: tryb stereo (Windows: „Headphones”, Linux: profil A2DP) daje dobrą jakość. Tryb rozmów (Windows: „Hands-Free”, Linux: HSP/HFP) to mono i słaba jakość, a włącza się, gdy jakiś program otworzy mikrofon słuchawek.
- Parowanie przez Bluetooth: na wyłączonym padzie przytrzymaj Create + PS, aż pasek zacznie szybko migać.
- Windows sam nie robi z touchpada myszy. Opcje: Steam Input, DS4Windows (fork schmaldeo), DSX.
