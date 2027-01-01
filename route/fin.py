"""After the star: castle and save menu answered with START (never A) until the game has written the save. Writes the whole power-on file. fin.py <in.pkl> <out.json>"""
import sys; a=sys.argv[1:]
from walk import *
import json
s=Wk(a[0]); m=s.m; MOD=sym("gSaveFileModified"); last=None; was=False; done=None
for k in range(1200):
    busy=s.act&0x1000 or s.act&0x20000000; s.step(0x1000 if k%2==0 and busy and done is None and s.lvl==6 else 0); q=("%08x"%s.act,m.u8(MOD),s.stars,s.lvl)
    if q!=last: print(k,q,flush=True); last=q
    was=was or bool(m.u8(MOD))
    if was and not m.u8(MOD) and done is None: done=k; print("SAVE WRITTEN at",k,flush=True)
    if done is not None and k>done+10: break
full=[int(x) for x in s.log]
assert not any(x&0x80000000 for x in full),"A pressed"; assert done is not None,"not saved"
json.dump(dict(rom_sha1="9bef1128717f958171a4afac3ed78ee2bb4e86ce",start="power-on, blank EEPROM",unit="one u32 per controller poll: buttons<<16 | x<<8 | y",polls=len(full),input=["%08x"%x for x in full]),open(a[1],"w")); print("reads",len(full),"A 0, last vi",m.vi,"level",s.lvl,"HUD",s.stars,"coins",m.s16(G+0xA8))
