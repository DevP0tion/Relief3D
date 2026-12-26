"""지형 벽 그림을 정밀 변환한다. 벽은 오른쪽 위에서 빛을 받은 세 단계 명암(밝은 비탈, 평지, 어두운 비탈)으로 그려져 있으므로,
빛 방향의 기울기로 읽어 높이를 되살린다(포아송 풀이). 색은 평지 색만 남긴다."""
import sys,os,re,pickle,warnings; warnings.filterwarnings('ignore')
import numpy as np, cv2, scipy.sparse as sp, scipy.sparse.linalg as sl, scipy.ndimage as ndi, fine as F
from test3d import get,reg
UP,PX=F.UP,F.PX
def solve(gx,gy,m,open_):
    """기울기 (gx, gy)에 가장 가까운 높이. 가장자리는 0에 가깝게"""
    H,W=m.shape; n=H*W; idx=np.arange(n).reshape(H,W); I=[];J=[];V=[];b=[]; r=0
    def add(a,c,w,t):
        nonlocal r; k=a.size; rr=np.arange(r,r+k); I.extend([rr,rr]); J.extend([a.ravel(),c.ravel()]); V.extend([np.full(k,-w),np.full(k,w)]); b.append(w*t.ravel()); r+=k
    add(idx[:,:-1],idx[:,1:],1.,(gx[:,:-1]+gx[:,1:])/2); add(idx[:-1],idx[1:],1.,(gy[:-1]+gy[1:])/2)
    e=np.zeros((H,W),bool); e[0]=e[-1]=True; e[:,0]=e[:,-1]=True; e|=~m; k=idx[e]; w=.9; rr=np.arange(r,r+k.size); I.append(rr); J.append(k); V.append(np.full(k.size,w)); b.append(np.zeros(k.size)); r+=k.size
    k=idx.ravel(); w=.012; rr=np.arange(r,r+k.size); I.append(rr); J.append(k); V.append(np.full(k.size,w)); b.append(np.full(k.size,w*1.6)); r+=k.size
    A=sp.csr_matrix((np.concatenate(V),(np.concatenate(I),np.concatenate(J))),shape=(r,n)); return sl.spsolve((A.T@A).tocsc(),A.T@np.concatenate(b)).reshape(H,W)
def wall(n):
    a=get(n); H,W=a.shape[:2]; m=a[...,3]>127; q,_=F.quantize(a) ; T,pal,prgb,cnt=F.tones(q[...,:3],m); L=T[...,0]
    metal=n.startswith(('dark-metal','metal-wall')); 
    fam=F.family(T) if T.ndim==3 else None; vals,c=np.unique(np.round(L[m],3),return_counts=True); big=vals[c>.02*m.sum()]
    # 비탈의 세기: 밝기 순위를 -1..1로. 가운데 단계가 평지
    lo,hi=big.min(),big.max(); mid=big[len(big)//2] if len(big)%2 else big[np.argmin(np.abs(big-(lo+hi)/2))]
    s=np.where(L>mid+.012,np.clip((L-mid)/max(hi-mid,.02),0,1),np.where(L<mid-.012,-np.clip((mid-L)/max(mid-lo,.02),0,1),0.)); s[~m]=0
    big_=cv2.resize(s.astype(np.float32),None,fx=UP,fy=UP,interpolation=cv2.INTER_CUBIC); big_=cv2.GaussianBlur(big_,(0,0),UP*.55); M=cv2.resize(m.astype(np.uint8),None,fx=UP,fy=UP,interpolation=0)>0
    # 풀이는 원본 해상도로, 결과를 부드럽게 확대
    s1=cv2.GaussianBlur(s.astype(np.float32),(0,0),.6); k=.30 if W<=32 else .24; dx,dy=.7071,-.7071                          # 화면 좌표(y 아래), 빛은 오른쪽 위에서
    # 테두리 띠는 가까운 변에 수직으로, 안쪽 얼룩은 빛 방향으로 기운다
    yy,xx=np.mgrid[0:H,0:W]; ex=np.minimum(xx,W-1-xx); ey=np.minimum(yy,H-1-yy); t=np.clip((np.abs(ex-ey))/4.,0,1); near=np.exp(-np.minimum(ex,ey)/5.); nx=np.where(xx<W/2,-1.,1.); ny=np.where(yy<H/2,-1.,1.); w=1/(1+np.exp((ex-ey)/1.6)); vx,vy=nx*w,ny*(1-w); l=np.hypot(vx,vy)+1e-6; vx,vy=vx/l,vy/l
    sg=np.sign(s1); ux=vx*near+dx*sg*(1-near); uy=vy*near+dy*sg*(1-near); mag=np.abs(s1)*k; gx,gy=-ux*mag,-uy*mag
    h=solve(gx,gy,m,None); h=np.where(m,h,0); h=cv2.resize(cv2.GaussianBlur(h.astype(np.float32),(0,0),.45),(W*UP,H*UP),interpolation=cv2.INTER_CUBIC); h=np.maximum(h,0)
    zt=3.2+h*1.7                                              # 밑동 3.2 위에 윗면 굴곡
    if n.startswith('red-diamond'): zt=np.where(M,zt,0)
    gyy,gxx=np.gradient(zt); nn=np.dstack([-gxx*UP*PX,gyy*UP*PX,np.ones_like(zt)]); nn/=np.linalg.norm(nn,axis=-1,keepdims=True)
    # 색: 비탈의 밝고 어두움을 평지 색으로 되돌린다. 색조가 다른 얼룩(포자, 흑연, 불빛)은 그대로
    base=T.copy(); mc=T[m&(np.abs(L-mid)<.012)].mean(0); hue=np.hypot(T[...,1]-mc[1],T[...,2]-mc[2]); same=(hue<.055)|(s!=0)&(hue<.075); base=np.where(same[...,None],mc+np.array([1,0,0])*(L-mid)[...,None]*.18,T)
    rgb=np.zeros((H,W,3)); 
    for y in range(H): rgb[y]=[F.unlab(v) for v in base[y]]
    rgb=cv2.resize(rgb.astype(np.float32),(W*UP,H*UP),interpolation=cv2.INTER_NEAREST); rgb=cv2.GaussianBlur(F.fill(rgb,M),(0,0),UP*.45)
    ao=F.occl(np.where(M,zt,0),M); ice=n.startswith(('ice','red-ice')); rough=np.full(zt.shape,.42 if metal else .30 if ice else .80); mt=np.full(zt.shape,.75 if metal else 0.)
    t1=np.dstack([rgb,mt]); t2=np.dstack([nn[...,0]*.5+.5,nn[...,1]*.5+.5,rough,np.where(M,np.clip(ao,.3,1),0)]); t1,t2=[(np.clip(q,0,1)*255).round().astype(np.uint8) for q in(t1,t2)]
    # 메시: 고른 격자
    C=7 if W<=32 else 12; g=np.linspace(0,W,C+1); Z=lambda x,y:float(zt[min(int(y*UP),H*UP-1),min(int(x*UP),W*UP-1)]); out=[]
    if not m.all():             # 둥근 결정: 윤곽을 따라 부채꼴
        ang=np.linspace(0,2*np.pi,17)[:-1]; D=cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5); ys,xs=np.where(m); cy,cx=ys.mean()+.5,xs.mean()+.5; rr=[]
        for t_ in ang:
            r_=0
            while 0<=int(cy+np.sin(t_)*r_)<H and 0<=int(cx+np.cos(t_)*r_)<W and m[int(cy+np.sin(t_)*r_),int(cx+np.cos(t_)*r_)]: r_+=.25
            rr.append(r_-.2)
        R=[[(cx+np.cos(t_)*r_*f,cy+np.sin(t_)*r_*f) for t_,r_ in zip(ang,rr)] for f in(.35,.7,1.)]
        V=lambda p,z=None,n=(0,0,1.),ao=1.:(p[0],p[1],Z(*p) if z is None else z,p[0],p[1],ao,*n)
        for i in range(16):
            j=(i+1)%16; out+= [V((cx,cy)),V(R[0][j]),V(R[0][i])]
            for a_,b_ in((0,1),(1,2)): out+=[V(R[a_][i]),V(R[a_][j]),V(R[b_][j]),V(R[a_][i]),V(R[b_][j]),V(R[b_][i])]
            p,q_=R[2][i],R[2][j]; t_=(ang[i]+np.pi/16); nr=(np.cos(t_),-np.sin(t_),0.); u=lambda p:(cx+(p[0]-cx)*.9,cy+(p[1]-cy)*.9); mk=lambda p,z,ao:(p[0],p[1],z,*u(p),ao,*nr); out+=[mk(p,0,.45),mk(p,Z(*u(p)),1),mk(q_,Z(*u(q_)),1),mk(p,0,.45),mk(q_,Z(*u(q_)),1),mk(q_,0,.45)]
    else:
        for y in range(C):
            for x in range(C):
                P=[(g[x+i],g[y+j]) for i,j in((0,0),(1,0),(1,1),(0,1))]; v=[(p[0],p[1],Z(*p),p[0],p[1],1.,0,0,1.) for p in P]; k=(0,2,1,0,3,2) if (x<C/2)==(y<C/2) else (0,3,1,1,3,2)
                out+=[v[i] for i in k]
        for i in range(C):
            for (p,q_,nr) in(((g[i],H),(g[i+1],H),(0,-1,0)),((g[i+1],0),(g[i],0),(0,1,0)),((0,g[i]),(0,g[i+1]),(-1,0,0)),((W,g[i+1]),(W,g[i]),(1,0,0))):
                ins=lambda p:(np.clip(p[0]-nr[0]*1.5,0,W),np.clip(p[1]+nr[1]*1.5,0,H)); mk=lambda p,z,ao:(p[0],p[1],z,*ins(p),ao,*nr); out+=[mk(p,0,.45),mk(q_,0,.45),mk(q_,Z(*q_),1.),mk(p,0,.45),mk(q_,Z(*q_),1.),mk(p,Z(*p),1.)]
    return np.array(out,np.float32).reshape(-1,3,9),t1,t2,M,zt.astype(np.float32),None,(0,0),1
if __name__=='__main__':
    B=[l.split('\t')[:2] for l in open('dump/blocks.tsv')]; W=[b for b,c in B if 'StaticWall' in c and 'Tree' not in c and 'pine' not in b]; N=[k for w in W for k in reg if re.match(re.escape(w)+r'(\d*|-large|-\d+)$',k)]; os.makedirs('cachew',exist_ok=True); print(len(N),N[:6])
    for n in N:
        if len(sys.argv)>1 and not re.search(sys.argv[1],n): continue
        r=wall(n); pickle.dump(r,open(f'cachew/{n}.pkl','wb'),4); 
    print('벽',len(os.listdir('cachew')))
