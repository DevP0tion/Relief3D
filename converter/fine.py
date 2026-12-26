"""건물용 정밀 변환기. 원본 픽셀에 있는 정보만 쓴다.
핵심: 건물 그림은 형태가 90도 대칭이고 명암만 빛(오른쪽 위)을 따른다. 그래서 네 방향으로 돌려 본 밝기를 비교하면
각 픽셀이 평면인지, 어느 쪽으로 기운 면인지가 직접 나온다. 면을 구한 뒤 경계마다 높이를 하나씩 정해 평평한 면으로만 메시를 만든다."""
import numpy as np, cv2, math
from scipy import ndimage as ndi
from relief import quantize, oklab, simplify, arcs, PX
UP=4                 # 경계와 텍스처 해상도(원본의 4배)
WALL=2.0; MAXH=1.95; STEP=.35
SL=.949             # 경사 기울기. 실리콘 제련소 높이가 확정값 4.25가 되도록 맞춘 값
LK=np.array([[1,1],[-1,1],[-1,-1],[1,-1]])/math.sqrt(2)      # y 위 방향

def tones(rgb,m):
    code=(rgb[...,0].astype(int)<<16)|(rgb[...,1].astype(int)<<8)|rgb[...,2]
    u,inv,c=np.unique(code[m],return_inverse=True,return_counts=True); u3=np.stack([(u>>16)&255,(u>>8)&255,u&255],1); lab=oklab(u3)
    T=np.zeros(m.shape+(3,)); T[m]=lab[inv]; return T,lab,u3,c

def glass(rgba):
    """유리: 흰 반사 줄이 그려진 투명한 구멍. 반환: 유리판 영역, 반사 줄 영역, 유리 안쪽이 아닌 흰 점(광택 표시)"""
    al=rgba[...,3]; rgb=rgba[...,:3]; w=(al>127)&(rgb.min(-1)>246); hole=al<128; z=np.zeros_like(w)
    if not w.any() or w.sum()>.55*(al>127).sum(): return z,z,z
    cc,n=ndi.label(hole|w); pane=z.copy(); spot=z.copy()
    for i in np.unique(cc[w]):
        q=cc==i; f=(q&w).sum()/q.sum()
        if f<.92 and (q&hole).sum()>=6: pane|=q
        else: spot|=q&w
    return pane,pane&w,spot

def symmetry(T,m):
    """90도/180도 대칭 점수: 색조 경계가 겹치는 비율"""
    L=T[...,0]; e=np.zeros_like(m); 
    d=np.abs(np.diff(L,axis=0))>.03; e[1:]|=d; e[:-1]|=d; d=np.abs(np.diff(L,axis=1))>.03; e[:,1:]|=d; e[:,:-1]|=d
    if e.sum()==0: return 1.,1.
    dt=cv2.distanceTransform((~e).astype(np.uint8),cv2.DIST_L2,5)
    f=lambda r:(np.rot90(dt,r)[e]<=1.5).mean() if np.rot90(dt,r).shape==e.shape else 0.
    return min(f(1),f(2)),f(2)

def gradient(T,m,fold):
    """픽셀마다 (기운 방향 벡터, 네 방향 밝기)"""
    L=T[...,0]
    if fold==4: S=np.stack([np.rot90(L,k) for k in range(4)],-1); ok=np.all(np.stack([np.rot90(m,k) for k in range(4)],-1),-1)&m; g=np.einsum('hwk,kd->hwd',S,LK)
    else: S=np.stack([L,L[::-1,::-1]],-1); ok=m&m[::-1,::-1]; g=(S[...,0]-S[...,1])[...,None]*LK[0]
    g[~ok]=0; return g,S

def cleanup(lb,m,minpx):
    """작거나 1픽셀 두께인 조각을 이웃에 합친다"""
    for _ in range(3):
        out=np.zeros_like(lb); n=0
        for v in np.unique(lb[m]): cc,k=ndi.label((lb==v)&m); out[cc>0]=cc[cc>0]+n; n+=k
        sz=np.bincount(out.ravel(),minlength=n+1); dt=cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,3)*0
        bad=np.zeros(n+1,bool); bad[1:]=sz[1:]<minpx
        for i in np.where(sz<60)[0]:
            if i and not bad[i] and not ndi.binary_erosion(np.pad(out==i,1),np.ones((2,2))).any(): bad[i]=True
        b=bad[out]&m
        if not b.any(): break
        idx=ndi.distance_transform_edt(b|~m,return_distances=False,return_indices=True); lb=np.where(b,lb[idx[0],idx[1]],lb)
    return lb

MIR=None; FOLD=None; STEPONLY=False      # 회전해 쓰는 그림(파이프 등)은 명암이 빛 방향이 아니라 단차만 나타낸다
def regions(rgba):
    """라벨(평면/경사 띠), 경사 방향, 바탕색"""
    pane,_,spot=glass(rgba)
    if spot.any():      # 불투명한 면 위의 흰 광택 점은 그려진 명암이므로 둘레 색으로 메운다
        i=ndi.distance_transform_edt(ndi.binary_dilation(spot,iterations=2)|(rgba[...,3]<128),return_distances=False,return_indices=True); rgba=np.where((ndi.binary_dilation(spot,iterations=2)&(rgba[...,3]>127))[...,None],rgba[i[0],i[1]],rgba)
    m=(rgba[...,3]>127)&~pane; q,_=quantize(np.where(pane[...,None],0,rgba)); T,pal,prgb,cnt=tones(q[...,:3],m); f4,f2=symmetry(T,m); fold=FOLD or (4 if m.shape[0]==m.shape[1] and f4>.8 else 2)
    if MIR is not None:
        q2,_=quantize(MIR); m2=MIR[...,3]>127; Tm,_,_,_=tones(q2[...,:3],m2); Tm=Tm[:,::-1]; m2=m2[:,::-1]; fold=1; ok=m&m2; S=np.stack([T[...,0],np.where(ok,Tm[...,0],T[...,0])],-1); g=np.zeros(m.shape+(2,)); g[...,0]=S[...,0]-S[...,1]
    else: g,S=gradient(T,m,fold)
    mag=np.hypot(g[...,0],g[...,1]); slope=m&(mag>(.045 if MIR is not None else .075))
    if MIR is None and (STEPONLY or fold==2 and f2<.62): slope[:]=False; fold=1          # 대칭이 아닌 그림은 기울기를 알 수 없으므로 밝기 차이를 단차로만 읽는다
    # 방향은 45도 단위로 정리
    a=(np.round(np.degrees(np.arctan2(g[...,1],g[...,0]))/45).astype(int))%8
    code=(q[...,0].astype(int)<<16)|(q[...,1].astype(int)<<8)|q[...,2]; _,ci=np.unique(code,return_inverse=True); ci=ci.reshape(m.shape)
    lb=np.where(slope,1000+a,ci+1); lb[~m]=0
    lb=cleanup(lb,m,5); slope=lb>=1000
    # 바탕색: 경사면은 밝은 면과 어두운 면의 가운데 색(같은 계열 팔레트에 있으면 그 색)
    hi,lo=S.max(-1),S.min(-1); base=T.copy(); mid=(hi+lo)/2
    ks=[np.rot90(T,k) for k in range(4)] if fold==4 else [T,np.where(ok[...,None],Tm,T)] if MIR is not None else [T,T[::-1,::-1]]; ab=np.mean(ks,0)
    for y,x in zip(*np.where(slope)):
        t=np.array([mid[y,x],ab[y,x,1],ab[y,x,2]]); d=np.hypot((pal[:,0]-t[0])*.8,np.hypot(pal[:,1]-t[1],pal[:,2]-t[2])*1.6); d=np.where(cnt<max(8,.004*m.sum()),9,d); k=np.argmin(d); base[y,x]=pal[k] if d[k]<.05 else t
    return m,lb,slope,a,g,base,T,fold,(f4,f2)

def unlab(l):
    M=np.linalg.inv(np.array([[.2104542553,.7936177850,-.0040720468],[1.9779984951,-2.4285922050,.4505937099],[.0259040371,.7827717662,-.8086757660]])); N=np.linalg.inv(np.array([[.4122214708,.5363325363,.0514459929],[.2119034982,.6806995451,.1073969566],[.0883024619,.2817188376,.6299787005]]))
    c=np.clip(((l@M.T)**3)@N.T,0,1); return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)

def bands(lb,m,fold):
    """경사 픽셀을 띠로 묶는다. 방향이 90도 이내로 이어지고, 중심에서 보아 같은 쪽(바깥/안쪽)으로 기운 것끼리만 같은 띠"""
    H,W=lb.shape; ids=np.zeros((H,W),int); par=list(range(H*W+1))
    def find(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    s=lb>=1000; d=lb-1000; sq=fold==4; yy,xx=np.mgrid[0:H,0:W]; an=np.radians(d*45.); rs=(np.cos(an)*(xx+.5-W/2)-np.sin(an)*(yy+.5-H/2))>0; idx=np.arange(H*W).reshape(H,W)+1
    for dy,dx in((0,1),(1,0)):
        A=s[:H-dy,:W-dx]&s[dy:,dx:]; df=np.abs(d[:H-dy,:W-dx]-d[dy:,dx:])%8; df=np.minimum(df,8-df); A&=df<=2; A&=(not sq)|(rs[:H-dy,:W-dx]==rs[dy:,dx:])
        for i,j in zip(idx[:H-dy,:W-dx][A],idx[dy:,dx:][A]):
            r,t=find(i),find(j)
            if r!=t: par[r]=t
    R=np.zeros((H,W),int); mp={}
    for y,x in zip(*np.where(s)): R[y,x]=mp.setdefault(find(idx[y,x]),len(mp)+1)
    return R,len(mp)

def upscale(lb,m,sig=.75):
    """라벨 지도를 4배로. 흐린 지시함수의 최댓값을 쓰면 계단이 곧은 사선이 된다"""
    H,W=lb.shape; best=np.full((H*UP,W*UP),-1.,np.float32); out=np.zeros((H*UP,W*UP),int); P=4
    for rank,v in enumerate(np.unique(lb)):
        f=np.pad((lb==v).astype(np.float32),P,mode='edge'); f=cv2.resize(f,None,fx=UP,fy=UP,interpolation=cv2.INTER_NEAREST); f=cv2.GaussianBlur(f,(0,0),sig*UP)[P*UP:-P*UP,P*UP:-P*UP]
        f=f+2e-3*rank          # 정확히 반반인 텍셀이 들쭉날쭉하지 않게
        k=f>best; best[k]=f[k]; out[k]=v
    for _ in range(12):
        a,b,c,d=out[:-1,:-1],out[:-1,1:],out[1:,:-1],out[1:,1:]; k=(a==d)&(b==c)&(a!=b)
        if not k.any(): break
        ys,xs=np.where(k); pick=np.maximum(a[k],b[k]); w1=a[k]==pick            # 번호가 큰 쪽으로 메워 방향이 한쪽으로 쏠리지 않게 일정하게 처리
        out[ys[w1],xs[w1]+1]=pick[w1]; out[ys[~w1],xs[~w1]]=pick[~w1]
    return out

class Model: pass
def build(rgba,debug=False):
    m,lb,slope,a,g,base,T,fold,score=regions(rgba); H,W=m.shape
    B,nb=bands(lb,m,fold); R=np.where(B>0,B,0); n=nb; kind={i:'band' for i in range(1,nb+1)}
    for v in np.unique(lb[m&(lb<1000)]):
        cc,k=ndi.label((lb==v)&m)
        for i in range(1,k+1): n+=1; R[cc==i]=n; kind[n]='flat'
    gd=np.where(slope[...,None],np.stack([np.cos(np.radians(a*45.)),np.sin(np.radians(a*45.))],-1),0)
    gd=np.zeros((H,W,2)); s=lb>=1000; ang=np.radians((lb-1000)*45.); gd[s]=np.stack([np.cos(ang),np.sin(ang)],-1)[s]
    # 경사면 사이에 끼인 모서리 선(평면으로 읽힌 가는 선)은 경사면에 합친다
    for r in [r for r in kind if kind[r]=='flat']:
        q=R==r; th=cv2.distanceTransform(np.pad(q,1).astype(np.uint8),cv2.DIST_L2,5).max()
        if th>2.9: continue
        ring=ndi.binary_dilation(q,np.ones((3,3)))&m&~q; k=ring&s
        if k.sum()<.6*ring.sum(): continue
        ys,xs=np.where(q); cy,cx=ys.mean(),xs.mean(); ev,ax=np.linalg.eigh(np.cov(np.stack([xs,ys]))+np.eye(2)*.08)
        if ev[1]<2.5*ev[0]: continue
        ky,kx=np.where(k); al=(kx-cx)*ax[0,1]+(ky-cy)*ax[1,1]; pe=(kx-cx)*ax[0,0]+(ky-cy)*ax[1,0]; d8=lb[ky,kx]-1000; L=np.abs((xs-cx)*ax[0,1]+(ys-cy)*ax[1,1]).max(); md=[]
        for sg in(1,-1):
            t=d8[(pe*sg>0)&(np.abs(al)<L*.8)]
            if len(t)<3: break
            c=np.bincount(t,minlength=8); md.append((int(np.argmax(c)),c.max()/c.sum()))
        if len(md)==2 and min(md[0][1],md[1][1])>.7: df=abs(md[0][0]-md[1][0]); df=min(df,8-df); kind[r]='line' if df in(1,2) else 'flat'
    ln=np.isin(R,[r for r in kind if kind[r]=='line'])
    if ln.any():
        i=ndi.distance_transform_edt(ln|~m,return_distances=False,return_indices=True); lb=np.where(ln,lb[i[0],i[1]],lb); gd=np.where(ln[...,None],gd[i[0],i[1]],gd); s=lb>=1000
        B,nb=bands(lb,m,fold); R=B.copy(); n=nb; kind={i:'band' for i in range(1,nb+1)}
        for v in np.unique(lb[m&~s]):
            cc,k=ndi.label((lb==v)&m)
            for i2 in range(1,k+1): n+=1; R[cc==i2]=n; kind[n]='flat'
    o=Model(); o.m,o.lb,o.R,o.kind,o.gd,o.base,o.T,o.fold,o.score,o.src=m,lb,R,kind,gd,base,T,fold,score,rgba
    return o

def family(lab):
    c=np.hypot(lab[...,1],lab[...,2]); h=np.degrees(np.arctan2(lab[...,2],lab[...,1]))%360
    return np.where(c<.008,1,np.where(c<.045,0,2+((h+20)%360)//40)).astype(int)

def merge(o):
    """색만 다른 평면(칠, 무늬)은 같은 평면으로 합친다. 같은 계열에서 밝기만 다르면 단차로 남긴다"""
    R=o.R; flats=[r for r in o.kind if o.kind[r]=='flat']; col={r:o.base[R==r].mean(0) for r in flats}; fam={r:int(family(col[r])) for r in flats}; par={r:r for r in flats}
    def f(x):
        while par[x]!=x: x=par[x]
        return x
    touch={}
    for dy,dx in((0,1),(1,0)):
        A=R[:R.shape[0]-dy,:R.shape[1]-dx].ravel(); B=R[dy:,dx:].ravel(); k=(A!=B)&(A>0)&(B>0); pr,c=np.unique(np.stack([np.minimum(A,B)[k],np.maximum(A,B)[k]],1),axis=0,return_counts=True)
        for (i,j),n in zip(pr,c):
            if i in par and j in par:
                if fam[i]==fam[j]:
                    if abs(col[i][0]-col[j][0])<.03: par[f(i)]=f(j)
                else: touch[(i,j)]=touch.get((i,j),0)+int(n)
    # 칠은 가장 길게 맞닿은 면 하나에만 붙인다(두 높이의 면을 이어 붙이지 않도록)
    area={r:int((R==r).sum()) for r in flats}
    for r in sorted(flats,key=lambda q:area[q]):
        c=[(n,(j if i==r else i)) for (i,j),n in touch.items() if r in(i,j)]
        if fam[r]!=0 and c: par[f(r)]=f(max(c)[1])
    o.G=R.copy(); o.tone={}
    for r in flats: o.G[R==r]=f(r)
    o.flats=sorted({f(r) for r in flats}); o.gk={**{r:'band' for r in o.kind if o.kind[r]=='band'},**{r:'flat' for r in o.flats}}
    # 대표 밝기: 금속 계열 조각의 면적 가중 평균(없으면 전체)
    for r in o.flats:
        mem=[q for q in flats if f(q)==r]; met=[q for q in mem if fam[q]==0] or mem; w=[(R==q).sum() for q in met]; o.tone[r]=(float(np.average([col[q][0] for q in met],weights=w)),fam[met[int(np.argmax(w))]])

def level(o):
    """경계 조각마다 높이 하나. 띠의 낮은 쪽과 높은 쪽 사이 = 폭 x 기울기(1)"""
    H,W=o.m.shape; G=upscale(o.G,o.m); o.U=G; h,w=G.shape
    gd=np.repeat(np.repeat(o.gd,UP,0),UP,1); s=np.isin(G,[r for r in o.gk if o.gk[r]=='band']); src=(np.hypot(gd[...,0],gd[...,1])>.5)
    same=src&(np.repeat(np.repeat(o.G,UP,0),UP,1)==G); i=ndi.distance_transform_edt(~same,return_distances=False,return_indices=True); gd=np.where(s[...,None],gd[i[0],i[1]],0)
    P=np.pad(G,1); gp=np.pad(gd,((1,1),(1,1),(0,0)))
    pieces=[]     # {left,right,role_l,role_r,pts}
    for a in arcs(G):
        n=len(a)-1; closed=a[0]==a[-1]; A=np.array(a); d=np.diff(A,axis=0); L=[];Rr=[];nl=np.zeros((n,2)); 
        # 진행 방향의 왼쪽/오른쪽 픽셀 (패딩 좌표)
        px=np.where(d[:,0]>0,A[:-1,0],np.where(d[:,0]<0,A[:-1,0]-1,A[:-1,0])); py=np.where(d[:,1]>0,A[:-1,1],np.where(d[:,1]<0,A[:-1,1]-1,A[:-1,1]))
        hz=d[:,0]!=0; p1=np.stack([np.where(hz,px,A[:-1,0]-1),np.where(hz,A[:-1,1]-1,py)],1); p2=np.stack([np.where(hz,px,A[:-1,0]),np.where(hz,A[:-1,1],py)],1)   # p1: 위/왼, p2: 아래/오른
        n1=np.where(hz[:,None],[0,-1],[1,0])          # p1에서 바깥(=p2쪽) 방향, y 위
        r1=P[p1[:,1]+1,p1[:,0]+1]; r2=P[p2[:,1]+1,p2[:,0]+1]; g1=gp[p1[:,1]+1,p1[:,0]+1]; g2=gp[p2[:,1]+1,p2[:,0]+1]
        # 아크의 두 라벨을 기준으로 정렬
        x,y=r1[0],r2[0]; sw=r1!=x
        nx=np.where(sw[:,None],-n1,n1); gx=np.where(sw[:,None],g2,g1); gy=np.where(sw[:,None],g1,g2)
        k=int(3*UP)|1; ker=np.ones(k)/k
        def smooth(v): 
            if n<4: return np.full(n,v.mean())
            q=np.concatenate([v[-k:],v,v[:k]]) if closed else np.concatenate([np.full(k,v[:k].mean()),v,np.full(k,v[-k:].mean())]); q=np.convolve(q,ker,'same'); return q[k:-k]
        nsx,nsy=smooth(nx[:,0].astype(float)),smooth(nx[:,1].astype(float)); ln=np.maximum(np.hypot(nsx,nsy),.3); nsx,nsy=nsx/ln,nsy/ln
        def role(g,sg,r):
            if o.gk.get(r)!='band': return np.zeros(n,int)
            v=smooth(sg*(nsx*g[:,0]+nsy*g[:,1])); return np.where(v>.42,1,np.where(v<-.42,-1,0))      # 1 낮은 쪽, -1 높은 쪽
        ra,rb=role(gx,1,x),role(gy,-1,y)
        if o.gk.get(x)=='band' and o.gk.get(y)=='band':       # 두 띠의 경계는 전체가 능선(높은 쪽끼리)이거나 골(낮은 쪽끼리)이다
            t=smooth(nsx*gx[:,0]+nsy*gx[:,1]-nsx*gy[:,0]-nsy*gy[:,1])/2; ra=rb=np.where(t>.3,1,np.where(t<-.3,-1,0))
        c=ra*3+rb; cut=[0]+[i for i in range(1,n) if c[i]!=c[i-1]]+[n]
        segs=[(cut[i],cut[i+1]) for i in range(len(cut)-1)]
        # 짧은 조각 흡수
        ch=True
        while ch and len(segs)>1:
            ch=False; ls=[b-a_ for a_,b in segs]; i=int(np.argmin(ls))
            if ls[i]<1.5*UP:
                j=i-1 if i>0 and (i==len(segs)-1 or ls[i-1]>=ls[i+1]) else i+1; c[segs[i][0]:segs[i][1]]=c[segs[j][0]]; ch=True
                cut=[0]+[t for t in range(1,n) if c[t]!=c[t-1]]+[n]; segs=[(cut[t],cut[t+1]) for t in range(len(cut)-1)]
        if closed and len(segs)>1 and c[0]==c[-1]:       # 닫힌 고리의 시작점을 역할 경계로 옮긴다
            t=segs[0][1]; A=np.concatenate([A[t:-1],A[:t+1]]); c=np.concatenate([c[t:],c[:t]]); cut=[0]+[u for u in range(1,n) if c[u]!=c[u-1]]+[n]; segs=[(cut[u],cut[u+1]) for u in range(len(cut)-1)]
        for a_,b in segs:
            v=c[a_]; rx=int(np.round(v/3)) if v!=0 else 0; ry=v-3*rx; pieces.append(dict(x=int(x),y=int(y),rx=rx,ry=ry,pts=A[a_:b+1]))
    o.pieces=pieces
    # 미지수: 평면마다 하나, 띠의 윤곽(이어진 같은 역할의 조각)마다 하나
    grp={}
    def gf(k):
        while grp[k]!=k: k=grp[k]
        return k
    ends={}
    for i,p in enumerate(pieces):
        for r,ro in((p['x'],p['rx']),(p['y'],p['ry'])):
            if r and o.gk.get(r)=='band' and ro:
                k=(i,r); grp[k]=k
                for e in(tuple(p['pts'][0]),tuple(p['pts'][-1])):
                    q=ends.setdefault((e,r,ro),k)
                    if q!=k and gf(q)!=gf(k): grp[gf(k)]=gf(q)
    var={('f',r):None for r in o.flats}; EQ=[]; bnd={}
    def side(i,r,ro):
        if not r: return None
        if o.gk.get(r)=='flat': return ('f',r)
        return ('c',)+gf((i,r)) if ro else None
    o.side=side
    for i,p in enumerate(pieces):
        nx,ny=side(i,p['x'],p['rx']),side(i,p['y'],p['ry']); n=len(p['pts'])/UP; p['ext']=p['x']==0 or p['y']==0
        for q in(nx,ny):
            if q: var.setdefault(q,None)
        for r,ro in((p['x'],p['rx']),(p['y'],p['ry'])):
            if r and o.gk.get(r)=='band' and ro: bnd.setdefault(r,{1:[],-1:[]})[ro].append(i)
        if p['ext']:
            q=nx or ny
            if q: EQ.append((q,None,WALL,n*(.5 if q[0]=='f' else 1.)))
        elif nx and ny:
            if nx[0]=='f' and ny[0]=='f': ta,tb=o.tone[p['x']],o.tone[p['y']]; EQ.append((nx,ny,STEP*np.sign(ta[0]-tb[0]) if ta[1]==tb[1] else 0.,n*(2 if ta[1]==tb[1] else 1)))
            else: EQ.append((nx,ny,0.,n*(2. if nx[0]=='c' and ny[0]=='c' else 1.)))
    var={k:i for i,k in enumerate(var)}
    o.slope={}; o.edt={}
    for r,b in bnd.items():
        M=G==r; mid=lambda i:(pieces[i]['pts'][:-1]+pieces[i]['pts'][1:])/2.
        lo=[(mid(i),i) for i in b[1]]; hi=[(mid(i),i) for i in b[-1]]
        if not lo or not hi:
            dt=cv2.distanceTransform(np.pad(M,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1].max()/UP/PX; o.slope[r]=min(SL,MAXH/max(dt,.1)); o.edt[r]=(lo,hi,dt); continue
        from scipy.spatial import cKDTree
        def grouped(L,ro):
            g={}
            for q,i in L: g.setdefault(side(i,r,ro),[]).append(q)
            return {k:np.concatenate(v) for k,v in g.items()}
        gl,gh=grouped(lo,1),grouped(hi,-1)
        def near(A,B):       # 띠 안쪽으로 곧게 이어지는 가장 가까운 맞은편
            out=[]
            for ka,pa in A.items():
                bd=np.full(len(pa),1e9); bk=np.zeros(len(pa),int); ks=list(B)
                for n_,kb in enumerate(ks):
                    d,j=cKDTree(B[kb]).query(pa); q=B[kb][j]; ok=np.ones(len(pa),bool)
                    for t in(.2,.4,.6,.8): c=np.clip((pa*(1-t)+q*t).astype(int),0,[w-1,h-1]); ok&=(G[c[:,1],c[:,0]]==r)|(d<4)
                    k=ok&(d<bd); bd[k]=d[k]; bk[k]=n_
                for n_,kb in enumerate(ks):
                    k=(bd<1e8)&(bk==n_)
                    if k.any(): out.append((ka,kb,bd[k]))
            return out
        pr={}
        for a_,b_,d in near(gl,gh): pr.setdefault((a_,b_),[]).extend(d)
        for b_,a_,d in near(gh,gl): pr.setdefault((a_,b_),[]).extend(d)
        if not pr: o.slope[r]=SL; o.edt[r]=(lo,hi,1.); continue
        tot=sum(map(len,pr.values())); wd=max([np.median(v) for k,v in pr.items() if len(v)>.1*tot] or [np.median(sum(pr.values(),[]))])/UP/PX; sl=min(SL,MAXH/max(wd,.1)); o.slope[r]=sl; o.edt[r]=(lo,hi,wd)
        exl={side(i,r,1) for _,i in lo if pieces[i]['ext']}         # 바깥 테두리 경사는 가장 확실한 단서라 더 무겁게 둔다
        for (i,j),d in pr.items(): EQ.append((j,i,float(np.median(d))/UP/PX*sl,len(d)/UP/2*(4 if i in exl else 1)))
    if o.fold==4 and G.shape[0]==G.shape[1]:
        from scipy.spatial import cKDTree
        pu={k:k for k in var}
        def fu(k):
            while pu[k]!=k: k=pu[k]
            return k
        rot=lambda p:np.stack([w-p[:,1],p[:,0]],1)       # 90도
        for r_ in o.flats:
            q=np.rot90(G,-1)==r_; v_,c_=np.unique(G[q],return_counts=True); t_=int(v_[np.argmax(c_)])
            if t_ in o.flats and c_.max()>.6*q.sum(): pu[fu(('f',r_))]=fu(('f',t_))
        for r_,b_ in bnd.items():          # 띠 윤곽: 90도 돌린 자리에 있는 같은 역할의 윤곽과 묶는다
            q=np.rot90(G,-1)==r_; v_,c_=np.unique(G[q],return_counts=True); t_=int(v_[np.argmax(c_)])
            if t_ not in bnd: continue
            for ro in(1,-1):
                if not b_[ro] or not bnd[t_][ro]: continue
                own=np.concatenate([[i]*len(pieces[i]['pts']) for i in bnd[t_][ro]]); tr=cKDTree(np.concatenate([pieces[i]['pts'] for i in bnd[t_][ro]]))
                for i in b_[ro]:
                    P_=rot(pieces[i]['pts'].astype(float)); d_,j_=tr.query(P_); k_=d_<UP*2
                    if k_.sum()>.5*len(P_): v2,c2=np.unique(own[j_[k_]],return_counts=True); pu[fu(side(i,r_,ro))]=fu(side(int(v2[np.argmax(c2)]),t_,ro))
        rt={}; 
        for k in list(var): var[k]=rt.setdefault(fu(k),len(rt))
        N=len(rt)
    else: N=len(var)
    o.EQ,o.var,o.N,o.bnd=EQ,var,N,bnd
    A=np.zeros((len(EQ),N)); t=np.zeros(len(EQ)); w=np.zeros(len(EQ))
    for k,(a,b,v,ww) in enumerate(EQ):
        A[k,var[a]]+=1; t[k]=v; w[k]=ww
        if b is not None: A[k,var[b]]-=1
    x=np.full(N,WALL); u=w.copy()
    for it in range(90):
        Q=A*u[:,None]; x=np.linalg.solve(A.T@Q+np.eye(N)*1e-5,Q.T@t+1e-5*WALL); y=A@x; e=np.abs(y-t); u=w/np.maximum(e,.02)**(1. if it<40 else 1.5); u=np.where((t>.3)&(y<.25*t),u*8,u)       # 경사가 거꾸로 뒤집히는 해는 피한다
    o.raw=x; x=np.maximum(x,.5); od=np.argsort(x); g=np.concatenate([[0],np.cumsum(np.diff(x[od])>.035)]); x[od]=[np.round(np.median(x[od][g==k])*64)/64 for k in g]       # 계산 오차로 생긴 미세한 틈을 없앤다
    o.lv={k:float(x[i]) for k,i in var.items()}; o.err=float((np.abs(A@x-t)*w).sum()/max(w.sum(),1)); o.gdU=gd
    return o

def straighten(q):
    """원본에서 한 픽셀 어긋난 자국을 지운다. 지우고 나면 45도 배수의 긴 직선이 되는 꼭짓점만 없앤다"""
    ch=True
    while ch and len(q)>2:
        ch=False; best=None
        for i in range(1,len(q)-1):
            for j in range(i+1,min(i+4,len(q))):         # i..j-1 을 지우고 i-1 과 j 를 잇는다
                a,b=np.array(q[i-1],float),np.array(q[j],float); d=b-a; l=np.hypot(*d)
                if l<5*UP: continue
                t=math.degrees(math.atan2(d[1],d[0]))%45; t=min(t,45-t)
                if t>4.5: continue
                e=max(abs(d[0]*(p[1]-a[1])-d[1]*(p[0]-a[0]))/l for p in q[i:j])
                if e<.85*UP and (best is None or j-i>best[0] or (j-i==best[0] and t<best[1])): best=(j-i,t,i,j)
        if best: q=q[:best[2]]+q[best[3]:]; ch=True
    return q

MAT={0:(.45,1.0),1:(.62,.0)}      # 계열별 (거칠기, 금속성). 그 외 색은 칠한 면
def mesh(rgba,over=None):
    """반환: 정점(삼각형 x 3 x [x,y,z,u,v,ao,nx,ny,nz]) 좌표는 원본 픽셀, 텍스처 2장(색+AO, 노멀xy+거칠기+금속성), 모델"""
    from mathutils.geometry import delaunay_2d_cdt
    from mathutils import Vector
    if over is None: o=build(rgba); merge(o); level(o)
    else:       # 위에 겹쳐 그려지는 표식(팀 색)의 명암도 형태 단서로 쓴다. 색은 본체 것만 쓴다
        al=over[...,3:4]>127; o=build(np.where(al,over,rgba)); merge(o); level(o); b2=build(rgba); o.base=b2.base
    U=o.U; h,w=U.shape
    tol=1.3; V=[]; ids={}; E=[]; vinfo={}
    def vid(p):
        p=(int(p[0]),int(p[1]))
        if p not in ids: ids[p]=len(V); V.append(p)
        return ids[p]
    for i,p in enumerate(o.pieces):
        P=[tuple(q) for q in p['pts']]
        if P[0]==P[-1] and len(P)>3:
            Q=np.array(P[:-1],float); c0=int(np.argmax(np.hypot(*(Q-Q.mean(0)).T))); P=P[c0:-1]+P[:c0]+[P[c0]]; Q=np.array(P[:-1],float); k=int(np.argmax(np.hypot(*(Q-Q[0]).T))); a=simplify(P[:k+1],tol); b=simplify(P[k:],tol); idx=a+[k+j for j in b[1:]]
        else: idx=simplify(P,tol)
        q=[vid(j) for j in straighten([P[j] for j in idx])]
        for a,b in zip(q,q[1:]):
            if a!=b: E.append((a,b))
        for v in q:
            for r,ro in((p['x'],p['rx']),(p['y'],p['ry'])):
                if r and o.gk.get(r)=='band' and ro: vinfo.setdefault((v,r),{}).setdefault(ro,[]).append(o.lv[o.side(i,r,ro)])
    for r,(lo,hi,wd) in o.edt.items():       # 마주 보는 높은 쪽이 없는 띠(뿔): 가장 안쪽에 꼭짓점 추가
        if lo and hi or not (lo or hi): continue
        M=U==r; dt=cv2.distanceTransform(np.pad(M,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]; mx=dt.max(); pk=np.argwhere(dt>=mx-1.5); c=pk.mean(0); c=pk[np.argmin(((pk-c)**2).sum(1))]
        base=(lo or hi)[0][1]; vinfo[(vid((c[1],c[0])),r)]={1:[o.lv[o.side(base,r,1 if lo else -1)]+(1 if lo else -1)*o.slope[r]*mx/UP/PX]}
    R=delaunay_2d_cdt([Vector(map(float,p)) for p in V],E,[],0,1e-4); P=np.array([(p.x,p.y) for p in R[0]]); F=np.array(R[2]); orig=R[3]
    c=P[F].mean(1); ci=np.clip(c.astype(int),0,[w-1,h-1]); reg=U[ci[:,1],ci[:,0]]; e1=P[F[:,1]]-P[F[:,0]]; e2=P[F[:,2]]-P[F[:,0]]; ar=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; k=(reg>0)&(abs(ar)>.5); F,reg,ar=F[k],reg[k],ar[k]; F[ar>0]=F[ar>0][:,::-1]
    from scipy.spatial import cKDTree
    trees={}; at={}
    for t_,r_ in zip(F,reg):
        for v_ in t_: at.setdefault(v_,set()).add(r_)
    def hz(v,r):
        if o.gk[r]=='flat': return o.lv[('f',r)]
        inf={}
        for q in orig[v]:
            for ro,l in vinfo.get((q,r),{}).items(): inf.setdefault(ro,[]).extend(l)
        if inf: a=[np.mean(l) for l in inf.values()]; return float(np.mean(a))
        if r not in o.edt: return float(np.mean([v_ for v_ in o.lv.values()]))      # 둘레에 견줄 면이 없는 조각
        if r not in trees:
            lo,hi,_=o.edt[r]; f=lambda L,ro:(cKDTree(np.concatenate([q for q,_ in L])),np.concatenate([[o.lv[o.side(i,r,ro)]]*len(q) for q,i in L])) if L else None; trees[r]=(f(lo,1),f(hi,-1))
        a,b=trees[r]
        if a is None and b is None: return WALL
        if a is None or b is None: t=(a or b); d0,i0=t[0].query(P[v]); return float(t[1][i0]+(1 if b is None else -1)*o.slope[r]*d0/UP/PX)      # 마주 보는 쪽이 없는 뿔
        d0,i0=a[0].query(P[v]); d1,i1=b[0].query(P[v]); return float((a[1][i0]*d1+b[1][i1]*d0)/max(d0+d1,1e-6))
    Z={}
    def z(v,r):
        if (v,r) not in Z:
            Z[(v,r)]=max(hz(v,r),.3)
            if o.gk[r]=='band':        # 이웃한 경사면끼리 만나는 모서리는 높이를 맞춘다
                nb=[q for q in at.get(v,()) if q!=r]; zs=[Z[(v,r)]]+[max(hz(v,q),.3) for q in nb if o.gk[q]=='band']; fl=[o.lv[('f',q)] for q in nb if o.gk[q]=='flat']; z0=Z[(v,r)]; c=[t for t in fl if abs(t-z0)<.25]
                Z[(v,r)]=c[0] if c else float(np.mean([t for t in zs if abs(t-z0)<.6]))
        return Z[(v,r)]
    # 텍스처: 삼각형을 그대로 칠해 높이와 면 방향을 구한다
    SS=4; tS=np.full((h*SS,w*SS),-1,np.int32)
    for i,t in enumerate(F): cv2.fillConvexPoly(tS,np.round((P[t]*SS-.5)*16).astype(np.int32),i,shift=4)
    US=np.repeat(np.repeat(U>0,SS,0),SS,1); ii=ndi.distance_transform_edt(tS<0,return_distances=False,return_indices=True); tS=np.where(US,tS[ii[0],ii[1]],-1); tm=tS[SS//2::SS,SS//2::SS]
    zv=np.array([[z(v,r) for v in t] for t,r in zip(F,reg)]); pk=zv.max(1); od=np.argsort(pk); cu_=np.cumsum(np.abs(ar)[od]); zv=np.minimum(zv,pk[od][min(np.searchsorted(cu_,.985*cu_[-1]),len(od)-1)]+.35)     # 아주 좁은 뿔이 홀로 솟지 않게 한다
    K=P[F]/UP/PX; K=np.stack([K[...,0],-K[...,1],zv],-1); fn=np.cross(K[:,1]-K[:,0],K[:,2]-K[:,0]); fn/=np.linalg.norm(fn,axis=1,keepdims=True); fn[fn[:,2]<0]*=-1
    # 거의 같은 평면인 이웃 삼각형은 한 면으로 본다(미세한 꺾임 선 제거)
    fc=fn.copy(); lab_=list(range(len(F))); ed_={}
    def ff(i):
        while lab_[i]!=i: lab_[i]=lab_[lab_[i]]; i=lab_[i]
        return i
    for i,t in enumerate(F):
        for k in range(3): ed_.setdefault((min(t[k],t[(k+1)%3]),max(t[k],t[(k+1)%3])),[]).append(i)
    for ks in ed_.values():
        if len(ks)==2 and reg[ks[0]]==reg[ks[1]] and fn[ks[0]]@fn[ks[1]]>math.cos(math.radians(9)): lab_[ff(ks[0])]=ff(ks[1])
    ar3=np.abs(ar)/2; root=np.array([ff(i) for i in range(len(F))]); 
    for q in np.unique(root): k=root==q; m_=(fn[k]*ar3[k][:,None]).sum(0); fc[k]=m_/np.linalg.norm(m_)
    yy,xx=np.mgrid[0:h,0:w]; X=(xx+.5)/UP/PX; Y=-(yy+.5)/UP/PX; T=np.maximum(tm,0); n=fn[T]; p0=K[T,0]; zt=p0[...,2]-((X-p0[...,0])*n[...,0]+(Y-p0[...,1])*n[...,1])/np.maximum(n[...,2],.05); zt=np.clip(zt,zv.min(1)[T],zv.max(1)[T]); zt[tm<0]=0; n=cv2.resize(fc[np.maximum(tS,0)].astype(np.float32),(w,h),interpolation=cv2.INTER_AREA).astype(float); n/=np.linalg.norm(n,axis=-1,keepdims=True); n=np.where((tm<0)[...,None],[0,0,1.],n)
    N=bevel(n,zt,tm>=0); AO=occl(zt,tm>=0)
    # 색: 원본 해상도의 바탕색을 같은 방식으로 곧게 확대
    code=np.unique((np.clip(o.base,-1,1)*200).round().astype(int).reshape(-1,3),axis=0,return_inverse=True); cl=np.where(o.m,code[1].reshape(o.m.shape)+1,0); sz=np.bincount(cl.ravel()); bad=(sz[cl]<6)&o.m
    cl=smoothlab(cleanup(cl,o.m,6),o.m)
    if False: j=ndi.distance_transform_edt(bad|~o.m,return_distances=False,return_indices=True); cl=np.where(bad,cl[j[0],j[1]],cl)
    cu=upscale(cl,o.m,.8); cols=np.zeros((cl.max()+1,3)); fm=np.zeros(cl.max()+1,int)
    for i in np.unique(cl[o.m]): l=o.base[cl==i].mean(0); cols[i]=unlab(l); fm[i]=family(l)
    rgb=cv2.GaussianBlur(fill(cols[cu],cu>0).astype(np.float32),(0,0),.8); mt=np.array([MAT.get(int(f),(.45,.12)) for f in fm]); mt=cv2.GaussianBlur(fill(mt[cu],cu>0).astype(np.float32),(0,0),.8)
    far=cv2.distanceTransform((U<=0).astype(np.uint8),cv2.DIST_L2,5)>5 if (U<=0).any() else np.zeros((h,w),bool); AO=np.where(far,0,AO); t1=np.dstack([rgb,mt[...,1]]); t2=np.dstack([N[...,0]*.5+.5,N[...,1]*.5+.5,mt[...,0],AO]); t1,t2=[(np.clip(q,0,1)*255).round().astype(np.uint8) for q in(t1,t2)]
    # 메시
    out=[]; ec={}
    for i,(t,r) in enumerate(zip(F,reg)):
        for k in range(3): a,b=t[k],t[(k+1)%3]; ec.setdefault((min(a,b),max(a,b)),[]).append(i)
        for v in t: out.append((P[v][0]/UP,P[v][1]/UP,z(v,r),P[v][0]/UP,P[v][1]/UP,1.,*fn[i]))
    def wall(a,b,i,l0,h0):
        r=reg[i]; cen=P[F[i]].mean(0); A,B=P[a],P[b]; d=B-A; nn=np.array([-d[1],d[0]])/max(np.hypot(*d),1e-6); 
        if nn@(cen-(A+B)/2)<0: nn=-nn
        uA,uB=(A+nn*2.2+(B-A)*.02)/UP,(B+nn*2.2-(B-A)*.02)/UP; wn=(-nn[0],nn[1],0.); A,B=A/UP,B/UP; za,zb,ya,yb=l0[0],l0[1],h0[0],h0[1]
        q=[(A,za,uA,.42),(B,zb,uB,.42),(B,yb,uB,.95),(A,ya,uA,.95)]
        e1=np.array([(B-A)[0],-(B-A)[1],0]); up=np.array([0,0,1.])
        if np.cross(e1,up)@np.array(wn)<0: q=[q[1],q[0],q[3],q[2]]
        for k in(0,1,2,0,2,3): p,zz,u,ao=q[k]; out.append((p[0],p[1],zz,u[0],u[1],ao,*wn))
    for (a,b),ks in ec.items():
        if len(ks)==1: i=ks[0]; wall(a,b,i,(0,0),(z(a,reg[i]),z(b,reg[i])))
        elif len(ks)==2 and reg[ks[0]]!=reg[ks[1]]:
            i,j=ks; za,zb,ya,yb=z(a,reg[i]),z(b,reg[i]),z(a,reg[j]),z(b,reg[j])
            if za+zb<ya+yb: i,j,za,zb,ya,yb=j,i,ya,yb,za,zb
            if max(za-ya,zb-yb)>.02: wall(a,b,i,(min(ya,za),min(yb,zb)),(za,zb))
    return np.array(out,np.float32).reshape(-1,3,9),t1,t2,o,zt

def smoothlab(l,m):
    """경계에 한 픽셀씩 튀어나온 톱니를 이웃 다수에 맞춘다"""
    for _ in range(2):
        P=np.pad(l,1,mode='edge'); nb=np.stack([P[1+dy:P.shape[0]-1+dy,1+dx:P.shape[1]-1+dx] for dy in(-1,0,1) for dx in(-1,0,1) if dy or dx],-1); s=np.sort(nb,-1); best=l.copy(); bc=np.zeros(l.shape,int)
        for i in range(8): c=(nb==nb[...,i:i+1]).sum(-1); k=c>bc; best=np.where(k,nb[...,i],best); bc=np.maximum(bc,c)
        l=np.where(m&(bc>=5)&(best>0),best,l)
    return l

def fill(a,m):
    i=ndi.distance_transform_edt(~m,return_distances=False,return_indices=True); return a[i[0],i[1]]

def shift(a,dy,dx,cv):
    h,w=a.shape[:2]; b=np.full_like(a,cv)
    if abs(dy)>=h or abs(dx)>=w: return b      # 폭이 아주 좁은 그림
    y0,y1=max(dy,0),min(h+dy,h); x0,x1=max(dx,0),min(w+dx,w); b[y0:y1,x0:x1]=a[y0-dy:y1-dy,x0-dx:x1-dx]; return b

JOIN=False
def soft(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)

def bevel(n,z,m,r=3):
    """모서리 다듬기: 면이 꺾이는 곳과 단차 윗모서리의 빛 방향을 살짝 둥글린다(형태는 그대로)"""
    global JOIN
    if JOIN:                                 # 이웃 칸과 이어지는 관: 칸 경계는 모서리가 아니다
        JOIN=False; k=8; q=bevel(np.pad(n,((k,k),(k,k),(0,0)),mode='edge'),np.pad(z,k,mode='edge'),np.pad(m,k,mode='edge'),r)[k:-k,k:-k]; JOIN=True; return q
    acc=n.copy()*1.2
    for dy in range(-r,r+1):
        for dx in range(-r,r+1):
            d=math.hypot(dx,dy)
            if d==0 or d>r+.2: continue
            w=math.exp(-(d/(r*.62))**2); q=shift(z,dy,dx,0.); nn=np.dstack([shift(n[...,k],dy,dx,1. if k==2 else 0.) for k in range(3)]); p=z+(n[...,0]*dx-n[...,1]*dy)/np.maximum(n[...,2],.2)/(UP*PX)-q   # 제 면을 그대로 이었을 때와의 차이
            near=1-soft(.2,.4,np.abs(p)); acc+=(nn*near[...,None]+n*(1-near[...,None]))*w
            acc+=soft(.06,.2,p)[...,None]*np.array([-dx/d,dy/d,0.])*w*1.5
    acc/=np.linalg.norm(acc,axis=-1,keepdims=True)
    # 면 전체를 아주 살짝 볼록하게: 평평한 면에도 반사가 미끄러지듯 달라져 금속처럼 보인다
    wd=cv2.GaussianBlur(m.astype(np.float32),(0,0),9)[...,None]; big=cv2.GaussianBlur((acc*m[...,None]).astype(np.float32),(0,0),9)/np.maximum(wd,1e-3); acc=acc*.72+big*.28; acc/=np.linalg.norm(acc,axis=-1,keepdims=True); acc[~m]=(0,0,1); i=ndi.distance_transform_edt(~m,return_distances=False,return_indices=True); return acc[i[0],i[1]]

def occl(z,m):
    a=np.zeros_like(z); D=16
    for k in range(D):
        t=2*math.pi*(k+.5)/D; best=np.zeros_like(z)
        for r in(1.5,3,5,8,12,18,26,36):
            q=shift(z,int(round(math.sin(t)*r)),int(round(math.cos(t)*r)),0.); best=np.maximum(best,(q-z)*UP*PX/r)
        a+=1-best/np.sqrt(1+best**2)
    a=cv2.GaussianBlur((a/D).astype(np.float32),(0,0),1.0); return fill(np.clip(a,.12,1)**1.15,m)

def bulge(pane):
    """틀에 끼운 유리가 아주 살짝 볼록할 때의 기울기(-1..1). 평평한 판에도 빛이 맺히게 한다"""
    import scipy.sparse as sp, scipy.sparse.linalg as sl
    H,W=pane.shape; idx=-np.ones((H,W),int); ys,xs=np.where(pane); n=len(ys); idx[ys,xs]=np.arange(n); I=[np.arange(n)]; J=[np.arange(n)]; V=[np.full(n,4.)]
    for dy,dx in((0,1),(0,-1),(1,0),(-1,0)):
        y,x=ys+dy,xs+dx; ok=(y>=0)&(x>=0)&(y<H)&(x<W); k=np.where(ok,idx[np.clip(y,0,H-1),np.clip(x,0,W-1)],-1); q=k>=0; I.append(np.arange(n)[q]); J.append(k[q]); V.append(np.full(q.sum(),-1.))
    h=np.zeros((H,W)); h[ys,xs]=sl.spsolve(sp.csc_matrix((np.concatenate(V),(np.concatenate(I),np.concatenate(J))),shape=(n,n)),np.ones(n)); h=cv2.GaussianBlur(cv2.resize(h.astype(np.float32),None,fx=UP,fy=UP,interpolation=cv2.INTER_CUBIC),(0,0),UP*.9)
    gy,gx=np.gradient(h); m=np.repeat(np.repeat(pane,UP,0),UP,1); s=max(np.percentile(np.hypot(gx,gy)[m],97),1e-6); return np.clip(gx/s,-1,1),np.clip(gy/s,-1,1)

def pane_mesh(rgba,o,zt,domed,st=4,at=None):
    """유리판 메시. 반환 (삼각형, 텍스처(반사 줄, 가장자리 마스크), 가장자리 높이) 또는 None"""
    pane,streak,_=glass(rgba)
    if pane.sum()<12: return None
    H,W=pane.shape; sm=lambda q:cv2.GaussianBlur(cv2.resize(q.astype(np.float32),None,fx=UP,fy=UP,interpolation=cv2.INTER_NEAREST),(0,0),UP*.8,borderType=cv2.BORDER_REPLICATE)
    PU=np.repeat(np.repeat(pane,UP,0),UP,1); rim=ndi.binary_dilation(PU,iterations=UP*2)&(o.U>0); edge=at if at is not None else float(np.percentile(zt[rim],35)) if rim.any() else 2.      # at: 유리를 놓을 높이를 정해 준 것
    fr=(o.U>0); dt=cv2.distanceTransform((~fr).astype(np.uint8),cv2.DIST_L2,5)/UP/PX if fr.any() else np.full(PU.shape,1.); top=max(dt[PU].max(),.1)
    rimpx=np.concatenate([dt[0][PU[0]],dt[-1][PU[-1]],dt[:,0][PU[:,0]],dt[:,-1][PU[:,-1]]])
    if domed and len(rimpx): top=max(rimpx.max(),.1)      # 이웃 칸과 단면이 같아야 이음매가 없다
    dt=cv2.GaussianBlur(dt.astype(np.float32),(0,0),2.2,borderType=cv2.BORDER_REPLICATE); dt=np.maximum(dt-.05,0)
    def z(x,y):
        X,Y=np.clip(x*UP-.5,0,W*UP-1.001),np.clip(y*UP-.5,0,H*UP-1.001); xi,yi=X.astype(int),Y.astype(int); fx,fy=X-xi,Y-yi; dq=(dt[yi,xi]*(1-fx)+dt[yi,xi+1]*fx)*(1-fy)+(dt[yi+1,xi]*(1-fx)+dt[yi+1,xi+1]*fx)*fy
        if not domed: return np.full(x.shape,edge-.18)
        t=np.clip(dq/top,0,1); return edge-.12+min(top*.62,1.3)*np.sqrt(np.clip(1-(1-t)**2,0,1))
    out=[]
    ys,xs=np.where(pane); x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
    gx=np.unique(np.append(np.arange(x0,x1,st),x1)).astype(float); gy=np.unique(np.append(np.arange(y0,y1,st),y1)).astype(float); X,Y=np.meshgrid(gx,gy); Z=z(X,Y)
    e=.8; nx=-(z(X+e,Y)-z(X-e,Y))/(2*e/PX); ny=(z(X,Y+e)-z(X,Y-e))/(2*e/PX); nz=np.ones_like(nx); l=np.sqrt(nx*nx+ny*ny+1); N=np.stack([nx/l,ny/l,nz/l],-1)
    big=ndi.binary_dilation(pane,iterations=3)
    for j in range(len(gy)-1):
        for i in range(len(gx)-1):
            if not big[int(gy[j]):int(gy[j+1]),int(gx[i]):int(gx[i+1])].any(): continue
            v=[(X[b,a],Y[b,a],Z[b,a],X[b,a],Y[b,a],1.,*N[b,a]) for a,b in((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
            for k in(0,2,1,0,3,2): out.append(v[k])
    a=ndi.binary_dilation(PU,iterations=UP+2)&~fr; a=cv2.GaussianBlur(a.astype(np.float32),(0,0),.9,borderType=cv2.BORDER_REPLICATE); pd=24; inside=cv2.copyMakeBorder((a>.5).astype(np.uint8),pd,pd,pd,pd,cv2.BORDER_REPLICATE); rimd=cv2.GaussianBlur(np.clip(cv2.distanceTransform(inside,cv2.DIST_L2,5)/(UP*2.2),0,1).astype(np.float32),(0,0),UP*.45)[pd:-pd,pd:-pd]
    bx,by=(np.zeros(PU.shape),)*2 if domed else bulge(pane)
    t=np.dstack([bx*.5+.5,rimd,by*.5+.5,np.clip(a,0,1)])   # 빨강·파랑: 볼록한 정도의 기울기, 초록: 틀에서 떨어진 정도. 원본에 그려진 흰 줄은 쓰지 않는다
    return np.array(out,np.float32).reshape(-1,3,9),(np.clip(t,0,1)*255).round().astype(np.uint8),edge
