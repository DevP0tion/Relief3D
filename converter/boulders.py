"""바위 그림(오른쪽 위에서 빛을 받은 세 단계 명암)을 둥근 바위로 만든다. 윤곽과 색, 작은 홈은 원본에서 읽고, 둥근 정도는 정한 값이다."""
import sys,os,json,pickle,warnings; warnings.filterwarnings('ignore')
import numpy as np, cv2, scipy.ndimage as ndi, fine as F
from test3d import get
UP,PX=F.UP,F.PX
def rock(n):
    a=get(n); H,W=a.shape[:2]; m=a[...,3]>127; T,pal,prgb,cnt=F.tones(a[...,:3],m); L=T[...,0]; lab,k=ndi.label(m,np.ones((3,3)))
    M=cv2.GaussianBlur(cv2.resize(np.pad(m,4).astype(np.float32),None,fx=UP,fy=UP,interpolation=cv2.INTER_CUBIC),(0,0),UP*.7)[4*UP:-4*UP,4*UP:-4*UP]>.5; lu,ku=ndi.label(M); zt=np.zeros(M.shape)
    for i in range(1,ku+1):
        q=lu==i
        if q.sum()<40: M[q]=False; continue
        d=cv2.distanceTransform(np.pad(q,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]/UP; R=d.max(); t=np.clip(d/(R*.86),0,1); h=np.sqrt(1-(1-t)**2); zt=np.where(q,h*R/PX*.42+.05,zt)      # 반지름의 0.42배(게임에서는 3배로 키운다)
    zt=np.where(M,cv2.GaussianBlur(zt.astype(np.float32),(0,0),UP*.9),0); med=np.median(L[m]); vals,c=np.unique(np.round(L[m],2),return_counts=True); big=vals[c>.08*m.sum()]; mid=big[np.argmin(np.abs(big-(big.min()+big.max())/2))]
    edge=m&~ndi.binary_erosion(m,iterations=2)
    for sg in(-1,1):          # 테두리에 닿지 않는 작은 얼룩: 홈과 혹
        s=m&((L-mid)*sg>.02); l,c_=ndi.label(s)
        for i in range(1,c_+1):
            q=l==i
            if q.sum()<4 or q.sum()>.09*m.sum() or (q&edge).any(): continue
            b=cv2.GaussianBlur(cv2.resize(q.astype(np.float32),(W*UP,H*UP),interpolation=cv2.INTER_CUBIC),(0,0),UP*.8); zt+=np.where(M,b*sg*.2,0)
    gy,gx=np.gradient(zt); nn=np.dstack([-gx*UP*PX,gy*UP*PX,np.ones_like(zt)]); nn/=np.linalg.norm(nn,axis=-1,keepdims=True)
    mc=np.median(T[m&(np.abs(L-mid)<.02)],0); base=np.where((np.hypot(T[...,1]-mc[1],T[...,2]-mc[2])<.09)[...,None],mc+np.array([1,0,0])*(L-mid)[...,None]*.12,T); pal={}
    rgb=np.array([[F.unlab(v) for v in r] for r in base]); rgb=cv2.resize(rgb.astype(np.float32),(W*UP,H*UP),interpolation=cv2.INTER_NEAREST); mm=np.repeat(np.repeat(m,UP,0),UP,1); rgb=cv2.GaussianBlur(F.fill(rgb,mm),(0,0),UP*.6)
    ao=np.clip(.45+zt/max(zt.max(),1e-3)*.75,0,1); ice='ice' in n; t1=np.dstack([rgb,np.zeros(zt.shape)]); t2=np.dstack([nn[...,0]*.5+.5,nn[...,1]*.5+.5,np.full(zt.shape,.25 if ice else .82),ao]); t1,t2=[(np.clip(q,0,1)*255).round().astype(np.uint8) for q in(t1,t2)]
    # 메시: 격자. 윤곽 밖으로 나간 점은 가장 가까운 윤곽으로 옮긴다
    st=3.; X=np.arange(0,W+st,st); Y=np.arange(0,H+st,st); P=np.pad(M,2); iy,ix=ndi.distance_transform_edt(~P,return_distances=False,return_indices=True); V={}
    def v(i,j):
        if (i,j) not in V:
            x,y=min(X[i],W),min(Y[j],H); px,py=int(np.clip(x*UP,0,W*UP))+2,int(np.clip(y*UP,0,H*UP))+2; px,py=min(px,P.shape[1]-1),min(py,P.shape[0]-1); inside=P[py,px]
            if not inside: x,y=(ix[py,px]-2+.5)/UP,(iy[py,px]-2+.5)/UP
            z=float(zt[min(int(y*UP),H*UP-1),min(int(x*UP),W*UP-1)]) if inside else 0.; d=np.array([x,y]); V[(i,j)]=(x,y,z if inside else 0.,x,y,1.,0,0,1.)
        return V[(i,j)]
    out=[]
    for j in range(len(Y)-1):
        for i in range(len(X)-1):
            c=M[int(Y[j]*UP):int(Y[j+1]*UP),int(X[i]*UP):int(X[i+1]*UP)]
            if not c.any(): continue
            q=[v(i,j),v(i+1,j),v(i+1,j+1),v(i,j+1)]
            for a_,b_,c_ in((0,2,1),(0,3,2)) if (i+j)%2 else((0,3,1),(1,3,2)):
                t=[q[a_],q[b_],q[c_]]
                if max(p[2] for p in t)<=0 or not P[int(sum(p[1] for p in t)/3*UP)+2,int(sum(p[0] for p in t)/3*UP)+2]: continue      # 떨어진 바위 사이
                if abs((t[1][0]-t[0][0])*(t[2][1]-t[0][1])-(t[2][0]-t[0][0])*(t[1][1]-t[0][1]))>.05: out+=t
    return np.array(out,np.float32).reshape(-1,3,9),t1,t2,M,zt.astype(np.float32),None,(0,0),1
if __name__=='__main__':
    for n in json.load(open('boulders.json')): r=rock(n); pickle.dump(r,open(f'cachew/{n}.pkl','wb'),4)
    print('바위',len(json.load(open('boulders.json'))),'삼각형',len(r[0]),'높이',r[4].max())
