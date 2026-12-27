"""조립한 부품을 그릴 수 있는 모양으로 마무리한다: 모서리 깎기, 안 보이는 면 버리기, 펼치기, 구석 그늘 굽기"""
import numpy as np, math, cv2
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
import forge as S
class Part:
    def __init__(p,name,m,rgb,rough=.42,metal=.75,b=.16,out=(0,0,0),src=None,ghost=False,team=False): p.name,p.m,p.rgb,p.rough,p.metal,p.b,p.out,p.src,p.ghost,p.team=name,m,np.array(rgb,float),rough,metal,b,np.array(out,float),src,ghost,team
def sph(n,seed=0):
    """반구 위의 고른 방향(윗방향 기준, 코사인 분포)"""
    i=np.arange(n)+.5; r=np.sqrt(i/n); a=i*math.pi*(3-math.sqrt(5)); return np.stack([r*np.cos(a),r*np.sin(a),np.sqrt(1-r*r)],1)
def frame(n):
    s=np.where(n[:,2]>=0,1.,-1.); a=-1/(s+n[:,2]); b=n[:,0]*n[:,1]*a; return np.stack([1+s*n[:,0]**2*a,s*b,-s*n[:,0]],1),np.stack([b,s+n[:,1]**2*a,-n[:,1]],1)
GROUND=True
def cast(sc,o,d): return sc.run(o.astype(np.float32),d.astype(np.float32),query='DISTANCE')
def scene(P): s=rtcs.EmbreeScene(); TriangleMesh(s,P.astype(np.float32)); return s
def rays(sc,p,n,k,far,ground=True,rng=None,chunk=24000):
    """점마다 k개의 빛줄기. 반환: 열린 정도(0..1)"""
    D=sph(k); out=np.zeros(len(p)); rng=rng or np.random.default_rng(1)
    for i in range(0,len(p),chunk):
        q,m=p[i:i+chunk],n[i:i+chunk]; a,b=frame(m); th=rng.random(len(q))*2*np.pi; c,s=np.cos(th)[:,None],np.sin(th)[:,None]; a,b=a*c+b*s,b*c-a*s
        d=(D[None,:,0:1]*a[:,None]+D[None,:,1:2]*b[:,None]+D[None,:,2:3]*m[:,None]).reshape(-1,3); o=np.repeat(q+m*.03,k,0); t=np.asarray(cast(sc,o,d)); hit=t<1e6
        v=np.where(hit,np.clip(t/far,0,1)**.7,1.) if far else np.where(hit,0.,1.)
        if ground and GROUND:
            g=(d[:,2]<-1e-4)&(o[:,2]>=0); tg=np.where(g,o[:,2]/np.maximum(-d[:,2],1e-4),1e9); k_=g&(tg<t); v=np.where(k_,(1-.62*np.exp(-tg/2.2)) if far else 0.,v)
        out[i:i+chunk]=v.reshape(len(q),k).mean(1)
    return out
def seen(sc,P,fn,k0,rng=None):
    """바깥에서 조금이라도 보이는 삼각형. 가장 긴 변의 길이에 맞춰 촘촘히 나누어 하나라도 보이면 남긴다"""
    keep=k0.copy(); idx=np.where(k0)[0]; ln=np.max([np.linalg.norm(P[idx,(j+1)%3]-P[idx,j],axis=1) for j in range(3)],0); m=np.clip(np.ceil(ln/.45).astype(int)+1,2,14); Ts=[];ws=[]
    for q_ in np.unique(m):
        g_=np.array([(i+1/3,j+1/3) for i in range(q_) for j in range(q_-i)])/q_; h_=np.where(m==q_)[0]; Ts.append(np.repeat(idx[h_],len(g_))); ws.append(np.tile(np.column_stack([1-g_.sum(1),g_]),(len(h_),1)))
    Ts,ws=np.concatenate(Ts),np.concatenate(ws); q=(P[Ts]*ws[...,None]).sum(1); v=rays(sc,q,fn[Ts],28,0,True,rng); vis=np.zeros(len(P)); np.maximum.at(vis,Ts,v); return keep&(vis>.0)
def creep(sc,P,fn,keep,k0,pi,rng,k=56,times=4):
    """보이는 삼각형과 맞닿은 면은 맞닿은 변을 따라 더 촘촘히 살핀다. 좁은 틈으로만 보이는 면을 버려 속이 비쳐 보이는 일을 막는다"""
    _,I=np.unique(np.round(P.reshape(-1,3)*4000).astype(np.int64),axis=0,return_inverse=True); I=I.reshape(-1,3).astype(np.int64); N_=int(I.max())+1; n=len(P); T=np.tile(np.arange(n),3); J=np.repeat(np.arange(3),n); a,b=I[T,J],I[T,(J+1)%3]; key=(np.minimum(a,b)*N_+np.maximum(a,b))*(int(pi.max())+1)+pi[T]; S_=np.array([.04,.14,.27,.4,.5,.6,.73,.86,.96]); done=np.zeros(len(T),bool); keep=keep.copy()
    for _ in range(times):
        e=np.where(~done&k0[T]&~keep[T]&np.isin(key,np.unique(key[keep[T]])))[0]
        if not len(e): break
        done[e]=True; t,j=T[e],J[e]; A,B,C_=P[t,j],P[t,(j+1)%3],P[t,(j+2)%3]; ab=B-A; l=np.maximum(np.linalg.norm(ab,axis=1),1e-9); h=np.linalg.norm(np.cross(ab,C_-A),axis=1)/l; off=np.minimum(.05/np.maximum(h,1e-6),.33)[:,None,None]; q=(A[:,None]*(1-S_[None,:,None])+B[:,None]*S_[None,:,None])*(1-off)+C_[:,None]*off; v=rays(sc,q.reshape(-1,3),np.repeat(fn[t],len(S_),0),k,0,True,rng).reshape(-1,len(S_)).max(1); new=t[v>0]
        if not len(new): break
        keep[new]=True
    return keep
def raster(uv,size,grow=1.):
    """펼친 삼각형을 텍셀에 칠한다. 반환: 텍셀마다 (삼각형 번호, 무게중심 좌표)"""
    H,W=size; tid=np.full((H,W),-1,int); bc=np.zeros((H,W,3)); best=np.full((H,W),1e9)
    for i,t in enumerate(uv):
        x0,y0=np.floor(t.min(0)-grow-.5).astype(int); x1,y1=np.ceil(t.max(0)+grow+.5).astype(int); x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,W),min(y1,H)
        if x1<=x0 or y1<=y0: continue
        X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5); a,b,c=t; d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(d)<1e-9: continue
        l1=((b[1]-c[1])*(X-c[0])+(c[0]-b[0])*(Y-c[1]))/d; l2=((c[1]-a[1])*(X-c[0])+(a[0]-c[0])*(Y-c[1]))/d; l=np.stack([l1,l2,1-l1-l2],-1); ins=l.min(-1)>=-1e-6
        q=np.clip(l,0,None); q/=q.sum(-1,keepdims=True); px=q@t; e=np.where(ins,0.,np.hypot(px[...,0]-X,px[...,1]-Y)); s=np.s_[y0:y1,x0:x1]; k=(e<best[s]-1e-9)&(e<=grow); best[s]=np.where(k,e,best[s]); tid[s]=np.where(k,i,tid[s]); bc[s]=np.where(k[...,None],q,bc[s])
    return tid,bc
SW=6
def swatches(parts,W):
    keys=[]; ix=[]
    for p in parts:
        k=(tuple(np.round(p.rgb,3)),p.rough,p.metal,bool(p.team))
        if k not in keys: keys.append(k)
        ix.append(keys.index(k))
    n=W//SW; return keys,np.array(ix),n,-(-len(keys)//n)*SW
def cell(i,n,H): return np.stack([(i%n)*SW+SW/2,H-SW*(1+i//n)+SW/2],-1)
def flat_rects(P,fn,tri,cid):
    """보이는 평면마다 가장 작은 네모를 씌운다. 반환: [(삼각형 번호들, 원점, 가로축, 세로축, 가로, 세로)]"""
    out=[]; o=np.argsort(cid,kind='stable'); c=cid[o]; cut=np.flatnonzero(np.diff(c))+1
    for g in np.split(tri[o],cut):
        q=P[g].reshape(-1,3); n=fn[g[0]]; ax=np.cross(n,[0,0,1.]) if abs(n[2])<.9 else np.array([1.,0,0]); ax=ax-n*(ax@n); ax/=np.linalg.norm(ax); ay=np.cross(n,ax); o0=q[0]; uv=np.stack([(q-o0)@ax,(q-o0)@ay],1); (cx,cy),(w,h),a=cv2.minAreaRect(uv.astype(np.float32)); a=math.radians(a); d1=ax*math.cos(a)+ay*math.sin(a); d2=-ax*math.sin(a)+ay*math.cos(a)
        if w<h: w,h,d1,d2=h,w,d2,-d1
        m=o0+ax*cx+ay*cy; out.append((g,m-d1*w/2-d2*h/2,d1,d2,max(w,1e-6),max(h,1e-6)))
    return out
def shelf(nx,ny,W):
    """높이가 같은 것끼리 줄지어 놓는다. 반환: 자리와 쓴 높이"""
    o=np.lexsort((-nx,-ny)); X=np.zeros(len(nx),int); Y=np.zeros(len(nx),int); x=y=0; row=int(ny[o[0]]) if len(o) else 0
    for i in o.tolist():
        if x+nx[i]>W: y+=row; x=0; row=int(ny[i])
        X[i],Y[i]=x,y; x+=int(nx[i])
    return X,Y,y+row
def nearest(p,T):
    """평면 위의 점마다 삼각형 무리에서 가장 가까운 점(안에 있으면 그 점)"""
    best=np.full(len(p),1e18); out=p.copy()
    for t in T:
        a,b,c=t; n=np.cross(b-a,c-a); l=n@n
        if l<1e-16: continue
        ins=np.ones(len(p),bool); D=np.full(len(p),1e18); Q=p.copy()
        for u,v in((a,b),(b,c),(c,a)):
            e=v-u; ins&=np.cross(np.broadcast_to(e,p.shape),p-u)@n>=-1e-9*l; s=np.clip((p-u)@e/max(e@e,1e-16),0,1); q=u+s[:,None]*e; d=((p-q)**2).sum(1); k=d<D; D[k]=d[k]; Q[k]=q[k]
        D[ins]=0.; Q[ins]=p[ins]; m=(a+b+c)/3; r=math.sqrt(math.sqrt(l)); Q=Q+(m-Q)*min(.05/max(r,.05),.3); k=D<best-1e-12; best[k]=D[k]; out[k]=Q[k]
    return out
def dress(parts,size,far=9.,k=72,seed=3,verbose=False,cull=True,tpu=None,explode=0.):
    """평면마다 네모 한 칸을 받아 구석 그늘을 굽는다. 꼭짓점을 칸의 가운데에 맞춰 놓으므로 이웃 칸의 그늘이 번지지 않는다. 깎은 모서리는 맞닿은 평면의 가장자리 값을 쓴다"""
    from scipy import ndimage as ndi; import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
    keys,six,sn,foot=swatches(parts,size[1]); rng=np.random.default_rng(seed); P=[];N=[];pi=[]; gk=[]; lk=[]
    for i,p in enumerate(parts):
        s=S.bevel(p.m,p.b); P.append(s.P+p.out*explode); N.append(s.N); pi.append(np.full(len(s.P),i)); gk.append(s.k); l=np.array(s.link,np.int64).reshape(-1,3,2); lk.append(l[...,0]*(1<<21)+l[...,1]+i*(1<<43))
    P,N,pi,gk,lk=map(np.concatenate,(P,N,pi,gk,lk)); solid=np.array([not p.ghost for p in parts])[pi]; sc=scene(P[solid]); fn=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); ar=np.linalg.norm(fn,axis=1); fn/=np.maximum(ar,1e-12)[:,None]; k0=ar>2e-6
    if cull:
        keep=creep(sc,P,fn,seen(sc,P,fn,k0,rng),k0,pi,rng)
        keep&=~((P[...,2].max(1)<.02)&(fn[:,2]<-.5)&GROUND); P,N,pi,gk,fn,ar,lk=[x[keep] for x in(P,N,pi,gk,fn,ar,lk)]
    H,W=size[0]-foot,size[1]; n=len(P); F0=np.where(gk==0)[0]; code,inv=np.unique(lk[F0],return_inverse=True); inv=inv.reshape(-1,3); nc=len(code); a=np.concatenate([inv[:,0],inv[:,1]]); b=np.concatenate([inv[:,1],inv[:,2]]); lab=cc(sp.coo_matrix((np.ones(len(a)),(a,b)),shape=(nc,nc)),directed=False)[1]; R=flat_rects(P,fn,F0,lab[inv[:,0]]) if len(F0) else []
    # 빌려 쓸 평면이 버려진 깎은 모서리는 한 칸씩 따로 받는다
    st=np.where(gk!=0)[0]; pos=np.searchsorted(code,lk[st]).clip(0,max(nc-1,0)); ok=(code[pos]==lk[st]).all(1) if nc else np.zeros(len(st),bool); alone=st[~ok]; w,h=np.array([r[4] for r in R]+[0.]*len(alone)),np.array([r[5] for r in R]+[0.]*len(alone))
    def lay(tp):
        nx=np.where(w*tp>.7,np.ceil(w*tp).astype(int)+1,1); ny=np.where(h*tp>.7,np.ceil(h*tp).astype(int)+1,1); nx=np.minimum(nx,W); return nx,ny,*shelf(nx,ny,W)
    lo,hi=.05,tpu or 6.; L=lay(hi)
    if L[4]>H:
        for _ in range(12):
            t=math.sqrt(lo*hi); q=lay(t)
            if q[4]<=H: lo,L=t,q
            else: hi=t
        tp=lo
        if L[4]>H: L=lay(lo)
    else: tp=hi
    nx,ny,X,Y,used=L; H+=foot; cu=np.zeros((nc,2)); UV=np.zeros((n,3,2)); pp_,nn_,at=[],[],[]; ch=np.full((H,W),-1)
    for i,(g,o0,d1,d2,ww,hh) in enumerate(R):
        q=P[g].reshape(-1,3)-o0; u=X[i]+.5+(np.clip(q@d1/ww,0,1)*(nx[i]-1)); v=Y[i]+.5+(np.clip(q@d2/hh,0,1)*(ny[i]-1)); UV[g]=np.stack([u,v],1).reshape(-1,3,2); s_=np.linspace(0,1,nx[i]) if nx[i]>1 else np.array([.5]); r_=np.linspace(0,1,ny[i]) if ny[i]>1 else np.array([.5]); A,B=np.meshgrid(s_*ww,r_*hh); pt=o0+A.reshape(-1,1)*d1+B.reshape(-1,1)*d2; pp_.append(nearest(pt,P[g])); nn_.append(np.repeat(fn[g[:1]],len(pt),0)); yy,xx=np.meshgrid(np.arange(ny[i])+Y[i],np.arange(nx[i])+X[i],indexing='ij'); at.append(np.stack([yy.ravel(),xx.ravel()],1)); ch[Y[i]:Y[i]+ny[i],X[i]:X[i]+nx[i]]=i
    cu[inv.reshape(-1)]=UV[F0].reshape(-1,2); UV[st[ok]]=cu[pos[ok]]; m0=len(R)
    for j,t in enumerate(alone): i=m0+j; UV[t]=[X[i]+.5,Y[i]+.5]; pp_.append(P[t].mean(0)[None]+fn[t][None]*.01); nn_.append(fn[t][None]); at.append(np.array([[Y[i],X[i]]])); ch[Y[i],X[i]]=i
    if verbose: print('  면',n,'넓이 %.0f'%(ar.sum()/2),'네모',m0,'낱칸',len(alone),'촘촘함 %.2f'%tp,'채움 %.2f'%((nx*ny).sum()/(W*(H-foot))))
    pp_,nn_,at=map(np.concatenate,(pp_,nn_,at)); v=rays(sc,pp_,nn_,k,far,True,rng); ao=np.zeros((H,W)); m=ch>=0; ao[at[:,0],at[:,1]]=v; bad=np.zeros((H,W),bool); bad[at[:,0],at[:,1]]=v<.02; ao=fillin(ao,ch,m,bad); ao=soft(ao,ch,m)
    # 거칠기와 팀 색 표시는 칸마다 그 부품의 값으로, sky는 위에서 비추는 덧그림이 닿는 정도
    own=np.array([pi[r[0][0]] for r in R]+[pi[t] for t in alone],int); ip=own[np.maximum(ch,0)] if len(own) else np.zeros((H,W),int); ro=np.where(m,np.array([p.rough for p in parts])[ip],.5); tm=np.where(m,np.array([float(p.team) for p in parts])[ip],0.); sky=np.zeros((H,W)); sky[at[:,0],at[:,1]]=under_sky(sc,pp_,nn_)
    rgb=np.zeros((H,W,3)); mt=np.zeros((H,W)); ao=np.where(m,ao,1.); o=S.Skin()
    for i,(c,r_,m_,t_) in enumerate(keys): x,y=(i%sn)*SW,H-SW*(1+i//sn); s_=np.s_[y:y+SW,x:x+SW]; rgb[s_]=c; ro[s_]=r_; mt[s_]=m_; ao[s_]=1.; tm[s_]=t_
    o.P,o.N,o.uv,o.part,o.fn=P,N,UV,pi,fn; o.ao,o.rgb,o.rough,o.metal,o.mask=ao,rgb,ro,mt,m; o.team=tm; o.sky=sky; o.parts=parts; o.tpu=tp; o.six=six; o.sn=sn; o.sw=six[pi]; return o
def under_sky(sc,p,n):
    """바로 위에서 비추는 덧그림(발열, 액체 출력 표시 등)이 닿는 자리면 1. 처마 밑처럼 위가 막힌 자리와 바깥을 보는 곧은 벽은 0"""
    o=p+n*.04+np.array([0,0,.03]); up=np.asarray(cast(sc,o,np.tile([0.,0,1],(len(p),1))))>=1e6; h=n.copy(); h[:,2]=0; l=np.linalg.norm(h,axis=1); i=np.where((n[:,2]<.35)&(l>.5))[0]; w=np.ones(len(p))
    if len(i): d=h[i]/l[i][:,None]; d[:,2]=.04; far=np.asarray(cast(sc,o[i],d))>=1e6; w[i]=np.where(far,np.clip((n[i,2]-.12)/.2,0,1),1.)
    return np.where((n[:,2]>-.2)&up,w,0.)
def fillin(a,ch,m,bad,times=6):
    """다른 부품에 덮인 칸은 같은 평면의 드러난 이웃 칸 값으로 채운다"""
    a=a.copy(); bad=bad.copy()
    for _ in range(times):
        if not bad.any(): break
        s=np.zeros_like(a); w=np.zeros_like(a)
        for dy,dx in((0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)):
            q=np.roll(a,(dy,dx),(0,1)); c=np.roll(ch,(dy,dx),(0,1)); g=np.roll(bad,(dy,dx),(0,1)); ok=(c==ch)&m&~g; s+=np.where(ok,q,0); w+=ok
        k=bad&(w>0); a[k]=(s/np.maximum(w,1))[k]*.92; bad&=~k
    return a
def chartid(fi):
    n=int(fi.max())+1; par=np.arange(n)
    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
    a=np.concatenate([fi[:,0],fi[:,1]]); b=np.concatenate([fi[:,1],fi[:,2]]); return cc(sp.coo_matrix((np.ones(len(a)),(a,b)),shape=(n,n)),directed=False)[1][fi[:,0]]
def despot(a,ch,m,r=3):
    """다른 부품 속에 묻힌 한두 칸 때문에 생기는 검은 점을 둘레의 가운데값으로 바꾼다"""
    n=(2*r+1)**2; S_=np.full((n,)+a.shape,np.nan,np.float32); i=0
    for dy in range(-r,r+1):
        for dx in range(-r,r+1): q=np.roll(a,(dy,dx),(0,1)); c=np.roll(ch,(dy,dx),(0,1)); S_[i]=np.where((c==ch)&m,q,np.nan); i+=1
    import warnings
    with warnings.catch_warnings(): warnings.simplefilter('ignore'); med=np.nanmedian(S_,0)
    dark=(S_<.62*med[None]).sum(0); return np.where(m&(a<.62*med)&(dark<=n*.2),med,a)
def soft(a,ch,m):
    """같은 조각 안에서만 살짝 고른다"""
    s=np.zeros_like(a); w=np.zeros_like(a)
    for dy in(-1,0,1):
        for dx in(-1,0,1):
            k=(2-abs(dx))*(2-abs(dy)); q=np.roll(a,(dy,dx),(0,1)); c=np.roll(ch,(dy,dx),(0,1)); ok=(c==ch)&m; s+=np.where(ok,q*k,0); w+=np.where(ok,k,0)
    return np.where(w>0,s/np.maximum(w,1e-9),a)
def textures(o):
    """그림 두 장: 색과 금속 정도 / 팀 색을 입히는 부품인지, 덧그림이 닿는 정도, 거칠기, 구석 그늘"""
    ao=o.ao; t1=np.dstack([o.rgb,o.metal]); t2=np.dstack([o.team,o.sky,o.rough,ao]); return [(np.clip(q,0,1)*255).round().astype(np.uint8) for q in(t1,t2)]
