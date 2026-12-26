"""건물마다 부품을 만들어 조립하는 방법. 부품의 윤곽은 원본 그림의 색 구역에서 가져오고, 높이는 확정된 전체 높이 안에서 나눈다"""
import numpy as np, math, os
import kit, forge as S, json
_c=os.getcwd(); os.chdir(kit._B); import heads; os.chdir(_c)
from forge import *
from dress import Part
T,G=.42,.03                 # 덧댄 판의 두께, 판과 몸체 사이의 틈(유닛)
EDGE=.17                    # 칸 끝에서 몸체 옆면까지
BOOK={}
def b(*names):
    def f(fn):
        for n in names: BOOK[n]=fn
        return fn
    return f
PEAK={}
for l in open(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/peak03.txt'):
    _,p,z=l.split(); PEAK.setdefault(p,float(z))
PEAK.update({n:v[2]-v[1] for n,v in heads.ROOM.items()}); UNIT=set(json.load(open(kit._B+'/units.json'))); TURN=UNIT|set(heads.ROOM)-{'radar'}
LIFT={}      # 다른 유닛의 부품을 함께 쓰는 유닛: {유닛: {부품: 올리거나 내릴 높이}}
def plain(n):
    """외곽선을 지운 그림. 그림 전체가 외곽선 색인 부품은 그대로 둔다(None)"""
    a=heads.strip(n); return a if (a[...,3]>127).sum()>.2*(kit.get(n)[...,3]>127).sum() else None
def oct_(r,s): r,s=r/4,s/4; return C([np.array([[r,-s],[r,s],[s,r],[-s,r],[-r,s],[-r,-s],[-s,-r],[s,-r]],float)])     # 변까지 r, 변의 반길이 s(픽셀)
def pp(*xy): return C([np.array(xy,float)/4]) if S.C([np.array(xy,float)/4]).area()>0 else C([np.array(xy[::-1],float)/4])     # 가운데가 0,0인 픽셀 좌표(위가 +)
class Rig:
    def __init__(r,name,gate=False,only=None):
        r.only=only      # 'ring': 게임에서 따로 움직이는 고리만
        r.k=kit.Kit(name,plain(name),1) if name in TURN else kit.Kit(name); r.name=name; r.gate=gate; r.glass=r.air=False; r.H=PEAK.get(name,10.); r.P=[]; r.W=r.k.W/8
    def add(r,name,m,col,out=(0,0,0),b=.16,rough=.42,metal=.75,**kw):
        if m.is_empty() or m.volume()<1e-4: return
        r.P.append(Part(name,m,r.k.rgb(col) if isinstance(col,str) else col,rough,metal,b,out,**kw))
    def metal(r,name,m,out=(0,0,0),col='989aa4',b=.2,rough=.42,metal=.75,**kw): r.add(name,m,col,out,b,rough,metal,**kw)
    def paint(r,name,m,col,out=(0,0,0),b=.13,rough=.52,metal=.22,**kw): r.add(name,m,col,out,b,rough,metal,**kw)
    def team(r,name,m,out=(0,0,0),b=.16,**kw): r.add(name,m,(.86,.86,.86),out,b,.46,.2,team=True,**kw)
    def hole(r,name,c,z0,z1,col='4a4b53',wall=.25):
        """어두운 구멍의 안벽과 바닥"""
        r.add(name,prism(S.grow(c,wall),z0,z1)-prism(c,z0+.25,z1+1),col,(0,0,0),.05,.8,.1)
def housing(k,top,z,ch=1.,d=EDGE):
    """바깥 테두리: 곧은 옆벽 위에 깎인 면을 두고 윗면 윤곽 top에서 끝난다"""
    t=k.tile(d); return prism(t,0,z-ch)+loft(t,z-ch,top^t,z)
def seat(c,z,d=.3): return prism(S.grow(c,-d),z-.6,z+.6)        # 위에 다른 부품이 얹히는 자리(보이지 않는 면을 덜어 낸다)
SIDE=[(0,1),(-1,0),(0,-1),(1,0)]          # 위, 왼쪽, 아래, 오른쪽(90도씩)
DIAG=[(-1,1),(-1,-1),(1,-1),(1,1)]        # 왼쪽 위부터 90도씩
def holes(c):
    """윤곽에서 뚫린 자리만"""
    P=c.to_polygons(); return [C([p[::-1]]) for p in P if S_area(p)<0]
def S_area(p): x,y=p[:,0],p[:,1]; return .5*float(np.sum(x*np.roll(y,-1)-np.roll(x,-1)*y))
def solid_of(c): return union2([C([p]) for p in c.to_polygons() if S_area(p)>0])
def union2(l):
    o=C()
    for x in l: o=o+x
    return o
def tops(m,c,n=9):
    """윤곽 c 아래에서 몸체 윗면의 가장 낮은 곳과 높은 곳"""
    import dress as D; V,F=mesh_of(m); sc=D.scene(V[F]); x0,y0,x1,y1=c.bounds(); X,Y=np.meshgrid(np.linspace(x0,x1,n+2)[1:-1],np.linspace(y0,y1,n+2)[1:-1]); q=np.stack([X.ravel(),Y.ravel()],1); q=q[inside(S.grow(c,-.02),q)] if inside(S.grow(c,-.02),q).any() else q; o=np.column_stack([q,np.full(len(q),200.)]); d=np.tile([0,0,-1.],(len(q),1)); t=np.asarray(D.cast(sc,o,d)); t=t[t<1e6]; return (200-t.max(),200-t.min()) if len(t) else (0.,0.)
def clad(body,c,t=T,gap=G,z0=0.,z1=99.):
    """몸체의 겉을 타고 넘는 판. 판에 뚫린 구멍은 구멍 아래 면의 높이에서만 뚫는다(위로 이어지는 벽까지 베지 않게)"""
    m=cover(body,solid_of(c),t,z0,z1,gap)
    for h in holes(c): a,b_=tops(body,h); m=m-prism(h,a-.3,b_+t+gap+.12)
    return m
def port(w,y0,y1,z0,z1):
    """바깥으로 뻗은 네모 관(위쪽 변 기준, 픽셀)"""
    return prism(S.rect(-w/8,y0/4,w/8,y1/4),z0,z1)

@b('silicon-smelter')
def smelter(r):
    k,H=r.k,r.H; deck,foot,rim,fun,hol=oct_(28,20.5),oct_(24,13.5),oct_(20,9.5),oct_(12,5.5),oct_(7,4.4); zd,zt=5.2,H-T-G; zc=zt-1.35
    base=housing(k,deck,zd); tower=loft(foot,zd,S.grow(rim,-.12),zc); crown=prism(rim,zc+.12,zt); core=loft(hol,zt-3.2,fun,zt+.01)+prism(S.grow(hol,.2),zt-4.1,zt-3.2)
    r.metal('밑동',base-core-seat(foot,zd)); r.metal('탑',tower-core,(0,0,4.5)); r.metal('윗단',crown-core,(0,0,12),b=.24); r.hole('화구',hol,zt-4.2,zt-3.25)
    body=base+tower+prism(rim,zc-.2,zt)
    for i,q in enumerate([k.piece(32,2),k.piece(2,32),k.piece(32,61),k.piece(61,32)]): x,y=SIDE[i]; r.paint('검은 덮개',clad(body,k.cs(q)),'515151',(x*6,y*6,6.5),b=.14)

@b('graphite-press')
def press(r):
    k,H=r.k,r.H; deck,foot=oct_(28,23),oct_(24,20); zd,zp,zs,zr=5.,1.4,4.,H-1.45
    pit=loft(oct_(8.2,5.4),zp,oct_(16,13.4),H+.02); base=housing(k,deck,zd)
    slot=prism(pp((-4,14),(4,14),(4,20),(-4,20)),zs,H+1)+loft(pp((-4,14),(4,14),(4,20),(-4,20)),zs,pp((-4,14),(4,14),(4,24.2),(-4,24.2)),zd+.01)+prism(pp((-4,14),(4,14),(4,26),(-4,26)),zd,H+1)
    slots=union(around(slot)); sh=loft(foot,zd,oct_(22.4,18.5),zr)+loft(oct_(22.4,18.5),zr,oct_(16.9,14.2),H)-pit
    r.metal('밑동',base-pit-slots-seat(foot,zd)); 
    for i,m in enumerate(sorted((sh-slots).decompose(),key=lambda m:-m.volume())[:4]): x0,y0,_,x1,y1,_2=m.bounding_box(); x,y=np.sign(x0+x1),np.sign(y0+y1); r.metal('어깨',m,(x*4.5,y*4.5,5),b=.2)
    r.metal('누르는 머리',loft(oct_(8,5.2),zp-.4,disc(0,0,.8,16),8.8),(0,0,13),b=.18)
    for i in range(4):
        for x in(-12,0,12): c=turn(C([np.array([[-4,40],[-4,28],*[[-4*math.cos(a),28-4*math.sin(a)] for a in np.linspace(0,math.pi,9)[1:-1]],[4,28],[4,40]],float)/4]).translate((x/4,0)),i); u,v=SIDE[i]; r.paint('검은 집게',clad(base,c),'515151',(u*5,v*5,1.5),b=.14)

@b('plastanium-compressor')
def plast(r):
    k,H=r.k,r.H; deck,foot,top=oct_(28,26),oct_(28,12),oct_(14,8); zd,zt=5.1,H-2.35; base=housing(k,deck,zd); pyr=loft(foot,zd,top,zt); body=base+pyr
    r.metal('밑동',base-seat(foot,zd)); r.metal('비탈 몸통',pyr,(0,0,5)); zz=lambda q:zd+(28-q)/14*(zt-zd)
    plate_=k.cs(k.sym(k.fill(k.comp(20,18)))); r.metal('윗판',plate(plate_,zt+.03,zt+1.1),(0,0,11),b=.24); r.metal('꼭지',loft(oct_(8,3.9),zt+1.05,disc(0,0,1.,20),H),(0,0,15),b=.2)
    for i in range(4):
        x,y=SIDE[i]; u,v=DIAG[i]; r.metal('투입관',turn(port(8,22,31.6,2.1,zz(24.6)),i),(x*7,y*7,0),b=.18)
        r.paint('화살표 표시등',clad(pyr,turn(k.cs(k.piece(32,12)),i)),'cbd87e',(x*6,y*6,8),b=.13); r.paint('모서리 띠',clad(base,turn(k.cs(k.piece(10,6)),i)),'cbd87e',(u*4.5,v*4.5,1.5),b=.14)

@b('thorium-reactor')
def reactor(r):
    k,H=r.k,r.H; deck,foot,neck,fun,win=oct_(40,34),oct_(32,14.5),oct_(19,8),oct_(13,5.5),oct_(9,3.9); zd,zc=6.6,H-1.75; base=housing(k,deck,zd,2.); dome=loft(foot,zd,S.grow(neck,-.15),zc); core=loft(win,H-2.4,fun,H+.01)+prism(S.grow(win,.2),H-3.6,H-2.4); M_='6e7080'
    r.metal('밑동',base-core-seat(foot,zd),col=M_); r.metal('원자로 덮개',dome-core,(0,0,6),col=M_); r.metal('목 테두리',prism(neck,zc+.12,H)-core,(0,0,13),col=M_,b=.24); r.hole('노심 창',win,H-3.7,H-2.45,'2f2d39')
    for i in range(4):
        x,y=SIDE[i]; u,v=DIAG[i]; r.metal('모서리 판',plate(turn(k.cs(k.comp(24,14)),i),zd-.05,zd+.55),(u*3,v*3,5),col='989aa4',b=.18); r.paint('보라 갈비',clad(dome,turn(k.cs(k.piece(27,26)),i),.5),'8a73c6',(u*6,v*6,9),b=.16)
        c=turn(k.cs(k.piece(38,12)),i); m=clad(base,c,.46); q=tube((0,9,2.9-.05),(0,14,2.9-.05),1.,24)^prism(S.rect(-2,9,2,14),0,2.95); r.paint('경고등 판',m-turn(q,i),'8a73c6',(x*6,y*6,2.5),b=.16)

@b('core-shard')
def shard(r):
    k,H=r.k,r.H; tm=kit.Kit('core-shard-team'); deck,foot=oct_(40,36),oct_(19,9.6); zd,z1=10.,H-2.9; base=housing(k,deck,zd,2.); star=k.cs(k.sym(k.fill(k.comp(24,16))|k.comp(24,16))); star=k.cs(k.sym(k.comp(24,16)|(k.comp(45,40)*0>0)))
    pit=[disc(x*6,y*6,1.,20) for x in(-1,1) for y in(-1,1)]; r.metal('밑동',base-seat(foot,zd)-union([prism(S.grow(c,.15),zd-1.2,zd+1) for c in pit]))
    st=solid_of(star)-foot-union2(pit); r.metal('별 모양 판',plate(st,zd+.02,zd+.75),(0,0,4),col='b0b9c0',b=.2); [r.hole('구멍',c,zd-1.3,zd-.2,'6e7080',.14) for c in pit]
    r.metal('가운데 받침',loft(foot,zd,oct_(17.6,9),z1),(0,0,8),b=.24); lid=oct_(16,8.6); r.team('팀 색 뚜껑',prism(lid,z1+.05,H-1.75)+loft(lid,H-1.75,oct_(9,4.6),H),(0,0,14),b=.26)
    for i in range(4): x,y=SIDE[i]; r.team('팀 색 화살촉 판',clad(base,turn(tm.cs(tm.piece(34,2,tm.al)),i),.46),(x*6,y*6,3))

@b('vault')
def vault(r):
    k,H=r.k,r.H; tm=kit.Kit('vault-team'); deck=oct_(40,36); zd=10.3; base=housing(k,deck,zd,2.); foot=pp((-6,28),(6,28),(28,6),(28,-6),(6,-28),(-6,-28),(-28,-6),(-28,6)); ring=pp((0,19),(19,0),(0,-19),(-19,0)); dia=pp((0,13),(13,0),(0,-13),(-13,0)); zt=H-.75
    lid=loft(foot,zd,ring,zt); r.metal('밑동',base-seat(foot,zd)); r.metal('뚜껑',lid,(0,0,6),b=.26); r.metal('꼭대기 판',plate(dia,zt-.05,H),(0,0,12),col='b0b9c0',b=.2); body=base+lid
    for i in range(4):
        x,y=SIDE[i]; u,v=DIAG[i]; c=turn(k.cs(k.comp(14,14)),i); h=turn(k.cs(k.comp(18,18)),i); r.metal('모서리 판',plate(c,zd+.02,zd+.6),(u*3,v*3,4),col='b0b9c0',b=.18); r.metal('이음 테',plate(turn(k.cs(k.comp(33,24)),i),zd+.02,zd+.38),(u*2.5,v*2.5,2),col='b0b9c0',b=.12)
        r.team('팀 색 집게',clad(base,turn(tm.cs(tm.piece(34,2,tm.al)),i),.46),(x*6,y*6,2.5)); r.team('팀 색 걸쇠',clad(body,turn(tm.cs(tm.piece(46,22,tm.al)),i),.55,z1=zt-.2),(x*5,y*5,8))

def gfac(r):      # 견본 때 손으로 적은 조립법. 지금은 같은 계열과 맞추려고 자동 조립을 쓴다
    k,H=r.k,r.H; zt=H-T-G; zf=1.2; t=k.tile(T+G); w=1.95; out=prism(t,0,zt-w)+loft(t,zt-w,oct_(40.6,30),zt); fl=oct_(32,20); inn=loft(fl,zt-w,oct_(39.4,29),zt+.01)+prism(S.grow(fl,.02),zf-.4,zt-w); wall=out-inn; body=wall; floor=S.grow(fl,.3); fm=k.sym(k.hexs('6e7080'))&k.sym(k.box(16,16,80,80)); marks=[k.cs(q)^S.grow(fl,-.02) for q in k.comps(fm,12)]
    if r.gate:      # 원본은 문이 난 변의 벽을 바닥, 화살표, 대각선 기둥 둘로 덮어 그린다
        for i,n in ((2,'factory-in-3'),(0,'factory-out-3')):
            g=kit.Kit(n); arr=[g.cs(q) for q in g.comps(g.hexs('6e7080'),8) if not(q[:3].any() or q[-3:].any() or q.sum()>90)]; sx=-1 if i==2 else 1; half=pp((0,0),(sx*60,60),(sx*60,-60))
            keep=union2([pp(*[(sx*x,y_*y) for x,y in((48.6,48.6),(48.6,32),(38.5,22.5),(30.5,30.5))]) for y_ in(1,-1)])^k.tile(T+G); wall=wall-prism(half,zf-.4,99)+prism(keep,0,zt-.05)
            strip=(half^k.tile(.05))-keep; r.metal('문 바닥',prism(strip-floor,0,zf),(sx*5,0,0),col='4a4b53',b=.08,rough=.6,metal=.5)
            for c in arr: r.metal('화살표',plate(c^k.tile(.1),zf-.02,zf+.4),(sx*3,0,3),col='6e7080',b=.12)
        marks=[c for c in marks if abs(S.centre(c)[0])<=abs(S.centre(c)[1])+.3]
    r.metal('벽틀',wall,(0,0,3),b=.22)
    r.metal('바닥',prism(floor,0,zf),(0,0,-3),col='4a4b53',b=.05,rough=.6,metal=.5)
    for c in marks: x,y=S.centre(c); r.metal('바닥 표시판',plate(c,zf-.02,zf+.42),(x*.35,y*.35,3),col='6e7080',b=.14)
    for q in k.comps(k.hexs('fdb380','c45f5f'),12):
        c=k.cs(q); x,y=S.centre(c); l=max(abs(x),abs(y)); big=c.area()>10
        if r.gate and abs(x)>abs(y): continue
        r.paint('주황 큰 판' if big else '주황 작은 판',clad(body,c),k.mid('fdb380','c45f5f'),(x/l*(6 if big else 3.5),y/l*(6 if big else 3.5),5 if big else 6),b=.15)

@b('phase-weaver')
def weaver(r):
    k,H=r.k,r.H; deck,foot,rid,hol=oct_(28,26),oct_(28,12),oct_(20.6,8.6),oct_(16,6.9); zd,zt=5.8,H-T-G; base=housing(k,deck,zd); inn=loft(hol,zt-2.6,oct_(19.8,8.3),zt+.01)+prism(hol,-1,zt-2.6); tower=loft(foot,zd,rid,zt); body=base+tower-inn
    r.metal('밑동',base-inn-seat(foot,zd)); r.metal('비탈 몸통',tower-inn,(0,0,5))
    for i in range(4): x,y=SIDE[i]; u,v=DIAG[i]; r.paint('주황 집게',clad(body,turn(k.cs(k.piece(32,8)),i),.5,z0=zt-3.2),'eab678',(x*5,y*5,10),b=.16); r.paint('모서리 띠',clad(base,turn(k.cs(k.piece(10,6)),i)),'eab678',(u*4.5,v*4.5,1.5),b=.14)
    r.win=zt-1.4

@b('mender')
def mender(r):
    k,H=r.k,r.H; t,g=.3,.02; tl=k.tile(t+g); zr,zm=6.2,3.6; foot=oct_(8,6.3)
    out=prism(tl,0,zr-1.)+loft(tl,zr-1.,oct_(12.4,11.4),zr); moat=loft(oct_(8.6,7.4),zm,oct_(11.7,10.8),zr+.01); r.metal('밑동',out-moat,b=.16); r.metal('가운데 뿔',loft(foot,zm-.05,disc(0,0,1.02,20),H-.0),(0,0,5),b=.16)
    for q in k.comps(k.family(16,2),8): c=k.cs(q); x,y=S.centre(c); l=max(abs(x),abs(y)); r.paint('초록 판',clad(out-moat,c,t,g),'84f490' if 0 else k.mid('62ae7e','84f490'),(x/l*3.5,y/l*3.5,2.5),b=.1)

@b('laser-drill')
def ldrill(r):
    k,H=r.k,r.H; rim,inn,hol=oct_(40,29.5),oct_(36,24),oct_(28,19); zt=H-T-G; body=housing(k,rim,zt,2.); pit=loft(hol,zt-3.,inn,zt+.01)+prism(hol,.35,zt-3.); r.metal('통 모양 몸체',body-pit,b=.24); r.metal('드릴 구멍 바닥',prism(S.grow(hol,-.05),0,.36),(0,0,-2),col='4a4b53',b=.03,rough=.8,metal=.1)
    for q in k.comps(k.family(48,2),10): c=k.cs(q); x,y=S.centre(c); l=max(abs(x),abs(y)); i=0 if abs(x)>abs(y) else 1; r.paint('보라 띠',clad(body-pit,c),'8a73c6',(np.sign(x)*5*(1-i),np.sign(y)*5*i,4),b=.14)
@b('laser-drill-rotator')
def lrot(r):
    k=r.k; c=k.cs(k.sym(k.al)); zp,top=1.5,3.4; arm=lambda a,b_,h0,h1:M.hull_points(np.array([(x,y/4,z) for x in(-3.,3.) for y,z in((a,h0),(b_,h1),(b_,h1-1.3),(a,h0-1.3))]))
    tips=union(around(arm(27.5,37,zp,top)))^prism(c,-1,9); r.metal('십자 팔',(prism(c^oct_(28,28),0,zp)+tips),b=.22)
@b('laser-drill-top')
def ltop(r):
    k=r.k; H=4.3; foot,ring,rec,flo=oct_(24,9.4),oct_(16,6),oct_(12,4.6),oct_(8,2.8); r.metal('축 덮개',loft(foot,0,S.grow(ring,.35),2.4)+loft(S.grow(ring,.35),2.4,ring,H)-loft(flo,H-1.5,rec,H+.01),b=.22); r.metal('받침',prism(S.grow(flo,-.04),H-2.2,H-1.4),(0,0,4),b=.08)

@b('cryofluid-mixer')
def mixer(r):
    k,H=r.k,r.H; deck,ring=oct_(28,25),oct_(18.5,8); zd,zt=6.6,H-T-G; base=housing(k,deck,zd); pan=k.cs(k.fill(k.sym(~k.al|k.hexs('ffffff')))); pan=oct_(12.2,5.2)
    pk=union([prism(disc(x*5,y*5,2.72,28),zd,H+1) for x in(-1,1) for y in(-1,1)]); foot=oct_(28,20); tw=loft(foot,zd,S.grow(ring,-.1),zt-1.)-pk; win=prism(pan,zd+.6,H+1); body=base+loft(foot,zd,S.grow(ring,-.1),zt-1.)+prism(ring,zt-1.05,zt)       # 판을 덧댈 자리는 네 귀퉁이의 홈과 떨어져 있어 홈 없는 몸체로 충분하다
    r.metal('밑동',base-seat(foot^S.grow(deck,-.3),zd)); r.metal('비탈 몸통',tw-win,(0,0,5)); r.metal('유리 테',prism(ring,zt-.92,zt)-win,(0,0,11),b=.2)
    for x in(-1,1):
        for y in(-1,1):
            c=disc(x*5,y*5,2.,28); d=np.array([x,y,1.7])/np.sqrt(2+1.7**2); p=np.array([x*5,y*5,8.1]); r.metal('모서리 통',plate(c,zd,8.,.0),(x*3.5,y*3.5,4),b=.24); r.metal('통 꼭지',tube(p-d*1.4+[0,0,.1],p+d*.75,1.,20)-prism(S.rect(-20,-20,20,20),0,7.6),(x*5,y*5,8),col='b0b9c0',b=.14)
    for q in k.comps(k.family(32,2),8): c=k.cs(q); x,y=S.centre(c); l=max(abs(x),abs(y)); r.paint('파란 쐐기',clad(body-win,c,z0=0 if l>5 else zt-1.6),'6f80e8',(x/l*5,y/l*5,4 if l>5 else 9),b=.13)
    r.glass=True

@b('factory-top-3')
def ftop(r):
    k=r.k; zt=13.1; zw=10.; o1,o2=oct_(28,13.2),oct_(20,9.6); up=oct_(24,11.3); ring=loft(o1,zt-1.9,up,zt)-loft(S.grow(o2,.0),zt-2.,S.grow(o2,.0),zt+.1); r.metal('가운데 고리',ring,(0,0,5),b=.2)
    w=1.12
    for x,y in((1,1),(-1,1),(-1,-1),(1,-1)):
        u=np.array([x,y,0])/math.sqrt(2); v=np.array([-y,x,0])/math.sqrt(2); a,b_=6.7,16.2; B_=lambda d,z,h:[u*d+v*s*w+np.array([0,0,z-q]) for s in(-1,1) for q in(0,h)]
        beam=M.hull_points(np.array(B_(a,zt-.75,1.15)+B_(b_,zw,1.15))); leg=M.hull_points(np.array([u*d+v*s*w+np.array([0,0,z]) for s in(-1,1) for d in(15.1,16.2) for z in(0.,)]+[u*d+v*s*w+np.array([0,0,z]) for s in(-1,1) for d,z in((15.1,zw+.42-1.),(16.2,zw-1.))])); lim=prism(k.tile(.04),-1,99); r.metal('기둥과 보',(beam+leg)^lim,(x*3,y*3,2),b=.2)

PEAK.update({'battery-top':11.91,'battery-large-top':19.77,'radar':3.67})
@b('battery-top')
def batt(r):
    """창이 뚫린 겉껍질. 안쪽 전지(battery)의 빛이 가운데 구멍으로 보인다"""
    k,H=r.k,r.H; t,g=.3,.02; ring,hol=oct_(8.2,3.4),disc(0,0,1.,24); zd=H-.62; body=housing(k,oct_(12,8.6),zd,1.,t+g); r.metal('통',body-prism(hol,1,99)-seat(ring,zd,.35),col='989aa4',b=.16)
    r.metal('구멍 테',prism(ring,zd-.02,H)-prism(hol,1,99),(0,0,4),col='b0b9c0',b=.16)
    for q in k.comps(k.hexs('f8c166'),12): c=k.cs(q)-S.grow(ring,.03); x,y=S.centre(c); r.paint('노란 전극 판',clad(body,c,t,g),'f8c166',(0,np.sign(y)*3,3),b=.1)
    r.add('구멍 안벽',prism(S.grow(hol,.2),H-5,H-.7)-prism(hol,H-4.8,99),'4a4b53',b=.03,rough=.8,metal=.1)
@b('battery')
def battin(r):
    """겉껍질 속의 전지. 구멍으로만 보인다"""
    k,H=r.k,r.H; r.metal('안쪽 통',prism(k.tile(1.25),0,H-1.),b=.1); r.paint('전지',disc_(0,0,.97,0,H),'fb9567',(0,0,3),b=.12)
def disc_(x,y,rd,z0,z1): return prism(disc(x,y,rd,24),z0,z1)
WIN9=[(0,0)]+[(x*3,y*3) for x in(-1,1) for y in(-1,1)]+[(4*x,4*y) for x,y in((1,0),(-1,0),(0,1),(0,-1))]
@b('battery-large-top')
def battl(r):
    """두 층으로 솟은 겉껍질과 오목한 뚜껑, 창 아홉 개"""
    k,H=r.k,r.H; deck,foot,rim,dish,mid=oct_(40,32),oct_(32,20),oct_(24.3,12),oct_(23.4,8.4),oct_(10,5); zd,zw,zm=11.2,H-2.1,H-3.; base=housing(k,deck,zd,2.); tower=prism(foot,zd-.05,zw)+loft(foot,zw,rim,H); bowl=loft(mid,zm,dish,H+.01); win=union([disc_(x,y,1.,1,99) for x,y in WIN9]); body=base+tower
    r.metal('밑동',base-seat(foot,zd),b=.24); r.metal('윗단',tower-bowl-win-seat(foot,zd),(0,0,5),b=.24); r.add('창 안벽',prism(oct_(22,11),H-8,H-7.6)+union([disc_(x,y,1.2,H-8,H-4.4)-disc_(x,y,1.,1,99) for x,y in WIN9]),'4a4b53',b=.03,rough=.8,metal=.1)
    for f in np.unique(k.fam[k.fam>1]):
        for q in k.comps(k.fam==f,40): c=k.cs(q); x,y=S.centre(c); l=max(abs(x),abs(y)); r.paint('노란 전극 띠',clad(body-prism(dish,zw-1,99),c),'f8c166',(x/l*5,y/l*5,3),b=.13)
@b('battery-large')
def battlin(r):
    k,H=r.k,r.H; r.metal('안쪽 통',prism(oct_(24,14),0,H-1.),b=.1)
    for x,y in WIN9: r.paint('전지',disc_(x,y,.97,0,H),'fb9567',(x*.4,y*.4,3),b=.12)
@b('solar-panel-large')
def solarl(r):
    """테두리 안의 줄무늬 판. 밝은 줄은 살짝 높은 띠, 비스듬한 밝은 줄은 그 위의 얇은 조각"""
    k,H=r.k,r.H; zt=H-1.6; zp=zt-1.; ob,oi=oct_(40,33),oct_(44,37); base=housing(k,S.rect(-11,-11,11,11),zt,1.); r.metal('틀',base-loft(ob,zp,oi,zt+.01)-prism(S.grow(ob,-.4),zp-.7,99),b=.22)
    foot,rid,flo=oct_(20,13),oct_(16,10.5),oct_(12.6,8.6); pan=S.grow(ob,.1)-S.grow(foot,-.3); sl=union2([S.rect(-11,(40-8*i)/4-1,11,(40-8*i)/4) for i in range(10)])^pan; dg=k.cs(k.family(24,11)); kw=dict(rough=.2,metal=.55,b=.05)
    r.add('어두운 판',prism(pan,zp-.6,zp+.1),'464a60',(0,0,2),**kw); r.add('밝은 줄',prism(sl,zp+.02,zp+.34),'545873',(0,0,4),**kw); lo,hi=dg^(pan-S.grow(sl,.02)),S.grow(dg^sl,-.02); r.add('비스듬한 줄',prism(lo,zp+.02,zp+.13)+prism(hi,zp+.3,zp+.37),'73789a',(0,0,6),b=.0,rough=.2,metal=.55)
    r.metal('가운데 함',prism(foot,zp-.5,zp+.6)+loft(foot,zp+.6,rid,H)-loft(flo,H-.9,rid,H+.01)-prism(flo,H-1.2,99),(0,0,6),b=.2); r.metal('함 바닥',prism(S.grow(flo,.15),H-1.5,H-1.1),(0,0,7),b=.05); r.paint('노란 고리 표시',plate(k.cs(k.hexs('f8c166')),H-1.15,H-.8),'f8c166',(0,0,10),b=.08)
@b('combustion-generator')
def comb(r):
    k,H=r.k,r.H; t,g=.3,.02; zt=H-.3; zd=H-1.; pit=oct_(11.4,6.2); cr=k.cs(k.sym(k.fill(k.family(6*0+16,8)))); tile=k.tile(t+g); body=housing(k,oct_(12.4,8.8),zd,1.,t+g); arm=prism(cr^tile,0,zt)
    r.metal('통',body-prism(pit,zd-.55,99)-arm,b=.16); r.metal('어두운 홈',prism(S.grow(pit,.1),zd-.9,zd-.5)-arm,(0,0,1.5),col='565666',b=.04,rough=.7,metal=.3); r.paint('구릿빛 십자 판',arm,'c8a58f',(0,0,4),b=.13,metal=.5)
    for q in k.comps(k.family(16,0),12):
        c=k.cs(q); x,y=S.centre(c)
        if max(abs(x),abs(y))<1: r.paint('노란 고리',prism(c,zt-.02,H),'f8c166',(0,0,7),b=.1)
        else:
            u,v=np.sign(round(x)),np.sign(round(y)); e=4.; w=1.; side=S.rect(*((min(u*(e-t),u*e),-w,max(u*(e-t),u*e),w) if u else (-w,min(v*(e-t),v*e),w,max(v*(e-t),v*e)))); r.paint('노란 집게',prism(side,0,zt+.3)+prism(c,zt+.02,zt+.3),'f8c166',(u*3,v*3,4),b=.1)
    r.metal('가운데 마개',prism(k.cs(k.sym(k.comp(16,16))),zt-.04,zt+.12),(0,0,6),b=.05)
@b('illuminator')
def lamp(r):
    """비스듬한 흰 줄은 전등 유리에 비친 빛을 그린 것이라 부품으로 만들지 않고, 매끈한 유리판으로 대신한다"""
    import auto; auto.build(r); k=r.k; r.P=[p for p in r.P if p.name!='색 판']; lens=k.cs(k.sym(k.fill(k.hexs('a9adb7','ffffff','f5f5f7')&k.box(7,7,25,25)))); lo,hi=tops(r.body,S.grow(lens,-.6)); r.add('전등 유리',prism(S.grow(lens,-.04),lo-.2,lo+.35),'dfe4ea',(0,0,5),b=.14,rough=.12,metal=.25)
@b('pulverizer')
def pulv(r):
    """귀퉁이 기둥 사이가 트여 속에서 도는 고리가 보인다. 귀퉁이와 가운데 축은 pulverizer-top"""
    k=r.k; r.metal('어두운 받침',prism(k.tile(.32),0,4.5),col='4a4b53',b=.14,rough=.7,metal=.3)
@b('pulverizer-top')
def pulvt(r):
    k,H=r.k,r.H; t=k.tile(.02); roof=prism(t,0,H-1.9)+loft(t,H-1.9,S.rect(-1.5,-1.5,1.5,1.5),H)
    for q in k.comps(k.al,8):
        c=k.cs(q); x,y=S.centre(c)
        if max(abs(x),abs(y))<1: r.metal('가운데 축',prism(c,4.3,H-1.),(0,0,3),col='6e7080',b=.2)
        else: r.metal('귀퉁이 기둥',roof^prism(c,0,99),(np.sign(x)*2,np.sign(y)*2,0),b=.2)
@b('pulverizer-rotator')
def pulvr(r):
    k,H=r.k,r.H; tip=k.sym(k.hexs('b0b9c0')); ring=k.cs(k.sym(k.al))-k.cs(tip); r.metal('고리',prism(ring,.35,H-.45),b=.16)
    for q in k.comps(tip,8): c=k.cs(q); x,y=S.centre(c); r.metal('고리 귀',prism(c,0,H),(x*.4,y*.4,1.5),col='b0b9c0',b=.2)
def finish(r,body,main=0):
    """몸체를 손으로 만든 건물에 팀 색 판과 색 조각을 자동 조립과 같은 규칙으로 덧댄다"""
    import auto; k=r.k; r.body=body; r.o=k.o; r.T,r.g=(.3,.02) if k.W<=32 else (.42,.03); r.main=main; r.fam=k.fam; import side as SD; SD.skin(r); auto.teams(r); auto.accents(r,k.fam,None)
@b('atmospheric-concentrator')
def atmos(r):
    """네 귀퉁이의 유리 통, 그 사이로 들어오는 파란 관, 가운데 배기구"""
    k,H=r.k,r.H; zd=H-3.6; deck,rim,foot,win=oct_(41,31),oct_(12.4,7.6),oct_(15.4,10.4),oct_(9.8,5.8); base=housing(k,deck,zd,2.); at=[(x*4.875,y*4.875) for x in(-1,1) for y in(-1,1)]; P=lambda c,x,y:c.translate((x,y))
    hub=oct_(9.4,5.6); hol=disc(0,0,1.5,20); wells=union([prism(P(win,x,y),zd-4.,99) for x,y in at]); tubes=[(prism(P(foot,x,y),zd-.05,H-1.5)+loft(P(foot,x,y),H-1.5,P(rim,x,y),H)) for x,y in at]; hb=prism(hub,zd-.05,zd+1.)+loft(hub,zd+1.,S.grow(hub,-.45),zd+1.45); body=base+union(tubes)+hb
    r.metal('밑동',base-wells-prism(hol,zd-3,99)-union([seat(P(foot,x,y),zd) for x,y in at]),col='6e7080',b=.22)
    for (x,y),m in zip(at,tubes): r.metal('유리 통 테두리',m-prism(P(win,x,y),zd-4,99),(np.sign(x)*2.5,np.sign(y)*2.5,5),b=.22)
    r.metal('배기구 테두리',hb-prism(hol,zd-3,99)-union(tubes),(0,0,7),col='6e7080',b=.18); r.hole('배기구',hol,zd-3.2,zd+.9,'2f3035')
    for q in k.comps(k.sym(k.hexs('6e7080')&k.box(30,30,66,66)&~k.box(41,41,55,55)),10): c=k.cs(q)-S.grow(hub,.05); r.metal('관 받침',prism(c,zd-.02,zd+.45),(0,0,3),b=.1)
    finish(r,body-wells); r.glass=True; r.win=H-1.3
@b('small-heat-redirector')
def sheat(r):
    """비스듬한 지붕 위에 구멍 난 받침 넷, 가운데 열 덩어리, 그 사이를 잇는 주황 이음매"""
    k,H=r.k,r.H; tl=k.tile(EDGE); z0,z1=6.9,11.4; base=prism(tl,0,z0)+loft(tl,z0,oct_(12,7),z1); N=k.comps(k.sym(k.hexs('6e7080'),False),8); pads=[k.cs(q) for q in N if q.sum()>180]; arcs=[k.cs(q) for q in N if q.sum()<90]; dia=k.cs(next(q for q in N if q[32,32]))
    r.metal('비탈 지붕',base,b=.24); core=loft(oct_(11.2,6.),z1-.5,dia,H-.02); r.metal('가운데 열 덩어리',core,(0,0,8),b=.24); body=base+core
    for c in pads: x,y=S.centre(c); r.metal('구멍 난 받침',prism(c,4.,z1+.1)-base-S.grow(oct_(11.2,6.),.03).__class__() if False else prism(c,4.,z1+.1)-base-core,(np.sign(x)*3,np.sign(y)*3,4),col='6e7080',b=.18)
    for c in arcs: x,y=S.centre(c); r.metal('고리 받침',prism(c-S.grow(oct_(11.2,6.),.03),z1-3,z1+.45)-base,(x*.6,y*.6,5),col='6e7080',b=.14)
    mid=k.box(12,12,52,52)
    for q in k.comps(k.family(32,2)&mid,10): c=k.cs(q); x,y=S.centre(c); r.paint('주황 이음매',prism(c,z1-4,z1+1.2)-core-base,k.mid('fdb380','bc5452'),(x*.7,y*.7,7),b=.16)
    q=k.fam.copy(); k.fam=np.where(mid&k.al,0,k.fam); finish(r,body); k.fam=q
def xblock(r,shape,cross,mid,hx,hm,lens=False):
    """한 칸짜리 다리 끝과 관 부품: 사방에 드나드는 자리가 파인 몸체 위에 X자 판"""
    k,H=r.k,r.H; t,g=.3,.02; tl=shape^k.tile(EDGE); zp=H-(.45 if mid is not None else 0); body=prism(tl,0,zp-1.7)+loft(tl,zp-1.7,oct_(8.6,6.4),zp-.05); port=union(around(prism(k.cs(k.sym(k.box(12,0,20,4),False)&k.sym(PORT(k),False))^S.rect(-2,2.8,2,5),zp-3.6,99)))
    r.metal('몸체',body-port-prism(cross,zp-.5,99),b=.18); r.metal('X자 판',prism(cross^S.grow(tl,-.1),zp-2.2,zp)-port,(0,0,3),col=hx,b=.14)
    if mid is not None: r.add('가운데 단추',prism(mid,zp-.02,H),hm,(0,0,6),b=.12,rough=.12 if lens else .42,metal=.35 if lens else .75)
def PORT(k):
    """변 가운데에서 둘레 비탈과 밝기가 다른 조각"""
    q=np.zeros_like(k.m)
    for i in range(4):
        L=np.rot90(k.c,-i); b=np.zeros_like(q); m=L==L[1,k.W//2]; lab,_=__import__('scipy.ndimage',fromlist=['x']).label(m&k.box(8,0,24,6)); b=lab==lab[1,k.W//2]; q|=np.rot90(b,i)
    return q
@b('bridge-conveyor')
def bconv(r): k=r.k; xblock(r,oct_(16,14.6),k.cs(k.sym(k.fill(k.hexs('4a4b53')))),disc(0,0,1.,20),'4a4b53','6e7080')
@b('bridge-conduit')
def bcond(r): k=r.k; xblock(r,oct_(16,14.6),k.cs(k.sym(k.fill(k.piece(16,9,k.hexs('6e7080'))))),disc(0,0,1.05,20),'6e7080','b9c4cc',True)
@b('underflow-duct')
def uduct(r): k=r.k; xblock(r,oct_(16,10.5),k.cs(k.sym(k.piece(16,16,k.hexs('6e7080')))),None,'6e7080','989aa4')
@b('surge-router')
def srout(r):
    """솟은 네모 판을 귀퉁이의 ㄱ자 쇠 넷이 감싼다"""
    k,H=r.k,r.H; t,g=.3,.02; tl=k.tile(EDGE); sq=S.rect(-2.05,-2.05,2.05,2.05); ft=S.rect(-3.,-3.,3.,3.); zd=H-2.4; body=prism(tl,0,zd); r.metal('통',body-seat(ft,zd),col='4a4b53',b=.16,rough=.6,metal=.45); r.metal('솟은 판',prism(ft,zd-.02,H-1.05)+loft(ft,H-1.05,sq,H),(0,0,4),col='6e7080',b=.18)
    for q in k.comps(k.sym(k.fam>1),12): c=k.cs(q)-S.grow(ft,.03); x,y=S.centre(c); r.paint('귀퉁이 쇠',prism(c,0,zd+.42)-body,k.mid('ffd27e','d4806b'),(np.sign(x)*2.5,np.sign(y)*2.5,1),b=.12)
    import side as SD; r.body=body; r.o=k.o; r.T,r.g=t,g; r.main=0; r.fam=k.fam; SD.skin(r)
@b('beam-node')
def bnode(r):
    """비탈진 받침 가운데의 송신 꼭지와 네 변의 초록 집게"""
    k,H=r.k,r.H; out=k.cs(k.sym(k.fill(k.al)))^k.tile(.32); top=oct_(5.,3.); zd=5.4; zt=H-1.5; body=prism(out,0,zd)+loft(out,zd,top,zt); r.metal('비탈 받침',body-prism(disc(0,0,1.,20),zt-1,99),b=.2); r.metal('송신 꼭지',prism(disc(0,0,1.,20),zt-1,H-.35)+loft(disc(0,0,1.,20),H-.35,disc(0,0,.7,20),H),(0,0,5),col='6e7080',b=.12)
    for q in k.comps(k.sym(k.hexs('6e7080'))&~k.box(11,11,21,21),8): c=k.cs(q)^out; x,y=S.centre(c); r.metal('귀퉁이 받침',prism(c,2,zd+2.1)-body,(x*.8,y*.8,3),col='6e7080',b=.14)
    finish(r,body)
