"""Makes the start point of the route search: plays the finished file from power-on up to the landing in the castle lake (controller read 177277) and stores that point.
start.py [read] [name]      takes about half an hour"""
import sys; from walk import *
at = int(sys.argv[1]) if len(sys.argv) > 1 else 177277; name = sys.argv[2] if len(sys.argv) > 2 else "lake.pkl"
raw = (ROOT / "replay/120_star_0xA_memory_corruption.m64").read_bytes(); e = struct.unpack(">%dI" % ((len(raw) - 0x400) // 4), raw[0x400:]); m = N64(); on = back = False
while m.polls < at:
    i = m.polls; w = e[i]; m.pad(w >> 16, w >> 8, w); idle = m.u32(0xA4040010) & 1
    if not on and i >= 150761 and idle: m.recompiler(0, 0); on = True
    if on and not back and i >= 151090 and idle: m.recompiler(1, 1); back = True
    m.frame()
    if m.vi % 20000 == 0: print("read", m.polls, "of", at, flush=True)
pickle.dump((m.save(), list(e[:at])), open(WORK / name, "wb")); print("stored", name, "vi", m.vi, "Mario", [round(m.f32(G + 0x3C + 4 * k)) for k in range(3)])
