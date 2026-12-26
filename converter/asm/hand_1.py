"""손으로 고친 조립법 1. layered.py 뒤에 읽혀 같은 이름을 덮어쓴다"""
from layered import *
import recipes as Q, auto, kit, side as SD, plans
from plans import PLAN, plan
from side import bx, cyl, poly_y, poly_x, frame as frm
from scipy import ndimage as ndi
F=auto.F

# ---- 이 파일에서만 쓰는 도구
def ring4(*P):
    """위쪽 변의 점들(가운데가 0,0인 픽셀, 왼쪽에서 오른쪽)을 네 번 돌려 만든 윤곽"""
    L=[]; Q_=list(P)
    for i in range(4): L+=Q_; Q_=[(y,-x) for x,y in Q_]
    return pp(*L)
def fin(r,body,w=None,zd=None,main=0,own=None):
    """finish와 같다. w, zd: 바깥 비탈의 폭과 어깨 높이(주지 않으면 그림에서 잰다). own: 손으로 이미 만든 색 조각의 자리(True면 전부). 옆면을 만든 뒤에 빼므로 옆면 부속의 강조색은 그대로 쓴다"""
    k=r.k; r.body=body; r.o=k.o; r.T,r.g=(.3,.02) if k.W<=32 else (.42,.03); r.main=main; r.fam=k.fam; old=SD.rim_profile
    if w is not None or zd is not None: SD.rim_profile=lambda r_,O:(old(r_,O)[0] if w is None else w,old(r_,O)[1] if zd is None else zd)
    try: SD.skin(r)
    finally: SD.rim_profile=old
    if own is not None: k.fam=np.where((np.ones_like(k.al) if own is True else own)&(k.fam!=main),-1,k.fam)
    auto.teams(r); auto.accents(r,k.fam,None)
def bchute(w,h,d):
    """물건이 드나드는 자리: 두꺼운 틀 속의 어두운 굴, 바닥의 굴림대, 반쯤 올라간 셔터"""
    t=min(.42,.12*w); a,b_=h*.16,h*.66; L=[(bx(0,d*.8,-w/2,w/2,0,h)-bx(d*.1,9,-w/2+t,w/2-t,a,h-.34),'mid',.08),(bx(0,d*.14,-w/2+t,w/2-t,a,b_+.1),'black',0)]
    n=max(int((h-.34-b_)/.42),2); s=(h-.34-b_)/n; L.append((bx(0,d*.34,-w/2+t,w/2-t,b_,h-.3),'dark',0)); L+=[(poly_y([(d*.3,b_+s*i+.05),(d*.56,b_+s*i+.05),(d*.5,b_+s*(i+1)-.05),(d*.3,b_+s*(i+1)-.05)],-w/2+t+.02,w/2-t-.02),'light',.04) for i in range(n)]; L.append((bx(d*.3,d*.66,-w/2+t+.02,w/2-t-.02,b_-.2,b_+.04),'steel',.04))
    L+=[(cyl((x,-w/2+t-.02,a+.16),(x,w/2-t+.02,a+.16),.17,10),'steel',0) for x in(d*.26,d*.62)]; return L
def bwheel(w,h,d):
    """벽에 반쯤 묻힌 굵은 관 둘과 그 사이의 손돌림 바퀴(전력 없이 돌리는 펌프)"""
    q=min(d*.92,.5); y=w/2-q-.12; L=[]
    for s in(-1,1): L+=[(cyl((0,s*y,-.05),(0,s*y,h+.05),q,14),'light',0),(cyl((0,s*y,0),(0,s*y,.34),q*1.14,14)+cyl((0,s*y,h-.34),(0,s*y,h),q*1.14,14)+cyl((0,s*y,h*.47),(0,s*y,h*.53),q*1.1,14),'mid',0)]
    R_=min((y-q)*.92,h*.34); z=h*.54; ring=cyl((d*.52,0,z),(d*.94,0,z),R_,18)-cyl((0,0,z),(d*2,0,z),R_-.3,18); sp=S.union([bx(d*.58,d*.86,-.11,.11,-R_+.1,R_-.1).rotate((a,0,0)).translate((0,0,z)) for a in(0,60,120)])
    return L+[(cyl((0,0,z),(d*.4,0,z),R_*.62,14),'mid',.05),(ring+sp,'accent',.04),(cyl((d*.3,0,z),(d*1.,0,z),.3,10),'steel',0),(bx(0,d*.5,-.3,.3,0,z),'dark',.05)]
def bspout(w,h,d):
    """쇳물이 나오는 주둥이: 달아오른 구멍, 앞으로 내민 홈통, 흘러내리는 쇳물과 받이"""
    a=w*.27; z0,z1=h*.5,h*.84; L=[(bx(0,d*.42,-w/2,w/2,0,h)-bx(d*.1,9,-a,a,z0,z1),'dark',.07),(bx(0,d*.6,-a-.26,a+.26,z0-.1,z1+.26)-bx(-1,9,-a,a,z0,z1),'mid',.06),(bx(0,d*.2,-a,a,z0,z1),'glow',0)]
    L+=[(poly_y([(0,z0+.04),(d*.98,z0-.24),(d*.98,z0-.46),(0,z0-.5)],-a*.72,a*.72),'light',.05),(bx(d*.3,d*.74,-a*.4,a*.4,.5,z0-.2),'glow',.05),(bx(0,d*.98,-a*.95,a*.95,0,.62),'mid',.06)]
    return L+[(cyl((d*.36,s*(w/2-.4),z),(d*.62,s*(w/2-.4),z),.16,6),'steel',0) for s in(-1,1) for z in(.5,h*.5,h-.5)]
def bhop(w,h,d):
    """고철 투입구: 위쪽에 턱받이가 달린 검은 입, 아래쪽에 식히는 날"""
    t=.34; m=h*.52; L=[(bx(0,d*.8,-w/2,w/2,m,h)-bx(d*.1,9,-w/2+t,w/2-t,m+.3,h-t),'mid',.07),(bx(0,d*.14,-w/2+t,w/2-t,m+.2,h-t),'black',0),(poly_y([(d*.1,m+.28),(d*.98,m+.62),(d*.98,m+.42),(d*.1,m+.02)],-w/2+t+.02,w/2-t-.02),'light',.05)]
    n=max(int((w-.2)/.62),3); s=(w-.1)/n; return L+[(bx(0,d*.3,-w/2+.05,w/2-.05,.05,m-.12),'dark',.05)]+[(poly_y([(0,.1),(d*.9,.3),(d*.9,m-.4),(0,m-.2)],-w/2+.05+s*(i+.5)-.12,-w/2+.05+s*(i+.5)+.12),'mid',0) for i in range(n)]
def bmirr(w,h,d):
    """튕겨 내는 벽: 가운데가 도드라진 네모뿔 장갑판과 네 귀의 볼트"""
    m=d*.26; L=[(bx(0,m,-w/2,w/2,0,h),'self',.07),(M.hull_points(np.array([(x,y*s,h/2+t*z) for s in(-1,1) for t in(-1,1) for x,y,z in((m-.02,w/2-.3,h/2-.3),(d*.95,w*.17,h*.13))])),'self',.06)]
    return L+[(cyl((m*.5,s*(w/2-.24),z),(m+.12,s*(w/2-.24),z),.12,6),'steel',0) for s in(-1,1) for z in(.24,h-.24)]
def bins(w,h,d):
    """절연 벽: 위아래의 두꺼운 플라스터늄 판 사이로 들어간 칸에 절연체 층 셋"""
    a,b_=h*.33,h*.67; g=(b_-a)/3; L=[(bx(0,d*.9,-w/2,w/2,z0,z1),'self',.12) for z0,z1 in((0,a),(b_,h))]+[(bx(0,d*.9,s*w/2-.32*(s>0),s*w/2+.32*(s<0),a-.02,b_+.02),'self',.06) for s in(-1,1)]; L.append((bx(0,d*.16,-w/2+.3,w/2-.3,a,b_),'black',0))
    return L+[(poly_y([(0,a+g*i+.06),(d*.66,a+g*i+.12),(d*.66,a+g*(i+1)-.12),(0,a+g*(i+1)-.06)],-w/2+.31,w/2-.31),'dark',.05) for i in range(3)]+[(cyl((d*.8,s*(w/2-.45),z),(d*1.0,s*(w/2-.45),z),.15,6),'steel',0) for s in(-1,1) for z in(a*.5,h-a*.5)]
def bxrib(w,h,d):
    """두꺼운 장갑판: 네 귀에서 가운데 볼록한 마디로 모이는 X자 갈비"""
    c=(d*.0,0,h/2); a=math.degrees(math.atan2(h-.5,w-.5)); l=math.hypot(h-.5,w-.5)/2; L=[(bx(0,d*.4,-w/2,w/2,0,h),'self',.1)]; q=min(.34,.075*min(w,h)+.08); ribs_=S.union([M.hull_points(np.array([(x,y,z) for y in(-l,l) for x,z in((d*.3,-q),(d*.3,q),(d*.72,-q*.55),(d*.72,q*.55))])).rotate((t*a,0,0)).translate((0,0,h/2)) for t in(-1,1)]); L.append((ribs_^bx(0,d,-w/2+.1,w/2-.1,.1,h-.1),'self',.05))
    return L+[(cyl((d*.3,0,h/2),(d*.9,0,h/2),min(w,h)*.2,8),'self',.07),(cyl((d*.8,0,h/2),(d*1.0,0,h/2),min(w,h)*.1,6),'steel',0)]
def binsul(w,h,d):
    """방전 전극: 아래위 두꺼운 턱 사이에 선 굵은 애자. 층층의 갓 위에 구리 머리가 달렸고 벽에 반쯤 묻혀 있다"""
    t=h*.17; L=[(bx(0,d*.92,-w/2,w/2,0,t),'self',.1),(bx(0,d*.92,-w/2,w/2,h-t*.8,h),'self',.1),(bx(0,d*.12,-w/2+.1,w/2-.1,t,h-t*.8),'black',0)]; n=2 if w<7 else 3; s=w/n; q=min(d*.9,s*.36); z0,z1=t-.02,h-t*.8+.02; m=3; g=(z1-z0)*.7/m; X=d*.06; hf=lambda c:c^bx(0,9,-99,99,-9,99)
    for i in range(n):
        y=-w/2+s*(i+.5); L+=[(hf(cyl((X,y,z0),(X,y,z1),q*.5,10)),'dark',0),(hf(S.union([M.cylinder(g*.66,q,q*.62,14).translate((X,y,z0+.04+g*j)) for j in range(m)])),'pale',.04),(hf(cyl((X,y,z0+(z1-z0)*.74),(X,y,z0+(z1-z0)*.95),q*.86,14)),'copper',.05)]
    return L+[(bx(0,d*.55,-w/2,-w/2+.3,t*.8,h-t*.6)+bx(0,d*.55,w/2-.3,w/2,t*.8,h-t*.6),'self',.06)]
def bcoils(w,h,d):
    """좁은 칸에 들어가는 굵은 코일 둘"""
    q=min(d*.92,w*.22); L=[(bx(0,d*.8,-w/2,w/2,0,.45)+bx(0,d*.8,-w/2,w/2,h-.45,h),'mid',.07)]; m=max(int((h-1.)/.78),3); g=(h-1.)/m
    for y in(-w*.24,w*.24): L+=[(cyl((0,y,.3),(0,y,h-.3),q*.72,10),'dark',0),(S.union([cyl((0,y,.5+g*(j+.5)-.22),(0,y,.5+g*(j+.5)+.22),q,12) for j in range(m)]),'copper',0)]
    return L
def bcoil(w,h,d):
    """벽에 반쯤 묻힌 굵은 코일 셋과 위아래의 단자 띠"""
    n=3 if w<6 else max(int(w/1.7),3); s=w/n; q=min(d*.92,s*.36,.62); L=[(bx(0,d*.8,-w/2,w/2,0,.4)+bx(0,d*.8,-w/2,w/2,h-.4,h),'mid',.07)]; m=max(int((h-.9)/.56),3); g=(h-.9)/m
    for i in range(n): y=-w/2+s*(i+.5); L+=[(cyl((0,y,.3),(0,y,h-.3),q*.72,10),'dark',0),(S.union([cyl((0,y,.45+g*(j+.5)-.17),(0,y,.45+g*(j+.5)+.17),q,12) for j in range(m)]),'copper',0)]
    return L
def bram(w,h,d):
    """누르는 유압 실린더: 벽에 반쯤 묻힌 굵은 통에서 밝은 막대가 위로 나와 가로대를 민다"""
    n=max(int(w/2.),1); s=w/n; q=min(d*.95,s*.4); hf=lambda c:c^bx(0,9,-99,99,-9,99); L=[(bx(0,d*.92,-w/2,w/2,0,.42),'mid',.08),(bx(0,d*.92,-w/2,w/2,h-.5,h),'mid',.08)]
    for i in range(n): y=-w/2+s*(i+.5); L+=[(hf(cyl((0,y,.3),(0,y,h*.56),q,14)),'light',.05),(hf(cyl((0,y,h*.5),(0,y,h*.62),q*1.1,12)),'accent',.04),(hf(cyl((0,y,h*.6),(0,y,h-.3),q*.58,12)),'steel',.03),(hf(cyl((0,y,.3),(0,y,.72),q*1.1,12)),'dark',0)]
    return L
def bcan(w,h,d):
    """벽에 반쯤 묻힌 굵은 저장통: 둥근 어깨와 띠 둘"""
    n=max(int(w/2.),1); s=w/n; q=min(d*.95,s*.43); hf=lambda c:c^bx(0,9,-99,99,-9,99); L=[]
    for i in range(n): y=-w/2+s*(i+.5); L+=[(hf(cyl((0,y,.38),(0,y,h-.38),q,12)+M.cylinder(.38,q*.72,q,12).translate((0,y,0))+M.cylinder(.38,q,q*.72,12).translate((0,y,h-.38))),'light',0),(hf(S.union([cyl((0,y,h*t),(0,y,h*t+.26),q*1.07,12) for t in(.24,.68)])),'dark',0)]
    return L
SD.KIT.update(bram=bram,bcan=bcan,bchute=bchute,bwheel=bwheel,bspout=bspout,bhop=bhop,bmirr=bmirr,bins=bins,bcoil=bcoil,bxrib=bxrib,binsul=binsul,bcoils=bcoils)

plan('distributor|B36p+|bchute bchute|bchute bchute')
@b('distributor')
def distr(r):
    """평평한 어깨 위에 네 갈래로 솟은 뿔대 뚜껑, 그 위의 밝은 판. 바깥 비탈은 변의 가운데에만 있고 네 귀퉁이는 어깨 높이로 칸 끝까지 간다"""
    k,H=r.k,r.H; zd=8.4; zt=H-.5; tl=k.tile(EDGE); foot=ring4((-18,24),(-6,24),(-2,20),(2,20),(6,24),(18,24)); top=ring4((-13,16),(-6,16),(-2,12),(2,12),(6,16),(13,16)); e=k.H/8-EDGE
    cut=union(around(M.hull_points(np.array([(x*s,y,z) for s in(-1,1) for x,y,z in((6.,e+.4,zd-1.15-.4*1.15),(5.,7.,zd),(6.4,e+.4,zd+1.),(5.,7.,zd+1.))])))); base=prism(tl,0,zd)-cut; hill=prism(foot,zd-.02,zd+.45)+loft(foot,zd+.45,S.grow(top,-.02),zt-.84); lid=prism(top,zt-.86,zt)
    r.metal('몸체',base-seat(foot,zd),col='6e7080',b=.2); r.metal('네 갈래 비탈',hill,(0,0,5),col='6e7080',b=.2); r.metal('네 갈래 뚜껑',lid,(0,0,8),col='6e7080',b=.2); r.metal('가운데 판',plate(oct_(8,4.6),zt-.04,H),(0,0,11),b=.18); fin(r,base+hill+lid,0.,zd)

plan('combustion-generator|B28p+|fire|vent')
@b('combustion-generator')
def comb3(r):
    """네 귀퉁이가 깎인 통, 귀퉁이마다 불빛이 비치는 어두운 홈, 그 위에 걸친 구릿빛 십자 판. 팔 끝을 노란 집게가 물고 어깨 모서리에서 끝난다"""
    k,H=r.k,r.H; zd,zt,zf=7.1,H-.5,5.9; tl=k.tile(EDGE)-auto.corner(k,EDGE,.45); e=k.H/8-EDGE; hub=oct_(10.5,4); pit=oct_(11.5,8.3); cu=tint(k,k.sym(k.family(16,8)))
    body=prism(tl,0,zd-1.)+loft(tl,zd-1.,oct_(12.2,8.9),zd); za=lambda y:zt-max(y-2.5,0)*.55
    arm=M.hull_points(np.array([(x,y,z) for x in(-1,1) for y,z in((1.,zf-.4),(1.,zt),(2.5,zt),(e-.25,za(e-.25)),(e-.25,zf-.1))])); cross=prism(hub,zf-.4,zt)+union(around(arm))
    clip=M.hull_points(np.array([(x,y,z) for x,y in((-1,e),(1,e),(1,3.5),(.5,3.),(-.5,3.),(-1,3.5)) for z in(za(y)+.34,zd-1.+(e-y))]))
    r.metal('통',body-prism(pit,zf,99)-cross,b=.16); r.metal('어두운 홈',prism(S.grow(pit,.08),zf-.35,zf+.02)-cross,(0,0,1.5),col='565666',b=.03,rough=.75,metal=.25); fin(r,body,1.,zd,own=True)
    r.paint('구릿빛 십자 판',cross,cu,(0,0,4),b=.13,metal=.5)
    for i in range(4): u,v=SIDE[i]; r.paint('노란 집게',turn(clip,i),'f8c166',(u*3,v*3,4),b=.1)
    ring=prism(oct_(7,3),zt-.03,H-.16)+loft(oct_(7,3),H-.16,oct_(6.3,2.7),H); r.paint('노란 고리',ring-prism(oct_(4,2),0,99),'f8c166',(0,0,7),b=.08); r.metal('가운데 마개',prism(oct_(3.9,1.95),zt-.3,zt+.12)+loft(oct_(3.9,1.95),zt+.12,oct_(2.4,1.1),H-.14),(0,0,6),b=.06)

def dg(d,s,z):
    """대각선 자리: 가운데에서 귀퉁이로 d, 그와 직각(왼쪽 위로)으로 s, 높이 z (유닛)"""
    return ((d-s)/1.41421356,(d+s)/1.41421356,z)
def dhull(*P): return M.hull_points(np.array([dg(*p) for p in P]))
def dpp(*P): return pp(*[(4*x,4*y) for x,y,_ in (dg(d,s,0) for d,s in P)])      # 대각선 자리의 윤곽
@b('deconstructor-top')
def decont(r):
    """네 귀퉁이의 갈퀴 다리가 몸통 귀퉁이를 물고 서서 팔각 고리를 받친다. 고리는 안쪽이 높고 바깥으로 기운 보, 회색 마디는 굵고 분홍 마디는 조금 가늘다"""
    k=r.k; H=12.7; pk='ea8878'; out,inn=oct_(55,11.8),oct_(47,8.6); lim=prism(k.tile(.05),-1,99); W=3.
    def ring(dz,bot,g=0.): o,i=S.grow(out,-g),S.grow(inn,g); return prism(o,bot,H-.85-dz)+loft(o,H-.85-dz,S.grow(inn,.12),H-dz)-prism(i,-1,99)
    sec=lambda a,b_:union2([dpp((2,a*s),(20,a*s),(20,b_*s),(2,b_*s)) for s in(-1,1)]); beam=union2([turn(sec(2.47,6.68),i) for i in range(4)]); joint=union2([turn(dpp((2,-2.47),(20,-2.47),(20,2.47),(2,2.47)),i) for i in range(4)])
    thick_=ring(0,10.5); thin=ring(.14,10.95,.07)
    r.metal('고리의 곧은 마디',(thick_-prism(beam,-1,99)-prism(joint,-1,99)),(0,0,4),col='6e7080',b=.2); r.paint('고리의 분홍 마디',thin^prism(S.grow(beam,.12),-1,99),pk,(0,0,5),b=.16)
    w=1.33; za=lambda d:11.93-(d-11.7)*.02
    for i in range(4):
        u,v=((1,1),(-1,1),(-1,-1),(1,-1))[i]; P=[]
        jo=(ring(-.04,10.4,-.03)^prism(dpp((2,-2.47),(20,-2.47),(20,2.47),(2,2.47)),-1,99))+dhull(*[(d,s*w,z) for s in(-1,1) for d in(11.,13.25) for z in(10.4,za(d)-.7)],*[(d,0,za(d)-.05) for d in(11.,13.25)])
        pink=dhull(*[(d,s*(w-.02),z) for s in(-1,1) for d,z in((13.08,10.75),(17.25,10.45),(13.08,za(13.)-.7),(17.25,za(17.2)+.12))],(13.08,0,za(13.)+.12))
        zc=za(18.)-.06; arm=dhull(*[(d,s*w,z) for s in(-1,1) for d in(17.1,19.) for z in(10.1,zc-.65)],*[(d,0,zc) for d in(17.1,19.)])
        bar=dhull(*[(d,s*4.5,z) for s in(-1,1) for d in(18.55,20.4) for z in(9.5,zc-.6)],*[(d,s*.5,zc) for s in(-1,1) for d in(18.55,20.4)])
        fork=[]; feet=[]
        for s in(-1,1):
            a,b_=2.74*s,4.5*s; zt=lambda d:zc-.72-(d-20.4)*.13; fork.append(dhull(*[(d,t,z) for t in(a,b_) for d in(18.6,26.) for z in(zt(d)-1.5,zt(d))]))
            leg=dhull(*[(d,t,z) for t in(a+.12*s,b_-.12*s) for d,z in((20.9,9.6),(23.4,9.6))],*[(d,t,2.2) for t in(a+.22*s,b_-.22*s) for d in(21.5,23.2)])+dhull(*[(d,t,z) for t in(a+.22*s,b_-.22*s) for d in(21.5,23.2) for z in(.4,2.4)])
            foot=dhull(*[(d,t,z) for t in(a+.04*s,b_-.04*s) for d in(21.1,23.5) for z in(0,.55)],*[(d,t,.95) for t in(a+.2*s,b_-.2*s) for d in(21.3,23.3)]); brace=dhull(*[(d,t,z) for t in(a+.45*s,b_-.45*s) for d,z in((21.9,5.6),(21.9,4.6),(19.,10.2),(20.1,10.2))]); feet.append((leg,foot,brace))
        r.metal('이음 마디',turn(jo,i),(u*1.5,v*1.5,4),col='6e7080',b=.18); r.paint('분홍 팔',turn(pink,i),pk,(u*3,v*3,4),b=.16); r.metal('갈퀴',turn((arm+bar+union(fork))^lim,i),(u*5,v*5,2),col='6e7080',b=.2)
        for l,f,b_ in feet: r.metal('다리',turn(l-union(fork)-bar,i),(u*5,v*5,-2),col='6e7080',b=.16); r.metal('버팀대',turn(b_-l-bar,i),(u*4,v*4,-1),col='4a4b53',b=.1); r.metal('발',turn(f,i),(u*5,v*5,-4),col='6e7080',b=.12)

# ---- 논리 회로 계열: 낮은 상자 위에 비탈진 테를 두르고 그 속에 한 단 낮은 어두운 화면
def bspk(w,h,d):
    """통화기: 왼쪽은 소리 구멍 살, 오른쪽은 작은 화면과 단추 둘"""
    y0=-w/2+.3; y1=w*.16; z0,z1=.32,h-.32; L=[(bx(0,d*.6,-w/2,w/2,0,h)-bx(d*.12,9,y0,y1,z0,z1)-bx(d*.3,9,y1+.36,w/2-.3,h*.52,z1),'mid',.07),(bx(0,d*.16,y0,y1,z0,z1),'black',0),(bx(d*.2,d*.36,y1+.38,w/2-.32,h*.54,z1-.02),'accent',0)]; n=max(int((z1-z0)/.5),3); s=(z1-z0)/n
    L+=[(bx(d*.1,d*.46,y0,y1,z0+s*(i+.5)-.1,z0+s*(i+.5)+.1),'light',0) for i in range(n)]; c=(y1+.36+w/2-.3)/2; q=min(.24,(w/2-.66-y1)*.2)
    return L+[(cyl((d*.5,c+t*q*1.7,h*.3),(d*.86,c+t*q*1.7,h*.3),q,10),'accent' if t>0 else 'steel',0) for t in(-1,1)]
SD.KIT.update(bspk=bspk)
def chip(r,zd,zr,out,top,inn,zp,corner,ring_col='b0b9c0'):
    """받침 상자, 네 귀퉁이의 쇠, 비탈진 테, 어두운 화면. 반환 (몸체, 테)"""
    k,H=r.k,r.H; tl=k.tile(EDGE); cq=[corner.rotate(90.*i)^tl for i in range(4)]; cp=union([prism(c-S.grow(out,.03),zd-1.25,zd+.3) for c in cq]); base=prism(tl,0,zd)-prism(union2(cq)-S.grow(out,.03),zd-1.25,99); ring=prism(out,zd-.02,zr)+loft(out,zr,top,H)-prism(inn,-1,99); r.metal('몸체',base,col='4a4b53',b=.14,rough=.6,metal=.5); r.metal('귀퉁이 쇠',cp,(0,0,2),col='6e7080',b=.16)
    r.add('화면 판',prism(S.grow(inn,.05),zd-.4,zp),'3c3d45',(0,0,2),b=.03,rough=.32,metal=.3); return base+cp,ring
@b('memory-cell')
def mcell(r):
    """상자 위의 밝은 테에 보라색 마디 넷이 끼워져 있고, 그 속의 화면에 기억 소자 막대 둘"""
    k,H=r.k,r.H; zd,zr,zp=5.2,5.75,H-.5; out,top,inn=oct_(12,8.4),oct_(8.8,6.),oct_(8,5.4); r.H=H-.07; body,ring=chip(r,zd,zr,out,top,inn,zp,S.rect(2,2,9,9)); r.H=H; r.metal('밝은 테',ring,(0,0,4),col='b0b9c0',b=.12,ghost=True)
    big=(loft(S.grow(out,.08),zr+.02,S.grow(top,.08),H)-prism(S.grow(inn,-.07),-1,99))-ring
    for i in range(4): u,v=SIDE[i]; r.paint('보라 마디',big^prism(turn(S.rect(-1,1.5,1,9),i),zr,99),k.mid('bf92f8','8a73c6'),(u*2,v*2,5),b=.06,ghost=True)
    for s in(-1,1): r.paint('기억 소자',plate(pp((-6*s,4.6),(-4.6*s,6),(-2*s,6),(-2*s,-6),(-4.6*s,-6),(-6*s,-4.6)),zp,H-.06,.1),'bf92f8',(s*.8,0,7),b=.06,ghost=True)
    fin(r,body,0.,zd,own=True)
@b('message')
def messg(r):
    """상자 위의 밝은 테와 그 속의 화면, 화면에 뜬 글줄 두 개"""
    k,H=r.k,r.H; zd,zr,zp=5.2,5.75,H-.5; out,top,inn=oct_(12,8.4),oct_(8.8,6.),oct_(8,5.4); body,ring=chip(r,zd,zr,out,top,inn,zp,S.rect(2,2,9,9)); r.metal('밝은 테',ring,(0,0,4),col='b0b9c0',b=.12,ghost=True)
    for s in(-1,1): r.paint('글줄',plate(pp((-6,2*s),(6,2*s),(6,4.8*s),(4.8,6*s),(-4.8,6*s),(-6,4.8*s)),zp,H-.1,.1),'bf92f8',(0,s*.8,7),b=.06,ghost=True)
    fin(r,body,0.,zd,own=True)
plan('memory-cell|B30p+|rack|rack','message|B30p+|bspk|cable')
plan('memory-bank|B30p+|rack rack|fins')
@b('memory-bank')
def mbank(r):
    """상자 위의 밝은 테를 보라색 빗금 띠 여덟이 물고, 그 속에 기억 소자 막대 넷이 나란히 꽂혀 있다. 막대마다 가운데가 잘록하고 양 끝은 회색 쇠"""
    k,H=r.k,r.H; zd,zr,zp=6.1,6.75,H-1.; out,top,inn=oct_(28,24),oct_(23.9,19.6),oct_(23,18.8); r.H=H-.09; body,ring=chip(r,zd,zr,out,top,inn,zp,S.rect(6,6,17,17)); r.H=H; r.metal('밝은 테',ring,(0,0,4),col='b0b9c0',b=.16,ghost=True)
    big=(loft(S.grow(out,.1),zr+.03,S.grow(top,.1),H)-prism(S.grow(inn,-.08),-1,99))-ring; band=pp((-15.5,29),(-7.5,29),(-13,22.5),(-21,22.5))
    for i in range(4):
        u,v=SIDE[i]
        for c in(band,band.mirror((1,0))): r.paint('보라 빗금 띠',big^prism(turn(c,i),zr,99),k.mid('bf92f8','8a73c6'),(u*3,v*3,5),b=.08,ghost=True)
    for x,m in((-16.5,1),(-5.5,-1),(5.5,1),(16.5,-1)):
        q=lambda P:pp(*[(x+m*a,b_) for a,b_ in P]); r.metal('막대 끝쇠',prism(q([(-2.5,-22.8),(2.5,-22.8),(2.5,22.8),(-2.5,22.8)]),zp,zp+.3),(x*.05,0,6),col='6e7080',b=.06,ghost=True)
        r.paint('막대 잘록한 가운데',prism(q([(-2.4,-6),(2.4,-6),(2.4,6),(-2.4,6)]),zp+.28,zp+.52),'8a73c6',(x*.05,0,8),b=.04,ghost=True); up=q([(-2.5,2),(.5,2),(2.5,4),(2.5,20),(-.5,20),(-2.5,18)])
        for c in(up,up.mirror((0,1))): r.paint('기억 소자 막대',plate(c,zp+.28,H-.05,.1),'bf92f8',(x*.05,S.centre(c)[1]*.15,10),b=.08,ghost=True)
    fin(r,body,0.,zd,own=True)

plan('mechanical-pump|B28p|port|bwheel')
@b('mechanical-pump')
def mpump(r):
    """귀를 깎은 비탈 지붕을 네 귀퉁이의 둥근 통이 뚫고 올라오고, 가운데에 구리 고리가 솟아 그 우물에 퍼 올린 액체가 고인다"""
    k,H=r.k,r.H; e=k.H/8-EDGE; O=oct_(16,12.6)^k.tile(EDGE); w=1.75; zd=H-1.75; ze=zd-1.9; roof=prism(O,0,ze)+loft(O,ze,S.grow(O,-w),zd); cu=tint(k,k.sym(k.fam>1)); well=oct_(4,2.2); zz=lambda y:ze+(zd-ze)*min(max((e-y)/w,0),1)
    cans=[(x*2,y*2) for x in(-1,1) for y in(-1,1)]; tank=lambda x,y,g=0.:prism(disc(x,y,1.12+g,20),2,zd+.02)+loft(disc(x,y,1.12+g,20),zd+.02,disc(x,y,.86+g,20),zd+.3); ring=prism(oct_(8,5.2),zd-.5,zd+.35)+loft(oct_(8,5.2),zd+.35,oct_(5.2,3.),H)-prism(well,-1,99)
    r.metal('지붕',roof-prism(well,ze-.2,99),b=.18)
    fin(r,roof,w,zd,own=True)
    for x,y in cans: r.metal('귀퉁이 통',(tank(x,y)-prism(oct_(8,5.2),-1,99))^prism(k.tile(-9),ze-.35,99),(x*1.2,y*1.2,3),col='989aa4',b=.1)
    r.paint('구리 고리',ring,cu,(0,0,7),b=.12,rough=.42,metal=.6); r.metal('우물 바닥',prism(S.grow(well,.06),zd-1.,H-1.25),(0,0,4),col='565666',b=.03,rough=.6,metal=.4)
    for i in range(4):
        u,v=SIDE[i]; t=M.hull_points(np.array([(x,y,z) for x,y in((-1,e),(1,e),(0,2.95)) for z in(zz(y)-.5,zz(y)+.3)])); r.paint('구리 쐐기',turn(t^prism(O,ze-.35,99),i),cu,(u*3,v*3,2),b=.08,ghost=True)

plan('melter|B28p+|bspout|bhop')
@b('melter')
def melt2(r):
    """비탈 지붕 위에 붉은 X자 도가니 테가 네 모서리를 타고 눕고, 깔때기처럼 꺼진 가운데 구멍 속에 광재가 고인다"""
    k,H=r.k,r.H; e=k.H/8-EDGE; O=k.tile(EDGE)-auto.corner(k,EDGE,.45); w=1.6; zd,ze,zf=8.45,6.45,6.5; hol,rid=oct_(4,2),oct_(7,3.6); red=k.mid('fdb380','bc5452'); roof=prism(O,0,ze)+loft(O,ze,S.grow(O,-w),zd)
    well=loft(hol,H-1.,rid,H+.01)+prism(hol,zf,H-.99); r.metal('비탈 지붕',roof-prism(S.grow(hol,.3),zf-.2,99),col='858b96',b=.18)
    fin(r,roof,w,zd,own=k.fam>1); r.fam=k.fam
    core=prism(oct_(9,4.7),zd-1.2,H-.85)+loft(oct_(9,4.7),H-.85,S.grow(rid,.12),H); arms=[M.hull_points(np.array([(x*(d-s*q)/1.41421,y*(d+s*q)/1.41421,z) for q in(-1,1) for d,s,z in((1.5,.3,H-.2),(3.6,.3,8.35),(1.5,1.06,H-.75),(3.42,1.06,7.8),(3.89,.45,7.8),(1.5,1.06,6.6),(3.42,1.06,6.6),(3.89,.45,6.6))])) for x,y in DIAG]
    r.paint('붉은 도가니 테',core+union(arms)-well-prism(S.grow(hol,.27),0,H-1.06),red,(0,0,6),b=.13,rough=.5,metal=.35); r.add('도가니 속',prism(S.grow(hol,.3),zf-.3,H-1.05)-prism(hol,zf,99),'5a3a36',(0,0,3),b=.03,rough=.75,metal=.2)
    for i in range(4):
        u,v=SIDE[i]; zz=lambda y:ze+(zd-ze)*min(max((e-y)/w,0),1); t=M.hull_points(np.array([(x,y,z) for x,y in((-1,e),(1,e),(0,2.95)) for z in(zz(y)-.5,zz(y)+.3)])); r.metal('처마 쐐기',turn(t^prism(O,ze-.35,99),i),(u*3,v*3,2),col='a9b0b8',b=.08,ghost=True)
    win(r,H-1.15)

# ---- 따로 도는 부품
@b('oil-extractor-top')
def oiltop(r):
    """시추 축의 머리. 아래 플랜지와 잘록한 목 위에 넓은 뚜껑이 얹히고, 뚜껑 둘레의 연두색 비탈 안쪽은 우묵하게 꺼져 있다"""
    k,H=r.k,r.H; out,rim,inn,pit=oct_(20,9.6),oct_(16,6.6),oct_(11,4.2),oct_(8,2.); z1,z2=H-1.25,H-2.7; pan=loft(pit,H-1.05,inn,H+.01); cap=prism(out,z2+.5,z1)+loft(S.grow(out,-.75),z2-.25,out,z2+.5)
    r.metal('뚜껑',cap,col='989aa4',b=.16); band=prism(out,z1+.03,z1+.16)+loft(out,z1+.16,rim,H)-prism(S.grow(rim,-.04),-1,99); r.paint('연두색 비탈 테',band,k.mid('edf2a8','9cb664'),(0,0,3),b=.12)
    r.metal('윗판',prism(S.grow(rim,-.06),z1,H-.12)-pan,(0,0,5),col='989aa4',b=.12); r.metal('가운데 판',prism(S.grow(pit,.1),z1-.3,H-1.02),(0,0,7),col='989aa4',b=.05)
    neck=oct_(13.4,5.6); r.metal('목',prism(neck,.6,z2),(0,0,-2),col='6e7080',b=.14); r.metal('받침 테',prism(oct_(17.6,8),0,.62)+loft(oct_(17.6,8),.62,oct_(15.6,7),1.),(0,0,-5),col='6e7080',b=.12)
    for i in range(8):
        a=45.*i; g=poly_y([(3.1,.8),(4.15,.95),(4.15,1.35),(3.55,z2-.5),(3.95,z2-.1),(3.1,z2-.1)],-.3,.3).rotate((0,0,a)); r.metal('보강 날개',g,(math.cos(math.radians(a))*1.5,math.sin(math.radians(a))*1.5,-2),col='989aa4',b=.08)
def rsq(h,q,n=3,y=0.,x=0.):
    """모서리를 반지름 q로 둥글린 네모(반폭 h). n: 모서리 하나의 마디 수"""
    return C([np.array([(x+sx*(h-q)+q*math.cos(math.radians(b_+90.*t/n)),y+sy*(h-q)+q*math.sin(math.radians(b_+90.*t/n))) for sx,sy,b_ in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)) for t in range(n+1)])])
def reach(c,o,a):
    """점 o에서 방향 a로 나아가 윤곽 c와 만나는 거리"""
    d=np.array([math.cos(a),math.sin(a)]); best=0.
    for p in c.to_polygons():
        for u,v in zip(p,np.roll(p,-1,0)):
            e=v-u; k_=d[0]*e[1]-d[1]*e[0]
            if abs(k_)<1e-9: continue
            w=u-o; t=(w[0]*e[1]-w[1]*e[0])/k_; q=(w[0]*d[1]-w[1]*d[0])/k_
            if t>0 and -1e-6<=q<=1+1e-6: best=max(best,t)
    return best
def fangs(c,o,A,z,w=.4,tip=.27,deep=1.1):
    """좁아진 밑동 둘레의 굵은 이빨. 위 윤곽 c 안에 숨어 위에서는 보이지 않는다"""
    L=[]; o=np.array(o,float)
    for a in A:
        u,v=np.array([math.cos(a),math.sin(a)]),np.array([-math.sin(a),math.cos(a)]); R_=reach(c,o,a); g=lambda d,s_,h:(*(o+u*d+v*s_),h); L.append(M.hull_points(np.array([g(d,s_*k_,h) for s_ in(-1,1) for d,k_,h in((R_-deep-.3,w,0),(R_-.34,tip,0),(R_-.1,w,z+.12),(R_-deep-.3,w,z+.12))])))
    return union(L)^prism(S.grow(c,-.04),-1,99)
@b('mechanical-drill-rotator')
def mrot2(r):
    """둥근 날 넷. 안쪽 반은 바깥으로 완만하게 내려가고 바깥 반은 평평하며, 가운데에 반달 꼴의 기운 판이 붙는다. 좁아진 밑동 둘레에 굵은 이빨 여덟"""
    k,H=r.k,r.H; col=tint(k,k.hexs('b18768')); ym=5.; zm=H-.62; c=rsq(2.,1.25,4,ym); lo=1.35; body=loft(S.grow(c,-.75),0,S.grow(c,-.3),lo)+prism(c,lo,99)
    top=M.hull_points(np.array([(x,y,z) for x in(-9,9) for y,z in((2.9,-1),(ym+.001,-1),(2.9,H),(3.2,H),(ym+.001,zm))]))+prism(S.rect(-9,ym,9,8),-1,zm); A_=np.linspace(0,math.pi,9)
    head=body^top; teeth=fangs(c,(0,ym),[math.pi*(j+.5)/4 for j in range(8)],lo)-head; moon=M.hull_points(np.array([(math.cos(t)*1.02,ym+.03+math.sin(t)*1.02,z) for t in A_ for z in(zm-.2,zm+.08+.34*math.sin(t))]))
    for i in range(4): u,v=SIDE[i]; r.metal('구리 날',turn(head,i),(u*3,v*3,0),col=col,b=.12); r.metal('굵은 이빨',turn(teeth,i),(u*3,v*3,-2),col=np.clip(col*1.12,0,1),b=.07); r.metal('반달 판',turn(moon,i),(u*3,v*3,3),col=np.clip(col*.9,0,1),b=.07,ghost=True)
@b('oil-extractor-rotator')
def oilrot(r):
    """땅을 깎는 날 넷. 안쪽의 V자 턱에서 바깥으로 완만하게 내려가고, 둥글게 닫힌 바깥 끝의 윗면에 꺾쇠 꼴 홈이 팬다. 바깥 끝 밑에는 굵은 이빨 셋"""
    k,H=r.k,r.H; P=[(0,6),(8,14),(8,21),(11,24),(11,31),(6,36),(-6,36),(-11,31),(-11,24),(-8,21),(-8,14)]; c=pp(*P); q=lambda y:4.95-(y-11)/25*1.55; lo=1.5; zf=2.75; wide=M.hull_points(np.array([(x,y/4,z) for x in(-9,9) for y in(0,60) for z in(-9,q(y))]))
    vb=pp((0,6),(8,14),(8,18.6),(0,10.8),(-8,18.6),(-8,14)); dig=prism(pp((0,24),(4,28),(4,31),(-4,31),(-4,28)),zf,99)+M.hull_points(np.array([(x/4,y/4,z) for x in(-4,4) for y,z in((31,zf),(36.4,q(36.4)),(31,9),(36.4,9))])); body=loft(S.grow(c,-.62),0,S.grow(c,-.3),lo)+prism(c,lo,99); head=(body^wide)-dig-prism(vb,3.4,99)
    lip=prism(vb,3.38,99)^M.hull_points(np.array([(x,y/4,z) for x in(-9,9) for y,z in((5.9,-1),(19,-1),(5.9,H),(19,H-.62))])); teeth=fangs(c,(0,7.),[math.radians(90+t) for t in(-52,0,52)],lo,.42,.3)-head
    for i in range(4): u,v=SIDE[i]; r.metal('깎는 날',turn(head,i),(u*3,v*3,0),col='8f959f',b=.13); r.metal('V자 턱',turn(lip,i),(u*2,v*2,3),col='a9adb7',b=.12); r.metal('굵은 이빨',turn(teeth,i),(u*3,v*3,-2),col='b0b9c0',b=.07)
plan('phase-conveyor|B26p|bcoil|bchute')
@b('phase-conveyor')
def pconv(r):
    """비탈 지붕을 이어 올라간 주황 테와, 그 안으로 얕게 꺼진 회색 접시. 물건은 좌우의 문으로 드나들고 앞뒤 벽의 코일이 위상 전송을 맡는다"""
    k,H=r.k,r.H; tl=k.tile(EDGE)-auto.corner(k,EDGE,.4); w=.83; zd,ze=H-1.45,H-2.75; o,i_,c=oct_(12,9.4),oct_(8.3,6.2),oct_(5.2,3.4); body=prism(tl,0,ze)+loft(tl,ze,oct_(12.35,10.4),zd); pan=loft(c,H-.85,i_,H+.01)
    r.metal('몸체',body-prism(S.grow(c,.5),zd-.6,99),b=.18); fin(r,body,w,zd,own=True); ring=prism(o,zd-.02,zd+.12)+loft(o,zd+.12,S.grow(i_,.1),H)-pan-prism(S.grow(c,.3),zd-1,H-.95); r.paint('주황 테',ring-prism(S.grow(i_,-.14),-1,99),k.mid('ffd27e','d4806b'),(0,0,5),b=.12)
    r.metal('회색 접시',prism(S.grow(i_,-.13),zd-.3,H-.06)-pan,(0,0,3),b=.08); r.metal('가운데 판',prism(S.grow(c,-.02),H-1.2,H-.72),(0,0,7),col='989aa4',b=.1)

# ---- 방벽
def xwall(r,col,name):
    """큰 방벽: 낮은 모임지붕 위에 네 귀퉁이 고리를 띠로 이은 두꺼운 틀이 얹히고, 고리의 구멍과 가운데 둘레로 지붕의 비탈이 보인다. 가운데는 바깥으로 내려가는 둥근 꼭지"""
    k,H=r.k,r.H; k.fam=np.where(k.al,0,-1); tl=k.tile(EDGE)-auto.corner(k,EDGE,.4); e=k.H/8-EDGE; ze,zm,zt=H-2.25,H-1.05,H-.42; q=[(-16,20.5),(-12,20.5),(-9,17.5),(-9,14.5),(-14.5,9),(-17.5,9),(-20.5,12),(-20.5,16)]
    lat=ring4((-20,28.5),(-14,28.5),(-6,20.5),(6,20.5),(14,28.5),(20,28.5)); ho=[turn(pp(*q),i) for i in range(4)]; basin=oct_(12.6,6.4); top=S.rect(-5.,-5.,5.,5.); kw=dict(rough=.42,metal=.55)
    base=prism(tl,0,ze)+loft(tl,ze,top,zm); r.add('몸체',base-prism(basin,zm-.85,99),col,b=.2,**kw); fin(r,base,0.,ze)
    fr=prism(lat-basin-union2(ho),ze-.6,zt); r.add(name,fr-base,col,(0,0,4),b=.18,**kw); r.add('가운데 꼭지',prism(S.grow(basin,.05),zm-1.1,zm-.8)+loft(S.grow(basin,-.02),zm-.82,disc(0,0,1.28,16),H),col,(0,0,7),b=.14,**kw)
@b('phase-wall-large')
def pwl(r): xwall(r,tint(r.k,r.k.hexs('efc998')),'위상 직물 틀')
@b('plastanium-wall-large')
def plwl(r): xwall(r,tint(r.k,r.k.hexs('cbd87e')),'플라스터늄 틀')
@b('phase-wall')
def pwall(r):
    """귀를 깎은 비탈 지붕 위의 두툼한 고리와 그 속의 얕은 홈"""
    k,H=r.k,r.H; k.fam=np.where(k.al,0,-1); tl=k.tile(EDGE)-auto.corner(k,EDGE,.45); zd=H-.95; w=.95; col=tint(k,k.hexs('efc998')); body=prism(tl,0,zd-1.2)+loft(tl,zd-1.2,S.grow(tl,-w),zd); hol=oct_(4,2.); kw=dict(rough=.42,metal=.55); r.add('몸체',body-prism(S.grow(hol,-.02),zd-.06,99),col,b=.18,**kw); fin(r,body,w,zd)
    o=lambda a,s:oct_(a,s); ring=prism(o(8,4.4),zd-.02,zd+.3)+loft(o(8,4.4),zd+.3,o(6.9,3.8),H)-loft(hol,zd+.2,o(5.1,2.6),H+.01)-prism(hol,-1,99); r.add('밝은 고리',ring,'f1e8d2',(0,0,5),b=.1,rough=.4,metal=.35)
plan('phase-wall|B24p+|bmirr|bmirr','phase-wall-large|B30p+|bmirr bmirr|bmirr bmirr','plastanium-wall-large|B30p+|bins bins|bins bins')

plan('multi-press|B30p+|jack2 bchute2 jack2|pipes2 stack2 pipes2')
@b('multi-press')
def mpress(r):
    """넓은 몸통 위로 한 단 좁아지는 받침, 그 위에 네 팔이 바깥으로 내려가는 십자 누름틀. 팔마다 길쭉한 구멍이 있고 가운데에 누르는 축이 솟는다. 팔 사이 네 귀는 우묵한 칸, 둘레의 검은 죔쇠는 어깨 모서리에서 끝난다"""
    k,H=r.k,r.H; e=k.H/8-EDGE; tl=k.tile(EDGE); zd,ze,zb,zf,zh=11.,8.72,14.7,13.75,H-.75; dk='515050'; rim=oct_(40,31); inn=oct_(36,28); sq=oct_(24.3,22.6)
    notch=union(around(M.hull_points(np.array([(x/4,y/4,z) for s in(-1,1) for x,y,z in((8.1*s,36.2,zd-.02),(6*s,32,zd-.75),(8.1*s,36.2,zd+3),(6*s,32,zd+3))]))))
    base=prism(tl,0,ze)+loft(tl,ze,rim,zd); mid=loft(inn,zd,sq,zb); pock=union(around(loft(pp((-20,8),(-8,8),(-8,20),(-20,20)),zf,pp((-24,4),(-4,4),(-4,24),(-24,24)),zb+.01)+prism(pp((-20,8),(-8,8),(-8,20),(-20,20)),zf,zf+.2)))+union(around(union([prism(pp((8*q,17),(8*q,20),(4*q,27),(4*q,30),(6.6*q,30),(11.2*q,22),(11.2*q,17)),zf+.02,99) for q in(-1,1)])))      # 팔 끝 둘레의 좁은 골
    za=lambda y:zh-max(y-8,0)/19*(zh-zb+.15); arm=M.hull_points(np.array([(x*s/4,y/4,z) for s in(-1,1) for x,y in((8,0),(8,8),(8,20),(4,27)) for z in(zf-.6,za(y))])); ov=[(-2,8.5),(2,8.5),(4,10.5),(4,15),(1,19.5),(-1,19.5),(-4,15),(-4,10.5)]
    dig=M.hull_points(np.array([(x/4,y/4,z) for x,y in ov for z in(za(y)-.6,za(y)+3)])); plug=M.hull_points(np.array([(x*1.02/4,(y*1.01-.1)/4,z) for x,y in ov for z in(za(y)-1.1,za(y)-.55)])); cross=union(around(arm))
    r.metal('몸체',base-seat(inn,zd)-notch,b=.22); r.metal('둘째 단',mid-pock-notch-cross,(0,0,4),b=.2)
    fin(r,base,2.,zd,own=True)
    r.metal('십자 누름틀',cross-union(around(dig)),(0,0,8),col='a4a8b2',b=.16)
    for i in range(4):
        u,v=SIDE[i]; r.metal('길쭉한 구멍',turn(plug,i)-prism(S.rect(-1.,-1.,1.,1.),0,99),(u*2,v*2,8),col='3c3c40',b=.03,rough=.75,metal=.2)
        zr=lambda y:zd if y<=40 else ze+(e*4-y)/(e*4-40)*(zd-ze); cl=lambda P:M.hull_points(np.array([(x/4,y/4,z) for x,y in P for z in(zr(y)-.5,zr(y)+.42)])); E_=e*4
        m1=cl([(-7.8,40),(7.8,40),(7.8,36),(-7.8,36)])+cl([(-7.8,E_),(7.8,E_),(7.8,40),(-7.8,40)]); r.paint('검은 가운데 죔쇠',turn(m1,i),dk,(u*4,v*4,2),b=.14,rough=.5,metal=.45,ghost=True)
        for s in(-1,1):
            m2=cl([(-23.8*s,40),(-12*s,40),(-15.6*s,36),(-23.8*s,36)])+cl([(-23.8*s,E_),(-12*s,E_),(-12*s,40),(-23.8*s,40)]); r.paint('검은 옆 죔쇠',turn(m2,i),dk,(u*4,v*4,2),b=.14,rough=.5,metal=.45,ghost=True)
    r.metal('누르는 축',prism(oct_(6.2,2.8),zh-.02,zh+.2)+prism(disc(0,0,1.02,18),zh,H-.18)+loft(disc(0,0,1.02,18),H-.18,disc(0,0,.8,18),H),(0,0,12),col=dk,b=.08)

# ---- 보강 블록
def bslots(w,h,d):
    """변의 홈 속 벽에 판 가로 틈(파내기만 하므로 위에서 보이지 않는다)"""
    n=max(int(h/1.25),2); s=h/n; return [(bx(-.8,.4,-w/2+.75,w/2-.75,s*i+s*.28,s*i+s*.72),'cut',0) for i in range(n)]
SD.KIT.update(bslots=bslots,bnull=lambda w,h,d:[])      # bnull: 비워 두는 칸
def finn(r,body,zd,notch,fill_=False,**kw):
    """변에 홈이 난 건물의 옆면. 홈을 메운 윤곽으로 벽을 짜고, 받침과 부속에서 홈 자리를 다시 비운다"""
    k=r.k; al=k.al; full=k.al.copy(); lab=~al; from_=ndi.label(lab)[0]; H_,W_=al.shape
    for i in range(1,from_.max()+1):
        ys,xs=np.where(from_==i); cx,cy=abs(xs.mean()+.5-W_/2)/(W_/2),abs(ys.mean()+.5-H_/2)/(H_/2)
        if min(cx,cy)<.62: full[from_==i]=True       # 귀퉁이가 아닌 자리의 홈
    k.al=full
    if fill_: fl=(prism(k.cs(k.sym(full))^k.tile(EDGE),0,zd)^notch); r.P[0].m=r.P[0].m+fl; body=body+fl
    try: fin(r,body,0.,zd,**kw)
    finally: k.al=al
    for p in r.P:
        if fill_ or p.name in('받침','옆면 부속','귀퉁이 기둥','들어간 벽'): p.m=p.m-notch
    r.P=[p for p in r.P if not p.m.is_empty()]
def diagwall(r,nm,w,ins=0.):
    """깎인 귀퉁이의 비스듬한 벽에 옆면 부속을 붙인다(skin은 네 변에만 붙인다)"""
    sd=r.side; k=r.k; zd,zs=sd['zd'],sd['zs']; z0=min(max(.11*zd,.7),1.3)+.1; h=zs-.06-z0; mainL=np.array(F.unlab(np.median(k.o.base[(k.fam==r.main)&k.al],0))); pt=lambda c:np.concatenate(c.to_polygons()); G_={}
    for j in range(4):
        d=np.array([math.cos(math.radians(45+90*j)),math.sin(math.radians(45+90*j))]); a,b_=float((pt(sd['N'])@d).max()),float((pt(sd['O'])@d).max())
        for m,mt,bv in SD.KIT[nm](w,h,b_-a-.05): G_.setdefault((mt,bv),[]).append(m.translate((a,0,z0)).rotate((0,0,45.+90*j)))
    ac=SD.accent_col(r)
    for (mt,bv),L in G_.items():
        if mt=='cut': continue
        col,ro,me=(np.clip(mainL*.86,0,1),.42,.7) if mt=='self' else (ac,.45,.35) if mt=='accent' else (np.array(k.rgb(SD.MAT[mt][0])),*SD.MAT[mt][1:]); r.add('옆면 부속',union(L)^prism(S.grow(sd['O'],-.03),0,99),col,(0,0,-3),bv,ro,me)
def lattice_block(r,out,fo,fi,ho,pl,ze,zs,zf,z2,hip,crown,base2,diag,fill_=False):
    """모임지붕 위에 구멍 난 틀과 가운데 판을 얹은 덩어리. out 윤곽, fo/fi 틀의 바깥과 안, ho 틀의 구멍, pl 가운데 판. ze 어깨, zs 지붕이 닿는 높이(hip에서), zf 틀의 윗면, z2 가운데 받침의 높이"""
    k,H=r.k,r.H; O=out^k.tile(EDGE); base=prism(O,0,ze)+loft(O,ze,hip,zs); hill=loft(base2,zs-.05,crown,z2); r.metal('몸체',base,col='6e7080',b=.2); notch=prism(k.tile(-3)-S.grow(O,.02),-1,99)
    finn(r,base,ze,notch,fill_,own=True); diagwall(r,*diag); fr=prism((fo-fi-union2(ho))^S.grow(O,-.05),ze-.9,zf)-base; r.metal('돋은 틀',fr,(0,0,4),col='767988',b=.2); r.metal('가운데 비탈',hill,(0,0,6),col='6e7080',b=.2); r.metal('가운데 판',prism(pl,z2-1.,H-.0)-prism(S.grow(crown,-.4),0,z2-.02),(0,0,9),col='767988',b=.2)
plan('reinforced-block-3|B30p|armor6 bslots5 armor6|brace6 bslots5 brace6','reinforced-block-5|B30p|armor bslots brace bslots brace bslots armor|brace bslots armor bslots armor bslots brace')
@b('reinforced-block-3')
def rb3(r):
    out=ring4((-34.5,48),(-10.5,48),(-5.5,43),(5.5,43),(10.5,48),(34.5,48)); fo=ring4((-29.5,40),(-14.5,40),(-13,38.5),(-17.5,34),(-12,28.5),(-6.5,34),(-3.5,31),(3.5,31),(6.5,34),(12,28.5),(17.5,34),(13,38.5),(14.5,40),(29.5,40)); fi=ring4((-19,27.5),(-12,20.5),(-9.5,23),(9.5,23),(12,20.5),(19,27.5)); ho=[turn(pp((-31,22.5),(-35.5,27),(-27,35.5),(-22.5,31)),i) for i in range(4)]; pl=ring4((-11.5,16),(-7,11.5),(-4.5,14),(4.5,14),(7,11.5),(11.5,16))
    lattice_block(r,out,fo,fi,ho,pl,9.4,11.5,12.2,14.45,oct_(26,24),oct_(15,13),oct_(24.5,22),('armor',4.3))
@b('reinforced-block-5')
def rb5(r):
    out=ring4((-56.5,80),(-39.5,80),(-34.5,75),(-29.5,75),(-24.5,80),(-8.5,80),(-3.5,75),(3.5,75),(8.5,80),(24.5,80),(29.5,75),(34.5,75),(39.5,80),(56.5,80)); fo=ring4((-50.5,65),(-43.5,65),(-33.5,55),(-31.5,55),(-21.5,65),(-13.5,65),(-8.5,60),(8.5,60),(13.5,65),(21.5,65),(31.5,55),(33.5,55),(43.5,65),(50.5,65)); fi=ring4((-16.5,41),(-25,49.5),(-25,51.5),(-19.5,57),(-16.5,57),(-6.5,47),(6.5,47),(16.5,57),(19.5,57),(25,51.5),(25,49.5),(16.5,41))
    ho=[turn(pp((-51,34.5),(-51,37.5),(-37.5,51),(-34.5,51),(-27,43.5),(-27,41.5),(-41.5,27),(-43.5,27)),i) for i in range(4)]; pl=ring4((-7,20.5),(-12.5,26),(-2.5,36),(2.5,36),(12.5,26),(7,20.5)); lattice_block(r,out,fo,fi,ho,pl,9.6,11.9,12.7,r.H-.6,oct_(42,30),oct_(35.4,2.4),oct_(46,19),('armor',7.6))
plan('regen-projector|B32p|tank2 bcoil2 tank2|pipes2 gauge1 pipes2')
@b('regen-projector')
def regen(r):
    """바깥 테의 마루에서 안으로 내려가는 골, 그 가운데에 분화구처럼 솟은 고리. 골의 대각선 네 곳과 고리 한가운데가 뚫린 창이라 그 속의 수소와 빛이 보인다. 변마다 파란 집게가 테에서 고리의 비탈까지 걸친다"""
    k,H=r.k,r.H; e=k.H/8-EDGE; O=outline(k); zr,ze,zv,zt=9.,7.2,7.75,9.75; bl=tint(k,k.hexs('8ca8e8')); four=lambda c:union2([turn(c,i) for i in range(4)])
    wn=four(pp((13,20.5),(13,25.5),(15.5,28),(28,15.5),(25.5,13),(20.5,13))); dia=pp((0,8.5),(8.5,0),(0,-8.5),(-8.5,0)); lip=pp((8,20.2),(8,17.5),(17.5,8),(20.2,8),(23.6,11.4),(23.6,13),(20.5,13),(13,20.5),(13,23.6),(11.4,23.6)); pit=well(r,'창 속',wn+dia,5.6,7.6,.18)
    rim,ri,flo=oct_(40,27.5),oct_(39,14.5),oct_(32,11.5); base=prism(O,0,ze)+loft(O,ze,rim,zr)-loft(flo,zv,ri,zr+.01); ring=loft(oct_(32,10.8),zv-.05,oct_(15,4),H); bowl=loft(dia,H-2.,oct_(12.8,3.2),H+.01)
    r.metal('바깥 테',base-pit-seat(oct_(31,10),zv),col='7a7c89',b=.2); fin(r,base+ring,2.,zr,own=True); diagwall(r,'panel',3.)
    ring=ring-pit-bowl-prism(four(lip),zt-.6,99); r.metal('가운데 고리',ring,(0,0,6),col='7a7c89',b=.2)
    zz=lambda y:zr-max(y/4-10,0)/(e-10)*(zr-ze); E_=e*4
    for i in range(4):
        u,v=SIDE[i]; r.metal('창틀',turn(prism(lip,zv,zt),i+3)-ring,(DIAG[(i+3)%4][0]*2,DIAG[(i+3)%4][1]*2,7),col='8b8d99',b=.12); r.metal('모서리 판',turn(prism(pp((22.5,38),(19,34.5),(34.5,19),(38,22.5),(38,27.5),(27.5,38)),zr-.5,zr+.26),i+3),(DIAG[(i+3)%4][0]*4,DIAG[(i+3)%4][1]*4,4),col='8b8d99',b=.12)
        t=.4; H_=lambda P:M.hull_points(np.array([(x/4,y/4,z) for x,y,z in P])); cl=H_([(s*9,y,z) for s in(-1,1) for y,z in((E_,ze-.0),(E_,ze+t),(40,zr+t),(40,ze))])+H_([(s*9,y,z) for s in(-1,1) for y in(40,32) for z in(zv-.3,zr+t)])+H_([(s*w,y,z) for s in(-1,1) for w,y,z in((9,32,zv-.3),(9,32,zr+t),(3,26,zr+t+.36),(3,26,zv+.4))])
        r.paint('파란 집게',turn(cl^prism(O,ze-.02,99),i),bl,(u*5,v*5,6),b=.14)
        for s in(-1,1): pd=H_([(s*x,y,zz(y)+h) for x,y in((16,E_),(24,E_),(24,44),(17,37),(13,41),(13,43),(17,40),(24,40)) for h in(-.45,.32)]); r.paint('파란 쐐기',turn(pd^prism(O,ze-.02,99),i),bl,(u*5,v*5,4),b=.1)
    win(r,8.2)

# ---- 화물이 드나드는 문이 열린 모양(@g). 문이 없는 본체는 저절로 조립한 것을 그대로 쓰고, 문이 난 변만 새로 짠다
def under_(m,a,bx_,cy_):
    """m에서 평면 z=a+bx_*x+cy_*y 아래만 남긴다"""
    n=np.array([bx_,cy_,-1.]); l=float(np.linalg.norm(n)); return m.trim_by_plane(tuple(n/l),-a/l)
def build_low(r,drop):
    """auto.build와 같되 문이 난 변의 옆면 부속을 drop만큼 낮게 세워 문턱이 들어갈 자리를 남긴다"""
    old=SD.skin
    def f(q):
        c=S.disc(0,0,1.4,12); b=q.body; z=Q.tops(b,S.disc(0,0,1.2,12))[0]-drop; q.body=b-prism(c,z,99); old(q); q.body=q.body+(b^prism(c,z-.1,99))
    SD.skin=f
    try: auto.build(r)
    finally: SD.skin=old
def opengate(r,zf,rim,zt,zl,sill=.95,reach_=3.1,cap=None,arrow=None,floor_=None):
    """문이 난 변: 벽을 걷어 바닥을 밖까지 잇고 두툼한 문턱을 댄다. 위아래 벽의 끝은 대각선으로 잘려, 거기서 문 쪽으로 낮아지는 쐐기 기둥 하나로 마감한다
    zf 바닥 높이, rim 벽의 폭(픽셀), zt 쐐기의 대각선 쪽 높이, zl 문 쪽 높이, reach_ 안쪽으로 부푼 벽을 걷어 낸 자리까지 새 바닥을 깔 폭
    cap 쐐기 기둥의 윗면을 가두는 지붕, arrow 화살표 색, floor_ 새 바닥과 한 장으로 이을 본래 바닥 부품의 이름"""
    k=r.k; W=k.W; h=W/8; base0=union([p.m for p in r.P if p.name==floor_]) if floor_ else M(); r.P=[p for p in r.P if p.name!=floor_]; in_,out_,side=auto.doors(r.name); O=k.tile(EDGE); inner=S.rect(-h+rim/4,-h+rim/4,h-rim/4,h-rim/4); sd=r.side; ze=sd['zc']+.22
    for i,n in((2,in_),(0,out_)):
        if not n or n not in kit.reg or (i==0 and side): continue      # side: 그쪽 벽은 그대로 두고 색 판만 두른다
        g=kit.Kit(n,fold=1); sx=-1 if i==2 else 1; half=pp((0,0),(sx*900,900),(sx*900,-900)); al=g.al; mid=(g.L[al].min()+g.L[al].max())/2; lt=al&(g.L>mid); dark=F.unlab(np.median(g.o.base[al&~lt],0)); light=F.unlab(np.median(g.o.base[lt],0)); post,arr=[],[]
        for w in g.comps(lt,6): ys,_=np.where(w); (post if ys.min()<=2 or ys.max()>=g.H-3 else arr).append(w)
        cut=prism(half-inner,zf-sill+.02,99); P=[]
        for j,p in enumerate(r.P):
            b=p.m.bounding_box(); cx,cy=(b[0]+b[3])/2,(b[1]+b[4])/2
            if p.name in('색 판','팀 색 판') and cx*sx>abs(cy)+.5: continue
            if p.name=='몸체' and b[5]<zf+.6:      # 문 그림이 덮는 바닥 표시
                L=[d for d in p.m.decompose() if not((lambda q:(q[0]+q[3])/2*sx>abs((q[1]+q[4])/2)+1. and q[5]>zf+.05)(d.bounding_box()))]; p.m=union(L) if L else M()
            if p.name=='받침': p.m=p.m-(prism(half-S.grow(O,-.22),-9,99))       # 문턱 밖으로 드러나지 않게 살짝 들인다
            elif p.name not in('옆면 부속','귀퉁이 기둥'): p.m=p.m-cut-(prism(half,zf-sill+.02,99) if b[5]>zf+.6 else M())
            if not p.m.is_empty(): P.append(p)
        r.P=P; rest=union([p.m for p in P]); OS=S.grow(O,-.18); NS=S.grow(O,-1.05); y0=h-EDGE-.05-sd['ins']-.62; lane=S.rect(-99,-y0,99,y0); base_=S.grow(inner,-reach_)
        floor=((prism(OS,zf-sill+.45,zf)+loft(NS,zf-sill,OS,zf-sill+.45))^prism((half^OS^lane)-base_,-1,99))+prism((half^S.grow(O,-1.4))-base_,zf-sill,zf); base0=base0+(floor-rest) if floor_ else base0; r.metal('문 바닥',M() if floor_ else floor-rest,(sx*5,0,0),col=dark,b=.1,rough=.6,metal=.5)
        c=max((g.cs(w) for w in post if S.centre(g.cs(w))[1]>0),key=lambda c:c.area()); s2=math.sqrt(2.); q=np.concatenate(c.to_polygons()); q=np.stack([np.abs(q[:,0]),q[:,1]],1); q=q[q[:,0]>=q[:,1]-1e-6]; tm=float((q.sum(1)/2).min()); c=M.hull_points(np.array([(x*sx,y,z) for x,y in [*map(tuple,q),(tm,tm),(h,h)] for z in(0,1)])).slice(.5)      # 대각선까지 이어 벽 끝과 틈이 없게 한다
        c=c^O; smax=float(((q[:,0]-q[:,1])/s2).max()); kk=(zt-zl)/smax      # 대각선에서 멀어질수록 낮아진다
        m=under_(prism(c,zf-.3,99),zt,-sx*kk/s2,kk/s2)^(cap if cap is not None else prism(O,0,ze)+loft(O,ze,S.grow(O,-2.),ze+2.1)+prism(S.grow(O,-2.),ze+2,99)); zs=max(sd['zs'],zf+.3); OI=S.grow(O,-.2); m=m^(prism(OI,0,zs+.05)+loft(OI,zs,O,zs+.5)+prism(O,zs+.5,99))      # 처마 밑은 기둥과 나란히 들어간다
        for m_ in(m,m.mirror((0,1,0))): r.metal('문기둥',m_,(sx*2,0,2),col='6e7080',b=.18)
        for w in arr: r.metal('화살표',plate(g.cs(w)^S.grow(OS,-.05),zf-.25,zf+.3,.0),(sx*3,0,3),col=light if arrow is None else arrow,b=.12)
    if floor_: r.metal(floor_,base0,(0,0,-1),col=dark,b=.1,rough=.6,metal=.5)
@b('mech-fabricator')
def mfab(r):
    if not r.gate: return auto.build(r)
    build_low(r,.5); opengate(r,5.5,16,7.95,6.7)

# ---- 방벽: 모임지붕 위에 얹힌 이음 틀과 가운데 무늬
def hiproof(r,ze,zm,ht=5.):
    k=r.k; k.fam=np.where(k.al,0,-1); tl=k.tile(EDGE)-auto.corner(k,EDGE,.4); e=k.H/8-EDGE; return prism(tl,0,ze)+loft(tl,ze,S.rect(-ht,-ht,ht,ht),zm),lambda y:ze+(e-y)/(e-ht)*(zm-ze)
def studs4(x,rd,z,h,n=16): return [prism(disc(a*x,b_*x,rd,n),z-.3,z+h*.5)+loft(disc(a*x,b_*x,rd,n),z+h*.5,disc(a*x,b_*x,rd*.72,n),z+h) for a in(-1,1) for b_ in(-1,1)]
@b('thorium-wall-large')
def thwl(r):
    """네 귀퉁이의 둥근 징을 감싸는 고리와 가운데 고리를 굵은 띠로 이은 틀. 네 변 가운데에는 작은 세모 쐐기"""
    k,H=r.k,r.H; ze,zm,zt=H-2.25,H-1.05,H-.45; col=tint(k,k.hexs('8075a5')); lc=tint(k,k.hexs('9c88c3')); kw=dict(rough=.42,metal=.55); base,rz=hiproof(r,ze,zm); lat=ring4((-20.5,26),(-10.5,26),(-4.5,20),(4.5,20),(10.5,26),(20.5,26)); basin=oct_(12,5.5); e=k.H/8-EDGE
    r.add('몸체',base-prism(basin,zm-.85,99),col,b=.2,**kw); fin(r,base,0.,ze); r.add('이음 틀',prism(lat-basin,ze-.6,zt)-base,col,(0,0,4),b=.18,**kw); r.add('가운데 꼭지',prism(S.grow(basin,.05),zm-1.1,zm-.8)+loft(S.grow(basin,-.02),zm-.82,disc(0,0,1.28,16),H),col,(0,0,7),b=.14,**kw)
    for m in studs4(4.5,1.,zt,.45): x,y=m.bounding_box()[0]+1,m.bounding_box()[1]+1; r.add('둥근 징',m,lc,(x*.4,y*.4,7),b=.08,ghost=True,**kw)
    for i in range(4): u,v=SIDE[i]; r.add('처마 쐐기',turn(M.hull_points(np.array([(x,y,z) for x,y in((-1.12,e),(1.12,e),(0,6.87)) for z in(ze-.25,rz(6.87)+.05)])),i),col,(u*2,v*2,3),b=.08,ghost=True,**kw)
@b('surge-wall-large')
def swl(r):
    """이음 틀 한가운데가 우묵한 골로 패고 그 속에서 뿔대가 솟는다. 네 귀퉁이에는 작은 징"""
    k,H=r.k,r.H; ze,zm,zt=H-2.25,H-1.05,H-.42; zb=zt-1.2; col=tint(k,k.hexs('e8d074')); kw=dict(rough=.4,metal=.6); base,rz=hiproof(r,ze,zm); lat=ring4((-19.5,28),(-15.5,28),(-7.5,20),(7.5,20),(15.5,28),(19.5,28)); o,i_=oct_(16,6.5),oct_(11,4.6); core=prism(S.grow(o,.35),ze-.55,99)
    r.add('몸체',base-core,col,b=.2,**kw); fin(r,base,0.,ze); r.add('이음 틀',(prism(lat,ze-.6,zt)-loft(i_,zb,o,zt+.01))-(base-core),col,(0,0,4),b=.18,**kw); r.add('가운데 뿔대',loft(S.grow(i_,-.03),zb-.03,disc(0,0,1.27,16),H),col,(0,0,8),b=.14,**kw)
    for m in studs4(4.55,.62,zt,.36,12): r.add('작은 징',m,tint(k,k.hexs('f2e878')),(0,0,7),b=.06,ghost=True,**kw)
@b('shielded-wall')
def shwall(r):
    """귀퉁이마다 비스듬한 긴 구멍이 난 이음 틀, 그 안에 분화구처럼 솟은 고리와 우묵한 마름모 판"""
    k,H=r.k,r.H; ze,zm,zt=H-2.25,H-1.15,H-.55; zb=zt-.62; col=tint(k,k.hexs('efc998')); kw=dict(rough=.42,metal=.55); base,rz=hiproof(r,ze,zm); lat=ring4((-17.5,28),(-12.5,28),(-7.5,23),(7.5,23),(12.5,28),(17.5,28)); inn=oct_(18,5.6); ho=[turn(pp((-20.5,11),(-24.5,15),(-15,24.5),(-11,20.5),(-11,18.5),(-18.5,11)),i) for i in range(4)]; dia=oct_(6.6,.5)
    r.add('몸체',base-prism(inn,zb-.3,99),col,b=.2,**kw); fin(r,base,0.,ze); r.add('이음 틀',prism(lat-inn-union2(ho),ze-.6,zt)-base,col,(0,0,4),b=.17,**kw); r.add('가운데 고리',prism(S.grow(inn,.05),zb-.35,zb+.01)+loft(S.grow(inn,-.04),zb,oct_(12.3,4.4),H)-loft(dia,H-.95,oct_(11.5,4.),H+.01)-prism(dia,H-1.05,99),col,(0,0,7),b=.14,**kw); r.add('마름모 판',prism(S.grow(dia,-.03),H-1.3,H-.82),col,(0,0,10),b=.1,**kw)
@b('reinforced-surge-wall')
def rswall(r):
    """귀를 깎은 비탈 지붕 위의 두툼한 밝은 고리와 그 속의 낮은 단추"""
    k,H=r.k,r.H; k.fam=np.where(k.al,0,-1); tl=k.tile(EDGE)-auto.corner(k,EDGE,.45); zd=H-.95; w=.95; col=tint(k,k.hexs('e8d074')); body=prism(tl,0,zd-1.2)+loft(tl,zd-1.2,S.grow(tl,-w),zd); hol=oct_(4.2,2.); kw=dict(rough=.4,metal=.6); r.add('몸체',body,col,b=.18,**kw); fin(r,body,w,zd)
    ring=prism(oct_(8,4.6),zd-.02,zd+.35)+loft(oct_(8,4.6),zd+.35,oct_(6.8,3.9),H)-loft(hol,zd+.35,oct_(5.3,2.7),H+.01)-prism(hol,-1,99); r.add('밝은 고리',ring,'fff7b4',(0,0,5),b=.1,rough=.42,metal=.3); r.add('가운데 단추',prism(S.grow(hol,-.015),zd-.02,zd+.42)+loft(S.grow(hol,-.015),zd+.42,S.grow(hol,-.22),zd+.6),col,(0,0,8),b=.07,**kw)
@b('reinforced-block-2')
def rb2(r):
    out=ring4((-23.5,32),(-6.5,32),(0,25.5),(6.5,32),(23.5,32)); fo=ring4((-14.5,21),(-17.7,24.2),(-17,25),(-8.5,25),(-3.5,20),(3.5,20),(8.5,25),(17,25),(17.7,24.2),(14.5,21)); H=r.H; lattice_block(r,out,fo,oct_(16,5.5),[],oct_(8,1.6),9.2,11.,11.75,H-.45,oct_(16,14),oct_(7.9,1.6),oct_(16,5.5),('armor',2.5),True)
@b('reinforced-message')
def rmess(r):
    """상자 위의 밝은 테와 그 속의 화면, 화면에 뜬 붉은 글줄 두 개"""
    k,H=r.k,r.H; zd,zr,zp=5.2,5.75,H-.5; out,top,inn=oct_(12,8.4),oct_(8.8,6.),oct_(8,5.4); body,ring=chip(r,zd,zr,out,top,inn,zp,S.rect(2,2,9,9)); r.metal('밝은 테',ring,(0,0,4),col='b0b9c0',b=.12,ghost=True)
    for s in(-1,1): r.paint('붉은 글줄',plate(pp((-6,2*s),(6,2*s),(6,4.8*s),(4.8,6*s),(-4.8,6*s),(-6,4.8*s)),zp,H-.1,.1),'bc5452',(0,s*.8,7),b=.06,ghost=True)
    fin(r,body,0.,zd,own=True)
plan('thorium-wall-large|B30p+|bxrib bxrib|bxrib bxrib','surge-wall-large|B30p+|binsul|binsul','shielded-wall|B30p+|bmirr3 bcoils2 bmirr3|bmirr3 bcoils2 bmirr3','reinforced-surge-wall|B26p+|binsul|binsul','reinforced-block-2|B30p|bxrib6 bnull3 bxrib6|armor6 bnull3 armor6','reinforced-message|B30p+|bspk|armor')

# ---- 유체와 압축
def crater(O,ze,rid,zr,rin,low,zl,t=0.,thru=False):
    """처마 ze에서 마루 zr까지 오르고 그 안쪽은 low까지 zl로 내려가는 지붕. t만큼 부풀리면 지붕을 따라 눕는 덧판을 만들 수 있다"""
    m=prism(O,0,ze+t)+loft(O,ze+t,rid,zr+t)-loft(low,zl+t,rin,zr+t+.01); return m-prism(low,-1,zl+t+.01) if thru else m
def well(r,name,c,z0,z1,g=.16,col='1b1b21'):
    """창 속의 어두운 통(안벽과 바닥). 몸체에서 뺄 입체를 돌려준다"""
    r.add(name,prism(S.grow(c,g),z0-.3,z1)-prism(c,z0,99),col,b=.02,rough=.9,metal=0.); return prism(S.grow(c,g+.01),z0-.31,z1)+prism(c,z0,99)
plan('reinforced-bridge-conduit|B26p|port|bcan')
@b('reinforced-bridge-conduit')
def rbcond(r):
    """네 변의 초록 마루와 귀퉁이를 물고 있는 회색 덩어리로 된 낮은 테. 테 안쪽은 비탈져 내려가고 그 속에 유체가 흐른다"""
    k,H=r.k,r.H; O=k.tile(EDGE)-auto.corner(k,EDGE,1.27); ze,zi=H-1.45,H-1.15; hol=oct_(8,6.2); core=well(r,'통 속',hol,2.1,zi-.12); mk=lambda zr,g:(prism(S.grow(O,-g),ze-.3,ze)+loft(S.grow(O,-g),ze,oct_(12.7,10.4),zr))-loft(hol,zi,oct_(11.7,8.1),zr+.01)-core; bar=union2([turn(S.rect(-2,1.5,2,9),i) for i in range(4)])
    top=mk(H-.12,0.); body=prism(O,0,ze)-core; r.metal('몸체',body+(top-prism(bar,ze-.02,99)),col='6e7080',b=.16); X,Y=rad(k); al=k.al; k.al=al&(X+Y<25.5); fin(r,body+top,1.,H,own=True); k.al=al      # 받침도 같은 폭으로 귀를 깎는다
    for i in range(4):
        u,v=SIDE[i]; r.paint('초록 마루',mk(H-.12,.02)^prism(turn(pp((-7.85,40),(-7.85,9.1),(-6.2,7.4),(6.2,7.4),(7.85,9.1),(7.85,40)),i),ze-.02,99),k.mid('91dd7d','3a5650'),(u*2.5,v*2.5,4),b=.1)
        x,y=DIAG[(i+3)%4]; m=dhull(*[(d,q*s_,z) for s_ in(-1,1) for q,(d,z) in((.62,(2.5,zi+.2)),(.62,(3.2,H)),(.62,(3.95,H)),(.62,(4.72,ze+.25)),(.62,(2.5,zi-.1)),(.62,(4.72,ze-.05)))]); r.metal('모서리 죔쇠',turn(m,i+3)^prism(O,0,99)-core,(x*2,y*2,4),col='989aa4',b=.1)
    win(r,H-1.)
plan('reinforced-liquid-container|B28p|pipes1 port2 pipes1|tank')
@b('reinforced-liquid-container')
def rlcont(r):
    """비탈진 뚜껑의 마루가 가운데 창을 두르고, 네 귀퉁이에서 창틀까지 굵은 보가 비탈을 타고 모인다. 보 위에 회색 판과 초록 판이 박혔고, 네 변 가운데는 한 단 낮은 선반으로 패어 초록 죔쇠가 바깥 비탈에서 창틀 안까지 꺾여 넘는다"""
    k,H=r.k,r.H; O=outline(k); zr,ze,zl,zh=H-.42,8.1,8.75,H-1.65; rid,top,hol=oct_(18.6,11.5),oct_(17.8,11.),oct_(13,9); gr=k.mid('91dd7d','3a5650'); e=k.H/2-EDGE*4; pit=well(r,'통 속',hol,zh-1.7,zh-.12,col='34353e')
    hip=prism(O,0,ze)+loft(O,ze,rid,zr); q=lambda *P:M.hull_points(np.array([(x/4,y/4,z) for x,y,z in P])); led=q(*[(s*x,y,z) for s in(-1,1) for x,y,z in((16,28.2,zl),(11,23,zl),(16,28.2,14),(11,23,14))])+q(*[(s*x,y,z) for s in(-1,1) for x,y,z in((8.7,23.1,zl),(6,18.8,zr),(8.7,23.1,14),(6,18.8,14))])
    body=hip-union(around(led))-loft(hol,zh,top,zr+.01)-pit; r.metal('몸체',body,col='6e7080',b=.2); fin(r,hip,None,None,own=True); diagwall(r,'panel',2.4); cl=[(e,ze,6,.12),(28,zl,9,.4),(23,zl,9,.42),(18.7,zr,6.2,.42),(17.7,zr,6,.42),(13.05,zh,5.6,.14)]
    m=union([q(*[(s*w,y,z+h) for s in(-1,1) for (y,z,w,t) in(a,b_) for h in(-.7,t)]) for a,b_ in zip(cl,cl[1:])]); zd_=lambda d:zr-max(d-5.32,0)/(9.62-5.32)*(zr-ze)      # 대각선 자리 d에서 뚜껑의 높이
    beam=[(3.92,zh+.12,.8),(5.0,zr+.2,.95),(5.4,zr+.2,1.),(9.45,zd_(9.45)+.2,1.)]; bm=union([dhull(*[(d,s*w,z+h) for s in(-1,1) for (d,z,w) in(a,b_) for h in(-1.2,0)]) for a,b_ in zip(beam,beam[1:])]); pl=lambda d0,d1,w,t:dhull(*[(d,s*w_,zd_(d)+.2+h) for s in(-1,1) for d,w_ in((d0,w*.62),(d0+.35,w),(d1-.35,w),(d1,w*.62)) for h in(-.3,t)])
    for i in range(4):
        u,v=SIDE[i]; r.paint('초록 죔쇠',turn(m^prism(O,ze-.02,99),i)-pit,gr,(u*4,v*4,5),b=.12); x,y=DIAG[(i+3)%4]
        r.metal('귀퉁이 보',turn(bm^prism(O,0,99),i+3)-pit,(x*2,y*2,4),col='989aa4',b=.14); r.metal('회색 판',turn(pl(5.45,7.05,.78,.2),i+3),(x*3,y*3,7),col='7d7f8c',b=.08); r.paint('초록 판',turn(pl(7.65,9.3,.78,.2),i+3),gr,(x*4,y*4,6),b=.08)
    r.glass=True; win(r,zh-.1)
plan('spore-press|B30p+|bram2 port2 bram2|bcan2 gauge1 bcan2')
@b('spore-press')
def spore2(r):
    """낮은 뿔대의 네 비탈에 뚫린 구멍으로 피스톤이 드나들고, 꼭대기의 얕은 통에 기름이 고인다. 통의 네 귀퉁이에 둥근 마개, 어깨의 네 귀퉁이에 보라색 덮개"""
    k,H=r.k,r.H; e=k.H/8-EDGE; tl=k.tile(EDGE)-auto.corner(k,EDGE,.4); ze,z1,zr,zf=8.1,9.1,H-.42,H-1.65; foot,rim,bow,pan=oct_(28,20),oct_(12.7,8.6),oct_(11.9,8.),oct_(8,5.4); pu=tint(k,k.hexs('8a73c6')); ho=k.cs(holes_of(k))^oct_(27.3,27.3); pit=well(r,'피스톤 구멍 속',ho,8.,8.7); bowl=loft(pan,zf,bow,zr+.01)
    base=prism(tl,0,ze)+loft(tl,ze,S.rect(-7,-7,7,7),z1); hill=loft(foot,z1-.02,rim,zr); r.metal('몸체',base-pit-seat(oct_(27,19),z1),col='989aa4',b=.2); fin(r,base+hill,.83,z1,own=True); r.metal('비탈 몸통',hill-pit-bowl,(0,0,5),col='989aa4',b=.2)
    r.metal('통 바닥',prism(S.grow(pan,.04),zf-.4,zf+.03),(0,0,7),col='565666',b=.03,rough=.6,metal=.4)
    zb=z1+1.; br=pp((12.5,28),(8.5,24),(17.5,24),(24,17.5),(24,8.5),(28,12.5),(28,18.5),(18.5,28)); w=lambda y:z1-(y-7)/(e-7)*(z1-ze); tri=[(3.7,8),(8,3.7),(8,8)]
    for i in range(4):
        x,y=DIAG[(i+3)%4]; r.metal('모서리 선반',turn(prism(br,z1-.3,zb),i+3)-hill,(x*2,y*2,3),col='989aa4',b=.14); r.metal('둥근 마개',prism(disc(x*2.88,y*2.88,1.08,14),z1+1,H-.14)+loft(disc(x*2.88,y*2.88,1.08,14),H-.14,disc(x*2.88,y*2.88,.92,14),H)-bowl,(x*1.5,y*1.5,7),col='a9adb7',b=.05)
        cap=(loft(tl,ze+.42,S.rect(-7,-7,7,7),z1+.42)+prism(tl,ze-.02,ze+.42))^prism(C([np.array([(3.75,8.2),(8.2,3.75),(8.2,8.2)])]),0,99); r.paint('보라 귀퉁이 덮개',turn(cap,i+3)-base-prism(turn(br,i+3),0,99),pu,(x*4,y*4,3),b=.13)
    win(r,9.4); r.glare='spore-press-top'

plan('slag-centrifuge|B32p|pipes2 fan3 pipes2|slit2 bspout2 slit2')
@b('slag-centrifuge')
def slagc(r):
    """바깥에서 고리 마루까지 오르는 비탈 지붕, 그 안쪽의 둥근 웅덩이 바닥에 X자 축머리가 선다. 네 변의 C자 창 속에 광재가 비치고, 주황 팔이 창에서 마루를 넘어 바닥까지 비탈을 따라 눕는다"""
    k,H=r.k,r.H; O=outline(k); ze,zr,zf=7.5,10.25,8.85; rid,rin,low=oct_(23.2,16),oct_(22.2,15.4),oct_(15.6,11); C_=lambda t=0.:crater(O,ze,rid,zr,rin,low,zf,t); ho=k.cs(holes_of(k)); pit=well(r,'광재 창 속',ho,6.4,7.5); body=C_()-pit
    r.metal('몸체',body,col='7a7c89',b=.2); fin(r,C_(),0.,ze,own=True); diagwall(r,'panel',2.6); X_=pp((-10.5,-4),(-6.5,0),(-10.5,4),(-4,10.5),(0,6.5),(4,10.5),(10.5,4),(6.5,0),(10.5,-4),(4,-10.5),(0,-6.5),(-4,-10.5)); r.metal('축 받침',plate(oct_(12.4,7.4),zf-.05,zf+.35,.12),(0,0,5),col='989aa4',b=.06); r.metal('X자 축머리',prism(X_,zf+.3,zf+1.05)+loft(X_,zf+1.05,S.grow(X_,-.5),H),(0,0,9),col='8b8d99',b=.12)
    zb=9.6; box=pp((-40,33.5),(-36,29.5),(-36,25.5),(-39,22.5),(-38,19.4),(-34.7,18),(-33.5,18),(-29,22.5),(-33.5,27),(-27,33.5),(-22.5,29),(-18,33.5),(-18,34.7),(-19.4,38),(-22.5,39),(-25.5,36),(-29.5,36),(-33.5,40)); ends=[pp((-33.5,40),(-29.5,36),(-25.5,36),(-19,42.5),(-19,48),(-25.5,48)),pp((33.5,40),(25.5,48),(19,48),(19,42.5),(25.5,36),(29.5,36))]
    a_=[(-15,28),(-15,19.5),(-7.5,12),(-4.4,12.7),(-3,15.5),(-6,19),(-6,27.5),(-3,30.5),(-3,35.5),(-6.5,32),(-9.5,32),(-13,35.5),(-13,30)]; arms=[pp(*a_),pp(*[(-x,y) for x,y in a_[::-1]]),pp((-5,43),(5,43),(5,45.5),(2.8,48),(-2.8,48),(-5,45.5))]; In=S.grow(O,-.02)
    ramp=M.hull_points(np.array([(x,y,z) for x in(-20,20) for y,z in((-20,-1),(-20,zb+.16),(9.95,zb+.16),(11.9,ze+.62),(11.9,-1))])); arm=C_(.62); P0=[p for p in r.P if p.name=='몸체'][0]; cut=prism(union2([turn(S.grow(box,.03),i) for i in range(4)]),zb-.3,99); P0.m=P0.m-cut; body=body-cut      # 귀퉁이의 평평한 연결 상자가 비탈에 반쯤 묻히는 자리
    for i in range(4):
        x,y=DIAG[i]; u,v=SIDE[i]; r.metal('모서리 연결 상자',prism(turn(box,i)^In,ze-.02,zb)-body,(x*3,y*3,4),col='989aa4',b=.12)
        for n_,(c,t) in enumerate([(c,ramp) for c in ends]+[(c,arm) for c in arms]): q=S.centre(turn(c,i)); r.paint('주황 덮개' if n_<2 else '주황 팔',(prism(turn(c,i)^In,ze-.02,99)^turn(t,i))-body-pit,'e08a70',(q[0]*.45,q[1]*.45,6),b=.12)
    win(r,7.95)
plan('silicon-arc-furnace|B30p|bcoil2 slit3 bcoil2|bchute2 cable3 bchute2')
@b('silicon-arc-furnace')
def arcf(r):
    """처마에서 고리 마루까지 오르는 지붕과 안으로 기운 화구. 귀퉁이마다 맞물린 고리 띠가 도드라지고, 네 변은 검은 내화 판이 화구 안까지 덮으며, 마루에는 주황 전극 여덟 개가 화구를 향해 걸터앉는다"""
    k,H=r.k,r.H; O=outline(k); zr,ze,zi=H-.7,8.3,9.45; rid,rin=oct_(32.4,11.9),oct_(31.5,11.4); hol=k.cs(k.sym(k.fill(~k.al&k.box(16,16,80,80)|k.hexs('ffffff')))); low=oct_(26,5.6); C_=lambda t=0.:crater(O,ze,rid,zr,rin,low,zi,t,True); pit=well(r,'화구 속',low,6.2,zi-.15,col='1e1c1e'); body=C_()-pit
    r.metal('몸체',body,col='7a7c89',b=.2); fin(r,C_(),0.,ze,own=True); diagwall(r,'panel',3.); up=lambda t,c:(C_(t)^prism(c^S.grow(O,-.02),ze-.02,99))-body-prism(S.grow(low,.02),-1,99)
    dk=pp((-27.5,48),(-16,36.5),(-16,33.5),(-5.5,23),(5.5,23),(16,33.5),(16,36.5),(27.5,48),(14.5,48),(0,34.2),(-14.5,48)); br=pp((16.6,36.8),(16.6,34.4),(19.5,34.4),(26.5,41),(31.5,36),(25.5,30),(30,25.5),(36,31.5),(41,26.5),(34.4,19.5),(34.4,16.6),(36.8,16.6),(44,23.5),(44,29.5),(29.5,44),(23.5,44)); hx=pp((-7,40.5),(-4.5,38),(4.5,38),(7,40.5),(2.5,45),(-2.5,45)); el=pp((12,25.5),(16.5,21),(23,27.5),(23,29.5),(20.5,32),(18.5,32))
    for i in range(4):
        u,v=SIDE[i]; x,y=DIAG[(i+3)%4]; r.paint('검은 내화 판',up(.45,turn(dk,i)),'515050',(u*3,v*3,4),b=.13,rough=.6,metal=.4); r.metal('육각 판',up(.52,turn(hx,i)),(u*4,v*4,5),col='8b8d99',b=.1); r.metal('맞물린 고리 띠',up(.55,turn(br,i+3)),(x*3,y*3,4),col='989aa4',b=.12)
        for m_ in(el,el.mirror((1,-1))): r.paint('전극',up(.7,turn(m_,i+3)),k.mid('fdb380','bc5452'),(x*3,y*3,8),b=.14)
    r.glass=True; win(r,zi-.1)
def under(c,planes,z0=-1.):
    """윤곽 c를 세운 기둥에서 평면 z=a+bx+cy보다 위를 깎아 낸다(면마다 하나의 평면이라 주름이 생기지 않는다)"""
    m=prism(c,z0,40); L=60.
    for a,p_,q in planes: m=m-M.hull_points(np.array([(x,y,z) for x in(-L,L) for y in(-L,L) for z in(a+p_*x+q*y,200.)]))
    return m
@b('thruster-top')
def thtop(r):
    """옆으로 누운 분사 나팔. 왼쪽 연소실에서 등이 둥근 통이 오다가 U자 띠가 넓어지는 자리부터 옆으로도 위로도 벌어진다. U자 보강 리브와 가운데 화살 리브가 등을 타고 입 테까지 간다. 어두운 테는 속이 빈 입이고 양 끝 벽은 물고기 입처럼 패어 옆에서도 뚫린 것이 보인다. 밑동에는 냉각수 관이 둘러 있다"""
    k,H=r.k,r.H; bx_=S.rect(-9,-12,15.95,12); h_=[(-32,23),(-23,32),(-12.5,32),(-8.5,28),(8.5,28),(12.5,32),(36.5,32),(48.5,44),(64,44)]; mir=lambda P:pp(*P,*[(x,-y) for x,y in P[::-1]]); O=mir(h_)^bx_; xf=8.2; zt=2.74
    pl=lambda t,m:[(zt+t-m*xf,m,0.)]+[(zt+t-m*xf+d+s_*y0,m,-g*s_) for g in(-1,1) for y0,s_,d in((2,.12,0.),(5,.29,-.36))]
    D_=lambda c,t,z0=-1.:under(c^S.rect(-9,-12,xf+.01,12),pl(t,.01)+[(1.5+t+8.05*.42,.42,0.)],z0)+under(c^S.rect(xf-.01,-12,16,12),pl(t,.18),z0)
    def cav(g):
        A=[(16.3,s*y,z) for s in(-1,1) for y,z in((10.1+g,.5-g),(10.1+g,2.5+g*.5),(9.1+g,2.95+g),(6.2,3.25+g))]; B_=[(12.6,s*y,z) for s in(-1,1) for y,z in((8.2+g,.7-g),(8.2+g,1.6+g*.5),(4.5,2.5+g))]; C_=[(6.-g,s*y,z) for s in(-1,1) for y,z in((4.+g,.95-g),(4.+g,1.5+g),(2.5,1.9+g))]; return M.hull_points(np.array(A+B_))+M.hull_points(np.array(B_+C_))
    rim=mir([(48,32),(52,32),(52,44),(64,44)])^bx_; left=O-S.grow(rim,.02); big=cav(.14); lip=lambda t:M.hull_points(np.array([(x,s*y,z_-t) for x in(11,17) for s in(-1,1) for y,z_ in((0,-9),(11.2,-9),(11.2,2.92),(9.7,3.46),(6.4,H))])); shell=D_(left,0.,1.2)
    r.metal('분사 나팔',shell-big,col='8f94a9',b=.16); r.metal('밑판',prism(left,0,.3)-big,(0,0,-2),col='565966',b=.1); r.metal('속 심',prism(S.grow(left,-.95),.2,1.4)-big,(0,0,-1),col='2f3037',b=.03)
    r.metal('냉각수 관',prism(S.grow(left,-.2)-S.grow(left,-1.05),.34,1.2),(0,0,-1),col='a3a7b8',b=.27); cl=union2([S.rect(x-.42,s*9-3.4,x+.42,s*9+3.4) for s in(-1,1) for x in(-4.4,0,4.6,8.4)]+[S.rect(-8.1,y-.42,-6.9,y+.42) for y in(-3.2,3.2)]); r.metal('관 죔쇠',prism(cl^(S.grow(left,-.07)-S.grow(left,-1.1)),.25,1.3),(0,0,-1),col='5f6372',b=.08)
    U=pp((-24,-9.5),(-13.5,-20),(29.5,-20),(33.5,-24),(47.6,-24),(47.6,-8),(-11,-8),(-16,-3),(-16,3),(-11,8),(47.6,8),(47.6,24),(33.5,24),(29.5,20),(-13.5,20),(-24,9.5)); r.metal('U자 보강 리브',D_(U,.38,1.3)-shell-big,(0,0,3),col='b1c6d1',b=.13)
    r.metal('화살 리브',D_(pp((27,0),(31,-4),(47.6,-4),(47.6,4),(31,4)),.38,1.3)-shell-big,(0,0,4),col='b1c6d1',b=.13); r.metal('볼트 머리',plate(disc(4,0,1.02,12),zt-.4,zt+.42,.14),(0,0,5),col='b1c6d1',b=.04)
    in_=S.rect(0,-12,13.05,12); fish=union([poly_y([(13.7,1.25),(16.4,.62),(16.4,2.42),(13.7,1.85)],*sorted((s*8.5,s*12))) for s in(-1,1)]); r.metal('분사구 테',((prism(rim-in_,0,H)^lip(0.))+(prism(rim^S.grow(in_,.1),0,H)^lip(.24)))-cav(0.)-(big^prism(S.rect(0,-12,14.2,12),-1,99))-fish,(4,0,1),col='565768',b=.18); r.add('분사구 속',(big-cav(0.))^prism(S.rect(0,-12,14.19,12),-1,99),'222227',(6,0,0),.02,.85,.1)
    r.metal('칸막이 날',union([block(S.rect(12.4,y-.14,15.1,y+.14),3.6,0.) for y in(-7.5,-4.5,-1.5,1.5,4.5,7.5)])^cav(.03),(8,0,0),col='7a7e90',b=.05)
def bbell(w,h,d):
    """보조 분사구: 테 두른 판에서 벌어져 나온 나팔, 그 속의 어두운 목, 나팔을 미는 작동기 넷"""
    R=min(w*.46,h*.45); z=h/2; con=lambda x0,x1,a,b_,n=20:M.cylinder((x1-x0)*d,a*R,b_*R,n).rotate((0,90,0)).translate((x0*d,0,z)); L=[(bx(0,d*.16,-w/2,w/2,.02,h-.02),'dark',.07),(con(.12,.3,.6,.6),'mid',.04)]
    L+=[(con(.2,.84,.5,.93)+con(.82,.98,1.,1.)-con(.3,1.02,.3,.86),'light',.03),(con(.28,.97,.31,.85)-con(.33,1.,.27,.8),'black',0),(con(.5,.6,.8,.86)-con(.3,1.02,.3,.86),'mid',0)]
    return L+[(cyl((d*.14,s*w*.44,z+t*h*.4),(d*.62,s*R*.62,z+t*R*.5),.17,8),'steel',0) for s in(-1,1) for t in(-1,1)]
SD.KIT.update(bbell=bbell)
plan('thruster|B32p|bcan2 bbell2 bcan2|pipes2 bbell2 pipes2')
@b('thruster')
def thrust(r):
    """처마에서 받침 판까지 곧게 오르는 네모뿔 지붕. 비탈 가운데에 귀를 깎은 고리 띠가 도드라지고 네 변 가운데에 길쭉한 마디가 물렸다. 꼭대기의 평평한 판에 분사 나팔이 얹히고 네 귀퉁이의 죔쇠가 그것을 잡는다"""
    k,H=r.k,r.H; O=k.tile(EDGE); e=16-EDGE; ze,zp,zd=9.2,13.85,14.28; slope=lambda x:zp-(x-8.1)*(zp-ze)/(e-8.1); sq=S.rect(-8.1,-8.1,8.1,8.1); hip=prism(O,0,ze)+loft(O,ze,sq,zp); zn=12.25
    nod=pp((-12,56),(-16,52),(-16,48),(-12,44),(12,44),(16,48),(16,52),(12,56)); nods=union2([turn(nod,i) for i in range(4)]); ring=oct_(52,43.5)-oct_(48,41.8); zr=slope(12)+.32; cut=prism(S.grow(nods,.03),zn-.35,99)+prism(S.grow(ring,.03),zr-.35,99); body=hip-cut
    r.metal('몸체',body,col='8d93a8',b=.2); fin(r,hip,0.,ze,own=True); P0=[p for p in r.P if p.name=='몸체'][0]; P0.m=P0.m-cut
    r.metal('고리 띠',prism(ring-S.grow(nods,.02),ze,zr)-body,(0,0,3),col='9a9fb4',b=.13)
    for i in range(4): u,v=SIDE[i]; r.metal('길쭉한 마디',plate(turn(nod,i),ze+.4,zn,.2)-body,(u*4,v*4,3),col='9a9fb4',b=.08)
    tab=lambda d0,d1,w:dpp((d0,-w),(d1,-w),(d1,w),(d0,w)); pad=S.rect(-8,-8,8,8)
    for i in range(4): pad=pad+turn(tab(9,11.97,1.19),i+3)
    r.metal('받침 판',plate(pad,zp-.6,zd,.14)-hip,(0,0,6),col='9a9fb4',b=.08)
    for i in range(4): x,y=DIAG[(i+3)%4]; r.metal('귀퉁이 죔쇠',turn(plate(tab(9.95,11.95,1.17),zd-.05,H,.2),i+3),(x*3,y*3,8),col='9a9fb4',b=.08)
@b('steam-generator-turbine')
def steamt2(r):
    """축에서 뻗은 살 끝에 물린 두꺼운 날개 넷. 위에서 보면 귀를 깎은 네모이고, 도는 방향으로 기울어 증기를 받는다. 축과 살은 게임에서 뚜껑(-cap)의 굵은 축 속에 들어가 보이지 않는다"""
    k,H=r.k,r.H; bl=poly_y([(-1.25,0),(1.25,H-.36),(1.25,H+.03),(-1.25,.54)],3.,5.25)^prism(pp((-4,12),(4,12),(5,13),(5,20),(4,21),(-4,21),(-5,20),(-5,13)),-1,9); mid=lambda x:.27+.42*(x+1.25)
    root=M.hull_points(np.array([(s*.17,1.6,z) for s in(-1,1) for z in(.5,.86)]+[(x,3.3,mid(x)+t) for x in(-.4,.4) for t in(-.13,.13)])); hub=S.disc(0,0,.95,12)
    for i in range(4): u,v=SIDE[i]; r.metal('날개',turn(bl,i),(u*3,v*3,1),col='989aa4',b=.1)
    rt=union(around(root+bx(-.17,.17,0,1.7,.5,.86)))-union(around(bl)); r.metal('축과 살',plate(hub,.16,1.12,.16)+rt,(0,0,-1),col='565966',b=.05); r.metal('축 머리',plate(S.disc(0,0,.42,8),1.05,H,.08),(0,0,3),col='7d7f8c',b=.03)
def fin_low(r,drop,*a,**kw):
    """fin과 같되 문이 난 변의 옆면 부속을 drop만큼 낮게 세워 문턱이 들어갈 자리를 남긴다"""
    old=SD.skin
    def f(q):
        c=S.disc(0,0,1.4,12); b=q.body; z=Q.tops(b,S.disc(0,0,1.2,12))[0]-drop; q.body=b-prism(c,z,99); old(q); q.body=q.body+(b^prism(c,z-.1,99))
    SD.skin=f if r.gate else old
    try: fin(r,*a,**kw)
    finally: SD.skin=old
@b('prime-refabricator')
def primeref(r):
    """작업 바닥을 두른 낮은 산등성이 테. 바깥 비탈이 마루까지 오르고 안쪽 비탈이 톱니 모양의 바닥 가장자리로 내려간다. 변마다 회색 연결 상자가 마루에 걸터앉고 주황 죔쇠 둘이 마루를 넘어 꺾인다. @g는 왼쪽·오른쪽 테를 걷어 바닥이 밖으로 이어진다"""
    k,H=r.k,r.H; O=k.tile(EDGE)-auto.corner(k,EDGE,.5); zf,ze,zr,zi=5.5,7.35,9.2,6.9; rid,rin,low=oct_(66.5,55.8),oct_(65.5,55.4),oct_(49,44); C_=lambda t=0.:crater(O,ze,rid,zr,rin,low,zi,t); og=k.mid('ffd27e','d4806b')
    pit=ring4((-46,55),(-37,55),(-31,49),(-19,49),(-13.5,55),(-8,55),(0,47),(8,55),(13.5,55),(19,49),(31,49),(37,55),(46,55)); roof=C_(); body=roof-prism(pit,zf-.5,99); r.metal('몸체',body,col='73757f',b=.2); r.metal('작업 바닥',prism(S.grow(pit,-.02),zf-.6,zf),(0,0,-1),col='2e2f34',b=.04,rough=.6,metal=.5); fin_low(r,.5,body+prism(pit,0,zf),0.,ze,own=True)
    mk=[pp((0,15.5),(15.5,0),(0,-15.5),(-15.5,0))]+[turn(pp((-42,41),(-41,42),(-33,42),(-28,37),(-28,35.5),(-34,29.5),(-35,29.5),(-42,36.5)),i) for i in range(4)]
    for c in mk: q=S.centre(c); r.metal('바닥 표지 판',plate(c,zf-.2,zf+.24,.1),(q[0]*.4,q[1]*.4,3),col='5a5b66',b=.05)
    box=pp((-15.5,66),(-9,73),(9,73),(15.5,66),(12,63),(4.5,63),(0,58.8),(-4.5,63),(-12,63)); lk=[pp((s*30,63.3),(s*30,68.8),(s*22,68.8),(s*18.6,66),(s*21,63.3)) for s in(-1,1)]; cl=[(-45,66),(-35.5,56),(-28.5,56),(-25,59.5),(-25,62),(-29,66),(-29,72),(-21,80),(-41.5,80),(-45,76.5)]; eg=[(-63,80),(-63,78.5),(-59.5,75),(-53.5,75),(-50,78.5),(-50,80)]
    In=S.grow(O,-.04); top=C_(.64); hollow=prism(pit,-1,99)
    for i in((0,2) if r.gate else range(4)):
        u,v=SIDE[i]; r.metal('마루 상자',plate(turn(box,i),6.6,H,.2)-body,(u*4,v*4,6),col='8a8c98',b=.08); r.metal('연결 마디',union([plate(turn(c,i),6.6,zr+.32,.12) for c in lk])-body,(u*4,v*4,4),col='8a8c98',b=.06)
        for P in(cl,eg):
            for s in(-1,1): c=turn(pp(*[(x*s,y) for x,y in P]),i)^In; q=S.centre(c); r.paint('주황 죔쇠' if P is cl else '처마 죔쇠',(top^prism(c,ze-.02,99))-body-hollow,og,(q[0]*.5,q[1]*.5,5),b=.14)
    if r.gate: opengate(r,zf,33,zr+.1,6.9,cap=prism(O,0,ze+.1)+loft(O,ze+.1,rid,zr+.1),arrow='666772',floor_='작업 바닥')
plan('tank-assembler|A|brace2 roll3 gate4 roll3 brace2|vent2 cable3 vent2')
@b('tank-assembler')
def tankas(r):
    """깊은 작업 구덩이를 두른 두꺼운 테. 바깥 비탈은 마루까지 오르고 안쪽 비탈은 구덩이로 내려가며, 그 경계를 물결치는 갈비 띠가 같은 높이로 두른다. @g는 왼쪽 테를 걷어 바닥이 밖으로 이어지고, 오른쪽에는 주황 집게 셋이 갈비 띠를 감싸 안팎으로 내려간다"""
    k,H=r.k,r.H; O=k.tile(EDGE)-auto.corner(k,EDGE,.5); zf,ze=5.69,8.1; sq=lambda a:S.rect(-a/4,-a/4,a/4,a/4); zo=lambda y:ze+.103*(79.32-y); zn=lambda y:9.62-.1*(67-y)
    ro=ring4((-50.5,71),(-46.5,71),(-40.5,65),(-31.5,74),(-19.5,74),(-13.5,68),(-8.5,68),(-3.5,63),(3.5,63),(8.5,68),(13.5,68),(19.5,74),(31.5,74),(40.5,65),(46.5,71),(50.5,71)); ri=ring4((-48,62.5),(-43.5,58),(-40.5,58),(-31.5,67),(-20.5,67),(-15.5,62),(-11.5,62),(-6.5,57),(6.5,57),(11.5,62),(15.5,62),(20.5,67),(31.5,67),(40.5,58),(43.5,58),(48,62.5))
    pit=ring4((-42.5,51),(-39.5,51),(-35,46.5),(-24.5,57),(-20.5,57),(-11.5,48),(11.5,48),(20.5,57),(24.5,57),(35,46.5),(39.5,51),(42.5,51)); mid=S.grow(ri,.85)
    roof=prism(O,0,ze)+loft(O,ze,sq(61),zo(61)); bowl=(loft(sq(45),zn(45),sq(68),zn(68))+prism(sq(68),zn(68)-.001,99))^prism(mid,-1,99); body=roof-bowl-prism(pit,zf-.5,99); r.metal('몸체',body,col='70727d',b=.2); r.metal('작업 바닥',prism(S.grow(pit,-.02),zf-.6,zf),(0,0,-1),col='2e2f34',b=.04,rough=.6,metal=.5)
    g=r.gate; r.gate=False; fin(r,body+prism(pit,0,zf),0.,ze,own=True); r.gate=g; rib=prism(ro-ri,7.2,H); r.metal('물결 갈비 띠',rib-body,(0,0,5),col='8a8c98',b=.17)
    dm=lambda x,y,q:pp((x,y+q),(x+q,y),(x,y-q),(x-q,y)); mk=[pp((-2,13),(2,13),(13,2),(13,-2),(2,-13),(-2,-13),(-13,-2),(-13,2))]+[turn(dm(0,31,9),i) for i in range(4)]+[turn(dm(s*15.5,46.5,8.6),i) for i in range(4) for s in(-1,1)]
    for j,c in enumerate(mk):
        q=S.centre(c)
        if g and j>4 and -q[0]>abs(q[1])+1: continue
        if g and 0<j<5 and q[0]<-5: continue
        r.metal('바닥 마름모',plate(c^S.grow(pit,-.04),zf-.2,zf+.24,.1),(q[0]*.4,q[1]*.4,3),col='5a5b66',b=.05)
    if not g: return
    lf=pp((0,0),(-900,900),(-900,-900)); keep_=prism(lf,zf-.93,99)
    for p in r.P:
        if p.name in('옆면 부속','귀퉁이 기둥'): p.m=p.m-keep_
        if p.name=='물결 갈비 띠': p.m=p.m-prism(lf,-1,99)
    opengate(r,zf,33,H-.03,7.3,cap=prism(O,0,ze+.1)+loft(O,ze+.1,sq(70),H),arrow='666772',floor_='작업 바닥'); og=k.mid('fdb380','bc5452'); In=S.grow(O,-.04)
    prof=lambda a,b_,c,d:poly_y([(a/4,6.),(a/4,zn(a)+.5),(b_/4,H),(c/4,H),(d/4,zo(d)+.5),(d/4,6.)],-20,20); C1=pp((80,16),(76,16),(68,8.5),(52.5,9),(48.3,5),(48.3,-5),(52.5,-9),(68,-8.5),(76,-16),(80,-16),(80,-5),(77,-5),(72.5,0),(77,5),(80,5)); C2=[(80,46),(71,46),(58.5,33),(50.5,33),(58.5,24.5),(65,24.5),(73,32),(80,32)]
    rest=union([p.m for p in r.P if p.name in('몸체','물결 갈비 띠')])
    for c,q in((C1,(48.3,57,63.5,80)),(pp(*C2),(50,60,67.5,80)),(pp(*[(x,-y) for x,y in C2]),(50,60,67.5,80))): m=prof(*q)^prism(c^In,6,99); y=S.centre(c)[1]; r.P=[p for p in r.P]; r.paint('주황 집게',m-body-prism(pit,-1,99),og,(6,y*.4,5),b=.16)
    for p in r.P:
        if p.name=='물결 갈비 띠': p.m=p.m-prism(S.grow(C1+pp(*C2)+pp(*[(x,-y) for x,y in C2]),.03),-1,99)

# ---- 벽 부속은 받침 윤곽(바깥에서 0.12 안쪽)에서 잘린다. 깊이를 다 쓰면 볼트와 판이 같은 면에서 잘려 얼룩지므로 이 파일의 부속은 0.1 얕게 만든다
def shallow(f):
    def g(w,h,d): return f(w,h,d)      # 얕게 만드는 일은 이제 side.py가 모든 부속에 한다
    g.__doc__=f.__doc__; g.raw=getattr(f,'raw',f); return g
SD.KIT.update({n:shallow(SD.KIT[n]) for n in('bram','bcan','bchute','bwheel','bspout','bhop','bmirr','bins','bcoil','bxrib','binsul','bcoils','bslots','bspk','bbell') if not hasattr(SD.KIT[n],'raw')}); SD.KIT['barmor']=shallow(SD.KIT['armor'])
for n_ in('reinforced-block-2','reinforced-block-3','reinforced-block-5'):
    for w_ in('F','S'): PLAN[n_][w_]=[('barmor' if a_=='armor' else a_,q_) for a_,q_ in PLAN[n_][w_]]
