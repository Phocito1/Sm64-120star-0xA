"""The game with a controller, for the route search. Input only: nothing here writes the game's memory, and A is refused.
Save states are used to try things out. They are research only: a finished input file has to be played from power-on, without states."""
import ctypes as C, math, os, pathlib, pickle, struct, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; WORK = ROOT / "route/work"; WORK.mkdir(exist_ok=True); OUT = ROOT / "emulator/build"
ROM = os.environ.get("SM64_ROM", str(WORK / "baserom.us.z64"))   # your own US copy
B, Z, START, R, CL = 0x4000, 0x2000, 0x1000, 0x10, 0x02
SYM = dict(gMarioStates=0x8033B170, gCurrLevelNum=0x8032DDF8, gCurrAreaIndex=0x8033BACA, gGlobalTimer=0x8032D5D4, gSaveFileModified=0x8033B4A6, gObjectPool=0x8033D488)
sym = SYM.__getitem__; G, T = sym("gMarioStates"), sym("gGlobalTimer")
class Dead(Exception): pass
def pad(b=0, x=0, y=0): return (b & 0xffff) << 16 | (x & 0xff) << 8 | (y & 0xff)
def ang(dx, dz): return int(round(math.atan2(dx, dz) * 32768 / math.pi)) & 0xffff
def s16(v): return ((v & 0xffff) ^ 0x8000) - 0x8000
class N64:
    "one console per process"
    def __init__(s, phase=366):
        d = s.d = C.CDLL(str(OUT / "n64.dll")); d.n64_polls.restype = C.c_uint64
        for f in ("n64_r32", "n64_r16", "n64_r8", "n64_save_state"): getattr(d, f).restype = C.c_uint32
        if d.n64_init(ROM.encode(), str(OUT / "ares/mia/Firmware/Nintendo 64").encode(), b"", 0, 1): raise SystemExit("no start: is the ROM at " + ROM + " and has emulator/build.sh run?")
        for k, v in ((3, 32), (4, phase), (5, 5)): d.n64_rob_knob(C.c_int(k), C.c_longlong(v))
        s.vi = 0; s.recompiler(True, True)
    def frame(s, n=1):
        for _ in range(n): s.d.n64_frame()
        s.vi += n
    def recompiler(s, cpu, rsp): s.d.n64_recompiler(int(cpu), int(rsp))
    def pad(s, b=0, x=0, y=0): s.d.n64_pad(C.c_uint32(pad(b, x, y)))
    polls = property(lambda s: s.d.n64_polls())
    def u32(s, a): return s.d.n64_r32(C.c_uint32(a))
    def u16(s, a): return s.d.n64_r16(C.c_uint32(a))
    def u8(s, a): return s.d.n64_r8(C.c_uint32(a))
    def s16(s, a): return s16(s.u16(a))
    def f32(s, a): return struct.unpack(">f", struct.pack(">I", s.u32(a)))[0]
    def save(s):
        n = s.d.n64_save_state(); b = C.create_string_buffer(n); s.d.n64_state_copy(b); return s.vi, b.raw
    def load(s, q):
        s.vi, raw = q
        if s.d.n64_load_state(raw, len(raw)): raise RuntimeError("state refused")
class Wk:
    "Mario with a stick. f = stored point in route/work: (state, all controller reads from power-on up to it)"
    def __init__(s, f):
        s.m = m = N64(); m.frame(5); st, lg = pickle.load(open(WORK / f, "rb")); s.log = list(lg); m.load(st); m.recompiler(True, True)
    pos = property(lambda s: tuple(s.m.f32(G + 0x3C + 4 * i) for i in range(3))); act = property(lambda s: s.m.u32(G + 12)); face = property(lambda s: s.m.u16(G + 0x2E)); v = property(lambda s: s.m.f32(G + 0x54))
    lvl = property(lambda s: s.m.s16(sym("gCurrLevelNum"))); area = property(lambda s: s.m.s16(sym("gCurrAreaIndex"))); hp = property(lambda s: s.m.u16(G + 0xAE)); stars = property(lambda s: s.m.s16(G + 0xAA))
    cam = property(lambda s: s.m.u16(s.m.u32(s.m.u32(G + 0x90) + 0x24) + 2))
    def step(s, b=0, x=0, y=0, n=1):
        assert not b & 0x8000, "A pressed"
        for _ in range(n):
            m = s.m; p = m.polls; m.pad(b, x, y)
            for _i in range(600):
                m.frame()
                if m.polls != p: break
            else: raise Dead("no controller read")
            s.log += [pad(b, x, y)] * (m.polls - p)
    def info(s): return "lvl %d.%d act %08x pos %s v %.0f hp %x stars %d reads %d vi %d" % (s.lvl, s.area, s.act, [round(x) for x in s.pos], s.v, s.hp, s.stars, len(s.log), s.m.vi)
    def dump(s, f): pickle.dump((s.m.save(), list(s.log)), open(WORK / f, "wb"))
