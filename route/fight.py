"""King Bob-omb by search in the real game, input only, A refused. One stage = until he loses a health point (or until the text, then the first throw). Random tries, the best ones are changed a little and tried again.
fight.py <in> <out> <workers> <seconds per stage> <stages> [seed]"""
import sys,pickle,math,time,random,multiprocessing as mp
A=sys.argv[1:]; ROOT=str(__import__("pathlib").Path(__file__).resolve().parent/"work"); CX,CZ=2450.,-5000.
def init():
    global s,king
    
    import walk; globals().update({k:getattr(walk,k) for k in dir(walk) if not k.startswith("__")})
    s=walk.Wk(A[0]); m=s.m; s.log=[]; king=None; P=sym("gObjectPool")
    for i in range(240):
        o=P+i*0x260
        if m.u16(o+0x74)&1 and abs(m.f32(o+0x164)-1636)<3 and abs(m.f32(o+0x16C)+5567)<3: king=o
def new(r): return dict(side=r.choice((-1,1)),off0=r.uniform(-.9,.9),beta=r.uniform(65,150),R=r.uniform(40,200),dp=r.uniform(120,230),turn=r.choice((0,0,0,2,5,8,12)),phi=r.uniform(-1.6,1.6),rho=r.uniform(0,330),lead=r.uniform(0,1),dive=r.random()<.5,mag=r.uniform(.6,1),near=r.uniform(150,420))
def mut(r,p):
    q=dict(p); n=new(r)
    for k in r.sample(list(q),r.choice((1,1,2,3))):
        q[k]=n[k] if isinstance(q[k],(bool,int)) or r.random()<.25 else q[k]+(n[k]-q[k])*r.uniform(0,.35)
    return q
def work(j):
    st,p,hpm=j; m=s.m; m.load(st); m.recompiler(True,True); s.log=[]; f0=m.u32(T); K=lambda:(m.u32(king+0x14C),m.u32(king+0x150),m.u32(king+0x184),m.f32(king+0xA0),m.f32(king+0xA4),m.f32(king+0xA8),m.u32(king+0xC8)&0xffff); h0=K()[2] or 3; started=K()[0]!=0; tc=0; last=False; mile=[]
    def go(x,z,b=0,mag=1.):
        nonlocal last
        if b and last: b=0
        last=bool(b); q=s.pos; a=(ang(x-q[0],z-q[2])-s.cam)&0xffff; r=a*math.pi/32768; s.step(b,int(round(127*mag*math.sin(r))),int(round(-127*mag*math.cos(r))))
    def still(b=0):
        nonlocal last
        if b and last: b=0
        last=bool(b); s.step(b,0,0)
    try:
        for n in range(520):
            a,sub,h,x,y,z,yaw=K(); q=s.pos; c=s.act; d=math.hypot(x-q[0],z-q[2])
            if s.lvl!=9 or q[1]<4150 or s.hp<hpm or a in(3,5): return None
            if a==4 and y<4100: return None
            if a in(6,7,8) and h<h0 or a in(7,8):
                return m.u32(T)-f0,math.hypot(x-CX,z-CZ),p,(x,z),q,a,h,list(s.log),m.save(),mile
            if c&0x20000000 or c in(0x20001306,0x20001305): still(B); continue
            held=m.u32(G+0x7C)==king
            if held:
                tc+=1
                if tc==1: mile.append(m.u32(T)-f0)
                if c==0x08000208 or c==0x08000207 or c&0x1ff in(0x47,0x08) :
                    if p["turn"]>0 and tc<200 and n and (s_turn:=mile.count(-1))<p["turn"]: mile.append(-1); go(CX,CZ)
                    else: still(B)
                else: still(B if c!=0x00000383 else 0)
                continue
            if a==0:                                                       # not started: run past his side
                w=ang(x-q[0],z-q[2])+p["off0"]*0x2000; r=w*math.pi/32768; fast=p["dive"] and c==0x04000440 and s.v>=29 and d>p["near"]+350
                go(q[0]+500*math.sin(r),q[2]+500*math.cos(r),B if fast or c==0x00880456 else 0); continue
            if a==2:
                off=s16(ang(q[0]-x,q[2]-z)-yaw)
                if abs(off)>0x2b00 and d<p["dp"] and abs(s16(ang(x-q[0],z-q[2])-s.face))<0x2a00 and c in(0x04000440,0x0C400201,0x0C400205,0x04000445): go(x,z,B); continue
                if abs(off)>p["beta"]*182: go(x,z); continue
                w=(yaw+p["side"]*int(p["beta"]*182))*math.pi/32768; go(x+p["R"]*math.sin(w),z+p["R"]*math.cos(w),B if c==0x00880456 else 0); continue
            if a in(4,6,1):                                                # wait next to him, on the outer side
                out=ang(x-CX,z-CZ) if math.hypot(x-CX,z-CZ)>150 else ang(q[0]-x,q[2]-z); w=(out+int(p["phi"]*10430))*math.pi/32768; rr=p["rho"] if a==6 and sub==2 or a==6 and sub==1 and p["lead"]>.5 else max(p["rho"],230); tx,tz=x+rr*math.sin(w),z+rr*math.cos(w)
                if math.hypot(tx-q[0],tz-q[2])>35: go(tx,tz,0,p["mag"])
                else: still()
                continue
            still()
    except (Dead,AssertionError): return None
if __name__=="__main__":
    NW,sec,ST=int(A[2]),float(A[3]),int(A[4]); rnd=random.Random(int(A[5]) if len(A)>5 else 1); st,lg=pickle.load(open(ROOT+"/"+A[0],"rb")); E=[(0,st,list(lg))]
    with mp.get_context("spawn").Pool(NW,init) as P:
        for stage in range(ST):
            t0=time.time(); pool=[]; n=0; J=[]
            while time.time()-t0<sec:
                J=[]
                for _ in range(NW*4):
                    if pool and rnd.random()<.7: g=pool[min(len(pool)-1,int(rnd.expovariate(.35)))]; J.append((g[1],(E[g[1]][1],mut(rnd,g[2]),0x200)))
                    else: i=rnd.randrange(len(E)); J.append((i,(E[i][1],new(rnd),0x200)))
                for (i,_),r in zip(J,P.imap(work,[j[1] for j in J],chunksize=1)):
                    n+=1
                    if r: f,dc,p,kp,mp_,a,h,l,stt,mile=r; pool.append((E[i][0]+f+max(0,dc-500)*.03,i,p,f,l,stt,kp,mp_,a,h,mile))
                pool.sort(key=lambda g:g[0]); pool=pool[:24]
            if not pool: print("stage",stage,"nothing in",n); sys.exit(1)
            g=pool[0]; print("stage %d: %d tries, best %d frames (total %d), king at %s, Mario %s, action %d health %d, grab at %s, %s"%(stage,n,g[3],E[g[1]][0]+g[3],[round(v) for v in g[6]],[round(v) for v in g[7]],g[8],g[9],[v for v in g[10] if v>=0],{k:round(v,2) if isinstance(v,float) else v for k,v in g[2].items()}),flush=True)
            N=[]
            for g in pool:
                if all(abs(g[0]-u[3])>.01 for u in N): N.append((E[g[1]][0]+g[3],g[5],E[g[1]][2]+g[4],g[0]))
                if len(N)>=5: break
            E=[u[:3] for u in N]
    assert not any(v&0x80000000 for v in E[0][2][len(lg):]); pickle.dump((E[0][1],E[0][2]),open(ROOT+"/"+A[1],"wb")); pickle.dump([(u[0],u[1],u[2]) for u in E],open(ROOT+"/"+A[1]+".all","wb")); print("DONE total",[u[0] for u in E])
