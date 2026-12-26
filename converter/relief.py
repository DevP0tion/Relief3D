"""스프라이트 명암 -> 높이 -> 메시. 원본 픽셀에 있는 정보만 사용한다.
규칙: 같은 색 계열 안에서 (면적 중앙값) 색 = 평면, 더 밝은 띠 = 빛(오른쪽 위) 쪽으로 내려가는 경사, 더 어두운 띠 = 반대쪽 경사."""
import bpy, numpy as np, cv2, math
from scipy import ndimage as ndi, sparse as sp
from scipy.sparse.linalg import spsolve
PX=4.0            # 1유닛 = 4px
SLOPE=1.65        # 45도. 제련소: 2.0 + 1.0 + 1.24 = 4.25
MAXRISE=1.95      # 한 경사면이 오를 수 있는 최대 높이
LIGHT=np.array([1,-1])/math.sqrt(2)   # 이미지 좌표(y 아래)에서 오른쪽 위

def oklab(rgb):
    c=rgb.astype(np.float64)/255; c=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
    M=np.array([[.4122214708,.5363325363,.0514459929],[.2119034982,.6806995451,.1073969566],[.0883024619,.2817188376,.6299787005]])
    l=np.cbrt(c@M.T); N=np.array([[.2104542553,.7936177850,-.0040720468],[1.9779984951,-2.4285922050,.4505937099],[.0259040371,.7827717662,-.8086757660]])
    return l@N.T

CARBON={'646567':.0,'515151':.0,'3c3837':.0,'4c4b4d':.0}
def classify(rgb,mask):
    """픽셀별 0 평면 / +1 밝음 / -1 어두움, 그리고 외곽선 여부"""
    h,w=mask.shape; cols=(rgb[...,0].astype(int)<<16)|(rgb[...,1].astype(int)<<8)|rgb[...,2]
    u,inv,cnt=np.unique(cols[mask],return_inverse=True,return_counts=True)
    urgb=np.stack([(u>>16)&255,(u>>8)&255,u&255],1); lab=oklab(urgb)
    # 색 계열: 무채색 두 갈래(푸른 금속 / 탄소) + 색상 각도 묶음
    chroma=np.hypot(lab[:,1],lab[:,2]); hue=np.degrees(np.arctan2(lab[:,2],lab[:,1]))%360
    fam=np.zeros(len(u),int)
    for i in range(len(u)):
        hx='%06x'%u[i]
        if hx in CARBON or (chroma[i]<.008 and lab[i,0]<.55): fam[i]=1
        elif chroma[i]<.045: fam[i]=0
        else: fam[i]=2+int(((hue[i]+20)%360)//40)
    lev=np.zeros(len(u),int); ref={}
    for f in np.unique(fam):
        k=np.where(fam==f)[0]; o=k[np.argsort(lab[k,0])]; c=np.cumsum(cnt[o]); m=o[np.searchsorted(c,c[-1]/2)]; Lm=lab[m,0]; ref[f]=Lm
        lev[k]=np.where(lab[k,0]>Lm+.035,1,np.where(lab[k,0]<Lm-.035,-1,0))
    out=np.zeros((h,w),int); out[mask]=lev[inv]
    L=np.zeros((h,w)); L[mask]=lab[inv,0]; F=np.full((h,w),-1); F[mask]=fam[inv]
    return out,L,F

def clean(lab,mask,minpx=4):
    """너무 작은 조각은 주변 다수 값으로"""
    lab=lab.copy()
    for v in(-1,0,1):
        cc,n=ndi.label((lab==v)&mask)
        if n==0: continue
        sz=ndi.sum_labels(np.ones_like(cc),cc,np.arange(1,n+1))
        for i in np.where(sz<minpx)[0]:
            m=cc==i+1; ring=ndi.binary_dilation(m)&mask&~m
            if ring.any(): vals,c=np.unique(lab[ring],return_counts=True); lab[m]=vals[np.argmax(c)]
    return lab

def outline_mask(rgb,mask,L):
    """바깥을 둘러싼 어두운 1~3px 테두리"""
    edge=mask&~ndi.binary_erosion(mask,np.ones((3,3)),border_value=0)
    if edge.sum()<8: return np.zeros_like(mask)
    q=(rgb.astype(int)//6)@np.array([10000,100,1]); v,c=np.unique(q[edge],return_counts=True); m=np.argmax(c)
    if c[m]<.72*edge.sum(): return np.zeros_like(mask)
    same=(q==v[m])&mask
    if np.median(L[same])>.50: return np.zeros_like(mask)
    band=mask&~ndi.binary_erosion(mask,np.ones((3,3)),iterations=4,border_value=0)
    cc,n=ndi.label(same&band); ids=np.unique(cc[edge&same]); r=np.isin(cc,ids[ids>0])
    return r if r.sum()<.6*mask.sum() else np.zeros_like(mask)

def evidence(lab,L,F,mask,out,rotating):
    """조각마다 방향성 음영(맞은편이 반대 밝기 = 경사)인지, 대칭 음영(맞은편도 같은 밝기 = 단차)인지 판정.
    반환: slope 마스크, level 높이 오프셋"""
    opp=lab[:,::-1] if rotating else lab[::-1,::-1]
    slope=np.zeros_like(mask); lev=np.zeros(mask.shape)
    for s in(1,-1):
        cc,n=ndi.label((lab==s)&mask&~out)
        for i in range(1,n+1):
            m=cc==i; anti=(opp[m]==-s).sum(); sym=(opp[m]==s).sum(); A=m.sum()
            dt=cv2.distanceTransform(np.pad(m,1).astype(np.uint8),cv2.DIST_L2,5).max()
            wide=dt>9 and A/dt**2<14                      # 크고 뭉툭한 면은 경사가 아니라 넓은 평면
            if anti>max(sym,.35*A) and not wide: slope|=m
    refL={f:np.median(L[(F==f)&mask&(lab==0)]) if ((F==f)&mask&(lab==0)).any() else np.median(L[(F==f)&mask]) for f in np.unique(F[mask])}
    r=np.zeros(mask.shape)
    for f,v in refL.items(): r[F==f]=v
    q=(lab!=0)&~slope&mask&~out
    lev[q]=np.clip((L-r)[q]*3.2,-.75,.75)
    return slope,lev

def solve(lab,mask,out,wall,lev=None,rotating=False,floor_min=.5):
    H,W=mask.shape; vid=np.full((H+1,W+1),-1); vm=np.zeros((H+1,W+1),bool)
    for dy in(0,1):
        for dx in(0,1): vm[dy:H+dy,dx:W+dx]|=mask
    n=vm.sum(); vid[vm]=np.arange(n)
    gx=np.zeros((H,W)); gy=np.zeros((H,W)); wt=np.full((H,W),30.0)
    for s in(1,-1):
        m=(lab==s)&mask&~out
        if not m.any(): continue
        # 띠의 수직 방향: 마스크 기울기의 구조 텐서
        f=cv2.GaussianBlur(np.pad(m.astype(np.float32),6,mode='edge'),(0,0),1.0); ix=cv2.Sobel(f,cv2.CV_32F,1,0); iy=cv2.Sobel(f,cv2.CV_32F,0,1); op=ndi.binary_dilation(np.pad((lab==-s)&mask,6),np.ones((3,3)),iterations=2); ix=np.where(op,ix*.12,ix); iy=np.where(op,iy*.12,iy)
        J=[cv2.GaussianBlur(a,(0,0),2.2)[6:-6,6:-6] for a in(ix*ix,iy*iy,ix*iy)]
        th=.5*np.arctan2(2*J[2],J[0]-J[1]); nx,ny=np.cos(th),np.sin(th); l=(1.0,-.15) if rotating else LIGHT; d=nx*l[0]+ny*l[1]
        nx,ny=np.where(d<0,-nx,nx),np.where(d<0,-ny,ny); d=abs(d)
        cc,k=ndi.label(m); dt=cv2.distanceTransform(np.pad(m,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]
        T=ndi.maximum(dt,cc,np.arange(k+1)); T=np.maximum(np.atleast_1d(T)[cc],.5)
        sl=np.minimum(SLOPE,MAXRISE/(2*T/PX))/PX
        g=-s*sl; ok=m&(d>.35)
        gx[ok]=(g*nx)[ok]; gy[ok]=(g*ny)[ok]; wt[ok]=1.0; wt[m&~ok]=.02
    wt[out]=.02
    ys,xs=np.where(mask); k=len(ys); a,b,c,d_=vid[ys,xs],vid[ys,xs+1],vid[ys+1,xs],vid[ys+1,xs+1]; w=np.sqrt(wt[ys,xs]); r=np.arange(k)
    rows=np.concatenate([r]*4+[r+k]*4+[r+2*k]*4); cols=np.concatenate([a,b,c,d_]*3)
    vals=np.concatenate([-w/2,w/2,-w/2,w/2,-w/2,-w/2,w/2,w/2,w*.35,-w*.35,-w*.35,w*.35])
    neq=3*k; ext=np.zeros(0)
    if mask.mean()>.93:
        ring=[(0,x) for x in range(W)]+[(y,W) for y in range(H)]+[(H,x) for x in range(W,0,-1)]+[(y,0) for y in range(H,0,-1)]
        ids=[vid[p] for p in ring if vid[p]>=0]; m2=len(ids); q=np.arange(m2)+neq
        rows=np.concatenate([rows,q,q]); cols=np.concatenate([cols,ids,np.roll(ids,-1)]); vals=np.concatenate([vals,np.full(m2,4.0),np.full(m2,-4.0)]); neq+=m2; ext=np.zeros(m2)
    A=sp.csr_matrix((vals,(rows,cols)),shape=(neq,n)); t=np.concatenate([gx[ys,xs]*w,gy[ys,xs]*w,np.zeros(k),ext])
    x=spsolve((A.T@A+sp.eye(n)*1e-6).tocsc(),A.T@t)
    h=np.full((H+1,W+1),np.nan); h[vm]=x
    inner=mask&~out; iv=np.zeros_like(vm)
    for dy in(0,1):
        for dx in(0,1): iv[dy:H+dy,dx:W+dx]|=inner
    allin=np.ones_like(vm); pm=np.pad(inner,1)
    for dy in(0,1):
        for dx in(0,1): allin&=pm[dy:H+1+dy,dx:W+1+dx]
    sil=iv&~allin
    # 연결 조각별로 가장자리 낮은 쪽을 벽 높이에 맞춤
    cc,m=ndi.label(vm,np.ones((3,3)))
    for i in range(1,m+1):
        q=cc==i; e=h[q&sil] if (q&sil).any() else h[q]; h[q]+=wall-np.percentile(e,8)
    if rotating:       # 회전하는 머리/유닛은 좌우 대칭 형태
        f=h[:,::-1]; h=np.where(np.isnan(f),h,(h+f)/2)
    if lev is not None:
        p=np.pad(lev,1,mode='edge'); v=(p[:-1,:-1]+p[1:,:-1]+p[:-1,1:]+p[1:,1:])/4; h=h+v
    h=np.where(vm,np.maximum(h,floor_min),np.nan)
    return h,vm

def quantize(rgba):
    """안티앨리어싱으로 생긴 중간색을 그 스프라이트의 실제 팔레트 색으로 되돌린다. (양자화된 이미지, 단색 면 여부, 대표 픽셀)"""
    m=rgba[...,3]>127; q=rgba.copy(); code=(rgba[...,0].astype(int)<<16)|(rgba[...,1].astype(int)<<8)|rgba[...,2]
    if m.sum()<4: return q,False
    u,inv,c=np.unique(code[m],return_inverse=True,return_counts=True); rgb=np.stack([(u>>16)&255,(u>>8)&255,u&255],1); lab=oklab(rgb)
    pal=np.where(c>=max(5,.006*m.sum()))[0]
    pal=pal[np.argsort(-c[pal])]; keep=[]
    for i in pal:      # 거의 같은 색(안티앨리어싱 부산물)은 하나로
        if not keep or np.sqrt(((lab[keep]-lab[i])**2).sum(1)).min()>.03: keep.append(i)
    pal=np.array(keep)
    if len(pal)==0 or len(pal)>40: return q,False
    d0=np.sqrt(((lab[:,None]-lab[pal][None])**2).sum(-1)).min(1)
    if c[d0<.035].sum()<.72*m.sum(): return q,False
    d=((lab[:,None]-lab[pal][None])**2).sum(-1); near=pal[np.argmin(d,1)]; near[pal]=pal
    q[m,:3]=rgb[near][inv]; return q,True

def heights(rgba,wall):
    m=rgba[...,3]>127; rgb=rgba[...,:3]
    lab,L,F=classify(rgb,m); o=outline_mask(rgb,m,L); lab=clean(np.where(o,0,lab),m)
    rect=m.mean()>.93; fl=m[:,::-1]; rot=(not rect) and (m&fl).sum()/max((m|fl).sum(),1)>.9
    if not rect and abs(m[::-1,::-1]^m).mean()<.03 and (m[:,::-1]^m).mean()<.03 and abs(m.shape[0]-m.shape[1])<=2: rot=False  # 원형/팔각 부품은 고정 조명
    sl,lev=evidence(lab,L,F,m,o,rot)
    h,vm=solve(np.where(sl,lab,0),m,o,wall,None,rot); lev=np.where(o,-wall*.55,lev)
    return h,m,o,np.where(sl,lab,0),lev,lab

# ---------------------------------------------------------------- 메시
def simplify(poly,tol):
    """Douglas-Peucker"""
    P=np.asarray(poly,float)
    if len(P)<3: return list(range(len(P)))
    keep=np.zeros(len(P),bool); keep[0]=keep[-1]=True; st=[(0,len(P)-1)]
    while st:
        a,b=st.pop()
        if b<=a+1: continue
        d=P[b]-P[a]; l=np.hypot(*d); q=P[a+1:b]-P[a]
        e=np.abs(d[0]*q[:,1]-d[1]*q[:,0])/l if l>1e-9 else np.hypot(q[:,0],q[:,1])
        i=int(np.argmax(e))
        if e[i]>tol: k=a+1+i; keep[k]=True; st+=[(a,k),(k,b)]
    return list(np.where(keep)[0])

def arcs(lbl):
    """서로 다른 라벨 사이의 경계선을 격자점 폴리라인으로 추출. lbl 0 = 바깥"""
    H,W=lbl.shape; p=np.pad(lbl,1); nb={}
    def add(a,b): nb.setdefault(a,[]).append(b); nb.setdefault(b,[]).append(a)
    ys,xs=np.where(p[1:-1,:-1]!=p[1:-1,1:])       # 세로 경계
    for y,x in zip(ys,xs): add((x,y),(x,y+1))
    ys,xs=np.where(p[:-1,1:-1]!=p[1:,1:-1])
    for y,x in zip(ys,xs): add((x,y),(x+1,y))
    node={k for k,v in nb.items() if len(v)!=2}; used=set(); out=[]
    def walk(a,b):
        L=[a,b]; used.add((a,b)); used.add((b,a))
        while L[-1] not in node and L[-1]!=a:
            n=[q for q in nb[L[-1]] if (L[-1],q) not in used]
            if not n: break
            used.add((L[-1],n[0])); used.add((n[0],L[-1])); L.append(n[0])
        return L
    for a in node:
        for b in nb[a]:
            if (a,b) not in used: out.append(walk(a,b))
    for a in list(nb):
        for b in nb[a]:
            if (a,b) not in used: out.append(walk(a,b))
    return out

def mesh(rgba,wall,bottom=0.0,tol=.95,err=.16,maxins=60):
    from mathutils.geometry import delaunay_2d_cdt
    from mathutils import Vector
    src=rgba; rgba,crisp=quantize(rgba)
    h,m,o,sl,lev,lab=heights(rgba,wall); H,W=m.shape
    key=np.zeros((H,W),int); key[m]=1; key+=np.where(m,(sl+1)*2+(np.round(lev/.12).astype(int)+12)*10,0); key[o]=999
    rgb=rgba[...,:3].astype(int); code=(rgb[...,0]<<16)|(rgb[...,1]<<8)|rgb[...,2]
    raw=(src[...,0].astype(int)<<16)|(src[...,1].astype(int)<<8)|src[...,2]
    if crisp: _,ci=np.unique(code,return_inverse=True); key=np.where(m,key*4096+ci.reshape(H,W)+1,0)
    # 연결 조각별 라벨
    lb=np.zeros((H,W),int); c=0
    for v in np.unique(key[m]): cc,n=ndi.label(key==v); lb[cc>0]=cc[cc>0]+c; c+=n
    # 아주 작은 조각은 기하에서 제외(색은 텍스처에 남음)
    sz=np.bincount(lb.ravel(),minlength=c+1)
    for i in np.where((sz<(4 if crisp else 6))&(sz>0))[0]:
        if i==0: continue
        q=lb==i; ring=ndi.binary_dilation(q)&m&~q
        if ring.any(): v,k=np.unique(lb[ring],return_counts=True); lb[q]=v[np.argmax(k)]
    rep={}
    if crisp:
        for i in np.unique(lb[m]):
            q=lb==i; v,k=np.unique(code[q],return_counts=True)
            if k.max()>=.7*q.sum():
                j=np.argwhere(q&(raw==v[np.argmax(k)])); j=j if len(j) else np.argwhere(q); c=j[np.argmin(np.abs(j-j.mean(0)).sum(1))]; rep[i]=(c[1]+.5,c[0]+.5)
    levR={i:float(np.median(lev[lb==i])) for i in np.unique(lb[m])}
    pts={}; V=[]; E=[]; near=np.zeros((H+1,W+1),bool)
    def vid(p):
        if p not in pts: pts[p]=len(V); V.append(p)
        return pts[p]
    for a in arcs(lb):
        t=tol
        for x,y in a: near[y,x]=True
        if a[0]==a[-1]:      # 닫힌 고리: 가장 먼 점에서 나눠 단순화
            P=np.array(a[:-1],float); c0=int(np.argmax(np.hypot(*(P-P.mean(0)).T))); a=a[c0:-1]+a[:c0]+[a[c0]]; P=np.array(a[:-1],float); k=int(np.argmax(np.hypot(*(P-P[0]).T))); s=simplify(a[:k+1],t); s2=simplify(a[k:],t); idx=s+[k+j for j in s2[1:]]
        else: idx=simplify(a,t)
        q=[a[i] for i in idx]
        for u,v in zip(q,q[1:]):
            if u!=v: E.append((vid(u),vid(v)))
    near=ndi.binary_dilation(near,np.ones((3,3)),iterations=1); hf=np.where(np.isnan(h),0,h)
    def run(V,E):
        r=delaunay_2d_cdt([Vector((float(x),float(y))) for x,y in V],E,[],0,1e-4); v=np.array([(p.x,p.y) for p in r[0]]); f=np.array(r[2]) if r[2] else np.zeros((0,3),int)
        c=v[f].mean(1); ix=np.clip(c.astype(int),0,[W-1,H-1]); 
        e1=v[f[:,1]]-v[f[:,0]]; e2=v[f[:,2]]-v[f[:,0]]; ar=np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0])/2
        return v,f[(m[ix[:,1],ix[:,0]])&(ar>1e-3)]
    def hz(v):
        x=np.clip(v[:,0],0,W); y=np.clip(v[:,1],0,H); xi=np.round(x).astype(int); yi=np.round(y).astype(int); z=hf[yi,xi].copy()
        bad=np.isnan(h[yi,xi])
        for i in np.where(bad)[0]:
            y0,y1,x0,x1=max(yi[i]-2,0),yi[i]+3,max(xi[i]-2,0),xi[i]+3; w=h[y0:y1,x0:x1]; z[i]=np.nanmean(w) if (~np.isnan(w)).any() else wall
        return z
    v,f=run(V,E)
    # 휘어진 면은 오차가 큰 곳에 점 추가
    for _ in range(5):
        if len(f)==0: break
        z=hz(v); img=np.full((H+1,W+1),np.nan)
        for t in f:
            P=v[t]; x0,y0=np.floor(P.min(0)).astype(int); x1,y1=np.ceil(P.max(0)).astype(int); X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); d=(P[1,1]-P[2,1])*(P[0,0]-P[2,0])+(P[2,0]-P[1,0])*(P[0,1]-P[2,1])
            if abs(d)<1e-9: continue
            a=((P[1,1]-P[2,1])*(X-P[2,0])+(P[2,0]-P[1,0])*(Y-P[2,1]))/d; b=((P[2,1]-P[0,1])*(X-P[2,0])+(P[0,0]-P[2,0])*(Y-P[2,1]))/d; g=1-a-b; q=(a>=-1e-6)&(b>=-1e-6)&(g>=-1e-6)&(X<=W)&(Y<=H)&(X>=0)&(Y>=0)
            img[Y[q],X[q]]=(a*z[t[0]]+b*z[t[1]]+g*z[t[2]])[q]
        e=np.nan_to_num(np.abs(img-h)); e[near]=0; e=np.where(ndi.maximum_filter(e,5)==e,e,0); k=np.argsort(e.ravel())[::-1][:maxins]; k=[i for i in k if e.ravel()[i]>err]
        if not k: break
        E=[(a,b) for a,b in E]
        for i in k:
            p=(int(i%(W+1)),int(i//(W+1)))
            if p not in pts: vid(p)
        v,f=run(V,E)
    z=hz(v)
    # AO: 높이장에서 주변보다 얼마나 파묻혔는지
    lp=np.pad(lev,1,mode='edge'); lv=(lp[:-1,:-1]+lp[1:,:-1]+lp[:-1,1:]+lp[1:,1:])/4; ho=np.where(np.isnan(h),0,h+lv); occ=np.zeros_like(ho); cnt=0
    for ang in np.arange(8)*math.pi/4:
        best=np.zeros_like(ho)
        for r in(1.5,3,5,8):
            dx,dy=int(round(math.cos(ang)*r)),int(round(math.sin(ang)*r)); s=ndi.shift(ho,(dy,dx),order=0,mode='nearest'); best=np.maximum(best,(s-ho)*PX/r)
        occ+=np.arctan(best)/(math.pi/2); cnt+=1
    ao=1-.75*occ/cnt; xi=np.clip(np.round(v).astype(int),0,[W,H]); va=ao[xi[:,1],xi[:,0]]
    tri=[]; reg=[]; zz=lambda i,r:max(z[i]+levR.get(r,0),.45)
    F2=[]
    for t in f:
        P=[v[i] for i in t]
        if (P[1][0]-P[0][0])*(P[2][1]-P[0][1])-(P[1][1]-P[0][1])*(P[2][0]-P[0][0])>0: t=t[::-1]
        ce=v[t].mean(0); r=lb[min(int(ce[1]),H-1),min(int(ce[0]),W-1)]; u=rep.get(r); F2.append(t); reg.append(r)
        tri.append([(v[i][0],v[i][1],zz(i,r),va[i],*(u or (v[i][0],v[i][1]))) for i in t])
    f=F2
    # 옆면: 바깥 모서리는 바닥까지, 높이가 다른 면 사이는 단차 벽
    ec={}
    for k,t in enumerate(f):
        for i in range(3): e=tuple(sorted((t[i],t[(i+1)%3]))); ec.setdefault(e,[]).append(k)
    def wallq(a,b,k,lo,hi,ao0,ao1):
        """k = 색을 가져올 삼각형. 그 삼각형의 바깥쪽을 향한 수직면"""
        r=reg[k]; cen=v[f[k]].mean(0); A,B=v[a],v[b]; za0,zb0=lo; za1,zb1=hi; mid=(A+B)/2; nrm=np.array([-(B-A)[1],(B-A)[0]]); nrm=nrm/max(np.hypot(*nrm),1e-9)
        if nrm@(cen-mid)<0: nrm=-nrm
        u=rep.get(r); ua,ub=(np.array(u),np.array(u)) if u else (A+nrm*.9,B+nrm*.9)
        if nrm@np.array([-(B-A)[1],(B-A)[0]])<0: A,B,za0,zb0,za1,zb1,ua,ub=B,A,zb0,za0,zb1,za1,ub,ua
        a0=(A[0],A[1],za0,ao0,ua[0],ua[1]); b0=(B[0],B[1],zb0,ao0,ub[0],ub[1]); a1=(A[0],A[1],za1,ao1,ua[0],ua[1]); b1=(B[0],B[1],zb1,ao1,ub[0],ub[1]); tri.append([a0,b0,b1]); tri.append([a0,b1,a1])
    for (a,b),ks in ec.items():
        if len(ks)==1: k=ks[0]; r=reg[k]; wallq(a,b,k,(bottom,bottom),(zz(a,r),zz(b,r)),.55,.92)
        elif len(ks)==2 and abs(levR.get(reg[ks[0]],0)-levR.get(reg[ks[1]],0))>.02:
            k,j=ks if levR.get(reg[ks[0]],0)>levR.get(reg[ks[1]],0) else ks[::-1]; r,q=reg[k],reg[j]
            wallq(a,b,k,(zz(a,q),zz(b,q)),(zz(a,r),zz(b,r)),.7,.95)
    return np.array(tri,np.float32).reshape(-1,3,6),h,(sl,lev,o)
