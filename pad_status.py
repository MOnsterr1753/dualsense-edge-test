"""Tylko odczyt: stan gniazda słuchawkowego i wyciszenia z raportu USB DualSense Edge."""
import ctypes
import sdl2

sdl2.SDL_hid_init()
paths = []
head = sdl2.SDL_hid_enumerate(0x054C, 0x0DF2)
node = head
while node:
    paths.append(node.contents.path)
    node = node.contents.next
sdl2.SDL_hid_free_enumeration(head)

for path in paths:
    print("\n", path.decode(errors="replace"))
    h = sdl2.SDL_hid_open_path(path, 0)
    if not h:
        print("  nie udalo sie otworzyc")
        continue
    buf = (ctypes.c_ubyte * 128)()
    n = sdl2.SDL_hid_read_timeout(h, buf, len(buf), 1000)
    if n <= 0:
        print("  brak danych (to lacze jest nieaktywne)")
    else:
        # USB: raport 0x01, bajt 54; Bluetooth: raport 0x31, dane przesuniete o 1
        off = 54 if buf[0] == 0x01 and n == 64 else 55 if buf[0] == 0x31 else None
        print(f"  raport 0x{buf[0]:02X}, {n} bajtow")
        if off:
            s = buf[off]
            print("  sluchawki w gniezdzie:", bool(s & 0x01))
            print("  mikrofon w gniezdzie:", bool(s & 0x02))
            print("  mikrofon wyciszony:", bool(s & 0x04))
    sdl2.SDL_hid_close(h)
sdl2.SDL_hid_exit()
