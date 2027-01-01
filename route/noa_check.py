"""Refuse any input file with an A press. noa_check.py <file.json|file.m64> [...]   Exit code 1 if A is pressed in any of them, on any controller sample."""
import json, struct, sys
def reads(p):
    if p.lower().endswith(".m64"):
        b = open(p, "rb").read(); assert b[:4] == b"M64\x1a", "not an m64"; return list(struct.unpack(">%dI" % ((len(b) - 0x400) // 4), b[0x400:]))
    return [int(x, 16) for x in json.load(open(p))["input"]]
def guard(e):
    bad = [i for i, x in enumerate(e) if x & 0x80000000]
    if bad: raise SystemExit("A PRESSED at reads %s (%d in all)" % (bad[:5], len(bad)))
    return e
if __name__ == "__main__":
    rc = 0
    for p in sys.argv[1:]:
        e = reads(p); n = sum(1 for x in e if x & 0x80000000); rc |= n > 0; print("FAIL" if n else "OK  ", p, "reads", len(e), "with A:", n)
    sys.exit(rc)
