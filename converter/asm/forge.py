"""부품 도구: 윤곽에서 입체를 만들고(밀어내기, 층 잇기, 굽힌 판), 모서리를 깎아 그릴 삼각형으로 바꾼다. 단위는 게임 유닛(8 = 한 칸), 높이도 게임에서 보이는 값"""
import numpy as np, math, manifold3d as m3
from manifold3d import Manifold as M, CrossSection as C, JoinType, Mesh
import bpy
from mathutils.geometry import delaunay_2d_cdt
from mathutils import Vector
MIT=JoinType.Miter

def cs(polys): return C([np.asarray(p,float) for p in polys]) if len(polys) else C()
def grow(c,d,round_=False): return c if abs(d)<1e-9 else c.offset(d,JoinType.Round if round_ else MIT,3.0 if not round_ else 2.0,24)
def rect(x0,y0,x1,y1): return C([np.array([[x0,y0],[x1,y0],[x1,y1],[x0,y1]],float)])
def disc(x,y,r,n=24): a=np.arange(n)*2*np.pi/n+np.pi/n; return C([np.stack([x+r*np.cos(a),y+r*np.sin(a)],1)])
def rot4(c): return [c.rotate(90.*k) for k in range(4)]
def prism(c,z0,z1): return M.extrude(c,z1-z0).translate((0,0,z0)) if z1-z0>1e-6 and not c.is_empty() else M()

def loft(A,z0,B,z1):
    """아래 윤곽 A(높이 z0)와 위 윤곽 B(높이 z1)를 평평한 면으로 잇는다. 한쪽이 다른 쪽 안에 들어 있어야 한다"""
    if z1-z0<1e-6 or A.is_empty() or B.is_empty(): return M()
    if (A^B).area()>.9999*max(A.area(),B.area()): return prism(A,z0,z1)
    up=B.area()<=A.area(); big,small=(A,B) if up else (B,A); small=small^grow(big,-.004); zb,zs=(z0,z1) if up else (z1,z0)
    V=[];E=[];kind=[]
    for c,k in((big,0),(small,1)):
        for p in c.to_polygons():
            s=len(V); n=len(p); V+=[Vector((float(x),float(y))) for x,y in p]; kind+=[k]*n; E+=[(s+i,s+(i+1)%n) for i in range(n)]
    R=delaunay_2d_cdt(V,E,[],0,1e-6); P=np.array([(p.x,p.y) for p in R[0]]); T=np.array(R[2]).reshape(-1,3); src=R[3]; K=np.zeros(len(P),int)
    for i,s in enumerate(src): K[i]=1 if any(kind[j]==1 for j in s) else 0
    e1,e2=P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]; ar=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; T=T[np.abs(ar)>1e-9]; ar=ar[np.abs(ar)>1e-9]; T[ar<0]=T[ar<0][:,::-1]; c=P[T].mean(1)
    ib,is_=inside(big,c),inside(small,c); T=T[ib]; is_=is_[ib]; n=len(P)
    # 큰 윤곽 위의 점은 하나(zb), 작은 윤곽 위의 점은 zs에 있는 것과 zb에 비친 것 둘
    pos=np.concatenate([np.column_stack([P,np.where(K==1,zs,zb)]),np.column_stack([P,np.full(n,zb)])]); far=np.where(K[T]==1,T+n,T); F=np.concatenate([T,far[:,::-1]])
    if not up: F=F[:,::-1]
    u,inv=np.unique(F,return_inverse=True); m=M(Mesh(pos[u].astype(np.float32),inv.reshape(-1,3).astype(np.uint32))); return m
def inside(c,q):
    q=np.asarray(q,float); w=np.zeros(len(q),int)
    for p in c.to_polygons():
        a=p; b=np.roll(p,-1,0)
        for (x0,y0),(x1,y1) in zip(a,b):
            if y0==y1: continue
            k=(q[:,1]>=min(y0,y1))&(q[:,1]<max(y0,y1)); t=(q[k,1]-y0)/(y1-y0); w[np.where(k)[0][x0+t*(x1-x0)>q[k,0]]]+=1 if y1>y0 else -1
    return w!=0
def prof(c,pts):
    """윤곽 c를 단면 [(안으로 들인 폭, 높이), ...]에 맞춰 쌓는다. 폭이 음수면 밖으로 나온다"""
    out=[]; 
    for (d0,z0),(d1,z1) in zip(pts,pts[1:]):
        if z1-z0>1e-6: out.append(loft(grow(c,-d0),z0,grow(c,-d1),z1))
    return M.batch_boolean(out,m3.OpType.Add)
def plate(c,z0,z1,ch=0.,base=0.):
    """윗모서리를 ch만큼 45도로 깎은 판"""
    return prof(c,[(base,z0)]+([(0,z0+base)] if base else [])+([(0,z1-ch),(ch,z1)] if ch else [(0,z1)]))
_ball={}
def ball(r,seg=8):
    if (r,seg) not in _ball:       # 축과 45도 방향으로 정확히 r만큼 두꺼워지도록 18방향의 꼭짓점을 쓴다
        d=np.array([(x,y,z) for x in(-1,0,1) for y in(-1,0,1) for z in(-1,0,1) if abs(x)+abs(y)+abs(z) in(1,2)],float); d/=np.linalg.norm(d,axis=1,keepdims=True); _ball[(r,seg)]=M.hull_points(d*r)
    return _ball[(r,seg)]
def thick(m,t): return m.minkowski_sum(ball(t)) if t>1e-6 else m
def cover(m,c,t,z0=-1.,z1=99.,gap=.0,body=None):
    """몸체 m의 겉을 타고 넘는 굽힌 판. c: 위에서 본 윤곽"""
    s=thick(m,t+gap)^prism(c,z0,z1); return s-(thick(m,gap) if gap>0 else m)
def tube(p0,p1,r,n=16):
    a,b=np.array(p0,float),np.array(p1,float); d=b-a; l=np.linalg.norm(d); m=M.cylinder(l,r,r,n); d/=l; ang=math.degrees(math.acos(max(-1,min(1,d[2])))); az=math.degrees(math.atan2(d[1],d[0])); return m.rotate((0,ang,0)).rotate((0,0,az)).translate(tuple(a))

# ---- 그릴 삼각형으로 바꾸기: 날카로운 모서리를 면 안쪽으로 물려 깎고, 깎은 띠에 두 면의 방향을 섞어 둥글게 보이게 한다
class Skin: pass
def mesh_of(m):
    q=m.to_mesh64(); V=np.array(q.vert_properties)[:,:3].astype(float); T=np.array(q.tri_verts).astype(int).reshape(-1,3); f,t=np.array(q.merge_from_vert).astype(int),np.array(q.merge_to_vert).astype(int)
    if len(f): r=np.arange(len(V)); r[f]=t; T=r[T]
    k=(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2]); return V,T[k]
def _x(a,b):
    a0,a1,a2=a.tolist(); b0,b1,b2=b.tolist(); return np.array((a1*b2-a2*b1,a2*b0-a0*b2,a0*b1-a1*b0))
def bevel(m,b,sharp=32.,cave=.5,narrow=.8):
    """반환: (삼각형 꼭짓점 위치 n,3,3 / 방향 n,3,3 / 면 번호 n / 종류 n(0 면, 1 깎은 띠, 2 모서리 끝) / 각 꼭짓점이 빌려 쓸 면 꼭짓점)"""
    V,T=mesh_of(m); nt=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); ar=np.linalg.norm(nt,axis=1); nn=nt/np.maximum(ar,1e-12)[:,None]; n=len(T); par=list(range(n))
    def f(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    H={}
    for i,t in enumerate(T.tolist()):
        for k in range(3): H[(t[k],t[(k+1)%3])]=i
    off=(nn*V[T[:,0]]).sum(1)
    for (u,v),i in H.items():
        j=H.get((v,u))
        if j is None or j<=i: continue
        if ar[i]<1e-7 or ar[j]<1e-7: continue
        if nn[i]@nn[j]>.99985 and abs((nn[i]*V[T[j]]).sum(1)-off[i]).max()<.004: par[f(i)]=f(j)
    for i in range(n):       # 넓이가 없는 삼각형은 가장 긴 변의 이웃에 붙인다
        if ar[i]<1e-7:
            t=T[i]; L=[(np.linalg.norm(V[t[(k+1)%3]]-V[t[k]]),k) for k in range(3)]
            for _,k in sorted(L,reverse=True):
                j=H.get((t[(k+1)%3],t[k]))
                if j is not None and f(j)!=f(i): par[f(i)]=f(j); break
    root=np.array([f(i) for i in range(n)]); ids,g=np.unique(root,return_inverse=True); G=len(ids); N=np.zeros((G,3)); np.add.at(N,g,nt); N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12); gl=g.tolist(); Tl=T.tolist()
    # 면마다 둘레 고리
    sharp,narrow=(sharp,narrow) if b>0 else (46.,1.2); nxt={}; cosS=math.cos(math.radians(sharp)); et={}; sf={};       # sf: 두 면이 부드럽게 이어진 변(깎는 폭이 0인 것과는 다르다). 깎지 않는 작은 부품은 팔각 기둥까지 둥근 것으로 본다
    GA=np.zeros(G); np.add.at(GA,g,ar/2); GL=np.full(G,1e-9); el=np.max([np.linalg.norm(V[T[:,(k+1)%3]]-V[T[:,k]],axis=1) for k in range(3)],0); np.maximum.at(GL,g,el); GW=GA/GL
    def step(u,v,i):
        """면 g 안에서 변(u,v) 다음의 둘레 변"""
        a,b_=u,v
        while True:
            t=Tl[i]; k=t.index(b_); w=t[(k+1)%3]; j=H.get((w,b_))
            if j is None or gl[j]!=gl[i]: return (b_,w),i
            i=j
    B=[(e,i) for e,i in H.items() if H.get((e[1],e[0])) is not None and gl[H[(e[1],e[0])]]!=gl[i]]
    for (u,v),i in B:
        j=H[(v,u)]; a,c=N[gl[i]],N[gl[j]]; ang=a@c; w=[q for q in Tl[j] if q not in(u,v)]; cv=(V[w[0]]-V[u])@a if w else 0; sf[(u,v)]=ang>cosS and (min(GW[gl[i]],GW[gl[j]])<narrow or ang>.9995); et[(u,v)]=0. if sf[(u,v)] else (b if cv<1e-6 else b*cave)
        nxt[(u,v)]=step(u,v,i)[0]
    loops=[[] for _ in range(G)]; seen=set()
    for (u,v),i in B:
        if (u,v) in seen: continue
        L=[]; e=(u,v)
        while e not in seen: seen.add(e); L.append(e); e=nxt[e]
        loops[gl[i]].append(L)
    # 물리는 폭: 면이 좁으면 줄인다
    def corner(gid,e1,e2,b1,b2):
        d1=V[e1[1]]-V[e1[0]]; d2=V[e2[1]]-V[e2[0]]; l1,l2=math.sqrt(d1@d1),math.sqrt(d2@d2); d1/=max(l1,1e-12); d2/=max(l2,1e-12); m1,m2=_x(N[gid],d1),_x(N[gid],d2); k=d1@m2      # sin
        if abs(k)<.08: return (m1+m2)/2*max(b1,b2)/max(np.linalg.norm((m1+m2)/2),.3) if d1@d2>0 else (m1*b1+m2*b2)*.5
        a=(m1*0+d1*(b2-b1*(m1@m2))/k)+m1*b1; q=math.sqrt(a@a); lim=2.6*max(b1,b2,1e-9); return a if q<=lim else a*lim/q
    S=np.ones(G); 
    for gid in range(G):
        s=1.; P2=[]
        for L in loops[gid]:
            for i,e in enumerate(L):
                p,q=L[i-1],L[(i+1)%len(L)]; d=V[e[1]]-V[e[0]]; l=math.sqrt(d@d); 
                if l<1e-9: continue
                dl=(corner(gid,e,q,et[e],et[q])-corner(gid,p,e,et[p],et[e]))@d/l
                if dl<-1e-9: s=min(s,.8*l/-dl)
                P2.append((V[e[0]],V[e[1]],et[e]))
        if len(P2)>4:       # 마주 보는 변 사이의 거리
            A=np.array([p for p,_,_ in P2]); D=np.array([q for _,q,_ in P2])-A; bb=np.array([x for _,_,x in P2]); ln=np.linalg.norm(D,axis=1); D/=np.maximum(ln,1e-9)[:,None]; mi=np.cross(N[gid],D); MI=A+D*(ln/2)[:,None]
            for pt in(A,MI):
                r=pt[:,None]-A[None]; al=(r*D[None]).sum(-1); ds=(r*mi[None]).sum(-1); ok=(al>.02*ln)&(al<.98*ln)&(ds>1e-3)&(np.einsum('id,jd->ij',mi,mi)<-.2)
                if ok.any(): z=np.where(ok,ds,1e9); bs=bb[:,None]+bb[None]; s=min(s,float((.8*z/np.maximum(bs,1e-9)).min()))
        S[gid]=min(1.,max(s,0.))
    be={}
    for (u,v),i in B: be[(u,v)]=et[(u,v)]*min(S[gl[i]],S[gl[H[(v,u)]]])
    pc={}      # (면, 꼭짓점, 나가는 변) -> 물린 위치
    for gid in range(G):
        for L in loops[gid]:
            for i,e in enumerate(L): p=L[i-1]; pc[e]=V[e[0]]+corner(gid,p,e,be[p],be[e])        # e의 시작점에서의 위치
    # 부드러운 변으로 이어진 면끼리 방향을 섞는다
    ang={}
    for gid in range(G):
        for L in loops[gid]:
            for i,e in enumerate(L): a=V[L[i-1][0]]-V[e[0]]; c=V[e[1]]-V[e[0]]; y_=_x(a,c); x=math.atan2(math.sqrt(y_@y_),a@c); ang[e]=max(x,.05)*GA[gid]
    vn={}; out={}      # 꼭짓점 둘레의 차례: e(나가는 변, 면 A) -> 그 변의 반대편 면 B에서 시작점이 v인 다음 나가는 변
    fan=[]; done=set()
    for e in pc:
        if e in done: continue
        ring=[]; x=e
        while x not in done:
            done.add(x); ring.append(x); r=(x[1],x[0])       # 맞은편 면에서 v로 들어오는 변
            if r not in nxt: break
            x=nxt[r]
        fan.append(ring)
    fc={e:gl[i] for e,i in B}
    for ring in fan:
        k=len(ring); sm=[sf[x] for x in ring]       # ring[i]의 변이 부드러우면 ring[i]와 ring[i+1]의 면이 이어진다
        for i in range(k):
            s=N[fc[ring[i]]]*ang[ring[i]]; j=i; c=0
            while sm[j] and c<k-1: j=(j+1)%k; c+=1; s=s+N[fc[ring[j]]]*ang[ring[j]]
            j=(i-1)%k; c2=c
            while sm[j] and c2<k-1: s=s+N[fc[ring[j]]]*ang[ring[j]]; j=(j-1)%k; c2+=1
            vn[ring[i]]=s/max(math.sqrt(s@s),1e-9)
    P=[];Q=[];gi=[];kd=[];lk=[]
    import mapbox_earcut as ec
    for gid in range(G):
        L=[l for l in loops[gid] if len(l)>=2]
        if not L: continue
        nz=N[gid]; ax=np.cross(nz,[0,0,1.]) if abs(nz[2])<.9 else np.array([1.,0,0]); ax-=nz*(ax@nz); ax/=np.linalg.norm(ax); ay=np.cross(nz,ax); R=[np.array([pc[e] for e in l]) for l in L]; ar2=[]
        for r in R: x,y=r@ax,r@ay; ar2.append(.5*np.sum(x*np.roll(y,-1)-np.roll(x,-1)*y))
        o=[i for i in np.argsort(ar2)[::-1]]; outer=[i for i in o if ar2[i]>1e-7]; holes=[i for i in o if ar2[i]<-1e-7]
        for oi in outer:
            use=[oi]+([h for h in holes if len(outer)==1 or pip(R[h][0]@ax,R[h][0]@ay,np.stack([R[oi]@ax,R[oi]@ay],1))]); E=sum([L[i] for i in use],[]); X=np.concatenate([R[i] for i in use]); uv=np.stack([X@ax,X@ay],1); tr=ec.triangulate_float64(uv,np.cumsum([len(R[i]) for i in use]).astype(np.uint32)).reshape(-1,3)
            for t in tr:
                a=X[t]; 
                if _x(a[1]-a[0],a[2]-a[0])@nz<0: t=t[::-1]; a=X[t]
                P.append(a); Q.append([vn[E[i]] for i in t]); gi.append(gid); kd.append(0); lk.append([E[i] for i in t])
    dn=set()
    def tri(a,na,kind,link,gid):
        a=np.array(a); c=_x(a[1]-a[0],a[2]-a[0]); l=math.sqrt(c@c)
        if l<1e-9: return
        if c@np.sum(na,0)<0: a=a[::-1]; na=na[::-1]; link=link[::-1]
        P.append(a); Q.append(list(na)); gi.append(gid); kd.append(kind); lk.append(link)
    for (u,v),i in B:
        if (v,u) in dn: continue
        dn.add((u,v)); e,r=(u,v),(v,u); a,b1=pc[e],pc[nxt[e]]; c,d=pc[r],pc[nxt[r]]       # a=A(u) b1=A(v) c=B(v) d=B(u)
        na,nb,nc,nd=vn[e],vn[nxt[e]],vn[r],vn[nxt[r]]; A,Bk=[e,nxt[e]],[r,nxt[r]]; big=ar[i]>=ar[H[(v,u)]]
        la,lb,lc,ld=(e,nxt[e],nxt[e],e) if big else (nxt[r],r,r,nxt[r])
        tri([a,b1,c],[na,nb,nc],1,[la,lb,lc],gl[i]); tri([a,c,d],[na,nc,nd],1,[la,lc,ld],gl[i])
    for ring in fan:
        if len(ring)<3: continue
        p=[pc[x] for x in ring]
        for i in range(1,len(ring)-1): tri([p[0],p[i],p[i+1]],[vn[ring[0]],vn[ring[i]],vn[ring[i+1]]],2,[ring[0]]*3,fc[ring[0]])
    s=Skin(); s.P=np.array(P).reshape(-1,3,3); s.N=np.array(Q).reshape(-1,3,3); s.g=np.array(gi); s.k=np.array(kd); s.link=lk; s.gn=N; return s
def pip(x,y,p):
    c=False; j=len(p)-1
    for i in range(len(p)):
        if (p[i,1]>y)!=(p[j,1]>y) and x<(p[j,0]-p[i,0])*(y-p[i,1])/(p[j,1]-p[i,1])+p[i,0]: c=not c
        j=i
    return c
def turn(m,k): return m.rotate((0,0,90.*k)) if isinstance(m,M) else m.rotate(90.*k)
def around(m,ks=(0,1,2,3)): return [turn(m,k) for k in ks]
def union(l): return M.batch_boolean(list(l),m3.OpType.Add)
def centre(c):
    """윤곽의 무게중심"""
    A=X=Y=0.
    for p in c.to_polygons(): q=np.roll(p,-1,0); k=p[:,0]*q[:,1]-q[:,0]*p[:,1]; A+=k.sum()/2; X+=((p[:,0]+q[:,0])*k).sum()/6; Y+=((p[:,1]+q[:,1])*k).sum()/6
    return (X/A,Y/A) if abs(A)>1e-9 else (0.,0.)
