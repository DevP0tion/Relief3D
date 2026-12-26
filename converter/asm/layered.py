"""여러 층으로 그려지는 건물의 조립법. 원본의 층(바닥, 도는 날개, 피스톤, 유체, 유리)과 그리기 코드를 보고 어느 부분이 뚫려 있고 어느 부분이 위에 얹히는지 정했다. 단면의 높이는 확정된 높이표(peak03.txt)를 따른다"""
from recipes import *
import recipes as Q, auto, kit
F=auto.F
def tint(k,q): return F.unlab(np.median(k.o.base[q],0))      # 명암을 뺀 색
def outline(k,d=EDGE): return k.cs(k.sym(k.fill(k.al)))^k.tile(d)
def block(o,z,ch,inn=None):
    """윤곽 o의 곧은 옆벽 위에 깎인 면"""
    return prism(o,0,z-ch)+loft(o,z-ch,inn if inn is not None else S.grow(o,-ch),z)
def holes_of(k): return k.sym(~k.al&k.fill(k.al))
def win(r,z): r.win=z          # 몸통의 창으로 보이는 것(피스톤, 도는 날개, 유체)이 놓이는 높이
def mask_fam(k,q): k.fam=np.where(q&k.al,0,k.fam)      # 다른 층이 그리는 색 조각은 몸체에서 뺀다
def rad(k): X,Y=np.meshgrid(np.abs(np.arange(k.W)+.5-k.W/2),np.abs(np.arange(k.H)+.5-k.H/2)); return X,Y

@b('steam-generator')
def steam(r):
    """가운데 마름모는 -cap 층이 위에 다시 그리므로 몸체에서는 우묵한 그릇으로 비워 두고, 그 속에서 날개가 돈다"""
    k,H=r.k,r.H; zd=H-T-G; flo=oct_(15.5,4.4); body=block(k.tile(EDGE),zd,1.,oct_(28,17.5))-loft(flo,3.6,oct_(24.6,10.4),zd+.01); r.metal('몸체',body,b=.22); r.metal('그릇 바닥',prism(S.grow(flo,.05),3.,3.64),(0,0,2),col='6e7080',b=.03); X,Y=rad(k); mask_fam(k,(X<18)&(Y<18)); finish(r,body)
@b('steam-generator-cap')
def steamc(r):
    """그릇 바닥에서 올라온 축과 그 위의 뚜껑. 날개는 뚜껑의 노란 테 바로 밑에서 돈다"""
    k,H=r.k,r.H; r.metal('축',prism(oct_(10.5,3.4),0,H-3.1),b=.12,col='6e7080'); sk=oct_(16,4.4); inn=oct_(12.2,3.2); yel=k.fam>1; r.paint('노란 테',prism(sk,H-3.2,H-2.7)+loft(sk,H-2.7,inn,H-1.75),tint(k,yel),(0,0,4),b=.14); r.metal('뚜껑',prism(inn,H-1.8,H-1.6)+loft(inn,H-1.6,oct_(5,.9),H),(0,0,7),b=.14)
@b('steam-generator-turbine')
def steamt(r):
    """기울어진 날개 넷"""
    k,H=r.k,r.H
    for i in range(4):
        c=turn(M.hull_points(np.array([(x/4,y/4,z+d) for y in(9.5,20.6) for x,z in((-4.6,H-.35),(4.6,0)) for d in(0,.34)])),i); u,v=SIDE[i]; r.metal('날개',c,(u*3,v*3,0),b=.08)

@b('separator')
def separ(r):
    """둥근 홈 속에서 광재 위로 날개가 돈다. 가운데 섬은 홈 바깥 테와 비슷한 높이의 낮은 뿔대"""
    k,H=r.k,r.H; zd=H-T-G; ch,isl=oct_(16,8.4),oct_(12,6.4); body=block(k.tile(EDGE),zd,1.2,oct_(28,17))-loft(ch,zd-2.1,oct_(24,11.5),zd+.01)-prism(ch,-1,zd-2.05); r.metal('몸체',body,b=.22); core=prism(isl,0,zd-2.5)+loft(isl,zd-2.5,oct_(6,1.2),zd-.4); r.metal('가운데 섬',core,(0,0,5),b=.18); finish(r,body+core); win(r,zd-1.9)
def swap(r,c):
    """저절로 조립한 부품에서 윤곽 c 안쪽을 비운다"""
    P=[]
    for p in r.P:
        x0,y0,z0,x1,y1,z1=p.m.bounding_box(); m=p.m-prism(c,-2,99); L=[d for d in m.decompose() if d.volume()>.05] if not m.is_empty() else []
        if L: p.m=S.union(L); P.append(p)
    r.P=P
@b('disassembler')
def disas(r):
    k=r.k; auto.build(r); isl,ch=oct_(18,9.6),oct_(24.2,14); swap(r,S.grow(ch,-.02)); zr=8.; core=prism(isl,0,zr-2.4)+loft(isl,zr-2.4,oct_(9.2,3.8),zr); r.metal('가운데 섬',core,(0,0,5),b=.2); X,Y=rad(k); f=k.fam.copy(); mask_fam(k,(X>21)|(Y>21)); del r.top; finish(r,core); k.fam=f; win(r,7.6)

@b('vent-condenser')
def vent(r):
    """귀퉁이에서 올라와 가운데 통을 받치는 X자 다리. 그 밑 받침(-bottom) 속에서 날개가 돈다"""
    k,H=r.k,r.H; w=1.72; arms=[]
    for x,y in DIAG:
        u=np.array([x,y,0])/math.sqrt(2); v=np.array([-y,x,0])/math.sqrt(2); q=lambda d,s,z:u*d+v*s*w+np.array([0,0,z]); a,b_=4.,14.75; za,zb=7.9,5.7
        m=M.hull_points(np.array([q(a,s,za-.75) for s in(-1,1)]+[q(a,0,za)]+[q(b_,s,zb-.75) for s in(-1,1)]+[q(b_,0,zb)]+[q(a,s,za-1.5) for s in(-1,1)]+[q(b_,s,zb-1.6) for s in(-1,1)])); foot=M.hull_points(np.array([q(d,s,z) for d in(12.9,b_) for s in(-1,1) for z in(1.,zb-1.)])); arms.append(m); r.metal('다리',m+foot,(x*3.5,y*3.5,0),b=.16)
        band=M.hull_points(np.array([q(d,s*1.06,z_-.7+.12) for d,z_ in((6.5,za-(2.5)*.2047),(8.6,za-4.6*.2047)) for s in(-1,1)]+[q(d,0,z_+.16) for d,z_ in((6.5,za-2.5*.2047),(8.6,za-4.6*.2047))]+[q(d,s*1.06,z_-1.55) for d,z_ in((6.5,za-2.5*.2047),(8.6,za-4.6*.2047)) for s in(-1,1)])); r.metal('다리 띠',band,(x*3.5,y*3.5,2),col='6e7080',b=.08)
    hub=oct_(19,8.2); hole=oct_(7.6,1.2); tub=prism(hub,za_:=5.9,6.7)+loft(hub,6.7,oct_(12.2,3.6),H-.3); body=tub-prism(hole,0,99); r.metal('가운데 통',body,(0,0,4),b=.2); r.metal('통 테',prism(oct_(11,2.4),H-.4,H)-prism(hole,0,99),(0,0,6),b=.12); k2=r.k
    for q_ in k.comps(k.sym(k.fam>1),8): c=k.cs(q_)-S.grow(oct_(11,2.4),.05); x,y=S.centre(c); lo,hi=tops(tub,c); r.paint('초록 판',(prism(c,lo-.2,hi+.1)^prism(S.grow(hub,.3),0,99)^(tub.translate((0,0,.5))+tub)),tint(k,k.fam>1),(x*.8,y*.8,5),b=.12)
@b('spore-press')
def spore(r):
    """비탈진 몸통의 네 창으로 피스톤이 드나들고, 가운데 통의 유리 밑에 기름이 고인다"""
    k,H=r.k,r.H; zd=7.2; zt=H; foot,rim,pit=oct_(24.6,15),oct_(12,8.4),oct_(8.2,5.4); ho=k.cs(holes_of(k)); base=block(k.tile(EDGE),zd,1.2,oct_(28,20)); tow=loft(foot,zd,rim,zt); bowl=loft(pit,zt-1.7,oct_(11.5,8),zt+.01)+prism(pit,zt-3.4,zt); body=base+tow-prism(ho,-1,99)-bowl; r.metal('밑동',base-prism(ho,-1,99)-seat(foot,zd),b=.2); r.metal('비탈 몸통',tow-prism(ho,-1,99)-bowl,(0,0,5),b=.22); r.metal('통 바닥',prism(S.grow(pit,.05),zt-3.8,zt-3.36),(0,0,6),col='565666',b=.03)
    for x in(-1,1):
        for y in(-1,1): r.metal('귀퉁이 마개',prism(disc(x*3,y*3,1.02,16),zd,zt-.5)-bowl,(x*2.5,y*2.5,6),b=.14)
    finish(r,base+tow); win(r,9.2); r.glare='spore-press-top'
@b('cultivator-top')
def cultt(r):
    """유리 지붕의 테와 네 변으로 내려가는 받침"""
    k,H=r.k,r.H; ring,gl=oct_(20.6,11.4),oct_(16,8); top=H; r.metal('유리 테',prism(ring,top-2.2,top-.9)+loft(ring,top-.9,S.grow(gl,.35),top)-prism(gl,-1,99),(0,0,3),b=.16); pur=k.fam>1
    for i in range(4):
        u,v=SIDE[i]; z=lambda y:top-.95-(y-19)/13*1.6; arm=M.hull_points(np.array([(x*3,y/4,q) for x in(-1,1) for y in(18.6,31.6) for q in(0,z(y))]))-prism(ring,-1,99)-prism(S.rect(-1,5,1,6),-1,99); r.metal('받침 팔',turn(arm,i),(u*3,v*3,0),b=.14)
        m=M.hull_points(np.array([(x,y/4,q) for y,w in((24.2,1.25),(28,2),(31.9,2)) for x in(-w,w) for q in(z(y)-.3,z(y)+.36)])); r.paint('보라 이음쇠',turn(m,i),tint(k,pur),(u*4,v*4,3),b=.1)

@b('chemical-combustion-chamber')
def chem(r):
    """네 창 속에서 피스톤이 드나들고 가운데 창에 아르키사이트가 보인다"""
    k,H=r.k,r.H; zd=H-T-G; zf=7.; X,Y=rad(k); ho=holes_of(k); wide=k.cs(ho|((X<16)&(Y<16)&(X+Y<23)),d=.12); body=block(outline(k),zd,1.7)-prism(k.cs(ho),-1,99)-prism(wide,zf,99)-loft(wide,zd-1.4,S.grow(wide,1.),zd+.01); ring,hol=oct_(15,8.4),oct_(8,4.4); hub=loft(ring,zf-.02,S.grow(hol,.5),zf+1.35)-prism(hol,-1,99); r.metal('몸체',body,b=.22); r.metal('가운데 고리',hub-prism(k.cs(ho&((X>15)|(Y>15))),-1,99),(0,0,4),b=.16)
    for q in k.comps(k.sym(k.hexs('6e7080'))&(X<34)&(Y<34)&(X+Y>24),20): c=k.cs(q)-S.grow(wide,.98); (r.metal('모서리 판',plate(c,zd-.02,zd+.4),(S.centre(c)[0]*.4,S.centre(c)[1]*.4,4),col='6e7080',b=.12) if c.area()>.6 else None)
    finish(r,body); win(r,zf+1.)
@b('pyrolysis-generator')
def pyro(r):
    """여덟 창 속에서 피스톤이 드나든다"""
    k,H=r.k,r.H; zd=H-T-G; X,Y=rad(k); ho=holes_of(k); slots=[k.cs(q) for q in k.comps(ho,20) if S.centre(k.cs(q))[0]**2+S.centre(k.cs(q))[1]**2>4]; dish,ring,hol=oct_(17,7.4),oct_(15.6,6.8),oct_(9,4.6); body=block(outline(k),zd,1.7)-loft(dish,zd-1.5,S.grow(dish,.5),zd+.01)-prism(k.cs(ho),-1,99)-union([loft(c,zd-.9,S.grow(c,.7),zd+.01) for c in slots]); hub=loft(ring,zd-1.52,S.grow(hol,.55),zd-.1)-prism(hol,-1,99); r.metal('몸체',body,b=.22); r.metal('가운데 고리',hub,(0,0,4),b=.16)
    for q in k.comps(k.sym(k.hexs('6e7080'))&(X+Y>36),16):
        c=k.cs(q)-S.grow(union2(slots),.72)
        if c.area()>.7: x,y=S.centre(c); r.metal('모서리 판',plate(c^S.grow(outline(k),-1.7),zd-.02,zd+.36),(x*.4,y*.4,4),col='6e7080',b=.1)
    finish(r,body+hub); win(r,zd-1.3)
@b('electric-heater')
def eheat(r):
    """테두리에서 X자로 솟아 가운데 고리에서 만나는 비탈. 고리 안은 우묵하고, 팔마다 둥근 마개가 하나"""
    k,H=r.k,r.H; X,Y=rad(k); zd=8.2; body=block(k.tile(EDGE),zd,1.3,oct_(27,20.5)); arm=oct_(13,5.8); rim,dish=oct_(10,4.4),oct_(6,2.6); hill=loft(arm,zd,rim,H)+union([M.hull_points(np.array([[x*c-q*y*w,y*c+q*x*w,z] for c,w,z in((1.2,1.5/1.414,zd-.1),(5.6,1.75/1.414,zd-.1),(1.2,1.35/1.414,H-.9),(2.2,1.3/1.414,H-1.1),(5.3,1.5/1.414,zd+.25)) for q in(-1,1)])) for x,y in DIAG]); bowl=loft(dish,H-1.7,oct_(9.3,4.1),H+.01)+prism(dish,H-2.2,H); r.metal('테두리',body-seat(arm,zd),col='6e7080',b=.22); r.metal('X자 비탈',hill-bowl,(0,0,5),b=.2); r.metal('가운데 바닥',prism(S.grow(dish,.05),H-2.6,H-1.68),(0,0,8),col='6e7080',b=.04)
    for x,y in DIAG: c=disc(x*3.6,y*3.6,1.02,16); lo,hi=tops(hill,c); r.metal('둥근 마개',prism(c,zd,(lo+hi)/2+.3)-bowl,(x*2.5,y*2.5,6),col='6e7080',b=.14)
    finish(r,body+hill)
@b('electrolyzer')
def elyz(r):
    """십자 물통 둘레에 끝이 초록색인 전극 넷. 전극은 넓은 밑동에서 좁아지는 뿔대"""
    k=r.k; auto.build(r); H=r.H; sp=[]
    for p in r.P:
        x0,y0,z0,x1,y1,z1=p.m.bounding_box(); L=[]
        for d in p.m.decompose(): a=d.bounding_box(); cx,cy=(a[0]+a[3])/2,(a[1]+a[4])/2; far_=abs(abs(cx)-4.2)<1.1 and abs(abs(cy)-4.2)<1.1 and a[3]-a[0]<5.4; (sp if far_ and a[5]>10.2 else L).append(d)
        p.m=S.union(L) if L else M()
    r.P=[p for p in r.P if not p.m.is_empty()]; hole=prism(k.cs(holes_of(k)),-1,99); tip=H-1.5
    for x,y in DIAG:
        a,b_=disc(x*4.25,y*4.25,2.35,20),disc(x*4.25,y*4.25,1.4,20); r.metal('전극 밑동',(prism(a,3,9.6)+loft(a,9.6,b_,tip))-hole,(x*3,y*3,4),col='6e7080',b=.14); r.paint('전극 끝',prism(disc(x*4.25,y*4.25,1.18,20),tip-.02,H-.35)+loft(disc(x*4.25,y*4.25,1.18,20),H-.35,disc(x*4.25,y*4.25,.85,20),H),tint(k,k.sym(k.fam>1)&k.sym(k.box(60,26,70,36))),(x*3,y*3,8),b=.08)
@b('beam-node')
def bnode2(r):
    """비탈진 받침 꼭대기의 낮은 마름모 판과 네 변의 초록 집게"""
    k,H=r.k,r.H; out=k.cs(k.sym(k.fill(k.al)))^k.tile(EDGE); top=oct_(5.6,2.4); zd=6.4; zt=H-.4; body=prism(out,0,zd)+loft(out,zd,top,zt); r.metal('비탈 받침',body,b=.2); r.metal('가운데 마름모 판',prism(oct_(4.6,1.6),zt-.02,H),(0,0,5),col='6e7080',b=.1)
    for q in k.comps(k.sym(k.hexs('6e7080'))&~k.box(11,11,21,21),8): c=k.cs(q)^out; x,y=S.centre(c); lo,hi=tops(body,c); r.metal('귀퉁이 받침',prism(c,2,(lo+hi)/2+.3)-body,(x*.8,y*.8,3),col='6e7080',b=.1)
    finish(r,body)
def xpiece(r,shape,cross,hx,mid=None,hm=None,lens=False):
    """한 칸짜리 다리 끝: 낮은 뿔대 몸체 위의 X자 뚜껑. 변 가운데의 반원은 얕게 파인 연결구"""
    k,H=r.k,r.H; tl=shape^k.tile(EDGE); zp=H-(.4 if mid is not None else 0); top=oct_(9.4,6.8); body=prism(tl,0,zp-1.5)+loft(tl,zp-1.5,top,zp-.35); cut=union(around(prism(C([np.array([[-1.15,4.2],[-1.15,3.1],[-.8,2.6],[0,2.35],[.8,2.6],[1.15,3.1],[1.15,4.2]])]),zp-1.25,99))); r.metal('몸체',body-cut,b=.18); lid=cross^S.grow(tl,-.12)
    r.metal('X자 뚜껑',(prism(lid,zp-2.2,zp)-cut)^(prism(tl,-1,zp-.9)+loft(tl,zp-.9,S.grow(tl,-.75),zp)),(0,0,3),col=hx,b=.12)
    import side as SD; r.body=body-cut; r.o=k.o; r.T,r.g=.3,.02; r.main=0; r.fam=k.fam; SD.skin(r)
    if mid is not None: r.add('유리 창' if lens else '가운데 단추',prism(mid,zp-.02,H-.12)+loft(mid,H-.12,S.grow(mid,-.22,True),H),hm,(0,0,6),b=.06,rough=.06 if lens else .42,metal=.2 if lens else .75)
@b('bridge-conveyor')
def bconv2(r): k=r.k; xpiece(r,oct_(16,14.6),k.cs(k.sym(k.fill(k.hexs('4a4b53')))),'4a4b53',disc(0,0,1.,20),'6e7080')
@b('bridge-conduit')
def bcond2(r): k=r.k; xpiece(r,oct_(16,14.6),k.cs(k.sym(k.fill(k.piece(16,9,k.hexs('6e7080'))))),'6e7080',disc(0,0,1.1,20),'4d5a66',True)      # 가운데 흰 줄은 유리에 비친 빛이라 부품으로 만들지 않고 매끈한 유리 창으로 둔다
@b('combustion-generator')
def comb2(r):
    """네 귀퉁이가 깎인 통, 구릿빛 십자 판, 노란 고리와 네 변의 노란 집게"""
    k,H=r.k,r.H; t,g=.3,.02; zt=H-.62; zd=zt-.7; pit=oct_(11.4,6.2); cr=k.cs(k.sym(k.fill(k.family(16,8)))); tile=k.tile(t+g); body=prism(tile,0,zd-1.)+loft(tile,zd-1.,oct_(12.4,8.8),zd); arm=prism(cr^tile,0,zt); r.metal('통',body-prism(pit,zd-.55,99)-arm,b=.16); r.metal('어두운 홈',prism(S.grow(pit,.1),zd-.9,zd-.5)-arm,(0,0,1.5),col='565666',b=.04,rough=.7,metal=.3); r.paint('구릿빛 십자 판',arm,'c8a58f',(0,0,4),b=.13,metal=.5); X,Y=rad(k); f=k.fam.copy()
    for q in k.comps(k.family(16,0)&(X<8)&(Y<8),12): r.paint('노란 고리',prism(k.cs(q),zt-.02,H),'f8c166',(0,0,7),b=.1)
    k.fam=np.where(k.family(16,0)&((X>8)|(Y>8)),9,0); k.fam=np.where(k.al,k.fam,-1); finish(r,body+arm); k.fam=f; r.metal('가운데 마개',prism(k.cs(k.sym(k.comp(16,16))),zt-.04,zt+.12),(0,0,6),b=.05)

@b('vault')
def vault2(r):
    """몸통 위에 얹힌 넓은 뚜껑. 네 변의 팀 색 집게가 몸통을, 걸쇠가 뚜껑을 문다"""
    k,H=r.k,r.H; zd=10.3-.45; base=block(k.tile(EDGE),zd,2.,oct_(40,36)); foot=pp((-6,28),(6,28),(28,6),(28,-6),(6,-28),(-6,-28),(-28,-6),(-28,6)); ring=pp((0,19),(19,0),(0,-19),(-19,0)); dia=pp((0,13),(13,0),(0,-13),(-13,0)); zt=H-.75; lid=loft(foot,zd,ring,zt); r.metal('몸통',base,b=.22); r.metal('뚜껑',lid,(0,0,6),b=.24); r.metal('꼭대기 판',plate(dia,zt-.05,H),(0,0,12),col='b0b9c0',b=.18)
    for i in range(4): u,v=DIAG[i]; r.metal('모서리 판',plate(turn(k.cs(k.comp(14,14)),i),zd-.02,zd+.55),(u*3,v*3,4),col='b0b9c0',b=.16); r.metal('이음 테',plate(turn(k.cs(k.comp(33,24)),i),zd-.02,zd+.35),(u*2.5,v*2.5,2),col='b0b9c0',b=.1)
    finish(r,base+lid)

# ---- 손으로 적은 조립법을 옆모습 설계에 맞춰 다시 쓴 것. 색 조각은 finish가 윗단에서 끝나게 붙인다
@b('silicon-smelter')
def smelter2(r):
    """낮은 몸통 위의 화로 탑. 네 변의 검은 덮개가 탑과 몸통을 잇는다"""
    k,H=r.k,r.H; deck,foot,rim,fun,hol=oct_(28,20.5),oct_(24,13.5),oct_(20,9.5),oct_(12,5.5),oct_(7,4.4); zd,zt=6.2,H-T-G; zc=zt-1.2; base=block(k.tile(EDGE),zd,1.,deck); tower=loft(foot,zd,S.grow(rim,-.12),zc); crown=prism(rim,zc+.1,zt); core=loft(hol,zt-3.2,fun,zt+.01)+prism(S.grow(hol,.2),zt-4.1,zt-3.2)
    r.metal('밑동',base-core-seat(foot,zd)); r.metal('탑',tower-core,(0,0,4.5)); r.metal('윗단',crown-core,(0,0,12),b=.2); r.hole('화구',hol,zt-4.2,zt-3.25); k.fam=np.where(k.al,0,-1)
    for x,y in((32,2),(2,32),(32,61),(61,32)): k.fam=np.where(k.piece(x,y,k.at(x,y)|k.hexs('4c4c4c','5a5a5a','404040')&(k.fam==0)),7,k.fam) if False else k.fam
    X,Y=rad(k); dark=k.L<np.percentile(k.L[k.al],22); dark=k.sym(dark&((X>9)|(Y>9))&((X<14)|(Y<14))); k.fam=np.where(dark&k.al,7,k.fam); finish(r,base+tower+prism(rim,zc-.2,zt))
@b('graphite-press')
def press2(r):
    """네 어깨 사이로 누르는 머리가 드나드는 틀"""
    k,H=r.k,r.H; deck,foot=oct_(28,23),oct_(24,20); zd,zp,zs,zr=6.2,2.4,5.2,H-1.45; pit=loft(oct_(8.2,5.4),zp,oct_(16,13.4),H+.02); base=block(k.tile(EDGE),zd,1.,deck); slot=prism(pp((-4,14),(4,14),(4,20),(-4,20)),zs,H+1)+loft(pp((-4,14),(4,14),(4,20),(-4,20)),zs,pp((-4,14),(4,14),(4,24.2),(-4,24.2)),zd+.01)+prism(pp((-4,14),(4,14),(4,26),(-4,26)),zd,H+1); slots=union(around(slot)); sh=loft(foot,zd,oct_(22.4,18.5),zr)+loft(oct_(22.4,18.5),zr,oct_(16.9,14.2),H)-pit
    r.metal('밑동',base-pit-slots-seat(foot,zd))
    for m in sorted((sh-slots).decompose(),key=lambda m:-m.volume())[:4]: x0,y0,_,x1,y1,_2=m.bounding_box(); r.metal('어깨',m,(np.sign(x0+x1)*4.5,np.sign(y0+y1)*4.5,5),b=.2)
    r.metal('누르는 머리',loft(oct_(8,5.2),zp-.4,disc(0,0,.8,16),9.4),(0,0,13),b=.18); X,Y=rad(k); dark=k.sym((k.L<np.percentile(k.L[k.al],25))&((X>27)|(Y>27))&((X<18)&(Y>X)|(Y<18)&(X>Y))); k.fam=np.where(k.al,np.where(dark,7,0),-1); finish(r,base-pit)
@b('plastanium-compressor')
def plast2(r):
    k,H=r.k,r.H; deck,foot,top=oct_(28,26),oct_(28,12),oct_(14,8); zd,zt=6.2,H-2.35; base=block(k.tile(EDGE),zd,1.,deck); pyr=loft(foot,zd,top,zt); r.metal('밑동',base-seat(foot,zd)); r.metal('비탈 몸통',pyr,(0,0,5)); zz=lambda q:zd+(28-q)/14*(zt-zd); plate_=k.cs(k.sym(k.fill(k.comp(20,18)))); r.metal('윗판',plate(plate_,zt+.03,zt+1.1),(0,0,11),b=.2); r.metal('꼭지',loft(oct_(8,3.9),zt+1.05,disc(0,0,1.,20),H),(0,0,15),b=.18)
    for i in range(4): x,y=SIDE[i]; r.metal('투입관',turn(port(8,22,28.6,zd-.4,zz(24.6)),i),(x*7,y*7,0),b=.16)
    finish(r,base+pyr)
@b('thorium-reactor')
def reactor2(r):
    k,H=r.k,r.H; deck,foot,neck,fun,win_=oct_(40,34),oct_(32,14.5),oct_(19,8),oct_(13,5.5),oct_(9,3.9); zd,zc=7.6,H-1.75; base=block(k.tile(EDGE),zd,1.7,deck); dome=loft(foot,zd,S.grow(neck,-.15),zc); core=loft(win_,H-2.4,fun,H+.01)+prism(S.grow(win_,.2),H-3.6,H-2.4); M_='6e7080'; r.metal('밑동',base-core-seat(foot,zd),col=M_); r.metal('원자로 덮개',dome-core,(0,0,6),col=M_); r.metal('목 테두리',prism(neck,zc+.12,H)-core,(0,0,13),col=M_,b=.22); r.hole('노심 창',win_,H-3.7,H-2.45,'2f2d39')
    for i in range(4): u,v=DIAG[i]; r.metal('모서리 판',plate(turn(k.cs(k.comp(24,14)),i),zd-.05,zd+.5),(u*3,v*3,5),col='989aa4',b=.16)
    X,Y=rad(k); mask_fam(k,(X<12)&(Y<12)); finish(r,base+dome)
@b('core-shard')
def shard2(r):
    k,H=r.k,r.H; deck,foot=oct_(40,36),oct_(19,9.6); zd,z1=9.6,H-2.9; base=block(k.tile(EDGE),zd,1.9,deck); star=k.cs(k.sym(k.comp(24,16))); pit=[disc(x*6,y*6,1.,20) for x in(-1,1) for y in(-1,1)]; r.metal('밑동',base-seat(foot,zd)-union([prism(S.grow(c,.15),zd-1.2,zd+1) for c in pit])); st=solid_of(star)-foot-union2(pit); r.metal('별 모양 판',plate(st,zd+.02,zd+.7),(0,0,4),col='b0b9c0',b=.18); [r.hole('구멍',c,zd-1.3,zd-.2,'6e7080',.14) for c in pit]; r.metal('가운데 받침',loft(foot,zd,oct_(17.6,9),z1),(0,0,8),b=.2); lid=oct_(16,8.6); r.team('팀 색 뚜껑',prism(lid,z1+.05,H-1.6)+loft(lid,H-1.6,oct_(9,4.6),H),(0,0,14),b=.22); finish(r,base)
    r.P=[p for p in r.P if not(p.name=='팀 색 판' and max(abs(np.array(p.m.bounding_box())[[0,1,3,4]]))<6)]
@b('phase-weaver')
def weaver2(r):
    k,H=r.k,r.H; deck,foot,rid,hol=oct_(28,26),oct_(28,12),oct_(20.6,8.6),oct_(16,6.9); zd,zt=6.8,H-T-G; base=block(k.tile(EDGE),zd,1.,deck); inn=loft(hol,zt-2.6,oct_(19.8,8.3),zt+.01)+prism(hol,-1,zt-2.6); tower=loft(foot,zd,rid,zt); r.metal('밑동',base-inn-seat(foot,zd)); r.metal('비탈 몸통',tower-inn,(0,0,5)); finish(r,base+tower-inn); win(r,zt-1.2)
@b('mender')
def mender2(r):
    k,H=r.k,r.H; tl=k.tile(EDGE); zr,zm=6.4,4.2; foot=oct_(8,6.3); out=block(tl,zr,1.,oct_(12.4,11.4)); moat=loft(oct_(8.6,7.4),zm,oct_(11.7,10.8),zr+.01); r.metal('밑동',out-moat,b=.16); r.metal('가운데 뿔',loft(foot,zm-.05,disc(0,0,1.02,20),H),(0,0,5),b=.16); finish(r,out-moat)
@b('laser-drill')
def ldrill2(r):
    k,H=r.k,r.H; rim,inn,hol=oct_(40,29.5),oct_(36,24),oct_(28,19); zt=H-T-G; body=block(k.tile(EDGE),zt,1.9,rim); pit=loft(hol,zt-3.,inn,zt+.01)+prism(hol,.35,zt-3.); r.metal('몸체',body-pit,b=.22); r.metal('드릴 구멍 바닥',prism(S.grow(hol,-.05),0,.36),(0,0,-2),col='4a4b53',b=.03,rough=.8,metal=.1); finish(r,body-pit)
@b('cryofluid-mixer')
def mixer2(r):
    k,H=r.k,r.H; deck,ring=oct_(28,25),oct_(18.5,8); zd,zt=7.,H-T-G; base=block(k.tile(EDGE),zd,1.,deck); pan=oct_(12.2,5.2); pk=union([prism(disc(x*5,y*5,2.72,28),zd,H+1) for x in(-1,1) for y in(-1,1)]); foot=oct_(28,20); tw=loft(foot,zd,S.grow(ring,-.1),zt-1.)-pk; wi=prism(pan,zd+.6,H+1); r.metal('밑동',base-seat(foot^S.grow(deck,-.3),zd)); r.metal('비탈 몸통',tw-wi,(0,0,5)); r.metal('유리 테',prism(ring,zt-.92,zt)-wi,(0,0,11),b=.18)
    for x in(-1,1):
        for y in(-1,1): c=disc(x*5,y*5,2.,28); d=np.array([x,y,1.7])/np.sqrt(2+1.7**2); p=np.array([x*5,y*5,8.5]); r.metal('모서리 통',plate(c,zd,8.4),(x*3.5,y*3.5,4),b=.22); r.metal('통 꼭지',tube(p-d*1.4+[0,0,.1],p+d*.75,1.,20)-prism(S.rect(-20,-20,20,20),0,8.),(x*5,y*5,8),col='b0b9c0',b=.12)
    finish(r,base+loft(foot,zd,S.grow(ring,-.1),zt-1.)+prism(ring,zt-1.05,zt)-wi); r.glass=True; win(r,zt-1.2)
@b('battery-top')
def batt2(r):
    """창이 뚫린 겉껍질. 안쪽 전지(battery)의 빛이 가운데 구멍으로 보인다"""
    k,H=r.k,r.H; ring,hol=oct_(8.2,3.4),disc(0,0,1.,24); zd=H-.62; body=block(k.tile(EDGE),zd,1.,oct_(12,8.6)); r.metal('통',body-prism(hol,1,99)-seat(ring,zd,.35),col='989aa4',b=.16); r.metal('구멍 테',prism(ring,zd-.02,H)-prism(hol,1,99),(0,0,4),col='b0b9c0',b=.14); finish(r,body); r.add('구멍 안벽',prism(S.grow(hol,.2),H-5,H-.7)-prism(hol,H-4.8,99),'4a4b53',b=.03,rough=.8,metal=.1)
@b('battery-large-top')
def battl2(r):
    """두 층으로 솟은 겉껍질과 오목한 뚜껑, 창 아홉 개"""
    k,H=r.k,r.H; deck,foot,rim,dish,mid=oct_(40,32),oct_(32,20),oct_(24.3,12),oct_(23.4,8.4),oct_(10,5); zd,zw,zm=11.8,H-2.1,H-3.; base=block(k.tile(EDGE),zd,2.,deck); tower=prism(foot,zd-.05,zw)+loft(foot,zw,rim,H); bowl=loft(mid,zm,dish,H+.01); wn=union([disc_(x,y,1.,1,99) for x,y in WIN9]); r.metal('밑동',base-seat(foot,zd),b=.22); r.metal('윗단',tower-bowl-wn-seat(foot,zd),(0,0,5),b=.22); r.add('창 안벽',prism(oct_(22,11),H-8,H-7.6)+union([disc_(x,y,1.2,H-8,H-4.4)-disc_(x,y,1.,1,99) for x,y in WIN9]),'4a4b53',b=.03,rough=.8,metal=.1); finish(r,base+tower-prism(dish,zw-1,99))

@b('beam-link')
def blink(r):
    """팔각 받침 위에 두 층으로 좁아지는 송신탑. 네 변의 초록 띠가 탑을 타고 올라가 꼭대기 고리에서 만난다"""
    k,H=r.k,r.H; zd=9.2; z1=13.4; base=block(outline(k),zd,1.9); t1=loft(oct_(30,13.5),zd,oct_(20,9),z1); t2=loft(oct_(16,7.4),z1,oct_(10.4,4.4),H-.6); r.metal('몸체',base-seat(oct_(30,13.5),zd),b=.22); r.metal('탑 아랫단',t1-seat(oct_(16,7.4),z1),(0,0,4),b=.2); r.metal('탑 윗단',t2,(0,0,8),b=.18); ring=oct_(9.4,1.6); r.metal('꼭대기 고리',prism(ring,H-.62,H)-prism(oct_(5.4,.8),H-.9,H+1),(0,0,12),col='6e7080',b=.12); r.metal('꼭대기 뿔',loft(oct_(5.2,.7),H-.62,oct_(1.6,.6),H-.05),(0,0,12),b=.06)
    for x,y in DIAG:
        r.metal('선반 판',plate(oct_(5,1.2).translate((x*3.8,y*3.8)),z1-.02,z1+.36)-t2,(x*2,y*2,6),col='6e7080',b=.1); r.metal('귀퉁이 꼭지',plate(disc(x*6.75,y*6.75,.95,14),zd-.02,zd+.55,.12),(x*3,y*3,3),b=.05)
    finish(r,base+t1+t2)
@b('small-heat-redirector')
def sheat2(r):
    """네 귀퉁이의 구멍 난 받침 사이로 솟은 두 층의 열 덩어리. 비탈마다 주황 이음매가 박혀 있다"""
    k,H=r.k,r.H; zd=8.2; z1=12.2; X,Y=rad(k); g=k.sym(k.hexs('6e7080'),False); base=block(k.tile(EDGE),zd,1.3); t1=loft(oct_(25,9),zd,oct_(17,8),z1); t2=loft(oct_(13,6.6),z1,oct_(8,1.4),H); body=base+t1+t2; r.metal('몸체',base-seat(oct_(25,9),zd),b=.22); r.metal('열 덩어리 아랫단',t1-seat(oct_(13,6.6),z1),(0,0,4),b=.18); r.metal('열 덩어리 윗단',t2,(0,0,8),b=.18)
    for q in k.comps(g&(X>7)&(Y>7),120): c=k.cs(q); x,y=S.centre(c); m=prism(c,zd-.05,zd+1.5)-t1; r.metal('구멍 난 받침',m,(np.sign(x)*3,np.sign(y)*3,3),col='6e7080',b=.16); body=body+m
    finish(r,body)
@b('cultivator')
def cult(r):
    """낮은 물통. 물과 싹, 유리 지붕(-top)은 다른 층이 그린다"""
    k,H=r.k,r.H; well=oct_(24,17.4); body=block(k.tile(EDGE),H,1.1,oct_(28.4,26.6))-loft(well,H-1.5,oct_(27.4,20.6),H+.01)-prism(well,-1,H-1.45); r.metal('몸체',body,b=.2); finish(r,body); win(r,H-1.7)
@b('advanced-launch-pad')
def alaunch(r):
    """팔각 테두리 안의 우묵한 발사대. 귀퉁이마다 구멍 난 고리쇠"""
    k,H=r.k,r.H; zr=H-T-G; zf=8.; ho=[k.cs(q) for q in k.comps(k.sym(~k.al&k.fill(k.al)),10)]; hol=union([prism(c,-1,99) for c in ho]) if ho else M(); O=outline(k); well=loft(oct_(48,19.6),zf,oct_(55,22.6),zr+.01)+prism(oct_(48,19.6),zf,zf+.3); body=block(O,zr,1.9)-well-hol; r.metal('몸체',body-prism(S.grow(oct_(48,19.6),-.04),-1,zf+.02),b=.22); fl=oct_(48.2,19.7); gr=S.grow(oct_(32,13),0)-oct_(25,10); r.metal('발사대 바닥',prism(fl,zf-1.1,zf)-prism(gr,zf-.5,99),(0,0,3),b=.08); r.metal('바닥 홈',prism(gr,zf-1.,zf-.48),(0,0,2),col='6e7080',b=.03); r.metal('가운데 판',plate(oct_(7,3),zf-.02,zf+.3),(0,0,5),col='6e7080',b=.08)
    for x,y in DIAG: r.metal('바닥 표시',plate(S.rect(-1.1,-.5,1.1,.5).rotate(45. if x*y>0 else -45.).translate((x*2.45,y*2.45)),zf-.02,zf+.22),(x,y,4),col='6e7080',b=.05)
    for c in ho: x,y=S.centre(c); r.metal('고리쇠',(prism(S.grow(c,1.45,True),zr-3.,zr-.35)^prism(S.grow(O,-.05),0,99))-prism(c,-1,99)-well,(np.sign(x)*3,np.sign(y)*3,3),col='6e7080',b=.16)
    finish(r,body)

# ---- 도는 드릴 날. 원본의 명암을 따라 목은 바깥으로 내려가고 머리는 바깥으로 갈수록 솟는다
def tooth(r,out,rs,b_=.14,col=None,up=(0,0,1)):
    """네 방향 날 하나씩: out은 위쪽 날의 윤곽(유닛), rs는 [(가운데에서의 거리, 높이), ...]"""
    P=[(-.1,-9.)]; P=[(y,z) for y,z in rs]; prof_=S.C([np.array([(P[0][0],-1.)]+P+[(P[-1][0],-1.)],float)]); prof_=prof_ if prof_.area()>0 else S.C([np.array(([(P[0][0],-1.)]+P+[(P[-1][0],-1.)])[::-1],float)]); L=60.
    m=M.extrude(prof_,2*L).transform(np.array([[0,0,1,-L],[1,0,0,0],[0,1,0,0]],float))^prism(out,0,99); return m
@b('blast-drill-rotator')
def brot(r):
    k,H=r.k,r.H; hub=oct_(16,8); r.metal('축 덮개',prism(hub,0,H-1.1)+loft(hub,H-1.1,oct_(11,5),H),b=.16); head=pp((-8,12),(-8,20),(-12,28),(-16,32),(-16,40),(-12,44),(12,44),(16,40),(16,32),(12,28),(8,20),(8,12)); m=tooth(r,head-S.grow(hub,.03),[(2.5,H-1.2),(4.,H-1.35),(7.,1.35),(8.,1.35),(11.05,H-.5)])
    for i in range(4): u,v=SIDE[i]; r.metal('깎는 날',turn(m,i),(u*3,v*3,0),b=.14); r.metal('마름모 판',turn(prism(pp((0,24),(8,30),(5,32),(-5,32),(-8,30)),.6,1.75),i),(u*3,v*3,2),col='6e7080',b=.06)
def twotooth(r,half,name):
    """가운데에서 떨어진 네 개의 날: 안쪽은 바깥으로 내려가는 비탈, 바깥은 V자 홈이 난 머리"""
    k,H=r.k,r.H; al=k.sym(k.al); q=[w for w in k.comps(al,20)]; c=max((k.cs(w) for w in q),key=lambda c:S.centre(c)[1]); x0,y0,x1,y1=c.bounds(); ym=y0+(y1-y0)*.5; m=tooth(r,c,[(y0-.1,H),(ym,H*.42),(ym+.01,H*.42),(ym+.02,H*.8),(y1+.1,H*.8)]); v_=M.hull_points(np.array([(0,ym+1.05,H*.8+.02),(-1.3,ym-.05,H*.8+.4),(1.3,ym-.05,H*.8+.4),(-1.3,ym-.05,H*.42),(1.3,ym-.05,H*.42),(0,ym+1.05,H*.8+.4)])); m=m-v_
    for i in range(4): u,v=SIDE[i]; r.metal(name,turn(m,i),(u*3,v*3,0),b=.12,**({} if half is None else dict(col=half)))
@b('mechanical-drill-rotator')
def mrot(r): twotooth(r,tint(r.k,r.k.al),'구리 날')
@b('pneumatic-drill-rotator')
def prot(r): twotooth(r,None,'강철 날')
@b('blast-door')
def bdoor(r):
    """네 귀퉁이를 감싼 초록 띠와 가운데 문짝. 문짝은 비탈진 팔각 테보다 조금 낮은 판"""
    k=r.k; X,Y=rad(k); g=int(np.bincount(k.fam[(k.fam>1)&k.al]).argmax()); k.fam=np.where((X+Y>45)&k.al,g,np.where(k.fam>1,0,k.fam)); auto.build(r); c=oct_(9.6,4.2); hi=tops(S.union([p.m for p in r.P]),c)[1]; cut=prism(c,hi-.45,99)
    for p in r.P: p.m=p.m-cut
    r.metal('문짝',prism(S.grow(c,-.06),hi-.8,hi-.3),(0,0,8),col='6e7080',b=.1)
def armpads(r,w,t,col,name='X자 뚜껑'):
    """X자 뚜껑이 지붕 비탈을 따라 꺾여 내려간다"""
    c=r.k.cs(w); m=auto.pad(r,w,c,t,r.g); r.metal(name,m,(0,0,3),col=col,b=.1); return m
def xpiece2(r,cross,hx,mid,hm,lens=False):
    k,H=r.k,r.H; tl=oct_(16,14.6)^k.tile(EDGE); zp=H-.62; body=block(tl,zp,1.6,oct_(10.5,8.2)); r.metal('몸체',body,b=.18); r.body=body; r.o=k.o; r.T,r.g=.3,.02; r.main=0; r.fam=k.fam; import side as SD; SD.skin(r); X,Y=rad(k); w=k.sym(cross,False)&(X<15)&(Y<15); armpads(r,w,.3,hx); port=k.sym(PORT(k),False)
    if port.any():
        for q in k.comps(port,6): c=k.cs(q); x,y=S.centre(c); r.metal('연결구 판',auto.pad(r,q,c,.1,.0),(np.sign(round(x))*2,np.sign(round(y))*2,2),col='6e7080' if hx!='6e7080' else '7d7f8c',b=.03)
    r.add('유리 창' if lens else '가운데 단추',prism(mid,zp+.2,H-.12)+loft(mid,H-.12,S.grow(mid,-.22,True),H),hm,(0,0,6),b=.06,rough=.06 if lens else .42,metal=.2 if lens else .75)
@b('bridge-conveyor')
def bconv3(r): k=r.k; xpiece2(r,k.fill(k.hexs('4a4b53')),'4a4b53',disc(0,0,1.,20),'6e7080')
@b('bridge-conduit')
def bcond3(r): k=r.k; xpiece2(r,k.fill(k.piece(16,9,k.hexs('6e7080'))),'6e7080',disc(0,0,1.1,20),'4d5a66',True)
