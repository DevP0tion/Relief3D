"""공장 위에 걸친 뼈대(-top 그림)를 만든다. 원본은 네 모서리에서 가운데로 올라가는 들보와 고리다:
빛(오른쪽 위)을 향한 들보는 통째로 밝고 반대쪽은 어둡고, 옆으로 놓인 들보는 반씩 갈라진다 = 바깥으로 기운 들보 + 가운데 능선.
기운 방향을 이어 붙여 높이를 구하고, 확정된 전체 높이에 맞춘다"""
import sys,os,json,pickle,numpy as np,cv2
from scipy import ndimage as ndi
import scipy.sparse as sps, scipy.sparse.linalg as sl
import fine as F, shape as G
from test3d import get,reg
UP,PX=F.UP,F.PX; TX=UP*PX; SLAB=1.15
def surface(o,s=1.):
    """기운 방향(8방향)에서 높이를 적분한다. 단위: 유닛"""
    m=o.m; H,W=m.shape; idx=-np.ones((H,W),int); n=m.sum(); idx[m]=np.arange(n); I,J,V,B=[],[],[],[]; k=0; gx,gy=o.gd[...,0],-o.gd[...,1]
    for a,b,g in((idx[:,:-1],idx[:,1:],-(gx[:,:-1]+gx[:,1:])/2),(idx[:-1],idx[1:],-(gy[:-1]+gy[1:])/2)):
        q=(a>=0)&(b>=0); c=q.sum(); r=np.arange(k,k+c); I+=[r,r]; J+=[b[q],a[q]]; V+=[np.ones(c),-np.ones(c)]; B.append(g[q]*s/PX); k+=c
    A=sps.csr_matrix((np.concatenate(V),(np.concatenate(I),np.concatenate(J))),shape=(k,n)); b=np.concatenate(B); z=sl.spsolve((A.T@A+sps.eye(n)*1e-7).tocsc(),A.T@b); Z=np.zeros((H,W)); Z[m]=z
    cc,c=ndi.label(m,np.ones((3,3))); yy,xx=np.mgrid[0:H,0:W]; far=np.maximum(abs(xx+.5-W/2)/(W/2),abs(yy+.5-H/2)/(H/2))
    for i in range(1,c+1): q=cc==i; e=q&(far>=far[q].max()-.03); Z[q]-=np.median(Z[e])
    return Z
HULL={'factory-top-3':'ground-factory','factory-top-5':'multiplicative-reconstructor'}; LEG=.9; SINK=1.2      # LEG: 벽을 타고 내려오는 다리의 두께, SINK: 들보 밑면이 벽 꼭대기보다 낮게 앉는 정도(유닛)
def hull(n):
    """뼈대가 걸치는 몸통의 높이(유닛). 다리가 벽을 따라 내려오게 하려면 필요하다"""
    b=HULL.get(n,n[:-4]); f=f'cache/{b}-base.pkl'; return pickle.load(open(f if os.path.exists(f) else f'cache/{b}.pkl','rb'))[4].astype(float)*3
def shell(z):
    """밖에서 가운데로 가며 만난 가장 높은 곳: 벽 바깥 비탈에서는 벽 높이 그대로, 벽 꼭대기를 지나면 꼭대기 높이"""
    h,w=z.shape; n=1536; r=int(np.hypot(h,w)/2)+2; a=np.arange(n)*2*np.pi/n; k=np.arange(r)[::-1]; X=(w/2-.5+np.cos(a)[:,None]*k).astype(np.float32); Y=(h/2-.5+np.sin(a)[:,None]*k).astype(np.float32); q=np.maximum.accumulate(cv2.remap(z.astype(np.float32),X,Y,cv2.INTER_LINEAR,borderValue=0),1)[:,::-1]
    yy,xx=np.mgrid[0:h,0:w]; d=np.hypot(xx+.5-w/2,yy+.5-h/2); t=(np.arctan2(yy+.5-h/2,xx+.5-w/2)%(2*np.pi))*n/(2*np.pi); f=lambda v:cv2.remap(np.vstack([v,v[:1]]),d.astype(np.float32),t.astype(np.float32),cv2.INTER_LINEAR).astype(float); return f(q),f(q/np.maximum(q[:,:1],1e-6))<.93      # 둘째 값: 벽 바깥 비탈인 곳
def legs(Zt,M,z):
    """벽 밖으로 나간 들보 끝은 벽을 타고 땅까지 내려오는 다리로 본다: 원본에서 들보가 네 귀퉁이 끝까지 닿아 있다. 높이는 땅에서 잰 값으로 바꾼다"""
    top=float(z.max()); Zo,out=shell(z); A=Zt+top-SINK; gy,gx=np.gradient(cv2.GaussianBlur(Zo.astype(np.float32),(0,0),3).astype(float)); q=(Zo>.2*top)&(Zo<.8*top); s=float(np.median(np.hypot(gx,gy)[q]))*TX; off=LEG*np.hypot(1,s)
    L=(Zo+off<A)&M&out; cc,n=ndi.label(L); lab=np.zeros(M.shape,int); k=0; yy,xx=np.mgrid[0:M.shape[0],0:M.shape[1]]
    for i in range(1,n+1):
        e=cc==i
        if e.sum()<120: continue
        k+=1; lab[e]=k; X=np.stack([xx[e],yy[e],np.ones(e.sum())],1); c=np.linalg.lstsq(X.T@X+np.diag([1e-3,1e-3,1e-6]),X.T@(Zo[e]+off),rcond=None)[0]; A[e]=np.clip(X@c,.3,A[e])
    return A,lab,Zo,out
def frame(rgba,rise,spec=None,under=None):
    F.FOLD=4; F.STEPONLY=F.JOIN=False; o=F.build(rgba); m=o.m; Z=surface(o); Z=np.mean([np.rot90(Z,k) for k in range(4)],0) if all((np.rot90(m,k)==m).mean()>.985 for k in range(4)) else Z
    f=rise/max(np.percentile(Z[m],97),.3); o.minc=6; o.csig=.8; cu,cols,fm=G.paint(o); ang=np.where(o.lb>=1000,o.lb-999,0); lab=np.zeros(m.shape,int); k=0
    for v in np.unique(ang[m]):
        cc,n=ndi.label((ang==v)&m); lab[cc>0]=cc[cc>0]+k; k+=n
    lab=F.cleanup(lab,m,8); o.U=U=F.upscale(lab,m); h,w=U.shape; M=U>0; Zt=np.zeros((h,w)); S=np.zeros((h,w),int); yy,xx=np.mgrid[0:h,0:w]; X,Y=(xx+.5)/UP,(yy+.5)/UP; base=SLAB+.35
    for r in np.unique(lab[m]):
        q=lab==r; ys,xs=np.where(q); A=np.stack([xs+.5,ys+.5,np.ones(len(xs))],1); p=np.linalg.lstsq(A.T@A+np.diag([1e-3,1e-3,1e-6]),A.T@(Z[q]*f),rcond=None)[0]; e=U==r; Zt[e]=np.clip(p[0]*X[e]+p[1]*Y[e]+p[2],Z[q].min()*f-.15,Z[q].max()*f+.15)+base; S[e]=1 if ang[q].any() and np.median(ang[q])>0 else 0
    body=0 if (fm[cu][M]==0).mean()>.3 else -1; mask=(fm[cu]!=body)&M if body==0 else np.zeros_like(M); P=np.zeros((h,w),int); cc,n=ndi.label(mask)
    for i in range(1,n+1):
        q=cc==i
        if q.sum()<40: continue
        P[q]=i; Zt[q]+=.24
    J=np.zeros((h,w),int); low=SLAB
    if under is not None and under.shape!=(h,w): y,x=(under.shape[0]-h)//2,(under.shape[1]-w)//2; under=under[y:y+h,x:x+w]      # 몸통보다 작은 그림은 가운데에 놓인다
    if under is not None: Zt,J,Zo,out=legs(Zt,M,under); ix=lambda p:(min(max(int(p[1]),0),h-1),min(max(int(p[0]),0),w-1)); low=lambda p,z:max(min(z-SLAB,Zo[ix(p)]-.4),0.) if out[ix(p)] else z-SLAB
    o.body=body; code=((U*8+S)*(n+1)+P)*(J.max()+1)+J; code[~M]=0; comp=np.zeros((h,w),int); k=0
    for v in np.unique(code[M]): c2,j=ndi.label(code==v); comp[c2>0]=c2[c2>0]+k; k+=j
    sz=np.bincount(comp.ravel(),minlength=k+1); bad=(sz[comp]<30)&M
    if bad.any(): ii=ndi.distance_transform_edt(bad|~M,return_distances=False,return_indices=True); comp=np.where(bad,comp[ii[0],ii[1]],comp); Zt=np.where(bad,Zt[ii[0],ii[1]],Zt); P=np.where(bad,P[ii[0],ii[1]],P)
    o.facet=o.cut=np.zeros((h,w),int); o.H=rise; o.new={}
    return G.skin(o,Zt,P,comp,S,cu,cols,fm,{**G.DEF,'slab':low})
