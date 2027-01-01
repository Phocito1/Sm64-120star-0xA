"""Writes the collision triangles the search needs, from YOUR copy of the SM64 decompilation (https://github.com/n64decomp/sm64). They are game data, so they are not in this repository.
export_tris.py <decomp folder>     makes route/work/castle_grounds.1.tri, castle_inside.1.tri and bob.1.tri"""
import re, sys; from walk import WORK; from pathlib import Path
R = Path(sys.argv[1]); T = {m[1]: int(m[2], 16) for m in re.finditer(r"(?m)^\s*#define\s+(SURFACE_\w+)\s+(0x[0-9A-Fa-f]+)", (R / "include/surface_terrains.h").read_text())}
CLASS = {0: {"SURFACE_NOT_SLIPPERY", "SURFACE_HARD_NOT_SLIPPERY", "SURFACE_SWITCH"}, 2: {"SURFACE_SLIPPERY", "SURFACE_NOISE_SLIPPERY", "SURFACE_HARD_SLIPPERY", "SURFACE_NO_CAM_COL_SLIPPERY"},
         3: {"SURFACE_VERY_SLIPPERY", "SURFACE_ICE", "SURFACE_HARD_VERY_SLIPPERY", "SURFACE_NOISE_VERY_SLIPPERY_73", "SURFACE_NOISE_VERY_SLIPPERY_74", "SURFACE_NOISE_VERY_SLIPPERY", "SURFACE_NO_CAM_COL_VERY_SLIPPERY"}}
for name, area in (("castle_grounds", 1), ("castle_inside", 1), ("bob", 1)):
    t = re.sub(r"/\*.*?\*/|//[^\n]*", "", (R / f"levels/{name}/areas/{area}/collision.inc.c").read_text(), flags=re.S); V, tr, w, ty = [], [], [], None
    for m in re.finditer(r"(COL_\w+)\(([^)]*)\)", t):
        a = [x.strip() for x in m[2].split(",")]
        if m[1] == "COL_VERTEX": V.append(tuple(int(x, 0) for x in a))
        elif m[1] == "COL_TRI_INIT": ty = a[0]
        elif m[1] in ("COL_TRI", "COL_TRI_SPECIAL"): tr.append((ty,) + tuple(int(x, 0) for x in a[:3]))
        elif m[1] == "COL_WATER_BOX": w.append(tuple(int(x, 0) for x in a))
    with open(WORK / f"{name}.{area}.tri", "w") as f:
        print(len(tr), len(w), file=f)
        for ty, a, b, c in tr:
            k = next((k for k, s in CLASS.items() if ty in s), 1); two = (T.get(ty, 0), k) if name != "bob" else (0, 19 if k in (2, 3) else 1)   # bob: 19 = slippery, the search keeps off it
            print(*two, *V[a], *V[b], *V[c], file=f)
        for b in w: print(*b, file=f)
    print(name, len(tr), "triangles")
