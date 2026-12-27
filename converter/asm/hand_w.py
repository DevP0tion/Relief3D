"""방벽의 옆면: 탄환과 유닛을 막는 벽이므로 속이 찬 덩어리로 만든다. 윗면은 앞 파일의 조립법 그대로 두고, 그 밑을 칸 끝까지 찬 몸통으로 바꾼 뒤 이음매만 얕게 파낸다"""
import random,recipes
from hand_1 import *
SIDES={'들어간 벽','벽','받침','귀퉁이 기둥','옆면 부속'}; CUT=.34
def face(c,j,x0,x1): return M.extrude(c,x1-x0).transform(np.array([[0,0,1,x0],[1,0,0,0],[0,1,0,0]],float)).rotate((0,0,90.*j))      # (가로, 높이) 도형을 변 j의 벽 속으로 뽑는다
def octo(y0,y1,z0,z1,c): return C([np.array([(y0+c,z0),(y1-c,z0),(y1,z0+c),(y1,z1-c),(y1-c,z1),(y0+c,z1),(y0,z1-c),(y0,z0+c)],float)])
def ringc(c,w): return c-S.grow(c,-w)
def hline(y0,y1,z,w): return S.rect(y0,z-w/2,y1,z+w/2)
def vline(y,z0,z1,w): return S.rect(y-w/2,z0,y+w/2,z1)
def bolts(ys,zs): return union2([disc(y,z,.3,6) for y in ys for z in zs])      # 칸 밖으로 0.1 나온 볼트 머리. 옆에 벽이 있으면 그 속에 묻힌다
def cells(e,n): s=2*e/n; return [(-e+s*i,-e+s*(i+1)) for i in range(n)]
# 무늬: (e 반폭, n 칸 수, z0, z1) -> (파낼 이음매, [(메울 도형, 재질, 겉에서 들어간 깊이)], 덩어리째 깎을 입체 만드는 함수)
def p_plate(e,n,z0,z1,c=.9):
    """볼트로 죈 통판. 벽 높이만 한 두꺼운 판을 칸마다 한 장"""
    g,b_=C(),C(); q=.95 if c>1.5 else 1.6; m=(z0+z1)/2
    for a,d in cells(e,n): g+=ringc(octo(a+.55,d-.55,z0+.1,z1-.05,c),.26); b_+=bolts((a+q,d-q),(z0+q-.4,m,z1-q+.4) if c<1.5 else (z0+q-.4,z1-q+.4))
    return g,[(b_,'steel',-.1)],None
def p_ward(e,n,z0,z1):
    """보호막 발생기를 감싼 벽: 칸을 가리지 않는 큰 팔각 판 하나와 그 속의 판"""
    o=octo(-e+.6,e-.6,z0+.2,z1-.2,2.2); return ringc(o,.3)+ringc(S.grow(o,-1.7),.3),[(bolts((-e+1.,e-1.),(z0+.7,z1-.7)),'steel',-.1)],None
def p_tier(e,n,z0,z1):
    """세 단으로 쌓은 두꺼운 판. 이음을 엇갈린다"""
    h=(z1-z0)/3; g=hline(-9,9,z0+h,.26)+hline(-9,9,z0+2*h,.26); s=2*e/n; b_=C()
    for t in range(3):
        if n>1: g+=union2([vline(-e+s*(i+(0 if t==1 else .5)),z0+h*t if t else -1,z0+h*(t+1) if t<2 else 99,.26) for i in range(1 if t==1 else 0,n)])
        b_+=bolts([-e+s*i+q for i in range(n) for q in(1.1,s-1.1)],(z0+h*(t+.5),))
    return g,[(b_,'steel',-.1)],None
def p_belt(e,n,z0,z1):
    """허리에 두꺼운 띠를 두른 통짜 벽"""
    q=(z1-z0)*.3; g=hline(-9,9,z0+q,.26)+hline(-9,9,z1-q,.26); return g,[(bolts([(a+d)/2+s for a,d in cells(e,n) for s in(-2,2)],((z0+z1)/2,)),'steel',-.1)],None
def p_layer(e,n,z0,z1):
    """절연판을 켜켜이 눌러 붙인 벽"""
    return union2([hline(-9,9,z0+(z1-z0)/6*i,.3) for i in range(1,6)]),[],None
def p_brick(e,n,z0,z1):
    """엇갈려 맞물린 큰 덩어리"""
    N=5; s=(z1-z0)/N; w=2*e/n; g=union2([hline(-9,9,z0+s*i,.26) for i in range(1,N)])
    for i in range(N): g+=union2([vline(-e+w*(t+(.5 if i%2==0 else 0)),z0+s*i if i else -1,z0+s*(i+1) if i<N-1 else 99,.26) for t in range(0 if i%2==0 else 1,n)])
    return g,[],None
def p_scrap(e,n,z0,z1):
    """크기가 제각각인 고철판을 맞대어 기운 벽"""
    q=random.Random(n); g=C(); b_=C()
    for a,d in cells(e,max(n*3//4,1)):
        m=[z0+(z1-z0)*t for t in(q.uniform(.24,.36),q.uniform(.6,.74))]; x=[a+(d-a)*q.uniform(.3,.7) for _ in range(3)]; g+=vline(a,-1,99,.24) if a>-e+.1 else C()
        for z in m: g+=hline(a-(1 if a<-e+.1 else 0),d+(1 if d>e-.1 else 0),z,.24)
        for y,l,h in zip(x,[-1]+m,m+[99]): g+=vline(y,l,h,.24)
        b_+=bolts((a+.9,d-.9),(m[0]-1.,m[1]+1.))
    return g,[(b_,'steel',-.1)],None
def p_bar(e,n,z0,z1,flat=False):
    """전기가 흐르는 굵은 도체를 벽과 같은 면에 묻었다"""
    if flat: g=union2([octo(a+.8,d-.8,z-.62,z+.62,.3) for a,d in cells(e,1) for z in(z0+(z1-z0)*.14,z0+(z1-z0)*.38,z0+(z1-z0)*.62,z0+(z1-z0)*.86)])
    else: g=union2([octo((a+d)/2+s-.62,(a+d)/2+s+.62,z0+.4,z1-.35,.3) for a,d in cells(e,n) for s in(-1.6,1.6)])
    return g,[(S.grow(g,-.12),'self',-.04)],None
def p_pyra(e,n,z0,z1):
    """탄환을 비껴 보내는 네모뿔 면"""
    def f(j,E_):
        L=[]; m=(z0+z1)/2
        for a,d in cells(E_,n):
            for y0,y1 in((z0,m),(m,z1)):
                hill=M.hull_points(np.array([(x,y,z) for x,q in((E_-.9,0.),(E_-.32,0.),(E_,2.1)) for y in(a+q,d-q) for z in(y0+q,y1-q)]))
                L.append(face(S.rect(a-(a<-E_+.1),y0,d+(d>E_-.1),y1),0,E_-.32,E_+1)-hill)
        return union(L).rotate((0,0,90.*j))
    return C(),[],f
def p_slab(e,n,z0,z1):
    """세로로 세워 맞붙인 두꺼운 석판 같은 장갑과 굵은 밑단"""
    zb=z0+(z1-z0)*.2; return hline(-9,9,zb,.3)+union2([vline(a+(d-a)*t,zb,z1+.3,.28) for a,d in cells(e+.4,n) for t in((.5,) if a<-e else (0,.5))]),[],None
def p_gate(e,n,z0,z1):
    """양쪽으로 열리는 큰 문: 벽과 같은 면의 굵은 문틀 속에 문짝 두 장이 얕게 들어앉고, 가로 보강대는 문틀과 같은 면에 남는다"""
    y=e-.75; leaf=S.rect(-y,z0+.5,-.14,z1-.5)+S.rect(.14,z0+.5,y,z1-.5); h=z1-z0; bar=union2([hline(-y+.3,-.44,z0+h*t,.8)+hline(.44,y-.3,z0+h*t,.8) for t in(.34,.67)])
    return (leaf-bar)+S.rect(-.14,z0+.5,.14,z1-.5),[(S.grow(leaf-bar,-.2),'self',.14)],None
W_={'copper':p_plate,'titanium':p_tier,'thorium':p_belt,'plastanium':p_layer,'phase':p_pyra,'surge':p_bar,'beryllium':lambda *a:p_plate(*a,c=2.),'tungsten':p_slab,'carbide':p_brick,'reinforced-surge':lambda *a:p_bar(*a,flat=True),'shielded':p_ward}
DECK,EDGE_,KNOB=18.9,.35,.55      # 모든 방벽의 윗면 높이(가장 높은 공장인 multi-press 18.33보다 가장자리까지 높다), 칸 가장자리가 그보다 낮은 정도, 윗면 장식이 솟는 한도
def bulwark(r,pat):
    k=r.k; n=k.W//32; up=[p for p in r.P if p.name not in SIDES]; T0=k.tile(0.)-auto.corner(k,0.,.14); e=k.W/8; O=k.tile(EDGE); U=union([p.m for p in up]); full=O.area(); hi=U.bounding_box()[5]
    ze=next(z for z in np.arange(hi,2.,-.05) if U.slice(z).area()>.955*full); zd=next(z for z in np.arange(hi-.02,ze,-.02) if U.slice(z).area()>.4*full)      # 지붕 비탈의 아래 끝과, 비탈이 끝나는 윗면
    main=max(up,key=lambda p:(p.m^prism(O,ze-.3,ze+.05)).volume()); knob=min(hi-zd,KNOB); top=DECK; ed=top-EDGE_
    # 지붕처럼 솟은 윗면을 높이 쪽으로만 눌러 평평하게 편다. 몸체가 칸보다 0.17씩 좁던 것도 칸 끝까지 넓힌다(원본 그림은 칸을 꽉 채운다)
    seg=lambda m,a,b_,c,d:(m^prism(k.tile(-1.),a,b_)).translate((0,0,-a)).scale((e/(e-EDGE),e/(e-EDGE),(d-c)/(b_-a))).translate((0,0,c))
    for p in up: p.m=seg(p.m,ze-.02,zd,ed-.02,top)+(seg(p.m,zd-.001,hi+.01,top-.001,top+knob) if hi-zd>.02 else M())
    r.H=top+knob; hole=k.cs(k.a[...,3]<128); shell=lambda d:prism(S.grow(T0,-d),-1,ed); z0,z1=.75,ed-.55
    body=shell(0)^prism(T0,0,99); g,fill,solid=pat(e-.4,n,z0,z1); inner=shell(CUT)
    if not g.is_empty(): body=body-(union([face(g,j,e-4.,e+1) for j in range(4)])-inner)
    if solid is not None: body=body-union([solid(j,e) for j in range(4)])
    main.m=main.m+body; r.P=up
    if pat is p_scrap:
        for p in up: p.rough,p.metal=.55,.5      # 고철은 넓은 면이 거울처럼 비치지 않게
    for c,mt,dp in fill: h=SD.MAT[mt] if mt!='self' else (np.clip(main.rgb*1.12,0,1),main.rough,main.metal); r.add('이음매 속',(union([face(c,j,e-4.,e+1) for j in range(4)])^shell(dp))-shell(max(dp,0)+.24),h[0],(0,0,-3),0 if mt!='self' else .05,h[1],h[2])
    if not hole.is_empty():      # 부서진 벽: 원본에서 빈 자리는 위에서 아래까지 뚫려 있다
        for p in r.P: p.m=p.m-prism(S.grow(hole.simplify(.08),.12),-1,99)
        r.P=[p for p in r.P if not p.m.is_empty()]
    r.lift=CUT+.02; r.side=None      # 먼 거리 모델의 그늘을 이음매 바깥에서 재어 벽면이 얼룩지지 않게 한다
def wrap(old,pat):
    def f(r): old(r); bulwark(r,pat)
    return f
for n_,p_ in W_.items():
    for q_ in(n_+'-wall',n_+'-wall-large'):
        if q_ in BOOK: BOOK[q_]=wrap(BOOK[q_],p_)
        elif q_ in PLAN: BOOK[q_]=wrap(auto.build,p_)
for q_ in('door','door-large','blast-door'): BOOK[q_]=wrap(BOOK[q_],p_gate)      # 벽 사이에 끼우는 문도 벽과 같은 높이. 열린 문은 그림이 따로라 낮은 채로 남는다
def like(n):
    """부서진 고철 벽의 윗면은 같은 크기의 온전한 벽과 같게 만든다"""
    def f(r): q=recipes.Rig(n); auto.build(q); r.P=q.P; r.H=q.H
    return f
WHOLE={'scrap-wall1':'scrap-wall5','scrap-wall2':'scrap-wall5','scrap-wall3':'scrap-wall5','scrap-wall-large1':'scrap-wall-large2','scrap-wall-large3':'scrap-wall-large2','scrap-wall-large4':'scrap-wall-large2','scrap-wall-huge2':'scrap-wall-huge1','scrap-wall-huge3':'scrap-wall-huge1'}
for q_ in ['scrap-wall%d'%i for i in range(1,6)]+['scrap-wall-large%d'%i for i in range(1,5)]+['scrap-wall-huge%d'%i for i in range(1,4)]+['scrap-wall-gigantic']:
    PLAN.setdefault(q_,dict(PLAN['copper-wall'])); BOOK[q_]=wrap(like(WHOLE[q_]) if q_ in WHOLE else BOOK.get(q_,auto.build),p_scrap)
for q_ in set(WHOLE.values()): PLAN.setdefault(q_,dict(PLAN['copper-wall']))
