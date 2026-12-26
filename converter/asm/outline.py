"""윤곽 정리: 픽셀 그림의 구역 하나를 곧은 변과 둥근 모서리로 된 다각형으로 바꾼다. 좌표는 픽셀(왼쪽 위 원점)"""
import numpy as np, math, ctypes, os, cv2
def _lib():
    """poly.c를 처음 쓸 때 한 번 컴파일한다"""
    d=os.path.dirname(os.path.abspath(__file__)); p=os.path.join(d,'poly.dll' if os.name=='nt' else 'poly.so')
    if not os.path.exists(p):
        import shutil,subprocess; cc=next((c for c in('gcc','clang','cc') if shutil.which(c)),None)
        if cc is None: raise OSError('C 컴파일러(gcc 또는 clang)가 없습니다. asm/poly.c를 컴파일해 '+p+'로 저장하세요')
        subprocess.run([cc,'-O3','-shared','-o',p,os.path.join(d,'poly.c')]+([] if os.name=='nt' else ['-fPIC','-lm']),check=True)
    return ctypes.CDLL(p)
_L=_lib()
_L.split.argtypes=[ctypes.c_int,ctypes.c_void_p,ctypes.c_double,ctypes.c_double,ctypes.c_double,ctypes.c_void_p,ctypes.c_void_p]; _L.split.restype=ctypes.c_int

def trace(m):
    """마스크의 경계 고리들. 안쪽이 진행 방향의 오른쪽(화면에서 시계 방향)이 바깥 고리, 반대가 구멍"""
    H,W=m.shape; P=np.pad(m,1); out={}      # 시작점 -> [(끝점, 픽셀)]
    ys,xs=np.where(m)
    for y,x in zip(ys,xs):
        if not P[y,x+1]: out.setdefault((x,y),[]).append(((x+1,y),(x,y)))
        if not P[y+1,x+2]: out.setdefault((x+1,y),[]).append(((x+1,y+1),(x,y)))
        if not P[y+2,x+1]: out.setdefault((x+1,y+1),[]).append(((x,y+1),(x,y)))
        if not P[y+1,x]: out.setdefault((x,y+1),[]).append(((x,y),(x,y)))
    loops=[]
    while out:
        s=next(iter(out)); e,q=out[s].pop(); 
        if not out[s]: del out[s]
        L=[s]; c=e
        while c!=s:
            L.append(c); o=out[c]; k=next((i for i,(_,p) in enumerate(o) if p==q),0) if len(o)>1 else 0; e,q=o.pop(k)
            if not o: del out[c]
            c=e
        loops.append(np.array(L,float))
    return loops
def area(p): x,y=p[:,0],p[:,1]; return .5*float(np.sum(x*np.roll(y,-1)-np.roll(x,-1)*y))
def fit(L,tol=.45,w45=.6,we=2.2):
    """고리를 선분들로 나누고 (방향, 지나는 점, 길이)의 목록으로 바꾼다"""
    n=len(L); d=np.roll(L,-1,0)-L; ch=np.any(d!=np.roll(d,1,0),1); c=np.where(ch)[0]; run=np.diff(np.append(c,c[0]+n)); o=np.argsort(-run,kind='stable')[:5 if n<500 else 2]; st=[]
    for i in o:       # 시작점에 따라 나뉘는 자리가 달라질 수 있어 긴 변의 양 끝을 모두 시작점으로 해 보고 가장 잘 맞는 것을 쓴다
        for v in(int(c[i]),int(c[(i+1)%len(c)])):
            if v not in st: st.append(v)
    best=None
    for v in st:
        Q=np.ascontiguousarray(np.roll(L,-v,0)); cut=np.zeros(n+2,np.int32); tot=ctypes.c_double(); k=_L.split(n,Q.ctypes.data,tol,w45,we,cut.ctypes.data,ctypes.byref(tot))
        if best is None or tot.value<best[0]-1e-6: best=(tot.value,Q,list(cut[:k])+[n])
    _,L,cut=best
    M=(L+np.roll(L,-1,0))/2; S=[]
    for a,b in zip(cut,cut[1:]):
        m=M[a:b]; e=L[b%n]-L[a]; ln=math.hypot(*e); t=math.degrees(math.atan2(e[1],e[0])) if b-a<2 else None
        if t is None: c0=m-m.mean(0); u,_,vt=np.linalg.svd(c0,full_matrices=False); v=vt[0]; v=v if v@e>0 else -v; t=math.degrees(math.atan2(v[1],v[0]))
        r=t-45*round(t/45); lim=min(11.,math.degrees(math.atan2(.8,b-a))); sn=abs(r)<=lim; th=math.radians(45*round(t/45) if sn else t); D=np.array([math.cos(th),math.sin(th)]); N=np.array([-D[1],D[0]]); off=np.median(m@N) if sn else (m@N).mean()
        S.append([D,N*off,b-a,sn,L[a],L[b%n]])
    return S
def meet(a,b):
    d1,p1,d2,p2=a[0],a[1],b[0],b[1]; k=d1[0]*d2[1]-d1[1]*d2[0]
    if abs(k)<.12: return None
    t=((p2-p1)[0]*d2[1]-(p2-p1)[1]*d2[0])/k; return p1+d1*t
def corners(S):
    n=len(S); V=[]
    for i in range(n):
        a,b=S[i],S[(i+1)%n]; j=a[5]; p=meet(a,b); pa=a[1]+a[0]*((j-a[1])@a[0]); pb=b[1]+b[0]*((j-b[1])@b[0])
        if p is None:
            if np.hypot(*(pa-pb))<.35: V.append((pa+pb)/2)
            else: V+= [pa,pb]
        elif np.hypot(*(p-j))>2.2: V+=[pa,pb]
        else: V.append(p)
    return np.array(V)
def tidy(V,eps=.06):
    """겹친 점과 일직선 위의 점을 없앤다"""
    V=[np.asarray(v,float) for v in V]; ch=True
    while ch and len(V)>3:
        ch=False
        for i in range(len(V)):
            a,b,c=V[i-1],V[i],V[(i+1)%len(V)]
            if np.hypot(*(b-a))<.04: V.pop(i); ch=True; break
            d=c-a; l=np.hypot(*d)
            if l>1e-6 and abs(d[0]*(b-a)[1]-d[1]*(b-a)[0])/l<eps and (b-a)@(c-b)>0: V.pop(i); ch=True; break
    return np.array(V)
def rounded(V,cut=2.2,seg=4):
    """짧은 45도 모따기는 픽셀로 그린 둥근 모서리다: 두 이웃 변에 접하는 호로 바꾼다"""
    n=len(V); out=[]; skip=set(); E=np.roll(V,-1,0)-V; l=np.hypot(E[:,0],E[:,1]); D=E/np.maximum(l,1e-9)[:,None]; use={}
    ang=lambda a,b:math.degrees(math.atan2(a[0]*b[1]-a[1]*b[0],a@b))
    for i in range(n):
        p,q=(i-1)%n,(i+1)%n; t1,t2=ang(D[p],D[i]),ang(D[i],D[q])
        if (l[i]<=cut*1.4143+.05 or l[i]<=4.9 and max(l[p],l[q])<=min(10.5,2.6*l[i])) and abs(abs(D[i][0])-abs(D[i][1]))<.3 and t1*t2>0 and 60<=abs(t1+t2)<=120 and abs(t1-t2)<25: use[i]=(p,q)
    for i in list(use):       # 잇달아 붙은 짧은 변은 가장 짧은 것부터
        p,q=use[i]
        if p in use and l[p]<l[i]-.01 or q in use and l[q]<l[i]-.01: use.pop(i)
    keep=[True]*n; arcs={}
    for i,(p,q) in use.items():
        a,b=V[i],V[(i+1)%n]; k=D[p][0]*D[q][1]-D[p][1]*D[q][0]
        if abs(k)<.2: continue
        t=((b-a)[0]*D[q][1]-(b-a)[1]*D[q][0])/k; c=a+D[p]*t; m=(a+b)/2; h=math.acos(np.clip(-D[p]@D[q],-1,1))/2; dm=np.hypot(*(m-c)); R=dm/(1/math.sin(h)-1); tl=R/math.tan(h); room=[l[p]-(l[p]*0 if (p not in use) else 0)+t,l[q]+np.hypot(*(b-c))]
        # 이웃 변의 절반까지만 쓴다(반대쪽 모서리도 둥글 수 있다)
        lim=min((l[p]+t)-(tl if (p-1)%n in use else 0)*0, l[q]+np.hypot(*(b-c))); half=lambda e,ext,other:(l[e]+ext+(other if other else 0))/(2 if other else 1)
        ep=np.hypot(*(a-c)); eq=np.hypot(*(b-c)); op=ep if (p-1)%n in use else 0; oq=eq if (q+1)%n in use else 0; tl2=min(tl,half(p,ep,op),half(q,eq,oq)); R*=tl2/tl; tl=tl2
        s=c-D[p]*tl; ctr=c+(-D[p]+D[q])/np.hypot(*(-D[p]+D[q]))*R/math.sin(h); e=c+D[q]*tl; a0=math.atan2(*(s-ctr)[::-1]); a1=math.atan2(*(e-ctr)[::-1]); da=(a1-a0+math.pi)%(2*math.pi)-math.pi; k_=max(2,int(math.ceil(abs(da)/math.radians(90/seg)))); arcs[i]=[ctr+R*np.array([math.cos(a0+da*u/k_),math.sin(a0+da*u/k_)]) for u in range(k_+1)]
    for i in range(n):
        if i in arcs: out+=arcs[i]
        elif (i-1)%n in arcs: continue
        else: out.append(V[i])
    return np.array(out)
def circle(L,V,maxr=9.):
    """거의 원이면 원으로"""
    c=V.mean(0) if len(V)<3 else None; A=abs(area(L)); x,y=L[:,0],L[:,1]; c=np.array([(x.min()+x.max())/2,(y.min()+y.max())/2]); w,h=np.ptp(x),np.ptp(y); r=math.sqrt(A/math.pi)
    if abs(w-h)>1.01 or r>maxr or r<1.2: return None
    M=(L+np.roll(L,-1,0))/2; d=np.hypot(*(M-c).T)
    if d.max()-r>.62 or r-d.min()>.62 or abs(w/2-r)>.45: return None
    # 큰 팔각형을 원으로 잘못 읽지 않도록: 반지름이 큰데 45도 변이 길게 곧으면 팔각형이다
    S=[e for e in fit(L) if e[3]]; 
    if r>4.6 and len(S)==8 and max(abs(e[2]) for e in S)>=.62*r and d.max()-d.min()>.35: return None
    k=max(12,min(32,int(8*round(r*2.6/8+1)))); return np.stack([c[0]+r*np.cos(np.arange(k)*2*np.pi/k+np.pi/k),c[1]+r*np.sin(np.arange(k)*2*np.pi/k+np.pi/k)],1)*1. if area(L)>0 else np.stack([c[0]+r*np.cos(-np.arange(k)*2*np.pi/k-np.pi/k),c[1]+r*np.sin(-np.arange(k)*2*np.pi/k-np.pi/k)],1)
def polys(m,round_=2.2,tol=.45,minarea=2.,circ=True):
    out=[]
    for L in trace(m):
        if abs(area(L))<minarea: continue
        if circ:
            c=circle(L,L)
            if c is not None: out.append(c); continue
        V=tidy(corners(fit(L,tol)))
        if len(V)>=3 and tol<.7:      # 계단을 흐린 픽셀 하나 때문에 생긴 혹을 없앤다. 뭉툭한 끝을 뾰족하게 만들 때는 쓰지 않는다
            V2=tidy(corners(fit(L,.75)))
            if 3<=len(V2)<len(V) and all(cv2.pointPolygonTest(V.astype(np.float32),(float(p[0]),float(p[1])),True)>=-.6 for p in V2): V=V2
        if len(V)<3: continue
        if round_: m_=min(np.ptp(V[:,0]),np.ptp(V[:,1])); V=tidy(rounded(V,min(round_,.15*m_)),.01)      # 작은 조각의 모따기는 둥글리지 않고 각을 살린다
        if len(V)>=3 and abs(area(V))>.3: out.append(V)
    return out
