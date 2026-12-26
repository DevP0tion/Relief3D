"""유닛과 포탑 머리의 형태를 만드는 도구. 밀어 올린 기둥이 아니라 단면이 바뀌는 덩어리로 짓는다. 단위는 recipes와 같다(4픽셀 = 1, 위 = 앞 = +y, 높이 = +z)
조립법 파일은 from body import * 로 시작한다(recipes의 것도 모두 들어 있다)"""
from recipes import *
import recipes, kit
from scipy import ndimage as _nd
def both(m): return m+m.mirror((1,0,0))          # 오른쪽(+x) 반쪽을 만들어 좌우로 맞춘다
def raw(n,d=3):
    """외곽선까지 든 원본 그림의 윤곽에서 둘레 d픽셀(외곽선의 두께)을 뺀 것. 외곽선 색으로 칠한 부위까지 필요할 때"""
    a=np.pad(kit.get(n)[...,3]>127,1); return kit.Kit(n,None,1).cs((_nd.distance_transform_edt(a)>d)[1:-1,1:-1])
def box8(x,w,z0,z1,c):
    """가로 x±w, 높이 z0~z1인 단면. 네 귀퉁이를 c만큼 깎는다(c=(위,아래)도 된다)"""
    t,u=c if isinstance(c,tuple) else (c,c); t,u=[min(q,w*.95,(z1-z0)*.48) for q in(t,u)]; return [(x-w+t,z1),(x+w-t,z1),(x+w,z1-t),(x+w,z0+u),(x+w-u,z0),(x-w+u,z0),(x-w,z0+u),(x-w,z1-t)]
def hull(*st):
    """앞뒤로 단면을 이은 몸통. 단면마다 (y, 가운데 x, 반폭, 밑 z, 위 z, 귀퉁이). 이웃한 두 단면씩 볼록하게 잇는다"""
    P=[[(x_,s[0],z_) for x_,z_ in box8(*s[1:])] for s in st]; return union([M.hull_points(np.array(a+b_,float)) for a,b_ in zip(P,P[1:])])
def limb(*st,n=10):
    """굵기가 변하는 팔다리. 마디마다 (x, y, z, 굵기) 또는 (x, y, z, (x굵기, y굵기, z굵기)), 굵기는 반지름"""
    B_=[]
    for x,y,z,q in st:
        q=q if isinstance(q,tuple) else (q,)*3; s=M.sphere(1.,n).scale(q); B_.append(s.translate((x,y,z)))
    return union([M.batch_hull([a,b_]) for a,b_ in zip(B_,B_[1:])]) if len(B_)>1 else B_[0]
def lathe(p0,p1,prof,bore=0.,deep=1.,n=20):
    """p0에서 p1로 뻗는 회전체. prof: (길이의 비율, 반지름) 목록. bore: 끝(p1)에서 deep만큼 파는 구멍의 반지름"""
    a,b_=np.array(p0,float),np.array(p1,float); L=float(np.linalg.norm(b_-a)); m=M.revolve(C([np.array([[0.,prof[0][0]*L]]+[[r_,t*L] for t,r_ in prof]+[[0.,prof[-1][0]*L]],float)]),n)
    if bore: m=m-M.cylinder(deep+1,bore,bore,n).translate((0,0,L-deep))
    d=(b_-a)/L; ax=np.cross([0,0,1.],d); s=np.linalg.norm(ax); c=d[2]; K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); Q=np.eye(3)+K+K@K/(1+c) if s>1e-9 else np.diag([1.,1. if c>0 else -1.,1. if c>0 else -1.])
    return m.transform(np.column_stack([Q,a]))
def blade(root,tip,z,t0,t1,edge=.12):
    """뿌리가 두껍고 끝이 얇은 날개. root, tip: 뿌리와 끝의 앞뒤 점 ((x,y앞),(x,y뒤)). z: 가운데 높이 또는 (뿌리, 끝). t0, t1: 뿌리와 끝의 두께"""
    z0,z1=z if isinstance(z,tuple) else (z,z); P=[]
    for (a,b_),h,t in((root,z0,t0),(tip,z1,t1)):
        a,b_=np.array(a,float),np.array(b_,float)
        for f,g in((0,edge),(.28,1.),(.7,.8),(1,edge)): q=a+(b_-a)*f; P+=[(*q,h+t*g/2),(*q,h-t*g/2)]
    return M.hull_points(np.array(P))
def within(m,c): return m^prism(c,-60,60)        # 위에서 본 윤곽을 원본 그림에 맞춘다
def skinned(m,c,t=.25,gap=.03,low=None):
    """몸체 m의 윗면을 타고 얹히는 판(색 조각, 장갑판). 윤곽 c 안에서 겉면을 따라 t만큼 두껍다. low: 이 높이 아래로는 내려가지 않는다(기본은 몸체의 가운데)"""
    q=m.bounding_box(); return clad(m,c,t,gap,(q[2]+q[5])/2 if low is None else low)
def seam(m,c,w=.12,d=.14):
    """몸체 m의 윗면에 윤곽 c를 따라 얕게 파는 이음매(돌려준 것을 m에서 뺀다)"""
    ring=S.grow(c,w/2)-S.grow(c,-w/2); return m-(m-m.translate((0,0,-d)))^prism(ring,-60,60)
def tidy(c,least=.12):
    """아주 작은 조각을 버리고 계단에서 생긴 짧은 꺾임을 편 윤곽"""
    c=S.grow(S.grow(c,-.06),.06).simplify(.06); return union2([q for q in c.decompose() if q.area()>least])
def inlay(m,z,*cs_,gap=.015,deep=.045):
    """덩어리 하나를 원본의 색 경계로 나눈다: 높이 z(옆면이 시작되는 어깨) 위쪽에서 윤곽마다 조각을 떼어 (남은 몸체, [조각…])를 준다. 겉면이 이어지므로 덧댄 판처럼 들뜨지 않고, 색이 옆벽으로 내려가지 않는다. gap: 이음매 폭의 절반, deep: 이음매 깊이"""
    out=[]; low=m.translate((0,0,-deep))
    for c in map(tidy,cs_): q=prism(c,z,60); out.append(m^prism(S.grow(c,-gap),z,60)); m=(m-q)+(m^low^q)
    return m,out
def outer(n,d=.4,ease=.22):
    """외곽선까지 든 원본의 전체 윤곽. 픽셀의 계단을 긴 직선으로 편다(ease가 클수록 많이 편다)"""
    c=raw(n,d); c=S.grow(S.grow(S.grow(c,ease),-2*ease),ease).simplify(ease*.4); return union2([q for q in c.decompose() if q.area()>.3])
