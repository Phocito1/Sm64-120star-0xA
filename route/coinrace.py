"""Beam search: take the 8 ring coins in any order and leave towards the next goal. Real game, input only, A refused. coinrace.py <in> <out> <tri> <gx,gy,gz next goal> <beam> <workers> <max s>"""
import sys,pickle,math,time,multiprocessing as mp
A=sys.argv[1:]; ROOT=str(__import__("pathlib").Path(__file__).resolve().parent/"work"); RING=[(-6060+300*math.sin(i*math.pi/4),-5340+300*math.cos(i*math.pi/4)) for i in range(8)]
def init():
    global s,F
    
    import walk; globals().update({k:getattr(walk,k) for k in dir(walk) if not k.startswith("__")}); from field import Field
    F=Field(ROOT+"/"+A[2],tuple(float(v) for v in A[3].split(","))); s=walk.Wk(A[0]); s.log=[]
def tour(p,rem):
    d=0; x,z=p[0],p[2]; rem=set(rem); first=True
    while rem:
        j=min(rem,key=lambda j:math.hypot(RING[j][0]-x,RING[j][1]-z)); q=math.hypot(RING[j][0]-x,RING[j][1]-z); d+=max(0,q-(110 if first else 60)); first=False; x,z=RING[j]; rem.discard(j)
    return d/33,(x,p[1],z)
def work(j):
    st,rem,mac=j; kind,tg,n,off=mac; s.m.load(st); s.m.recompiler(True,True); s.log=[]; f0=s.m.u32(T); c=s.m.s16(G+0xA8); rem=set(rem)
    def aim(b=0):
        p=s.pos; a=(ang(tg[0]-p[0],tg[1]-p[2])+off-s.cam)&0xffff; r=a*math.pi/32768; s.step(b,int(round(127*math.sin(r))),int(round(-127*math.cos(r))))
        c2=s.m.s16(G+0xA8)
        if c2>c0[0]:
            for _ in range(c2-c0[0]):
                if rem: rem.discard(min(rem,key=lambda j:math.hypot(RING[j][0]-s.pos[0],RING[j][1]-s.pos[2])))
            c0[0]=c2
    c0=[c]
    try:
        if kind=="w":
            for _ in range(n): aim()
        else:
            if s.v<29: return
            aim(B); last=True
            for i in range(60):
                b=B if s.act==0x00880456 and not last else 0; last=bool(b)
                if i>2 and s.act in(0x04000440,0x0C400201,0x04000445): break
                aim(b)
    except (Dead,AssertionError): return
    p=s.pos
    if s.lvl!=9 or p[1]<980 or s.act&0x1000: return
    t,q=tour(p,rem); d=F.left(q)
    if d>1e8: return
    return s.m.u32(T)-f0,t+d-max(0,s.v-25)*.2,tuple(sorted(rem)),p,s.v,s.act,s.hp,list(s.log),s.m.save(),not rem and s.act==0x04000440
if __name__=="__main__":
    K,NW,lim=int(A[4]),int(A[5]),float(A[6]); t0=time.time(); st,lg=pickle.load(open(ROOT+"/"+A[0],"rb")); B_={0:[(0,9e9,tuple(range(8)),(0,0,0),0.,None,st)]}; nodes=[]; best=None; n=0; say=0
    from field import Field; Field(ROOT+"/"+A[2],tuple(float(v) for v in A[3].split(",")))
    with mp.get_context("spawn").Pool(NW,init) as P:
        while B_ and time.time()-t0<lim:
            L=[x for q in sorted(B_)[:4] for x in B_.pop(q)]; J=[]
            for x in L:
                if best and x[0]+x[1]>=best[0]-1: continue
                f,e,rem,p,v,nid,stt=x; p=p if nid is not None else tuple(float(v) for v in A[7].split(',')); near=sorted(rem,key=lambda j:math.hypot(RING[j][0]-p[0],RING[j][1]-p[2]))[:3]; far=math.hypot(RING[near[0]][0]-p[0],RING[near[0]][1]-p[2])>500
                ms=[("w",RING[j],n_,o) for j in near for n_,o in (((4,0),) if not far else ((8,0),))]+[("w",RING[near[0]],4,0xA00),("w",RING[near[0]],4,-0xA00)]
                if v>=29: ms+=[("d",RING[j],0,o) for j in near[:2] for o in ((0,) if not far else (0,0x300,-0x300))]
                J+=[((stt,rem,c),f,nid) for c in ms]
            for r,(j,f,nid) in zip(P.imap(work,[q[0] for q in J]),J):
                if not r: continue
                df,e,rem,p,v,a,hp,l,stt,end=r; n+=1; nodes.append((nid,l)); i=len(nodes)-1
                if end:
                    if best is None or f+df+e<best[0]: best=(f+df+e,i,stt,f+df,p,v); print("%.0fs 8 COINS in %d frames, whole way %.0f, at %s v %.0f"%(time.time()-t0,f+df,best[0],[round(q) for q in p],v),flush=True)
                elif rem: B_.setdefault((f+df)//6,[]).append((f+df,e,rem,p,v,i,stt))
            mn=9e9
            for q in sorted(B_,reverse=True):
                B_[q]=[x for x in B_[q] if x[0]+x[1]<=mn+10]
                if B_[q]: mn=min(mn,min(x[0]+x[1] for x in B_[q]))
                else: del B_[q]
            for q in list(B_):
                seen={}
                for x in sorted(B_[q],key=lambda x:x[0]+x[1]):
                    seen.setdefault((round(x[3][0]/60),round(x[3][2]/60),x[2]),x)
                    if len(seen)>=K: break
                B_[q]=list(seen.values())
            if time.time()-say>10 and B_: say=time.time(); x=min((x for q in B_.values() for x in q),key=lambda x:x[0]+x[1]); print("%.0fs tries %d frame %d est %.0f coins left %s at %s v %.0f"%(say-t0,n,x[0],x[0]+x[1],x[2],[round(q) for q in x[3]],x[4]),flush=True)
    if best:
        o=[]; i=best[1]
        while i is not None: o=nodes[i][1]+o; i=nodes[i][0]
        assert not any(v&0x80000000 for v in o); pickle.dump((best[2],list(lg)+o),open(ROOT+"/"+A[1],"wb")); print("DONE",best[3],"frames, tries",n)
    else: print("NOT REACHED",n)
