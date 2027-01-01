"""Last stage by search, input only: from the king's last hit (several candidates) place Mario while the king falls, keep his speed through the text and the star scene, then dive + B rollout into the star. starend.py <in .all file> <out> <workers> <seconds> [seed]"""
import sys,pickle,math,time,random,multiprocessing as mp
A=sys.argv[1:]; ROOT=str(__import__("pathlib").Path(__file__).resolve().parent/"work"); SX,SZ=2000.,-4500.
def init():
    global s
    
    import walk; globals().update({k:getattr(walk,k) for k in dir(walk) if not k.startswith("__")})
    s=walk.Wk("R.12.pkl"); s.log=[]
def new(r): return dict(x=r.uniform(1500,2700),z=r.uniform(-5300,-3900),dv=r.randint(150,620),off=r.uniform(-.3,.3),wait=r.choice((0,0,0,2,4,8)),d1=r.random()<.4,roll=r.choice((0,0,1,2)))
def mut(r,p):
    q=dict(p); n=new(r)
    for k in r.sample(list(q),r.choice((1,1,2))): q[k]=n[k] if isinstance(q[k],(bool,int)) and k!="dv" or r.random()<.2 else type(q[k])(q[k]+(n[k]-q[k])*r.uniform(0,.3))
    return q
def work(j):
    st,p=j; m=s.m; m.load(st); m.recompiler(True,True); s.log=[]; f0=m.u32(T); h0=m.s16(G+0xAA); last=False; seen=0; free=0; sl=0; prev=None; stuck=0
    def go(x,z,b=0):
        nonlocal last
        if b and last: b=0
        last=bool(b); q=s.pos; a=(ang(x-q[0],z-q[2])-s.cam)&0xffff; r=a*math.pi/32768; s.step(b,int(round(127*math.sin(r))),int(round(-127*math.cos(r))))
    def still(b=0):
        nonlocal last
        if b and last: b=0
        last=bool(b); s.step(b,0,0)
    try:
        for n in range(620):
            c=s.act; q=s.pos; d=math.hypot(SX-q[0],SZ-q[2])
            if m.s16(G+0xAA)!=h0: return m.u32(T)-f0,p,list(s.log),m.save(),q,s.v,m.s16(G+0xAA)
            if s.lvl!=9 or q[1]<4200 or s.hp<0x200: return None
            if c&0x20000000 or c==0x20001306: seen=1; still(B); continue
            if not seen:
                if math.hypot(p["x"]-q[0],p["z"]-q[2])<60: p2=(SX,SZ)
                else: p2=(p["x"],p["z"])
                go(*p2,b=B if c==0x00880456 or p["d1"] and s.v>=29 and c==0x04000440 else 0); continue
            if free==0 and c==0x0C400201 or c==0x0C400205 and free==0:      # scene: hold the stick towards the star, nothing moves until the game lets go
                go(SX,SZ); continue
            free+=1
            if free<=p["wait"]: go(SX,SZ); continue
            w=ang(SX-q[0],SZ-q[2])+int(p["off"]*0x2000); r=w*math.pi/32768; t=(q[0]+600*math.sin(r),q[2]+600*math.cos(r))
            if c==0x04000440: go(SX,SZ,B if s.v>=29 and d<p["dv"]+150 else 0)
            elif c==0x00880456: sl+=1; go(SX,SZ,B if sl>p["roll"] else 0)
            else: go(SX,SZ)
    except (Dead,AssertionError): return None
if __name__=="__main__":
    E=pickle.load(open(ROOT+"/"+A[0],"rb")); rnd=random.Random(int(A[4]) if len(A)>4 else 3); pool=[]; n=0; t0=time.time(); NW=int(A[2])
    with mp.get_context("spawn").Pool(NW,init) as P:
        while time.time()-t0<float(A[3]):
            J=[]
            for _ in range(NW*3):
                if pool and rnd.random()<.7: g=pool[min(len(pool)-1,int(rnd.expovariate(.4)))]; J.append((g[1],(E[g[1]][1],mut(rnd,g[2]))))
                else: i=rnd.randrange(len(E)); J.append((i,(E[i][1],new(rnd))))
            for (i,_),r in zip(J,P.imap(work,[j[1] for j in J],chunksize=1)):
                n+=1
                if r: pool.append((E[i][0]+r[0],i,r[1])+r[2:])
            pool.sort(key=lambda g:g[0]); pool=pool[:20]
            if pool: g=pool[0]; print("%.0fs tries %d best total %d (this part %d) star at %s v %.0f HUD %d %s"%(time.time()-t0,n,g[0],g[0]-E[g[1]][0],[round(v) for v in g[5]],g[6],g[7],g[2]),flush=True)
    if pool:
        g=pool[0]; l=E[g[1]][2]+g[3]; assert not any(v&0x80000000 for v in g[3]); pickle.dump((g[4],l),open(ROOT+"/"+A[1],"wb")); print("DONE",g[0])
    else: print("NOTHING in",n)
