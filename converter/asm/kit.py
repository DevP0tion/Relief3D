"""건물 하나의 원본 그림을 색 구역별 층으로 나누고, 각 구역의 윤곽을 부품 재료로 내준다. 픽셀 좌표는 왼쪽 위가 0,0"""
import sys,os; _B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))); sys.path.insert(0,_B)
import numpy as np, cv2, math
from scipy import ndimage as ndi
_c=os.getcwd(); os.chdir(_B)
import fine as F
from test3d import get,reg
os.chdir(_c)
import outline as O, forge as S
from forge import C,M
from relief import oklab
PX=4.
def classes(a,m):
    """원본의 실제 팔레트 색만 남긴다. 2x2로 뭉친 곳이 없는 색은 계단을 부드럽게 하려고 섞은 색이므로 둘레의 가까운 색으로 되돌린다"""
    code=(a[...,0].astype(int)<<16)|(a[...,1].astype(int)<<8)|a[...,2]; code=np.where(m,code,-1); u,n=np.unique(code[m],return_counts=True); main=[]
    for c,k in sorted(zip(u,n),key=lambda t:-t[1]):
        q=code==c; b=(q[:-1,:-1]&q[1:,:-1]&q[:-1,1:]&q[1:,1:]).sum()
        if b>=(2 if k<60 else 5) or k>=.02*m.sum(): main.append(int(c))
    rgb=lambda c:np.array([(c>>16)&255,(c>>8)&255,c&255],float); keep=[]
    for c in main:
        if all(np.abs(rgb(c)-rgb(d)).max()>6.5 for d in keep): keep.append(c)
    P=np.array([rgb(c) for c in keep]) if keep else np.zeros((1,3)); X=a[...,:3].astype(float); d=np.abs(X[:,:,None]-P[None,None]).max(-1); near=np.argmin(d,-1); ok=(d.min(-1)<=6.5)&m; out=np.where(ok,near,-1)
    ys,xs=np.where(m&~ok); H,W=m.shape
    for r in(1,2,3):
        for y,x in zip(ys,xs):
            if out[y,x]>=0: continue
            y0,y1,x0,x1=max(y-r,0),min(y+r+1,H),max(x-r,0),min(x+r+1,W); w=out[y0:y1,x0:x1]; k=ok[y0:y1,x0:x1]&m[y0:y1,x0:x1]
            if not k.any(): continue
            c=np.unique(w[k]); out[y,x]=c[np.argmin(np.abs(P[c]-X[y,x]).max(-1))]
    out=np.where(m&(out<0),near,out); return np.where(m,out+1,0),[tuple(int(v) for v in p) for p in P]
class Kit:
    def __init__(k,name,rgba=None,fold=None):
        k.name=name; a=get(name) if rgba is None else rgba; k.a=a; F.STEPONLY=F.JOIN=False; F.FOLD=fold; o=F.build(a); F.merge(o); F.FOLD=None; k.o=o; k.al=a[...,3]>127; k.H,k.W=o.m.shape; k.m=o.m; k.R=o.R; k.fold=fold or o.fold; k.c,k.pal=classes(a,a[...,3]>127)
        L=oklab(np.array(k.pal,float)); fm=F.family(L).astype(int)
        if k.fold in(2,4) and (k.fold==2 or k.H==k.W):       # 돌린 자리에 서로 나타나는 강조색은 한 재료의 밝은 면과 어두운 면이다
            n=len(k.pal)+1; J=np.zeros((n,n))
            for i in((1,2,3) if k.fold==4 else (2,)): np.add.at(J,(k.c.ravel(),np.rot90(k.c,i).ravel()),1)
            cnt=np.bincount(k.c.ravel(),minlength=n)
            for a_ in range(1,n):
                for b_ in range(a_+1,n):
                    if fm[a_-1]>1 and fm[b_-1]>1 and J[a_,b_]>.3*min(cnt[a_],cnt[b_]): fm[fm==fm[b_-1]]=fm[a_-1]
            for a_ in range(1,n):      # 거의 흰색이라 회색으로 읽힌 밝은 면도 짝을 보고 강조색에 넣는다
                if fm[a_-1]!=0 or cnt[a_]<12: continue
                q=[(max(np.where(k.c==a_,np.rot90(k.c,i)==b_,False).sum() for i in((1,2,3) if k.fold==4 else (2,))),b_) for b_ in range(1,n) if fm[b_-1]>1]
                if q and max(q)[0]>.6*cnt[a_] and max(q)[0]>.5*cnt[max(q)[1]]: fm[a_-1]=fm[max(q)[1]-1]
        k.fams=[int(v) for v in fm]; k.fam=np.where(k.c>0,np.append(fm,0)[k.c-1],-1); k.L=np.where(k.c>0,np.append(L[:,0],0)[k.c-1],0)
    # 구역 고르기(픽셀 마스크)
    def at(k,x,y): return k.c==k.c[int(y),int(x)]
    def hexs(k,*hx):
        """원본 색으로 고르기"""
        q=np.zeros_like(k.m)
        for h in hx:
            c=np.array([int(h[i:i+2],16) for i in(0,2,4)]); i=int(np.argmin([np.abs(np.array(p)-c).max() for p in k.pal])); q|=k.c==i+1
        return q
    def piece(k,x,y,q=None):
        """그 픽셀이 든, 같은 색 계열로 이어진 조각(떨어져 있으면 다른 조각)"""
        q=(k.fam==k.fam[int(y),int(x)]) if q is None else q; c,_=ndi.label(q); return c==c[int(y),int(x)] if q[int(y),int(x)] else np.zeros_like(q)
    def mid(k,*hx):
        """밝은 면과 어두운 면의 가운데 색"""
        return F.unlab(oklab(np.array([[int(h[i:i+2],16) for i in(0,2,4)] for h in hx],float)).mean(0))
    def family(k,x,y):
        """그 픽셀과 같은 계열의 색 전부"""
        return k.fam==k.fam[int(y),int(x)]
    def comp(k,x,y):
        """그 픽셀이 든, 같은 색 하나로 이어진 조각"""
        return k.piece(x,y,k.at(x,y))
    def tone(k,*xy):
        """명암으로 나눈 구역(평면이나 경사 띠)"""
        q=np.zeros_like(k.m)
        for x,y in xy: q|=k.R==k.R[int(y),int(x)]
        return q
    def orb(k,q):
        if k.fold==4 and k.H==k.W: return q|np.rot90(q)|np.rot90(q,2)|np.rot90(q,3)
        if k.fold==2: return q|q[::-1,::-1]
        return q
    def sym(k,q,flip=True):
        """돌린 자리의 짝까지 모아, 명암 때문에 생긴 비대칭을 다수결로 고른다"""
        q=k.orb(q)
        if k.fold==4 and k.H==k.W: v=[np.rot90(p,i) for i in range(4) for p in((q,q[:,::-1]) if flip else (q,))]
        elif k.fold==2: v=[q,q[::-1,::-1]]+([q[:,::-1],q[::-1]] if flip else [])
        else: return q
        return sum(p.astype(int) for p in v)*2>=len(v)
    def comps(k,q,least=4): c,n=ndi.label(q); return [c==i for i in range(1,n+1) if (c==i).sum()>=least]
    def fill(k,q): return ndi.binary_fill_holes(q)
    def box(k,x0,y0,x1,y1): q=np.zeros_like(k.m); q[int(y0):int(y1),int(x0):int(x1)]=True; return q
    # 윤곽(유닛, 가운데가 0,0, 위쪽이 +y)
    def cs(k,q,round_=2.2,d=0.,minarea=2.,circ=True):
        P=O.polys(q,round_,.45,minarea,circ); c=S.cs([np.stack([(p[:,0]-k.W/2)/PX,(k.H/2-p[:,1])/PX],1)[::-1] for p in P]) if P else C(); return S.grow(c,d) if d else c
    def tile(k,d=0.): return S.rect(-k.W/8+d,-k.H/8+d,k.W/8-d,k.H/8-d)
    def rgb(k,*hx): return np.array([int(hx[0][i:i+2],16) for i in(0,2,4)])/255. if isinstance(hx[0],str) else np.array(k.pal[k.c[int(hx[1]),int(hx[0])]-1])/255.
    def show(k,step=1):
        s='.0123456789abcdefghijk'; print(k.name,k.W,k.H,'대칭',k.fold); print('  '.join(f'{s[i+1]}={"%02x%02x%02x"%p}({int((k.c==i+1).sum())},계열{k.fams[i]})' for i,p in enumerate(k.pal)))
        for y in range(0,k.H,step): print('%3d '%y+''.join(s[v] for v in k.c[y,::step]))
