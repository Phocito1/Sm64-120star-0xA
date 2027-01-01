"""Frames-to-goal field on a level's real triangles (several floors per cell). Used only to rank tries; the game itself decides what is possible."""
import math,heapq,pickle,hashlib,os,pathlib
WORK=pathlib.Path(__file__).resolve().parent/'work'
SW,LAND=7.,46.
def tris(f):
    o=[]
    for l in open(f).read().split("\n")[1:]:
        q=l.split()
        if len(q)<11: continue
        v=[float(a) for a in q[-9:]]; a,b,c=v[:3],v[3:6],v[6:]; u=[b[i]-a[i] for i in range(3)]; w=[c[i]-b[i] for i in range(3)]
        n=(u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]); s=math.sqrt(sum(k*k for k in n))
        if s<1: continue
        n=[k/s for k in n]
        if n[1]>0.01: o.append((a,b,c,n,-(sum(n[i]*a[i] for i in range(3))),int(q[1])))
    return o
class Field:
    def __init__(s,tri,goal,water=None,cell=50,steep=.80,avoid=()):
        key=hashlib.sha1(repr((open(tri).read(),goal,water,cell,steep,avoid,"v4")).encode()).hexdigest()[:12]; cf=str(WORK/"cache_%s.pkl")%key; s.C=C=cell
        if os.path.exists(cf): s.N,s.D,s.nx=pickle.load(open(cf,"rb")); return
        N={}
        for a,b,c,n,d,ty in tris(tri):
            for i in range(math.ceil(min(a[0],b[0],c[0])/C),math.floor(max(a[0],b[0],c[0])/C)+1):
                for j in range(math.ceil(min(a[2],b[2],c[2])/C),math.floor(max(a[2],b[2],c[2])/C)+1):
                    x,z=i*C,j*C
                    if (a[2]-z)*(b[0]-a[0])-(a[0]-x)*(b[2]-a[2])<0 or (b[2]-z)*(c[0]-b[0])-(b[0]-x)*(c[2]-b[2])<0 or (c[2]-z)*(a[0]-c[0])-(c[0]-x)*(a[2]-c[2])<0: continue
                    y=-(n[0]*x+n[2]*z+d)/n[1]
                    if ty in (10,19): continue                                  # death plane
                    w=water is not None and y<water-80
                    if w: y=water-80
                    l=N.setdefault((i,j),[])
                    if all(abs(y-q[0])>30 for q in l): l.append((y,n[1],w))
        for l in N.values(): l.sort()
        nb=[(i,j,math.hypot(i,j)*C) for i in range(-2,3) for j in range(-2,3) if math.gcd(i,j)==1]
        gx,gy,gz=goal; g=min(((i,j,k) for (i,j),l in N.items() for k in range(len(l)) if math.hypot(i*C-gx,j*C-gz)<2*C),key=lambda t:abs(N[t[:2]][t[2]][0]-gy)+math.hypot(t[0]*C-gx,t[1]*C-gz))
        def clear(c):                                                    # near a wall or an edge: dearer
            y=N[c[:2]][c[2]][0]; bad=0
            for i,j in ((1,0),(-1,0),(0,1),(0,-1),(2,0),(-2,0),(0,2),(0,-2)):
                l=N.get((c[0]+i,c[1]+j)); bad+=not l or not any(-250<q[0]-y<=90 for q in l)
            return 1+.25*bad
        cl={}; D={g:0.}; nx={}; h=[(0.,g)]; done=set()
        while h:
            d,c=heapq.heappop(h)
            if c in done: continue
            done.add(c); y,ny,w=N[c[:2]][c[2]]; cc=cl.setdefault(c,clear(c)); px,pz=c[0]*C,c[1]*C; pen=3 if any(math.hypot(px-ax,pz-az)<ar for ax,az,ar in avoid) else 1
            for i,j,L in nb:                                              # from n to c
                l=N.get((c[0]+i,c[1]+j))
                for k,(y2,ny2,w2) in enumerate(l or ()):
                    n=(c[0]+i,c[1]+j,k)
                    if n in done or y-y2>78: continue
                    f=[q[0] for q in N[c[:2]] if q[0]<=y2+78]
                    if not f or max(f)!=y: continue                       # he lands on the highest floor below
                    if ny<steep and y>y2 and not w: continue
                    co=L/(SW if w or w2 else LAND)*cc*pen*(1+1.2*max(0,(y-y2)/L))
                    if d+co<D.get(n,9e9): D[n]=d+co; nx[n]=c; heapq.heappush(h,(d+co,n))
        s.N,s.D,s.nx=N,D,nx; pickle.dump((N,D,nx),open(cf,"wb"))
    def node(s,p):
        best=None
        for di in (0,1,-1):
            for dj in (0,1,-1):
                i,j=round(p[0]/s.C)+di,round(p[2]/s.C)+dj
                for k,q in enumerate(s.N.get((i,j),())):
                    if (i,j,k) in s.D and q[0]<=p[1]+90:
                        e=abs(p[1]-q[0])*.5+30*(abs(di)+abs(dj))
                        if best is None or e<best[0]: best=(e,(i,j,k))
        return best and best[1]
    def left(s,p): n=s.node(p); return 9e9 if n is None else s.D[n]
    def ahead(s,p,L):
        n=s.node(p)
        if n is None: return None
        while n in s.nx and math.hypot(n[0]*s.C-p[0],n[1]*s.C-p[2])<L: n=s.nx[n]
        return n[0]*s.C,n[1]*s.C
    def way(s,p):
        n=s.node(p); o=[]
        while n is not None: o.append((n[0]*s.C,round(s.N[n[:2]][n[2]][0]),n[1]*s.C)); n=s.nx.get(n)
        return o
if __name__=="__main__":
    import sys,time; t=time.time(); a=sys.argv; F=Field(a[1],tuple(float(v) for v in a[2].split(",")),None if a[4]=="none" else float(a[4])); p=tuple(float(v) for v in a[3].split(",")); w=F.way(p); print("%.0fs left %.0f frames"%(time.time()-t,F.left(p)),len(F.D),"cells"); print(" ".join("(%d,%d,%d)"%q for q in w[::4]+w[-1:]))
