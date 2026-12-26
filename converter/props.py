"""나무, 덤불, 해초, 산호, 포자, 결정, 궤도처럼 둥글거나 가지가 있는 그림을 통째로 입체로 만든다. 결과: cachep/
윤곽, 층, 가지의 갈래, 색은 원본에서 읽고, 위에서 본 그림으로 알 수 없는 높이와 밑면은 아래 상수로 정한다(높이는 게임 100% 기준 유닛).
사용: props.py [이름 정규식]"""
import sys,os,re,math,pickle,warnings; warnings.filterwarnings('ignore')
import numpy as np, cv2, scipy.ndimage as ndi, scipy.sparse as sp, scipy.sparse.csgraph as cg, fine as F
from scipy.spatial import cKDTree
from test3d import get,reg
UP,PX=F.UP,F.PX
K=3.      # 게임이 높이에 곱하는 배율. 여기서는 최종 비율로 모양을 만든 뒤 나눠서 저장한다

class Solid:
    """삼각형 모음. 위치는 (px, px, 유닛), 무늬 좌표는 px. 부드러운 면은 꼭짓점을 함께 쓴다"""
    def __init__(s,w,h): s.w,s.h=w,h; s.P=[];s.U=[];s.A=[];s.N=[];s.F=[];s.T=[];s.n=0
    def add(s,P,F,uv=None,ao=1.,ref=None,flat=False,top=True):
        """ref: 면이 바라봐야 할 방향(면마다 또는 하나). top: 윗면이면 노멀 그림을 쓴다. flat: 꼭짓점을 나눠 각진 면으로"""
        P=np.asarray(P,float); F=np.asarray(F,int); uv=P[:,:2] if uv is None else np.asarray(uv,float); ao=np.broadcast_to(np.asarray(ao,float),(len(P),))
        if len(F)==0: return
        if flat: P,uv,ao,F=P[F.ravel()],uv[F.ravel()],ao[F.ravel()],np.arange(F.size).reshape(-1,3)
        W=P*np.array([.25,-.25,1.]); fn=np.cross(W[F[:,1]]-W[F[:,0]],W[F[:,2]]-W[F[:,0]]); k=np.linalg.norm(fn,axis=1)>1e-7; F,fn=F[k],fn[k]
        if ref is not None:
            r=np.asarray(ref,float); r=r[k] if r.ndim==2 else np.broadcast_to(r,fn.shape); fn*=np.where((fn*r).sum(1)<0,-1,1)[:,None]
        N=np.zeros_like(P)
        for i in range(3): np.add.at(N,F[:,i],fn)
        N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
        s.P.append(P);s.U.append(uv);s.A.append(ao);s.N.append(N);s.F.append(F+s.n);s.T.append(np.full(len(F),top));s.n+=len(P)
    def done(s): return [np.concatenate(x) for x in(s.P,s.U,s.A,s.N,s.F,s.T)]
    def verts(s):
        """게임 정점 형식 [x,y,z,u,v,ao,nx,ny,nz]. 윗면은 위를 보는 노멀을 넣어 노멀 그림을 쓰게 하고, 나머지는 제 노멀을 쓴다"""
        P,U,A,N,F,T=s.done(); n=N*np.array([1,1,K]); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); a=np.concatenate([P[:,:2],P[:,2:3]/K,U,A[:,None],n],1)[F]
        a[T,:,6:]=(0,0,1.); q=a[~T]; q[...,8]=np.minimum(q[...,8],.03); a[~T]=q; a[...,3]=np.clip(a[...,3],0,s.w); a[...,4]=np.clip(a[...,4],0,s.h); return a.astype(np.float32)
    def maps(s,S=UP):
        """윗면의 노멀과 차폐를 무늬 좌표에 그린다. 반환 노멀(최종 비율), 차폐, 그려진 자리"""
        P,U,A,N,F,T=s.done(); F=F[T]; idx=np.full((s.h*S,s.w*S),-1,np.int32); od=np.argsort(P[F][...,2].mean(1)); F=F[od]
        for i,f in enumerate(F): cv2.fillConvexPoly(idx,np.round((U[f]*S-.5)*16).astype(np.int32),i,shift=4)
        yy,xx=np.where(idx>=0); f=F[idx[yy,xx]]; a,b,c=U[f[:,0]]*S,U[f[:,1]]*S,U[f[:,2]]*S; p=np.stack([xx+.5,yy+.5],1); d=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]); d=np.where(np.abs(d)<1e-6,1e-6,d)
        w1=((p[:,0]-a[:,0])*(c[:,1]-a[:,1])-(p[:,1]-a[:,1])*(c[:,0]-a[:,0]))/d; w2=((b[:,0]-a[:,0])*(p[:,1]-a[:,1])-(b[:,1]-a[:,1])*(p[:,0]-a[:,0]))/d; w1,w2=np.clip(w1,0,1),np.clip(w2,0,1); w0=np.clip(1-w1-w2,0,1); t=w0+w1+w2; w=np.stack([w0/t,w1/t,w2/t],1)
        n=np.tile(np.array([0,0,1.]),(s.h*S,s.w*S,1)); ao=np.ones((s.h*S,s.w*S)); n[yy,xx]=np.einsum('ij,ijk->ik',w,N[f]); ao[yy,xx]=(w*A[f]).sum(1); m=idx>=0; n/=np.maximum(np.linalg.norm(n,axis=-1,keepdims=True),1e-9); return n,ao,m

def spread(a,m):
    if m.all() or not m.any(): return a
    i=ndi.distance_transform_edt(~m,return_distances=False,return_indices=True); return a[i[0],i[1]]
def pack(rgb,metal,n,rough,ao,m):
    """그림 두 장(색+금속성, 노멀+거칠기+차폐). n은 최종 비율의 노멀"""
    n=n*np.array([1,1,K]); n/=np.linalg.norm(n,axis=-1,keepdims=True); z=np.zeros(m.shape); rgb,n,ao=spread(rgb,m),spread(n,m),spread(ao,m)
    t1=np.dstack([rgb,z+metal]); t2=np.dstack([n[...,0]*.5+.5,n[...,1]*.5+.5,z+rough,np.clip(ao,.08,1)]); return [(np.clip(q,0,1)*255).round().astype(np.uint8) for q in(t1,t2)]
def grad(z,S=UP):
    """높이(최종 유닛) 그림의 노멀"""
    gy,gx=np.gradient(z); n=np.dstack([-gx*S*PX,gy*S*PX,np.ones_like(z)]); return n/np.linalg.norm(n,axis=-1,keepdims=True)
def big(a,S=UP): return cv2.resize(a.astype(np.float32),None,fx=S,fy=S,interpolation=cv2.INTER_NEAREST)
def srgb(lab): return np.array([[F.unlab(v) for v in r] for r in lab.reshape(1,-1,3)]).reshape(lab.shape)
def paint(lab,m,S=UP,soft=.6):
    """원본 해상도의 색(oklab)을 부드럽게 4배로"""
    u,i=np.unique((lab.reshape(-1,3)*400).round().astype(int),axis=0,return_inverse=True); c=np.array([F.unlab(v/400.) for v in u]); rgb=c[i.ravel()].reshape(lab.shape); mm=big(m,S)>.5; return cv2.GaussianBlur(spread(big(rgb,S),mm).astype(np.float32),(0,0),S*soft).astype(float)
def noise(shape,cell,seed=0):
    r=np.random.default_rng(seed); h,w=shape; g=r.random((int(h/cell)+4,int(w/cell)+4)).astype(np.float32); q=cv2.resize(g,None,fx=cell,fy=cell,interpolation=cv2.INTER_CUBIC); return q[int(cell):int(cell)+h,int(cell):int(cell)+w]
def lab_of(n):
    a=get(n); m=a[...,3]>127; T,pal,prgb,cnt=F.tones(a[...,:3],m); return a,m,T
def smooth_mask(a,S=UP,sig=.55):
    al=np.pad(a[...,3].astype(np.float32)/255,4); q=cv2.resize(al,None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC); return cv2.GaussianBlur(q,(0,0),sig*S)[4*S:-4*S,4*S:-4*S]>.5
def result(s,t1,t2,M,z,far=None):
    """every.py의 결과와 같은 꼴 + 멀리서 쓰는 메시"""
    return dict(mesh=(s.verts(),t1,t2,M,(z/K).astype(np.float32),None,(0,0),1),far=None if far is None else far.verts(),info='')

# ---------------------------------------------------------------- 침엽수
PINE=dict(a=(2.2,9.2),b=(5.0,11.8),c=(8.3,14.8),d=(11.4,18.),trunk=.95)      # 치마 네 겹의 (잎끝, 꼭지) 높이와 줄기 반지름. 바깥 층이 a,b, 안쪽 층이 c,d
def pine(n):
    """원본: 바깥 층과 안쪽 층, 두 겹의 잎이 오른쪽 위에서 빛을 받는다. 층마다 가지가 방사형으로 뻗은 치마 모양으로 세운다"""
    a,m,T=lab_of(n); H,W=m.shape; c=(W-1)/2.; L=T[...,0]; v,k=np.unique(np.round(L[m],2),return_counts=True); v=v[k>.05*m.sum()]; lv=[]
    for q in v:
        if not lv or q-lv[-1]>.03: lv.append(q)
    dark,mid,light=lv[0],lv[len(lv)//2],lv[-1]; cls=np.abs(L[...,None]-np.array([dark,mid,light])).argmin(-1); cls[~m]=-1
    # 각도마다 바깥 반지름과 안쪽 층의 반지름(가장 바깥의 색 경계)
    A=np.linspace(0,2*np.pi,144,endpoint=False); Ro=[];Ri=[]
    for t in A:
        r=np.arange(0,W/2,.25); x,y=np.clip((c+np.cos(t)*r).round().astype(int),0,W-1),np.clip((c-np.sin(t)*r).round().astype(int),0,H-1); q=cls[y,x]; e=np.where(q>=0)[0].max(); Ro.append(r[e]); o=q[max(e-8,0)]; k=np.where((q[:e-4]>o))[0]; Ri.append(r[k.max()] if len(k) else np.nan)
    Ro,Ri=np.array(Ro),np.array(Ri); Ri=np.where((Ri>.45*Ro)&(Ri<.85*Ro),Ri,np.nan); Ri=np.where(np.isnan(Ri),np.nanmedian(Ri),Ri); Ri=ndi.gaussian_filter1d(ndi.median_filter(Ri,15,mode='wrap'),4,mode='wrap'); Ro=ndi.gaussian_filter1d(Ro,2,mode='wrap')+.4
    ro=lambda t:np.interp(np.mod(t,2*np.pi),np.append(A,2*np.pi),np.append(Ro,Ro[0])); ri=lambda t:np.interp(np.mod(t,2*np.pi),np.append(A,2*np.pi),np.append(Ri,Ri[0])); lab=[T[cls==i].mean(0) for i in range(3)]
    outer,inner=lab[0]*.42+lab[1]*.58,lab[1]*.42+lab[2]*.58; N=11; s=Solid(W,H); far=Solid(W,H); rnd=np.random.default_rng(5)
    def layer(R,z0,z1,turn,uvmin,uvmax,under,cut=.78,droop=.9,mid_=.52,s=s,N=N):
        """가지 N개짜리 치마 한 겹. 가지 끝은 길고 처지고, 가지 사이는 짧고 들려 있어 틈이 생긴다"""
        th=(np.arange(2*N)+turn)*np.pi/N; tip=np.arange(2*N)%2==0; jit=1+(rnd.random(2*N)-.5)*.10; r2=R(th)*np.where(tip,1.,cut)*np.where(tip,np.minimum(jit,1.),jit); r1=r2*mid_*np.where(tip,1.,1.08); h=z1-z0
        ze=np.where(tip,z0,z0+h*.17); zm=z0+h*(.56+np.where(tip,.045,-.05)); P=[(c+.5,c+.5,z1)]; uv=[(c+.5+.01,c+.5)]; ao=[1.]
        for r,z,o in((r1,zm,np.where(tip,.95,.62)),(r2,ze,np.where(tip,1.,.72))):
            for i in range(2*N): P.append((c+.5+np.cos(th[i])*r[i],c+.5-np.sin(th[i])*r[i],z[i])); q=np.clip(r[i],uvmin(th[i]),uvmax(th[i])); uv.append((c+.5+np.cos(th[i])*q,c+.5-np.sin(th[i])*q)); ao.append(o[i])
        uv[0]=(c+.5,c+.5) if uvmin(0.)<1 else uv[1]; F_=[]; n2=2*N
        for i in range(n2): j=(i+1)%n2; F_+=[(0,1+i,1+j),(1+i,1+n2+i,1+n2+j),(1+i,1+n2+j,1+j)]
        if uvmin(0.)>=1:       # 꼭지가 위층에 가린 층: 부채꼴마다 무늬 자리를 따로 둔다
            F2=[f for f in F_ if f[0]!=0]; s.add(P,F2,uv,ao,(0,0,1.)); fan=[(0,1+i,1+(i+1)%n2) for i in range(n2)]; Pf=np.array(P)[np.array(fan).ravel()]; uf=np.array(uv)[np.array([(1+i,1+i,1+(i+1)%n2) for i in range(n2)]).ravel()]; uf[0::3]=(uf[1::3]+uf[2::3])/2; s.add(Pf,np.arange(len(Pf)).reshape(-1,3),uf,.6,(0,0,1.))
        else: s.add(P,F_,uv,ao,(0,0,1.))
        if under:              # 밑면
            q=[(c+.5,c+.5,z0+h*.30)]+[P[1+n2+i] for i in range(n2)]; u=[uv[1+n2+i] for i in range(n2)]; Pf=[];uf=[]
            for i in range(n2): j=(i+1)%n2; Pf+=[q[0],q[1+i],q[1+j]]; uf+=[u[i],u[i],u[j]]
            s.add(Pf,np.arange(len(Pf)).reshape(-1,3),uf,.30,(0,0,-1.),top=False)
        return th
    G=PINE; lo=lambda t:ri(t)*1.07; hi=lambda t:ro(t)*.97; zero=lambda t:0.; edge=lambda t:ri(t)*.95
    layer(ro,*G['a'],0,lo,hi,True,cut=.86); layer(lambda t:ro(t)*.82,*G['b'],1,lo,hi,False,cut=.84,N=10)          # 바깥 층
    layer(lambda t:ri(t)*1.04,*G['c'],.5,zero,edge,True,cut=.84,N=9); layer(lambda t:ri(t)*.72,*G['d'],1.5,zero,edge,False,cut=.82,N=8)      # 안쪽 층
    # 숲 안쪽에 서서 윗부분만 보이는 나무
    crown=Solid(W,H); layer(lambda t:ro(t)*.90,G['a'][0]+3.4,G['b'][1],1,lo,hi,False,cut=.84,s=crown,N=6); layer(lambda t:ri(t)*1.02,G['c'][0]+.4,G['c'][1]+.6,.5,zero,edge,False,cut=.80,s=crown,N=7); layer(lambda t:ri(t)*.72,*G['d'],1.5,zero,edge,False,cut=.80,s=crown,N=6)
    # 줄기: 위에서는 보이지 않는다. 색은 그 나무의 가장 어두운 색
    k=6; th=np.arange(k)*2*np.pi/k; r0,r1=G['trunk']*PX*1.25,G['trunk']*PX; P=[(c+.5+np.cos(t)*r,c+.5-np.sin(t)*r,z) for r,z in((r0,0.),(r1,G['a'][0]+3.5)) for t in th]; F_=[f for i in range(k) for f in((i,(i+1)%k,k+(i+1)%k),(i,k+(i+1)%k,k+i))]; ref=[(np.cos(th[i]+np.pi/k),np.sin(th[i]+np.pi/k),0.) for i in range(k) for _ in(0,1)]
    s.add(P,F_,[(1.,1.)]*len(P),[.35]*k+[.55]*k,ref,top=False)
    # 색: 두 층의 색을 각각 하나로 되돌리고, 방사형 바늘잎 결을 얹는다
    S=UP; yy,xx=np.mgrid[0:H*S,0:W*S]; X,Y=(xx+.5)/S-(c+.5),(c+.5)-(yy+.5)/S; rr=np.hypot(X,Y); ph=np.arctan2(Y,X); up=rr<ri(ph)*1.01; base=np.where(up[...,None],srgb(inner[None])[0],srgb(outer[None])[0]); ped=noise((720,64),3.2,3)
    ring=np.clip(rr/24*63,0,62).astype(int); pi=((ph+np.pi)/(2*np.pi)*719).astype(int); st=ped[pi,ring]; st2=noise((720,64),1.6,8)[pi,ring]; q=(st-.5)*.26+(st2-.5)*.16; base=base*(1+q[...,None]); base[:4*S,:4*S]=srgb(lab[0][None])[0]*.62      # 왼쪽 위 구석: 줄기 색
    nn,ao,mm=s.maps(); tang=np.dstack([-np.sin(ph),np.cos(ph),np.zeros_like(ph)]); dq=ndi.gaussian_filter(q,1.); dphi=(np.roll(dq,-2,1)-np.roll(dq,2,1))*-np.sin(ph)+(np.roll(dq,2,0)-np.roll(dq,-2,0))*np.cos(ph); nn=nn-tang*(dphi*2.6)[...,None]; nn/=np.linalg.norm(nn,axis=-1,keepdims=True); mm[:4*S,:4*S]=True; nn,ao=spread(nn,mm),spread(ao,mm)
    t1,t2=pack(base,0.,nn,.86,ao,np.ones_like(mm)); t2[...,3]=np.maximum(t2[...,3],40)
    # 멀리서 쓰는 모양: 원뿔 두 개
    k=8; th=(np.arange(k)+.5)*2*np.pi/k
    for R,z0,z1,uvr in((lambda t:ro(t)*.93,G['a'][0]+.8,G['b'][1]+.4,lambda t:ro(t)*.88),(lambda t:ri(t)*.98,G['c'][0]+.8,G['d'][1],lambda t:ri(t)*.7)):
        P=[];uv=[]
        for i in range(k): j=(i+1)%k; P+=[(c+.5,c+.5,z1)]+[(c+.5+np.cos(th[q])*R(th[q]),c+.5-np.sin(th[q])*R(th[q]),z0) for q in(i,j)]; tm=th[i]+np.pi/k; uv+=[(c+.5+np.cos(tm)*uvr(tm)*f,c+.5-np.sin(tm)*uvr(tm)*f) for f in((.62,1.,1.) if uvr(tm)<17 else (.86,1.,1.))]
        uv=np.array(uv); uv[1::3]=[(c+.5+np.cos(t)*uvr(t),c+.5-np.sin(t)*uvr(t)) for t in th]; uv[2::3]=[(c+.5+np.cos(t)*uvr(t),c+.5-np.sin(t)*uvr(t)) for t in np.roll(th,-1)]; far.add(P,np.arange(len(P)).reshape(-1,3),uv,1.,(0,0,1.))
    top_=dict(crown=crown.verts()); M=big(m)>.5; z=np.where(up,G['c'][0]+(G['d'][1]-G['c'][0])*np.clip(1-rr/np.maximum(ri(ph),1),0,1),G['a'][0]+2.); return result(s,t1,t2,M,np.where(M,z,0),far)|top_

# ---------------------------------------------------------------- 가지(관) 모양
def thin(m):
    """한 픽셀 두께의 뼈대(Zhang-Suen)"""
    a=np.pad(m,1).astype(np.uint8)
    while True:
        n0=a.sum()
        for st in(0,1):
            p=[np.roll(a,s_,(0,1)) for s_ in((1,0),(1,-1),(0,-1),(-1,-1),(-1,0),(-1,1),(0,1),(1,1))]; B=sum(x.astype(int) for x in p); A=sum(((p[i]==0)&(p[(i+1)%8]==1)).astype(int) for i in range(8))
            c1=(p[0]*p[2]*p[4]==0)&(p[2]*p[4]*p[6]==0) if st==0 else (p[0]*p[2]*p[6]==0)&(p[0]*p[4]*p[6]==0); a[(a==1)&(B>=2)&(B<=6)&(A==1)&c1]=0
        if a.sum()==n0: return a[1:-1,1:-1]>0
def lines(sk,dt,prune=1.0):
    """뼈대를 갈림점 사이의 꺾은선으로 나눈다. 두께보다 짧은 곁가지는 버린다"""
    pts={tuple(p) for p in np.argwhere(sk)}; nb=lambda p:[q for q in((p[0]+i,p[1]+j) for i in(-1,0,1) for j in(-1,0,1) if i or j) if q in pts]; deg={p:len(nb(p)) for p in pts}; node={p for p in pts if deg[p]!=2}; out=[]; used=set()
    for p in list(node) or list(pts)[:1]:
        for q in nb(p):
            if (p,q) in used: continue
            L=[p,q]; used|={(p,q),(q,p)}
            while L[-1] not in node:
                c=[r for r in nb(L[-1]) if r!=L[-2] and (L[-1],r) not in used]
                if not c: break
                r=min(c,key=lambda r:(r[0]-L[-1][0])**2+(r[1]-L[-1][1])**2); used|={(L[-1],r),(r,L[-1])}; L.append(r)
            end=deg[L[-1]]==1 or deg[p]==1
            if end and len(L)<prune*max(dt[a] for a in L): continue
            out.append(np.array(L,float)[:,::-1]+.5)
    return out
def simplify(P,e): 
    q=cv2.approxPolyDP(P.astype(np.float32).reshape(-1,1,2),e,False).reshape(-1,2); return q
def split(P,l):
    o=[P[0]]
    for a,b in zip(P,P[1:]):
        k=max(int(math.ceil(np.hypot(*(b-a))/l)),1); o+=[a+(b-a)*i/k for i in range(1,k+1)]
    return np.array(o)
def cdt(polys,opens,inside):
    """윤곽(닫힌 꺾은선)과 뼈대(열린 꺾은선)를 지키는 삼각분할. 안쪽만 남긴다"""
    from mathutils.geometry import delaunay_2d_cdt
    from mathutils import Vector
    V=[];E=[]
    for P,cl in [(p,True) for p in polys]+[(p,False) for p in opens]:
        k=len(V); V+=list(P); n=len(P); E+=[(k+i,k+(i+1)%n) for i in range(n if cl else n-1)]
    R=delaunay_2d_cdt([Vector((float(x),float(y))) for x,y in V],E,[],0,1e-3); P=np.array([(p.x,p.y) for p in R[0]]); F_=np.array([f for f in R[2] if len(f)==3]); c=P[F_].mean(1); return P,F_[inside(c)]
def at4(img,S=UP): 
    h,w=img.shape[:2]
    def f(p): x,y=np.clip(np.asarray(p)[:,0]*S-.5,0,w-1.001),np.clip(np.asarray(p)[:,1]*S-.5,0,h-1.001); i,j=x.astype(int),y.astype(int); u,v=x-i,y-j; return (img[j,i]*(1-u)+img[j,i+1]*u)*(1-v)+(img[j+1,i]*(1-u)+img[j+1,i+1]*u)*v
    return f
def contours(M,e,S=UP,area=3.):
    cs,_=cv2.findContours(np.pad(M,2).astype(np.uint8),cv2.RETR_CCOMP,cv2.CHAIN_APPROX_NONE); o=[]
    for c in cs:
        q=(c.reshape(-1,2)-2+.5)/S
        if abs(cv2.contourArea(q.astype(np.float32)))<area: continue
        k=cv2.approxPolyDP(q.astype(np.float32).reshape(-1,1,2),e,True).reshape(-1,2)
        if len(k)>2: o.append(k)
    return o
def tube(s,M,axis,rcap,e=.55,step=14.,far=None,efar=2.,under=.42,squash=1.,min_=0.,bstep=0.):
    """그림의 가지를 둥근 관으로 만든다. axis: 관의 중심 높이(4배 지도, 최종 유닛). 가지의 굵기는 그림의 굵기 그대로. 반환: 윗면 높이 지도"""
    H4,W4=M.shape; d=cv2.distanceTransform(np.pad(M,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]/UP; m1=cv2.resize(M.astype(np.uint8),(W4//UP,H4//UP),interpolation=cv2.INTER_AREA)>0; m1=M[UP//2::UP,UP//2::UP]; d1=d[UP//2::UP,UP//2::UP]
    sk=thin(m1); L=lines(sk,d1); ys,xs=np.where(sk); t=cKDTree(np.stack([xs+.5,ys+.5],1)); v=d1[ys,xs]; yy,xx=np.where(M); q=np.stack([(xx+.5)/UP,(yy+.5)/UP],1); dd,ii=t.query(q,k=min(6,len(xs))); w=1/(dd+.6)**2; r=np.zeros(M.shape); r[yy,xx]=(v[ii]*w).sum(1)/w.sum(1); r=np.minimum(np.maximum(r,d),rcap); dc=np.minimum(d,r); h=np.sqrt(np.maximum(r*r-(r-dc)**2,0))/PX*squash
    ax=spread(axis,M); zt=ax+h; hf,af=at4(np.where(M,h,0)),at4(ax); ins=lambda c:M[np.clip((c[:,1]*UP).astype(int),0,H4-1),np.clip((c[:,0]*UP).astype(int),0,W4-1)]
    for S_,e_,st,bot in((s,e,step,True),)+(((far,efar,40.,False),) if far is not None else ()):
        C=contours(M,e_,area=3. if bot else 14.); C=[split(np.vstack([c,c[:1]]),bstep)[:-1] for c in C] if bstep and bot else C; Lk=[split(simplify(l,e_*1.1),st) for l in L if bot or len(l)>6]; P,F_=cdt(C,Lk,ins); F_=np.array(F_); b=np.concatenate([split(np.vstack([c,c[:1]]),.5) for c in C]); on=cKDTree(b).query(P)[0]<.36; hh=np.where(on,0,np.maximum(hf(P),.02)); a_=af(P)
        # 꼭짓점이 전부 윤곽 위에 있는 삼각형은 납작해지므로 가운데를 들어 올린다
        flat=on[F_].all(1); add=P[F_[flat]].mean(1); k=len(P); P2=np.vstack([P,add]) if flat.any() else P; hh=np.append(hh,np.maximum(hf(add),.02)) if flat.any() else hh; a_=af(P2); G=[f for f in F_[~flat]]
        for i,f in enumerate(F_[flat]): G+=[(f[0],f[1],k+i),(f[1],f[2],k+i),(f[2],f[0],k+i)]
        G=np.array(G); S_.add(np.column_stack([P2,np.maximum(a_+hh,min_)]),G,None,1.,(0,0,1.))
        if bot: S_.add(np.column_stack([P2,np.maximum(a_-hh*.92,min_)]),G,None,under,(0,0,-1.),top=False)
    return zt,ax,d,r
def geod(m,seed):
    """그림 안에서만 잰, 출발점까지의 거리(px)"""
    H,W=m.shape; idx=-np.ones((H,W),int); ys,xs=np.where(m); idx[ys,xs]=np.arange(len(ys)); I=[];J=[];V=[]
    for dy,dx,w in((0,1,1.),(1,0,1.),(1,1,1.4142),(1,-1,1.4142)):
        y,x=ys+dy,xs+dx; ok=(y<H)&(x>=0)&(x<W); k=np.where(ok)[0]; j=idx[y[k],x[k]]; q=j>=0; I.append(k[q]);J.append(j[q]);V.append(np.full(q.sum(),w))
    G=sp.csr_matrix((np.concatenate(V),(np.concatenate(I),np.concatenate(J))),shape=(len(ys),)*2); s=idx[seed]; s=s[s>=0]; D=cg.dijkstra(G,directed=False,indices=s,min_only=True); o=np.full((H,W),np.nan); o[ys,xs]=D; fin=np.isfinite(o)&m; o=spread(np.where(fin,o,0),fin) if not fin.all() else o; return o
def up4(z,sig=1.): return cv2.GaussianBlur(cv2.resize(z.astype(np.float32),None,fx=UP,fy=UP,interpolation=cv2.INTER_CUBIC),(0,0),UP*sig).astype(float)

# ---------------------------------------------------------------- 흰 나무
TREE=dict(fork=8.5,rise=10.5,reach=62.,lift=1.8,trunk=10.)      # 갈라지는 높이, 가지 끝까지 더 오르는 높이, 오르는 빠르기(px), 밝은 가지가 위로 올라앉는 정도, 줄기 굵기(px)
def tree(n):
    """원본: 가운데 줄기에서 사방으로 갈라지는 가지. 밝은 가지는 위쪽, 푸른 가지는 아래쪽, 보라색은 가지 끝의 둥근 싹"""
    a,m,T=lab_of(n); H,W=m.shape; G=TREE; M=smooth_mask(a); lab_,k=ndi.label(M); sz=np.bincount(lab_.ravel()); keep=sz>220; keep[0]=False; M=keep[lab_]; m=M[UP//2::UP,UP//2::UP]
    yy,xx=np.mgrid[0:H,0:W]; near=np.hypot(xx-W/2,yy-H/2)<W*.09; d1=cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5); cy,cx=np.unravel_index(np.argmax(np.where(near,d1,0)),d1.shape); g=geod(m,np.hypot(xx-cx,yy-cy)<4)
    C=np.hypot(T[...,1],T[...,2]); bud=m&(C>.10); L=T[...,0]; wh=np.where(m&~bud,L,np.nan); hi,lo=np.nanmax(wh),np.nanmin(np.where(np.isfinite(wh),wh,np.nan)); w=np.clip((L-.5*(hi+lo))/(.5*(hi-lo)),-1,1); ok=(m&~bud).astype(np.float32); w=np.where(ok>0,w,0).astype(np.float32); w=cv2.GaussianBlur(w,(0,0),7)/np.maximum(cv2.GaussianBlur(ok,(0,0),7),.05)
    ax=G['fork']+G['rise']*(1-np.exp(-g/G['reach']))+w*G['lift']*.5*np.clip(g/25,0,1); ax=ax+(noise((H,W),58.,4)-.5)*4.4*np.clip(g/110,0,1); ax=np.where(m,ax,np.nan); mm=np.isfinite(ax); ax=spread(np.where(mm,ax,0),mm); ax=ndi.gaussian_filter(ax,2.); s,far=Solid(W,H),Solid(W,H); A4=up4(ax,.6)
    # 싹은 둘레보다 살짝 통통하게 그려져 있으므로 굵기를 그대로 쓴다
    zt,axm,d,r=tube(s,M,A4,6.5,e=.85,step=18.,far=far,efar=2.6)
    # 줄기: 그림에는 가운데 뭉치만 보인다. 그 뭉치를 땅까지 내린다
    k=9; th=np.arange(k)*2*np.pi/k; top=G['fork']+.4; P=[];uv=[];ao=[]
    for R,z,o in((G['trunk']*1.55,0.,.38),(G['trunk']*1.02,1.5,.62),(G['trunk']*.80,4.6,.8),(G['trunk']*.86,top,.55)):
        for i,t in enumerate(th): f=1+.10*math.sin(3*t+1.3); P.append((cx+.5+np.cos(t)*R*f,cy+.5-np.sin(t)*R*f,z)); uv.append((cx+.5+np.cos(t)*4.5,cy+.5-np.sin(t)*4.5*(1 if z<3 else .6))); ao.append(o)
    F_=[];ref=[]
    for j in range(3):
        for i in range(k): q=(i+1)%k; F_+=[(j*k+i,j*k+q,(j+1)*k+q),(j*k+i,(j+1)*k+q,(j+1)*k+i)]; t=th[i]+np.pi/k; ref+=[(np.cos(t),np.sin(t),0.)]*2
    s.add(P,F_,uv,ao,ref,top=False); far.add([P[i] for i in range(k)]+[P[3*k+i] for i in range(k)],[f for i in range(k) for f in((i,(i+1)%k,k+(i+1)%k),(i,k+(i+1)%k,k+i))],[uv[0]]*(2*k),.6,[ref[2*i] for i in range(k) for _ in(0,1)],top=False)
    # 색: 그려진 명암은 줄이고(차이의 45%만 남김) 싹의 색은 그대로
    mc=T[m&~bud].mean(0); lab=np.where(bud[...,None],T[bud].mean(0) if bud.any() else 0,mc+(T-mc)*.45); rgb=paint(np.where(m[...,None],lab,0),m); n4=noise(M.shape,5.,1); n5=noise(M.shape,2.4,2); rgb=rgb*(1+((n4-.5)*.16+(n5-.5)*.12)[...,None])
    rel=ndi.gaussian_filter(np.where(M,zt,axm),1.)+((n5-.5)*.10+(n4-.5)*.12); nn=grad(rel); ao=np.clip(.62+.38*np.clip(d/np.maximum(r,.5),0,1),0,1)
    t1,t2=pack(rgb,0.,nn,.80,ao,M); return result(s,t1,t2,M,np.where(M,zt,0),far)

# ---------------------------------------------------------------- 해초, 덤불, 포자
def curved(n,seed,shape,lab,rcap=6.,rough=.62,bump=.10,far=True,e=.6,min_=0.,step=6.,M=None,seedn=11):
    """한 줄기에서 뻗은 그림. seed: 뿌리 자리, shape(t): 뿌리(0)에서 끝(1)까지 중심 높이, lab(t,T): 색"""
    a,m,T=lab_of(n); H,W=m.shape; M=smooth_mask(a) if M is None else M; m=M[UP//2::UP,UP//2::UP]; g=geod(m,seed(m)&m); t=g/max(g[m].max(),1); ax=ndi.gaussian_filter(shape(t),1.2); s=Solid(W,H); fr=Solid(W,H) if far else None
    zt,axm,d,r=tube(s,M,up4(ax,.6),rcap,e=e,step=step,far=fr,efar=2.2,min_=min_,bstep=step); rgb=paint(np.where(m[...,None],lab(t,T),0),m,soft=1.1); q=noise(M.shape,3.,seedn); q2=noise(M.shape,7.,seedn+1); rgb=rgb*(1+((q-.5)*.14+(q2-.5)*.14)[...,None]); rel=ndi.gaussian_filter(np.where(M,zt,axm),1.)+(q-.5)*bump; nn=grad(rel); ao=np.clip(.6+.4*np.clip(d/np.maximum(r,.5),0,1),0,1)*np.clip(.55+up4(t,.6)*1.4,0,1)
    t1,t2=pack(rgb,0.,nn,rough,ao,M); return s,t1,t2,M,zt,fr
def weed(n):
    """원본: 짙은 밑동에서 갈라져 올라가는 밝은 끝. 밑동은 땅에 두고 끝으로 갈수록 솟는다"""
    s,t1,t2,M,zt,fr=curved(n,lambda m:(lambda ys:np.arange(m.shape[0])[:,None]>=ys.max()-3)(np.where(m)[0]),lambda t:.5+7.6*t**1.12,lambda t,T:T); return result(s,t1,t2,M,np.where(M,zt,0),fr)
def lobe(n):
    """원본: 가운데에서 사방으로 뻗은 잎 한 장. 뿌리에서 솟았다가 끝이 살짝 눕는다. 빛을 받지 않는 쪽 그림(-bot)도 같은 잎이므로 같은 색을 쓴다"""
    T0=lab_of('pur-bush')[2]; mm=lab_of('pur-bush')[1]; L=T0[...,0]; hi=T0[mm&(L>np.median(L[mm]))].mean(0) if (L[mm]>np.median(L[mm])).any() else T0[mm].max(0); u,c=np.unique(np.round(L[mm],2),return_counts=True); u=u[c>8]; lo=T0[mm&(np.abs(L-u.min())<.03)].mean(0); hi=T0[mm&(np.abs(L-u.max())<.03)].mean(0)
    f=lambda t,T:lo+(hi-lo)*np.clip((t-.12)/.6,0,1)[...,None]
    s,t1,t2,M,zt,fr=curved(n,lambda m:np.arange(m.shape[1])[None,:]<=np.where(m)[1].min()+3,lambda t:.7+6.4*np.sin(np.clip(t,0,1)*np.pi*.62),f,e=.35,step=4.,rcap=3.6); return result(s,t1,t2,M,np.where(M,zt,0),fr)
def ball(s,c,r,z,nu=8,nv=5):
    """공. c: 중심(px), r: 반지름(px), z: 중심 높이(유닛)"""
    P=[];uv=[]
    for j in range(nv+1):
        a=np.pi*j/nv
        for i in range(nu): t=(i+.5*(j%2))*2*np.pi/nu; P.append((c[0]+np.cos(t)*np.sin(a)*r,c[1]-np.sin(t)*np.sin(a)*r,z+np.cos(a)*r/PX))
    F_=[f for j in range(nv) for i in range(nu) for f in(((j*nu+i),(j+1)*nu+i,(j+1)*nu+(i+1)%nu) if j%2==0 else (j*nu+i,(j+1)*nu+i,(j+1)*nu+(i+1)%nu),((j*nu+i),(j+1)*nu+(i+1)%nu,j*nu+(i+1)%nu))]; P=np.array(P); F_=np.array(F_); k=P[F_][...,2].mean(1)>=z; ref=P[F_].mean(1)-np.array([c[0],c[1],z]); ref=ref*np.array([.25,-.25,1.])
    s.add(P,F_[k],None,1.,ref[k]); q=P.copy(); q[:,:2]=(q[:,:2]-c)*.92+c; s.add(P,F_[~k],q[:,:2],.55,ref[~k],top=False)
def spore(n):
    """원본: 흰 줄기 끝에 매달린 보라색 공"""
    a,m,T=lab_of(n); H,W=m.shape; C=np.hypot(T[...,1],T[...,2]); pu=ndi.binary_opening(m&(C>.09),iterations=1); lb,k=ndi.label(pu); B=[]
    for i in range(1,k+1):
        q=lb==i
        if q.sum()<14: continue
        ys,xs=np.where(q); r=math.sqrt(q.sum()/np.pi); B.append((xs.mean()+.5,ys.mean()+.5,max(r,(xs.max()-xs.min()+1)/2.)))
    wh=m&(C<.06); ys,xs=np.where(wh); c=np.array([xs.mean()+.5,ys.mean()+.5]); yy,xx=np.mgrid[0:H,0:W]; wm=wh.copy()
    al=np.zeros((H,W,4),np.uint8); al[...,3]=np.where(wh,255,0)
    for x,y,r in B: al[np.hypot(xx+.5-x,yy+.5-y)<r*.55,3]=255                       # 줄기는 공 속까지 이어진다
    M=smooth_mask(al,sig=.7); mm=M[UP//2::UP,UP//2::UP]; i=np.argmin(np.where(mm,np.hypot(xx+.5-c[0],yy+.5-c[1]),9e9)); cy,cx=np.unravel_index(i,(H,W)); g=geod(mm,np.hypot(xx-cx,yy-cy)<2); far_=max(g[mm].max(),1); t=np.clip(g/far_,0,1); s=Solid(W,H); fr=Solid(W,H); zc=.5+2.9*t**1.1
    zt,axm,d,r_=tube(s,M,up4(ndi.gaussian_filter(zc,1.),.6),4.2,e=.6,step=10.,far=fr,efar=2.)
    for x,y,r in B: z=float(.5+2.9*t[int(np.clip(y,0,H-1)),int(np.clip(x,0,W-1))]**1.1)+.5; ball(s,np.array([x,y]),r,max(z,r/PX+.15)); ball(fr,np.array([x,y]),r,max(z,r/PX+.15),5,3)
    pc=T[pu].mean(0); lab=np.where(pu[...,None],pc,np.array([.90,0.,-.005])); base=paint(np.where(m[...,None],lab,0),m|pu,soft=.5); Bm=np.zeros(M.shape,bool); Y,X=np.mgrid[0:M.shape[0],0:M.shape[1]]
    for x,y,r in B: Bm|=np.hypot((X+.5)/UP-x,(Y+.5)/UP-y)<r*1.02
    base=np.where(Bm[...,None],F.unlab(pc),np.where(M[...,None],F.unlab(np.array([.90,0.,-.005])),base)); q=noise(M.shape,3.,21); base=base*(1+(q-.5)*.14)[...,None]; nn,ao,mk=s.maps(); rel=ndi.gaussian_filter(np.where(M,zt,axm),1.); nn=np.where((Bm&mk)[...,None],nn,grad(rel)); nn=nn+grad((q-.5)*.08)*np.array([1,1,0]); nn/=np.linalg.norm(nn,axis=-1,keepdims=True)
    t1,t2=pack(base,0.,nn,.55,np.where(Bm,1.,.8),M|Bm); return result(s,t1,t2,M|Bm,np.where(M|Bm,3.,0),fr)

# ---------------------------------------------------------------- 산호, 둥근 결정: 높이 그림과 윤곽선으로 만드는 덩어리
def lump(s,M,zt,lines_=(),pts=(),e=.7,skirt=.45,base=0.,uvin=1.2,low=None,taper=0.,band=1.2):
    """높이 지도(최종 유닛, 4배)를 윤곽과 주름선을 지켜 삼각형으로 나누고 옆면을 땅까지 내린다"""
    H4,W4=M.shape; f=at4(zt); C=contours(M,e); ins=lambda c:M[np.clip((c[:,1]*UP).astype(int),0,H4-1),np.clip((c[:,0]*UP).astype(int),0,W4-1)]; P,F_=cdt(list(C)+[l for l in lines_ if len(l)>2],[np.array([p,p+np.array([.01,0])]) for p in pts],ins); z=f(P); s.add(np.column_stack([P,z]),F_,None,1.,(0,0,1.))
    dm=ndi.distance_transform_edt(~ndi.binary_erosion(M,iterations=max(int(uvin*UP),1)),return_distances=False,return_indices=True)
    def pull(p): x,y=np.clip((p[:,0]*UP).astype(int),0,W4-1),np.clip((p[:,1]*UP).astype(int),0,H4-1); return np.stack([(dm[1][y,x]+.5)/UP,(dm[0][y,x]+.5)/UP],1)
    for c in C:                 # 옆면: 삼각분할이 윤곽 위에 새로 만든 점까지 따라간다
        ring=np.vstack([c,c[:1]]); q=[]
        for a,b in zip(ring,ring[1:]):
            l=np.hypot(*(b-a)); t=((P-a)@(b-a))/max(l*l,1e-9); d=np.abs((P[:,0]-a[0])*(b-a)[1]-(P[:,1]-a[1])*(b-a)[0])/max(l,1e-9); k=(d<.03)&(t>-1e-4)&(t<1-1e-3); q+=list(P[k][np.argsort(t[k])])
        q=np.array(q); k=len(q); zq=f(q); uv=pull(q); e_=np.roll(q,-1,0)-q; nr=np.stack([-e_[:,1],-e_[:,0],np.zeros(k)],1); mid=(q+np.roll(q,-1,0))/2; out=mid+np.stack([nr[:,0],-nr[:,1]],1)/np.maximum(np.linalg.norm(nr,axis=1,keepdims=True),1e-6)*.7; sg=np.where(ins(out),-1,1); nr=nr*sg[:,None]; nr/=np.maximum(np.linalg.norm(nr,axis=1,keepdims=True),1e-6)
        vn=nr+np.roll(nr,1,0); vn/=np.maximum(np.linalg.norm(vn,axis=1,keepdims=True),.4); move=np.stack([vn[:,0],-vn[:,1]],1); quad=[g for i in range(k) for g in((i,(i+1)%k,k+(i+1)%k),(i,k+(i+1)%k,k+i))]; ref=np.repeat(nr,2,0)
        rows=[(q-move*taper,np.full(k,base),skirt)]+([(q-move*taper*.25,np.maximum(zq-band,base+.3),.85)] if low is not None or taper else [])+[(q,zq,.95)]
        for i in range(len(rows)-1):
            a,b=rows[i],rows[i+1]; w=np.repeat(np.array([low]),k,0)+(q-q.mean(0))*.02 if low is not None and i==0 else uv; s.add(np.vstack([np.column_stack(a[:2]),np.column_stack(b[:2])]),quad,np.vstack([w,w]),np.concatenate([np.full(k,a[2]),np.full(k,b[2])]),ref,top=False)
def closed(q): return np.vstack([q,q[:1]])
def circle(c,r,k): t=np.arange(k)*2*np.pi/k; return np.stack([c[0]+np.cos(t)*r,c[1]+np.sin(t)*r],1)
def coral(n):
    """원본: 굵은 몸통 끝에 테두리가 도톰하고 속이 빈 관 세 개가 붙은 산호"""
    a,m,T=lab_of(n); H,W=m.shape; M=smooth_mask(a); L=T[...,0]; or_=m&(L>(L[m].max()+L[m].min())/2); al=np.zeros((H,W,4)); al[...,3]=np.where(or_,255,0); O=smooth_mask(al,sig=.6)&M; lb,k=ndi.label(O); Y,X=np.mgrid[0:M.shape[0],0:M.shape[1]]; t=(X/UP)/W; d=cv2.distanceTransform(np.pad(M,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]/UP
    body=2.0+1.7*t; zt=body*(.55+.45*np.sqrt(1-(1-np.clip(d/6,0,1))**2)); lines_=[];pts=[]; hole=np.zeros(M.shape,bool); rim=np.zeros(M.shape)
    for i in range(1,k+1):
        q=lb==i
        if q.sum()<60*UP*UP/4: continue
        cup=ndi.binary_fill_holes(q); ho=ndi.binary_opening(cup&~q,iterations=2); do=cv2.distanceTransform(np.pad(cup,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]/UP; di=cv2.distanceTransform(np.pad(~ho,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]/UP if ho.any() else np.full(M.shape,4.); w=do+di; u=np.clip(do/np.maximum(w,.5),0,1); zc=float(body[cup].mean())+2.1
        up_=zc-1.7*np.clip(1-u/.32,0,1)**1.5+.55*np.sin(np.pi*np.clip(u,0,1)); zt=np.where(cup&~ho,np.maximum(up_,zt),zt)
        if ho.any():
            dh=cv2.distanceTransform(np.pad(ho,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]/UP; zt=np.where(ho,zc-2.4*np.clip(dh/2.2,0,1)**.7-.2,zt); hole|=ho; rim=np.where(ho,np.clip(dh/2.5,0,1),rim); lines_+=[l for l in contours(ho,.8,area=2.)]; ys,xs=np.where(dh>dh.max()-.2); pts.append(np.array([xs.mean()/UP,ys.mean()/UP]))
        lines_+=[l for l in contours(ndi.binary_erosion(cup,iterations=int(1.3*UP))|ho,.8,area=4.)]+[l for l in contours(ndi.binary_dilation(cup,iterations=2)&M,.9,area=4.) if len(l)<60]
    zt=ndi.gaussian_filter(np.where(M,zt,0),UP*.35)/np.maximum(ndi.gaussian_filter(M.astype(float),UP*.35),.3); s,fr=Solid(W,H),Solid(W,H); inside=ndi.binary_erosion(M,iterations=2); rust=np.argwhere(ndi.binary_erosion(m&~or_,iterations=4)); ry,rx=rust[np.argmin(rust[:,1])]+.5; lump(s,M,zt,[l for l in lines_],pts,e=.8,low=(rx+1,ry),taper=2.6,band=1.0); lump(fr,M,zt,(),pts,e=2.4,low=(rx+1,ry))
    rgb=paint(np.where(m[...,None],T,0),m,soft=.8); q=noise(M.shape,3.4,31); rgb=rgb*(1+(q-.5)*.16)[...,None]*(1-.55*rim)[...,None]; nn=grad(ndi.gaussian_filter(np.where(M,zt,spread(zt,M)),1.2)+(q-.5)*.10); ao=np.clip(1-.7*rim,0,1)*np.clip(.6+.4*np.clip(d/3,0,1),0,1); t1,t2=pack(rgb,0.,nn,.55,ao,M); return result(s,t1,t2,M,np.where(M,zt,0),fr)
def bud(n):
    """원본: 산호 가운데의 작은 덩어리"""
    a,m,T=lab_of(n); H,W=m.shape; M=smooth_mask(a); d=cv2.distanceTransform(np.pad(M,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]/UP; R=d.max(); zt=3.0+1.5*np.sqrt(1-(1-np.clip(d/R,0,1))**2); ys,xs=np.where(d>R-.3); s,fr=Solid(W,H),Solid(W,H); p=[np.array([xs.mean()/UP,ys.mean()/UP])]; lump(s,M,zt,contours(d>R*.35,.4,area=1.),p,e=.45); lump(fr,M,zt,(),p,e=1.2); rgb=paint(np.where(m[...,None],T,0),m); q=noise(M.shape,3.,33); t1,t2=pack(rgb*(1+(q-.5)*.12)[...,None],0.,grad(ndi.gaussian_filter(np.where(M,zt,3.),1.2)+(q-.5)*.08),.55,np.ones(M.shape),M); return result(s,t1,t2,M,np.where(M,zt,0),fr)

# ---------------------------------------------------------------- 결정: 각진 면마다 무늬 자리를 따로 둔다
class Facets:
    """평평한 면(삼각형, 사각형)의 모음. 면마다 무늬 칸을 하나씩 주고, 색은 위에서 본 원본의 그 자리에서 가져온다. 모서리는 빛이 맺히게 깎는다"""
    def __init__(s,w,h): s.w,s.h=w,h; s.q=[]
    def add(s,P,out,shade=1.,ao=(1.,1.,1.,1.),edge=(1,1,1,1),tint=None,near=None):
        """P: 꼭짓점 3~4개(px,px,유닛). out: 바깥 방향. edge: 변마다 깎을지. near: 변마다 맞닿은 면의 노멀"""
        P=np.asarray(P,float); W=P*np.array([.25,-.25,1.]); n=np.cross(W[1]-W[0],W[2]-W[0]); 
        if np.linalg.norm(n)<1e-6 and len(P)==4: n=np.cross(W[2]-W[0],W[3]-W[0])
        n/=max(np.linalg.norm(n),1e-9); n=n if n@np.asarray(out,float)>=0 else -n; s.q.append(dict(P=P,n=n,shade=shade,ao=ao,edge=edge,tint=tint,near=near)); return n
    def bake(s,color,rough,metal,S,detail=None,round_=1.3):
        """color(x,y): 원본 자리의 색. 반환: 정점, 무늬 두 장"""
        W4,H4=s.w*S,s.h*S; N=len(s.q); c=1
        while True:            # 칸 크기: 캔버스에 모두 들어가는 가장 큰 정사각형
            side=int(W4/c)
            if (H4//side)*c>=N: break
            c+=1
        t1=np.zeros((H4,W4,4),np.float32); t2=np.zeros((H4,W4,4),np.float32); t2[...,2]=rough; t2[...,:2]=.5; t2[...,3]=1.; V=[]; rnd=np.random.default_rng(2); m=2.5
        for i,q in enumerate(s.q):
            ox,oy=(i%c)*side,(i//c)*side; P=q['P']; k=len(P); n=q['n']; a,b=m,side-m; uv=np.array([(a,b),(b,b),(b,a),(a,a)] if k==4 else [(a,b),(b,b),((a+b)/2,a)]); yy,xx=np.mgrid[0:side,0:side]; X,Y=xx+.5,yy+.5
            if k==4: u=np.clip((X-a)/(b-a),0,1); v=np.clip((b-Y)/(b-a),0,1); w=np.stack([(1-u)*(1-v),u*(1-v),u*v,(1-u)*v],-1); dist=[v,1-u,1-v,u]
            else: v=np.clip((b-Y)/(b-a),0,1); half=np.maximum((1-v)*(b-a)/2,.4); u=np.clip((X-(a+b)/2)/half,-1,1)*.5+.5; w=np.stack([(1-v)*(1-u),(1-v)*u,v],-1); dist=[v,(1-u),u]
            pos=w@P; ao=w@np.array(q['ao'][:k]); rgb=color(pos[...,0],pos[...,1])*q['shade'] if q['tint'] is None else np.broadcast_to(np.asarray(q['tint'])*q['shade'],pos.shape).copy()
            ln=[np.linalg.norm((P[(j+1)%k]-P[j])*np.array([.25,.25,1.])) for j in range(k)]; hgt=[None]*k; n2=np.broadcast_to(n,pos.shape).copy()
            for j in range(k):   # 모서리 깎기: 변에서 round_ px 안쪽까지 이웃 면 쪽으로 기울인다
                if not q['edge'][j]: continue
                g=(np.array([.25,-.25,1.])*(P[(j+1)%k]-P[j])); g/=max(np.linalg.norm(g),1e-9); o=np.cross(g,n); cen=(P.mean(0)-(P[j]+P[(j+1)%k])/2)*np.array([.25,-.25,1.]); o=o if o@cen<0 else -o; depth=abs(cen@o)*(1.6 if k==4 else 2.6); far_=dist[j]*max(depth,.05); f=np.clip(1-far_/(round_*.25),0,1)**1.5*.55; t=o if q['near'] is None or q['near'][j] is None else (q['near'][j]+n)*.5-n; n2=n2+f[...,None]*t
            if detail is not None: d=detail(pos,n); rgb=rgb*(1+d[...,None])
            n2/=np.linalg.norm(n2,axis=-1,keepdims=True); q3=n2*np.array([1,1,K]); q3/=np.linalg.norm(q3,axis=-1,keepdims=True); sl=(slice(oy,oy+side),slice(ox,ox+side)); t1[sl]=np.dstack([rgb,np.full(ao.shape,metal)]); t2[sl]=np.dstack([q3[...,0]*.5+.5,q3[...,1]*.5+.5,np.full(ao.shape,rough),np.clip(ao,.1,1)])
            nm=n*np.array([1,1,K]); nm/=np.linalg.norm(nm); up=nm[2]>.12; nv=np.array([0,0,1.]) if up else np.array([nm[0],nm[1],min(nm[2],.03)]); uvp=(uv+[ox,oy])/S
            for j in((0,1,2),(0,2,3))[:k-2]:
                for o_ in j: V.append((P[o_][0],P[o_][1],P[o_][2]/K,uvp[o_][0],uvp[o_][1],q['ao'][o_],*nv))
        s.mid=np.array([((i%c+.5)*side/S,(i//c+.5)*side/S) for i in range(N)]); return np.array(V,np.float32).reshape(-1,3,9),(np.clip(t1,0,1)*255).round().astype(np.uint8),(np.clip(t2,0,1)*255).round().astype(np.uint8)

def far_of(fr,F_):
    """멀리서 쓰는 면: 본체에서 방향이 가장 비슷한 면의 색과 노멀을 빌린다"""
    N=np.array([q['n'] for q in F_.q]); V=[]
    for q in fr.q:
        i=int(np.argmax(N@q['n'])); n=N[i]*np.array([1,1,K]); n/=np.linalg.norm(n); m=q['n']*np.array([1,1,K]); m/=np.linalg.norm(m); nv=(0,0,1.) if n[2]>.12 else (m[0],m[1],min(m[2],.03)); k=len(q['P'])
        for t in((0,1,2),(0,2,3))[:k-2]:
            for o in t: V.append((q['P'][o][0],q['P'][o][1],q['P'][o][2]/K,*F_.mid[i],q['ao'][o],*nv))
    return np.array(V,np.float32).reshape(-1,3,9)
def sampler(lab,m,keep,mid=None):
    """원본 색에서 그려진 명암을 keep만큼만 남긴 색을 자리로 찾는다"""
    mc=np.median(lab[m],0) if mid is None else mid; q=np.where(m[...,None],mc+(lab-mc)*np.array([keep,max(keep,.7),max(keep,.7)]),0); rgb=paint(q,m,2,.7); H,W=m.shape
    return lambda x,y:rgb[np.clip((y*2).astype(int),0,H*2-1),np.clip((x*2).astype(int),0,W*2-1)]

def spikes(n):
    """원본: 한가운데에서 사방으로 뻗은 뾰족한 결정. 그림의 뾰족한 끝을 모두 찾아 하나씩 육각 송곳으로 세운다"""
    a,m,T=lab_of(n); H,W=m.shape; M=smooth_mask(a,sig=.35); vib=n.startswith('vibrant'); C=max(contours(M,1.1,area=20.),key=lambda c:cv2.contourArea(c.astype(np.float32))); sg=np.sign(cv2.contourArea(C.astype(np.float32),True)); k=len(C); tips=[]
    d=cv2.distanceTransform(np.pad(M,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]/UP; core=ndi.gaussian_filter(d**2,UP*5.); cy,cx=np.unravel_index(np.argmax(core),core.shape); c0=np.array([cx,cy])/UP; per=np.append(0,np.cumsum(np.hypot(*(np.roll(C,-1,0)-C).T))); tot=per[-1]
    def along(s_): s_=s_%tot; i=min(np.searchsorted(per,s_,'right')-1,k-1); f=(s_-per[i])/max(per[i+1]-per[i],1e-6); return C[i]+(C[(i+1)%k]-C[i])*f
    for i in range(k):
        p=C[i]; best=None
        for l in(9.,14.):
            u,v=along(per[i]-l)-p,along(per[i]+l)-p; u,v=u/max(np.hypot(*u),1e-6),v/max(np.hypot(*v),1e-6); an=math.degrees(math.acos(np.clip(u@v,-1,1))); ax=u+v; q=p+ax/max(np.hypot(*ax),1e-6)*2.; x,y=int(np.clip(q[0]*UP,0,W*UP-1)),int(np.clip(q[1]*UP,0,H*UP-1))
            if an<58 and M[y,x] and (best is None or an<best[1]): best=(ax/np.hypot(*ax),an)
        if best: tips.append((p,best[0],best[1]))
    out=[]
    for p,ax,an in sorted(tips,key=lambda t:t[2]):       # 같은 끝에서 둘 이상 잡히면 가장 뾰족한 것만
        if all(np.hypot(*(p-q[0]))>5 for q in out): out.append((p,ax,an))
    Ll=T[...,0]; lightm=m&(Ll>(np.percentile(Ll[m],8)+np.percentile(Ll[m],92))/2); al=np.zeros((H,W,4)); al[...,3]=np.where(lightm,255,0); Lm=smooth_mask(al,sig=.4); inner=[]
    for c in contours(Lm,1.0,area=25.):
        pr=np.append(0,np.cumsum(np.hypot(*(np.roll(c,-1,0)-c).T))); tt=pr[-1]
        def al2(s_,c=c,pr=pr,tt=tt): s_=s_%tt; i=min(np.searchsorted(pr,s_,'right')-1,len(c)-1); f=(s_-pr[i])/max(pr[i+1]-pr[i],1e-6); return c[i]+(c[(i+1)%len(c)]-c[i])*f
        for i in range(len(c)):
            p=c[i]; u,v=al2(pr[i]-12.)-p,al2(pr[i]+12.)-p; u,v=u/max(np.hypot(*u),1e-6),v/max(np.hypot(*v),1e-6); an=math.degrees(math.acos(np.clip(u@v,-1,1))); ax=u+v; ax=ax/max(np.hypot(*ax),1e-6); q=p+ax*3.; x,y=[int(np.clip(o_*UP,0,z_*UP-1)) for o_,z_ in((q[0],W),(q[1],H))]
            tc=c0-p; far_c=np.hypot(*tc)
            if an<46 and Lm[y,x] and 9<far_c<.62*np.median([np.hypot(*(c0-o_[0])) for o_ in out]) and (ax@tc)/far_c>.72 and d[int(np.clip(p[1]*UP,0,H*UP-1)),int(np.clip(p[0]*UP,0,W*UP-1))]>4.5 and all(np.hypot(*(p-o_[0]))>9 for o_ in out+inner): inner.append((p,ax,an))
    # 송곳마다: 그림에서 재는 폭, 밑동 자리, 그림에 보이는 길이
    S_=[]; inside=lambda q:0<=q[0]<W and 0<=q[1]<H and M[int(q[1]*UP),int(q[0]*UP)]
    for p,ax,an in out:
        nrm=np.array([-ax[1],ax[0]]); L=(c0-p)@ax; off=abs((c0-p)@nrm); ws=[]
        for t in np.arange(4.,90.,2.):
            q=p+ax*t
            if not inside(q): break
            w=[]
            for g in(1,-1):
                r=0.
                while r<40 and inside(q+nrm*g*r): r+=.5
                w.append(r)
            ws.append((t,w[0]+w[1]))
        ws=np.array(ws); 
        if len(ws)<2: continue
        tan=np.median(ws[:max(len(ws)//3,3),1]/ws[:max(len(ws)//3,3),0]); grow=np.where(ws[:,1]>ws[:,0]*tan*1.55+2.)[0]; body=ws[grow[0],0] if len(grow) else ws[-1,0]; l=min(max(L+1.,body+4.),body+44.) if off<20 else body+8.; l=min(l,ws[-1,0]+2.); S_.append(dict(p=p,ax=ax,l=l,w=float(np.clip(tan*body,3.,26.)),body=body,up=False))
    for p,ax,an in inner: S_.append(dict(p=p,ax=ax,l=float(np.clip(np.hypot(*(c0-p)),12.,30.)),w=float(np.median([q['w'] for q in S_])),body=20.,up=True))
    ratio=np.array([q['l']/q['w'] for q in S_ if not q['up']]); A=np.percentile(ratio,88)*1.06; F_=Facets(W,H); fr=Facets(W,H); Lmax=max(q['l'] for q in S_); S_.sort(key=lambda q:q['l'])
    col=sampler(T,m,.42); dm=ndi.distance_transform_edt(~m,return_distances=False,return_indices=True)
    for i,q in enumerate(S_):
        full=np.clip(q['w']*A,q['l']*1.03,q['l']*2.2); el=math.acos(np.clip(q['l']/full,0,1)); el=np.clip(el,math.radians(20),math.radians(51)) if not q['up'] else math.radians(56); rise=q['l']/PX*math.tan(el); r=q['w']*.56; b=q['p']+q['ax']*q['l']; z0=.9+.5*(i%3); ax3=np.array([-q['ax'][0]*q['l']/PX,q['ax'][1]*q['l']/PX,rise]); ax3/=np.linalg.norm(ax3); side=np.array([-ax3[1],ax3[0],0.]); side/=np.linalg.norm(side); up=np.cross(ax3,side); up=up if up[2]>0 else -up
        tip=np.array([q['p'][0],q['p'][1],z0+rise]); cen=np.array([b[0],b[1],z0-.6]); at=lambda t,f:[cen+(tip-cen)*t+(side*math.cos(g)+up*math.sin(g)*.92)*np.array([PX,-PX,1])*(r*f/PX) for g in np.radians(np.arange(6)*60)]; R_=[at(0.,.30),at(.17,1.),at(.62,.47)]       # 밑동은 오므리고, 가장 굵은 곳을 지나 끝으로 갈수록 뾰족해진다
        cm=lambda P:(np.mean(P,0)-cen)*np.array([.25,-.25,1.]); o=lambda P:cm(P)-ax3*(cm(P)@ax3)
        def nor(g): W_=np.array(g)*np.array([.25,-.25,1.]); x=np.cross(W_[1]-W_[0],W_[2]-W_[0]); x/=max(np.linalg.norm(x),1e-9); return x if x@o(g)>0 else -x
        N0=[nor([R_[0][j],R_[0][(j+1)%6],R_[1][(j+1)%6],R_[1][j]]) for j in range(6)]; N1=[nor([R_[1][j],R_[1][(j+1)%6],R_[2][(j+1)%6],R_[2][j]]) for j in range(6)]
        for j in range(6):
            k=(j+1)%6; sh=1. if N1[j][2]>-.1 else .72; F_.add([R_[0][j],R_[0][k],R_[1][k],R_[1][j]],N0[j],sh*.9,(.35,.35,.7,.7),(0,1,1,1),near=[None,N0[k],N1[j],N0[j-1]]); F_.add([R_[1][j],R_[1][k],R_[2][k],R_[2][j]],N1[j],sh,(.70,.70,.96,.96),(1,1,0,1),near=[N0[j],N1[k],None,N1[j-1]]); g=[R_[2][j],R_[2][k],tip]; F_.add(g,nor(g),sh*1.04,(.96,.96,1.),(0,1,1),near=[None,N1[k],N1[j-1]])
        hexa=R_[1]
        if q['l']>Lmax*.28:
            for j in range(0,6,2): g=[hexa[j],hexa[(j+2)%6],tip]; fr.add(g,o(g),1.,(.6,.6,1.),(0,0,0))
    # 밑자락: 원본에서 밝은 면 둘레의 어두운 부분. 윤곽에서 땅에 닿고 가운데로 갈수록 솟는 낮은 비탈
    Cb=contours(M,1.7,area=12.); m1=M[UP//2::UP,UP//2::UP]; d1=d[UP//2::UP,UP//2::UP]; Lk=[split(simplify(l,2.0),30.) for l in lines(thin(m1),d1,1.6) if len(l)>7]; ins=lambda c:M[np.clip((c[:,1]*UP).astype(int),0,H*UP-1),np.clip((c[:,0]*UP).astype(int),0,W*UP-1)]; P,G=cdt(Cb,Lk,ins); df=at4(d); on=cKDTree(np.concatenate([split(np.vstack([c,c[:1]]),.5) for c in Cb])).query(P)[0]<.36; hz=np.where(on,0.,np.minimum(df(P)*.25*1.15,3.6))
    for f in G: F_.add([np.array([*P[i],hz[i]]) for i in f],(0,0,1),.70,[.45 if on[i] else .85 for i in f],(0,0,0))
    Cf=contours(M,4.5,area=60.); Pf,Gf=cdt(Cf,[],ins); r2=np.hypot(*(Pf-c0).T)
    for f in Gf: fr.add([np.array([*Pf[i],max(3.0-r2[i]*.06,0.)]) for i in f],(0,0,1),.70,(.6,.6,.6),(0,0,0))
    n6=noise((H,W),7.,5); det=lambda p,n_:((noise_at(n6,p)-.5)*.16); v,t1,t2=F_.bake(col,.34,.0,2,det); vf=far_of(fr,F_) if fr.q else None
    z=np.where(M,np.clip(3.+d*.35,0,9),0); t1,t2=[cv2.resize(t,None,fx=2,fy=2,interpolation=cv2.INTER_NEAREST) for t in(t1,t2)]; return dict(mesh=(v,t1,t2,M,(z/K).astype(np.float32),None,(0,0),1),far=vf,info=f'송곳 {len(S_)}개(안쪽 {len(inner)})')
def noise_at(q,p): H,W=q.shape; return q[np.clip(p[...,1].astype(int),0,H-1),np.clip(p[...,0].astype(int),0,W-1)]

BLOCKS={      # (중심 x,y, 폭, 깊이, 기울기, 윗면 높이). 폭과 자리, 기울기는 원본에서 잰 값이고 높이는 겹친 순서대로 정한 값
 'crystal-blocks1':[(30,104,40,37,30,5.4),(77,97,28,32,30,6.2),(98,109,27,28,-15,7.4),(57,108,30,27,30,8.0),(84,72,52,42,30,8.8),(42,44,56,42,30,9.4),(92,31,47,32,30,10.8),(31,76,36,46,30,10.8),(65,56,24,22,30,12.4),(25,21,20,19,30,11.8),(57,20,21,19,30,13.2),(15,63,21,20,30,12.6),(81,79,22,19,30,12.4),(95,38,14,12,30,13.6)],
 'crystal-blocks2':[(71,97,25,20,30,5.2),(100,85,27,38,30,8.0),(31,68,41,47,30,9.2),(68,68,37,39,30,11.2),(93.5,26,40,42,30,11.6),(68,30,28,30,30,13.0),(43,40,20,20,30,11.8),(96,49,20,22,30,13.2),(63,40,18,17,30,15.0)],
 'crystal-blocks3':[(12,55,20,19,45,6.6),(42,83,34,34,45,8.6),(73,74,22,24,45,8.8),(28,21,32,27,-33,9.8),(52,30,25,28,0,11.2),(74,34,19,18,30,9.6),(71,50,24,24,45,12.0),(42,55,36,36,45,13.4)]}
def cubes(n):
    """원본: 크기가 다른 네모 결정이 포개진 덩어리. 밝은 띠와 어두운 띠는 윗면 둘레의 비탈이다"""
    a,m,T=lab_of(n); H,W=m.shape; L=T[...,0]; mid=np.median(T[m&(np.abs(L-np.median(L[m]))<.02)],0); F_=Facets(W,H); fr=Facets(W,H); lt=T[m&(L>mid[0]+.05)].mean(0); dk=T[m&(L<mid[0]-.05)].mean(0); base=np.array(F.unlab(mid*.5+lt*.5)); wall_=np.array(F.unlab((mid*.5+lt*.5)*np.array([1,.7,.7])+dk*np.array([0,.3,.3]))); u4=noise((H,W),9.,8)
    for cx,cy,w,h,an,z in BLOCKS[n]:
        t=math.radians(an); u=np.array([math.cos(t),math.sin(t)]); v=np.array([-math.sin(t),math.cos(t)]); b=min(7.,min(w,h)*.24); c=np.array([cx,cy]); dz=b/PX*1.15; q=lambda k,zz:[np.array([*(c+u*sx*(w/2-k)+v*sy*(h/2-k)),zz]) for sx,sy in((-1,1),(1,1),(1,-1),(-1,-1))]; B,E_,Tp=q(0,0.),q(0,z-dz),q(b,z); N_=[v,u,-v,-u]; side=[(0,1),(1,2),(2,3),(3,0)]; tone=1+(noise_at(u4,np.array([cx,cy,0]))-.5)*.10
        nt=np.array([0,0,1.]); ns=[]
        for (i,j),o in zip(side,N_): k=np.array([o[0],-o[1],0.]); s_=k*dz+nt*(b/PX); ns.append((k,s_/np.linalg.norm(s_)))
        F_.add([Tp[0],Tp[1],Tp[2],Tp[3]],nt,tone*1.0,near=[ns[i][1] for i in range(4)],tint=base)
        for r,((i,j),(k,s_)) in enumerate(zip(side,ns)):
            F_.add([E_[i],E_[j],Tp[j],Tp[i]],s_,tone*1.0,(.9,.9,1,1),near=[k,ns[(r+1)%4][1],nt,ns[(r-1)%4][1]],tint=base); F_.add([B[i],B[j],E_[j],E_[i]],k,tone*.93,(.38,.38,.92,.92),(0,1,1,1),near=[None,ns[(r+1)%4][0],s_,ns[(r-1)%4][0]],tint=wall_); fr.add([B[i],B[j],E_[j],E_[i]],k,tone*.93,(.5,.5,.95,.95),(0,0,0,0),tint=wall_)
        fr.add(E_,nt,tone,edge=(0,0,0,0),tint=base)
    Mb=ndi.binary_erosion(smooth_mask(a),iterations=int(1.5*UP)); Cb=contours(Mb,2.2,area=30.); ins=lambda c:Mb[np.clip((c[:,1]*UP).astype(int),0,H*UP-1),np.clip((c[:,0]*UP).astype(int),0,W*UP-1)]; P,G=cdt(Cb,[],ins)      # 결정들 사이로 보이는 낮은 덩어리
    for f in G: F_.add([np.array([*P[i],3.0]) for i in f],(0,0,1),.80,(.55,.55,.55),(0,0,0),tint=wall_)
    for c in Cb:
        for i in range(len(c)):
            p,q=c[i],c[(i+1)%len(c)]; o=np.array([(q-p)[1],(q-p)[0]]); o=o/max(np.hypot(*o),1e-6); t=(p+q)/2+np.array([o[0],-o[1]])*2.; o=-o if ins(t[None])[0] else o; F_.add([np.array([*p,0.]),np.array([*q,0.]),np.array([*q,3.0]),np.array([*p,3.0])],(o[0],o[1],0.),.80,(.35,.35,.8,.8),(0,1,1,1),tint=wall_)
    n6=noise((H,W),6.,15); det=lambda p,n_:(noise_at(n6,p)-.5)*.14; vv,t1,t2=F_.bake(None,.30,.25,2,det); vf=far_of(fr,F_)
    M=smooth_mask(a); yy,xx=np.mgrid[0:M.shape[0],0:M.shape[1]]; z=np.zeros(M.shape)
    for cx,cy,w,h,an,zz in BLOCKS[n]: t=math.radians(an); x,y=xx/UP-cx,yy/UP-cy; z=np.where((np.abs(x*math.cos(t)+y*math.sin(t))<w/2)&(np.abs(-x*math.sin(t)+y*math.cos(t))<h/2),np.maximum(z,zz),z)
    t1,t2=[cv2.resize(t,None,fx=2,fy=2,interpolation=cv2.INTER_NEAREST) for t in(t1,t2)]; return dict(mesh=(vv,t1,t2,z>0,(z/K).astype(np.float32),None,(0,0),1),far=vf,info=f'결정 {len(BLOCKS[n])}개')

ORBS={        # (중심 x,y, 반지름, 꼭대기 높이). 자리와 크기는 원본의 밝은 원과 어두운 둘레에서 잰 값, 높이는 정한 값
 'crystal-orbs1':[(62,42,26,12.6),(56,43,9.5,14.6),(24,37,20,10.2),(36,11,13,8.6),(72,11,12,8.8),(93,30,19,11.0),(18,60,9.5,6.4),(45,82,17,9.0),(68,94,25,6.6),(88,83,21,9.2),(99,79,11,11.4)],
 'crystal-orbs2':[(52,24,23,9.0),(66,14,18,10.2),(93,33,15,12.0),(80,43,22,10.0),(59,56,24,9.6),(107,63,12.5,9.2),(41,77,14,8.2),(84,84,16,11.0),(79,95,17,8.0),(100,96,10.5,8.4),(56,20,8,10.8)],
 'crystal-orbs3':[(50,11,12.5,9.2),(48,29,15,10.6),(67,24,9.5,8.8),(36,34,14,7.8),(34,47,9.5,8.8),(46,63,20,10.8),(61,54,14,12.0),(81,57,16,11.0),(99,62,10,8.8),(44,88,24,8.2),(66,84,7,8.6),(33,72,10,6.8)]}
def orbs(n):
    """원본: 크기가 다른 공 모양 결정이 뭉친 덩어리"""
    a,m,T=lab_of(n); H,W=m.shape; M=smooth_mask(a); Y,X=np.mgrid[0:M.shape[0],0:M.shape[1]]; X,Y=(X+.5)/UP,(Y+.5)/UP; d=cv2.distanceTransform(np.pad(M,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]/UP; zt=1.4+2.8*np.sqrt(1-(1-np.clip(d/9,0,1))**2); L=[];P=[]; own=np.zeros(M.shape,int)
    for i,(x,y,r,z) in enumerate(ORBS[n]):
        q=np.hypot(X-x,Y-y); s_=z-r/PX+np.sqrt(np.maximum(r*r-q*q,0))/PX; k=(q<r*.985)&(s_>zt); zt=np.where(k,s_,zt); own=np.where(k,i+1,own)
    for i,(x,y,r,z) in enumerate(ORBS[n]):
        for f,k in((.98,14 if r>12 else 10),(.80,12 if r>12 else 9),(.48,8 if r>12 else 6)): L.append(closed(circle((x,y),r*f,k))) if f>.9 else P.extend(list(circle((x,y),r*f,k)))
        P.append(np.array([x,y]))
    ins=lambda p:0<=p[0]<W and 0<=p[1]<H and M[int(p[1]*UP),int(p[0]*UP)]; P=[p for p in P if ins(p) and (lambda o:zt[int(p[1]*UP),int(p[0]*UP)]>0)(0)]; zt=np.where(M,zt,0); zs=ndi.gaussian_filter(zt,UP*.3)/np.maximum(ndi.gaussian_filter(M.astype(float),UP*.3),.4)
    s,fr=Solid(W,H),Solid(W,H); keep=[]
    for i,p in enumerate(P):
        if all(np.hypot(*(p-q))>2.6 for q in keep): keep.append(p)
    lump(s,M,zs,[],keep+[p for l in L for p in split(l,99.)[:-1] if ins(p) and all(np.hypot(*(p-q))>2.2 for q in keep)],e=1.0,taper=1.2,band=1.4); lump(fr,M,zs,[],[np.array(o[:2],float) for o in ORBS[n]],e=3.)
    Lm=T[...,0]; v,c=np.unique(np.round(Lm[m],2),return_counts=True); lo,md,_=sorted(v[np.argsort(-c)[:3]]); base=T[m&(np.abs(Lm-md)<.03)].mean(0); rgb=np.array(F.unlab(base))*np.ones(M.shape+(3,)); q=noise(M.shape,5.,41); q2=noise(M.shape,16.,42); rgb=rgb*(1+((q-.5)*.06+(q2-.5)*.20)[...,None]); dark=m&(Lm<(lo+md)/2); lb,k=ndi.label(dark); dot=np.zeros((H,W),bool)
    for i in range(1,k+1):
        if 8<(lb==i).sum()<70: dot|=lb==i
    al=np.zeros((H,W,4)); al[...,3]=np.where(dot,255,0); D=ndi.gaussian_filter(smooth_mask(al,sig=.6).astype(float),UP*.6); rgb=rgb*(1-.42*D)[...,None]; zt=zt-D*.55; dz=ndi.gaussian_filter(zt,UP*3.); ao=np.clip(.75+(zt-dz)*.28,.35,1); rgb=rgb*(.82+.18*np.clip(ao,0,1))[...,None]; nn=grad(ndi.gaussian_filter(spread(zt,M),1.6)+(q-.5)*.05); t1,t2=pack(rgb,0.,nn,.26,ao,M); return result(s,t1,t2,M,zt,fr)|dict(info=f'공 {len(ORBS[n])}개')

def diamond(n):
    """원본: 윗면이 평평하고 둘레가 비스듬히 깎인 큰 결정. 밝은 쪽과 어두운 쪽은 둘레 비탈, 가운데 밝은 마름모는 윗면에 솟은 작은 각"""
    a,m,T=lab_of(n); H,W=m.shape; M=smooth_mask(a,sig=.8); L=T[...,0]; v,c=np.unique(np.round(L[m],2),return_counts=True); v=v[c>.03*m.sum()]; lo,hi=v.min(),v.max(); md=T[m&(np.abs(L-lo)>.04)&(np.abs(L-hi)>.04)].mean(0); mid=m&(np.abs(L-lo)>.045)&(np.abs(L-hi)>.045); light=m&(np.abs(L-hi)<=.045); lb,k=ndi.label(light); small=np.zeros_like(m)
    for i in range(1,k+1):
        if (lb==i).sum()<.05*m.sum() and not (ndi.binary_dilation(lb==i,iterations=2)&~m).any(): small|=lb==i
    pl=ndi.binary_opening(mid|small,iterations=4); lb,k=ndi.label(pl); pl=lb==np.argmax(np.bincount(lb.ravel())[1:])+1; al=np.zeros((H,W,4)); al[...,3]=np.where(pl,255,0); Pm=smooth_mask(al,sig=1.6); O=max(contours(M,2.0),key=len); I=max(contours(Pm,1.8),key=len); F_=Facets(W,H); fr=Facets(W,H); G=(2.8,9.6); ctr=O.mean(0); col=sampler(T,m,.62,md)
    from mathutils.geometry import delaunay_2d_cdt
    from mathutils import Vector
    n0,n1=len(O),len(I); V=[Vector(map(float,p)) for p in np.vstack([O,I])]; E=[(i,(i+1)%n0) for i in range(n0)]+[(n0+i,n0+(i+1)%n1) for i in range(n1)]; R=delaunay_2d_cdt(V,E,[],0,1e-3); P=np.array([(p.x,p.y) for p in R[0]]); inn=at4(Pm.astype(float)); ip=cv2.approxPolyDP(I.astype(np.float32),.01,True).reshape(-1,2)
    zv=np.array([G[1] if min(o_ for o_ in R[3][i])>=n0 else G[0] for i in range(len(P))]); tri=[f for f in R[2]]
    for f in tri:
        q=P[list(f)]; c=q.mean(0)
        if cv2.pointPolygonTest(O.astype(np.float32),(float(c[0]),float(c[1])),False)<0: continue
        g=[np.array([*q[i],zv[f[i]]]) for i in range(3)]; 
        if zv[list(f)].min()>=G[1]: continue
        F_.add(g,(0,0,1),1.,[.8 if z<G[1] else 1. for z in zv[list(f)]]); 
    bt=None
    if small.any(): ys,xs=np.where(small); bt=np.array([xs.mean()+.5,ys.mean()+.5]); br=math.sqrt(small.sum()/2.)*1.05
    pc=I.mean(0); 
    for i in range(n1): j=(i+1)%n1; F_.add([np.array([*I[i],G[1]]),np.array([*I[j],G[1]]),np.array([*pc,G[1]+.35])],(0,0,1),1.,(1,1,1),(1,0,0))
    if bt is not None:
        q=[np.array([*(bt+np.array(o_)*br),G[1]+.2]) for o_ in((0,-1),(1,0),(0,1),(-1,0))]; ap=np.array([*bt,G[1]+1.7])
        for i in range(4): F_.add([q[i],q[(i+1)%4],ap],(0,0,1),1.03,(.8,.8,1),(0,1,1))
    for i in range(n0): j=(i+1)%n0; o_=((O[i]+O[j])/2-ctr)*np.array([1,-1]); F_.add([np.array([*O[i],0.]),np.array([*O[j],0.]),np.array([*O[j],G[0]]),np.array([*O[i],G[0]])],(*o_,0.),.9,(.38,.38,.9,.9),(0,1,1,1)); fr.add([np.array([*O[i],0.]),np.array([*O[j],0.]),np.array([*O[j],G[0]]),np.array([*O[i],G[0]])],(*o_,0.),.9,(.5,.5,.9,.9),(0,0,0,0)); fr.add([np.array([*O[i],G[0]]),np.array([*O[j],G[0]]),np.array([*pc,G[1]])],(0,0,1),1.,(.9,.9,1),(0,0,0))
    n6=noise((H,W),6.,25); vv,t1,t2=F_.bake(col,.24,.0,UP,lambda p,n_:(noise_at(n6,p)-.5)*.14,round_=1.8); vf=far_of(fr,F_); d=cv2.distanceTransform(np.pad(M,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]/UP
    return dict(mesh=(vv,t1,t2,M,(np.where(M,np.where(Pm,G[1],np.minimum(G[0]+d*.7,G[1])),0)/K).astype(np.float32),None,(0,0),1),far=vf,info=f'면 {len(F_.q)}개')

# ---------------------------------------------------------------- 궤도
TANKS={       # 궤도 자리는 게임의 treadRects(중심 기준 px: x, y, 폭, 길이). 높이는 정한 값(유닛)
 'stell':(4.6,[(-20,-25,14,51)]),'locus':(5.3,[(-31,-38,19,76)]),'precept':(6.2,[(-44,-22,30,75),(-16,-53,17,60)]),'vanquish':(7.0,[(-55,-61,28,130)]),'conquer':(8.0,[(-88.5,36.5,56,73),(-91.5,-73.5,29,17),(-56.5,-106.5,39,19)])}
TP=2.5        # 궤도 옆 테두리의 두께(px). 원본에서 줄무늬 둘레의 어두운 띠
def loop(L,H,inset=0.,seg=4):
    """옆에서 본 고리의 꼭짓점 (앞뒤, 위아래)와 바깥 방향. 게임의 mesh.vert와 같은 모양"""
    a,b=L/2-inset,H/2-inset; r=min(a,b); o=[]
    for cx,cz,t0 in((a-r,b-r,90),(a-r,-(b-r),0),(-(a-r),-(b-r),-90),(-(a-r),b-r,-180)):
        for k in range(seg+1): t=math.radians(t0-90*k/seg); o.append((cx+math.cos(t)*r,cz+math.sin(t)*r,math.cos(t),math.sin(t)))
    q=[]
    for p in o:
        if not q or math.hypot(p[0]-q[-1][0],p[1]-q[-1][1])>1e-3: q.append(p)
    if math.hypot(q[0][0]-q[-1][0],q[0][1]-q[-1][1])<1e-3: q.pop()
    return np.array(q)
def tones3(n):
    """궤도 그림의 세 색: 테두리, 밝은 마디, 어두운 마디"""
    a,m,T=lab_of(n); L=T[...,0]; e=m&~ndi.binary_erosion(m,iterations=2); fr=np.median(T[e],0); i=ndi.binary_erosion(m,iterations=4); return fr,np.median(T[i&(L>np.median(L[i]))],0) if (L[i]>np.median(L[i])).any() else T[i][L[i]>=np.percentile(L[i],70)].mean(0),T[i][L[i]<=np.percentile(L[i],25)].mean(0)
def quant(H): return math.floor(H/K*20)/20*K
def tread_body(n):
    """궤도의 몸체: 줄무늬 둘레의 어두운 테두리를 양옆 판으로 세운다. 움직이는 마디는 따로 그린다"""
    t=n[:-7]; Ht,R=TANKS[t]; Ht=quant(Ht); a=get(n); H,W=a.shape[:2]; m=a[...,3]>127; fr_,li,dk=tones3(n); s,far=Solid(W,H),Solid(W,H); top=np.zeros((H,W))
    for rx,ry,rw,rl in R:
        y0,y1=int(round(H/2+ry)),int(round(H/2+ry+rl)); cy=H/2+ry+rl/2
        for sg in(-1,1):
            cx=W/2+sg*-(rx+rw/2); top[max(y0-2,0):y1+2,max(int(cx-rw/2-TP),0):int(cx+rw/2+TP)+1]=Ht; inner=rx+rw>-TP
            for d in(-1,1):      # 바깥 판과 안쪽 판. 가운데에서 서로 겹치는 판은 만들지 않는다
                if inner and d==(1 if cx<W/2 else -1): continue
                x0=cx+d*rw/2; x1=x0+d*TP; q=loop(rl/4,Ht,.17*Ht); k=len(q); px=lambda x:np.column_stack([np.full(k,x),cy-q[:,0]*4,q[:,1]+Ht/2]); A,B=px(x0-d*.3),px(x1); V=np.vstack([A,B]); G=[];ref=[];up=[]
                for i in range(k): j=(i+1)%k; G+=[(i,j,k+j),(i,k+j,k+i)]; v=q[i,2:]+q[j,2:]; ref+=[(0,v[0],v[1])]*2; up+=[v[1]>.15]*2
                G=np.array(G);ref=np.array(ref,float);up=np.array(up); uv=np.column_stack([np.clip(V[:,0],1,W-1),np.clip(V[:,1],1,H-1)]); s.add(V,G[up],uv,.95,ref[up]); s.add(V,G[~up],uv,.5,ref[~up],top=False)
                for P_,o,sh in((B,d,.85),(A,-d,.5)):
                    if o==-d: continue
                    c=np.array([[P_[0,0],cy,Ht/2]]); w=np.vstack([P_,c]); s.add(w,[(i,(i+1)%k,k) for i in range(k)],np.column_stack([np.clip(w[:,0],1,W-1),np.clip(w[:,1],1,H-1)]),np.append(.45+.5*np.clip(P_[:,2]/Ht,0,1),.62),(o,0,0),top=False)
            x0,x1=cx-rw/2-TP,cx+rw/2+TP; hl=rl/2; Q=np.array([(x,cy+sy*hl,z) for z in(0.,Ht) for sy in(-1,1) for x in(x0,x1)]); far.add(Q,[(4,5,7),(4,7,6)],None,1.,(0,0,1.)); 
            for f,o in(((0,1,5,4),(0,1,0)),((2,3,7,6),(0,-1,0)),((0,2,6,4),(-1,0,0)),((1,3,7,5),(1,0,0))): far.add(Q[list(f)],[(0,1,2),(0,2,3)],np.full((4,2),4.),(.5,.5,.9,.9),o,top=False)
    M=big(m)>.5; q=noise(M.shape,3.,51); rgb=np.array(F.unlab(fr_))*np.ones(M.shape+(3,))*(1+(q-.5)*.16)[...,None]; nn,ao,mk=s.maps(); nn=np.where(mk[...,None],nn,np.array([0,0,1.])); t1,t2=pack(rgb,.55,nn,.55,np.where(mk,ao,.9),np.ones_like(M)); z=np.where(M&(big(top)>0),big(top),0); return result(s,t1,t2,z>0,z,far)|dict(info=f'고리 {len(R)*2}개')
def tread_strip(n):
    """궤도의 띠: 밝은 마디는 도톰한 판, 어두운 마디는 그 사이의 낮은 띠. 게임이 고리로 말고 돌린다"""
    t,i=n.rsplit('-treads',1); Ht,R=TANKS[t]; Ht=quant(Ht); rx,ry,rw,rl=R[int(i)]; a,b=rl/8,Ht/2; r=min(a,b); per=4*(a-r)+4*(b-r)+2*math.pi*r; N=max(int(round(per/4.5)),3); W,H=int(round(rw)),N*18; fr_,li,dk=tones3(t+'-treads'); V=[]
    def quad(p,nr,ao,y=0.): p=np.array(p,float); q=[(*p[k],p[k][0],p[k][1]-y,ao[k],*nr) for k in range(4)]; [V.append(q[k]) for k in(0,1,2,0,2,3)]
    x0,x1=.3,W-.3; bv=1.1; f=Ht/5.; hi,lo,be=0.,-.62*f,-.52*f; g=1/math.sqrt(2)      # 큰 전차일수록 마디도 두껍다
    for k in range(N):
        y=k*18.; ya,yb=y+.5,y+8.7
        quad([(x0+bv,ya+bv,hi),(x1-bv,ya+bv,hi),(x1-bv,yb-bv,hi),(x0+bv,yb-bv,hi)],(0,0,1),(1,1,1,1),y)                        # 마디 윗면
        quad([(x0,ya,hi-.26),(x1,ya,hi-.26),(x1-bv,ya+bv,hi),(x0+bv,ya+bv,hi)],(0,-g,g),(.85,.85,1,1),y); quad([(x0,yb,hi-.26),(x1,yb,hi-.26),(x1-bv,yb-bv,hi),(x0+bv,yb-bv,hi)],(0,g,g),(.85,.85,1,1),y)      # 앞뒤 깎인 면
        quad([(x0,ya,hi-.26),(x0,yb,hi-.26),(x0+bv,yb-bv,hi),(x0+bv,ya+bv,hi)],(-g,0,g),(.85,.85,1,1),y); quad([(x1,ya,hi-.26),(x1,yb,hi-.26),(x1-bv,yb-bv,hi),(x1-bv,ya+bv,hi)],(g,0,g),(.85,.85,1,1),y)
        quad([(x0,ya,lo),(x1,ya,lo),(x1,ya,hi-.26),(x0,ya,hi-.26)],(0,-1,0),(.35,.35,.8,.8),y); quad([(x0,yb,lo),(x1,yb,lo),(x1,yb,hi-.26),(x0,yb,hi-.26)],(0,1,0),(.35,.35,.8,.8),y)
        quad([(x0,ya,lo-.35),(x0,yb,lo-.35),(x0,yb,hi-.26),(x0,ya,hi-.26)],(-1,0,0),(.5,.5,.9,.9),y); quad([(x1,ya,lo-.35),(x1,yb,lo-.35),(x1,yb,hi-.26),(x1,ya,hi-.26)],(1,0,0),(.5,.5,.9,.9),y)      # 마디 옆면
        quad([(0,yb-.4,be),(W,yb-.4,be),(W,y+18.9,be),(0,y+18.9,be)],(0,0,1),(.55,.55,.55,.55),y); quad([(x0,yb-.4,be-.4),(x0,y+18.9,be-.4),(x0,y+18.9,be),(x0,yb-.4,be)],(-1,0,0),(.4,.4,.5,.5),y); quad([(x1,yb-.4,be-.4),(x1,y+18.9,be-.4),(x1,y+18.9,be),(x1,yb-.4,be)],(1,0,0),(.4,.4,.5,.5),y)                                    # 마디 사이의 띠
    S=UP; yy,xx=np.mgrid[0:H*S,0:W*S]; Y=((yy+.5)/S)%18; shoe=(Y>.2)&(Y<9.0); q=noise((H*S,W*S),3.,61); q2=noise((H*S,W*S),9.,62); rgb=np.where(shoe[...,None],np.array(F.unlab(li))*1.35,F.unlab(dk))*(1+((q-.5)*.18+(q2-.5)*.16)[...,None]); M=np.ones((H*S,W*S),bool); t1=np.dstack([rgb,np.where(shoe,.45,.2)]); t2=np.dstack([np.full(M.shape,.5),np.full(M.shape,.5),np.where(shoe,.42,.70),np.ones(M.shape)]); t1,t2=[(np.clip(c,0,1)*255).round().astype(np.uint8) for c in(t1,t2)]
    return dict(mesh=(np.array(V,np.float32).reshape(-1,3,9),t1,t2,M,np.full(M.shape,Ht/K+.012,np.float32),None,(0,0),1),far=None,info=f'마디 {N}개, 둘레 {per:.1f}')

# ---------------------------------------------------------------- 이어 붙이는 화면
SCREEN=(6.0,6.3,7.3)      # 화면 판, 테두리 바깥·안쪽, 테두리 마루의 높이
def panel(n):
    """화면 뒤판: 한 칸을 채우는 낮은 덩어리. 이웃 칸과 맞닿는 옆면은 이웃에 가려진다"""
    a,m,T=lab_of(n); H,W=m.shape; z=SCREEN[0]; s=Solid(W,H); c=np.array([(0,0),(W,0),(W,H),(0,H)],float); s.add(np.column_stack([c,np.full(4,z)]),[(0,1,2),(0,2,3)],None,1.,(0,0,1.)); u=T[m].mean(0)
    for i in range(4): j=(i+1)%4; o=(c[i]+c[j])/2-16; s.add([(*c[i],0.),(*c[j],0.),(*c[j],z),(*c[i],z)],[(0,1,2),(0,2,3)],None,(.4,.4,.95,.95),(o[0],-o[1],0),top=False)
    M=np.ones((H*UP,W*UP),bool); q=noise(M.shape,4.,71); t1,t2=pack(np.array(F.unlab(u))*np.ones(M.shape+(3,))*(1+(q-.5)*.08)[...,None],.45,np.dstack([np.zeros(M.shape)]*2+[np.ones(M.shape)]),.45,np.ones(M.shape),M); return result(s,t1,t2,M,np.full(M.shape,z),None)
def frame(n):
    """화면 테두리: 바깥 비탈과 안쪽 비탈이 만나는 마루. 원본에서 바깥 세 줄과 안쪽 세 줄의 명암이 서로 반대다"""
    a=get(n); H,W=a.shape[:2]
    if H<32: return None
    m=a[...,3]>127; T=lab_of(n)[2]; hole=~m; z0,z1,z2=SCREEN; s=Solid(W,H)
    # 원본의 3픽셀 칸마다 네 귀의 높이를 정해 면을 만든다
    gx=[0,3,6,W-6,W-3,W]
    def hz(x,y):          # 안쪽 빈 곳까지의 거리 0 또는 6이면 가장자리, 3이면 마루
        d=min(inner(x,y),6.); return z1+(z2-z1)*(1-abs(d-3)/3)
    ys_,xs_=np.where(hole); 
    def inner(x,y):
        if not len(xs_): return 6.
        dx=np.maximum(np.maximum(xs_-x,x-(xs_+1)),0); dy=np.maximum(np.maximum(ys_-y,y-(ys_+1)),0); return float(np.maximum(dx,dy).min())
    for i in range(5):
        for j in range(5):
            xa,xb,ya,yb=gx[i],gx[i+1],gx[j],gx[j+1]
            if xb<=xa or yb<=ya or m[ya:yb,xa:xb].mean()<.6: continue
            c=np.array([(xa,ya),(xb,ya),(xb,yb),(xa,yb)],float); zc=np.array([hz(*p) for p in c]); mid=np.append(c.mean(0),hz(*c.mean(0))); P=np.vstack([np.column_stack([c,zc]),mid]); tri=[(0,1,4),(1,2,4),(2,3,4),(3,0,4)]
            if abs((zc[0]+zc[2])/2-(zc[1]+zc[3])/2)<1e-6 and abs(mid[2]-zc.mean())<1e-6: tri=[(0,1,2),(0,2,3)]
            s.add(P,tri,None,1.,(0,0,1.),flat=True)
            for (p,q),o,ed in(((0,1),(0,1,0),ya==0),((1,2),(1,0,0),xb==W),((2,3),(0,-1,0),yb==H),((3,0),(-1,0,0),xa==0)):
                run=m[0] if o[1]>0 else m[-1] if o[1]<0 else m[:,-1] if o[0]>0 else m[:,0]
                if ed and run.mean()>.8: s.add([(*c[p],0.),(*c[q],0.),(*c[q],zc[q]),(*c[p],zc[p])],[(0,1,2),(0,2,3)],None,(.4,.4,.95,.95),o,top=False)
                elif not ed:        # 화면 쪽으로 드러나는 얕은 턱
                    k={(0,1):(slice(max(ya-1,0),ya),slice(xa,xb)),(1,2):(slice(ya,yb),slice(xb,xb+1)),(2,3):(slice(yb,yb+1),slice(xa,xb)),(3,0):(slice(ya,yb),slice(max(xa-1,0),xa))}[(p,q)]
                    if not m[k].any(): s.add([(*c[p],z0-.1),(*c[q],z0-.1),(*c[q],zc[q]),(*c[p],zc[p])],[(0,1,2),(0,2,3)],None,(.6,.6,.95,.95),o,top=False)
    if not s.F: return None
    col=np.array(F.unlab((T[m].max(0)+T[m].min(0))/2*np.array([1,0,0])+np.array([0,1,1])*T[m].mean(0)));      # 밝은 면과 어두운 면의 가운데 밝기 M=big(m)>.5; nn,ao,mk=s.maps(); nn=np.where(mk[...,None],nn,np.array([0,0,1.])); nn=np.dstack([cv2.GaussianBlur(nn[...,i],(0,0),1.2) for i in range(3)]); q=noise(M.shape,4.,72); t1,t2=pack(col*np.ones(M.shape+(3,))*(1+(q-.5)*.08)[...,None],1.,nn,.45,np.ones(M.shape),np.ones_like(M)); return result(s,t1,t2,M,np.where(M,z2-.3,0),None)

ALL={}
for n_ in('pine','snow-pine','spore-pine'): ALL[n_]=pine
for n_ in('white-tree','white-tree-dead'): ALL[n_]=tree
for n_ in('redweed1','redweed2','redweed3'): ALL[n_]=weed
for n_ in('pur-bush','pur-bush-bot'): ALL[n_]=lobe
for n_ in('spore-cluster1','spore-cluster2','spore-cluster3'): ALL[n_]=spore
for n_ in range(1,4): ALL[f'crystal-cluster{n_}']=ALL[f'vibrant-crystal-cluster{n_}']=spikes; ALL[f'crystal-blocks{n_}']=cubes; ALL[f'crystal-orbs{n_}']=orbs; ALL[f'red-diamond-wall{n_}']=diamond
for t_,(h_,r_) in TANKS.items():
    ALL[t_+'-treads']=tread_body
    for i_ in range(len(r_)): ALL[f'{t_}-treads{i_}']=tread_strip
ALL['tile-logic-display-back']=panel
for i_ in range(47): ALL[f'tile-logic-display-{i_}']=frame
ALL['yellowcoral']=coral; ALL['yellowcoral-center']=bud

if __name__=='__main__':
    os.makedirs('cachep',exist_ok=True); tot=0
    for n,f in ALL.items():
        if len(sys.argv)>1 and not re.search(sys.argv[1],n): continue
        r=f(n)
        if r is None: continue
        g=r['mesh']; pickle.dump(g,open(f'cachep/{n}.pkl','wb'),4); tot+=len(g[0])
        if r['far'] is not None: pickle.dump((r['far'],)+g[1:],open(f'cachep/{n}#far.pkl','wb'),4)
        if 'crown' in r: pickle.dump((r['crown'],)+g[1:],open(f'cachep/{n}#crown.pkl','wb'),4)
        print(n,'삼각형',len(g[0]),'멀리',0 if r['far'] is None else len(r['far']),'높이 %.1f'%(g[0][...,2].max()*K),r.get('info',''),flush=True)
    print('합',tot)
