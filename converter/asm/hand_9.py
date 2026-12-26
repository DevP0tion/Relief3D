"""조립법 9: 옆면 방식 A를 살린 채 다시 만든 것"""
from layered import *
import recipes as Q, auto, kit, plans
from plans import plan

plan('junction|B34p+|roll|roll')      # 표만 바꾼 것(조립법은 hand_0)

plan('power-void|A36p|jbox|rack')
@b('power-void')
def pvoid(r):
    """밝은 회색 비탈 지붕, 그 꼭대기에 얹힌 노랑·주황 마디 고리, 고리 속으로 두 단 내려가는 어두운 우물"""
    k,H=r.k,r.H; gl=k.mid('b0b9c0','6e7080'); O=outline(k); z1=H-.42; ze=z1-1.35; ro,ri=oct_(12,6.6),oct_(8,4.2); pit=S.grow(ri,.02)
    body=prism(O,0,ze)+loft(O,ze,S.grow(ro,.12),z1)-prism(pit,z1-1.9,99); r.metal('몸체',body,col=gl,b=.15)
    well=prism(S.grow(pit,-.01),z1-1.9,z1-.08)-loft(oct_(4.6,1.9),z1-1.5,oct_(7.2,3.6),z1-.75)-prism(oct_(7.2,3.6),z1-.76,99); r.metal('어두운 우물',well,(0,0,7),col='4a4b53',b=.07,rough=.6,metal=.5)
    ring=plate(ro-ri,z1-.3,H,.13); side_=[S.rect(-1.04,1.5,1.04,4),S.rect(1.5,-1.04,4,1.04),S.rect(-1.04,-4,1.04,-1.5),S.rect(-4,-1.04,-1.5,1.04)]; r.paint('주황 마디',ring^prism(union2(side_),-1,99),'ff9466',(0,0,4),b=.06); r.paint('노란 마디',ring-prism(union2([S.grow(c,.05,True) for c in side_]),-1,99),'fbd267',(0,0,4),b=.06)
    r.rim=S.grow(ro,.12); r.ac=k.rgb('fbd267'); mask_fam(k,k.al); finish(r,body)

plan('illuminator|A36p|lens|solen')
@b('illuminator')
def illum(r):
    """바깥 비탈과 안쪽 비탈이 만나는 테, 그 안의 얕은 그릇 바닥에 붙은 팔각 전등 유리. 비스듬한 흰 줄은 유리에 비친 빛이라 만들지 않는다"""
    k,H=r.k,r.H; gl=k.mid('b0b9c0','6e7080'); O=outline(k); z1=H; ze=z1-1.5; rim,inn,gls=oct_(12,6.8),oct_(11.2,6.3),oct_(8,4.4); bowl=loft(gls,z1-1.15,inn,z1+.01)+prism(gls,z1-1.6,z1-1.1)
    body=prism(O,0,ze)+loft(O,ze,rim,z1)-bowl; r.metal('몸체',body,col=gl,b=.14); g=S.grow(gls,-.05,True); r.add('전등 유리',prism(g,z1-1.8,z1-1.12)+loft(g,z1-1.12,S.grow(g,-.5,True),z1-.86),'c8ccd6',(0,0,6),.05,.05,.15)
    r.rim=rim; mask_fam(k,k.al); finish(r,body)

plan('thorium-wall|A36p|slab|slab')
@b('thorium-wall')
def thor(r):
    """네모 비탈 지붕의 평평한 꼭대기에 낮은 뿔대 단추 하나. 벽마다 파인 칸에 볼트로 죈 장갑판"""
    k,H=r.k,r.H; mid=tint(k,k.al); O=outline(k); z1=H-.72; ze=z1-1.35; top=oct_(12,10.4); body=prism(O,0,ze)+loft(O,ze,top,z1); r.metal('몸체',body-prism(oct_(8,5.4),z1-.12,99),col=mid,b=.15)
    r.metal('단추',prism(oct_(7.9,5.35),z1-.5,z1+.06)+loft(oct_(7.9,5.35),z1+.06,oct_(4.6,2.5),H),(0,0,5),col=mid,b=.05); r.rim=top; mask_fam(k,k.al); finish(r,body)

def pool(r,c,depth=1.2):
    """가운데 덮개에 유체가 비치는 둥근 우물을 판다(-liquid 층이 그려지는 자리). 원본에서는 유체 원이 덮개 한가운데에 겹쳐 그려진다"""
    p=max((p for p in r.P if not (p.m^prism(c,-1,99)).is_empty()),key=lambda p:(p.m^prism(c,-1,99)).bounding_box()[5]); zt=(p.m^prism(c,-1,99)).bounding_box()[5]; w=S.grow(c,.2)
    for q in r.P: q.m=q.m-prism(w,zt-depth-.3,99)
    r.P=[q for q in r.P if not q.m.is_empty()]; r.metal('유체 우물',prism(w,zt-depth-.3,zt-.02)-prism(c,zt-depth,99),(0,0,8),col='4a4b53',b=.05,rough=.55,metal=.5); return zt
@b('impulse-pump')
def impulse(r): auto.build(r); pool(r,disc(0,0,1.02,20))
@b('rotary-pump')
def rotary(r): auto.build(r); pool(r,disc(0,0,1.02,20))

@b('vault')
def vault3(r):
    """몸통 위에 얹힌 넓은 뚜껑. 네 변의 팀 색 집게가 몸통을 물고, 뚜껑의 네 모서리마다 굵은 걸쇠가 갑판에서 뚜껑 윗모서리까지 타고 오른다"""
    from layered import vault2
    k,H=r.k,r.H; vault2(r); zd,zt=10.3-.45,H-.75; r.P=[p for p in r.P if not (p.name=='팀 색 판' and p.m.bounding_box()[5]>zd+2.)]; ring=pp((0,19),(19,0),(0,-19),(-19,0)); z1=zd+(zt-zd)*.46
    q=[(s*1.,y/4,z) for s in(-1,1) for y,z in((28.6,zd-.3),(28.6,z1),(24.4,z1+.12),(15,zt+.3),(15,zd-.3))]+[(0,19/4,zt+.3)]; c=M.hull_points(np.array(q))-prism(S.grow(ring,.03),zt-.6,99); lid=r.P[[p.name for p in r.P].index('뚜껑')].m
    for i in range(4): u,v=SIDE[i]; r.team('팀 색 걸쇠',turn(c,i)-lid,(u*5,v*5,8),b=.12)

@b('oxidation-chamber')
def oxid(r):
    """넓은 팔각 지붕이 낮은 턱에서 가운데 고리까지 이어진다(원본의 밝고 어두운 여덟 면). 면마다 알약 모양 유리창, 모서리마다 턱을 딛고 오르는 초록 띠, 고리 안은 얕은 그릇"""
    k,H=r.k,r.H; O=outline(k); ze,zt=5.7,7.5; c0,rg,ri,fl=oct_(39,16.4),oct_(18,8.2),oct_(14,6.2),oct_(9,4); zc=lambda r_:zt+(39-r_)/21*(H-zt); pill=pp((-8,2.4),(-5,5.4),(5,5.4),(8,2.4),(8,-2.4),(5,-5.4),(-5,-5.4),(-8,-2.4))
    pills=union2([pill.translate((0,(28.6 if i%2==0 else 30.)/4)).rotate(45.*i) for i in range(8)]); wells=prism(pills,-1,99); bowl=loft(fl,H-1.9,ri,H+.01)
    base=prism(O,0,ze)+loft(O,ze,oct_(41.5,31),zt); roof=loft(c0,zt-.05,rg,H)-bowl; r.metal('몸체',base-seat(S.grow(c0,-.1),zt)-wells,b=.2); r.metal('팔각 지붕',roof-wells,(0,0,5),b=.2); r.pane=zc(34)+.35; r.win=zc(34)-.1; r.glass=True; body=base+roof-wells; gr=k.mid('92dd7e','3a5651'); r.ac=gr
    band=pp((21,48.4),(31,48.4),(25,42),(25,36),(14,25),(14,19.4),(12.6,17.4),(9.6,17.4),(8.2,19.4),(8.2,28.6),(16,36.4),(16,43))^k.tile(EDGE); edge=pp((-5,48.4),(5,48.4),(7,45),(7,39.6),(-7,39.6),(-7,45))^k.tile(EDGE); dot=disc(0,3.5,1.02,12)
    for i in range(4):
        u,v=SIDE[i]; r.paint('초록 띠',union([turn(clad(body,c,.46),i) for c in(band,band.mirror((1,0)))]),gr,(u*4,v*4,4),b=.1); r.paint('초록 턱 판',turn(clad(body,edge,.46),i),gr,(u*5,v*5,2),b=.1); r.paint('초록 단추',turn(clad(body,dot,.4),i),gr,(u*2,v*2,8),b=.08)
    mask_fam(k,k.al); finish(r,body)

@b('turbine-condenser')
def turbine(r):
    """우물 바닥의 네 점은 원본에서 바닥 무늬다. 그 위로 날개가 돌므로 바닥 가까이 눕힌다"""
    auto.build(r)
    for p in r.P:
        x0,y0,z0,x1,y1,z1=p.m.bounding_box()
        if max(-x0,-y0,x1,y1)<5.2 and 5.6<z1<6.2: p.m=p.m^prism(S.rect(-9,-9,9,9),-1,5.53)
