"""Test pada (DualSense / Edge i inne) oraz audio (mikrofon -> wyjście) dla Linuksa.

Pad: SDL2 (pysdl2 + pysdl2-dll albo systemowe libsdl2) - przyciski, gałki, triggery,
touchpad, żyroskop, łopatki Edge, wibracje, LED. Pełny dostęp wymaga reguły udev
(70-dualsense.rules).
Audio: sounddevice (PortAudio, ALSA; przez urządzenia pipewire/pulse/default
działa też z PipeWire i PulseAudio) - lista urządzeń, odsłuch, poziom, ton testowy.
"""
import ctypes
import os
import time
import tkinter as tk
from tkinter import ttk, messagebox

import numpy as np
import sounddevice as sd

# Ustawienia SDL muszą być przed SDL_Init
import sdl2

for hint in (b"SDL_JOYSTICK_HIDAPI_PS5", b"SDL_JOYSTICK_HIDAPI_PS5_RUMBLE",
             b"SDL_JOYSTICK_HIDAPI_PS4", b"SDL_JOYSTICK_HIDAPI_PS4_RUMBLE",
             b"SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"):
    sdl2.SDL_SetHint(hint, b"1")

BUTTONS = [
    ("A", "✕"), ("B", "○"), ("X", "□"), ("Y", "△"),
    ("LEFTSHOULDER", "L1"), ("RIGHTSHOULDER", "R1"),
    ("BACK", "Create"), ("START", "Options"), ("GUIDE", "PS"),
    ("LEFTSTICK", "L3"), ("RIGHTSTICK", "R3"),
    ("DPAD_UP", "↑"), ("DPAD_DOWN", "↓"), ("DPAD_LEFT", "←"), ("DPAD_RIGHT", "→"),
    ("MISC1", "Mute"), ("TOUCHPAD", "Touchpad klik"),
    ("PADDLE1", "Edge P1"), ("PADDLE2", "Edge P2"), ("PADDLE3", "Edge P3"), ("PADDLE4", "Edge P4"),
]
POWER = {-1: "nieznana", 0: "pusta", 1: "niska", 2: "średnia", 3: "pełna", 4: "kabel (USB)", 5: "pełna"}
LED_COLORS = [(255, 0, 0), (0, 255, 0), (0, 80, 255), (255, 255, 255), (0, 0, 0)]

def log_path():
    """Log obok programu; gdy folder jest tylko do odczytu (np. /opt) - w ~/.local/state."""
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pad_log.txt")
    try:
        open(here, "a").close()
        return here
    except OSError:
        base = os.environ.get("XDG_STATE_HOME") or os.path.join(os.path.expanduser("~"), ".local", "state")
        d = os.path.join(base, "dualsense-edge-test")
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, "pad_log.txt")


BG, CARD, FG, DIM, ON, OFF ="#16181c", "#20242a", "#e8e8e8", "#8a919c", "#4ea1ff", "#2c3139"


class App:
    def __init__(self, root):
        self.root = root
        self.ctrl = None
        self.inst_id = None
        self.led_i = 0
        self.stream = None
        self.peak = 0.0
        self.peak_win = 0.0
        self.audio_status = set()
        self.last_peak_log = 0.0
        self.axis_state = {}
        self.btn_names = {getattr(sdl2, "SDL_CONTROLLER_BUTTON_" + n): l
                          for n, l in BUTTONS if hasattr(sdl2, "SDL_CONTROLLER_BUTTON_" + n)}
        self.logf = open(log_path(), "a", encoding="utf-8", buffering=1)
        self.log("===== START programu =====")

        root.title("Test pada i audio")
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)

        if sdl2.SDL_Init(sdl2.SDL_INIT_GAMECONTROLLER | sdl2.SDL_INIT_SENSOR) != 0:
            messagebox.showerror("SDL", sdl2.SDL_GetError().decode(errors="replace"))

        self.build_pad(root)
        self.build_audio(root)
        self.refresh_devices()
        self.tick()

    def log(self, msg):
        t = time.time()
        self.logf.write(time.strftime("%H:%M:%S", time.localtime(t)) + f".{int(t * 1000) % 1000:03d} {msg}\n")

    # ---------------- UI: pad ----------------
    def card(self, parent, title, col):
        f = tk.Frame(parent, bg=CARD, padx=12, pady=10)
        f.grid(row=0, column=col, sticky="nsew", padx=8, pady=8)
        tk.Label(f, text=title, bg=CARD, fg=FG, font=("Segoe UI", 12, "bold")).pack(anchor="w")
        return f

    def build_pad(self, root):
        f = self.card(root, "Pad", 0)
        self.pad_status = tk.Label(f, text="Brak pada. Włącz go (PS) albo podłącz kablem.",
                                   bg=CARD, fg=DIM, justify="left", wraplength=460)
        self.pad_status.pack(anchor="w", pady=(2, 8))

        grid = tk.Frame(f, bg=CARD)
        grid.pack(anchor="w")
        self.btn_labels = {}
        i = 0
        for name, label in BUTTONS:
            const = getattr(sdl2, "SDL_CONTROLLER_BUTTON_" + name, None)
            if const is None:
                continue
            lb = tk.Label(grid, text=label, width=11, bg=OFF, fg=FG, pady=4)
            lb.grid(row=i // 5, column=i % 5, padx=2, pady=2)
            self.btn_labels[const] = lb
            i += 1

        row = tk.Frame(f, bg=CARD)
        row.pack(anchor="w", pady=8)
        self.sticks = []
        for name in ("L", "R"):
            box = tk.Frame(row, bg=CARD)
            box.pack(side="left", padx=(0, 12))
            c = tk.Canvas(box, width=110, height=110, bg=CARD, highlightthickness=0)
            c.create_oval(2, 2, 108, 108, fill=OFF, outline="")
            dot = c.create_oval(48, 48, 62, 62, fill=ON, outline="")
            c.pack()
            val = tk.Label(box, text=name, bg=CARD, fg=DIM)
            val.pack()
            self.sticks.append((c, dot, val, name))

        trig = tk.Frame(row, bg=CARD)
        trig.pack(side="left", fill="y")
        self.trig = []
        for name in ("L2", "R2"):
            tk.Label(trig, text=name, bg=CARD, fg=DIM).pack(anchor="w")
            c = tk.Canvas(trig, width=160, height=14, bg=OFF, highlightthickness=0)
            bar = c.create_rectangle(0, 0, 0, 14, fill=ON, outline="")
            c.pack(anchor="w", pady=(0, 6))
            self.trig.append((c, bar))

        tk.Label(f, text="Touchpad (pozycje palców)", bg=CARD, fg=DIM).pack(anchor="w")
        self.tp = tk.Canvas(f, width=380, height=180, bg=OFF, highlightthickness=0)
        self.tp.pack(anchor="w", pady=(2, 8))
        self.tp_info = tk.Label(f, text="", bg=CARD, fg=DIM)
        self.tp_info.pack(anchor="w")

        self.sensors = tk.Label(f, text="Żyroskop / akcelerometr: -", bg=CARD, fg=DIM,
                                font=("Consolas", 10), justify="left")
        self.sensors.pack(anchor="w", pady=(6, 6))

        b = tk.Frame(f, bg=CARD)
        b.pack(anchor="w")
        ttk.Button(b, text="Wibracje", command=self.rumble).pack(side="left", padx=(0, 6))
        ttk.Button(b, text="Zmień kolor LED", command=self.led).pack(side="left")
        self.pad_msg = tk.Label(f, text="", bg=CARD, fg=DIM)
        self.pad_msg.pack(anchor="w", pady=(4, 0))

    # ---------------- UI: audio ----------------
    def build_audio(self, root):
        f = self.card(root, "Audio: mikrofon → wyjście", 1)
        tk.Label(f, text="Wejście (mikrofon)", bg=CARD, fg=DIM).pack(anchor="w", pady=(4, 0))
        self.in_var = tk.StringVar()
        self.in_cb = ttk.Combobox(f, textvariable=self.in_var, state="readonly", width=58)
        self.in_cb.pack(anchor="w")
        tk.Label(f, text="Wyjście", bg=CARD, fg=DIM).pack(anchor="w", pady=(8, 0))
        self.out_var = tk.StringVar()
        self.out_cb = ttk.Combobox(f, textvariable=self.out_var, state="readonly", width=58)
        self.out_cb.pack(anchor="w")
        self.in_cb.bind("<<ComboboxSelected>>", lambda e: self.show_dev_info())
        self.out_cb.bind("<<ComboboxSelected>>", lambda e: self.show_dev_info())

        b = tk.Frame(f, bg=CARD)
        b.pack(anchor="w", pady=10)
        ttk.Button(b, text="Start odsłuchu", command=self.start_audio).pack(side="left", padx=(0, 6))
        ttk.Button(b, text="Stop", command=self.stop_audio).pack(side="left", padx=(0, 6))
        ttk.Button(b, text="Ton 440 Hz", command=self.tone).pack(side="left", padx=(0, 6))
        ttk.Button(b, text="Odśwież listę", command=self.refresh_devices).pack(side="left")

        self.lvl = tk.Canvas(f, width=420, height=18, bg=OFF, highlightthickness=0)
        self.lvl_bar = self.lvl.create_rectangle(0, 0, 0, 18, fill=ON, outline="")
        self.lvl.pack(anchor="w")

        self.dev_info = tk.Label(f, text="", bg=CARD, fg=FG, justify="left", wraplength=460)
        self.dev_info.pack(anchor="w", pady=(10, 4))
        self.audio_msg = tk.Label(f, text="", bg=CARD, fg=DIM, justify="left", wraplength=460)
        self.audio_msg.pack(anchor="w")

        tk.Label(f, bg=CARD, fg=DIM, justify="left", wraplength=460, text=(
            "„pipewire” / „pulse” / „default” = urządzenia serwera dźwięku.\n"
            "Wybierz je, a konkretny mikrofon i słuchawki (też Bluetooth)\n"
            "ustaw w pavucontrol albo ustawieniach dźwięku systemu.\n"
            "Słuchawki BT: profil A2DP = stereo, dobra jakość;\n"
            "HSP/HFP = tryb rozmów, słaba jakość.\n"
            "Mikrofon pada pojawia się tylko po kablu USB\n"
            "(i tylko gdy pad nie jest też połączony po Bluetooth).\n"
            "Odsłuch na głośnikach laptopa = sprzężenie, używaj słuchawek.")
        ).pack(anchor="w", pady=(10, 0))

    # ---------------- pad ----------------
    def open_ctrl(self, index):
        if self.ctrl:
            return
        c = sdl2.SDL_GameControllerOpen(index)
        if not c:
            self.pad_msg.config(text="Nie udało się otworzyć: " + sdl2.SDL_GetError().decode(errors="replace"))
            return
        self.ctrl = c
        joy = sdl2.SDL_GameControllerGetJoystick(c)
        self.inst_id = sdl2.SDL_JoystickInstanceID(joy)
        self.sensor_ok = {}
        for name, st in (("gyro", sdl2.SDL_SENSOR_GYRO), ("accel", sdl2.SDL_SENSOR_ACCEL)):
            ok = sdl2.SDL_GameControllerHasSensor(c, st)
            if ok:
                sdl2.SDL_GameControllerSetSensorEnabled(c, st, sdl2.SDL_TRUE)
            self.sensor_ok[name] = bool(ok)
        name = (sdl2.SDL_GameControllerName(c) or b"?").decode(errors="replace")
        power = POWER.get(sdl2.SDL_JoystickCurrentPowerLevel(joy), "?")
        self.log(f"PAD podłączony: {name}, zasilanie: {power}, touchpady: "
                 f"{sdl2.SDL_GameControllerGetNumTouchpads(c)}, czujniki: {self.sensor_ok}")

    def close_ctrl(self):
        self.log("PAD rozłączony")
        if self.ctrl:
            sdl2.SDL_GameControllerClose(self.ctrl)
        self.ctrl = None
        self.inst_id = None
        self.pad_status.config(text="Pad rozłączony.", fg="#ff6b6b")

    def update_pad(self):
        c = self.ctrl
        if not c:
            return
        joy = sdl2.SDL_GameControllerGetJoystick(c)
        name = (sdl2.SDL_GameControllerName(c) or b"?").decode(errors="replace")
        power = POWER.get(sdl2.SDL_JoystickCurrentPowerLevel(joy), "?")
        conn = "kabel USB" if power == "kabel (USB)" else "bezprzewodowo, bateria: " + power
        ntp = sdl2.SDL_GameControllerGetNumTouchpads(c)
        self.pad_status.config(fg="#3ecf6e", text=f"Połączony: {name}\nPołączenie: {conn}")

        for const, lb in self.btn_labels.items():
            on = sdl2.SDL_GameControllerGetButton(c, const)
            lb.config(bg=ON if on else OFF, fg="#000" if on else FG)

        ax = lambda a: sdl2.SDL_GameControllerGetAxis(c, a) / 32767.0
        vals = [(ax(sdl2.SDL_CONTROLLER_AXIS_LEFTX), ax(sdl2.SDL_CONTROLLER_AXIS_LEFTY)),
                (ax(sdl2.SDL_CONTROLLER_AXIS_RIGHTX), ax(sdl2.SDL_CONTROLLER_AXIS_RIGHTY))]
        for (cv, dot, lbl, nm), (x, y) in zip(self.sticks, vals):
            cx, cy = 55 + x * 48, 55 + y * 48
            cv.coords(dot, cx - 7, cy - 7, cx + 7, cy + 7)
            lbl.config(text=f"{nm}: {x:+.2f} {y:+.2f}")
        for (cv, bar), a in zip(self.trig, (sdl2.SDL_CONTROLLER_AXIS_TRIGGERLEFT,
                                             sdl2.SDL_CONTROLLER_AXIS_TRIGGERRIGHT)):
            cv.coords(bar, 0, 0, max(0.0, ax(a)) * 160, 14)

        # touchpad
        self.tp.delete("f")
        fingers = 0
        if ntp > 0:
            nf = sdl2.SDL_GameControllerGetNumTouchpadFingers(c, 0)
            st = ctypes.c_uint8()
            x = ctypes.c_float(); y = ctypes.c_float(); p = ctypes.c_float()
            for i in range(nf):
                sdl2.SDL_GameControllerGetTouchpadFinger(c, 0, i, ctypes.byref(st),
                                                        ctypes.byref(x), ctypes.byref(y), ctypes.byref(p))
                if st.value:
                    fingers += 1
                    px, py = x.value * 380, y.value * 180
                    self.tp.create_oval(px - 10, py - 10, px + 10, py + 10, fill=ON, outline="", tags="f")
                    self.tp.create_text(px, py, text=str(i + 1), fill="#000", tags="f")
            self.tp_info.config(text=f"Palce na touchpadzie: {fingers}")
        else:
            self.tp_info.config(text="Touchpad niedostępny (pad przechwycony przez inny program? Steam/DS4Windows)")

        # czujniki
        parts = []
        data = (ctypes.c_float * 3)()
        if self.sensor_ok.get("gyro"):
            sdl2.SDL_GameControllerGetSensorData(c, sdl2.SDL_SENSOR_GYRO, data, 3)
            parts.append("Żyro  [rad/s]: " + "  ".join(f"{v:+6.2f}" for v in data))
        if self.sensor_ok.get("accel"):
            sdl2.SDL_GameControllerGetSensorData(c, sdl2.SDL_SENSOR_ACCEL, data, 3)
            parts.append("Akcel [m/s²]:  " + "  ".join(f"{v:+6.2f}" for v in data))
        self.sensors.config(text="\n".join(parts) or "Czujniki ruchu niedostępne")

    def rumble(self):
        if not self.ctrl:
            self.pad_msg.config(text="Brak pada.")
            return
        r = sdl2.SDL_GameControllerRumble(self.ctrl, 0xFFFF, 0xFFFF, 700)
        self.pad_msg.config(text="Wibracje: OK" if r == 0 else
                            "Wibracje: błąd - " + sdl2.SDL_GetError().decode(errors="replace"))

    def led(self):
        if not self.ctrl:
            self.pad_msg.config(text="Brak pada.")
            return
        r, g, b = LED_COLORS[self.led_i % len(LED_COLORS)]
        self.led_i += 1
        res = sdl2.SDL_GameControllerSetLED(self.ctrl, r, g, b)
        self.pad_msg.config(text=f"LED: ({r},{g},{b})" if res == 0 else
                            "LED: błąd - " + sdl2.SDL_GetError().decode(errors="replace"))

    # ---------------- audio ----------------
    def refresh_devices(self):
        self.stop_audio()
        try:
            sd._terminate()
            sd._initialize()
        except Exception:
            pass
        devs = sd.query_devices()
        # Na Linuksie wirtualne urządzenia serwera dźwięku (resampling, routing) idą na górę listy
        virt = ("pipewire", "pulse", "default")
        key = lambda it: (0 if it[1]["name"].lower() in virt else 1, it[1]["name"].lower())
        self.ins = sorted([(i, d) for i, d in enumerate(devs) if d["max_input_channels"] > 0], key=key)
        self.outs = sorted([(i, d) for i, d in enumerate(devs) if d["max_output_channels"] > 0], key=key)
        self.in_cb["values"] = [d["name"] for _, d in self.ins]
        self.out_cb["values"] = [d["name"] for _, d in self.outs]
        if self.ins and not self.in_var.get():
            self.in_cb.current(0)
        if self.outs and not self.out_var.get():
            self.out_cb.current(0)
        pad_mic = any("dualsense" in d["name"].lower() or "wireless controller" in d["name"].lower()
                      for _, d in self.ins)
        self.log("URZĄDZENIA wejścia: " + " | ".join(d["name"] for _, d in self.ins))
        self.audio_msg.config(text=("Mikrofon pada: WIDOCZNY" if pad_mic else
                                    "Mikrofon pada: brak (po Bluetooth to normalne, działa tylko po USB)"))
        self.show_dev_info()

    def sel(self, cb, lst):
        k = cb.current()
        return lst[k] if 0 <= k < len(lst) else (None, None)

    def describe(self, d):
        rate = int(d["default_samplerate"])
        hfp = "hands-free" in d["name"].lower() or rate <= 16000
        q = "tryb rozmów (HFP), słaba jakość" if hfp else "pełna jakość"
        return f"{d['name']}\n   {rate} Hz, {q}"

    def show_dev_info(self):
        _, di = self.sel(self.in_cb, self.ins)
        _, do = self.sel(self.out_cb, self.outs)
        t = []
        if di is not None:
            t.append("Wejście: " + self.describe(di))
        if do is not None:
            t.append("Wyjście: " + self.describe(do))
        self.dev_info.config(text="\n".join(t))

    def wasapi(self):
        return None  # WASAPI istnieje tylko na Windows

    def start_audio(self):
        self.stop_audio()
        ii, di = self.sel(self.in_cb, self.ins)
        oi, do = self.sel(self.out_cb, self.outs)
        if ii is None or oi is None:
            return
        in_ch = min(2, di["max_input_channels"])
        out_ch = min(2, do["max_output_channels"])
        rate = int(do["default_samplerate"])

        def cb(indata, outdata, frames, time_, status):
            m = indata[:, 0]
            p = float(np.abs(m).max()) if frames else 0.0
            self.peak = max(self.peak * 0.85, p)
            self.peak_win = max(self.peak_win, p)
            if status:
                self.audio_status.add(str(status))
            outdata[:] = m[:, None]

        ws = self.wasapi()
        try:
            self.stream = sd.Stream(device=(ii, oi), samplerate=rate, channels=(in_ch, out_ch),
                                    dtype="float32", latency="low", callback=cb,
                                    extra_settings=(ws, ws) if ws else None)
            self.stream.start()
            self.audio_msg.config(text=f"Odsłuch działa ({rate} Hz). Mów do mikrofonu.")
            self.log(f"AUDIO start: wejście='{di['name']}' ({int(di['default_samplerate'])} Hz, "
                     f"{in_ch} kan.) -> wyjście='{do['name']}' ({rate} Hz, {out_ch} kan.)")
        except Exception as e:
            self.stream = None
            self.audio_msg.config(text=f"Błąd odsłuchu: {e}")
            self.log(f"AUDIO BŁĄD startu: {e}")
        self.show_dev_info()

    def stop_audio(self):
        if self.stream:
            self.log("AUDIO stop")
            try:
                self.stream.stop(); self.stream.close()
            except Exception:
                pass
        self.stream = None
        self.peak = 0.0

    def tone(self):
        oi, do = self.sel(self.out_cb, self.outs)
        if oi is None:
            return
        rate = int(do["default_samplerate"])
        t = np.arange(int(rate * 1.2)) / rate
        sig = (0.15 * np.sin(2 * np.pi * 440 * t)).astype("float32")
        ch = min(2, do["max_output_channels"])
        ws = self.wasapi()
        try:
            sd.play(np.repeat(sig[:, None], ch, axis=1), rate, device=oi, extra_settings=ws)
            self.audio_msg.config(text="Ton testowy gra na: " + do["name"])
        except Exception as e:
            self.audio_msg.config(text=f"Błąd tonu: {e}")

    # ---------------- pętla ----------------
    def tick(self):
        ev = sdl2.SDL_Event()
        while sdl2.SDL_PollEvent(ctypes.byref(ev)):
            if ev.type == sdl2.SDL_CONTROLLERDEVICEADDED:
                self.open_ctrl(ev.cdevice.which)
            elif ev.type == sdl2.SDL_CONTROLLERDEVICEREMOVED:
                if ev.cdevice.which == self.inst_id:
                    self.close_ctrl()
            elif ev.type in (sdl2.SDL_CONTROLLERBUTTONDOWN, sdl2.SDL_CONTROLLERBUTTONUP):
                nm = self.btn_names.get(ev.cbutton.button, f"przycisk {ev.cbutton.button}")
                self.log(f"PRZYCISK {nm} {'WCIŚNIĘTY' if ev.type == sdl2.SDL_CONTROLLERBUTTONDOWN else 'puszczony'}")
            elif ev.type == sdl2.SDL_CONTROLLERAXISMOTION:
                a, v = ev.caxis.axis, ev.caxis.value / 32767.0
                trig = a in (sdl2.SDL_CONTROLLER_AXIS_TRIGGERLEFT, sdl2.SDL_CONTROLLER_AXIS_TRIGGERRIGHT)
                st = (1 if v > 0.1 else 0) if trig else (1 if v > 0.5 else -1 if v < -0.5 else 0)
                if self.axis_state.get(a, 0) != st:
                    self.axis_state[a] = st
                    names = ["LX", "LY", "RX", "RY", "L2", "R2"]
                    self.log(f"OŚ {names[a] if a < 6 else a} -> {st:+d} ({v:+.2f})")
            elif ev.type in (getattr(sdl2, "SDL_CONTROLLERTOUCHPADDOWN", -1),
                             getattr(sdl2, "SDL_CONTROLLERTOUCHPADUP", -1)):
                down = ev.type == sdl2.SDL_CONTROLLERTOUCHPADDOWN
                self.log(f"TOUCHPAD palec {ev.ctouchpad.finger + 1} {'dotyk' if down else 'puszczony'} "
                         f"x={ev.ctouchpad.x:.2f} y={ev.ctouchpad.y:.2f}")
        now = time.time()
        if self.stream and now - self.last_peak_log >= 1.0:
            p = self.peak_win
            db = 20 * np.log10(p) if p > 0 else -999
            extra = f" | statusy: {', '.join(self.audio_status)}" if self.audio_status else ""
            self.log(f"MIC poziom (max z 1 s): {p:.4f} = {db:.1f} dBFS"
                     f"{'  <-- CISZA' if p < 0.001 else ''}{extra}")
            self.peak_win = 0.0
            self.audio_status.clear()
            self.last_peak_log = now
        try:
            self.update_pad()
        except Exception as e:
            self.pad_msg.config(text=f"Błąd odczytu: {e}")
        self.lvl.coords(self.lvl_bar, 0, 0, min(1.0, self.peak * 1.4) * 420, 18)
        if not self.stream:
            self.peak *= 0.8
        self.root.after(16, self.tick)

    def close(self):
        self.stop_audio()
        if self.ctrl:
            sdl2.SDL_GameControllerClose(self.ctrl)
        sdl2.SDL_Quit()
        self.log("===== KONIEC programu =====")
        self.logf.close()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
