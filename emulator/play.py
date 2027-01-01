"""Play the input file from power-on in the changed ares, print what happens, and optionally record the video.

    python emulator/play.py <your US ROM.z64> [file.m64 or .json] [--video out.mp4] [--stop <video frame>]

Only controller input goes in. The game's memory is read, never written, and no save state is loaded. A file that presses A is refused.
The settings of this run are the defaults: sound clock start 366, exact (interpreter) mode from controller read 150761 to 151090.
Takes about half an hour without video. Needs Windows, Python 3.9 or newer and nothing else (build.sh has to run first).
"""
import argparse, ctypes as C, hashlib, json, pathlib, struct, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "build"
REPLAY = HERE.parent / "replay/120_star_0xA_memory_corruption.m64"
SHA1 = "9bef1128717f958171a4afac3ed78ee2bb4e86ce"
NAME, RATE = "120 star 0xA memory corruption", 59.826  # video frames per second
# addresses in the US version
LEVEL, MARIO, SAVE_CHANGED = 0x8032DDF8, 0x8033B170, 0x8033B4A6
STAR_BYTES = [0x80207708, *range(0x8020770C, 0x80207725)]  # file A: castle stars, then one byte per course
LEVELS = {1: "title and menus", 6: "castle", 9: "Bob-omb Battlefield", 16: "castle grounds"}

p = argparse.ArgumentParser()
p.add_argument("rom"), p.add_argument("m64", nargs="?", default=str(REPLAY)), p.add_argument("--video")
p.add_argument("--stop", type=int), p.add_argument("--phase", type=int, default=366)
p.add_argument("--exact", type=int, nargs=2, default=(150761, 151090), metavar=("FROM", "TO"))
a = p.parse_args()

if hashlib.sha1(pathlib.Path(a.rom).read_bytes()).hexdigest() != SHA1:
    sys.exit("This is not the US version as a big-endian .z64 file (SHA-1 " + SHA1 + ").")
raw = pathlib.Path(a.m64).read_bytes()
if a.m64.endswith(".json"):  # as written by route/fin.py
    pads = tuple(int(v, 16) for v in json.loads(raw)["input"])
elif raw[:4] != b"M64\x1a" or struct.unpack_from("<H", raw, 0x1C)[0] != 2:
    sys.exit("This is not an .m64 file that starts at power-on.")
else:
    pads = struct.unpack_from(f">{struct.unpack_from('<I', raw, 0x18)[0]}I", raw, 0x400)
if any(v & 0x80000000 for v in pads):
    sys.exit("This file presses A.")

d = C.CDLL(str(OUT / "n64.dll"))
d.n64_polls.restype = C.c_uint64
for f in ("n64_r32", "n64_r16", "n64_r8", "n64_image", "n64_sound"):
    getattr(d, f).restype = C.c_uint32
if d.n64_init(str(a.rom).encode(), str(OUT / "ares/mia/Firmware/Nintendo 64").encode(), b"", 0, 1):
    sys.exit("The emulator did not start.")
for knob, value in ((3, 32), (4, a.phase), (5, 5)):  # console sound model, see README.md
    d.n64_rob_knob(C.c_int(knob), C.c_longlong(value))
d.n64_recompiler(1, 1)


def u32(x): return d.n64_r32(C.c_uint32(x))
def s16(x): return (d.n64_r16(C.c_uint32(x)) ^ 0x8000) - 0x8000
def u8(x): return d.n64_r8(C.c_uint32(x))
def stars(): return sum(bin(u8(x) & 127).count("1") for x in STAR_BYTES)


def say(text):
    s = vi / RATE
    print(f"frame {vi:6}  {int(s // 3600)}:{int(s // 60 % 60):02}:{s % 60:05.2f}  read {polls:6}  {text}", flush=True)


enc = subprocess.Popen([str(OUT / "enc.exe"), a.video], stdin=subprocess.PIPE) if a.video else None
px, snd = (C.c_uint32 * (2560 * 2304))(), (C.c_int16 * 400000)()


def side(kind, other):  # texts and quick parts of the video, if they lie beside the input file
    f = pathlib.Path(a.m64).with_suffix(f".{kind}.json")
    return json.loads(f.read_text("utf-8")) if a.video and f.exists() else other


steps, fast = side("steps", [[0, "", ""]]), side("fast", [])


def put(w, h, samples, lines, pressed, picture, sound):
    text = "\n".join(lines).encode("utf-16le")
    for part in (struct.pack("<5I", w, h, samples, len(text), pressed), picture, sound, text):
        enc.stdin.write(part)


if enc:
    for lines, seconds in (((NAME, "Executed in a modified Ares v148, replay in description."), 5), (("Welcome to 2027.",), 3.5)):
        for _ in range(int(seconds * 60)):
            put(1, 1, 800, lines, 0, bytes(4), bytes(3200))

vi = polls = skipped = 0
exact = back = marked = written = False
done, old, moved, began, told = None, None, 0, time.time(), time.time()
while True:
    i = polls
    d.n64_pad(C.c_uint32(pads[min(i, len(pads) - 1)]))
    idle = u32(0xA4040010) & 1  # switch only while the sound chip rests
    if not exact and i >= a.exact[0] and idle:
        d.n64_recompiler(0, 0); exact = True; say("exact mode on")
    if exact and not back and i >= a.exact[1] and idle:
        d.n64_recompiler(1, 1); back = True; say("exact mode off")
    d.n64_frame()
    vi += 1
    now = d.n64_polls()
    if now != polls:
        polls, moved = now, vi
    if polls:  # before the first controller read the memory is not set up
        state = dict(level=s16(LEVEL), saved_stars=stars(), counter=s16(MARIO + 0xAA), coins=s16(MARIO + 0xA8), save_changed=u8(SAVE_CHANGED))
        for k, v in state.items():
            if old is None or v != old[k]:
                say(f"{k.replace('_', ' ')}: {v} {LEVELS.get(v, '') if k == 'level' else ''}")
        old = state
        if state["counter"] == 120 and state["save_changed"]:
            marked = True
        written = marked and not state["save_changed"]
    if done is None and polls >= len(pads):
        done = vi
        say("last input")
    if time.time() - told > 120:
        told = time.time(); print(f"   ... frame {vi}, {100 * polls / len(pads):.0f} %", flush=True)
    if enc:
        n = d.n64_sound(snd, len(snd))
        quick = any(x <= i < y for x, y in fast)
        skipped += quick
        if not quick or skipped % 60 == 0:
            wh = d.n64_image(px, len(px))
            w, h = wh >> 16, wh & 0xFFFF
            ok = w > 1 and h > 1
            v = struct.unpack(">f", struct.pack(">I", u32(MARIO + 0x54)))[0] if polls else 0.0
            v = v if abs(v) < 1e9 else 0.0
            note = "normal run: 32" if abs(v) < 1000 else f"{round(abs(v) / 32):,} times a normal run"
            step = [x for x in steps if x[0] <= i][-1]
            s = vi / RATE
            lines = (NAME, "Game frozen" if polls and vi - moved > 120 else step[1], step[2], f"{round(v):,}", note, str(stars() if polls else 0),
                     f"{int(s // 3600)}:{int(s // 60 % 60):02}:{s % 60:05.2f}", "60x speed" if quick else "")
            put(w if ok else 2, h if ok else 2, 802 if quick else n, lines, pads[i - 1] if 0 < i <= len(pads) else 0,
                memoryview(px).cast("B")[:w * h * 4] if ok else bytes(16), bytes(802 * 4) if quick else memoryview(snd).cast("B")[:n * 4])
    if polls and vi - moved > 400:
        say("FROZEN: the game no longer reads the controller")
        break
    if a.stop and vi >= a.stop or done and vi > done + 420:
        say("stopped, game still running")
        break
if enc:
    enc.stdin.close()
    enc.wait()
if old:
    print("RESULT", "PASS" if done and vi - moved < 10 and old["saved_stars"] == old["counter"] == 120 and written else "not complete or failed", old, f"{time.time() - began:.0f} s")
