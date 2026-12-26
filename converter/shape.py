"""형태 재해석 변환기.
원본 그림의 구역(평면, 비탈 띠, 칠한 부분, 구멍)은 그대로 두고, 위에서 내려다본 그림이라 눌려 보이는 높이만 되살린다.
 - 비탈 띠: 45도 깎은 면이 아니라 위에서 본 '벽'으로 읽는다. 가파른 벽 + 윗모서리 깎임
 - 색이 다른 부분: 몸체 위에 덧댄 다른 재질의 부품으로 읽는다. 두께만큼 튀어나오고 몸체의 층을 따라 내려온다
 - 어두운 구역: 안으로 파인 곳으로 읽는다
높이의 단위: 게임에서 보이는 높이 / 3 (게임이 3배로 그린다)"""
import numpy as np, cv2, math, json, os, fine as F
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from relief import simplify, arcs
UP,PX=F.UP,F.PX; TX=UP*PX; TALL=3.0
DEF=dict(plinth=.07, chamfer=.50, cw=.42, t=.26, d=1.1, pit=.55, step=.42, groove=.10, aspect=1.15, share=.6, top=None)      # 기본값: 모두 게임 높이(유닛) 또는 비율

def sub(key): return key[0]=='c'
def radius(o,r):
    """비탈 띠가 에워싼 것의 반지름(유닛)"""
    M=o.U==r; fl=ndi.binary_fill_holes(M); ins=fl&~M
    if ins.sum()<.1*M.sum():
        nb=[q for q in np.unique(o.U[ndi.binary_dilation(M,iterations=2)&~M]) if q and o.gk.get(q)=='flat' and (o.U==q).sum()<5*M.sum()]
        fl=M|np.isin(o.U,nb)
    return cv2.distanceTransform(np.pad(fl,1).astype(np.uint8),cv2.DIST_L2,5).max()/TX

def uncover(o):
    """칠한 부품에 덮인 몸체를 되살린다: 부품 밑의 비탈은, 위쪽 평면의 보이는 부분이 이루는 볼록한 윤곽까지만 있는 것으로 본다"""
    G=o.G; fam=F.family(o.base); acc=(fam!=0)&o.m
    if not acc.any(): return
    H,W=G.shape; L=o.tone
    for f in list(o.flats):
        vis=(G==f)&~acc
        if vis.sum()<24: continue
        cc,n=ndi.label(vis)
        for i in range(1,n+1):
            q=cc==i
            if q.sum()<24: continue
            ys,xs=np.where(q); P=np.concatenate([np.stack([xs+a,ys+b],1) for a in(0,1) for b in(0,1)]).astype(np.int32); hull=cv2.convexHull(P); M=np.zeros((H*8,W*8),np.uint8); cv2.fillConvexPoly(M,(hull*8).astype(np.int32),1); M=cv2.resize(M.astype(np.float32),(W,H),interpolation=cv2.INTER_AREA)>.5
            k=M&acc&(o.lb>=1000)
            if not k.any(): continue
            # 이 평면이 그 비탈의 위쪽일 때만: 비탈의 기운 방향이 평면에서 멀어지는 쪽이어야 한다
            c2,m2=ndi.label(k)
            for j in range(1,m2+1):
                z=c2==j; ring=ndi.binary_dilation(z,np.ones((3,3)))&q
                if not ring.any(): continue
                zy,zx=np.where(z); cy,cx=np.array(np.where(ring)).mean(1); g=o.gd[z]; out=np.stack([zx-cx,-(zy-cy)],1); a=(out*g).sum(1).mean()
                if a>0: G[z]=f; o.gd[z]=0; o.lb[z]=1
def attach(o,sp):
    """색이 다른 평평한 조각이 어느 층에 놓인 것인지 직접 정한다: [조각 x,y, 층 x,y]"""
    for x,y,x2,y2 in sp.get('attach',[]):
        for k in range(4 if o.fold==4 else 1):
            H,W=o.R.shape; p,q=np.zeros((H,W),bool),np.zeros((H,W),bool); p[int(y),int(x)]=True; q[int(y2),int(x2)]=True; p,q=np.rot90(p,k),np.rot90(q,k); r=int(o.R[p][0]); g=int(o.G[q][0]); o.G[o.R==r]=g
            if r in o.flats and r!=g and not (o.G==r).any(): o.flats.remove(r); o.gk.pop(r,None)
def grooves(o,sp):
    G=o.G; H,W=G.shape; ids={}
    use=None
    for c_ in sp.get('cut',[]):
        xy,h=c_[:2],c_[2]
        if len(c_)>3: use=int(G[int(c_[3][1]),int(c_[3][0])])
        r0=int(G[min(int(xy[1]),H-1),min(int(xy[0]),W-1)]); q={r0}
        if o.fold==4:
            for k in(1,2,3): v,c=np.unique(G[np.rot90(G==r0,k)],return_counts=True); q.add(int(v[np.argmax(c)]))
        for r in q: ids[r]=h
    if sp.get('autocut',True):       # 가장자리까지 경사 없이 이어지는 평평한 띠
        edge=np.zeros(G.shape,bool); edge[0]=edge[-1]=True; edge[:,0]=edge[:,-1]=True
        for f in o.flats:
            q=G==f; e=(q&edge).sum()
            if f not in ids and e>=3 and e<.3*edge.sum() and q.sum()<.12*o.m.sum() and (o.lb[edge&o.m]>=1000).mean()>.5: ids[f]=sp['groove']
    if not ids: return None
    U0=F.upscale(G,o.m); keep={r:(U0==r,h) for r,h in ids.items()}; k=np.isin(G,list(ids)); band=np.isin(G,[r for r in o.gk if o.gk[r]=='band' and r not in ids and (use is None or r==use)]); i=ndi.distance_transform_edt(~(band&~k),return_distances=False,return_indices=True)
    G[k]=G[i[0],i[1]][k]; o.gd[k]=o.gd[i[0],i[1]][k]; o.lb[k]=o.lb[i[0],i[1]][k]; o.flats=[f for f in o.flats if f not in ids]
    for r in ids: o.gk.pop(r,None); o.tone.pop(r,None); o.kind.pop(r,None)
    return keep
def at(o,xy): x,y=xy; return int(o.U[min(int(y*UP),o.U.shape[0]-1),min(int(x*UP),o.U.shape[1]-1)])

def solve(o,sp):
    """높이 다시 배분: 큰 층일수록 크게, 작은 돌기와 홈은 제 크기에 맞게. 맞닿아 이어진 면은 한 덩어리로 묶는다. 반환 {열쇠: 새 높이}"""
    H=sp['top'] or max(o.lv.values())*1.65+sp['mean']*1.35; var,N=o.var,o.N; R={}; outer=set(); old={}
    for q,i in var.items(): old.setdefault(i,[]).append(o.lv[q])
    old={i:float(np.mean(v)) for i,v in old.items()}; par=list(range(N))
    def f(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    for a,b,v,w in o.EQ:
        if b is None and a[0]=='c': outer.add(a[2])
    for a,b,v,w in sorted([e for e in o.EQ if e[1] is not None and e[2]==0],key=lambda e:-e[3]):
        i,j=var[a],var[b]
        if abs(old[i]-old[j])<(.12 if a[0]==b[0]=='f' else .2): par[f(i)]=f(j)
    ln={}; hasf={}
    for q,i in var.items():
        if q[0]=='f': hasf[f(i)]=True
    for a,b,v,w in o.EQ:                     # 평면에 닿지 않은 것으로 풀렸던 윤곽도, 길게 맞닿은 평면이 있으면 그 높이를 따른다
        for q in(a,b):
            if q is not None and q[0]=='c': ln[var[q]]=ln.get(var[q],0)+w
    for a,b,v,w in sorted([e for e in o.EQ if e[1] is not None and e[2]==0 and e[0][0]!=e[1][0]],key=lambda e:-e[3]):
        c,g=(a,b) if a[0]=='c' else (b,a); i,j=f(var[c]),f(var[g])
        if i!=j and not hasf.get(i): par[i]=j
    # 그림 안쪽의 뚫린 자리에 닿은 윤곽은 땅이 아니다. 거기로 내려가는 면만 바닥까지 이어진다
    cc,_=ndi.label(o.U==0); rim=set(np.unique(np.concatenate([cc[0],cc[-1],cc[:,0],cc[:,-1]]))); hole=(cc>0)&~np.isin(cc,list(rim)); hole=ndi.binary_dilation(hole,iterations=2); inn={}
    for i,p in enumerate(o.pieces):
        if not p['ext'] or not hole.any(): continue
        r,ro=(p['x'],p['rx']) if p['x'] else (p['y'],p['ry']); key=o.side(i,r,ro)
        if key is None: continue
        q=np.clip(p['pts'].astype(int),0,[hole.shape[1]-1,hole.shape[0]-1]); e=inn.setdefault(key,[0,0,ro]); e[0]+=int(hole[q[:,1],q[:,0]].sum()); e[1]+=len(q)
    skip={k for k,(a_,b_,ro) in inn.items() if a_>.6*b_ and (k[0]=='f' or ro!=1)}
    extf,extc={},{}
    for a,b,v,w in o.EQ:
        if b is None and a not in skip: d=extf if a[0]=='f' else extc; d[f(var[a])]=d.get(f(var[a]),0)+w
    fixed={}
    for *xy,h in sp.get('flat',[]):
        k=('f',at(o,xy))
        if k in var: fixed[f(var[k])]=h*H if h<=1.0 else h
        else: print('  평면 아님',xy,at(o,xy))
    bandspec={at(o,xy):h for *xy,h in sp.get('band',[])}; pits={}
    for r,(lo,hi,wd) in o.edt.items():       # 안쪽이 낮으면 구덩이
        if r in outer or not lo or not hi: continue
        M=ndi.binary_fill_holes(o.U==r)&(o.U!=r)
        if M.any(): pl=np.concatenate([q for q,_ in lo]); c=np.argwhere(M).mean(0)[::-1]; ph=np.concatenate([q for q,_ in hi]); pits[r]=np.hypot(*(pl-c).T).mean()<np.hypot(*(ph-c).T).mean()
    rt={}
    for i in range(N): rt.setdefault(f(i),len(rt))
    ix=lambda k:rt[f(var[k])]; n=len(rt); half=max(o.m.shape)/PX/2; rise=[a[2] for a,b,v,w in o.EQ if b is not None and a[0]=='c' and b[0]=='c' and a[2]==b[2] and v>0 and a[2] not in outer and not pits.get(a[2])]; base=sp.get('base',.45 if rise else .86)
    def go(k):
        E=[]
        for a,b,v,w in o.EQ:
            if b is None and a in skip: continue
            if b is None and a[0]=='c' and extf.get(f(var[a]),0)>.4*extc.get(f(var[a]),0): continue      # 바깥까지 평평하게 나온 면
            if b is None: E.append((ix(a),None,sp['plinth']*H if a[0]=='c' else (base*H if v else 0),w*(4 if a[0]=='c' else 1)))
            elif ix(a)==ix(b): continue
            elif a[0]=='c' and b[0]=='c' and a[2]==b[2] and v>0:
                r=a[2]
                if r in bandspec: t=bandspec[r]; t=t*H if t<=1 else t
                else:
                    if r not in R: R[r]=radius(o,r)
                    t=v*k*min(R[r]/half,1.)**sp['share']
                    if r not in outer:
                        t=min(t,sp['aspect']*max(R[r],.35)*(1.6 if v>.5 else 1.))
                        if pits.get(r): t=min(t,sp['pit']*H)
                E.append((ix(a),ix(b),t,w))
            elif v: E.append((ix(a),ix(b),np.sign(v)*sp['step'],w))
        for i,h in fixed.items(): E.append((rt[i],None,h,1e5))
        if not E: return np.full(n,H)
        A=np.zeros((len(E),n)); t=np.zeros(len(E)); w=np.zeros(len(E))
        for i,(a,b,v,ww) in enumerate(E):
            A[i,a]+=1; t[i]=v; w[i]=ww
            if b is not None: A[i,b]-=1
        u=w.copy()
        for it in range(60):
            Q=A*u[:,None]; x=np.linalg.solve(A.T@Q+np.eye(n)*1e-5,Q.T@t+1e-5*H*.4); y=A@x; e=np.abs(y-t); u=w/np.maximum(e,.06)**(1. if it<30 else 1.4)
        return x
    k0,k1=.5,14.
    for _ in range(14):
        k=(k0+k1)/2; x=go(k)
        if x.max()<H: k0=k
        else: k1=k
    x=np.clip(x,.25,H); od=np.argsort(x); g=np.concatenate([[0],np.cumsum(np.diff(x[od])>.08)]); x[od]=[np.median(x[od][g==j]) for j in g]
    for i,h in fixed.items(): x[rt[i]]=h
    o.pits=pits; o.outer=outer; o.H=H; return {q:float(x[ix(q)]) for q in var}

def harmonic(M,lo,hi,zl,zh,sp):
    import scipy.sparse as sps, scipy.sparse.linalg as sl
    h,w=M.shape; ys,xs=np.where(M); n=len(ys); idx=-np.ones((h,w),int); idx[ys,xs]=np.arange(n); bc=np.full(n,np.nan)
    for L,Zs in((lo,zl),(hi,zh)):
        for (q,_),z in zip(L,Zs):
            for dx,dy in((-.5,-.5),(.5,-.5),(-.5,.5),(.5,.5)):
                x,y=np.floor(q[:,0]+dx*.9).astype(int),np.floor(q[:,1]+dy*.9).astype(int); k=(x>=0)&(y>=0)&(x<w)&(y<h); i=idx[y[k],x[k]]; bc[i[i>=0]]=z
    f=np.isnan(bc); I=[np.where(~f)[0]]; J=[np.where(~f)[0]]; V=[np.ones((~f).sum())]; b=np.where(f,0,np.nan_to_num(bc)); dg=np.zeros(n)
    for dy,dx in((0,1),(0,-1),(1,0),(-1,0)):
        y,x=ys+dy,xs+dx; ok=(y>=0)&(x>=0)&(y<h)&(x<w); k=np.where(ok,idx[np.clip(y,0,h-1),np.clip(x,0,w-1)],-1); q=(k>=0)&f; I.append(np.arange(n)[q]); J.append(k[q]); V.append(np.full(q.sum(),-1.)); dg[q]+=1
    dg=np.where(f,np.maximum(dg,1e-6),0); I.append(np.arange(n)); J.append(np.arange(n)); V.append(dg); z=sl.spsolve(sps.csc_matrix((np.concatenate(V),(np.concatenate(I),np.concatenate(J))),shape=(n,n)),b)
    T=cKDTree(np.concatenate([q for q,_ in hi])); zz=np.concatenate([np.full(len(q),v) for (q,_),v in zip(hi,zh)]); d,i=T.query(np.stack([xs+.5,ys+.5],1)); top=zz[i]; bot=min(zl); s_=np.clip((z-bot)/np.maximum(top-bot,.1),0,1); a_,b_=.74,.87; g=np.where(s_<a_,s_/a_*b_,b_+(s_-a_)/(1-a_)*(1-b_)); return np.maximum(bot+(top-bot)*g,z),np.where(s_>=a_,2,1)

def field(o,lv,sp):
    """4배 격자의 높이와 세부 구역(0 평면, 1 가파른 벽, 2 윗모서리 깎임)"""
    U=o.U; h,w=U.shape; Z=np.zeros((h,w)); S=np.zeros((h,w),int); o.facet=np.zeros((h,w),int); plan=[at(o,xy) for xy in sp.get('planar',[])]
    for r in o.flats: Z[U==r]=lv[('f',r)]
    for r,k in o.gk.items():
        if k!='band' or not (U==r).any(): continue
        ys,xs=np.where(U==r); P=np.stack([xs+.5,ys+.5],1)
        if r not in o.edt: Z[ys,xs]=np.mean(list(lv.values())); continue
        lo,hi,wd_=o.edt[r]
        zl_=[lv[o.side(i,r,1)] for _,i in lo]; zh_=[lv[o.side(i,r,-1)] for _,i in hi]
        if lo and hi and max(zh_+zl_)-min(zh_+zl_)<.06 and len(ys)<.05*(U>0).sum(): Z[ys,xs]=min(zl_)-sp.get('nick',.55); continue      # 양 끝이 같은 평면에 닿은 작은 비탈 조각: 얕은 홈
        if lo and hi and (max(zl_)-min(zl_)>1. or max(zh_)-min(zh_)>1.) and r not in plan:      # 여러 층에 한꺼번에 닿는 비탈: 층 사이를 매끈하게 잇는다
            ys,xs=np.where(U==r); z,s_=harmonic(U==r,lo,hi,zl_,zh_,sp); Z[ys,xs]=z; S[ys,xs]=s_; continue
        if lo and hi and (r in plan or plan is True):
            gd=o.gdU; ang=(np.round(np.degrees(np.arctan2(gd[...,1],gd[...,0]))/45).astype(int))%8; M=U==r; fc=np.zeros((h,w),int); n=0; done=np.zeros((h,w),bool); pts=lambda L,ro:[(q,np.full(len(q),lv[o.side(i,r,ro)])) for q,i in L]; pl,ph=pts(lo,1),pts(hi,-1); Pl,Zl=np.concatenate([a for a,_ in pl]),np.concatenate([b for _,b in pl]); Ph,Zh=np.concatenate([a for a,_ in ph]),np.concatenate([b for _,b in ph])
            for d in range(8):
                cc,m2=ndi.label(M&(ang==d),np.ones((3,3)))
                for j in range(1,m2+1):
                    q=cc==j
                    if q.sum()<120: continue
                    near=ndi.binary_dilation(q,iterations=3); pick=lambda P_:near[np.clip(P_[:,1].astype(int),0,h-1),np.clip(P_[:,0].astype(int),0,w-1)]; a,b=pick(Pl),pick(Ph)
                    if a.sum()<6 or b.sum()<6: continue
                    dx,dy=math.cos(math.radians(d*45)),-math.sin(math.radians(d*45)); u=lambda P_:-(P_[:,0]*dx+P_[:,1]*dy); ul,uh=u(Pl[a]),u(Ph[b]); zl0,zh0=np.median(Zl[a]),np.max(Zh[b]); ul0=np.median(ul); k=Zh[b]>zh0-.3; uh0=np.percentile(uh[k],50)
                    if uh0-ul0<2: continue
                    ys,xs=np.where(q); s_=(u(np.stack([xs+.5,ys+.5],1))-ul0)/(uh0-ul0); Z[ys,xs]=np.clip(zl0+(zh0-zl0)*s_,zl0,zh0); n+=1; fc[q]=n; done|=q; S[q]=1
            o.facet=np.where(done,o.facet.max()+fc,o.facet); M&=~done; ys,xs=np.where(M)
            if not len(ys): continue
            P=np.stack([xs+.5,ys+.5],1)
        f=lambda L,ro:(cKDTree(np.concatenate([q for q,_ in L])),np.concatenate([[lv[o.side(i,r,ro)]]*len(q) for q,i in L])) if L else None; a,b=f(lo,1),f(hi,-1)
        if a is None and b is None: Z[ys,xs]=np.mean(list(lv.values())); continue
        if a is None or b is None:
            d,i=(a or b)[0].query(P); base=(a or b)[1][i]; mx=d.max(); rise=min(o.H*.35,sp['aspect']*mx/TX*1.2); z=base+(1 if b is None else -1)*rise*d/mx; Z[ys,xs]=np.maximum(z,.2); S[ys,xs]=1; continue
        d0,i0=a[0].query(P); d1,i1=b[0].query(P); d0=np.maximum(d0-.5,0); d1=np.maximum(d1-.5,0); zl,zh=a[1][i0],b[1][i1]; W=np.maximum(d0+d1,1e-3); dh=zh-zl; cw=np.minimum(sp['cw']*W,sp['chamfer']*TX); ch=np.minimum(cw/TX*1.05,dh*.34); tall=dh>1.35*W/TX
        z=np.where(tall,np.where(d1<cw,zh-ch*d1/np.maximum(cw,1e-3),zl+(dh-ch)*d0/np.maximum(W-cw,1e-3)),zl+dh*d0/W); Z[ys,xs]=z; S[ys,xs]=np.where(tall,np.where(d1<cw,2,1),1)
    # 고른 명암으로 칠해진 변 가운데 면은 하나의 평면이다: 윤곽이 오목해 생긴 골을 메운다. [구역 x,y, 반폭, 위 끝의 중심거리]
    for x,y,hw,rt in sp.get('face',[]):
        r=at(o,(x,y)); hi=[lv[o.side(i,r,-1)] for _,i in o.edt[r][1]]; zt_,z0=max(hi),sp['plinth']*o.H; yy,xx=np.mgrid[0:h,0:w]; X,Y=(xx+.5)/UP-w/UP/2,(yy+.5)/UP-h/UP/2; R_=max(h,w)/UP/2
        for k,(u,t) in enumerate(((-Y,X),(X,Y),(Y,X),(-X,Y))):
            pl=np.minimum(z0+(zt_-z0)*(R_-u)/(R_-rt),zt_); q=(U==r)&(np.abs(t)<=hw)&(u>0)&(pl>Z+.02); q=ndi.binary_opening(q,np.ones((3,3))); Z[q]=pl[q]; S[q]=1; o.facet[q]=60+k
    return Z,S

def paint(o):
    """색 지도(경계를 곧게 편 것)와 칠한 부분"""
    code=np.unique((np.clip(o.base,-1,1)*200).round().astype(int).reshape(-1,3),axis=0,return_inverse=True); cl=np.where(o.m,code[1].reshape(o.m.shape)+1,0); cl=F.cleanup(cl,o.m,o.minc); cl=F.smoothlab(cl,o.m) if o.csig>.7 else cl
    cu=F.upscale(cl,o.m,o.csig); cols=np.zeros((cl.max()+1,3)); fm=np.zeros(cl.max()+1,int)
    for i in np.unique(cl[o.m]): l=o.base[cl==i].mean(0); cols[i]=F.unlab(l); fm[i]=F.family(l)
    return cu,cols,fm

def dilate(Z,m,d):
    """둘레 d(텍셀) 안에서 가장 높은 곳의 위치. 벽이 그만큼 바깥으로 나온 모양이 된다"""
    h,w=Z.shape; best=np.where(m,Z,-1.); yy,xx=np.mgrid[0:h,0:w]; sy,sx=yy.copy(),xx.copy(); k=int(math.ceil(d)); V=np.where(m,Z,-1.)
    for dy in range(-k,k+1):
        for dx in range(-k,k+1):
            if (dx or dy) and dx*dx+dy*dy<=d*d+.3:
                q=F.shift(V,dy,dx,-1.); b=q>best+1e-4; best=np.where(b,q,best); sy=np.where(b,yy-dy,sy); sx=np.where(b,xx-dx,sx)
    return best,sy,sx

def spikes(Z,o,sp):
    L=int(sp.get('spike',5)*UP); lim=sp.get('spikeh',.9); m=o.U>0; V=np.where(m,Z,0).astype(np.float32); best=np.zeros_like(V)
    for k in range(8):
        a=math.pi*k/8; r=L//2; K=np.zeros((2*r+1,2*r+1),np.uint8); cv2.line(K,(int(round(r-r*math.cos(a))),int(round(r-r*math.sin(a)))),(int(round(r+r*math.cos(a))),int(round(r+r*math.sin(a)))),1); best=np.maximum(best,cv2.morphologyEx(V,cv2.MORPH_OPEN,K))
    cut=(Z>best+lim)&m
    if not cut.any(): return Z
    out=np.where(cut,best+lim,Z)
    for r in o.flats:
        q=o.U==r
        if (q&cut).any(): out[q]=np.median(out[q])
    return out

def compose(o,Z,S,sp,cu,fm,team=None):
    U=o.U; m=U>0; P=np.zeros(U.shape,int); ar_=np.bincount(fm[cu][m],minlength=1); o.body=0 if ar_[0]>=.38*m.sum() else int(np.argmax(ar_)); mask=(fm[cu]!=o.body)&m; mask=soften(mask,m,sp.get('soft',2.2))
    cc,n=ndi.label(mask); parts=[]; Zt=Z.copy(); B_=(U*40+o.cut)*100+o.facet; L=B_*3+S; ring=np.zeros(U.shape,int); S_=S.copy(); rules=[(at_(cc,xy),dict(r)) for *xy,r in sp.get('part',[])]; ov={}
    for i,r in rules: ov[i]=r
    allp=sp.get('parts',{}); cache={}
    # 네 방향 대칭인 조각에는 같은 규칙을 준다
    if o.fold==4 and ov:
        for i,r in list(ov.items()):
            q=cc==i
            for k in(1,2,3):
                v,c=np.unique(cc[np.rot90(q,k)],return_counts=True)
                for a,b in zip(v,c):
                    if a and b>.3*(cc==a).sum(): ov.setdefault(int(a),r)
    for i in range(1,n+1):
        q=cc==i; r={**allp,**ov.get(i,{})}
        if q.sum()<40 or r.get('skip'): continue
        t=r.get('t',sp['t']); d=r.get('d',sp['d'])*UP; key=round(d,2); v_,c_=np.unique(U[q],return_counts=True); border=q[0].any() or q[-1].any() or q[:,0].any() or q[:,-1].any()
        if r.get('fit'):
            ys,xs=np.where(q); A=np.stack([xs,ys,np.ones(len(xs))],1).astype(float); k_=np.linalg.lstsq(A,Z[q],rcond=None)[0]; pl=A@k_; off=np.percentile(Z[q]-pl,100*float(r['fit']))+t; top_=max(Z[ndi.binary_dilation(q,iterations=6)&m].max(),Z[q].max())+t; Zt[q]=np.maximum(np.minimum(pl+off,top_),Z[q]+t*.6); L[q]=-1-i; S_[q]=1
        elif d>0:
            if key not in cache: cache[key]=dilate(Z,m,d)
            b,sy,sx=cache[key]; Zt[q]=b[q]+t; L[q]=(B_*3+S)[sy[q],sx[q]]; S_[q]=S[sy[q],sx[q]]
        else: Zt[q]=Z[q]+t
        P[q]=i
        if r.get('round'):        # 둥근 막대: 단면을 반원에 가깝게
            dt=cv2.distanceTransform(np.pad(q,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]
            if q[0].any(): dt=np.maximum(dt,0)
            R=dt[q].max(); s=np.clip(dt/R,0,1); up=r['round']*np.sqrt(np.clip(1-(1-s)**2,0,1)); Zt[q]+=up[q]; ring[q]=1+np.digitize(s[q],[.14,.42])
    if team is not None and not sp.get('noteam'):
        tm=soften(team,m,1.6)&m; c3,n3=ndi.label(tm); t,d=sp.get('team',[.30,1.1]); b,sy,sx=dilate(Z,m,d*UP)
        for i in range(1,n3+1):
            q=c3==i
            if q.sum()<60: continue
            Zt[q]=b[q]+t; L[q]=(B_*3+S)[sy[q],sx[q]]; S_[q]=S[sy[q],sx[q]]; P[q]=n+i; ring[q]=0
        n+=n3
    # 라벨 정리: 서로 다른 부품·층·깎임을 구분하는 번호
    code=((L-L.min())*(n+1)+P)*4+ring; code[~m]=0; u,inv=np.unique(code,return_inverse=True); lab=inv.reshape(U.shape); lab=np.where(m,lab+1,0)
    for _ in range(3):
        out=np.zeros_like(lab); k=0
        for v in np.unique(lab[m]):
            c2,j=ndi.label(lab==v); out[c2>0]=c2[c2>0]+k; k+=j
        sz=np.bincount(out.ravel(),minlength=k+1); bad=(sz[out]<26)&m; er=ndi.minimum_filter(out,3)==ndi.maximum_filter(out,3); alive=np.zeros(k+1,bool); alive[np.unique(out[er])]=True; bad|=m&~alive[out]&(sz[out]<160)
        if not bad.any(): break
        ii=ndi.distance_transform_edt(bad|~m,return_distances=False,return_indices=True); lab=np.where(bad,lab[ii[0],ii[1]],lab); Zt=np.where(bad,Zt[ii[0],ii[1]],Zt)
    return lab,Zt,P,out,S_
def soften(q,m,s):
    f=cv2.GaussianBlur(q.astype(np.float32),(0,0),s,borderType=cv2.BORDER_REPLICATE); w=cv2.GaussianBlur(m.astype(np.float32),(0,0),s,borderType=cv2.BORDER_REPLICATE); return (f>.5*np.maximum(w,1e-3))&m
def recolor(cu,fm,P,m,body=0):
    """부품의 윤곽과 색의 경계를 일치시킨다"""
    c=(fm[cu]!=body)&m; out=cu.copy()
    for want,have in((P>0,c),((P==0)&m,m&~c)):
        k=want&have
        if k.any(): i=ndi.distance_transform_edt(~k,return_distances=False,return_indices=True); b=want&~have; out[b]=cu[i[0],i[1]][b]
    return out
def at_(cc,xy): x,y=xy; return int(cc[min(int(y*UP),cc.shape[0]-1),min(int(x*UP),cc.shape[1]-1)])

def mesh(rgba,over=None,spec=None,detail=False):
    sp={**DEF,**(spec or {})}; sp.setdefault('mean',3.3); F.FOLD=sp.get('fold')
    if over is None: o=F.build(rgba); F.merge(o); attach(o,sp); uncover(o); cuts=grooves(o,sp); F.level(o)
    else: al=over[...,3:4]>127; o=F.build(np.where(al,over,rgba)); F.merge(o); attach(o,sp); uncover(o); cuts=grooves(o,sp); F.level(o); o.base=F.build(rgba).base
    for x0,y0,x1,y1 in sp.get('raw',[]): o.base[y0:y1,x0:x1]=o.T[y0:y1,x0:x1]      # 명암이 아니라 무늬로 칠한 곳
    o.minc=sp.get('minc',6); o.csig=sp.get('csig',.8); lv=solve(o,sp); lv={k:v*sp.get('lift',1.) for k,v in lv.items()}; o.H*=sp.get('lift',1.); Z,S=field(o,lv,sp); o.cut=np.zeros(o.U.shape,int)
    Z=spikes(Z,o,sp)
    for j,(q,h_) in enumerate((cuts or {}).values()): z=h_*o.H if h_<=1 else h_; z=min(z,1e9); o.cut[q]=j+1; Z[q]=z; S[q]=0
    o.new=lv; o.src=rgba
    if sp.get('gate'): gate(o,Z,S,sp,*sp['gate'])
    if sp.get('punch') is not None: q=F.upscale(np.where(sp['punch'],2,1),np.ones(o.m.shape,bool))==2; o.U=np.where(q,0,o.U); Z=np.where(q,0,Z)      # 겉껍질에 뚫린 창
    cu,cols,fm=paint(o); lab,Zt,P,comp,L3=compose(o,Z,S,sp,cu,fm,None if over is None else F.upscale((over[...,3]>127).astype(int),np.ones(over.shape[:2],bool))>0); h,w=lab.shape; m=lab>0
    pn=np.where(np.isin(P,np.unique(P[(fm[cu]!=o.body)&m])),P,0) if over is not None else P; cu=recolor(cu,fm,pn,m,o.body) if (pn>0).any() else cu
    o.new=lv; o.lab=lab; return skin(o,Zt,P,comp,L3,cu,cols,fm,sp,detail)

def skin(o,Zt,P,comp,L3,cu,cols,fm,sp,detail=False):
    """조각 지도와 높이를 삼각형, 색, 결로 바꾼다"""
    from mathutils.geometry import delaunay_2d_cdt
    from mathutils import Vector
    h,w=comp.shape; m=comp>0; slab=sp.get('slab')
    U=comp; flat={}      # 조각마다 평면이면 높이 하나
    for i in np.unique(U[m]):
        q=U==i; z=Zt[q]; flat[i]=float(np.median(z)) if np.percentile(z,96)-np.percentile(z,4)<.05 else None
    ids={}; V=[]; E=[]
    def vid(p):
        p=(int(p[0]),int(p[1]))
        if p not in ids: ids[p]=len(V); V.append(p)
        return ids[p]
    for a in arcs(U):
        P_=[tuple(q) for q in a]
        if P_[0]==P_[-1] and len(P_)>3:
            Q=np.array(P_[:-1],float); c0=int(np.argmax(np.hypot(*(Q-Q.mean(0)).T))); P_=P_[c0:-1]+P_[:c0]+[P_[c0]]; Q=np.array(P_[:-1],float); k=int(np.argmax(np.hypot(*(Q-Q[0]).T))); s1=simplify(P_[:k+1],1.3); s2=simplify(P_[k:],1.3); idx=s1+[k+j for j in s2[1:]]
        else: idx=simplify(P_,1.3)
        q=[vid(j) for j in F.straighten([P_[j] for j in idx])]
        for x,y in zip(q,q[1:]):
            if x!=y: E.append((x,y))
    R=delaunay_2d_cdt([Vector(map(float,p)) for p in V],E,[],0,1e-4); PT=np.array([(p.x,p.y) for p in R[0]]); T=np.array(R[2])
    c=PT[T].mean(1); ci=np.clip(c.astype(int),0,[w-1,h-1]); reg=U[ci[:,1],ci[:,0]]; e1=PT[T[:,1]]-PT[T[:,0]]; e2=PT[T[:,2]]-PT[T[:,0]]; ar=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; k=(reg>0)&(abs(ar)>.5); T,reg,ar=T[k],reg[k],ar[k]; T[ar>0]=T[ar>0][:,::-1]
    # 꼭짓점 높이: 조각 안쪽 텍셀들의 평면을 꼭짓점까지 늘려 읽는다
    tree={}; part=np.zeros(U.max()+1,int); part[U]=P; GR=np.gradient(Zt) if 'at' in sp else None
    def raw(v,r):
        if flat[r] is not None: return flat[r],0.
        if r not in tree and 'at' in sp: tree[r]=float(np.median(np.hypot(*[g[U==r] for g in GR]))*TX)
        if 'at' in sp: return float(sp['at'](PT[v],int(r))),tree[r]
        if r not in tree: ys,xs=np.where(U==r); tree[r]=(cKDTree(np.stack([xs+.5,ys+.5],1)),xs+.5,ys+.5,Zt[ys,xs])
        tr,xs,ys,zz=tree[r]; K=min(16,len(xs)); d,i=tr.query(PT[v],k=K); i=np.atleast_1d(i); A=np.stack([xs[i]-PT[v][0],ys[i]-PT[v][1],np.ones(K)],1); q=np.linalg.lstsq(A.T@A+np.diag([.6,.6,1e-6]),A.T@zz[i],rcond=None)[0]; g=float(np.hypot(q[0],q[1])); e_=min(1.6*g,.6); return float(np.clip(q[2],zz[i].min()-e_,zz[i].max()+e_)),g
    touch={}
    for t,r in zip(T,reg):
        for v in t: touch.setdefault(v,set()).add(int(r))
    ZV={}; kind=np.zeros(U.max()+1,int)
    for i in flat: v,c_=np.unique(L3[U==i],return_counts=True); kind[i]=0 if flat[i] is not None else int(v[np.argmax(c_)])
    RW={(v,r):raw(v,r) for v,rs in touch.items() for r in rs}; pr={}
    for v,rs in touch.items():
        rs=sorted(rs)
        for i_,r in enumerate(rs):
            for q in rs[i_+1:]:
                if part[r]==part[q]: pr.setdefault((r,q),[]).append((abs(RW[(v,r)][0]-RW[(v,q)][0]),max(RW[(v,r)][1],RW[(v,q)][1])))
    cont={k:(np.median([d for d,_ in l])<(.03 if flat[k[0]] is not None and flat[k[1]] is not None else .40+2.2*np.median([g for _,g in l]))) for k,l in pr.items()}       # 두 조각이 이어진 면인지 단차인지는 맞닿은 길이 전체로 정한다
    for v,rs in touch.items():
        z={r:RW[(v,r)][0] for r in rs}; g={r:RW[(v,r)][1] for r in rs}
        for p_ in {part[r] for r in rs}:
            G=[r for r in rs if part[r]==p_]; done=[r for r in G if flat[r] is not None]       # 평면이 기준, 그다음 깎인 모서리, 마지막이 가파른 벽
            for r in sorted([r for r in G if flat[r] is None],key=lambda r:(kind[r]!=2,g[r])):
                c=[f for f in done if (abs(z[f]-z[r])<sp['snap'] if 'snap' in sp else cont.get((min(r,f),max(r,f))))]      # snap: 높이를 식으로 읽는 형태는 꼭짓점마다 정한다
                if c: z[r]=z[min(c,key=lambda f:(flat[f] is None,abs(z[f]-z[r])))]
                done.append(r)
        for r in rs: ZV[(v,r)]=max(z[r],.15)
    # 바깥 테두리의 밑단은 한 높이로
    zf=lambda v,r:ZV[(v,r)]/TALL
    SS=4; tS=np.full((h*SS,w*SS),-1,np.int32)
    for i,t in enumerate(T): cv2.fillConvexPoly(tS,np.round((PT[t]*SS-.5)*16).astype(np.int32),i,shift=4)
    US=np.repeat(np.repeat(m,SS,0),SS,1); ii=ndi.distance_transform_edt(tS<0,return_distances=False,return_indices=True); tS=np.where(US,tS[ii[0],ii[1]],-1); tm=tS[SS//2::SS,SS//2::SS]
    zv=np.array([[zf(v,r) for v in t] for t,r in zip(T,reg)]); K=PT[T]/TX; K=np.stack([K[...,0],-K[...,1],zv],-1); fn=np.cross(K[:,1]-K[:,0],K[:,2]-K[:,0]); fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-9); fn[fn[:,2]<0]*=-1
    fc=fn.copy(); par=list(range(len(T))); ed={}
    def ff(i):
        while par[i]!=i: par[i]=par[par[i]]; i=par[i]
        return i
    for i,t in enumerate(T):
        for k in range(3): ed.setdefault((min(t[k],t[(k+1)%3]),max(t[k],t[(k+1)%3])),[]).append(i)
    for ks in ed.values():
        if len(ks)==2 and reg[ks[0]]==reg[ks[1]] and fn[ks[0]]@fn[ks[1]]>math.cos(math.radians(13)): par[ff(ks[0])]=ff(ks[1])
    ar3=np.abs(ar)/2; root=np.array([ff(i) for i in range(len(T))])
    for q in np.unique(root): k=root==q; m_=(fn[k]*ar3[k][:,None]).sum(0); fc[k]=m_/np.linalg.norm(m_)
    yy,xx=np.mgrid[0:h,0:w]; X=(xx+.5)/TX; Y=-(yy+.5)/TX; Q=np.maximum(tm,0); n=fn[Q]; p0=K[Q,0]; zt=p0[...,2]-((X-p0[...,0])*n[...,0]+(Y-p0[...,1])*n[...,1])/np.maximum(n[...,2],.03); zt=np.clip(zt,zv.min(1)[Q],zv.max(1)[Q]); zt[tm<0]=0
    n=cv2.resize(fc[np.maximum(tS,0)].astype(np.float32),(w,h),interpolation=cv2.INTER_AREA).astype(float); n/=np.linalg.norm(n,axis=-1,keepdims=True); n=np.where((tm<0)[...,None],[0,0,1.],n)
    N=F.bevel(n,zt,tm>=0); N=smooth(N,m,1.1); AO=occl(zt*TALL*.62,tm>=0)
    rgb=cv2.GaussianBlur(F.fill(cols[cu],cu>0).astype(np.float32),(0,0),.8); mt=np.array(sp['mat'] if 'mat' in sp else [F.MAT.get(int(f),(.45,.12)) for f in fm]); mt=cv2.GaussianBlur(F.fill(mt[cu],cu>0).astype(np.float32),(0,0),.8)
    far=cv2.distanceTransform((~m).astype(np.uint8),cv2.DIST_L2,5)>5 if (~m).any() else np.zeros((h,w),bool); AO=np.where(far,0,AO); st=cv2.GaussianBlur((L3==1).astype(np.float32),(0,0),1.2); ch=cv2.GaussianBlur((L3==2).astype(np.float32),(0,0),1.); mt[...,0]=np.clip(mt[...,0]+.17*st-.04*ch,.05,1); t1=np.dstack([rgb,mt[...,1]*np.clip((AO-.18)/.42,.12,1)]); t2=np.dstack([N[...,0]*.5+.5,N[...,1]*.5+.5,mt[...,0],AO]); t1,t2=[(np.clip(q,0,1)*255).round().astype(np.uint8) for q in(t1,t2)]
    out=[]
    for i,(t,r) in enumerate(zip(T,reg)):
        for v in t: out.append((PT[v][0]/UP,PT[v][1]/UP,zf(v,r),PT[v][0]/UP,PT[v][1]/UP,1.,*fn[i]))
    ao=lambda p:float(AO[int(np.clip(p[1],0,h-1)),int(np.clip(p[0],0,w-1))])
    walls=[]
    def wall(a,b,i,l0,h0,ground):
        r=reg[i]; cen=PT[T[i]].mean(0); A,B=PT[a],PT[b]; d=B-A; ln=max(np.hypot(*d),1e-6); nn=np.array([-d[1],d[0]])/ln
        if nn@(cen-(A+B)/2)<0: nn=-nn
        walls.append((a,b,int(r),l0,h0,-nn,ground,part[r]))
    if detail:
        for (a,b),ks in ed.items():
            if len(ks)==2 and reg[ks[0]]!=reg[ks[1]] and part[reg[ks[0]]]==part[reg[ks[1]]]:
                i,j=ks; q=[ZV[(a,reg[i])],ZV[(b,reg[i])],ZV[(a,reg[j])],ZV[(b,reg[j])]]
                if max(abs(q[0]-q[2]),abs(q[1]-q[3]))>.05: print('단차',(PT[a]/UP).round(1),(PT[b]/UP).round(1),'구역',reg[i],kind[reg[i]],flat[reg[i]],'|',reg[j],kind[reg[j]],flat[reg[j]],np.round(q,2))
    for (a,b),ks in ed.items():
        if len(ks)==1: i=ks[0]; za,zb=zf(a,reg[i]),zf(b,reg[i]); wall(a,b,i,(0,0) if not slab else (slab(PT[a],za*TALL)/TALL,slab(PT[b],zb*TALL)/TALL) if callable(slab) else (za-slab/TALL,zb-slab/TALL),(za,zb),True)
        elif len(ks)==2 and reg[ks[0]]!=reg[ks[1]]:
            i,j=ks; za,zb,ya,yb=zf(a,reg[i]),zf(b,reg[i]),zf(a,reg[j]),zf(b,reg[j])
            if za+zb<ya+yb: i,j,za,zb,ya,yb=j,i,ya,yb,za,zb
            if max(za-ya,zb-yb)>.012: wall(a,b,i,(min(ya,za),min(yb,zb)),(za,zb),False)
    # 세로 모서리 둥글리기: 이어진 벽의 꺾이는 곳에 가는 띠를 두고 방향을 섞는다
    byv={}
    for k,(a,b,r,l0,h0,nn,g,p_) in enumerate(walls):
        for v in(a,b): byv.setdefault((v,p_ if not g else -1),[]).append(k)
    def blend(k,v):
        a,b,r,l0,h0,nn,g,p_=walls[k]; c=[walls[j][5] for j in byv[(v,p_ if not g else -1)] if j!=k and walls[j][5]@nn>-.2]
        if not c: return nn
        q=nn+c[0] if len(c)==1 else nn; return q/max(np.hypot(*q),1e-6)
    for k,(a,b,r,l0,h0,nn,g,p_) in enumerate(walls):
        A,B=PT[a],PT[b]; ln=np.hypot(*(B-A)); s=min(.09*TX/ln*1.6,.3); na,nb=blend(k,a),blend(k,b); cut=[0.]
        if na@nn<.995: cut.append(s)
        if nb@nn<.995: cut.append(1-s)
        cut.append(1.); foot=lambda p:.42 if g else min(.95,ao((p+nn*3.))*.8+.1)
        for t0,t1_ in zip(cut,cut[1:]):
            pts=[]
            for t_ in(t0,t1_):
                p=A+(B-A)*t_; lo=l0[0]+(l0[1]-l0[0])*t_; hi=h0[0]+(h0[1]-h0[0])*t_; nv=na if t_==0. and len(cut)>2 and cut[1]==s else nb if t_==1. and nb@nn<.995 else nn; pts.append((p,lo,hi,nv))
            (p,l_,h_,n0),(q,l2,h2,n1)=pts; up=lambda P_:np.clip(P_-nn*2.2,[.3,.3],[w-.3,h-.3])
            quad=[(p,l_,n0,foot(p)),(q,l2,n1,foot(q)),(q,h2,n1,.97),(p,h_,n0,.97)]; e_=np.array([(q-p)[0],-(q-p)[1],0]); wn=np.array([nn[0],-nn[1],0.])
            if np.cross(e_,[0,0,1.])@wn<0: quad=[quad[1],quad[0],quad[3],quad[2]]
            for j in(0,1,2,0,2,3): P0,zz,nv,a_=quad[j]; uv=up(P0)/UP; out.append((P0[0]/UP,P0[1]/UP,zz,uv[0],uv[1],a_,nv[0],-nv[1],0.))
    o.part=P; o.Zt=Zt; return np.array(out,np.float32).reshape(-1,3,9),t1,t2,o,zt

def place(a,H,W):
    h,w=a.shape[:2]; o=np.zeros((H,W,4),np.uint8); y,x=(H-h)//2,(W-w)//2; o[y:y+h,x:x+w]=a; return o
def gate(o,Z,S,sp,inn,out):
    """화물이 드나드는 문: 원본은 그쪽 벽 전체를 바닥과 화살표, 두 대각선 기둥으로 덮어 그린다. 벽을 걷어 내고 안쪽 바닥을 밖까지 잇는다. inn 왼쪽, out 오른쪽"""
    H,W=o.m.shape; h,w=o.U.shape; yy,xx=np.mgrid[0:h,0:w]; X,Y=(xx+.5)/UP,(yy+.5)/UP; q=(np.abs(X-W/2)<.27*W)&(np.abs(Y-H/2)<.27*H); flat=[(int((q&(o.U==r)).sum()),r) for r in o.flats]; zf=o.new[('f',max(flat)[1])] if flat else np.median(Z[q])
    for k,a in enumerate((inn,out)):
        if a is None: continue
        if isinstance(a,tuple):      # 벽은 그대로 두고 그쪽 벽에만 두르는 색 덮개
            a=place(a[1],H,W); al=(a[...,3]>127)&o.m; T=F.tones(a[...,:3],al)[0]; o.base[al]=T[al].mean(0); continue
        a=place(a,H,W); al=a[...,3]>127; L=a[...,:3].astype(int).sum(-1); v=np.unique(L[al]); mid=(v.min()+v.max())/2; light=al&(L>mid); cc,n=ndi.label(light); lab=np.where(al,1,0); edge=0 if k==0 else W-1
        for i in range(1,n+1):
            e=cc==i; ys,xs=np.where(e); lab[e]=2 if ys.min()<=H*.12 or ys.max()>=H*.88 else 3
        G=F.upscale(lab,np.ones((H,W),bool)); al4=G>0; o.base[al]=F.tones(a[...,:3],al)[0][al]
        dep=X if k==0 else W-X; rib=G==2; Z0=Z.copy(); nb=int(W*UP/2)+2; d=np.clip((dep*UP).astype(int),0,nb-1); prof=np.zeros(nb)
        for j in range(nb):
            e=rib&(d==j)
            prof[j]=np.median(Z0[e]) if e.any() else 0
        prof=np.maximum.accumulate(prof); rise=np.gradient(prof)>1e-3; j=d[rib]
        for c,z,st in((1,zf,0),(3,zf+.35,0)): e=G==c; Z[e]=z; S[e]=st; o.cut[e]=200+c+10*k; o.facet[e]=0; o.U[e]=max(o.flats)
        Z[rib]=prof[j]+.22; S[rib]=np.where(rise[j],1,0); o.cut[rib]=np.where(rise[j],202,204)+10*k; o.facet[rib]=0; o.U[rib]=max(o.flats)
def wedge(t,cx,cy,k):
    """대각선으로 나눈 네 쐐기 가운데 하나. k: 0 오른쪽, 1 위, 2 왼쪽, 3 아래"""
    a,b=[((1,-1),(1,1)),((1,-1),(-1,-1)),((-1,1),(-1,-1)),((1,1),(-1,1))][k]; out=[]
    for f in((a[0],a[1]),(b[0],b[1])):
        g=lambda p:(p[...,0]-cx)*f[0]+(p[...,1]-cy)*f[1]
        new=[]; D=g(t); allin=(D>=-1e-4).all(1); new.append(t[allin]); 
        for q,dd in zip(t[~allin],D[~allin]):
            if (dd<=1e-4).all(): continue
            P=[]
            for i in range(3):
                p0,p1,d0,d1=q[i],q[(i+1)%3],dd[i],dd[(i+1)%3]
                if d0>=0: P.append(p0)
                if (d0>=0)!=(d1>=0): P.append(p0+(p1-p0)*d0/(d0-d1))
            for i in range(1,len(P)-1): new.append(np.stack([P[0],P[i],P[i+1]])[None])
        t=np.concatenate(new).astype(np.float32) if new else t[:0]
    e1,e2=t[:,1,:3]-t[:,0,:3],t[:,2,:3]-t[:,0,:3]; return t[np.linalg.norm(np.cross(e1,e2),axis=1)>1e-4]
def smooth(N,m,s):
    w=cv2.GaussianBlur(m.astype(np.float32),(0,0),s)[...,None]; q=cv2.GaussianBlur((N*m[...,None]).astype(np.float32),(0,0),s)/np.maximum(w,1e-3); q=np.where(m[...,None],q,N); return q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1e-6)
def occl(z,m):
    a=np.zeros_like(z); D=16
    for k in range(D):
        t=2*math.pi*(k+.5)/D; best=np.zeros_like(z)
        for r in(1.5,3,5,8,12,18,26,36,52,76):
            q=F.shift(z,int(round(math.sin(t)*r)),int(round(math.cos(t)*r)),0.); best=np.maximum(best,(q-z)*TX/r)
        a+=1-best/np.sqrt(1+best**2)
    a=cv2.GaussianBlur((a/D).astype(np.float32),(0,0),1.0); return F.fill(np.clip(a,.10,1)**1.1,m)
