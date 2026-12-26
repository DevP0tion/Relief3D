"""그림에서 읽은 구역(평면, 비탈 띠, 색 조각)을 부품으로 바꿔 저절로 조립한다. 손으로 적은 조립법(recipes.py)이 없는 건물에 쓴다
 - 평면 하나와 거기서 내려가는 비탈이 부품 하나. 높이는 이전 판에서 건물마다 정한 층 높이를 쓴다
 - 바깥 테두리 비탈은 곧은 옆벽 위의 깎인 면, 안쪽의 높은 비탈은 가파른 벽, 비탈끼리 만나는 능선은 벽 위의 지붕면
 - 색이 다른 조각은 하나하나 따로, 몸체를 타고 넘는 굽힌 판"""
import sys,os,re; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np, math
from scipy import ndimage as ndi
import kit, forge as S, recipes as Q
from forge import *
from forge import MIT
_c=os.getcwd(); os.chdir(kit._B)
import fine as F, shape as G, sv
os.chdir(_c)
def read(n,rgba=None):
    sp={**G.DEF,'mean':sv.mean(n),**sv.preset(n),**sv.SPEC.get(n,{})}; a=kit.get(n) if rgba is None else rgba; F.STEPONLY=F.JOIN=False; F.FOLD=sp.get('fold'); o=F.build(a); F.merge(o); G.attach(o,sp); G.uncover(o); cuts=G.grooves(o,sp); F.level(o); o.minc=6; o.csig=.8; lv=G.solve(o,sp); F.FOLD=None; return o,lv,sp,cuts
class Zone: pass
def zones(k,o,lv):
    """평면과 띠를 돌린 자리의 짝끼리 묶는다"""
    G_=o.G; ids=[r for r in np.unique(G_[o.m]) if r]; four=o.fold==4 and k.H==k.W; par={r:r for r in ids}
    def f(x):
        while par[x]!=x: x=par[x]
        return x
    if four or o.fold==2:
        for r in ids:
            for j in((1,2,3) if four else (2,)):
                q=np.rot90(G_==r,j); v,c=np.unique(G_[q],return_counts=True); t=int(v[np.argmax(c)])
                if t and t!=r and o.gk.get(t)==o.gk.get(r) and c.max()>.55*q.sum() and .5<(G_==t).sum()/q.sum()<2.: par[f(r)]=f(t)
            if four:      # 거울에 비춘 자리의 짝
                q=(G_==r)[:,::-1]; v,c=np.unique(G_[q],return_counts=True); t=int(v[np.argmax(c)])
                if t and t!=r and o.gk.get(t)==o.gk.get(r) and c.max()>.7*q.sum() and .7<(G_==t).sum()/q.sum()<1.4 and (o.gk[r]!='flat' or abs(lv[('f',r)]-lv[('f',t)])<.6): par[f(r)]=f(t)
    Z={}
    for r in ids: Z.setdefault(f(r),[]).append(r)
    out=[]
    for m in Z.values():
        z=Zone(); z.ids=m; z.flat=o.gk[m[0]]=='flat'; q=np.isin(G_,m); z.raw=q; z.m=q; z.z=float(np.median([lv[('f',r)] for r in m])) if z.flat else None; out.append(z)
    # 명암 때문에 생긴 비대칭을 다수결로 고른다: 픽셀마다 돌린 자리들이 가장 많이 속한 구역으로
    if four:
        lab=np.zeros(G_.shape,int)
        for i,z in enumerate(out): lab[z.raw]=i+1
        V=np.stack([np.rot90(l,j) for j in range(4) for l in(lab,lab[:,::-1])],0) if mirrored(lab) else np.stack([np.rot90(lab,j) for j in range(4)],0); n=len(out)+1; cnt=np.stack([(V==i).sum(0) for i in range(n)],0); cnt[lab,np.arange(k.H)[:,None],np.arange(k.W)[None]]+=0; best=cnt.argmax(0); best=np.where(o.m,np.where(best==0,lab,best),0)
        for i,z in enumerate(out): z.m=best==i+1
    return out
def mirrored(l): return (l==l[:,::-1]).mean()>.93
HOLD=re.compile(r'(factory|reconstructor|constructor|assembler|fabricator|payload)')
def floor_of(fl,o):
    """가운데를 품은 가장 낮은 넓은 평면"""
    L=[z for z in fl if z.m.sum()>=.1*o.m.sum()]; return min(L,key=lambda z:z.z) if L else None
def build(r,style=None):
    n=r.name; k=r.k
    if re.search(r'-wall(-\w+)?$',n): k.fam=np.where(k.fam>=0,0,-1)
    o,lv,sp,cuts=read(n); H=r.H; hi=max([v for v in lv.values()]+[.1]); s=H/hi; Zs=zones(k,o,lv); own={}
    for i,z in enumerate(Zs):
        for q in z.ids: own[q]=i
    fl=[z for z in Zs if z.flat]; T_=.3 if k.W<=32 else .42; g_=.02 if k.W<=32 else .03; d=Q.EDGE
    tm=kit.Kit(n+'-team') if n+'-team' in kit.reg else None; over=(k.fam!=0)&k.al if (k.fam[k.al]==0).mean()>.38 else (k.fam==0)&k.al; over=over|tm.al if tm is not None and tm.al.shape==k.al.shape else over; peak=np.any([z.m for z in fl if z.z>hi-.08],0) if any(z.z>hi-.08 for z in fl) else np.zeros_like(k.al)
    if (peak&over).sum()>8: H-=T_+g_+(.04 if tm is not None else 0.); s=H/hi       # 맨 위에 덧댄 판까지 합쳐 정해진 높이가 되게
    for z in Zs: z.up={}; z.lo=[]; z.hi=[]; z.ext=False; z.w=1.; z.bands=[]
    bg,_=ndi.label(o.U==0); rimset=set(np.unique(np.concatenate([bg[0],bg[-1],bg[:,0],bg[:,-1]])))-{0}; hole=~k.al if (~k.al).any() else np.zeros_like(o.m); hc,_=ndi.label(~o.m); hr=set(np.unique(np.concatenate([hc[0],hc[-1],hc[:,0],hc[:,-1]])))-{0}; hole=(hc>0)&~np.isin(hc,list(hr))
    def outside(p):
        q=p['pts']; m_=q[len(q)//2].astype(int); w_=bg[max(m_[1]-2,0):m_[1]+3,max(m_[0]-2,0):m_[0]+3]; e=m_[0]<=1 or m_[1]<=1 or m_[0]>=bg.shape[1]-1 or m_[1]>=bg.shape[0]-1; return e or bool(set(np.unique(w_))&rimset)
    ridge={}
    for i,p in enumerate(o.pieces):
        ln=len(p['pts'])/4.
        for a,ra,b_,rb in((p['x'],p['rx'],p['y'],p['ry']),(p['y'],p['ry'],p['x'],p['rx'])):
            if not a or o.gk.get(a)!='band' or not ra: continue
            z=Zs[own[a]]; key=o.side(i,a,ra); v=lv.get(key)
            if v is None: continue
            (z.lo if ra==1 else z.hi).append((v,ln,b_))
            if ra==1 and not b_ and outside(p): z.ext=True
            if ra==-1 and not b_ and not outside(p): z.brim=getattr(z,'brim',0)+ln
            if ra==-1 and b_:
                j=own[b_]
                if o.gk[b_]=='flat': z.up[j]=z.up.get(j,0)+ln
                elif rb==-1: ridge[tuple(sorted((own[a],j)))]=ridge.get(tuple(sorted((own[a],j))),0)+ln/2
    wm=lambda L:(lambda a:float(np.average(a[:,0],weights=a[:,1])))(np.array([(v,l) for v,l,_ in L])) if L else None
    for z in Zs:
        if z.flat: continue
        w=[o.edt[q][2] for q in z.ids if q in o.edt]; z.w=float(np.median(w)) if w else 1.; z.zl,z.zh=wm(z.lo),wm(z.hi)
    F_=[z for z in fl if z.m.any()]; tone=[float(np.median(k.L[z.m&o.m])) if (z.m&o.m).any() else 0. for z in F_]
    for i in np.argsort([-z.z for z in F_]):
        for j in range(len(F_)):
            if j!=i and 0<F_[i].z-F_[j].z<.65 and abs(tone[i]-tone[j])<.03 and F_[j].z>.25*hi: F_[j].z=F_[i].z
    r.low=None
    if HOLD.search(n):       # 화물이나 유닛이 놓이는 바닥: 바닥에 그려진 무늬는 얇은 판으로만 둔다
        f0=floor_of(F_,o)
        if f0 is not None:
            r.low=f0.z*s
            for z in F_:
                rg_=ndi.binary_dilation(z.m,iterations=2)&~z.m&o.m
                if z is not f0 and 0<(z.z-f0.z)*s<3.2 and z.m.sum()<.5*f0.m.sum() and rg_.any() and (f0.m&rg_).sum()>.7*rg_.sum(): z.z=f0.z+.16/s; z.feat=True
    # 비탈을 위쪽 평면에 붙인다
    extra=[]
    for z in Zs:
        if z.flat or not z.up: continue
        j=max(z.up,key=lambda t:z.up[t]); Zs[j].bands.append(z); z.owner=j
    link={}
    def top_of(i):
        while link.get(i,i)!=i: i=link[i]
        return i
    for (a,b_),l in ridge.items():
        A,B=Zs[a],Zs[b_]
        if l<4 or hasattr(A,'owner') or hasattr(B,'owner'): continue
        for i in(a,b_): link.setdefault(i,i)
        link[top_of(a)]=top_of(b_)
    club={}
    for i in link: club.setdefault(top_of(i),[]).append(i)
    for L_ in club.values():
        A=[Zs[i] for i in L_]; q=np.any([z.m for z in A],0)&o.m; 
        if q.sum()<12: continue
        if (ndi.binary_fill_holes(q)&~q).sum()>6:       # 안쪽으로 내려가는 비탈까지 있는 고리 모양: 두 비탈이 만나는 선을 따라 가는 마루를 둔다
            for (i,j),l in ridge.items():
                if i not in L_ or j not in L_ or l<4: continue
                A_,B_=Zs[i],Zs[j]; st=S.grow(k.cs(A_.m),.09)^S.grow(k.cs(B_.m),.09)
                if st.area()<.3: continue
                z=Zone(); z.flat=True; z.m=None; z.c=st; z.z=max(v for v in(A_.zh,B_.zh) if v is not None); z.bands=[t for t in(A_,B_) if not hasattr(t,'owner')]; z.ridge=True
                for t in z.bands: t.owner=-1
                extra.append(z)
            continue
        z=Zone(); z.flat=True; z.m=None; c=k.cs(q); w_=float(ndi.distance_transform_edt(np.pad(q,1)).max())/4; ins=min(.62*w_,1.25); z.c=S.grow(c,-ins); z.block=c; z.ins=ins; z.z=max(v for t in A for v in(t.zh,t.zl) if v is not None); z.bands=[]; z.ridge=True; z.mask=q
        if z.c.is_empty(): z.c=S.grow(c,-ins*.5); z.ins=ins*.5
        for t in A: t.owner=-1
        if not z.c.is_empty(): extra.append(z)
    for z in Zs:       # 위 끝이 구멍인 비탈: 구멍 둘레의 가는 테
        if not z.flat and not hasattr(z,'owner') and getattr(z,'brim',0)>4 and z.zh is not None:
            c=S.grow(k.cs(z.m),.02)^S.grow(k.cs(hole),.2)
            if c.area()>.1: q=Zone(); q.flat=True; q.m=None; q.c=c; q.z=z.zh; q.bands=[z]; q.ridge=True; z.owner=-1; extra.append(q)
    for z in Zs:       # 위쪽이 없는 비탈(뾰족한 꼭대기)
        if not z.flat and not hasattr(z,'owner') and z.zl is not None: q=Zone(); q.flat=True; q.m=None; c=k.cs(z.m); q.c=S.grow(c,-min(z.w*.8,.6)); q.z=(z.zh or z.zl+z.w); q.bands=[z]; q.ridge=True; q.dome=True; (extra.append(q) if not q.c.is_empty() else None)
    lost=[z for z in Zs if not z.flat and not hasattr(z,'owner') and z.zl is None and z.m.sum()>20]       # 어디에도 붙지 못한 넓은 비탈: 이전 판의 높이를 그대로 쓴다
    if lost:
        zo=oldz(n,o.m.shape)
        for z in lost: z.flat=True; z.z=float(np.median(zo[z.m&o.m]))/s; print('   낱개 구역',n,int(z.m.sum()),'높이 %.2f'%(z.z*s),flush=True); fl.append(z)
    body=[]; parts=[]; tile=prism(k.tile(d)-corner(k,d,.5),-1,99); base=min(z.z for z in fl) if fl else 0
    for z in [z for z in Zs if z.flat]+extra:
        c=z.c if z.m is None else k.cs(z.m); zf=max(z.z*s,.3)
        if c.is_empty(): continue
        m=[prism(c,0,zf)]; tall=0
        if hasattr(z,'block'): h_=min(z.ins*1.05,zf*.4); m=[prism(z.block,0,zf-h_),loft(z.block,zf-h_,c,zf)]
        for q in z.bands:
            if hasattr(z,'dome') or z.m is not None and len(z.bands)==1 and not q.ext and z.m.sum()<.12*q.m.sum() and q.zl is not None and round_enough(q.m|z.m):      # 두 밝기로만 그린 둥근 꼭대기: 뿔이 아니라 둥근 지붕
                qc=k.cs(q.m if z.m is None else q.m|z.m); qc=Q.union2([d.hull() for d in qc.decompose()]) if round_enough(q.m if z.m is None else q.m|z.m) else qc; zl=q.zl*s; L_=[(0,0),(.42,.1),(.72,.28),(.92,.55),(1.,.82)] if max(len(p) for p in qc.to_polygons())>10 else [(0,0),(1.,.72)]; m=[prism(qc,0,zl)]+[loft(S.grow(qc,-i0*q.w),zl+h0*(zf-zl),S.grow(qc,-i1*q.w),zl+h1*(zf-zl)) for (h0,i0),(h1,i1) in zip(L_,L_[1:]) if not S.grow(qc,-i1*q.w).is_empty()]; continue
            qc=k.cs((z.m|q.m)) if z.m is not None else S.grow(k.cs(q.m)+c,.02)
            zl=(q.zl*s if q.zl is not None else 0.)
            if q.ext: zl=max(zf-max(q.w,.5),zf*.3)
            dz=zf-zl
            if dz<.05: m.append(prism(qc,0,zf)); continue
            if getattr(z,'ridge',False) and dz>1.5*q.w: zr=zf-q.w*.95; m.append(prism(S.grow(qc,-.12)+c,0,zr)); m.append(loft(S.grow(qc,-.12)+c,zr,c,zf))        # 능선: 벽 위의 지붕면
            else: m+=[prism(qc,0,zl),loft(qc,zl,c,zf)]
            if not q.ext: tall=max(tall,dz)
        m=S.union(m)^tile; L_=Zs.index(z) if z in Zs else -1
        if m.is_empty(): continue
        body.append(m); parts.append((z,c,zf,m,tall))
    lay={}
    for q,h in (cuts or {}).values(): lay.setdefault(round(float(h),3),[]).append(q)       # 비탈 위에 따로 얹힌 납작한 조각: 정해진 높이에서 윗면이 평평하다
    for h,L in lay.items():
        w=np.any(L,0).reshape(k.H,4,k.W,4).mean((1,3))>.5; w=(k.sym(w) if o.fold==4 and k.H==k.W else w)&o.m
        if w.sum()<6: continue
        c=k.cs(w); zc=(h*hi if h<=1 else h)*s
        if 'hm' not in dir(r): r.hm=topmap(S.union(body),k.W,k.H); r.mid=float(np.median(k.L[o.m&(k.fam==(0 if (k.fam[o.m]==0).mean()>.38 else 99))])) if (k.fam[o.m]==0).mean()>.38 else None
        u=r.hm[dup(w)]; u=u[u>0] if (u>0).any() else np.array([zc]); lo_,hi_=np.percentile(u,8),np.percentile(u,92); dark=r.mid is not None and float(np.median(k.L[w]))<r.mid-.05
        if r.low is not None and u.mean()<r.low+.6: zc=r.low+.16
        elif zc<u.mean(): zc=max(zc,lo_-.7) if dark or lo_<1.5 else lo_+.75*(hi_-lo_)+.15 if hi_-lo_>1 else hi_+.35      # 어두운 조각은 얕은 홈, 밝은 조각은 비탈 위로 나온 받침
        dig=prism(c,zc-.3,99); parts=[(z_,c_,z0,(m_-dig if z0>zc-.3 else m_),t_) for z_,c_,z0,m_,t_ in parts]; z=Zone(); z.flat=True; z.m=w; z.z=zc/s; z.bands=[]; z.cut=True; z.lo0=float(lo_)-.8; parts.append((z,c,zc,prism(c,0,zc)^tile,0)); body=[p[3] for p in parts]
    top_=max([p[3].bounding_box()[5] for p in parts if not p[3].is_empty()]+[.1])
    if top_<.97*H:       # 가장 높다고 읽은 구역이 사라진 건물
        q=(1,1,H/top_); parts=[(z_,c_,z0*q[2],m_.scale(q),t_*q[2]) for z_,c_,z0,m_,t_ in parts]; body=[p[3] for p in parts]; print('   높이 맞춤',n,'%.2f배'%q[2],flush=True)
    B_=S.union(body); parts.sort(key=lambda t:t[2]); met=[]
    fam=np.where(o.m,k.fam,-1); area=np.bincount(np.maximum(fam[o.m],0)); main=0 if area[0]>=.38*o.m.sum() else int(np.argmax(area))
    for i,(z,c,zf,m,tall) in enumerate(parts):
        q=z.m if z.m is not None else z.mask if hasattr(z,'mask') else np.any([b_.m for b_ in z.bands],0); q=q&o.m; w=q&(fam==main); bm=np.any([b_.m for b_ in z.bands],0)&o.m&(fam==main) if z.bands else w; w=w if w.sum()>=.15*q.sum() and w.any() else bm if np.any(bm) else (fam==main)&o.m; w=w if main==0 or z.m is not None else (fam==main)&o.m; col=F.unlab(np.median(o.base[w],0)); L=float(np.median(o.base[w][:,0])); dark=main==0 and L<.45 and zf<.6*H
        low=[p for p in parts[:i]]; hid=[p[3] for p in parts if p[2]>zf+.05 or (hasattr(z,'cut') and p[0] is not z and not hasattr(p[0],'cut'))]; others=S.union(hid) if hid else None
        x=m if others is None else m-others       # 더 높은 부품 속에 묻힌 부분은 덜어 낸다
        if hasattr(z,'cut'): x=x+(m^prism(k.tile(-9),min(z.lo0,zf-.5),zf-.02))       # 덧댄 판은 밑의 몸체 속까지 이어 틈이 보이지 않게 한다
        if x.is_empty(): continue
        up=(0,0,zf*.55+i*.25); cap=tall>2.4 and not getattr(z,'ridge',False) and c.area()>2.
        kw=dict(col=col,rough=.7 if dark else .42 if main==0 else .46,metal=.3 if dark else .75 if main==0 else .5)
        if cap:
            h=min(1.35,.3*tall); ws=max([b_.w for b_ in z.bands if not b_.ext] or [0]); e=.1+ws*h/tall; out=solid(c); void=prism(out,zf-h-1,zf+1)-x; top=(prism(S.grow(out,e),zf-h,zf)-void)^tile
            if others is not None: top=top-others
            bot=x^prism(k.tile(-9),-1,zf-h-.12); r.metal('몸체',bot,up,b=.2,**kw); r.metal('테두리',top,(0,0,up[2]+3.5),b=.22,**kw)
        else: r.metal('몸체',x,up,b=.2 if not dark else .08,**kw)
    B_=flecks(r,k,o,main,fam,[p[0] for p in parts],B_,T_,g_)
    r.glass=bool(F.glass(k.a)[0].any()); r.body=B_; r.fam=fam; r.main=main; r.o=o; r.T=T_; r.g=g_
    import side as SD; SD.skin(r); teams(r); accents(r,k.fam,k.fam!=(1 if False else 0))
def topmap(m,W,H,q=2):
    """위에서 본 몸체의 높이. 원본 한 픽셀에 q칸"""
    V,F_=mesh_of(m); P=V[F_]; n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); T_=P[n[:,2]>1e-4*np.linalg.norm(n,axis=1)]; Z=np.zeros((H*q,W*q)); A=np.stack([(T_[...,0]+W/8)*4*q,(H/8-T_[...,1])*4*q],-1)
    for t,z in zip(A,T_[...,2]):
        x0,y0=np.maximum(np.floor(t.min(0)-.5).astype(int),0); x1,y1=np.ceil(t.max(0)+.5).astype(int); x1,y1=min(x1,W*q),min(y1,H*q)
        if x1<=x0 or y1<=y0: continue
        X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5); a,b,c=t; d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(d)<1e-9: continue
        l1=((b[1]-c[1])*(X-c[0])+(c[0]-b[0])*(Y-c[1]))/d; l2=((c[1]-a[1])*(X-c[0])+(a[0]-c[0])*(Y-c[1]))/d; l3=1-l1-l2; k=(l1>=-1e-6)&(l2>=-1e-6)&(l3>=-1e-6); w=np.s_[y0:y1,x0:x1]; Z[w]=np.where(k,np.maximum(Z[w],l1*z[0]+l2*z[1]+l3*z[2]),Z[w])
    return Z
def corner(k,d,cut):
    a,b=k.W/8-d,k.H/8-d; return S.union2([ccw([(u*a+u*1.,v*b+v*1.),(u*a+u*1.,v*(b-cut)-v*1.),(u*(a-cut)-u*1.,v*b+v*1.)]) for u in(-1,1) for v in(-1,1)]) if hasattr(S,'union2') else Q.union2([ccw([(u*(a+1),v*(b+1)),(u*(a+1),v*(b-cut-1)),(u*(a-cut-1),v*(b+1))]) for u in(-1,1) for v in(-1,1)])
def round_enough(q):
    """덩어리마다 둥글거나 네모에 가까운가(X자, 고리 모양은 아니다)"""
    import cv2
    for i in range(1,ndi.label(q)[1]+1):
        w=ndi.label(q)[0]==i; ys,xs=np.where(w); h=cv2.convexHull(np.stack([xs,ys],1).astype(np.int32)); r=cv2.contourArea(h)+len(xs)**.5*2
        if len(xs)<.8*r or max(np.ptp(xs),np.ptp(ys))>1.7*(min(np.ptp(xs),np.ptp(ys))+1): return False
    return True
def dup(w,q=2): return np.repeat(np.repeat(w,q,0),q,1)
def csq(w,q=2):
    import outline as O; H,W=w.shape; P=O.polys(w,2.2,.45,2.,False); return S.cs([np.stack([(p[:,0]-W/2)/(4*q),(H/2-p[:,1])/(4*q)],1)[::-1] for p in P]) if P else C()
def oldz(n,sh):
    import pickle; c=pickle.load(open(OLD+n+'.pkl','rb')); z=np.where(c[3],c[4]*3,0); q=z.shape[0]//sh[0]; return np.median(z.reshape(sh[0],q,sh[1],q).transpose(0,2,1,3).reshape(sh[0],sh[1],-1),-1)
def flecks(r,k,o,main,fam,Z,B,T_,g_):
    """네 방향에서 밝기가 같으니 평평한데 층으로 읽히지 않은 조각. 둘레보다 밝으면 얇은 덧판, 어두우면 얕은 홈"""
    if k.fold!=4 or k.H!=k.W: return B
    L=k.L; V=np.stack([np.rot90(L,i) for i in range(4)]); ok=np.stack([np.rot90(fam==main,i) for i in range(4)]).all(0)&o.m; neu=ok&(V.max(0)-V.min(0)<.03); flat=[z.m for z in Z if z.flat and z.m is not None]; hm=None
    for c_ in np.unique(k.c[neu]):
        for w in k.comps(even(k,neu&(k.c==c_)),12):
            if ndi.distance_transform_edt(np.pad(w,1)).max()<1.6: continue
            if any((f&w).sum()>.55*(f|w).sum() for f in flat): continue
            ring=ndi.binary_dilation(w,iterations=2)&~w&o.m&(fam==main)
            if ring.sum()<4: continue
            home=max(flat,key=lambda f:(f&w).sum()) if flat else None
            if home is None or (home&w).sum()<.6*w.sum(): continue       # 평평한 면 위에 있는 것만
            rest=home&~w; w=w|(rest&~ndi.binary_opening(rest,np.ones((4,4)))&ndi.binary_dilation(w,np.ones((3,3)),iterations=3)&o.m); rest=home&~w; dl=float(np.median(L[w])-np.median(L[rest])) if rest.sum()>12 else 0.
            if abs(dl)<.035: continue
            if hm is None: hm=topmap(B,k.W,k.H)
            c=k.cs(w); z=float(np.median(hm[dup(w)])); col=F.unlab(np.median(o.base[w],0)); x,y=S.centre(c)
            if dl>0: h_=.15 if getattr(r,'low',None) is not None and z<r.low+.6 else min(T_,.34); r.metal('덧판',prism(c,max(z-1.4,.05),z+h_)-near(B,c),(x*.3,y*.3,z*.55+4),col=col,b=.12)
            else:
                cut=prism(c,z-.28,99)
                for p in r.P: p.m=p.m-cut if p.m.bounding_box()[5]>z-.3 else p.m
                B=B-cut; r.metal('홈 바닥',prism(S.grow(c,.06),z-.6,z-.27),(0,0,z*.5),col=col,b=.04)
    r.P=[p for p in r.P if not p.m.is_empty()]; return B
def solid(c): return Q.solid_of(c)
def pits(x,c,z0,z1):
    """테두리 판에서 파낼 자리: 안쪽 구멍"""
    out=[prism(S.C([p[::-1]]),z0-1,z1+1) for p in S.grow(c,.0).to_polygons() if Q.S_area(p)<0]; return S.union(out) if out else M()
def near(B,c,m=.7): x0,y0,x1,y1=c.bounds(); return B^prism(S.rect(x0-m,y0-m,x1+m,y1+m),-1,99)
def rdp(P,eps):
    if len(P)<3: return P
    a,b=P[0],P[-1]; d=b-a; l=math.hypot(*d); q=np.abs(d[0]*(P[:,1]-a[1])-d[1]*(P[:,0]-a[0]))/max(l,1e-9); i=int(np.argmax(q))
    return np.vstack([rdp(P[:i+1],eps)[:-1],rdp(P[i:],eps)]) if q[i]>eps else np.array([a,b])
def lie(r,w):
    """조각 밑 몸체의 높이표: 칸마다 (x, y, z). 몸체가 없는 자리는 뺀다"""
    if not hasattr(r,'top'): r.top=topmap(r.body,r.k.W,r.k.H)
    ys,xs=np.where(dup(w)); q=2; H_,W_=r.top.shape; z=r.top[ys,xs]; x=(xs+.5-W_/2)/(4*q); y=(H_/2-ys-.5)/(4*q); k=z>.02; return x[k],y[k],z[k]
def across(x,y,z,th,run=False,pc=85):
    """방향 th(도)로 나아가며 본 윗면의 옆모습. run: 바깥에서 안으로 갈수록 내려가지 않게(집게처럼 평평하게 물린다)"""
    s=x*math.cos(math.radians(th))+y*math.sin(math.radians(th)); i=np.floor(s/.125).astype(int); u=np.unique(i); P=[];sp=[]
    for v in u: q=z[i==v]; P.append(((v+.5)*.125,float(np.percentile(q,pc)))); sp.append(float(np.percentile(q,92)-np.percentile(q,8)))
    P=np.array(P)
    if run: P[:,1]=np.maximum.accumulate(P[::-1,1])[::-1]
    return P,float(np.mean(sp))
def under(P,th,t,e=None,L=None,eps=.12):
    """옆모습 P를 두께 t만큼 부풀려 th와 직각 방향으로 길게 뽑은 덩어리(그 아래가 모두 차 있다). e: 바깥벽 자리"""
    P=rdp(P,eps); a,b=P[0],P[-1]; P=np.vstack([[(a[0]-.5,a[1])],P,[(b[0]+.5,b[1])] if e is None else [(e,b[1])]])
    if e is not None: P=P[(P[:,0]<=e+1e-6)]
    poly=np.vstack([[(P[0,0],-1.)],P,[(P[-1,0],-1.)]]); x,y=poly[:,0],poly[:,1]; poly=poly if .5*np.sum(x*np.roll(y,-1)-np.roll(x,-1)*y)>0 else poly[::-1]
    pro=C([poly]).offset(t,MIT,2.5); L=60.; return M.extrude(pro,2*L).transform(np.array([[1,0,0,0],[0,0,-1,L],[0,1,0,0]],float)).rotate((0,0,float(th)))
def runs(w,j):
    """변 j(0 오른쪽, 90도씩)에 닿은 조각이 벽을 넘는 구간들: 벽면 바로 안쪽 픽셀 줄에서 잰다. [가로 시작, 끝], 유닛"""
    q=np.rot90(w,-j); n=q.shape[0]; c=next((c for c in(3,2,1) if q[:,-c].sum()>1),1); L=[]
    for i in np.where(q[:,-c])[0]:
        if L and i==L[-1][1]+1: L[-1][1]=i
        else: L.append([i,i])
    M_=[a for a in L if a[1]>a[0]] or L; return [((n/2-b-1)/4,(n/2-a)/4) for a,b in M_][::-1]
def pad(r,w,c,t,g,eps=None):
    """색 조각 하나를 부품으로: 밑의 몸체까지 속이 찬 덩어리이고, 윗면은 한 방향으로만 꺾인다. 변에 닿은 조각은 벽을 감싸 땅까지 곧은 띠로 내려온다"""
    k=r.k; x,y,z=lie(r,w); H_,W_=w.shape; e=[k.W/8-Q.EDGE,k.H/8-Q.EDGE]; out_=0.; near_=near(r.body,c)       # 윗단 모서리에서 딱 끝난다
    if len(z)<8: return M()
    hit=[bool(w[:,-2:].any()),bool(w[:2].any()),bool(w[:,:2].any()),bool(w[-2:].any())]       # 오른쪽 0도, 위 90도, 왼쪽 180도, 아래 270도
    col=prism(c,0,99); full=r.T+r.g+(t-r.T)
    if any(hit) and w.shape==k.m.shape:
        side=[j for j in range(4) if hit[j]]; out=[]; inn=c^S.rect(-e[0],-e[1],e[0],e[1]); V=((1,0),(0,1),(-1,0),(0,-1))
        for j in side:
            q=np.ones(len(z),bool)
            if len(side)>1:       # 귀퉁이를 돌아가는 조각: 변마다 제 몫만
                d={0:x,1:y,2:-x,3:-y}; q=np.all([d[j]>=d[i]-1e-6 for i in side if i!=j],0)
            if q.sum()<6: continue
            P,_=across(x[q],y[q],z[q],90*j,False); mi=int(np.argmin(P[:-3,1])) if len(P)>6 else 0; dip=len(P)>8 and 3<mi<len(P)-4 and P[:4,1].mean()-P[mi,1]>.8 and P[mi:,1].max()-P[mi,1]>.8
            if not dip: P,_=across(x[q],y[q],z[q],90*j,True)
            E_,O_=e[j%2],e[1-j%2]; m=under(P,90*j,full,E_,eps=eps or (.4 if dip else .2)); R=runs(w,j); rim=float(P[-1,1]); ops=np.rot90(k.al,-j)[:,-2:].all(1); n=len(ops)
            R=[(-O_-out_ if a<-O_+.45 else a,O_+out_ if b>O_-.45 else b) for a,b in R]; strip=Q.union2([S.rect(E_-.3,a,E_+out_,b) for a,b in R])
            m=m^prism(inn+strip.rotate(90.*j),0,99)
            for (a0,b0),(a1,b1) in zip(R,R[1:]):       # 갈라진 틈은 윗단에만 두고 그 아래는 메운다
                if a1-b0<=max(2.5,.5*(R[-1][1]-R[0][0])) and ops[max(int(n/2-a1*4),0):int(n/2-b0*4)+1].all(): m=m+prism(S.rect(E_-.3,b0-.02,E_+out_,a1+.02).rotate(90.*j),0,max(rim-1.5*full,rim*.4))
            for i in side:      # 다른 변에 더 가까운 쪽은 그 변의 몫
                if i!=j: m=m^prism(S.rect(0,-99,99,99).rotate(math.degrees(math.atan2(V[j][1]-V[i][1],V[j][0]-V[i][0]))),-2,99)
            out.append(m)
        if not out: return M()
        m=S.union(out)
    else:
        rg=np.percentile(z,92)-np.percentile(z,8); flat=lambda:prism(c,0,float(np.percentile(z,90))+t)
        if rg<1.3: m=flat()
        elif k.fold==4 and w.shape==k.m.shape and w.sum()>60 and (np.rot90(w)==w).mean()>.985:       # 가운데를 품은 십자나 고리: 네 방향으로 나눠 저마다 바깥으로 꺾는다
            V=((1,0),(0,1),(-1,0),(0,-1)); d={0:x,1:y,2:-x,3:-y}; L=[]
            for j in range(4):
                q=np.all([d[j]>=d[i]-1e-6 for i in range(4) if i!=j],0)
                if q.sum()<6: continue
                P,_=across(x[q],y[q],z[q],90*j,pc=75); m_=under(P,90*j,t+g)^col
                for i in range(4):
                    if i!=j: m_=m_^prism(S.rect(0,-99,99,99).rotate(math.degrees(math.atan2(V[j][1]-V[i][1],V[j][0]-V[i][0]))),-2,99)
                L.append(m_)
            m=S.union(L) if L else flat()
        else:
            cx,cy=float(np.mean(x)),float(np.mean(y)); ra=math.degrees(math.atan2(cy,cx)); best=None
            ax=(0,) if abs(cx)>1.35*abs(cy) else (90,) if abs(cy)>1.35*abs(cx) else (45,135)       # 가운데에서 바깥으로 향하는 방향으로만 꺾는다
            for th in(ax if max(abs(cx),abs(cy))>1.5 else range(0,180,45)):
                P,sp=across(x,y,z,th); sp+=.02*abs(((th-ra+90)%180)-90)/45
                if best is None or sp<best[0]-1e-6: best=(sp,th,P)
            sp,th,P=best
            i=int(np.argmax(P[:,1])); n=len(P); ridge=rg<3.2 and .2*n<i<.8*n and P[i,1]-max(P[:3,1].mean(),P[-3:,1].mean())>.5       # 벽 마루에 걸터앉은 조각은 윗면이 평평한 덩어리
            if sp>1.1 or ridge: m=flat()
            else: m=under(P,th,t+g)^col
    sd=getattr(r,'side',None)
    if sd and w.shape==k.m.shape: m=m-(prism(k.tile(-9),-3,sd['zc'])-prism(S.grow(sd['N'],-.32) if 'N' in sd else S.grow(sd['O'],-.35),-4,99)); m=m^prism(sd['O'],-3,99)      # 윗단 모서리에서 끝난다(옆면으로 내려가지 않고, 깎인 귀퉁이 밖으로 나가지 않는다)
    m=m-near_; L=[d for d in m.decompose() if d.volume()>.03 and min(np.subtract(d.bounding_box()[3:],d.bounding_box()[:3]))>.05] if not m.is_empty() else []; return S.union(L) if L else M()
def mates(k,L):
    """돌리거나 뒤집으면 겹치는 조각끼리 묶는다: [대표, [(조각, 돌린 횟수, 뒤집음), ...]]"""
    if k.fold!=4 or k.H!=k.W: return [(w,[(w,0,False)]) for w in L]
    D={}; out=[]
    for w in L:
        h=D.get(w.tobytes())
        if h is None:
            i=len(out); out.append((w,[(w,0,False)]))
            for f in(False,True):
                for j in range(4): D.setdefault(np.rot90(w[:,::-1] if f else w,j).tobytes(),(i,j,f))
        else: out[h[0]][1].append((w,h[1],h[2]))
    return out
def tiny(k,w):
    """칸 끝에 난 아주 작은 틈(5픽셀 이하)은 메운다"""
    if w.shape!=k.al.shape: return w
    q=np.pad(w,6,mode='edge'); q=ndi.binary_closing(q,np.ones((1,6)))|ndi.binary_closing(q,np.ones((6,1))); q=q[6:-6,6:-6]&k.al; e=np.zeros_like(w); e[:5]=e[-5:]=True; e[:,:5]=e[:,-5:]=True; f=q&e&~w
    if not f.any(): return w
    lb,n=ndi.label(f); keep=[i for i in range(1,n+1) if (lb==i).sum()<=24]; return w|np.isin(lb,keep) if keep else w
def snip(r,c,thin=.24):
    """조각의 끝이 위 모서리를 아주 조금 넘어 평평한 윗면이나 옆 덩어리에 얇게 걸치면 뾰족한 가시가 생긴다. 얇게 걸친 만큼을 모서리에서 자른다"""
    for _ in range(0 if getattr(r,'nosnip',False) else 3):
        if c.is_empty(): return c
        lo,hi=Q.tops(r.body,c)
        if hi-lo<.9: return c
        q=r.body.slice(hi-.1); o=c^q
        if o.is_empty(): return c
        core=S.grow(o,-thin)
        if not core.is_empty() and S.grow(core,thin).area()>.45*o.area(): return c
        d=c-S.grow(q,.02)
        for w in(.45,.32,.2,.1):       # 모서리를 감싼 띠를 자르면 양쪽에 뿔이 남는다. 띠의 굵기가 견디는 만큼 깎아 끝을 반듯하게 한다
            q=S.grow(S.grow(d,-w),w)
            if q.area()>.84*d.area() and len(q.decompose())==len(d.decompose()): d=q; break
        if d.area()<.7*c.area() or len(d.decompose())!=len(c.decompose()): return c       # 마루를 넘어가는 띠는 끊지 않는다
        c=d
    return c
def pads(r,L,cs_,t,g):
    """짝이 되는 조각들은 하나만 만들어 돌려 쓴다. 밑의 몸체가 짝끼리 다르면 따로 만든다. 반환: [(조각, 윤곽, 입체)]"""
    if not hasattr(r,'top'): r.top=topmap(r.body,r.k.W,r.k.H)
    out=[]; L=[tiny(r.k,w) for w in L]
    for w0,G_ in mates(r.k,L):
        c0=snip(r,cs_(w0))
        if c0.is_empty() or c0.area()<.35: continue
        m0=trim(r,w0,pad(r,w0,c0,t,g))
        for w,j,f in G_:
            if j==0 and not f: out.append((w,c0,m0)); continue
            tp=np.rot90(r.top[:,::-1] if f else r.top,j); q=dup(w); same=w.shape==r.k.m.shape and np.percentile(np.abs(tp[q]-r.top[q]),90)<.5
            if same: tr=lambda s:(s.mirror((1,0)+((0,) if isinstance(s,M) else ())) if f else s); out.append((w,S.turn(tr(c0),j),S.turn(tr(m0),j)))
            else: c=snip(r,cs_(w)); out.append((w,c,trim(r,w,pad(r,w,c,t,g))))
    return out
def ccw(P): p=np.array(P,float); x,y=p[:,0],p[:,1]; return C([p if .5*np.sum(x*np.roll(y,-1)-np.roll(x,-1)*y)>0 else p[::-1]])
def trim(r,w,m):
    """판의 끝이 안쪽 구멍으로 조금 넘어가 구멍 벽을 따라 길게 흘러내린 것을 덜어 낸다"""
    if not hasattr(r,'top'): r.top=topmap(r.body,r.k.W,r.k.H)
    if w.shape!=r.k.m.shape: return m
    R=dup(w); Rd=ndi.binary_dilation(R,iterations=2); med=float(np.median(r.top[R])); lb,_=ndi.label(r.top<med-2.); rim=set(np.unique(np.concatenate([lb[0],lb[-1],lb[:,0],lb[:,-1]])))
    for i in np.unique(lb[Rd]):
        if i==0 or i in rim: continue
        q=lb==i
        if (q&R).sum()<.25*R.sum() and (not (q&R).any() or ndi.distance_transform_edt(np.pad(q&R,1)).max()<=3.1 or r.top[q].max()<.05):      # 구멍 쪽으로 살짝 넘어간 가는 자락만
            c=csq(q)
            if not c.is_empty(): m=m-prism(S.grow(c,.14),-1,med-.8)-prism(S.grow(c,.03),-1,99)
    return m
def even(k,m):
    """네 방향이 같은 건물에서, 계단을 흐린 픽셀 때문에 조금씩 어긋난 조각들을 같은 모양으로 맞춘다"""
    if k.fold!=4 or k.H!=k.W or not m.any(): return m
    for fl in(True,False):
        v=k.sym(m,fl)
        if (v&m).sum()>.9*max(v.sum(),m.sum()): return v
    return m
def teams(r):
    """팀 색으로 물드는 조각(이름-team 그림)도 조각마다 판 하나"""
    k=r.k; r.tm=np.zeros_like(k.m)
    if r.name+'-team' not in kit.reg: return
    t=kit.Kit(r.name+'-team'); r.tm=t.al if t.al.shape==k.m.shape else r.tm
    for w,c,m in pads(r,t.comps(even(t,t.al),6),t.cs,r.T+.04,r.g):
        x,y=S.centre(c); l=max(abs(x),abs(y),.5); lo,hi=Q.tops(r.body,c); v=np.array([x,y])/l if l>1 else np.zeros(2); r.team('팀 색 판',m,(v[0]*5,v[1]*5,2+hi*.6),b=.13)
def accents(r,fam,_):
    """색이 다른 조각마다 판 하나"""
    k=r.k; o=r.o; q=(k.fam!=r.main)&o.m&(k.fam!=-1)&~r.tm
    if r.main==0: q&=k.fam!=1 if False else True
    col=lambda w:F.unlab(np.median(o.base[w],0)); done=[]
    for f in np.unique(k.fam[q]):
        N=[]
        for w in k.comps(even(k,(k.fam==f)&q)&k.al,6): w_=ndi.binary_opening(w,np.ones((2,2))); N.append(w_ if w_.sum()>.7*w.sum() else w)
        for w,c,m in pads(r,N,k.cs,r.T,r.g):
            x,y=S.centre(c); l=max(abs(x),abs(y),.5); lo,hi=Q.tops(r.body,c)
            if hi<=.05: continue
            v=np.array([x,y])/l if l>1 else np.zeros(2); r.paint('색 판',m,col(w),(v[0]*4.5,v[1]*4.5,2+hi*.6),b=.13 if k.W>32 else .1)

# ---- 화물이 드나드는 문이 난 변
FACT=sv.FACT
def doors(n):
    b=n[:-5] if n.endswith('-base') and n not in FACT else n; f=FACT.get(b,{}).get('fields',{}); g=lambda q:f.get(q,'').split(' ')[0]; return g('inRegion'),g('outRegion'),g('sideRegion1')
def sgn_(i): return -1 if i==2 else 1
def chunks(c):
    """위쪽과 아래쪽의 문기둥을 저마다 한 덩어리로(얇은 날과 토막으로 갈라지지 않게)"""
    L=[d for d in c.decompose() if d.area()>.15]; out=[]
    for s in(1,-1):
        q=[d for d in L if S.centre(d)[1]*s>0]
        if q: out.append(Q.union2(q).hull())
    return Q.union2(out) if out else c
def gate(r):
    """원본은 문이 난 변을 덮개 그림(바닥, 화살표, 대각선 기둥 둘)으로 가린다. 그 그림이 덮는 자리만 바닥 높이까지 걷어 내고, 기둥 둘을 벽 끝에 잇댄 문설주로 세운다"""
    k=r.k; W=k.W; in_,out_,side=doors(r.name); B=r.body; tl=k.tile(Q.EDGE); zf=r.low if getattr(r,'low',None) is not None else Q.tops(B,S.disc(0,0,1.5,12))[0]
    if not hasattr(r,'top'): r.top=topmap(r.body,k.W,k.H)
    for i,n in((2,in_),(0,out_)):
        if i==0 and side:      # 벽은 그대로 두고 그쪽에만 두르는 색 판
            g=kit.Kit(side); q=(g.fam!=0)&g.al; cov=S.grow(g.cs(g.fill(g.al)),.1); keep_=[]      # 그쪽 변의 본래 색 조각은 이 층이 덮어 그린다
            for p in r.P:
                if p.name!='색 판': keep_.append(p); continue
                s_=p.m.project(); (keep_.append(p) if s_.area()<1e-6 or (s_^cov).area()<.45*s_.area() else None)
            r.P=keep_; import side as SD; own=((k.fam!=r.main)&(k.fam!=-1)&k.al).sum()>=30; pal=[np.median(g.o.lab[(g.c==c_)&q],0) if hasattr(g.o,'lab') else kit.oklab(np.array([g.pal[c_-1]],float))[0] for c_ in np.unique(g.c[q]) if (g.c==c_)[q].sum()>.08*q.sum()]; ac=SD.accent_col(r) if own else F.unlab(np.mean(pal,0))
            for w in g.comps(q,6):       # 이 층의 그림은 건물보다 작을 수 있으니 가운데에 맞춰 놓는다
                f_=np.zeros_like(k.m); y0,x0=(k.H-g.H)//2,(k.W-g.W)//2; f_[y0:y0+g.H,x0:x0+g.W]=w; c=k.cs(f_); r.paint('방향 표시 판',pad(r,f_,c,r.T+.12,r.g,eps=.45),ac,(5,0,4),b=.13)
            continue
        if not n or n not in kit.reg: continue
        g=kit.Kit(n,fold=1); sx=-1 if i==2 else 1; lum=g.L; al=g.al; mid=(lum[al].min()+lum[al].max())/2; lt=al&(lum>mid); posts=[];arr=[]; raw=lambda q:np.median(g.a[q][:,:3],0)/255.
        for w in g.comps(lt,6): ys,_=np.where(w); (posts if ys.min()<=2 or ys.max()>=g.H-3 else arr).append(w)
        op=g.cs(g.fill(al)); op=op^tl; light,dark=raw(lt),raw(al&~lt); inner=S.rect(-W/8*.6,-W/8*.6,W/8*.6,W/8*.6); strip=op-inner; cut=prism(S.grow(op,.02),zf-.45,99)+prism(S.rect(*sorted((sx*(W/8-Q.EDGE-.02),sx*(W/8+9)))[:1],-g.H/8+1.,sorted((sx*(W/8-Q.EDGE-.02),sx*(W/8+9)))[1],g.H/8-1.),zf+.01,99); P=[]
        for p in r.P:
            b_=p.m.bounding_box()
            if p.name=='받침': P.append(p); continue
            if p.name in('옆면 부속','귀퉁이 기둥','들어간 벽'): p.m=p.m-cut if b_[5]>zf-.45 else p.m; (P.append(p) if not p.m.is_empty() else None); continue
            if p.name in('색 판','팀 색 판'):
                s_=p.m.project()
                if s_.area()>1e-6 and (s_^op).area()>.35*s_.area(): continue
            if b_[5]>zf-.4:
                L=[]
                for d in p.m.decompose():      # 벽에서 떨어져 귀퉁이 안쪽에 따로 선 것(탑)은 자르지 않는다
                    e=d.bounding_box(); cx,cy=abs(e[0]+e[3])/2,abs(e[1]+e[4])/2; L.append(d if max(-e[0],e[3],-e[1],e[4])<W/8-3.2 and abs(cx-cy)<.3*max(cx,cy) and cx>W/8*.35 and e[5]>zf+1.5 else d-cut)
                L=[x for d in L if not d.is_empty() for x in d.decompose() if x.volume()>.02]; p.m=S.union(L) if L else M()
            if not p.m.is_empty(): P.append(p)
        r.P=P; sill=prism(op,zf-.5 if getattr(r,'side',None) else 0,zf)
        if getattr(r,'side',None) and 'N' in r.side:
            lo=strip^S.grow(r.side['N'],-.02); q=[d for d in strip.decompose() if d.area()>1.]; lo_=[d for d in lo.decompose() if d.area()>1.]
            if len(q)==1 and len(lo_)==1: sill=sill+(loft(lo_[0],zf-1.2,q[0],zf-.49)^prism(tl,-1,99))       # 바닥 끝을 받치는 비탈
        r.metal('문 바닥',sill,(sx*5,0,0),col=dark,b=0.,rough=.6,metal=.5)
        for w in posts:
            c=g.cs(w)^tl; ring=(S.grow(c,1.3)-S.grow(c,.1)-S.grow(op,.05))^tl; X,Y=np.meshgrid((np.arange(r.top.shape[1])+.5-r.top.shape[1]/2)/8,(r.top.shape[0]/2-np.arange(r.top.shape[0])-.5)/8); q=inside(ring,np.stack([X.ravel(),Y.ravel()],1)).reshape(X.shape) if not ring.is_empty() else np.zeros_like(X,bool); u=r.top[q]; u=u[u>zf+.3]; zp=float(np.percentile(u,72)) if len(u)>8 else zf+2.5; zp=min(max(zp,zf+1.6),r.H-.1); ch=min(.6,.3*(zp-zf)); x,y=S.centre(c)
            r.metal('문기둥',prism(c,zf-.05,zp-ch)+loft(c,zp-ch,S.grow(c,-ch*.85),zp),(sx*2,np.sign(y)*2,2),col=F.unlab(np.median(k.o.base[(k.fam==r.main)&k.al],0)),b=.2)
        for w in arr: r.metal('화살표',plate(g.cs(w)^k.tile(.1),zf-.3,zf+.2),(sx*3,0,3),col=light,b=.1)
# ---- 벽 위에 걸친 뼈대
import json,pickle
FRAMES=json.load(open(kit._B+'/frames.json')); OLD=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/cache_old/'
def frame(r):
    """가운데가 높고 귀퉁이로 내려가는 뼈대. 높이는 이전 판의 값을 쓰고, 귀퉁이에서 땅까지 다리를 세운다"""
    k=r.k; c=pickle.load(open(OLD+r.name+'.pkl','rb')); m,z=c[3],c[4]*3; H_,W_=m.shape; X,Y=np.meshgrid((np.arange(W_)+.5)/16-W_/32,H_/32-(np.arange(H_)+.5)/16); d=np.maximum(np.abs(X),np.abs(Y)); R=W_/32; zt=float(np.percentile(z[m],97)); far_=m&(np.abs(X)+np.abs(Y)>1.55*R); corner=far_.sum()>30; zc=float(np.median(z[far_])) if corner else zt
    hi=m&(z>zt-.22*max(zt-zc,1.)); r0=min(float(np.percentile(d[hi],85)),R*.8) if hi.any() else R*.5; zc=min(zc,zt); th=1.15; oc=lambda a:S.rect(-a,-a,a,a) ; roof=lambda up:(loft(oc(R*1.35),zc-(zt-zc)*.35/max(1-r0/R,.2)*0-(zt-zc)*(.35*R)/max(R-r0,.5)+up,oc(r0),zt+up) if zt-zc>.3 else M())+prism(oc(r0 if zt-zc>.3 else R*1.35),-20,zt+up)+prism(oc(R*1.35),-20,zc-(zt-zc)*(.35*R)/max(R-r0,.5)+up+.001)
    four=k.o.fold==4 and k.H==k.W; cc=k.cs(k.sym(k.al) if four else k.al); lim=prism(k.tile(.04),-1,99); shell=roof(0)-roof(-th); gray=k.al&(k.fam==0); one=gray.sum()<.05*k.al.sum(); body=(prism(cc,-1,99)^shell)^lim; col=F.unlab(np.median(k.o.base[k.al if one else gray],0)); extra=[]
    if four and not one:      # 돌린 자리 네 곳의 밝기를 견주어 비탈이 향한 쪽을 안다
        L=np.where(gray,k.L,np.nan); V=np.stack([np.rot90(L,i) for i in range(4)]); ok=np.isfinite(V).all(0); V=np.where(ok,V,0); a_,b_=(V[0]-V[2])/2,(V[1]-V[3])/2; A=np.hypot(a_,b_); PX_,PY=np.meshgrid(np.arange(k.W)+.5-k.W/2,k.H/2-np.arange(k.H)-.5); rr=np.maximum(np.hypot(PX_,PY),1); out=((a_-b_)*PX_+(a_+b_)*PY)/np.maximum(A,1e-6)/rr/1.4142
        inn=k.sym(ok&(A>.03)&(out<-.35)); inn=ndi.binary_opening(inn,np.ones((2,2)))
        for w in k.comps(inn,30):      # 안쪽을 향한 비탈
            ci=k.cs(w); wd=2*ndi.distance_transform_edt(np.pad(w,1)).max()/4; dz=min(.75*wd,.95); O=S.grow(cc-S.grow(ci,.02),.0); near_=S.grow(ci,.6)^cc; body=body-(prism(S.grow(ci,.03)^cc,-1,99)^(roof(9)-roof(-dz-.02)) if False else (prism(ci^cc,-1,99)^(roof(9)-roof(-dz)))); body=body+((loft(near_,zt-dz,near_-ci,zt)^prism(cc,-1,99))^lim)
        neu=ok&(V.max(0)-V.min(0)<.03); mainL=float(np.median(k.L[gray]))
        for c_ in np.unique(k.c[neu]):
            for w in k.comps(neu&(k.c==c_),12):
                if ndi.distance_transform_edt(np.pad(w,1)).max()<1.6: continue
                ring=ndi.binary_dilation(w,iterations=2)&~w; open_=(~k.al[ring]).mean()>.12 or w[0].any() or w[-1].any() or w[:,0].any() or w[:,-1].any(); tone=float(np.median(k.L[w])); nb=k.L[ring&k.al]; extra.append((w,open_,tone<mainL-.08,F.unlab(np.median(k.o.base[w],0))))
    if corner:
        cr=S.rect(-99,-99,99,99)-Q.pp(*[(s*4*(2*R-2.5),0) if a else (0,s*4*(2*R-2.5)) for a,s in((1,1),(0,1),(1,-1),(0,-1))]); body=body+((prism(cc^cr,0,99)^roof(0))^lim); dl=(2*R-2.5)/1.41421; gus=[]
        for x_,y_ in((1,1),(-1,1),(-1,-1),(1,-1)):       # 보와 다리가 만나는 자리 밑의 삼각 보강재(위에서는 보에 가려진다)
            u_=np.array([x_,y_])/1.41421; v_=np.array([-y_,x_])/1.41421; L_=min(4.2,.45*dl); gus.append(M.hull_points(np.array([[*(u_*a+v_*w),z] for a,z in((dl+.2,zc-th-min(L_*1.0,zc*.36)),(dl-L_,zc-th+.2),(dl-L_,zc+9.),(dl+.2,zc+9.)) for w in(-.7,.7)])))
        gus=(union(gus)^prism(S.grow(cc,-.05),-1,99)^roof(-th+.05))-body
    pieces=[]
    for w,open_,dark,cl in extra:
        c_=k.cs(w); x,y=S.centre(c_)
        if open_: c_=S.grow(c_,.16); pieces.append(('이음 띠',(prism(c_,-1,99)^(roof(.24)-roof(-th-.2)))^lim,cl,(x*.35,y*.35,4),.13))
        elif dark: body=body-(prism(S.grow(c_,.04),-1,99)^(roof(9)-roof(-.4))); pieces.append(('안쪽 판',(prism(S.grow(c_,-.03),-1,99)^(roof(-.22)-roof(-.42)))^lim,cl,(0,0,6),.08))
        else: body=body-(prism(S.grow(c_,.03),-1,99)^(roof(9)-roof(-.2))); pieces.append(('덧판',(prism(c_,-1,99)^(roof(.26)-roof(-.22)))^lim,cl,(x*.2,y*.2,4.5),.13))
    (r.paint if False else r.metal)('뼈대',body,(0,0,2),col=col,b=.2)
    if corner and not gus.is_empty(): r.metal('보강재',gus,(0,0,0),col=np.clip(np.array(col)*.75,0,1),b=.1)
    for nm,m_,cl,up,b_ in pieces: r.metal(nm,m_,up,col=cl,b=b_)
    if one: return
    for w in k.comps(even(k,(k.fam!=0)&k.al),6): c_=S.grow(k.cs(w),.1); x,y=S.centre(c_); r.paint('색 띠',(prism(c_,-1,99)^(roof(.2)-roof(-th-.18)))^lim,F.unlab(np.median(k.o.base[w],0)),(x*.4,y*.4,4),b=.13)
