"""빛의 다리를 쏘는 받침: 위상 컨베이어와 위상 파이프.
원본 그림: 바깥 비탈(회색) - 색 고리 - 안쪽으로 꺼지는 비탈 - 가운데 판. 이 네 자리를 그대로 두고, 그림에 없는 높이와 옆면만 새로 정한다.
금속 정도 1은 '스스로 빛나는 재료'라는 표시다(fine.frag)"""
from hand_1 import *
def lit(r,name,m,col,out=(0,0,0),b=.05): r.add(name,m,col,out,b,.3,1.)
def sides(f):
    """네 변에 같은 부속을 붙인다. f(): 바깥이 +x인 [(입체, 재질)]"""
    G={}
    for j in range(4):
        for m,mt in f(): G.setdefault(mt,[]).append(m.rotate((0,0,90.*j)))
    return {k_:union(v) for k_,v in G.items()}
def tube4(o_,i_,z0,z1,lip=.32):
    """둥근 네모 고리에 끼운 네온관. 바깥 비탈, 둥근 등, 안쪽 비탈"""
    g=z1-z0; out=prism(o_,z0,z0+g*.38)+loft(o_,z0+g*.38,S.grow(o_,-.18),z0+g*.74)+loft(S.grow(o_,-.18),z0+g*.74,S.grow(o_,-.42),z1); return out-prism(i_,z0-1,z1+1)-loft(i_,z1-g*.4,S.grow(i_,.2),z1+.01)
def ports(kind,x,w,z0,z1,d):
    """드나드는 자리. conveyor: 네모난 어귀와 굴림대, conduit: 둥근 관 이음. 양옆에 가는 네온 등"""
    def f():
        L=[]
        if kind=='conveyor':
            L+=[(bx(x-d,x+.02,-w/2,w/2,z0,z1)-bx(x-d-1,x+1,-w/2+.26,w/2-.26,z0+.2,z1-.26),'mid'),(bx(x-d,x-d+.1,-w/2+.2,w/2-.2,z0+.1,z1-.2),'black')]
            L+=[(cyl((x-d*q,-w/2+.24,z0+.36),(x-d*q,w/2-.24,z0+.36),.15,10),'steel') for q in(.28,.72)]
        else:
            r_=min(w,z1-z0)/2; z=(z0+z1)/2; L+=[(cyl((x-d,0,z),(x+.02,0,z),r_,20)-cyl((x-d-1,0,z),(x+1,0,z),r_*.64,20),'light'),(cyl((x-d,0,z),(x-d+.1,0,z),r_*.7,16),'black')]
            L+=[(cyl((x-.16,r_*.82*math.cos(a),z+r_*.82*math.sin(a)),(x+.08,r_*.82*math.cos(a),z+r_*.82*math.sin(a)),.09,6),'steel') for a in np.linspace(0,2*math.pi,7)[:-1]+.5]
        for s_ in(-1,1): L.append((bx(x-d*.5,x-.04,min(s_*(w/2+.22),s_*(w/2+.44)),max(s_*(w/2+.22),s_*(w/2+.44)),z0+.1,z1-.1),'neon'))
        return L
    return f
def station(r,col,kind):
    """그림의 네 자리: 바깥 비탈(4..3), 색 고리(3..2), 안쪽 비탈(2..1.3), 가운데 판. 바깥 비탈이 그대로 땅까지 내려와 옆면이 된다.
    고리는 따로 떼어(이름@r) 게임에서 움직인다: 꺼지면 받침에 내려앉고, 켜지면 LIFT만큼 떠오른다"""
    k=r.k; zr=3.75; o,i_=oct_(12,9.4),oct_(8.2,6.)
    if r.only=='ring': lit(r,'네온 고리',tube4(o,i_,zr,zr+RING)+prism(S.grow(o,-.36)-S.grow(i_,.3),zr-.12,zr+.05),col); return
    g=tint(k,k.hexs('b0b9c0','6e7080')); r.mc=g; dark=np.clip(g*.6,0,1); tl=k.tile(EDGE)-auto.corner(k,EDGE,.62); c=oct_(5.2,3.4); zf=.6; top=S.grow(o,.05); foot=S.grow(tl,-.02); low=S.grow(tl,-.16)       # zr: 비탈이 끝나는 높이
    zw=zr-.02; zc=zw-1.45; well=loft(c,zc,S.grow(i_,.02),zw)+prism(i_,zw-.01,99); body=prism(low,.3,zf+.05)+loft(low,zf,top,zr)-prism(S.grow(o,-.3)-S.grow(i_,.24),zr-.22,99)       # 고리가 내려앉는 홈
    x=3.83; a,b_,w=zf+.12,zf+2.05,3.1; zm=(a+b_)/2; box_=(lambda q:[(bx(x-1.25,9,-w/2-q,w/2+q,a-q*.2,b_+q),'x')]) if kind=='conveyor' else (lambda q:[(cyl((x-1.25,0,zm),(9,0,zm),(b_-a)/2+.12+q,24),'x')])
    body=body-sides(lambda:box_(0.))['x']; P=sides(ports(kind,x-.02,w if kind=='conveyor' else b_-a+.24,a-(0 if kind=='conveyor' else .12),b_+(0 if kind=='conveyor' else .12),1.1))
    slot=sides(lambda:[(bx(2.4,9,min(s_*2.06,s_*2.5),max(s_*2.06,s_*2.5),zf+.28,b_-.05),'x') for s_ in(-1,1)])['x']; bar=(slot^(loft(S.grow(low,-.13),zf-.2,S.grow(top,-.13),zr)))       # 어귀 양옆의 홈과 그 속의 네온 등
    cup=prism(S.grow(i_,-.02),zc-.3,zw); r.metal('몸체',body-cup-well-slot,col=g,b=.13)       # 안쪽 비탈은 따로 끼운 깔때기다
    r.metal('받침',plate(foot,0,zf,.16)-prism(S.grow(low,-1.4),-1,9),(0,0,-5),col=dark,b=.07)
    lit(r,'홈의 빛',prism(S.grow(o,-.34)-S.grow(i_,.28),zr-.26,zr-.15),col,(0,0,2),0.)
    r.metal('안쪽 비탈',cup-well,(0,0,6),col=np.clip(g*.9,0,1),b=.05,rough=.66); r.metal('가운데 판',plate(S.grow(c,-.03),zc-.3,zc+.2,.12),(0,0,8),col='989aa4',b=.05); lit(r,'옆면 부속',bar,col,(0,0,-3),0.)
    for mt,m in P.items():
        if mt!='neon': r.add('옆면 부속',m,SD.MAT[mt][0],(0,0,-3),.05,*SD.MAT[mt][1:])
RING=.85; Q.PEAK.update({n:3.75+RING for n in('phase-conveyor','phase-conduit')})       # 내려앉은 높이 4.6. 떠오르는 높이 1.6은 게임 쪽(Spans.java)에 있다
@b('phase-conveyor')
def phase_conv(r):
    """빛의 다리를 쏘는 투사기. 바깥 비탈이 땅까지 내려온 받침에 네온 고리가 앉고, 그 안은 가운데 판까지 꺼진다"""
    station(r,'ffd37f','conveyor')
@b('phase-conduit')
def phase_cond(r):
    """위상 컨베이어와 같은 투사기. 옆면의 어귀가 둥근 관 이음이다"""
    station(r,'88a4ff','conduit')
