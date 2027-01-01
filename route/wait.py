"""Input only: wait through a door, a text, a level entry or the star menu until Mario can be steered again (B only while a text or menu is up). wait.py <in> <out> [lvl that must be reached]"""
import sys; a=sys.argv[1:]
from walk import *
s=Wk(a[0]); n=0; ok=0; last=None; L=int(a[2]) if len(a)>2 else s.lvl
while n<500:
    c=s.act; free=(c&0x1000)==0 and c!=0 and s.lvl==L and c not in(0x00001924,)
    if (c,s.lvl,s.area)!=last: last=(c,s.lvl,s.area); print(n,s.info(),flush=True)
    if free and n>3: break
    s.step(B if n%2 and not free else 0,0,0); n+=1
print("WAITED",n,s.info()); s.dump(a[1])
