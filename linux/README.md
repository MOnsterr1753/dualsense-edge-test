# Wersja Linux

## 1. Pakiety systemowe

Debian / Ubuntu / Mint:

```bash
sudo apt install python3-venv python3-tk libportaudio2
```

Fedora:

```bash
sudo dnf install python3-tkinter portaudio
```

Arch:

```bash
sudo pacman -S python tk portaudio
```

Na procesorach innych niż x86_64 doinstaluj też systemowe SDL2 (`libsdl2-2.0-0`, `SDL2` albo `sdl2`).

## 2. Dostęp do pada (raz)

Bez tej reguły SDL nie obsłuży wibracji, LED, żyroskopu i touchpada w pełnym trybie.

```bash
sudo cp 70-dualsense.rules /etc/udev/rules.d/
```

```bash
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Potem odłącz i podłącz pada.

## 3. Uruchomienie

```bash
chmod +x run.sh
```

```bash
./run.sh
```

Pierwszy start instaluje biblioteki do `.venv`.

## Audio na Linuksie

Program korzysta z ALSA. Przy PipeWire albo PulseAudio wybierz w programie urządzenie `pipewire`, `pulse` albo `default`, a konkretny mikrofon (np. pada) i wyjście (np. słuchawki Bluetooth) ustaw w `pavucontrol` lub ustawieniach dźwięku systemu.
