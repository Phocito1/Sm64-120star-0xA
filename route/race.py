"""Beam search in the real game (core cm, from a stored point) for the fastest way to a spot: walking, dive + B rollout, swimming. A is refused on every input.
race.py <in.pkl> <out.pkl> <tri> <gx,gy,gz> <radius> <water|none> <beam> <workers> [max s] [end:<action hex,...> = the last goal is an action] [coins:n at the end] [stop = also try braking moves] [avoid:x,z,r ...] [via:x,y,z,r ...] [hp:n]"""
import sys,os,pickle,math,time,multiprocessing as mp
from pathlib import Path
A=sys.argv[1:]; WORK=Path(__file__).resolve().parent/'work'
def cfg():
    g=tuple(float(v) for v in A[3].split(",")); w=None if A[5]=="none" else float(A[5]); av=tuple(tuple(float(v) for v in a[6:].split(",")) for a in A if a.startswith("avoid:")); via=[tuple(float(v) for v in a[4:].split(",")) for a in A if a.startswith("via:")]
    return g,w,av,via
def init():
    global s,FS,GOALS,AR,AREA,q0
    
    import walk; globals().update({k:getattr(walk,k) for k in dir(walk) if not k.startswith("__") and k!='WORK'}); from field import Field
    g,w,av,via=cfg(); GOALS=[(v[:3],v[3]) for v in via]+[(g,float(A[4]))]; FS=[Field(str(WORK)+"/"+A[2],q[0],w,avoid=av) for q in GOALS]
    s=walk.Wk(A[0]); s.log=[]; AR=s.lvl; AREA=s.area
END=[int(x,16) for a in A if a.startswith("end:") for x in a[4:].split(",")]; COIN=int(next((a[6:] for a in A if a.startswith("coins:")),"0"))
def near(p,k):
    (x,y,z),r=GOALS[k]
    if END and k==len(GOALS)-1: return s.act in END and s.m.s16(G+0xA8)>=COIN
    if k==len(GOALS)-1 and s.m.s16(G+0xA8)<COIN: return False
    return math.hypot(p[0]-x,p[2]-z)<r and abs(p[1]-y)<160
def left(p,k):
    d=FS[k].left(p)
    for j in range(k+1,len(FS)): d+=FS[j].left(GOALS[j-1][0])
    return d
CTRL=lambda a:a in(0x04000440,0x0C400201,0x0C400205,0x04000445,0x0400047A)
def drive(mac,k):
    "one macro; returns False when the try is lost"
    kind,L,n,off=mac; f0=s.m.u32(T); lg=s.log
    def aim(b=0,L=L):
        t=FS[k].ahead(s.pos,L) if L<5000 else GOALS[k][0][::2]
        if t is None: return False
        p=s.pos; a=(ang(t[0]-p[0],t[1]-p[2])+off-s.cam)&0xffff; r=a*math.pi/32768; s.step(b,int(round(127*math.sin(r))),int(round(-127*math.cos(r)))); return True
    if kind=="stop":                                                       # brake on the spot: n = Z, B or nothing, L = stick back
        for i in range(45):
            if s.act in END: return True
            if n and i==0 and s.log and s.log[-1]>>16&n: s.step(0,0,0)
            b=n if n==Z or i==0 else 0
            if L and s.v>6: t=s.face+0x8000-s.cam&0xffff; q=t*math.pi/32768; s.step(b,int(round(127*math.sin(q))),int(round(-127*math.cos(q))))
            else: s.step(b,0,0)
        return s.act in END
    if kind=="w":
        for _ in range(n):
            if not aim(): return False
            if near(s.pos,k): break
    elif kind=="s":
        for i in range(n):
            t=FS[k].ahead(s.pos,L)
            if t is None: return False
            p=s.pos; d=s16(ang(t[0]-p[0],t[1]-p[2])+off-s.face); s.step(B if i%2==0 else 0,max(-80,min(80,int(-d/60))),-14)
            if not s.act&0x2000: break
    else:
        if s.v<29: return False
        if not aim(B): return False
        last=True
        for i in range(70):
            a=s.act; b=B if a==0x00880456 and not last else 0; last=bool(b)
            if i>2 and CTRL(a): break
            if not aim(b): return False
            if near(s.pos,k): break
        else: return False
    return True
def work(j):
    st,k,macs,hp0=j; o=[]
    for mac in macs:
        try:
            s.m.load(st); s.m.recompiler(True,True); s.log=[]; f0=s.m.u32(T)
            if not drive(mac,k): continue
            p=s.pos
            if (s.lvl!=AR or s.area!=AREA) and s.act not in END or s.hp<hp0 or s.act&0x1000 and not s.act&0x200 and s.act not in END: continue
            k2=k+near(p,k); end=k2==len(GOALS); d=0 if end else left(p,k2)
            if d>1e8: continue
            if COIN and not end: d+=14*max(0,COIN*k2/len(GOALS)-s.m.s16(G+0xA8)-.4)
            o.append((s.m.u32(T)-f0,d,k2,end,p,s.v,s.act,s.face,s.hp,list(s.log),s.m.save()))
        except (Dead,AssertionError): pass
    return o
if __name__=="__main__":
    K,NW=int(A[6]),int(A[7]); lim=float(A[8]) if len(A)>8 and A[8][0].isdigit() else 90; t0=time.time()
    import importlib; av=sys.argv; st,lg=pickle.load(open(str(WORK)+"/"+A[0],"rb")); SLK=float(next((a[4:] for a in A if a.startswith("slk:")),"8")); hp0=int(next((a[3:] for a in A if a.startswith("hp:")),"0"),16)
    from field import Field
    g,w,avd,via=cfg(); [Field(str(WORK)+"/"+A[2],q,w,avoid=avd) for q in [v[:3] for v in via]+[g]]          # fill the cache once
    macw=[("w",300,3,0),("w",700,3,0),("w",300,8,0),("w",300,3,0x700),("w",300,3,-0x700)]; macd=[("d",500,0,0),("d",250,0,0),("d",900,0,0),("d",600,0,0x600),("d",600,0,-0x600)]; macs=[("s",250,24,0),("s",600,24,0),("s",250,8,0)]
    with mp.get_context("spawn").Pool(NW,init) as P:
        B_={0:[(0,9e9,0,(0,0,0),0.,0x04000440,0,hp0,None,st)]}; best=None; nodes=[]; n=0; fr=0; say=0
        while B_ and time.time()-t0<lim:
            ks=sorted(B_)[:5]; L=[x for q in ks for x in B_.pop(q)]; jobs=[]
            for x in L:
                if best and x[0]+x[1]*.55>=best[0]: continue
                f,d,k,p,v,a,y,hp,nid,stt=x; ms=macs+macw[:2] if a&0x2000 else (macw if nid is None else macd+macw[:1]+macw[3:] if v>=29 else macw)
                if k==len(via) and d<14 and not a&0x2000: ms=ms+[('w',9000,6,0),('w',9000,20,0)]
                if "stop" in A and k==len(via) and d<30 and not a&0x2000: ms=ms+[("stop",0,0,0),("stop",1,0,0),("stop",0,0x2000,0),("stop",0,0x4000,0)]
                for c in (ms[::2],ms[1::2]): jobs.append(((stt,k,c,hp0),f,nid))
            for (r,(j,f,nid)) in zip(P.imap(work,[q[0] for q in jobs]),jobs):
                for df,d,k2,end,p,v,a,y,hp,l,stt in r:
                    n+=1; nodes.append((nid,l)); i=len(nodes)-1; F_=f+df
                    if end:
                        if best is None or F_<best[0]: best=(F_,i,stt,p,v,a); print("%.0fs REACHED in %d frames v %.0f act %08x pos %s"%(time.time()-t0,F_,v,a,[round(q) for q in p]),flush=True)
                        continue
                    B_.setdefault(F_//8,[]).append((F_,d,k2,p,v,a,y,hp,i,stt))
            mn=9e9                                                        # drop whoever is clearly behind somebody who is already further on
            for q in sorted(B_,reverse=True):
                B_[q]=[x for x in B_[q] if x[0]+x[1]<=mn+SLK]
                if B_[q]: mn=min(mn,min(x[0]+x[1] for x in B_[q]))
                else: del B_[q]
            for q in list(B_):                                            # keep the best few per time slice, one per small place
                seen={}
                for x in sorted(B_[q],key=lambda x:x[0]+x[1]-max(0,x[4]-32)*.25):
                    seen.setdefault((round(x[3][0]/70),round(x[3][2]/70),x[2]),x)
                    if len(seen)>=K: break
                B_[q]=list(seen.values())
            if time.time()-say>8 and B_: say=time.time(); x=min((x for q in B_.values() for x in q),key=lambda x:x[1]); print("%.0fs tries %d frame %d left %.0f at %s v %.0f act %08x leg %d hp %x"%(say-t0,n,x[0],x[1],[round(q) for q in x[3]],x[4],x[5],x[2],x[7]),flush=True)
        if best:
            o=[]; i=best[1]
            while i is not None: o=nodes[i][1]+o; i=nodes[i][0]
            assert not any(v&0x80000000 for v in o); pickle.dump((best[2],list(lg)+o),open(str(WORK)+"/"+A[1],"wb")); print("DONE %d frames, %d reads, tries %d, %.0fs -> %s"%(best[0],len(o),n,time.time()-t0,A[1]))
        else: print("NOT REACHED tries",n)
