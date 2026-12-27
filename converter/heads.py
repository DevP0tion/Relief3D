"""포탑 머리(돌아가는 그림)의 재해석.
돌아가는 그림은 빛을 오른쪽에 고정해 그린다: 왼쪽이 어둡고 오른쪽이 밝으면 가운데가 솟은 능선, 거꾸로면 가운데로 파인 홈, 양쪽이 같으면 평평한 판.
 1) 거울 짝(또는 -l/-r 짝)과 견주어 픽셀마다 왼쪽·오른쪽·평평을 읽는다
 2) 이어진 면마다 낮은 가장자리와 높은 가장자리를 찾아 기운 방향을 정하고, 방향이 같은 조각을 평면 하나로 본다
 3) 이웃한 평면이 맞닿은 선에서 만나도록 모든 평면을 한꺼번에 맞춘다(최소제곱). 좌우는 같은 미지수를 쓰므로 정확히 대칭이다
 4) 색이 다른 조각은 몸체 위에 덧댄 덮개로 두께를 준다. 둥근 관은 단면을 몇 면으로 나눈다
사용: heads.py bake [이름 정규식] | heads.py view 출력.png 이름,이름"""
import sys,os,re,json,math,pickle,time,warnings; warnings.filterwarnings('ignore')
import numpy as np, cv2
from scipy import ndimage as ndi
import scipy.sparse as sps, scipy.sparse.linalg as sl
from scipy.spatial import cKDTree
import fine as F, shape as G
from relief import oklab
from test3d import get,reg
UP,PX=F.UP,F.PX; TX=UP*PX
LINE=np.array([[0x40,0x40,0x49],[0x2d,0x2f,0x39],[0x4a,0x4b,0x53],[0x56,0x56,0x66],[0x54,0x54,0x64]])      # 게임이 둘러 주는 외곽선 색
CONF=json.load(open('heads.json')); SPEC=CONF['parts']; ROOM={}      # 부품: (블록, 밑면, 윗면)
def sides(p):
    """표에 적힌 이름 하나가 가리키는 그림들. 좌우 짝은 한 이름으로 적는다"""
    if p.endswith('-arm'): return [p[:-4]+'-right',p[:-4]+'-left']
    return [p] if p in reg else [p+'-r',p+'-l']
for b_,t_ in CONF['blocks'].items():
    for p_,v_ in t_.items():
        if p_ not in('cap','base'):
            for n_ in sides(p_): ROOM[n_]=(b_,*v_)
E8=np.ones((3,3))

def strip(n):
    """게임이 둘러 준 외곽선은 부품이 아니다: 바깥과 이어진 외곽선 색을 지운다. 외곽선 그림이 따로 있는 부품은 그대로 둔다"""
    a=get(n).copy(); al=a[...,3]>127; c=a[...,:3].astype(int); rim=al&ndi.binary_dilation(np.pad(~al,1,constant_values=True),E8)[1:-1,1:-1]
    for l in ([] if n+'-outline' in reg else LINE):
        ol=(np.abs(c-l).max(-1)<=9)&al
        if (ol&rim).sum()<.75*rim.sum(): continue
        cc,n=ndi.label(np.pad(ol|~al,1,constant_values=True),E8); k=(cc==cc[0,0])[1:-1,1:-1]&(ol|~al); a[k]=0; break
    a[a[...,3]<=127]=0; return a
def pure(a):
    """경계에 섞인 중간색을 둘레의 온전한 색으로 되돌린다"""
    m=a[...,3]>127; code=(a[...,0].astype(int)<<16)|(a[...,1].astype(int)<<8)|a[...,2]; code[~m]=-1
    ok=np.zeros(m.shape,bool); H,W=m.shape
    sq=(code[:-1,:-1]==code[1:,:-1])&(code[:-1,:-1]==code[:-1,1:])&(code[:-1,:-1]==code[1:,1:])&m[:-1,:-1]
    for dy in(0,1):
        for dx in(0,1): ok[dy:H-1+dy,dx:W-1+dx]|=sq
    u,c=np.unique(code[ok],return_counts=True); al={v:int((code==v).sum()) for v in u}; u=np.array([v for v,n in zip(u,c) if n>=6 and n>=.5*al[v]]); ok&=np.isin(code,u);      # 게임이 가장자리를 섞어 만든 테두리 색은 온전한 색이 아니다
    lab=lambda v:oklab(np.stack([(v>>16)&255,(v>>8)&255,v&255],-1).reshape(-1,3).astype(int)).reshape(v.shape+(3,))
    near=[]      # 거의 같은 색은 하나로
    cnt=dict(zip(*np.unique(code[ok],return_counts=True)))
    for v in sorted(cnt,key=lambda t:-cnt[t]):
        l=lab(np.array([v]))[0]; j=[w for w,lw in near if np.linalg.norm(l-lw)<.035]
        if j: code[code==v]=j[0]
        else: near.append((v,l))
    L=lab(np.maximum(code,0)); out=code.copy(); R=2
    for y,x in np.argwhere(m&~ok):
        w=(slice(max(y-R,0),y+R+1),slice(max(x-R,0),x+R+1)); k=ok[w]
        if k.any(): c_=code[w][k]; out[y,x]=c_[np.argmin(((L[w][k]-L[y,x])**2).sum(-1))]
    rest=m&~ok&~np.isin(out,[v for v,_ in near])
    if rest.any(): i=ndi.distance_transform_edt(~(m&~rest),return_distances=False,return_indices=True); out[rest]=out[i[0],i[1]][rest]
    return m,out,lab(np.maximum(out,0))
PAIR={'cyclone-barrel-2':('cyclone-barrel-3',True),'cyclone-barrel-3':('cyclone-barrel-2',True)}
def mate(n):
    """명암을 견줄 짝: (이름, 뒤집어 견주는가)"""
    if n in PAIR: return PAIR[n]
    for x,y in(('-l','-r'),('-r','-l'),('-left','-right'),('-right','-left')):
        if n.endswith(x) and n[:-len(x)]+y in reg:
            p=n[:-len(x)]+y; a,b=get(n)[...,3]>127,get(p)[...,3]>127; return p,bool((a==b).mean()<(a==b[:,::-1]).mean())
    return n,True

class Head: pass
def read(n):
    o=Head(); o.name=n; o.m,o.code,o.T=pure(strip(n)); p,fl=mate(n); o.pair,o.flip=p,fl; m2,c2,T2=pure(strip(p)); f=(lambda q:q[:,::-1]) if fl else (lambda q:q); m2,c2,T2=f(m2),f(c2),f(T2); both=o.m&m2; d=np.where(both,o.T[...,0]-T2[...,0],0.); s=np.where(np.abs(d)>.045,np.sign(d),0).astype(int); s[~o.m]=0
    tab={}      # 짝이 없는 픽셀은 같은 색의 다른 픽셀을 따른다
    for v in np.unique(o.code[o.m]):
        k=(o.code==v)&both; w=o.code==v; t,c=np.unique(s[k],return_counts=True) if k.any() else ([0],[1]); s[w&~both]=t[np.argmax(c)]
    s=np.where(o.m,firm(s,o.m),0); o.s=s; b=np.where(both[...,None],(o.T+T2)/2,o.T); par={}
    for v in np.unique(o.code[o.m]):      # 바탕색: 같은 색은 늘 같은 짝의 가운데 색
        for t in(-1,0,1):
            k=(o.code==v)&(s==t)&both
            if k.sum()>3: u,c=np.unique(c2[k],return_counts=True); par[(v,t)]=b[k&(c2==u[np.argmax(c)])].mean(0)
    for (v,t),l in par.items(): b[(o.code==v)&(s==t)]=l
    # 색 조각: 비슷한 색은 한 재질로 묶는다. 0번 = 몸체
    u,inv,c=np.unique((b[o.m]*400).round().astype(int),axis=0,return_inverse=True,return_counts=True); inv=inv.ravel(); u=u/400.; grp=[]; of=np.zeros(len(u),int)
    for i in np.argsort(-c):
        d=[np.hypot((u[i,0]-g[0][0]),2.2*np.hypot(u[i,1]-g[0][1],u[i,2]-g[0][2])) for g in grp]; j=int(np.argmin(d)) if d and min(d)<.085 else len(grp)
        if j==len(grp): grp.append([u[i].copy(),0])
        t=grp[j]; t[0]=(t[0]*t[1]+u[i]*c[i])/(t[1]+c[i]); t[1]+=c[i]; of[i]=j
    chroma=[float(np.hypot(g[0][1],g[0][2])) for g in grp]; area=[g[1] for g in grp]; metal=[i for i in range(len(grp)) if chroma[i]<.035 and g_dark(grp[i][0])]; body=max(metal,key=lambda i:area[i]) if metal and max(area[i] for i in metal)>=.38*sum(area) else int(np.argmax(area))
    od=[body]+[i for i in np.argsort(-np.array(area)) if i!=body]; rk=np.empty(len(grp),int); rk[od]=np.arange(len(grp)); o.cls=np.full(o.m.shape,-1); o.cls[o.m]=rk[of[inv]]; o.pal=[grp[i][0] for i in od]
    o.cls=np.where(o.m,firm(o.cls,o.m),-1)
    for i,l in enumerate(o.pal): b[o.cls==i]=l
    o.base=b; return o
def g_dark(l): return l[0]<.80      # 흰 판은 몸체 금속으로 치지 않는다
def firm(lab,m):
    """두 픽셀 두께가 안 되는 실오라기(경계가 섞인 픽셀)는 이웃의 다수를 따른다"""
    lab=np.where(m,lab,-9)
    for _ in range(3):
        H,W=lab.shape; ok=np.zeros((H,W),bool); q=(lab[:-1,:-1]==lab[1:,:-1])&(lab[:-1,:-1]==lab[:-1,1:])&(lab[:-1,:-1]==lab[1:,1:])
        for dy in(0,1):
            for dx in(0,1): ok[dy:H-1+dy,dx:W-1+dx]|=q
        bad=m&~ok
        if not bad.any(): break
        P=np.pad(lab,1,constant_values=-9); K=np.pad(ok&m,1); nb=np.stack([np.where(K[1+dy:H+1+dy,1+dx:W+1+dx],P[1+dy:H+1+dy,1+dx:W+1+dx],-9) for dy in(-1,0,1) for dx in(-1,0,1) if dy or dx],-1); best=lab.copy(); bc=np.zeros((H,W),int)
        for i in range(8): v=nb[...,i]; c=((nb==v[...,None]).sum(-1))*(v!=-9); k=c>bc; best=np.where(k,v,best); bc=np.maximum(bc,c)
        lab=np.where(bad&(bc>0),best,lab)
    return lab
def material(l):
    """색에서 (거칠기, 금속성): 회색은 금속, 흰색과 원색은 칠한 판"""
    c=np.hypot(l[1],l[2]); return (.45,1.) if c<.035 and l[0]<.80 else (.45,.12)

# ---------------------------------------------------------------- 면 나누기
def comps(lab,m):
    """같은 값으로 이어진 조각마다 번호"""
    out=np.zeros(lab.shape,int); k=0
    for v in np.unique(lab[m]): cc,n=ndi.label((lab==v)&m); out[cc>0]=cc[cc>0]+k; k+=n
    return out,k
def absorb(lab,m,least,skip=()):
    """작거나 한 픽셀 두께인 조각을 이웃에 합친다"""
    for _ in range(4):
        c,k=comps(lab,m); sz=np.bincount(c.ravel(),minlength=k+1); bad=np.zeros(k+1,bool); bad[1:]=sz[1:]<least
        for i in np.where((sz<40)&~bad)[0]:
            if i and not ndi.binary_erosion(np.pad(c==i,1),np.ones((2,2))).any(): bad[i]=True
        b=bad[c]&m
        if not b.any(): break
        i=ndi.distance_transform_edt(b|~m,return_distances=False,return_indices=True); lab=np.where(b,lab[i[0],i[1]],lab)
    return lab
def flip(U,o,f=None):
    """왼쪽 절반을 오른쪽에 거울로 옮긴다"""
    if not o.sym: return U
    c=U.shape[1]//2; L=U[:,:c][:,::-1]; U=U.copy(); U[:,c:]=L if f is None else f(L); return U
DARK=oklab(np.array([(0x2c,0x2d,0x38),(0x56,0x56,0x66),(0x2d,0x2f,0x39),(0x40,0x40,0x49)]))      # 빛이 닿지 않는 속
def width(q):
    """조각의 폭: 가로 줄 길이의 가운데 값과 안에 들어가는 원의 지름 가운데 작은 것"""
    n=q.sum(1); n=n[n>0]; return min(float(np.median(n)),2*float(cv2.distanceTransform(np.pad(q,1).astype(np.uint8),cv2.DIST_L2,5).max()))
def broad(s,m,least,keep=None):
    """큰 형태만 남긴 명암: 폭이 least보다 좁은 조각을 좁은 것부터 뒤집어 둘레에 합친다"""
    s=s.copy()
    for _ in range(400):
        c,k=comps(s+1,m&(s!=0)); w=[(width(c==i),i) for i in range(1,k+1) if keep is None or not (keep&(c==i)).any()]; w=[t for t in w if t[0]<least]; done=False
        for _,i in sorted(w):
            q=c==i; v=s[q][0]; ring=ndi.binary_dilation(q)&m&~q
            if (s[ring]==-v).any(): s[q]=-v; done=True; break
        if not done: break
    return s
def plan(o,sp):
    """4배 지도: o.S 큰 형태의 기운 쪽(-1 왼쪽, 1 오른쪽, 0 평평), o.N 그 위에 거꾸로 칠해진 좁은 조각(-1, 1), o.F 평평한 조각 번호(0 아님), o.pits 속이 파인 조각, o.C 색 계열"""
    m=o.m; s=o.s.copy(); H,W=m.shape; o.sym=o.pair==o.name; half=np.zeros((H,W),bool); half[:,:W//2]=True; fam=absorb(o.cls,m,6)
    lum=np.where(s==0,(o.base[...,0]*25).astype(int),0); key=absorb(np.where(s==0,(fam*100+lum)*4+4,s+2),m,sp.get('least',5)); s=np.where(key==1,-1,np.where(key==3,1,0)); s[~m]=0
    side=half if o.sym else m; size=m.any(0).sum(); least=sp.get('detail',float(np.clip(.075*size,2.5,8.))); S1=broad(np.where(side,s,0),m&side,least)
    for x0,y0,x1,y1,v in sp.get('form',[]): q=np.zeros_like(m); q[int(y0):int(y1),int(x0):int(x1)]=True; q&=side&(S1!=0); S1[q]=v      # 큰 형태를 직접 정한다: [x0,y0,x1,y1,쪽]
    code=np.where(m,np.where(s==0,3+3*4+16*(np.where(key>3,key,0)//4),(s+1)+(S1+1)*4)+1,0); code=code*16+fam*m
    if o.sym: mir=m[:,::-1]&m; r=code[:,::-1]; f8=r%16; r8=r//16-1; r=np.where(r8%16==15,r,(((2-r8%4)+(2-(r8//4)%4)*4)+1)*16+f8); code=np.where(half,code,np.where(mir,r,np.where(m,code,0)))
    if o.sym:      # 거울 짝이 없는 몇 픽셀은 이웃을 따른다
        lone=m&~half&~m[:,::-1]
        if lone.any(): i=ndi.distance_transform_edt(~(m&~lone),return_distances=False,return_indices=True); code[lone]=code[i[0],i[1]][lone]
    U=F.upscale(code,m); L=U[:,:U.shape[1]//2]; 
    if o.sym: r=L[:,::-1]; f8=r%16; r8=r//16-1; U=np.concatenate([L,np.where(r==0,0,np.where(r8%16==15,r,(((2-r8%4)+(2-(r8//4)%4)*4)+1)*16+f8))],1)
    o.U=U; M=U>0; v=U//16-1; fl=M&(v%16==15); s4=np.where(M&~fl,v%4-1,0); o.S=np.where(M&~fl,(v//4)%4-1,0); o.N=np.where(s4!=o.S,s4,0); o.C=np.where(M,U%16,-1); o.F,n=comps(np.where(fl,v,0),fl) if fl.any() else (np.zeros(U.shape,int),0)
    B=np.repeat(np.repeat(o.base,UP,0),UP,1); o.L4=np.repeat(np.repeat(o.T[...,0],UP,0),UP,1); o.pits={r for r in range(1,n+1) if np.sqrt(((DARK-np.median(B[o.F==r],0))**2).sum(1)).min()<.03 and not sp.get('nopit')}; o.nf=n; o.M=M; return o
def notch(o,sp):
    """좁은 조각: 능선 쪽은 바탕면과 이어지고 골 쪽으로 갈수록 파이는 홈. 반환 (번호 지도, 깊이 함수)"""
    N=o.N; h,w=N.shape; lab=np.zeros((h,w),int); fit=[None]; k=0
    for v in(-1,1):
        cc,n=ndi.label(N==v)
        for i in range(1,n+1):
            q=cc==i
            if q.sum()<sp.get('speck',5)*UP*UP: continue
            ys=np.where(q.any(1))[0]; xl=np.array([np.where(q[y])[0][0] for y in ys],float); xr=np.array([np.where(q[y])[0][-1]+1 for y in ys],float); runs=np.array([(np.diff(np.concatenate([[0],q[y].astype(int)]))==1).sum() for y in ys]); wd=np.median(q[ys].sum(1)/runs)/UP
            limb=(runs>1).mean()>.12 or np.percentile(xr-xl,90)>2.4*np.median(q[ys].sum(1)/runs)      # 가지가 갈라진 무늬는 고른 깊이로 새긴다
            k+=1; lab[q]=k; fit.append((0 if limb else v,ys,xl,xr,float(np.clip(sp.get('notch',.11)*wd,.26,sp.get('notchmax',.60)))))
    def cut(j,x,y):
        v,ys,xl,xr,d=fit[j]; x=np.asarray(x,float)
        if v==0: return np.full(x.shape,-.72*d)
        t=np.clip(np.asarray(y)-.5,ys[0],ys[-1]); a,b=np.interp(t,ys,xl),np.interp(t,ys,xr); u=np.clip((x-a)/np.maximum(b-a,1.),0,1); return -d*(u if v>0 else 1-u)
    return lab,cut

# ---------------------------------------------------------------- 높이
def raise_(o,sp,rise):
    """줄마다 명암이 바뀌는 자리의 높이를 정하고 그 사이를 곧게 잇는다.
    바깥으로 내려가 끝나는 가장자리 = 0, 능선 = 바깥 가장자리에서 떨어진 만큼(폭이 넓을수록 높게), 골 = 양옆 벽 가운데 좁은 쪽 폭만큼 파인 깊이"""
    S,Fl,M=o.S,o.F,o.M; h,w=S.shape; q_=sp.get('dome',.5); steep=sp.get('steep',1.1); deep=sp.get('deep',.8); rows=[]; half_=[]
    code=np.where(M,np.where(S!=0,S+2,10+Fl),0)
    for y in range(h):
        c=code[y]; b=np.concatenate([[0],np.where(np.diff(c)!=0)[0]+1,[w]]); R=[(int(c[i]),int(i),int(j)) for i,j in zip(b,b[1:]) if c[i]>0]; seg=[]; cur=[]
        for r in R:
            if cur and cur[-1][2]!=r[1]: seg.append(cur); cur=[]
            cur.append(r)
        if cur: seg.append(cur)
        rows.append(seg)
        for g in seg: half_.append((g[-1][2]-g[0][1])/2)
    sgn=lambda v:v-2 if v<4 else 0; E=None
    def reach(g,x):      # 가로로 가장 가까운, 내려가 끝나는 바깥 가장자리까지
        a=x-g[0][1] if sgn(g[0][0])<0 else 1e4; b=g[-1][2]-x if sgn(g[-1][0])>0 else 1e4; return min(a,b)
    dm=[reach(g,r[2]) for seg in rows for g in seg for r in g[:-1]]; dm=[d for d in dm if d<9e3]; full=sp.get('full',.6)*max(np.percentile(dm,97) if dm else 1.,np.percentile(half_,90)*.5,8.)
    E=lambda d:rise*min(d/full,1.)**q_; zf={}; acc={}
    def crest(g,i,full_=False):      # 토막 g에서 i번째 줄기의 오른쪽 경계 높이. full_이면 (높이, 좁아진 끝에서의 한계)
        a,b=g[i],g[i+1]; x=a[2]; sa,sb=sgn(a[0]),sgn(b[0]); d=reach(g,x); e=E(d)
        if sa<=0 and sb>=0 or sa==0 and sb==0: return (e,2.4*d/TX) if full_ else e
        wa=(a[2]-a[1]) if sa>0 else 1e4; wb=(b[2]-b[1]) if sb<0 else 1e4; w_=max(min(wa,wb)-5,0); v=max(e-min(steep*w_/TX,deep*e),0.); return (v,e-2.4*w_/TX) if full_ else v
    for seg in rows:      # 평평한 조각의 높이는 둘레 경계 높이의 평균
        for g in seg:
            for i in range(len(g)-1):
                for r in(g[i],g[i+1]):
                    if r[0]>=10: t=acc.setdefault(r[0]-10,[]); t.append(crest(g,i))
    lone=[r for r in range(1,o.nf+1) if r not in acc]; Ls={r:float(np.median(o.L4[Fl==r])) for r in lone}; l0,l1=(min(Ls.values()),max(Ls.values())) if Ls else (0,1)
    for r in range(1,o.nf+1): zf[r]=float(np.median(acc[r])) if r in acc else rise*(sp.get('low',.25)+(1-sp.get('low',.25))*(Ls[r]-l0)/(l1-l0)) if l1-l0>.05 else rise*.6
    for r in o.pits: zf[r]=sp.get('pit',-.12)*rise
    # 경계선을 위아래로 이어 모서리로 만든다. 모서리의 높이는 작은 들쭉날쭉을 버리고 곧은 선분 몇 개로 다듬는다
    rim,tip=sp.get('rim',.75),sp.get('tip',.8); J=sp.get('jump',5); edge={}; prev=[]; BD=[]
    for y,seg in enumerate(rows):
        now=[]; bd=[]
        for g in seg:
            L=[]; n=len(g)
            for i in range(n+1):
                lim=0.
                if i==0: s=sgn(g[0][0]); t,x,z=('L' if s<0 else 'H' if s>0 else 'F'),g[0][1],0. if s<=0 else rim*E(g[0][2]-g[0][1]); lim=tip*(g[0][2]-g[0][1])/TX
                elif i==n: s=sgn(g[-1][0]); t,x,z=('L' if s>0 else 'H' if s<0 else 'F'),g[-1][2],0. if s>=0 else rim*E(g[-1][2]-g[-1][1]); lim=tip*(g[-1][2]-g[-1][1])/TX
                else:
                    c,d=g[i-1],g[i]; x=c[2]; fl=[r[0]-10 for r in(c,d) if r[0]>=10 and r[0]-10 not in o.pits]; z,lim=(zf[fl[0]],0.) if fl else crest(g,i-1,True); t='P%d'%fl[0] if fl else 'V' if sgn(c[0])>=0 and sgn(d[0])<=0 else 'R'
                hit=[q for q in prev if q[1]==t and abs(q[0]-x)<=J]; e=min(hit,key=lambda q:abs(q[0]-x))[2] if hit else len(edge)
                if any(q[2]==e for q in now): e=len(edge)
                edge.setdefault(e,[]).append((y,x,z,t,lim)); now.append((x,t,e)); L.append(e)
            bd.append(L)
        prev=now; BD.append(bd)
    EZ={}
    for e,L in edge.items():      # 한 모서리는 한 높이. 끝이 뾰족하게 좁아지는 곳에서만 능선은 내려오고 골은 올라온다
        t=L[0][3]; y=[q[0] for q in L]; z=np.array([q[2] for q in L]); lim=np.array([q[4] for q in L])
        if t in('R','H'): c=np.percentile(z,60); z=np.minimum(c,lim)
        elif t=='V': c=np.percentile(z,40); z=np.maximum(c,lim)
        EZ[e]=dict(zip(y,z))
    cell=np.zeros((h,w),int); info={}; kind={}; k=0; prev=[]
    for y,seg in enumerate(rows):
        now=[]; flat=[(r,BD[y][gi][i],BD[y][gi][i+1],len(g)==2 and g[-1][2]-g[0][1]<=sp.get('tube',22)*UP) for gi,g in enumerate(seg) for i,r in enumerate(g) if r[0]<4]
        for r,el,er,slim in flat:
            ty=(edge[el][0][3],edge[er][0][3],slim); s=sgn(r[0]); a,b=r[1],r[2]; hit=[p for p in prev if p[2]==s and p[0]<b and p[1]>a]; j=0
            if len(hit)==1 and hit[0][4]==ty:
                p=hit[0]; more=sum(1 for q,_,_,_ in flat if sgn(q[0])==s and p[0]<q[2] and p[1]>q[1])
                if more==1 and abs(p[0]-a)<=J and abs(p[1]-b)<=J: j=p[3]
            if not j: k+=1; j=k; info[j]=[]; kind[j]=ty
            cell[y,a:b]=j; info[j].append((y,a,b,EZ[el][y],EZ[er][y])); now.append((a,b,s,j,ty))
        prev=now
    Z=np.zeros((h,w)); fit={}
    for r,z in zf.items(): Z[Fl==r]=z
    for j,L in info.items():      # 양 끝의 둥글어진 줄은 안쪽 가장자리를 곧게 늘려 대신한다
        A=np.array(L,float); n=len(A); t=3 if n>=16 else 2 if n>=9 else 0; wd=A[:,2]-A[:,1]; t0=0 if wd[0]<9 else t; t1=0 if wd[-1]<9 else t; B=A[t0:n-t1]; v=B[:,0]; C=[A[:,0]]      # 뾰족한 끝은 다듬지 않는다
        for c in(1,2,3,4):
            f=np.interp(A[:,0],v,B[:,c])
            if t0+t1 and c<3:
                for idx,ref in((A[:,0]<v[0],slice(0,min(8,len(B)))),(A[:,0]>v[-1],slice(-min(8,len(B)),None))):
                    if idx.any(): p=np.polyfit(v[ref],B[ref,c],1); f[idx]=np.polyval(p,A[idx,0])
            C.append(f)
        fit[j]=C
    o.zf=zf; o.nc=k; lab=np.where(cell>0,cell,np.where(Fl>0,k+Fl,0)); lab[~M]=0
    bv,bh=sp.get('bevel',(.30,.58)); cap=sp.get('bevelcap',7)*UP
    def shape_(j,wd):      # 낮은 가장자리에서 잰 (거리 비율, 높이 비율) 꺾은선
        l,r,slim=kind[j]
        if slim and 'L' in(l,r): return ((0.,0.),(.12,.47),(.45,.84),(1.,1.))
        if 'L' in(l,r) and np.median([b-a for _,a,b,_,_ in info[j]])>=sp.get('bevelmin',6)*UP: return ((0.,0.),(np.minimum(bv,cap/wd),bh),(1.,1.))
        return ((0.,0.),(1.,1.))
    def at(j,x,y,part=False):      # 토막 j의 면을 (x,y)에서 읽는다(배열 가능). part: 꺾은선의 몇 번째 구간인지
        x,y=np.asarray(x,float),np.asarray(y,float)
        if j>k: z=np.full(x.shape,zf[j-k]); return (z,np.zeros(x.shape,int)) if part else z
        C=fit[j]; t=np.clip(y-.5,C[0][0],C[0][-1]); xl,xr,zl,zr=[np.interp(t,C[0],q) for q in C[1:]]; wd=np.maximum(xr-xl,1.); u=np.clip((x-xl)/wd,0,1); lo=kind[j][0]=='L' or kind[j][1]!='L' and C[3].mean()<=C[4].mean(); q=u if lo else 1-u; P=shape_(j,wd); v=np.zeros(x.shape); i=np.zeros(x.shape,int)
        for n in range(len(P)-1):
            (u0,h0),(u1,h1)=P[n],P[n+1]; m_=q>=u0 if n else np.ones(x.shape,bool); v=np.where(m_,h0+(h1-h0)*(q-u0)/np.maximum(u1-u0,1e-6),v); i=np.where(m_,n,i)
        z0,z1=(zl,zr) if lo else (zr,zl); z=z0+(z1-z0)*np.clip(v,0,1); return (z,i) if part else z
    o.at=at
    big=max(M.any(0).sum(),M.any(1).sum())/UP; chip=sp.get('chip',.35*big)*UP*UP; low=sp.get('rows',max(1.8,.028*big))*UP; sg=np.zeros(k+o.nf+1,int)
    for j,L in info.items(): sg[j]=o.S[L[0][0],L[0][1]]
    for _ in range(60):      # 너무 작은 토막은 이웃 면이 이어받는다
        sz=np.bincount(lab.ravel(),minlength=k+o.nf+1); w1=[]
        for j in info:
            if sz[j]==0: continue
            q=np.where((lab==j).any(1))[0]; hgt=len(q); wid=sz[j]/max(hgt,1)
            if sz[j]<chip or hgt<low or wid<5: w1.append((sz[j],j))
        done=False
        for _,j in sorted(w1):
            q=lab==j; best={}
            for dy,dx in((0,1),(0,-1),(1,0),(-1,0)): n=F.shift(lab,dy,dx,0)[q]; v,c=np.unique(n,return_counts=True); [best.__setitem__(int(t),best.get(int(t),0)+int(u)) for t,u in zip(v,c) if t not in(0,j)]
            same={t:c for t,c in best.items() if sg[t]==sg[j] and t<=k}
            if not same: continue
            lab[q]=max(same,key=same.get); done=True; break
        if not done: break
    band=np.zeros((h,w),int)
    for j in np.unique(lab[M]): ys,xs=np.where(lab==j); band[ys,xs]=at(int(j),xs+.5,ys+.5,True)[1]
    if o.sym:      # 오른쪽 절반은 왼쪽 면을 그대로 뒤집어 읽는다: 줄을 잇는 순서 때문에 좌우 높이가 달라지지 않게
        c=w//2; K=k+o.nf+1; L=lab[:,:c][:,::-1]; R=np.where(L>k,L,np.where(L>0,L+K,0)); q=(R>0)&M[:,w-c:]; lab[:,w-c:]=np.where(q,R,lab[:,w-c:]); band[:,w-c:]=np.where(q,band[:,:c][:,::-1],band[:,w-c:])
        def both(j,x,y,part=False,f=at): return f(j-K,w-np.asarray(x,float),y,part) if j>=K else f(j,x,y,part)
        o.at=both
    return lab,band

# ---------------------------------------------------------------- 형태
def build(n,D=None,sp=None):
    D=D or ROOM[n][2]-ROOM[n][1]; sp={**{'edge':.32,'t':.22},**SPEC.get(n,{}),**(sp or {})}; F.STEPONLY=F.JOIN=False; o=read(n); plan(o,sp); wide=np.sqrt(o.m.any(0).sum()*o.m.any(1).sum())/PX; rise=min(D*(1-sp['edge']),sp.get('relief',.62*np.sqrt(wide)))-sp['t']*.5; base=D-rise-sp['t']; lab,band=raise_(o,sp,rise); M=o.M; h,w=M.shape; nl,cut=notch(o,sp)
    o.body=0; mask=(o.C!=0)&M&~np.isin(o.F,list(o.pits)); P=np.zeros((h,w),int); cc,nc=ndi.label(mask)
    for i in range(1,nc+1):
        q=cc==i
        if q.sum()>=40: P[q]=i
    code=((lab*(nl.max()+1)+nl)*(nc+1)+P)*4+band; code[~M]=0; comp,k_=comps(code,M); sz=np.bincount(comp.ravel(),minlength=k_+1); core=np.zeros(k_+1,bool); er=ndi.minimum_filter(comp,3)==ndi.maximum_filter(comp,3); core[np.unique(comp[er])]=True; bad=((sz[comp]<30)|~core[comp]&(sz[comp]<200))&M
    if bad.any(): ii=ndi.distance_transform_edt(bad|~M,return_distances=False,return_indices=True); comp,P,lab,nl=[np.where(bad,q[ii[0],ii[1]],q) for q in(comp,P,lab,nl)]
    own={}; first=np.unique(comp[M],return_index=True); fl=[q[M][first[1]] for q in(lab,nl,P)]
    for i,a_,b_,c_ in zip(first[0],*fl): own[int(i)]=(int(a_),int(b_),int(c_))
    # 좁게 솟은 끝(뿔)은 둘레 면의 높이로 누른다: 폭 3픽셀이 안 되는 봉우리를 깎은 지도를 상한으로 쓴다
    Zb=np.zeros((h,w))
    for j in np.unique(lab[M]): ys,xs=np.where((lab==j)&M); Zb[ys,xs]=o.at(int(j),xs+.5,ys+.5)
    pr=sp.get('prune',6); disc=np.hypot(*np.mgrid[-pr:pr+1,-pr:pr+1])<=pr+.3; lid=ndi.minimum_filter(np.where(M,Zb,1e3),footprint=disc); lid=ndi.maximum_filter(np.where(M,lid,-1e3),footprint=disc); lid=ndi.maximum_filter(np.where(M,lid,-1e3),5)+sp.get('horn',.16)
    def top(p,r):
        a,b,c=own[r]; x,y=np.asarray(p[0],float),np.asarray(p[1],float); z=np.minimum(o.at(a,x,y),lid[np.clip(y.astype(int),0,h-1),np.clip(x.astype(int),0,w-1)])
        return np.minimum(np.maximum(base+z+(cut(b,x,y) if b else 0.),.25),base+rise)+(sp['t'] if c else 0.)
    Zt=np.zeros((h,w)); od=np.argsort(comp[M],kind='stable'); yy,xx=np.where(M); yy,xx=yy[od],xx[od]; cs=np.concatenate([[0],np.cumsum(np.bincount(comp[M])[np.unique(comp[M])])])
    for r,i,j in zip(np.unique(comp[M]),cs,cs[1:]): Zt[yy[i:j],xx[i:j]]=top((xx[i:j]+.5,yy[i:j]+.5),int(r))
    cu=np.where(M,o.C+1,0); cols=np.array([[0,0,0]]+[F.unlab(l) for l in o.pal]); fm=np.arange(-1,len(o.pal)); mat=[(.45,1.)]+[material(l) for l in o.pal]; S=((o.S!=0)&M).astype(int)
    o.facet=o.cut=np.zeros((h,w),int); o.H=D; o.new={}; o.info=lab; return G.skin(o,Zt,P,comp,S,cu,cols,fm,{**G.DEF,'snap':sp.get('snap',.24),'at':top,'mat':mat})

# ---------------------------------------------------------------- 창, 거울, 저장
def window(n,r):
    """액체가 비치는 창: 속이 파인 자리에 유리판을 끼운다. 원본의 흰 줄(-top 그림)은 유리 반사이므로 부품으로 만들지 않는다"""
    o=r[3]; sp=SPEC.get(n,{})
    if not sp.get('glass'): return None
    pit=np.isin(o.F,list(o.pits)); q=ndi.binary_opening(pit[::UP,::UP]|pit[UP-1::UP,UP-1::UP],np.ones((2,2))); a=np.zeros(o.m.shape+(4,),np.uint8); a[...,3]=np.where(o.m&~q,255,0); a[...,:3]=90; cc,k=ndi.label(q)
    for i in range(1,k+1): y,x=np.argwhere(cc==i).mean(0).astype(int); a[y,x]=255      # 창이라는 표시
    t=F.Model(); t.U=np.where(pit,0,o.U); g=F.pane_mesh(a,t,r[4]*3,False,4)
    if g is None: return None
    tri,tex,e=g; tri=tri.copy(); lo=float(np.percentile(r[4][ndi.binary_dilation(pit,iterations=6)&~pit&(o.U>0)]*3,12)); tri[...,2]+=(lo-.12-tri[...,2].mean()); tri[...,2]/=3; return tri.astype(np.float32),tex,lo/3
def turned(tri,t1,t2,W):
    """좌우를 뒤집은 짝"""
    q=tri.copy(); q[...,0]=W-q[...,0]; q[...,3]=W-q[...,3]; q[...,6]*=-1; b=t2[:,::-1].copy(); b[...,0]=255-b[...,0]; return q[:,::-1].copy(),t1[:,::-1].copy(),b
def store(n):
    """부품 하나와 그 짝을 cache/에 쓴다"""
    r=build(n); tri,t1,t2,o,zt=r; g=window(n,r); W=o.m.shape[1]; D=ROOM[n][2]-ROOM[n][1]; out=[]; k=D/3/float(tri[...,2].max()); tri=tri.copy(); tri[...,2]*=k; zt=zt*k      # 가장 높은 곳이 정확히 확정된 윗면이 되게
    for m in dict.fromkeys((n,o.pair)):
        if m!=n and os.path.exists(f'cachel/{m}.pkl'): continue      # 조립한 짝은 덮어쓰지 않는다
        t=(tri,t1,t2); M=o.U>0; z=zt
        if m!=n and o.flip: t=turned(tri,t1,t2,W); M=M[:,::-1]; z=z[:,::-1]
        pickle.dump((*t,M.copy(),z.astype(np.float32).copy(),g,(1.,1.),1),open(f'cache/{m}.pkl','wb'),4); out.append(m)
    return out,len(tri),o
def tables():
    """렌더러가 읽는 높이 표(tops.txt)의 끝에 머리 줄을 쓴다. 0 = 그리지 않음, @ = 머리가 덮는 받침을 자르는 높이, % = 받침 높이에 곱하는 값"""
    p=('../assets' if os.path.isdir('../assets') else '../mod/assets')+'/tops.txt'; L=open(p).read().rstrip('\n').split('\n'); L=L[:L.index('# heads') if '# heads' in L else len(L)]; out=['# heads']; names=[]
    fact=json.load(open('facts.json'))['blocks']
    for b,t in CONF['blocks'].items():
        base=(fact[b].get('fields',{}).get('drawer') or {}).get('base','') if isinstance(fact[b].get('fields',{}).get('drawer'),dict) else ''; base=(base or fact[b]['fields'].get('baseRegion','')).split(' ')[0]
        if 'cap' in t: out.append(f"{b} @{base} {t['cap']:.2f}")
        if 'base' in t: out.append(f"{b} %{base} {t['base']:.2f}")      # 받침을 낮춰 머리에 두께를 준다. 전체 높이는 그대로
        for q,v in t.items():
            if q not in('cap','base'): [out.append(f'{b} {m} {v[1]:.2f}') or names.append(m) for m in sides(q)]
        have=[b]+[m for q in t if q not in('cap','base') for m in sides(q)]
        out+= [f'{b} {m}-outline 0' for m in dict.fromkeys(have) if m+'-outline' in reg]; out+=[f'{b} {m} 0' for m in CONF.get('drop',{}).get(b,[])]
    open(p,'w').write('\n'.join(L+out)+'\n'); open('head.txt','w').write('\n'.join(sorted(set(names)))+'\n'); return names
if __name__=='__main__' and sys.argv[1:2]==['bake']:
    names=tables(); done=set(); bad=[]; T=0; t0=time.time(); pat=re.compile(sys.argv[2] if len(sys.argv)>2 else '')
    for n in sorted(set(names),key=lambda q:(q.endswith(('-l','-left')),q)):
        if n in done or not pat.search(n) or os.path.exists(f'cachel/{n}.pkl'): continue
        t=time.time()
        try: m,c,_=store(n); done|=set(m); T+=c*len(m); print(*m,c,'%.1fs'%(time.time()-t),flush=True)
        except Exception as e: bad.append(n); print(n,'실패',repr(e)[:160],flush=True)
    print('완료',len(done),'실패',len(bad),bad,'삼각형',T,'%.0fs'%(time.time()-t0))
