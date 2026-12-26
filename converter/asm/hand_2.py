"""손으로 고친 조립법 2. layered.py 뒤에 읽혀 같은 이름을 덮어쓴다"""
from layered import *
import recipes as Q, auto, kit, side as SD, plans
from plans import PLAN, plan
from side import bx, cyl, poly_y, poly_x
F=auto.F
none=lambda k:np.zeros_like(k.al)
hp=lambda P:M.hull_points(np.array(P,float))
sq=lambda a:S.rect(-a/4,-a/4,a/4,a/4)          # 변까지 a픽셀인 네모
open_=lambda c,d:S.grow(S.grow(c,-d),d)        # 2d보다 가는 자락과 뾰족한 끝을 없앤 윤곽
hx=lambda s:np.array([int(s[i:i+2],16) for i in(0,2,4)])/255.

# ---- 이 파일의 옆면: 윗단은 조립법이 zs 위에 스스로 만들고, 여기서는 그 밑의 받침, 들어간 벽, 기둥, 부속만 만든다
RATIO={'armor':2.4,'lens':1.2,'fan':1.3,'port':1.3,'gauge':1.2,'door':1.8,'fire':1.9,'safe':1.9,'brace':1.9,'strut':2.1,'elbow':2.6,'groove':1.7,'panel':1.8,'slot':2.,'rack':2.2,'tank':2.6}
def eave(O,ins,zs,un,z1):
    """윗단의 아랫부분: 들어간 벽에서 비스듬히 벌어져 윤곽 O가 된다"""
    return loft(S.grow(O,-ins),zs,O,zs+un)+prism(O,zs+un,z1)
def lower(r,O,zs,rows,ins=.62,hf=.9,post=.62,foot='p',main=None,wall=None,void=None,un=.3,gap=.3,mg=.3,N=None,ac=None,zt=(None,)*4,more=()):
    """rows: 오른쪽, 위, 왼쪽, 아래 벽마다 [(부속 이름, 폭의 비)]. post: 귀퉁이 기둥의 폭(0이면 없음). void: 몸속에서 비울 자리. zt: 벽마다의 꼭대기(없으면 zs)"""
    k=r.k; mainL=hx('6e7080') if main is None else (hx(main) if isinstance(main,str) else np.array(main)); wc=np.clip(mainL*.56,0,1) if wall is None else hx(wall); N=S.grow(O,-ins) if N is None else N; F_=S.grow(O,-.03); waist=prism(N,0,zs+.3)
    if foot=='f':
        x0,y0,x1,y1=F_.bounds(); q=max(ins*2.,.2*(x1-x0)*.5+.4); L=[S.rect(*b_) for b_ in((x0,y0,x0+q,y0+q),(x1-q,y0,x1,y0+q),(x0,y1-q,x0+q,y1),(x1-q,y1-q,x1,y1))]
        if x1-x0>13: m_=q*.5; L+=[S.rect(-m_,y0,m_,y0+q),S.rect(-m_,y1-q,m_,y1),S.rect(x0,-m_,x0+q,m_),S.rect(x1-q,-m_,x1,m_)]
        fm=(prism(F_,0,hf-.22)+loft(F_,hf-.22,S.grow(F_,-.22),hf))^prism(union2(L),-1,9); waist=waist-(prism(F_,-2,hf*.8)-prism(S.grow(N,-.45),-3,99))
    else: fm=prism(F_,0,hf-.22)+loft(F_,hf-.22,S.grow(F_,-.22),hf)
    if void is not None: waist=waist-void; fm=fm-void
    side=[]; core=prism(S.grow(N,-.45),-3,99)
    if foot!='n': side.append((fm-core,'foot',.1))
    if post:
        x0,y0,x1,y1=F_.bounds(); q=ins+post; L=union2([S.rect(*b_) for b_ in((x0,y0,x0+q,y0+q),(x1-q,y0,x1,y0+q),(x0,y1-q,x0+q,y1),(x1-q,y1-q,x1,y1))])^S.grow(F_,-.12); side.append((prism(L,hf-.05,zs+un+.01)-prism(S.grow(N,-.1),-1,99),'post',.09))
    dd=ins-.17; side+=list(more)
    for j in range(4):
        row=list(rows[j]) if rows and rows[j] else []; Nj=N.rotate(-90.*j); e=Nj.bounds()[2]; sl=Nj^S.rect(e-.09,-99,e-.03,99)
        if sl.is_empty() or not row: continue
        seg=max(sl.decompose(),key=lambda c:c.area()).bounds(); a,b_=seg[1]+post+mg,seg[3]-post-mg; z0=hf+.1; z1=(zs if zt[j] is None else zt[j])-.06; h=z1-z0; tw=(b_-a)-gap*(len(row)-1); s=sum(q[1] for q in row); y=a
        if h<1. or b_-a<1.: continue
        for it in row:
            nm=it[0]; w_=tw*it[1]/s; c_=max(int(w_/(h*RATIO.get(nm,99))),1); w1=(w_-.24*(c_-1))/c_
            for i in range(c_):
                for m,mt,bv in (SD.KIT[nm] if nm in SD.KIT else MY[nm])(w1,h,dd): side.append((m.translate((e,y+w1/2,z0)).rotate((0,0,90.*j))^prism(F_,0,z1+.34),mt,bv))
                y+=w1+.24
            y+=gap-.24
    r.metal('들어간 벽',waist,(0,0,-4),col=wc,b=.1,rough=.55,metal=.55); G_={}
    for m,mt,bv in side: G_.setdefault((mt,bv),[]).append(m)
    ac=SD.accent_col(r) if ac is None else ac; tm=r.name+'-team' in kit.reg
    for (mt,bv),L in G_.items():
        m=union(L)
        if mt=='accent' and tm: r.team('옆면 부속',m,(0,0,-3),b=bv); continue
        col,ro,me=(np.clip(mainL*.8,0,1),.45,.7) if mt=='foot' else (np.clip(mainL*.9,0,1),.45,.7) if mt=='post' else (ac,.45,.35) if mt=='accent' else (np.clip(mainL*.86,0,1),.42,.7) if mt=='self' else (hx(SD.MAT[mt][0]),*SD.MAT[mt][1:]); r.add('받침' if mt=='foot' else '귀퉁이 기둥' if mt=='post' else '옆면 부속',m,col,(0,0,-6 if mt=='foot' else -3),bv,ro,me)
    r.side=dict(zc=zs+un+.12,O=O,zs=zs,ins=ins,N=N,up=prism(S.grow(O,.01),zs,99),zd=zs+un+1.); return waist
def mount(row,j,x,y0,y1,z0,z1,d,gap=.25):
    """변 j의 벽면(가운데에서 x유닛)에 부속을 줄지어 단다. lower의 more에 넘긴다"""
    out=[]; tw=(y1-y0)-gap*(len(row)-1); s=sum(q[1] for q in row); y=y0; h=z1-z0
    for nm,q in row:
        w_=tw*q/s; c_=max(int(w_/(h*RATIO.get(nm,99))),1); w1=(w_-.24*(c_-1))/c_
        for i in range(c_):
            out+=[(m.translate((x,y+w1/2,z0)).rotate((0,0,90.*j)),mt,bv) for m,mt,bv in (SD.KIT[nm] if nm in SD.KIT else MY[nm])(w1,h,d)]; y+=w1+.24
        y+=gap-.24
    return out
def ready(r,body,main=0):
    """색 조각과 팀 색 판을 얹을 겉면을 알려 준다"""
    k=r.k; r.body=body; r.o=k.o; r.T,r.g=(.3,.02) if k.W<=32 else (.42,.03); r.main=main; r.fam=k.fam; r.__dict__.pop('top',None)
MY={}
def my(f): MY[f.__name__]=f; return f

# ---- 부속(벽면이 x=0, 바깥이 +x, 가로 y, 높이 z)
@my
def qduct(w,h,d):
    """도관의 입: 귀를 깎은 두꺼운 틀, 어두운 굴, 바닥의 굴림대, 매달린 고무 발, 비스듬한 차양"""
    t=min(.46,.12*w); a=w/2-t; z0,z1=.42,h-.72; c=.45; P=lambda g:[(-a-g,z0-g),(a+g,z0-g),(a+g,z1-c),(a+g-c,z1+g),(-a-g+c,z1+g),(-a-g,z1-c)]
    L=[(bx(0,d*.8,-w/2,w/2,0,h-.12)-poly_x(P(0),d*.08,9),'mid',.08),(poly_x(P(.05),0,d*.1),'black',0),(poly_y([(d*.5,h-.02),(d*.8,h-.2),(d*.99,z1+.24),(d*.99,z1+.06),(d*.5,z1+.16)],-w/2+t*.6,w/2-t*.6),'light',.05)]
    n=4; s=2*(a-.12)/n; L.append((union([bx(d*.34,d*.46,-a+.12+s*i+.05,-a+.12+s*(i+1)-.05,z1-.95-.12*(i%2),z1-.02) for i in range(n)]),'dark',.03))
    L+=[(cyl((x,-a+.02,z0+.17),(x,a-.02,z0+.17),.15,10),'steel',0) for x in(d*.22,d*.6)]; return L
@my
def qheater(w,h,d):
    """전열기: 틀 속에서 구불구불 이어진 달아오른 관과 관을 받치는 세로 받침대 둘"""
    t=.3; a=w/2-t-.26; n=max(int((h-.9)/.68),3); z=np.linspace(.62,h-.62,n); L=[(bx(0,d*.85,-w/2,w/2,0,h)-bx(d*.06,9,-w/2+t,w/2-t,t,h-t),'mid',.09),(bx(0,d*.08,-w/2+t-.04,w/2-t+.04,t-.04,h-t+.04),'black',0)]; R=.16; T=[cyl((d*.42,-a-.12,q),(d*.42,a+.12,q),R,6) for q in z]
    for i in range(n-1): y=a*(1 if i%2 else -1); T.append(cyl((d*.42,y,z[i]),(d*.42,y,z[i+1]),R,6))
    L.append((union(T),'glow',0)); L+=[(bx(d*.3,d*.8,y-.11,y+.11,t-.05,h-t+.05),'light',.03) for y in(-a*.42,a*.42)]; return L

@my
def qmouth(w,h,d):
    """물건이 드나드는 입: 두꺼운 틀, 어두운 굴, 굴림대에 걸린 짧은 벨트, 문설주 위의 표시등"""
    t=min(.44,.12*w); a=w/2-t; z0,z1=.2,h-.62; L=[(bx(0,d*.8,-w/2,w/2,0,h)-bx(d*.08,9,-a,a,z0,z1),'mid',.09),(bx(0,d*.1,-a-.04,a+.04,z0-.04,z1+.04),'black',0)]
    L+=[(bx(d*.1,d*.74,-a+.1,a-.1,z0+.12,z0+.36),'dark',.04),(cyl((d*.76,-a+.02,z0+.26),(d*.76,a-.02,z0+.26),.2,10),'steel',0),(poly_y([(d*.55,h-.05),(d*.8,h-.14),(d*.98,h-.42),(d*.98,h-.56),(d*.55,h-.5)],-a,a),'light',.05)]; return L
@my
def qflap(w,h,d):
    """넘침 문: 위쪽 경첩에 매달려 바깥으로 반쯤 들린 두꺼운 덮개와 버팀 팔 둘"""
    t=min(.44,.12*w); a=w/2-t; z0,z1=.3,h-.62; L=[(bx(0,d*.72,-w/2,w/2,0,h)-bx(d*.08,9,-a,a,z0,z1),'mid',.09),(bx(0,d*.1,-a-.04,a+.04,z0-.04,z1+.04),'black',0)]; p=np.array([d*.42,z1-.12]); q=np.array([d*.9,z0+(z1-z0)*.3]); n=np.array([q[1]-p[1],p[0]-q[0]]); n=n/np.linalg.norm(n)*.13
    L+=[(poly_y([tuple(p+n),tuple(q+n),tuple(q-n),tuple(p-n)],-a+.08,a-.08),'light',.05),(cyl((d*.42,-a+.02,z1-.1),(d*.42,a-.02,z1-.1),.17,10),'steel',0)]
    L+=[(cyl((d*.18,y,z0+.3),(q[0]-.08,y,q[1]+.12),.09,6),'steel',0) for y in(-a*.62,a*.62)]; L.append((poly_y([(d*.1,z0),(d*.8,z0),(d*.8,z0+.12),(d*.1,z0+.4)],-a,a),'dark',.03)); return L
@my
def qcrate(w,h,d):
    """화물 상자의 옆면: 두꺼운 틀, 골이 진 판, 비스듬한 보강대, 귀퉁이 쇠"""
    t=.42; L=[(bx(0,d*.8,-w/2,w/2,.0,h)-bx(d*.35,9,-w/2+t,w/2-t,t,h-t),'mid',.09)]; n=max(int((w-2*t)/.95),2); s=(w-2*t)/n; L.append((union([bx(d*.2,d*.5,-w/2+t+s*i+s*.24,-w/2+t+s*(i+1)-s*.24,t-.05,h-t+.05) for i in range(n)]),'self',.04)); u,v=w-2*t,h-2*t; l=math.hypot(u,v)/2; a=math.degrees(math.atan2(v,u))
    L.append((bx(d*.45,d*.72,-l+.1,l-.1,-.19,.19).rotate((a,0,0)).translate((0,0,h/2)),'light',.04)); L.append((union([bx(d*.55,d*.96,y*(w/2-.36)-.36,y*(w/2-.36)+.36,z-.3,z+.3) for y in(-1,1) for z in(.3,h-.3)]),'dark',.06)); return L

@b('duct-router')
def drouter(r):
    """어두운 상판의 네 귀퉁이에 받침 덩어리, 가운데에 비탈진 낮은 판. 받침 사이의 어두운 자리는 자원이 드나드는 길이라 바깥으로 살짝 기울고, 그 밑 벽마다 도관의 입이 있다"""
    k,H=r.k,r.H; tl=k.tile(EDGE); O=tl-auto.corner(k,EDGE,.3); e=k.H/8-EDGE; zs,zd,zc=5.6,7.25,8.2; foot,top=oct_(12,8.8),oct_(8,6.1)
    ramp=union(around(hp([(s*x,y,z) for s in(-1,1) for x,y,z in((1.4,e+.3,zd-.7),(1.75,e+.3,zd+.2),(.7,2.6,zd-.02),(.9,2.6,zd+.2))]))); slab=eave(O,.62,zs,.35,zd)-ramp
    r.metal('어두운 상판',slab-seat(foot,zd,.4),col='4a4b53',b=.1,rough=.6,metal=.5); hill=prism(foot,zd-.4,zd+.4)+loft(foot,zd+.4,top,H); r.metal('가운데 판',hill-slab,(0,0,5),col='6e7080',b=.13)
    for i in range(4): c=turn(pp((-16,11.8),(-11.8,16),(-8,16),(-5,13),(-5,11),(-11,5),(-13,5),(-16,8)),i)^S.grow(O,-.01); u,v=DIAG[i]; r.metal('귀퉁이 받침',(prism(c,zd-.4,zc-.32)+loft(c,zc-.32,S.grow(c,-.3),zc))-slab-prism(S.grow(foot,.02),0,99),(u*3,v*3,3),col='6e7080',b=.09)
    ready(r,slab+hill); lower(r,O,zs,[[('qduct',1)]]*4,un=.35)

@b('heat-source')
def hsource(r):
    """귀퉁이까지 찬 네모 윗단. 네 변의 가운데는 바깥으로, 가운데 접시는 안으로 기울고, 귀퉁이마다 대각선 등마루에서 양쪽으로 꺾인 주황 띠쇠가 얹힌다"""
    k,H=r.k,r.H; tl=k.tile(EDGE); O=tl-auto.corner(k,EDGE,.35); zs,zd=5.6,H-.5; e=k.H/8-EDGE; pan,rim=oct_(4.6,2.1),oct_(8.8,3.9); zp=zd-.95
    cut=union(around(hp([(x*s,y,z) for s in(-1,1) for x,y,z in((1.75,e+.3,zd-1.15-.3),(1.95,2.75,zd),(2.6,e+.3,zd+.4),(2.3,2.75,zd+.4))]))); up=eave(O,.62,zs,.35,zd)-cut-loft(pan,zp,rim,zd+.01)
    r.metal('몸체',up,col='6e7080',b=.14); r.metal('접시 바닥',prism(S.grow(pan,.04),zp-.3,zp+.02),(0,0,3),col='6e7080',b=.03); col=tint(k,k.sym(k.fam>1))
    for i in range(4):
        u=np.array([DIAG[i][0],DIAG[i][1],0])/math.sqrt(2); v=np.array([-u[1],u[0],0]); q=lambda a,s,z:u*a/4+v*s/4+np.array([0,0,z]); m=hp([q(a,s,z) for a in(10.3,15.3) for s,z in((0,H),(4.75,H-.3),(-4.75,H-.3),(4.75,zd-.12),(-4.75,zd-.12),(3.4,zd-.55),(-3.4,zd-.55))]); r.paint('주황 띠쇠',m-up,col,(DIAG[i][0]*3,DIAG[i][1]*3,4),b=.1)
    ready(r,up); lower(r,O,zs,[[('fins',1),('qheater',3.4),('fins',1)]]*4,un=.35,gap=.14,mg=.12)

@b('impact-drill-top')
def idtop(r):
    """네모뿔 지붕을 X자로 오려 낸 뼈대. 대각선 등마루를 따라 팔이 바깥으로 낮아지고, 판 밑의 다리와 발이 몸통 테두리를 딛는다. 가운데는 낮고 넓은 망치 머리, 그 둘레를 주황 걸쇠 넷이 문다"""
    k,H=r.k,r.H; A=k.cs(k.sym(k.al)); z0,z2=3.6,7.3; g_=(z2-z0)/43; roof=lambda d:prism(sq(80),-1,z0-g_*27+d)+loft(sq(80),z0-g_*27+d,sq(10),z2+d); pet=[k.cs(q) for q in k.comps(k.sym(k.fam>1),40)]; cap=oct_(11,4.4); zp=6.75; tri=pp((-11,26.6),(-13.2,26.6),(-27,12.8),(-26.6,11),(-13,11),(-11,13)); allp=union([prism(S.grow(c,.04),-1,99) for c in pet])
    top=(prism(A,0,99)^(roof(0)-roof(-1.35)))-union(around(prism(S.grow(tri,.03),zp-.9,99)))-allp-prism(cap,z2-1.,99); r.metal('X자 뼈대',top,col='83858f',b=.2); web=S.grow(A,-.42); dia=pp((0,81),(81,0),(0,-81),(-81,0)); far_=prism(sq(80),-1,99)-prism(sq(45)^dia,-2,100); leg=(prism(web,.3,99)^roof(-1.3))-((prism(sq(46),-1,1.35)+loft(sq(46),1.35,sq(26),3.))^prism(S.grow(dia,.25),-2,99))-allp; foot=(prism(S.grow(A,-.14),0,.7)^far_); r.metal('다리와 보',leg,(0,0,-2),col='60616b',b=.12); r.metal('발',foot-leg,(0,0,-4),col='6e7080',b=.14)
    for i in range(4): c=turn(tri,i); u,v=DIAG[i]; r.metal('표시등 받침',(prism(c,zp-1.6,zp-.3)+loft(c,zp-.3,S.grow(c,-.26),zp)),(u*2,v*2,3),col='6e7080',b=.1)
    col=tint(k,k.sym(k.fam>1))
    for c in pet: x,y=S.centre(c); u,v=np.sign(round(x)),np.sign(round(y)); m=(prism(c,3.,99)+loft(S.grow(c,-.45),2.2,c,3.))^roof(.55); r.paint('주황 걸쇠',m,col,(u*4,v*4,2),b=.14)
    r.metal('망치 머리',prism(cap,z2-1.1,H-.4)+loft(cap,H-.4,S.grow(cap,-.4),H),(0,0,7),col='6e7080',b=.14); r.metal('타격 축',loft(oct_(8,3.3),0,oct_(17,7),1.9)+prism(oct_(17,7),1.9,4.),(0,0,-4),col='4a4b53',b=.14)

@b('overflow-gate')
def ogate(r):
    """네 귀퉁이의 네모 기둥 사이로 물건이 드나들고, 그 위에 두꺼운 고리 테가 얹힌다. 고리 속은 한 단 낮은 어두운 판과 가운데의 낮은 단추"""
    sluice(r)
def sluice(r,mark=False,rows=None):
    k,H=r.k,r.H; tl=k.tile(EDGE); O=tl-auto.corner(k,EDGE,.3); zs,zd,zc,zp=5.8,6.95,7.75,7.9; ring,inn=oct_(12,8.6),oct_(8,5.2); caps=[]; ht=H-.05 if mark else H
    for i in range(4): c=turn(pp((-16,16),(-8,16),(-8,8),(-16,8)),i)^S.grow(O,.0); caps.append((i,(prism(c,zs+.02,zc-.3)+loft(S.grow(c,-.1),zs-.35,c,zs+.02)+loft(c,zc-.3,S.grow(c,-.3),zc))-prism(S.grow(ring,.02),0,99)))
    slab=eave(O,.62,zs,.3,zd); r.metal('어두운 상판',slab-seat(ring,zd,.5)-prism(union2([turn(pp((-17,17),(-8,17),(-8,8),(-17,8)),i) for i in range(4)]),0,99),col='4a4b53',b=.1,rough=.6,metal=.5)
    for i,m in caps: u,v=DIAG[i]; r.metal('귀퉁이 기둥 머리',m,(u*3,v*3,3),col='6e7080',b=.09)
    prof_=lambda g:prism(S.grow(ring,g),zd-.02,ht-.32)+loft(S.grow(ring,g),ht-.32,S.grow(ring,g-.3),ht+g); hole=lambda g:loft(S.grow(inn,-g),zp-.02,S.grow(inn,.2-g),H+.05)+prism(inn,0,zp); band=prof_(0)-hole(0)
    if mark:
        col=tint(k,k.sym(k.fam>1)); tr=[turn(pp((-3.4,13),(3.4,13),(3.1,11.6),(.75,7.5),(-.75,7.5),(-3.1,11.6)),i) for i in range(4)]; band=band-prism(union2([S.grow(c,.02) for c in tr]),ht-.36,99)
        for i,c in enumerate(tr): u,v=SIDE[i]; r.paint('주황 화살',(prof_(.05)-hole(.05))^prism(c,ht-.36,99),col,(u*2.5,v*2.5,7),b=.05)
    r.metal('고리 테',band,(0,0,5),col='8a8c97',b=.1); r.metal('어두운 판',prism(S.grow(inn,.05),zp-.6,zp),(0,0,7),col='4a4b53',b=.03,rough=.6,metal=.45); r.metal('가운데 단추',prism(disc(0,0,1.02,20),zp-.1,zp+.22)+loft(disc(0,0,1.02,20),zp+.22,disc(0,0,.82,20),zp+.42),(0,0,9),col='6e7080',b=.07)
    ready(r,slab+band); lower(r,O,zs,rows or [[('qflap',1)],[('qmouth',1)]]*2,un=.3,post=.62)
@b('underflow-gate')
def ugate(r):
    """포화 필터와 같은 몸. 고리 윗면의 네 변 가운데에 안쪽을 가리키는 주황 화살이 박혀 있다. 좌우가 늘 열린 입이고, 앞뒤는 좌우가 막혔을 때만 열리는 덮개 문이다"""
    sluice(r,True,[[('qmouth',1)],[('qflap',1)]]*2)

def cone(a0,z0,a1,z1,lo=-2.):
    """네모뿔 지붕의 윗면 아래를 채운 덩어리: 변까지 a0픽셀에서 높이 z0, a1픽셀에서 z1(안쪽일수록 높다)"""
    g=(z1-z0)/(a0-a1); A=a0+12; return prism(sq(A),lo,z0-g*12)+loft(sq(A),z0-g*12,sq(a1),z1)
def doorway(j,x0,y0,off,m=400):
    """문이 난 변 j(0 오른쪽, 2 왼쪽)에서 원본의 문 그림이 벽과 바닥을 덮는 자리(픽셀): (x0,y0)에서 시작해 |x|-|y|=off를 따라 벌어진다"""
    return turn(pp((x0,y0),(y0+off if y0+off>x0 else x0+.01,y0+.01),(m,m-off),(m,off-m),(y0+off if y0+off>x0 else x0+.01,-y0-.01),(x0,-y0)),j)
FLOOR=dict(col='4a4b53',rough=.72,metal=.3)
def sill(O,ins,open_,zf,t=1.05,un=.5):
    """문턱: 벽 위로 내밀어 칸 끝까지 이어진 두꺼운 바닥판"""
    return ((loft(S.grow(O,-ins),zf-t-un,O,zf-t)+prism(O,zf-t,zf-.3)+loft(O,zf-.3,S.grow(O,-.3),zf))^prism(open_,-1,99))

@b('payload-source')
def psource(r):
    """한 장의 네모뿔 지붕으로 깎인 테두리 벽이 낮은 바닥을 두른다. 벽 안쪽에 한 단 낮은 턱, 귀퉁이마다 고리(-top)를 받치는 마름모 받침. 문이 열린 모양은 좌우 벽을 걷고 비스듬한 문기둥 둘과 문턱을 놓는다"""
    k,H=r.k,r.H; e=k.W/8-EDGE; O=k.tile(EDGE)-auto.corner(k,EDGE,.5); zf,zs,un,ins=6.4,8.3,.7,.95; RIM='8f919b'
    FL=k.cs(k.sym(k.fill(k.piece(110,80,k.hexs('4a4b53'))))); pad=pp((43,54.5),(43,50.5),(50.5,43),(54.5,43),(66,54.5),(66,57),(57,66),(54.5,66)); pads=[turn(pad,i) for i in range(4)]; edge=pp((-34.5,74),(-28.5,68),(-19.5,68),(-13.5,62),(13.5,62),(19.5,68),(28.5,68),(34.5,74)); lug=union2([pp((s*24.5,74),(s*18.5,68),(s*10.5,68),(s*4.5,74)) for s in(-1,1)]); led=union2([turn(edge-lug,i) for i in range(4)])
    roof=cone(k.W/2-.68,11.,60,11.+19.32*.215)^cone(k.W/2-.68,12.02,60,12.9); eav=eave(O,ins,zs,un,99); opens=[doorway(j,21,14.5,6.5) for j in((0,2) if r.gate else ())]; op=union([prism(c,-3,99) for c in opens]) if opens else M()
    rc=open_(O-FL-led-union2(pads)-(union2(opens) if opens else C()),.16); rim=(eav^roof)^prism(rc,-1,99); r.metal('테두리 벽',rim,(0,0,3),col=RIM,b=.22)
    r.metal('안쪽 턱',prism(S.grow(led,.02)^O,zs,11.3)-prism(rc,0,99)-op,(0,0,2),col='989aa4',b=.16)
    cutm=union2(opens) if opens else C()
    for c in pads: x,y=S.centre(c); c=c-cutm if opens else c; r.metal('귀퉁이 받침',prism(c,zf-.5,H-.5)+loft(c,H-.5,S.grow(c,-.45),H),(np.sign(x)*3,np.sign(y)*3,5),col='989aa4',b=.14)
    floor=prism(S.grow(FL,.4),zf-.7,zf)-op; more=[]
    marks=[k.cs(q) for q in k.comps(k.sym(k.hexs('6e7080'))&(np.maximum(*rad(k))<50),20)]; posts=[]; arrows=[]
    for j,c in zip((0,2),opens):
        floor=floor+sill(O,ins,c,zf); g=kit.Kit('factory-out-5' if j==0 else 'factory-in-5',fold=1); arrows+=[q for q in (g.cs(w) for w in g.comps(g.hexs('6e7080'),20)) if abs(S.centre(q)[1])<3]
        for s in(-1,1): p=turn(pp((50,s*43.5),(63,s*30.5),(82,s*49.5),(82,s*75.5)),j)^O; zp=12.2; ya,yb=sorted((s*50.5/4,s*71.5/4)); nook=turn(prism(S.rect(e-1.,ya,e+1,yb),2.2,zp-1.6),j); r.metal('문기둥',prism(p,.2,zp-.6)+loft(p,zp-.6,S.grow(p,-.55),zp)-nook,(5 if j==0 else -5,s*(1 if j==0 else -1)*3,3),col='6e7080',b=.16); more+=mount([('vent',1)],j,e-1.,ya+.05,yb-.05,2.25,zp-1.65,.9)
    r.metal('바닥',floor,(0,0,-3),b=.08,**FLOOR)
    for c in marks:
        c=c-cutm if opens else c
        if c.area()>.8: x,y=S.centre(c); r.paint('바닥 표시',plate(c,zf-.05,zf+.3),'74768a',(x*.3,y*.3,3),b=.1,rough=.5,metal=.35)
    for c in arrows: x,y=S.centre(c); r.paint('화살표',plate(c^k.tile(EDGE+.1),zf-.05,zf+.3),'74768a',(x*.3,y*.3,3),b=.1,rough=.5,metal=.35)
    ready(r,rim+floor); F_=[('qcrate',2.2),('roll',1.2),('gate',3),('roll',1.2),('qcrate',2.2)]; S_=[('strut',1),('drum',3),('strut',1)] if r.gate else [('vent',1.2),('qcrate',2.1),('cable',1.6),('qcrate',2.1),('vent',1.2)]; zt=zf-1.6; void=prism(FL+S.grow(union2(pads),.05),zf-.65,99)+(op^prism(k.tile(-1),zf-.6,99) if r.gate else M()); lower(r,O,zs,[S_,F_,S_,F_],ins=ins,hf=1.25,post=.9,main='8f919b',void=void,un=un,zt=(zt,None,zt,None) if r.gate else (None,)*4,gap=.35,more=more)

@b('payload-source-top')
def pstop(r):
    """굽이치는 고리 모양 들보. 바깥으로 살짝 기운 두툼한 주황 덮개 밑에 강철 들보가 지나가고, 네 귀퉁이의 같은 다리 넷이 바닥에서 받친다"""
    k,H=r.k,16.; C_=k.cs(k.sym(k.al)); top=lambda d:cone(58.5,H-.9+d,40,H+d); r.paint('주황 덮개',prism(C_,0,99)^(top(0)-top(-1.35)),tint(k,k.sym(k.al)),(0,0,5),b=.2); st=(prism(S.grow(C_,-.5),12.9,99)^top(-1.3)); legs=[]
    for x,y in DIAG:
        u=np.array([x,y,0])/math.sqrt(2); v=np.array([-y,x,0])/math.sqrt(2); q=lambda d,s,z:u*d+v*s+np.array([0,0,z]); box=lambda L:hp([q(d,s*w,z) for d,w,z in L for s in(-1,1)])
        legs.append(box([(14.3,1.25,.4),(16.2,1.25,.4),(14.3,1.25,13.2),(16.2,1.25,13.2)])+box([(14.3,.95,13.2),(14.3,.95,9.6),(12.5,.95,13.2),(14.6,.95,9.)])+box([(14.5,1.2,10.6),(16.1,1.2,10.6),(14.5,1.9,13.2),(16.1,1.9,13.2),(14.5,1.2,10.2),(16.1,1.2,10.2)]))
        r.metal('발판',box([(13.9,1.7,0),(16.5,1.7,0),(13.9,1.7,.45),(16.5,1.7,.45),(14.2,1.4,.75),(16.2,1.4,.75)])-legs[-1],(x*2,y*2,-4),col='6e7080',b=.12)
    r.metal('강철 들보와 다리',union([st]+legs),(0,0,0),col='6e7080',b=.14)

@b('pneumatic-drill-rotator')
def pdrot(r):
    """길쭉한 팔각 날 넷(하나를 돌려 쓴다). 안쪽 날끝에서 바깥으로 내려가는 비탈과 바깥 테에서 안으로 내려가는 짧은 비탈이 곧은 골에서 만난다. 몸은 아래로 좁아져 땅을 파고드는 이빨 셋으로 이어진다"""
    k,H=r.k,r.H; hexa=pp((-12,21.5),(-12,18.5),(-5.5,12),(5.5,12),(12,18.5),(12,21.5),(5.5,28),(-5.5,28)); zv=H-1.05; scoop=pp((-5,11),(5,11),(9.9,15.9),(9.9,16.2),(2,24.1),(-2,24.1),(-9.9,16.2),(-9.9,15.9)); low=pp((-8.6,20.6),(-8.6,19.4),(-5.2,16.2),(5.2,16.2),(8.6,19.4),(8.6,20.6),(5.2,23.8),(-5.2,23.8))
    vee=poly_x([(2.6,H+(3.-2.6)*.525),(5.,zv),(6.2,zv+1.2*1.05),(6.2,H+2),(2.6,H+2)],-4,4); body=prism(hexa,2.05,H)+loft(low,.95,hexa,2.05); teeth=union([hp([((x+s*a)/4,y/4,z) for s in(-1,1) for a,y,z in((2.95,16.4,1.25),(2.95,23.6,1.25),(.7,18.8,0),(.7,21.2,0))]) for x in(-5.7,0,5.7)])
    m=(body+(teeth^prism(low,-1,1.)))-(prism(scoop,0,99)^vee)
    for i in range(4): u,v=SIDE[i]; r.metal('깎는 날',turn(m,i),(u*3,v*3,0),col='989aa4',b=.1)

@b('radar')
def radar(r):
    """받침 위에서 도는 안테나. 가는 목 위에 좌우 끝이 들린 타원 접시, 접시 양쪽의 오목한 노란 반사면, 가운데의 수신부"""
    k,H=r.k,r.H; ell=pp((-16.3,0),(-15.3,2.4),(-12.9,4.9),(-9.8,7),(-6.4,8.2),(-3.2,9.1),(0,9.7),(3.2,9.1),(6.4,8.2),(9.8,7),(12.9,4.9),(15.3,2.4),(16.3,0),(15.3,-2.4),(12.9,-4.9),(9.8,-7),(6.4,-8.2),(3.2,-9.1),(0,-9.7),(-3.2,-9.1),(-6.4,-8.2),(-9.8,-7),(-12.9,-4.9),(-15.3,-2.4))
    X=[(-4.3,3.15),(-3.6,3.3),(-1.4,2.55),(1.4,2.55),(3.6,3.3),(4.3,3.15)]; U=[(4.3,2.45),(3.,1.9),(1.5,1.35),(-1.5,1.35),(-3.,1.9),(-4.3,2.45)]; slab=lambda t,b_:poly_y([(x,z+t) for x,z in X]+[(x,z+b_) for x,z in U],-9,9); hull=loft(S.grow(ell,-1.15),1.2,ell,2.5)+prism(ell,2.5,99)
    yel=pp((-12.2,1.3),(-12.2,-1.3),(-9.4,-4.1),(-3.4,-4.1),(-6.1,-1.3),(-6.1,1.3),(-3.4,4.1),(-9.4,4.1)); yy=[yel,yel.rotate(180.)]; mid=pp((-1.2,6),(1.2,6),(6,1.2),(6,-1.2),(1.2,-6),(-1.2,-6),(-6,-1.2),(-6,1.2)); pk=union([prism(S.grow(c,.04),0,99) for c in yy])
    dish=(slab(0,0)^hull)-(pk-slab(-.38,-9)); r.metal('접시',dish,col='4a4b53',b=.14,rough=.5,metal=.55); col=tint(k,k.fam>1)
    for c in yy: x,_=S.centre(c); r.paint('노란 반사면',prism(c,0,99)^(slab(-.16,-9)-slab(-.5,-9)),col,(np.sign(x)*3,0,3),b=.07)
    r.metal('수신부',prism(mid,1.8,2.75)+loft(mid,2.75,S.grow(mid,-.5),H),(0,0,5),col='6e7080',b=.12); r.metal('회전 목',prism(disc(0,0,1.5,20),0,.35)+loft(disc(0,0,1.5,20),.35,disc(0,0,.95,20),.75)+prism(disc(0,0,.95,20),.7,1.6),(0,0,-3),col='6e7080',b=.08)
    r.metal('버팀 팔',union([hp([(s*x,y,z) for y in(-.45,.45) for x,z in((.8,.72),(.8,1.4),(3.1,1.75),(3.1,2.15),(1.2,.72))]) for s in(-1,1)])-dish,(0,0,-1),col='6e7080',b=.06)

def side_layers(mats,main,ac,r):
    """부속 목록 [(입체, 재질, 깎는 폭)]을 재질마다 한 부품으로 붙인다"""
    G_={}
    for m,mt,bv in mats: G_.setdefault((mt,bv),[]).append(m)
    for (mt,bv),L in G_.items(): col,ro,me=(ac,.45,.35) if mt=='accent' else (np.clip(main*.86,0,1),.42,.7) if mt=='self' else (hx(SD.MAT[mt][0]),*SD.MAT[mt][1:]); r.add('옆면 부속',union(L),col,(0,0,-3),bv,ro,me)
def open_side(r,j,gname,zp,row,off=6.3,x0=21,y0=15,floor='2e2f34',post='5e606b',arrow='62646f',nook='vent',t=1.05,un=.5):
    """저절로 조립한 몸통에서 변 j를 문으로 연다: 원본의 문 그림이 덮는 자리의 벽을 걷고, 문턱까지 이어진 바닥, 깎은 문기둥 둘, 화살표를 놓는다"""
    k=r.k; e=k.W/8-EDGE; sd=r.side; O,N,ins=sd['O'],sd['N'],sd['ins']; hf=min(max(.11*sd['zd'],.7),1.3); zf=r.low; D=doorway(j,x0,y0,off); g=kit.Kit(gname,fold=1); lum=g.L; lt=g.al&(lum>(lum[g.al].min()+lum[g.al].max())/2); posts=[];arr=[]
    for w in g.comps(lt,12): ys=np.where(w)[0]; (posts if ys.min()<=2 or ys.max()>=g.H-3 else arr).append(g.cs(w))
    out=prism(D-S.grow(N,-.02),hf+.03,99); P=[]
    for p in r.P:
        if p.name=='옆면 부속': p.m=p.m-out
        elif p.name in('들어간 벽','귀퉁이 기둥'): p.m=p.m-prism(D,zf-.6,99)
        elif p.name!='받침' and p.m.bounding_box()[5]>zf-.05: p.m=p.m-prism(D,zf-.6,99)
        L=[d for d in p.m.decompose() if d.volume()>.02] if not p.m.is_empty() else []
        if L: p.m=S.union(L); P.append(p)
    r.P=P; sx=1 if j==0 else -1; mats=[]; r.metal('문턱',(sill(O,ins,D,zf,t,un)-prism(S.grow(O,-ins-.3),-1,zf-.65)),(sx*5,0,0),col=floor,b=.04,rough=.72,metal=.3)
    for c in posts:
        c=(c+(c^S.rect(-e-1,-99,-e+.4,99)).translate((-.5,0))+(c^S.rect(e-.4,-99,e+1,99)).translate((.5,0)))^O; x,y=S.centre(c); ya,yb=sorted((y-(1.9 if k.W>=128 else 1.3),y+(1.9 if k.W>=128 else 1.3))); seg=(c^S.rect(*((e-.06,-99,e,99) if sx>0 else (-e,-99,-e+.06,99)))).bounds(); ya,yb=seg[1]+.75,seg[3]-.75; body=prism(c,hf-.02,zp-.6)+loft(c,zp-.6,S.grow(c,-.55),zp)
        if nook and yb-ya>1.6: d=.8; bx_=S.rect(e-d,ya,e+1,yb) if sx>0 else S.rect(-e-1,ya,-e+d,yb); body=body-prism(bx_,hf+.75,zp-1.5); a,b_=(ya,yb) if sx>0 else (-yb,-ya); mats+=mount([(nook,1)],j,e-d,a+.04,b_-.04,hf+.79,zp-1.54,d-.08)
        r.metal('문기둥',body,(sx*5,np.sign(y)*3,3),col=post,b=.16)
    yw=min(abs(seg[1]),abs(seg[3])) if posts else e*.6; nx=max(abs(v) for v in (N^S.rect(*((0,-2,99,2) if sx>0 else (-99,-2,0,2)))).bounds()[::2]); mats+=mount(row,j,nx,-yw+.35,yw-.35,hf+.1,zf-t-un-.05,ins-.17); mainL=np.array(F.unlab(np.median(k.o.base[(k.fam==r.main)&k.al],0))); side_layers([(m^prism(S.grow(O,-.03),0,99),a,b_) for m,a,b_ in mats],mainL,SD.accent_col(r),r)
    for c in arr: x,y=S.centre(c); r.paint('화살표',plate(c^k.tile(EDGE+.1),zf-.05,zf+.3),arrow,(x*.3,y*.3,3),b=.1,rough=.5,metal=.35)
def saddle(c,P,ang=0.,z0=4.):
    """테두리에 걸친 집게: 윤곽 c, 방향 ang(도)로 잰 [(거리 픽셀, 높이)]의 윗면"""
    Q_=[(P[0][0]/4-9,z0)]+[(P[0][0]/4-9,P[0][1])]+[(a/4,z) for a,z in P]+[(P[-1][0]/4+9,P[-1][1]),(P[-1][0]/4+9,z0)]; return prism(c,z0,99)^poly_y(Q_,-60,60).rotate((0,0,float(ang)))

@b('mech-assembler')
def masm(r):
    """몸통은 저절로 조립한 것을 쓰고, 문이 열린 모양은 왼쪽 벽을 문으로 바꾸고 오른쪽 테두리에 파란 집게 셋을 건다"""
    k=r.k; g=r.gate; r.gate=False; auto.build(r); r.gate=g
    if not g: return
    open_side(r,2,'factory-in-5-dark',9.3,[('strut',1),('drum',3),('strut',1)]); O=r.side['O']; e=k.W/8-EDGE; zt=10.9; col='7f97e4'; s2=math.sqrt(2)
    hook=pp((48.5,33),(57.5,24),(67,24),(67,25.5),(73.5,32),(82,32),(82,46),(70.5,46),(57.5,33))^O; ring=pp((48,-4.5),(52.5,-9),(68.5,-9),(75.5,-16),(82,-16),(82,-5),(77.5,-5),(72.5,0),(77.5,5),(82,5),(82,16),(75.5,16),(68.5,9),(52.5,9),(48,4.5))^O; body=S.union([p.m for p in r.P if p.name in('몸체','테두리')])
    for m,y in((saddle(hook,[(57.6,8.7),(69.6,zt),(74.6,zt),(89.,9.2)],45),4),(saddle(hook.mirror((0,1)),[(57.6,8.7),(69.6,zt),(74.6,zt),(89.,9.2)],-45),-4),(saddle(ring,[(48,8.9),(57,zt),(64,zt),(79.5,9.2)]),0)): r.paint('파란 집게',m-body,col,(5,y,4),b=.16)

@my
def qflange(w,h,d):
    """관 연결구: 바탕판, 볼트로 조인 팔각 플랜지, 속이 빈 짧은 관 끝과 강조색 죔쇠, 양옆의 버팀 살"""
    z=h*.5; R=min(w*.36,h*.47); oc=lambda q,x0,x1:poly_x([(q*math.cos(a),z+q*math.sin(a)) for a in np.arange(8)*math.pi/4+math.pi/8],x0,x1); r=R*.62
    L=[(bx(0,d*.2,-w/2,w/2,.02,h-.02),'mid',0),(oc(R,d*.1,d*.48),'light',.07),(cyl((d*.4,0,z),(d*.99,0,z),r,10)-cyl((d*.52,0,z),(d*2,0,z),r*.76,10),'light',0),(cyl((d*.4,0,z),(d*.55,0,z),r*.8,10),'black',0),(cyl((d*.6,0,z),(d*.84,0,z),r*1.16,10)-cyl((0,0,z),(d*2,0,z),r*.92,10),'accent',0)]
    q=R*.84*math.sqrt(.5); L.append((union([bx(d*.42,d*.64,y*q-.1,y*q+.1,z+v*q-.1,z+v*q+.1) for y in(-1,1) for v in(-1,1)]),'steel',0)); y=(w/2+R)/2
    L.append((union([bx(d*.1,d*.86,s*y-.22,s*y+.22,.02,h-.02) for s in(-1,1)]),'mid',0)); return L
@b('reinforced-liquid-junction')
def rljunc(r):
    """어두운 상판에 관이 들어오는 골 넷, 귀퉁이마다 초록 보강쇠, 대각선으로 뻗은 살 넷, 그 사이를 메우는 뼈 모양 판 넷. 가운데는 네 판에서 한 단만 올라온 허브와 낮은 단추"""
    k,H=r.k,r.H; tl=k.tile(EDGE); O=tl-auto.corner(k,EDGE,.35); e=k.H/8-EDGE; zs,zd,zx,za,zg=5.5,6.85,7.5,7.7,7.75; hub=oct_(8,6.4)
    trough=union(around(hp([(s*x,y,z) for s in(-1,1) for x,y,z in((.95,e+.3,zd-.75),(1.15,e+.3,zd+1.),(.2,2.95,zd-.05),(.35,2.95,zd+1.))]))); slab=eave(O,.62,zs,.35,zd)-trough; r.metal('어두운 상판',slab-seat(hub,zd,.35),col='4a4b53',b=.1,rough=.6,metal=.5)
    arm=pp((-5.4,15),(-4.2,15),(-1,11.8),(1,11.8),(4.2,15),(5.4,15),(8.2,12.2),(6.,10),(6.,8),(-6.,8),(-6.,10),(-8.2,12.2)); arms=[turn(arm,i) for i in range(4)]; au=union2(arms); body=slab
    for i in range(4):
        u,v=DIAG[i]; c=(union2([disc(u*2.24,v*2.24,.95,8),disc(u*1.4,v*1.4,.8,8)]).hull())-S.grow(au,.03); m=prism(c,zd-.05,zx); r.metal('대각선 살',m,(u*2,v*2,2),col='6e7080',b=.12); body=body+m
    for i,c in enumerate(arms): u,v=SIDE[i]; m=prism(c,zd-.75,za)-slab-prism(hub,0,99); r.metal('뼈 모양 판',m,(u*2.5,v*2.5,3),col='989aa4',b=.18); body=body+m
    top=disc(0,0,1.06,16); hm=prism(hub,zd-.02,za+.1)+loft(hub,za+.1,top,H-.38); r.metal('허브',hm,(0,0,5),col=k.mid('6e7080','4a4b53'),b=.12); r.metal('가운데 단추',prism(top,H-.42,H-.14)+loft(top,H-.14,disc(0,0,.9,16),H),(0,0,8),col='989aa4',b=0); col=tint(k,k.fam>1)
    for i in range(4): u,v=DIAG[i]; c=turn(pp((-16,16),(-4.55,16),(-7.95,12.6),(-10.45,12.6),(-12.6,10.45),(-12.6,7.95),(-16,4.55)),i)^O; r.paint('초록 보강쇠',(prism(c,zd-.4,zg-.35)+loft(c,zg-.35,c^S.grow(O,-.3),zg))-slab,col,(u*3,v*3,3),b=.1)
    ready(r,body+hm); lower(r,O,zs,[[('qflange',1)]]*4,un=.35)

@my
def qgrind(w,h,d):
    """고철 투입구: 비스듬한 깔때기 덮개 밑에서 맞물린 톱니 롤러 둘"""
    t=min(.36,.1*w); a=w/2-t; z0,z1=.22,h-.62; L=[(bx(0,d*.8,-w/2,w/2,0,h)-bx(d*.02,9,-a,a,z0,z1),'mid',.08),(bx(0,d*.05,-a-.04,a+.04,z0-.04,z1+.04),'black',0),(poly_y([(d*.45,h-.04),(d*.7,h-.04),(d*.99,z1+.02),(d*.99,z1-.16),(d*.45,z1+.12)],-a-.1,a+.1),'light',.04)]
    R=min((z1-z0)*.3,d*.62); zz=(z0+z1)/2; star=lambda c,p:[(d*.98-R+R*q*math.cos(u),c+R*q*math.sin(u)) for i in range(6) for u,q in((p+i*math.pi/3-.12,1.),(p+(i+.45)*math.pi/3,.6))]; n=4; g=(2*a-.12)/n; D=[]
    for c,o in((zz+R*.95,0),(zz-R*.95,1)): D+=[poly_y(star(c,math.pi/6*((i+o)%2)),-a+.06+g*i+.03,-a+.06+g*(i+1)-.03) for i in range(n)]+[cyl((d*.98-R,-a+.02,c),(d*.98-R,a-.02,c),R*.45,6)]
    L.append((union(D),'light',0)); return L
@my
def qmotor(w,h,d):
    """구동 모터: 벽에 반쯤 박힌 굵은 통, 냉각 살, 끝 덮개, 받침 발, 단자함"""
    R=min(h*.36,.95); x=d-R-.03; z=h*.52; q=lambda y0,y1,s:cyl((x,y0,z),(x,y1,z),R*s,16)^bx(0,9,-9,9,-9,99); y=w/2; n=max(int((w-1.1)/.36),3); s=(w-1.1)/n
    L=[(q(-y+.12,y-.12,.88),'mid',0),(union([q(-y+.5+s*(i+.5)-.09,-y+.5+s*(i+.5)+.09,1.) for i in range(n)]),'dark',0),(q(-y+.02,-y+.32,.96)+q(y-.32,y-.02,.96),'light',0)]
    L.append((bx(0,d*.8,-y+.45,-y+.85,0,z-R*.62)+bx(0,d*.8,y-.85,y-.45,0,z-R*.62)+bx(0,d*.72,-.42,.42,z+R*.72,h-.05),'mid',.05)); return L
@b('pulverizer')
def pulverz(r):
    """고리 날이 도는 얕은 우물이 파인 받침대. 윗면은 원본처럼 한 가지 어두운 회색이고, 네 귀퉁이에는 덮개(-top)의 다리가 꽂히는 턱이 있다"""
    k,H=r.k,r.H; tl=k.tile(EDGE); O=tl-auto.corner(k,EDGE,.3); zs,zf,zl,zc=3.8,4.85,5.15,6.4; well=disc(0,0,3.62,28); seat_=(O^union2([turn(S.rect(-4,1.7,-1.7,4),i) for i in range(4)]))-well; ends=union(around(poly_y([(1.5,zc-1.2),(2.1,zc+.11),(1.5,zc+.11)],-5,5)))
    body=(eave(O,.62,zs,.3,zl)+(prism(seat_,zl-.1,zc)-ends))-prism(well,zf,99); r.metal('몸체',body,col='4a4b53',b=.1,rough=.6,metal=.5); r.metal('축 받침',prism(disc(0,0,1.02,16),zf-.05,5.7)+loft(disc(0,0,1.02,16),5.7,disc(0,0,.8,16),6.03),(0,0,2),col='4a4b53',b=.05,rough=.6,metal=.5); k.fam=np.where(k.al,0,-1); ready(r,body); F_=[('qgrind',1)]; S_=[('qmotor',1.7),('vent',1)]; lower(r,O,zs,[S_,F_,S_,F_],hf=.8,main='62646f',un=.3)
@b('pulverizer-top')
def pulvtop(r):
    """네 귀퉁이의 모임지붕 덮개와 가운데 축. 덮개는 바깥으로 기울고, 짧고 굵은 다리는 도는 고리의 길 밖에 서서 몸통 귀퉁이의 턱에 꽂힌다. 게임이 윗면을 9.74에 맞추므로 밑면은 6.0에 온다"""
    k=r.k; H=3.74; lim=k.tile(EDGE-.05); roof=lambda d:cone(15.5,H-1.2+d,8.75,H+d); c0=pp((-17,17),(-5,17),(-5,12.5),(-12.5,5),(-17,5))^lim; s0=pp((-14.9,14.9),(-6,14.9),(-6,12.4),(-12.4,6),(-14.9,6))
    lb=pp((-14.9,14.9),(-9.6,14.9),(-9.6,13.7),(-13.7,9.6),(-14.9,9.6)); l1=pp((-14.9,14.9),(-6.2,14.9),(-6.2,14.3),(-14.3,6.2),(-14.9,6.2)); cov=prism(c0,1.82,99)^(roof(0)-roof(-.92)); leg=prism(lb,0,.42)+loft(lb,.4,l1,1.85)+(loft(l1,1.83,s0,2.85)^roof(-.88)); bolt=union([cyl((x,3.7,z),(x,3.83,z),.15,6) for x,z in((-3.25,1.),(-2.72,1.),(-3.25,1.5),(-2.4,1.5))]); bolt=bolt+bolt.mirror((1,1,0)); leg=leg-cov
    for i in range(4): u,v=DIAG[i]; r.metal('귀퉁이 덮개',turn(cov,i),(u*2,v*2,4),col=k.mid('6e7080','989aa4'),b=.14); r.metal('덮개 버팀쇠',turn(leg,i),(u*2,v*2,0),col='6e7080',b=.1); r.metal('볼트',turn(bolt,i),(u*2.5,v*2.5,0),col='989aa4',b=0)
    a=disc(0,0,.95,16); c=disc(0,0,1.02,16); r.metal('가운데 축',prism(a,0,.25)+loft(a,.25,disc(0,0,.72,16),.5)+prism(disc(0,0,.72,16),.5,1.7),(0,0,-1),col='565761',b=.05); r.metal('축 뚜껑',loft(disc(0,0,.8,16),1.5,c,1.75)+prism(c,1.75,2.2)+loft(c,2.2,disc(0,0,.82,16),2.42),(0,0,3),col='6e7080',b=.05)

@my
def qscope(w,h,d):
    """신호 처리반: 위에는 둥근 탐지 화면, 밑에는 줄지어 꽂힌 기판"""
    t=.26; R=min(w*.3,h*.2); zc=h-t-R-.22; y=w/2-t; L=[(bx(0,d*.8,-w/2,w/2,0,h)-bx(d*.25,9,-y,y,t,h-t),'mid',.08),(cyl((d*.2,0,zc),(d*.85,0,zc),R*1.18,16)-cyl((d*.45,0,zc),(d*2,0,zc),R*.95,16),'light',.04),(cyl((d*.3,0,zc),(d*.55,0,zc),R*.96,16),'black',0)]
    L.append((union([bx(d*.5,d*.64,-.05,.05,0,R*.86).rotate((-40,0,0)).translate((0,0,zc))]+[bx(d*.5,d*.62,y_-.1,y_+.1,z_-.1,z_+.1) for y_,z_ in((-R*.4,zc-R*.2),(R*.12,zc-R*.52))]),'accent',0)); z2=zc-R*1.18-.25; n=max(int((z2-t)/.62),2); s=(z2-t)/n
    for i in range(n): z=t+s*(i+.5); L+=[(bx(d*.2,d*.6,-y+.08,y-.08,z-s*.34,z+s*.34),'light',.04),(bx(d*.58,d*.68,-y+.25,-y+.25+w*.2,z-.08,z+.08),'accent',0),(bx(d*.58,d*.64,w*.0,y-.3,z-.1,z+.1),'black',0)]
    return L
@my
def qtrunk(w,h,d):
    """신호선 다발: 바닥의 접속함에서 처마로 올라가는 굵은 선 넷과 죔쇠"""
    y=np.linspace(-w*.36,w*.36,4); z0=h*.24; L=[(union([cyl((d*.42,q,z0-.1),(d*.42,q,h+.05),.24,8) for q in y[[0,3]]]),'dark',0),(union([cyl((d*.42,q,z0-.1),(d*.42,q,h+.05),.24,8) for q in y[[1,2]]]),'copper',0)]
    L+=[(bx(0,d*.92,-w/2,w/2,0,z0),'mid',.08),(bx(d*.9,d*1.,-w*.3,-w*.05,z0*.3,z0*.7),'accent',0),(bx(d*.9,d*.98,w*.08,w*.34,z0*.3,z0*.7),'black',0)]; L.append((union([bx(0,d*.86,-w/2+.04,w/2-.04,z-.17,z+.17) for z in(h*.46,h*.76)]),'light',.05)); return L
@b('radar-base')
def radarb(r):
    """귀퉁이를 깎은 네모 갓: 바깥 비탈, 평평한 턱, 가운데로 오르는 팔각 뿔대, 머리의 축이 꽂히는 낮은 원판. 네 변의 주황 판은 바깥 비탈에서 턱까지 꺾여 붙는다"""
    k,H=r.k,r.H; O=oct_(16,11.5)^k.tile(EDGE); e=k.H/8-EDGE; zs,zr,zt=6.9,7.9,8.85; ter,ring,top=oct_(13,9.5),oct_(10,4.6),oct_(5.4,2.6); rim=eave(O,.62,zs,.35,zr)+loft(O,zr,ter,zt); hub=prism(ring,zt-.02,zt+.3)+loft(ring,zt+.3,top,H-.65); body=rim+hub
    r.metal('갓',rim-seat(ring,zt,.35),col='6e7080',b=.12); r.metal('팔각 뿔대',hub,(0,0,4),col=k.mid('989aa4','4a4b53'),b=.12); r.metal('가운데 원판',prism(top,H-.7,H-.2)+loft(top,H-.2,S.grow(top,-.2),H),(0,0,8),col='6e7080',b=.07); col=tint(k,k.sym(k.fam>1))
    pl=prism(pp((-5,16),(5,16),(5,11.4),(3.6,10),(-3.6,10),(-5,11.4))^O,0,99)^hp([(x,y,z) for x in(-2,2) for y,z in((0,0),(e+.02,0),(e+.02,zr+.34),(13/4+.05,zt+.4),(0,zt+.4))])
    for i in range(4): u,v=SIDE[i]; r.paint('주황 판',turn(pl,i)-body-prism(k.tile(-1),-1,zr+.03),col,(u*3,v*3,3),b=.09)
    ready(r,body); lower(r,O,zs,[[('qtrunk',1)],[('qscope',1)]]*2,un=.35,main='6e7080',ac=col)

@my
def qcards(w,h,d):
    """기억 소자: 틀 속에 세로로 나란히 꽂힌 카드, 위의 누름 막대, 카드마다 작은 표시등"""
    t=.3; a=w/2-t; n=6; s=2*a/n; L=[(bx(0,d*.85,-w/2,w/2,0,h)-bx(d*.12,9,-a,a,t,h-t),'mid',.08),(union([bx(d*.1,d*.62,-a+s*(i+.5)-.21,-a+s*(i+.5)+.21,t+.18,h-t-.3) for i in range(n)]),'light',0),(bx(d*.1,d*.74,-a-.02,a+.02,h*.68,h*.68+.26),'dark',0),(bx(d*.1,d*.7,-a-.02,a+.02,t-.02,t+.26),'dark',0)]
    L.append((union([bx(d*.6,d*.72,-a+s*(i+.5)-.11,-a+s*(i+.5)+.11,h*.68+.42,h*.68+.64) for i in range(n)]),'accent',0)); return L
def chip2(r,knot,bars,rows,ac=None):
    """어두운 상자의 네 귀퉁이 기둥 머리 사이에 밝은 고리가 얹히고, 고리 속 한 단 낮은 화면에 막대 모양 표시가 도드라진다. knot: 고리의 네 변 가운데에 색 마디를 끼울지"""
    k,H=r.k,r.H; tl=k.tile(EDGE); O=tl-auto.corner(k,EDGE,.3); zs,zd,zc,zp=4.75,5.7,6.3,6.62; out,inn=oct_(12,8.5),oct_(8,5.7); caps=[]; ht=H-.05 if knot else H; col=tint(k,k.sym(k.fam>1)) if knot else k.rgb('ffd27e')
    for i in range(4): c=turn(pp((-16,16),(-8,16),(-8,8),(-16,8)),i)^O; caps.append((i,(prism(c,zs+.02,zc-.25)+loft(S.grow(c,-.1),zs-.3,c,zs+.02)+loft(c,zc-.25,S.grow(c,-.25),zc))-prism(S.grow(out,.02),0,99)))
    slab=eave(O,.62,zs,.3,zd); r.metal('어두운 상판',slab-seat(out,zd,.5)-prism(union2([turn(pp((-17,17),(-8,17),(-8,8),(-17,8)),i) for i in range(4)]),0,99),col='4a4b53',b=.1,rough=.6,metal=.5)
    for i,m in caps: u,v=DIAG[i]; r.metal('귀퉁이 기둥 머리',m,(u*3,v*3,3),col='6e7080',b=.08)
    prof_=lambda g:prism(S.grow(out,g),zd-.02,ht-.42)+loft(S.grow(out,g),ht-.42,S.grow(out,g-.4),ht+g); hole=lambda g:loft(S.grow(inn,-g),zp-.02,S.grow(inn,.2-g),H+.1)+prism(inn,0,zp); band=prof_(0)-hole(0)
    if knot:
        kc=[turn(S.rect(-1.,1.,1.,4.),i) for i in range(4)]; band=band-prism(union2([S.grow(c,.02) for c in kc]),ht-.46,99)
        for i,c in enumerate(kc): u,v=SIDE[i]; r.paint('주황 마디',((prof_(.05)-hole(.05))^prism(c,ht-.46,99)),col,(u*2.5,v*2.5,7),b=.06)
    r.metal('밝은 고리',band,(0,0,5),col=k.mid('b0b9c0','989aa4'),b=.08); r.metal('화면',prism(S.grow(inn,.05),zp-.6,zp),(0,0,6),col='4a4b53',b=.03,rough=.6,metal=.45)
    for c in bars: x,y=S.centre(c); r.paint('화면의 막대',prism(c,zp-.1,zp+.24)+loft(c,zp+.24,S.grow(c,-.16),zp+.42),k.rgb('ffd27e'),(x*.3,y*.3,9),b=.05)
    ready(r,slab+band); lower(r,O,zs,rows,hf=.8,un=.3,ac=col)
@b('world-cell')
def wcell(r):
    """밝은 고리에 주황 마디 넷이 끼워진 기억 장치. 화면 속에 세로로 선 기억 소자 둘"""
    chip2(r,True,[pp((-6*s,5),(-5*s,6),(-2*s,6),(-2*s,-6),(-5*s,-6),(-6*s,-5)) for s in(-1,1)],[[('stack',1)],[('qcards',1)]]*2)
@my
def qcom(w,h,d):
    """통신반: 왼쪽은 글줄이 뜬 작은 화면과 단추 셋, 오른쪽은 스피커 살"""
    t=.28; a=w/2-t; m=w*.06; L=[(bx(0,d*.82,-w/2,w/2,0,h)-bx(d*.45,9,-a,m-.14,h*.42,h-t)-bx(d*.12,9,m+.14,a,t,h-t),'mid',.08),(bx(d*.4,d*.5,-a+.05,m-.19,h*.42+.05,h-t-.05),'black',0)]; y0,y1=-a+.3,m-.44; z0=h*.42; n=max(int((h-2*t)/.46),4); s=(h-2*t)/n
    L.append((union([bx(d*.48,d*.6,y0,y0+(y1-y0)*q,z0+(h-t-z0)*f-.1,z0+(h-t-z0)*f+.1) for q,f in((1.,.74),(.8,.5),(.55,.26))]+[bx(d*.7,d*.95,y0+.1,y0+.44,h*.17,h*.17+.34)]),'accent',0)); L.append((union([bx(d*.7,d*.95,y0+.1+.62*i,y0+.44+.62*i,h*.17,h*.17+.34) for i in(1,2) if y0+.44+.62*i<y1+.3]),'light',0))
    L.append((union([hp([(x,y,t+s*i+z) for y in(m+.12,a+.02) for x,z in((d*.15,s*.9),(d*.15,s*.62),(d*.72,s*.12),(d*.72,s*.4))]) for i in range(n)]),'light',0)); return L
@b('world-message')
def wmsg(r):
    """밝은 고리를 두른 메모 상자. 한 단 낮은 화면에 글줄 둘이 도드라진다"""
    chip2(r,False,[pp((-6,2*s),(6,2*s),(6,5*s),(5,6*s),(-5,6*s),(-6,5*s)) for s in(-1,1)],[[('cable',1)],[('qcom',1)]]*2)

@b('underflow-duct')
def uduct2(r):
    """귀퉁이를 깎은 팔각 틀이 네 변에서 비탈져 올라가고, 그 어깨 속에 귀가 달린 가운데 판이 앉는다. 변마다 반달 모양 자리(방향 층이 좌우 출구를 칠하는 곳)가 틀을 끊고, 그 밑 벽에 도관의 입이 있다. 좌우는 막힐 수 있는 덮개 문, 앞뒤는 열린 입"""
    k,H=r.k,r.H; O=oct_(16,10)^k.tile(EDGE); e=k.H/8-EDGE; zs,zr,zt,zn=5.9,7.3,8.8,6.7; sh=oct_(10.9,9.); moon=union2([turn(disc(0,4.02,1.03,20),i) for i in range(4)]); ear=C([p for p in k.cs(k.sym(k.piece(16,16,k.hexs('6e7080')))).to_polygons()])
    fr=(eave(O,.62,zs,.35,zr)+loft(O,zr,sh,zt))-prism(moon,zn,99); r.metal('팔각 틀',fr,col='7d7f8a',b=.12); r.metal('반달 자리',prism(S.grow(moon,-.03)^S.grow(O,-.04),zn-.02,zn+.1),(0,0,1),col='6e7080',b=.03)
    r.metal('가운데 판',prism(ear,zt-.4,H-.16)+loft(ear,H-.16,S.grow(ear,-.16),H),(0,0,6),col='6e7080',b=.06); ready(r,fr); lower(r,O,zs,[[('qflap',1)],[('qduct',1)]]*2,un=.35,post=.3,mg=.12)

@my
def qplate(w,h,d):
    """장갑판: 가장자리를 비스듬히 깎은 두꺼운 판 한 장, 가운데의 가로 홈, 볼트 넷"""
    a=w/2-.1; z0,z1=.1,h-.1; c=.5; oc=lambda x,g,c:[(x,y,z) for y,z in((-a+g,z0+c),(-a+c,z0+g),(a-c,z0+g),(a-g,z0+c),(a-g,z1-c),(a-c,z1-g),(-a+c,z1-g),(-a+g,z1-c))]
    pl=hp(oc(d*.05,0,c)+oc(d*.42,0,c)+oc(d*.95,.36,c+.24)); y0=a-.02; groove_=hp([(x,y,h/2+s*g) for y in(-9,9) for s in(-1,1) for x,g in((d*.6,.08),(d*1.2,.34))]); L=[(pl-groove_,'self',.05)]
    L.append((union([cyl((d*.85,y,z),(d*1.05,y,z),.16,5) for y in(-a+.85,a-.85) for z in(z0+.85,z1-.85)]),'steel',0)); return L
@b('titanium-wall')
def twall(r):
    """낮은 모임지붕 위에 평평한 띠와 얕은 고리 홈, 그 안에 도드라진 밝은 원판. 벽마다 몸체와 같은 푸른 장갑판 한 장과 곧은 보강대 둘"""
    k,H=r.k,r.H; O=k.tile(EDGE)-auto.corner(k,EDGE,.4); zs,zr,zt=6.55,7.3,8.35; rd=pp((8,3.2),(6.9,5.6),(5.6,6.9),(3.2,8),(-3.2,8),(-5.6,6.9),(-6.9,5.6),(-8,3.2),(-8,-3.2),(-6.9,-5.6),(-5.6,-6.9),(-3.2,-8),(3.2,-8),(5.6,-6.9),(6.9,-5.6),(8,-3.2))
    body=eave(O,.46,zs,.3,zr)+loft(O,zr,oct_(12,10.6),zt)-prism(S.grow(rd,.18),zt-.2,99); r.metal('푸른 지붕',body,col=k.rgb('6874c4'),b=.12,metal=.55); r.metal('밝은 원판',prism(rd,zt-.3,H),(0,0,5),col=k.rgb('8aa3f4'),b=.13,metal=.5)
    k.fam=np.where(k.al,0,-1); ready(r,body); lower(r,O,zs,[[('qplate',1)]]*4,ins=.46,un=.3,post=.55,mg=.1,main=k.rgb('6874c4'))

@my
def qgeo(w,h,d):
    """지열 열교환기: 땅에서 올라온 굵은 구리관 셋이 윗통으로 모이고, 윗통의 가는 창으로 열기가 비친다"""
    n=3; r_=min(d*.44,w*.13); z1=h*.64;  y=np.linspace(-w*.3,w*.3,n); L=[(bx(0,d*.18,-w/2,w/2,.02,h-.02),'dark',.06),(union([cyl((d*.5,q,0),(d*.5,q,z1+.1),r_,10) for q in y]),'copper',0),(union([cyl((d*.5,q,a),(d*.5,q,a+.34),r_*1.28,10) for q in y for a in(.02,z1-.62)]),'mid',0)]
    b_=bx(0,d*.96,-w/2+.05,w/2-.05,z1,h-.08)-bx(d*.6,9,-w/2+.45,w/2-.45,z1+(h-z1)*.36,z1+(h-z1)*.68); L+=[(b_,'mid',.1),(bx(d*.5,d*.66,-w/2+.42,w/2-.42,z1+(h-z1)*.34,z1+(h-z1)*.7),'glow',0)]; return L
@my
def qterm(w,h,d):
    """전력 단자: 단자함 위에 애자 셋이 서고 구리 모선이 그 위를 잇는다"""
    z0,z1=h*.3,h*.78; r_=min(d*.46,w*.12); y=np.linspace(-w*.3,w*.3,3); m=3; g=(z1-z0)/m; L=[(bx(0,d*.18,-w/2,w/2,.02,h-.02),'dark',.06),(bx(0,d*.96,-w/2+.05,w/2-.05,0,z0),'mid',.1),(bx(d*.9,d*1.02,-w*.3,-w*.04,z0*.3,z0*.7),'accent',0),(bx(d*.9,d*1.,w*.08,w*.34,z0*.3,z0*.7),'black',0)]
    L.append((union([cyl((d*.5,q,z0+g*i+.05),(d*.5,q,z0+g*i+g*.62),r_*(1-.06*i),8) for q in y for i in range(m)]),'pale',0)); L.append((union([cyl((d*.5,q,z0-.05),(d*.5,q,z1+.05),r_*.55,6) for q in y]),'dark',0)); L.append((bx(d*.22,d*.78,-w/2+.12,w/2-.12,z1,z1+h*.09),'copper',.05)); L.append((union([bx(d*.3,d*.7,s*w*.3-.2,s*w*.3+.2,z1+h*.08,h) for s in(-1,1)]),'dark',.03)); return L
@my
def qlouver(w,h,d):
    """굵은 살의 환기창: 틀 속에서 바깥으로 기운 두꺼운 살"""
    n=max(int((h-.6)/.98),2); s=(h-.6)/n; return [(SD.frame(w,h,d*.8,.3),'mid',.07),(bx(0,.06,-w/2+.2,w/2-.2,.2,h-.2),'black',0),(union([hp([(x,y,.3+s*i+z) for y in(-w/2+.26,w/2-.26) for x,z in((.05,s*.9),(.05,s*.62),(d*.72,s*.08),(d*.72,s*.34))]) for i in range(n)]),'light',0)]
@b('thermal-generator')
def thermal(r):
    """네모뿔 지붕의 네 귀퉁이를 가로질러 눕힌 붉은 띠, 그 안쪽의 얕은 웅덩이와 물결 모양 턱, 가운데의 낮은 뿔. 뿔의 네 모서리마다 붉은 띠가 하나씩, 꼭대기에는 작은 판"""
    k,H=r.k,r.H; e=k.H/8-EDGE; O=k.tile(EDGE)-auto.corner(k,EDGE,.45); zs,zr,zt,zl=7.5,9.5,11.35,10.05; wave=lambda a:pp(*[q for i in range(4) for q in [(lambda x,y:(x,y) if i==0 else (y,-x) if i==1 else (-x,-y) if i==2 else (-y,x))(*p) for p in((-(33.5-24)-(a-24)*.42,a),(-5,a),(-1.5,a-3.6),(1.5,a-3.6),(5,a),((33.5-24)+(a-24)*.42,a))]])
    B1,B2,B3=wave(24.),wave(20.),wave(16.); GR=k.rgb('989aa4'); RED=k.rgb('e98878')
    body=(eave(O,.95,zs,.55,zr)+loft(O,zr,oct_(24,20.6),zt))-loft(B2,zl,B1,zt+.01)-prism(B2,zl-.3,zt); r.metal('지붕 틀',body,col=GR,b=.18)
    r.metal('물결 턱',prism(S.grow(B2,.05)-S.grow(B3,-.3),zl-.5,zl),(0,0,2),col=k.rgb('83858f'),b=.05); top=oct_(5,2.4); pyr=lambda d:cone(16.3,zl+d,4.6,H-.3+d,zl-.4); hill=(pyr(0)^prism(S.grow(B3,.02),0,H-.35))+prism(top,zl,H-.3)
    r.metal('가운데 뿔',hill,(0,0,5),col=k.mid('b0b9c0','6e7080'),b=.12); r.metal('꼭대기 판',prism(top,H-.45,H-.12)+loft(top,H-.12,S.grow(top,-.12),H),(0,0,9),col=GR,b=.05)
    band=pp((-1.9,32),(-13.2,32),(-32,13.2),(-32,1.9))^O
    for i in range(4): u,v=DIAG[i]; c=turn(band,i); r.paint('붉은 띠',((prism(c,0,99)^(prism(S.grow(O,.0),0,zr+.36)+loft(O,zr+.36,sq(24.6),zt+.38)))-body-prism(k.tile(-1),0,zr+.04))-prism(S.grow(B1,.0),0,99),RED,(u*4,v*4,4),b=.1)
    bar=pp((-10,16),(-5,16),(-4.4,14.8),(-14.8,4.4),(-16,5),(-16,10))
    for i in range(4): u,v=DIAG[i]; r.paint('작은 붉은 띠',(prism(turn(bar,i),zl-.1,99)^pyr(.34))-hill,RED,(u*2,v*2,7),b=.07)
    k.fam=np.where(k.al,0,-1); ready(r,body+hill); lower(r,O,zs,[[('qlouver',1.3),('qterm',1.7),('qlouver',1.3)],[('stack',1.3),('qgeo',1.8),('stack',1.3)]]*2,ins=.95,hf=1.05,post=.85,un=.55,main='83858f',ac=RED,gap=.35)

@my
def qhatch(w,h,d):
    """정비 문: 볼트로 조인 틀, 귀를 깎은 두꺼운 문짝, 경첩 둘과 돌림 손잡이, 아래의 환기 살"""
    t=.42; a=w/2-t; c=.42; P=lambda g:[(-a+g,t+g+c),(-a+g+c,t+g),(a-g-c,t+g),(a-g,t+g+c),(a-g,h-t-g-c),(a-g-c,h-t-g),(-a+g+c,h-t-g),(-a+g,h-t-g-c)]; L=[(bx(0,d*.62,-w/2,w/2,0,h)-poly_x(P(0),d*.15,9),'mid',.08),(bx(0,d*.2,-a,a,t,h-t),'dark',0),(poly_x(P(.1),d*.1,d*.8),'light',.08)]
    zc=h*.6; R=min(w,h)*.17; L.append((cyl((d*.7,0,zc),(d*.99,0,zc),R,12)-cyl((d*.6,0,zc),(d*2,0,zc),R*.66,12)+bx(d*.72,d*.95,-R*.9,R*.9,zc-.1,zc+.1)+bx(d*.72,d*.95,-.1,.1,zc-R*.9,zc+R*.9),'steel',0))
    L.append((union([bx(d*.7,d*.96,-a+.12,-a+.5,z-.32,z+.32) for z in(h*.3,h*.74)]),'mid',.04)); L.append((union([bx(d*.7,d*.92,-a*.5,a*.62,z,z+.16) for z in(t+.42,t+.78,t+1.14)]),'dark',0)); return L
@b('block-1')
def base1(r):
    """포탑 받침: 낮은 모임지붕의 평평한 윗면에 머리가 돌아갈 고리가 얹혀 있다. 고리 속은 윗면 높이의 바닥"""
    k,H=r.k,r.H; O=k.tile(EDGE)-auto.corner(k,EDGE,.42); zs,zr,zt=6.55,7.4,8.45; ring,hol=oct_(8,3.05),oct_(3.7,1.25); GR=k.rgb('989aa4')
    body=eave(O,.55,zs,.32,zr)+loft(O,zr,oct_(12,10.4),zt); r.metal('지붕',body-prism(hol,zt-.12,99),col=GR,b=.12); r.metal('도는 고리',(prism(ring,zt-.02,H-.16)+loft(ring,H-.16,S.grow(ring,-.16),H))-loft(hol,zt-.2,S.grow(hol,.06),H+.01),(0,0,5),col='b0b9c0',b=.07)
    ready(r,body); lower(r,O,zs,[[('qplate',1)],[('qhatch',1)]]*2,ins=.55,un=.32,post=.55,mg=.12,main='989aa4')

def ring4(*P):
    """위쪽 변의 점들(가운데가 0,0인 픽셀, 왼쪽에서 오른쪽)을 네 번 돌려 만든 윤곽"""
    L=[]; q=list(P)
    for i in range(4): L+=q; q=[(y,-x) for x,y in q]
    return pp(*L)
dt=lambda d,t,z:((-d+t)/math.sqrt(2)/4,(d+t)/math.sqrt(2)/4,z)          # 왼쪽 위 귀퉁이를 향한 거리 d와 그에 직각인 자리 t(픽셀)
@my
def qpiston(w,h,d):
    """유압 실린더: 받침쇠에 선 굵은 통에서 밝은 막대가 올라가 처마 밑의 걸쇠를 민다"""
    r_=min(d*.47,.62); n=max(int(w/(r_*2.9)),1); s=w/n; y=[-w/2+s*(i+.5) for i in range(n)]; L=[(bx(0,d*.95,-w/2,w/2,0,.42),'dark',.07),(union([cyl((d*.5,q,.3),(d*.5,q,h*.6),r_,10) for q in y]),'mid',0),(union([cyl((d*.5,q,h*.52),(d*.5,q,h*.64),r_*1.14,10) for q in y]),'accent',0)]
    return L+[(union([cyl((d*.5,q,h*.6),(d*.5,q,h*.92),r_*.52,8) for q in y]),'steel',0),(union([bx(d*.12,d*.88,q-r_*.8,q+r_*.8,h*.88,h) for q in y]),'dark',.05)]
@b('impact-drill')
def idrill(r):
    """구덩이를 두른 고리 모양 틀. 바깥 비탈, 평평한 물결 마루, 구덩이로 내려가는 비탈 순이고, 네 변 가운데에는 마루를 타고 넘는 붉은 안장쇠, 귀퉁이마다 붉은 마름모 판 둘이 놓인다. 벽에는 마루를 들어 올리는 유압 실린더가 선다"""
    k,H=r.k,r.H; O=ring4((-51.5,64),(-17,64),(-13,60),(13,60),(17,64),(51.5,64))^k.tile(EDGE); OUT=ring4((-35,57),(-28.5,57),(-19.5,48),(-10.5,48),(-6.5,52),(6.5,52),(10.5,48),(19.5,48),(28.5,57),(35,57)); INN=ring4((-36,43.5),(-21.5,43.5),(-18,40),(18,40),(21.5,43.5),(36,43.5)); PIT=ring4((-26,35.2),(-22.5,35.2),(-19,32),(19,32),(22.5,35.2),(26,35.2))
    zs,un,zr,zt,zp,zf=5.9,.7,7.5,9.72,7.1,5.5; zc=zt-.14; FT=oct_(60,47.5); N=S.grow(FT,-1.35); oz=lambda a:zr+(63.3-a)/(63.3-47)*(zc-zr); RED=k.rgb('e98878') if any('%02x%02x%02x'%p=='e98878' for p in k.pal) else tint(k,k.sym(k.fam>1)); MID=k.rgb('6e7080'); SL=k.mid('989aa4','4a4b53')
    well=loft(sq(32),zp,sq(40),zc)+prism(sq(40),zc,99)+prism(PIT,zf-.02,99); body=((loft(N,zs,O,zs+un)+prism(O,zs+un,99))^cone(63.3,zr,47,zc))-well; r.metal('틀',body,(0,0,2),col=SL,b=.2)
    top=prism(OUT,zr,zt)-prism(INN,0,99); r.metal('물결 마루',top-body,(0,0,4),col=MID,b=.18); r.metal('구덩이 바닥',prism(S.grow(PIT,.05),zf-.5,zf),(0,0,-2),col='181920',b=.03,rough=.85,metal=.1); solid_=body+top
    sad=pp((-11,60),(11,60),(11,57),(7,52.4),(4.2,47),(4.2,45.5),(7,40),(13,34),(13,32),(4.5,32),(0,35.8),(-4.5,32),(-13,32),(-13,34),(-7,40),(-4.2,45.5),(-4.2,47),(-7,52.4),(-11,57)); pf=poly_x([(60.3/4,1),(60.3/4,oz(60)+.72),(52.5/4,H),(39.5/4,H),(31.7/4,zp+.68),(31.7/4,1)],-4,4); sad=(prism(sad^O,zp-.5,99)^pf)-solid_
    pad=hp([dt(d,t,z) for t in(4.8,14.7) for d,z in((61.65,zt+.36),(65.1,zt+.36),(71.4,oz(57.8)+.52),(61.65,zt-.9),(71.4,oz(61)-.5))])-solid_; dot=prism(disc(-32.6/4,49.6/4,.7,10),zt-.2,zt+.17)-body; plate_=hp([dt(d,t,z) for t in(-4.75,4.75) for d in(30.6,37.8) for z in(zf-.1,zf+.32)]); tooth_=prism(pp((-12.5,32.3),(-4.2,32.3),(-7.1,27.5),(-9.6,27.5)),zf-.1,zp-.45); mir=lambda m:m.mirror((1,0,0))
    for i in range(4):
        u,v=SIDE[i]; r.paint('붉은 안장쇠',turn(sad,i),RED,(u*4,v*4,4),b=.13)
        for m in(pad,mir(pad)): x0,y0,_,x1,y1,_2=turn(m,i).bounding_box(); r.paint('붉은 마름모 판',turn(m,i),RED,((x0+x1)*.12,(y0+y1)*.12,4),b=.12)
        r.metal('둥근 못',turn(dot+mir(dot),i),(0,0,6),col='7f818d',b=.06); r.metal('구덩이 받침',turn(plate_+tooth_+mir(tooth_),i),(0,0,1),col='4a4b53',b=.08)
    col_=hp([dt(d*4,t*4,z) for d,t in((17.3,-1.7),(17.3,1.7),(18.8,-1.25),(18.8,1.25)) for z in(1.0,zs+.5)]); more=[(turn(col_,i),'post',.16) for i in range(4)]+[(turn(hp([dt(d*4,t*4,z) for d in(18.7,18.95) for t in(-.7,.7) for z in(2.,4.7)]),i),'dark',.05) for i in range(4)]
    k.fam=np.where(k.al,0,-1); ready(r,solid_); F_=[('qpiston',2.3),('qplate',1.3),('qflange',1.5),('qplate',1.3),('qpiston',2.3)]; S_=[('qpiston',2.3),('qlouver',1.2),('qterm',1.6),('qlouver',1.2),('qpiston',2.3)]
    lower(r,FT,zs,[S_,F_,S_,F_],ins=1.35,hf=1.1,post=0,mg=.25,un=un,void=prism(S.grow(PIT,.03),zf-.48,99),main='6e7080',ac=RED,more=more,gap=.4)

@my
def qwind(w,h,d):
    """감은 코일 둘: 벽에 반쯤 박힌 굵은 구리 감개, 위아래 받침 상자, 가운데의 전압 막대"""
    R=min(w*.2,h*.2,1.05); x=d-R-.02; z0,z1=h*.13,h*.89; cut=bx(0,9,-9,9,-9,99); m=max(int((z1-z0-.5)/.86),3); g=(z1-z0-.5)/m; yy=(-w*.25,w*.25); q=lambda y,a,b_,s:cyl((x,y,a),(x,y,b_),R*s,14)^cut
    L=[(bx(0,d*.97,-w/2,w/2,0,z0),'mid',.09),(bx(0,d*.97,-w/2,w/2,z1,h),'mid',.09),(bx(0,d*.12,-w/2+.1,w/2-.1,z0-.05,z1+.05),'black',0),(union([q(y,z0-.02,z1+.02,.8) for y in yy]),'dark',0),(union([q(y,z0+.25+g*(i+.5)-g*.36,z0+.25+g*(i+.5)+g*.36,1.) for y in yy for i in range(m)]),'copper',.07),(union([q(y,a,a+.25,1.02) for y in yy for a in(z0-.02,z1-.23)]),'light',0)]
    L+=[(bx(0,d*.6,-.2,.2,z0-.05,z1+.05),'dark',.04),(bx(d*.55,d*.8,-.11,.11,h*.36,h*.66),'accent',0),(bx(d*.95,d*1.03,-w*.32,w*.32,z0*.42,z0*.62),'black',0)]; return L
@my
def qarm(w,h,d):
    """접어 둔 수리 팔: 틀 속의 굵은 받침 관절에서 팔이 올라갔다 꺾여 내려오고, 끝에 집게와 빛나는 공구가 달렸다"""
    t=.32; a=w/2-t; L=[(bx(0,d*.72,-w/2,w/2,0,h)-bx(d*.1,9,-a,a,t,h-t),'mid',.09),(bx(0,d*.12,-a-.04,a+.04,t-.04,h-t+.04),'black',0)]; P=[np.array(p) for p in((-a*.5,t+.78),(-a*.12,h-t-.8),(a*.52,h*.5))]
    def bar(p,q,u,v,x0,x1): e=(q-p)/np.linalg.norm(q-p); n=np.array([-e[1],e[0]]); return hp([(x,*(c+n*s*f)) for x in(x0,x1) for c,f in((p,u),(q,v)) for s in(-1,1)])
    L.append((bar(P[0],P[1],.36,.27,d*.42,d*.76)+bar(P[1],P[2],.27,.2,d*.55,d*.9),'light',.05)); L.append((union([cyl((d*.3,*c),(d*.97,*c),q,12) for c,q in zip(P,(.56,.46,.34))]),'dark',0)); L.append((union([cyl((d*.9,*c),(d*1.04,*c),q,8) for c,q in zip(P,(.25,.2,.15))]),'steel',0))
    y,z=P[2]; L.append((bx(d*.12,d*.85,-a*.5-.7,-a*.5+.7,t-.04,t+.42),'mid',.06)); L.append((bx(d*.45,d*.88,y-.42,y+.42,z-.72,z-.42)+bx(d*.45,d*.88,y-.42,y-.22,z-1.22,z-.6)+bx(d*.45,d*.88,y+.22,y+.42,z-1.22,z-.6)+bx(d*.5,d*.8,y-.1,y+.1,z-.5,z-.2),'steel',0)); L.append((bx(d*.52,d*.8,y-.11,y+.11,z-1.05,z-.7),'accent',0))
    L.append((bx(d*.05,d*.45,a*.1,a-.12,t+.12,t+1.),'light',.05)); L.append((bx(d*.42,d*.56,a*.1+.2,a*.1+.42,t+.42,t+.7),'accent',0)); return L
@my
def qcore(w,h,d):
    """전력 심: 가운데 창 속에서 빛나는 굵은 막대를 쇠살이 감싸고, 양옆에 애자를 낀 구리 모선이 선다"""
    a=w*.25; z0,z1=h*.17,h*.83; L=[(bx(0,d*.8,-a-.3,a+.3,.02,h-.02)-bx(d*.1,9,-a,a,z0,z1),'mid',.09),(bx(0,d*.12,-a-.04,a+.04,z0-.04,z1+.04),'black',0),(cyl((d*.66-min(a*.5,.6),0,z0-.05),(d*.66-min(a*.5,.6),0,z1+.05),min(a*.5,.6),10)^bx(d*.1,9,-9,9,-9,99),'glow',0)]; n=4; s=(z1-z0)/n
    L.append((union([bx(d*.68,d*.92,-a-.06,a+.06,z0+s*i-.1,z0+s*i+.1) for i in range(1,n)]),'light',.03)); y=(a+.3+w/2)/2; r_=min((w/2-a-.3)*.42,d*.46)
    L.append((bx(0,d*.14,-w/2,w/2,.02,h-.02),'dark',.04)); L.append((union([cyl((d*.5,q*y,0),(d*.5,q*y,h),r_*.62,8) for q in(-1,1)]),'copper',0)); L.append((union([cyl((d*.5,q*y,z),(d*.5,q*y,z+.26),r_,8) for q in(-1,1) for z in(.12,.55,h*.5-.13,h-.81,h-.38)]),'pale',0)); return L
def ring4p(*P):
    """ring4와 같은 점들을 반시계 방향의 목록으로"""
    L=[]; q=list(P)
    for i in range(4): L+=q; q=[(y,-x) for x,y in q]
    return L[::-1]
def ruled(P,z0,Q_,z1):
    """점이 하나씩 짝지어진 두 윤곽(픽셀, 반시계)을 비탈로 잇는다"""
    import manifold3d as m3; P,Q_=np.array(P,float)/4,np.array(Q_,float)/4; n=len(P); i=np.arange(n); j=(i+1)%n; V=np.concatenate([np.column_stack([P,np.full(n,z0)]),np.column_stack([Q_,np.full(n,z1)])]); lo,hi=np.array(m3.triangulate([P])),np.array(m3.triangulate([Q_]))
    return M(S.Mesh(V.astype(np.float32),np.concatenate([lo[:,::-1],hi+n,np.column_stack([i,j,j+n]),np.column_stack([i,j+n,i+n])]).astype(np.uint32)))
@my
def qpump(w,h,d):
    """원심 펌프: 둥근 통과 볼트로 조인 덮개, 접선으로 올라가는 굵은 토출관, 땅에서 올라오는 흡입관, 받침 발"""
    R=min(w*.33,h*.33); zc=h*.42; y0=-w*.1; e=lambda x0,x1,q,n=14:cyl((x0,y0,zc),(x1,y0,zc),q,n); L=[(bx(0,d*.16,-w/2,w/2,.02,h-.02),'dark',.05)]; yp=y0+R*.68; rp=min(R*.36,d*.46); ys=y0-R*.5
    L.append((e(d*.08,d*.66,R)+cyl((d*.46,yp,zc),(d*.46,yp,h),rp,8)+cyl((d*.46,ys,0),(d*.46,ys,zc),rp,8),'light',0)); L.append((e(d*.3,d*.5,R*1.1)+cyl((d*.46,yp,h-.62),(d*.46,yp,h-.34),rp*1.32,8)+cyl((d*.46,ys,.14),(d*.46,ys,.42),rp*1.32,8),'mid',0))
    L.append((e(d*.6,d*.82,R*.62,12),'mid',0)); L.append((e(d*.8,d*.99,R*.34,8),'accent',0)); L.append((union([cyl((d*.6,y0+R*.8*math.cos(t),zc+R*.8*math.sin(t)),(d*.76,y0+R*.8*math.cos(t),zc+R*.8*math.sin(t)),.11,5) for t in np.arange(6)*math.pi/3+.26]),'steel',0)); L.append((bx(0,d*.8,y0+R*.1,w/2-.2,0,zc-R*.72),'mid',.07)); return L

# ---- 옆면 둘째 방식: 칸칸이 파인 벽. A 밑이 넓은 비탈 벽, C 윗단과 거의 같은 폭의 곧은 벽, V 밑이 좁은 벽
def walls_(k,O,st,ins=None):
    """방식 글자마다 벽 꼭대기와 밑동의 윤곽. 반환 (T, Nt, Nb, 변까지 거리, 들어간 폭 표)"""
    si=min(int(min(k.W,k.H)/32),4)-1; q=lambda *a:a[si]; T=[st[0] if j%2 else st[-1] for j in range(4)]; iC=q(.2,.26,.32,.36) if ins is None else ins; top=dict(A=q(.5,.8,1.05,1.25) if ins is None else ins,C=iC,V=.12); bot=dict(A=.12,C=iC,V=q(.8,1.2,1.5,1.75) if ins is None else ins); x0,y0,x1,y1=O.bounds(); ex=[x1,y1,-x0,-y0]
    N_=lambda f:(S.grow(O,-min(f[t] for t in T))^S.rect(-ex[2]+f[T[2]],-ex[3]+f[T[3]],ex[0]-f[T[0]],ex[1]-f[T[1]])); return T,N_(top),N_(bot),ex,top,bot
def brow(k,O,st,zs,un,z1,ins=None,W=None):
    """파인 칸 벽 위의 윗단 아랫부분: 벽 꼭대기에서 처마로 벌어진다. W: 벽의 윤곽이 윗단 윤곽 O와 다를 때"""
    Nt=walls_(k,O if W is None else W,st,ins)[1]; return loft(Nt,zs,O,zs+un)+prism(O,zs+un,z1)
def bays(r,O,zs,rows,st='C',un=.3,hf=.9,ins=None,dep=None,main='6e7080',ac=None,tone=.8,mg=.55,gap=.5,W=None,void=None,more=(),foot=True):
    """rows: 오른쪽, 위, 왼쪽, 아래 벽마다 [(부속 이름, 폭의 비)]. 칸 하나에 부속 하나. dep: 칸의 깊이, mg: 벽 귀퉁이에서 칸까지"""
    k=r.k; W=O if W is None else W; T,Nt,Nb,ex,top,bot=walls_(k,W,st,ins); si=min(int(min(k.W,k.H)/32),4)-1; q=lambda *a:a[si]; mainL=hx(main) if isinstance(main,str) else np.array(main); zk=hf*.7; D={t:(dep if dep is not None else q(.55,.8,1.,1.15)) if t!='V' else bot['V']-.02 for t in 'ACV'}; lim=S.grow(W,-.03)
    waist=prism(Nb,0,zk+.001)+(loft(Nb,zk,Nt,zs) if set(T)!={'C'} else prism(Nt,zk,zs))+prism(Nt,zs-.001,zs+.2); F_=lim if 'V' not in T else S.grow(Nb,.34)^lim; side=list(more); core=prism(S.grow(Nb,-.35),-3,99); cuts=[]
    if foot: side.append((prism(F_,0,hf-.22)+loft(F_,hf-.22,S.grow(F_,-.22),hf)-core,'foot',.1)); waist=waist-prism(S.grow(Nb,.02)-S.grow(Nb,-.3),-2,hf-.25)
    for j in range(4):
        row=list(rows[j]) if rows[j] else []; t=T[j]; e=ex[j]; sl=(Nt^Nb).rotate(-90.*j)^S.rect(e-max(top[t],bot[t])-.09,-99,e-max(top[t],bot[t])-.03,99)
        if sl.is_empty() or not row: continue
        seg=max(sl.decompose(),key=lambda c:c.area()).bounds(); a,b_=seg[1]+mg,seg[3]-mg; z0,z1=hf+.28,zs-.24; h=z1-z0; tw=(b_-a)-gap*(len(row)-1); s=sum(w for _,w in row); y=a; tl=(top[t]-bot[t])/(zs-zk) if t=='A' else 0.; x=e-(bot['A']+(z0-zk)*tl)-D['A'] if t=='A' else e-top['C']-D['C'] if t=='C' else e-bot['V']-.02; d=D[t]*(.98 if t!='V' else .74)
        fit=lambda m,y0:m.rotate((0,-math.degrees(math.atan(tl)),0)).translate((x,y0,z0)).rotate((0,0,90.*j))
        for nm,w in row:
            w_=tw*w/s; cuts.append(fit(bx(0,D[t]+3,-w_/2,w_/2,0,h),y+w_/2)); fn=MY[nm] if nm in MY else SD.KIT[nm]
            for m,mt,bv in fn(w_-.08,h-.08,d): side.append((fit(m.translate((0,0,.04)),y+w_/2)^prism(lim,0,zs+.2),mt,bv))
            y+=w_+gap
    if cuts: waist=waist-union(cuts)
    if void is not None: waist=waist-void
    r.metal('들어간 벽',waist,(0,0,-4),col=np.clip(mainL*tone,0,1),b=.11,rough=.45,metal=.7); G_={}
    for m,mt,bv in side: G_.setdefault((mt,bv),[]).append(m)
    ac=SD.accent_col(r) if ac is None else ac; tm=r.name+'-team' in kit.reg
    for (mt,bv),L in G_.items():
        m=union(L)-(void if void is not None else M())
        if mt=='accent' and tm: r.team('옆면 부속',m,(0,0,-3),b=bv); continue
        col,ro,me=(np.clip(mainL*.8,0,1),.45,.7) if mt=='foot' else (np.clip(mainL*.9,0,1),.45,.7) if mt=='post' else (ac,.45,.35) if mt=='accent' else (np.clip(mainL*.86,0,1),.42,.7) if mt=='self' else (hx(SD.MAT[mt][0]),*SD.MAT[mt][1:]); r.add('받침' if mt=='foot' else '귀퉁이 기둥' if mt=='post' else '옆면 부속',m,col,(0,0,-6 if mt=='foot' else -3),bv,ro,me)
    r.side=dict(zc=zs+un+.12,O=O,zs=zs,ins=max(top[t] for t in T),N=Nt,up=prism(S.grow(O,.01),zs,99),zd=zs+un+1.); return waist
@my
def qram(w,h,d):
    """굵은 유압 실린더 하나: 벽에 반쯤 박힌 통, 아래 테와 강조색 죔쇠, 밝은 막대와 머리 걸쇠, 옆의 가는 기름관"""
    R=min(w*.33,d*.95,.95); x=d-R-.02; cut=bx(0,9,-9,9,-9,99); q=lambda a,b_,s,n=12,y=0.:cyl((x,y,a),(x,y,b_),R*s,n)^cut; L=[(q(h*.05,h*.56,1.),'mid',0),(q(0,h*.07,1.16)+q(h*.93,h,.95),'dark',0),(q(h*.53,h*.62,1.12),'accent',0),(q(h*.6,h*.94,.55,10),'steel',0)]
    y=(R*1.1+w/2)/2; L.append((union([cyl((d*.3,s*y,h*.08),(d*.3,s*y,h*.9),.14,5) for s in(-1,1)]),'copper',0)); L.append((bx(0,d*.45,-w/2+.03,w/2-.03,h*.74,h*.74+.26),'dark',0)); return L
@my
def qgas(w,h,d):
    """압력통 둘: 벽에 반쯤 박힌 통, 좁아지는 어깨와 밸브, 통을 묶는 띠쇠 둘, 받침"""
    R=min(w*.235,d*.95,.95); x=d-R-.02; cut=bx(0,9,-9,9,-9,99); q=lambda y,a,b_,s,n=10:cyl((x,y,a),(x,y,b_),R*s,n)^cut; yy=(-w*.25,w*.25); L=[(bx(0,d*.92,-w/2+.04,w/2-.04,0,h*.07),'dark',.05)]
    A=np.arange(10)*math.pi/5+math.pi/10; sh=lambda y:hp([(x+R*s*math.cos(t),y+R*s*math.sin(t),z) for t in A for s,z in((1.,h*.79),(.42,h*.89))])^cut
    L.append((union([q(y,h*.06,h*.79,1.) for y in yy]+[sh(y) for y in yy]),'light',0)); L.append((union([bx(0,d*.97,-w/2+.02,w/2-.02,z,z+h*.05) for z in(h*.26,h*.6)]),'dark',.04)); L.append((union([q(y,h*.88,h*.96,.34,8) for y in yy]),'accent',0)); return L
def drain(W,zs,hf,r_=.34):
    """비스듬한 네 귀퉁이 벽에 선 배수관과 테 둘. bays의 more에 넘긴다"""
    d=max(float((q@np.array([1,1])).max()) for q in W.to_polygons())/math.sqrt(2)+r_*.75; c=d/math.sqrt(2); m=lambda a,b_,s:cyl((c,c,a),(c,c,b_),r_*s,8); return [(turn(m(hf-.1,zs+.3,1.),i),'light',0) for i in range(4)]+[(turn(m(zs-.75,zs-.45,1.34),i),'mid',0) for i in range(4)]+[(turn(m(0,hf+.25,1.75),i),'foot',.06) for i in range(4)]

plan('repair-point-base|A32p|qarm|qwind','power-source|A30p|qcore|qterm')
@b('repair-point-base')
def rpbase(r):
    """네모 지붕의 짧은 비탈 위에 초록 고리가 얹힌다. 고리는 바깥으로 기울고 안쪽 턱은 평평하며, 고리 속에는 한 단 낮은 팔각 판과 머리의 축을 받는 둥근 원판이 있다. 벽은 밑이 넓은 비탈이고 파인 칸에 구리 감개와 접어 둔 수리 팔이 든다"""
    k,H=r.k,r.H; O=k.tile(EDGE)-auto.corner(k,EDGE,.35); zs,un,zr,zt,zg=7.55,.4,8.65,9.75,H-.38; ring,lip,inn=oct_(12,9),oct_(8.9,5.6),oct_(8,4.8); ds=disc(0,0,1.02,20); GR=k.mid('b0b9c0','6e7080'); GN=tint(k,k.sym(k.fam>1))
    roof=brow(k,O,'A',zs,un,zr)+loft(O,zr,ring,zt); r.metal('지붕',roof-seat(ring,zt,.3),col=GR,b=.13); hoop=(prism(ring,zt-.05,zt+.22)+loft(ring,zt+.22,lip,zg)+prism(lip,zg-.3,zg))-prism(inn,0,99); hoop=hoop^prism(ring,0,zg); r.paint('초록 고리',hoop,GN,(0,0,4),b=.07)
    r.metal('팔각 판',prism(S.grow(inn,.04),zg-.7,zg-.14),(0,0,6),col=k.rgb('989aa4'),b=.03); r.metal('가운데 원판',prism(ds,zg-.3,H-.18)+loft(ds,H-.18,S.grow(ds,-.18),H),(0,0,9),col=k.rgb('b0b9c0'),b=.05)
    k.fam=np.where(k.al,0,-1); ready(r,roof+hoop); bays(r,O,zs,[[('qwind',1)],[('qarm',1)]]*2,'A',un=un,main=GR,ac=GN,mg=.6)

@b('power-source')
def psrc(r):
    """귀퉁이를 깎은 낮은 비탈 덮개. 덮개의 평평한 윗면에 주황 토막 넷과 노란 토막 넷이 번갈아 둘러앉고, 그 속에 팔각 판과 둥근 단자가 있다. 색 토막은 덮개 모서리 안에서 끝난다. 밑이 넓은 비탈 벽의 파인 칸에는 빛나는 전력 심과 애자 달린 단자가 든다"""
    k,H=r.k,r.H; O=oct_(16,10.8)^k.tile(EDGE); top,ring,inn=oct_(12.6,7.35),oct_(12.1,7.),oct_(8,4.6); zt=H-.62; zg=H-.2; zr=zt-1.05; un=.4; zs=zr-.95; GR=k.mid('b0b9c0','6e7080'); ds=disc(0,0,1.02,20)
    cap=(brow(k,O,'A',zs,un,zr)+loft(O,zr,top,zt)); r.metal('덮개',cap-seat(ring,zt,.3),col=GR,b=.13); OR,YE=k.rgb('fb9567'),k.rgb('fbd267'); band=ring-inn; so=S.rect(-1.,1.,1.,4.)
    for i in range(4):
        u,v=SIDE[i]; c=turn(so,i)^band; r.paint('주황 토막',prism(S.grow(c,-.03),zt-.02,zg-.12)+loft(S.grow(c,-.03),zg-.12,S.grow(c,-.15),zg),OR,(u*3,v*3,4),b=.03)
        u,v=DIAG[i]; c=(band-union2([turn(so,j) for j in range(4)]))^turn(S.rect(-9,0,0,9),i); r.paint('노란 토막',prism(S.grow(c,-.03),zt-.02,zg-.12)+loft(S.grow(c,-.03),zg-.12,S.grow(c,-.15),zg),YE,(u*3,v*3,4),b=.03)
    r.metal('팔각 판',prism(S.grow(inn,-.03),zt-.3,zt+.1),(0,0,5),col=k.rgb('989aa4'),b=.04); r.metal('둥근 단자',prism(ds,zt,H-.18)+loft(ds,H-.18,S.grow(ds,-.18),H),(0,0,8),col=k.rgb('b0b9c0'),b=.05)
    k.fam=np.where(k.al,0,-1); ready(r,cap); bays(r,O,zs,[[('qterm',1)],[('qcore',1)]]*2,'A',un=un,main=GR,ac=OR,mg=.45)

plan('reinforced-pump|C32p|qram qpump2 qram|qgas qflange qgas')
@b('reinforced-pump')
def rpump(r):
    """바깥 비탈과 평평한 물결 마루가 얕은 네모 골을 두르고, 골 가운데의 뿔대 허브에는 유체(-liquid)가 차오르는 뼈 모양 웅덩이가 있다. 네 변의 초록 띠쇠는 비탈에서 마루를 넘어 골로 내려가고 마루 위에는 안쪽을 가리키는 짙은 초록 판이 박혀 있다. 귀퉁이마다 구리 마름모 판이 마루에서 비탈로 꺾여 붙는다. 곧은 벽의 파인 칸에 원심 펌프와 유압 실린더, 수소통이 든다"""
    k,H=r.k,r.H; e=31.32; op=ring4p((-23.6,e),(-7.4,e),(-3.5,28),(3.5,28),(7.4,e),(23.6,e)); up=ring4p((-14,24),(-9.5,24),(-6,20.5),(6,20.5),(9.5,24),(14,24)); O=pp(*op); INN=ring4((-10,19.5),(-6,15.5),(6,15.5),(10,19.5)); BONE=ring4((-7,7),(-4.5,7),(-2.5,5),(2.5,5),(4.5,7),(7,7))
    zs,un,zr,zt=6.75,.6,8.45,10.2; zw,zh=zt-.95,zt+.03; zb=zh-1.22; W=oct_(27.8,21.4); MID=k.rgb('6e7080'); SL=k.mid('989aa4','4a4b53'); GN=k.mid('92dd7e','3a5651'); DG=k.rgb('3a8f64'); CU=k.rgb('b18768')
    pit=(loft(sq(12),zw,sq(19.6),zt+.01)^prism(INN,0,99))+prism(INN,zt,99); body=(brow(k,O,'C',zs,un,zr,ins=.12,W=W)+ruled(op,zr,up,zt))-pit-prism(S.grow(sq(12),-.3),zw-.6,zw+.1); r.metal('지붕',body,(0,0,2),col=SL,b=.14)
    lip=S.grow(BONE,.22); hub=prism(sq(12.1),zw-.55,zw)+loft(sq(12.1),zw,sq(5.9),zh-.03)+prism(lip,zw-.2,zh); r.metal('가운데 허브',hub-prism(BONE,zb-.4,99),(0,0,4),col=SL,b=.06); r.metal('유체 웅덩이',prism(S.grow(BONE,.04),zb-.3,zb),(0,0,-2),col='989aa4',b=.03); solid_=body+hub
    f=lambda y:zr+(28-y)/7.5*(zt-zr); st=pp((-6,12.3),(-3.5,12.3),(-1.5,10.4),(1.5,10.4),(3.5,12.3),(6,12.3),(6,25.3),(3.7,27.6),(-3.7,27.6),(-6,25.3)); g=.38; lo=8.; h1=H-.12; P_=lambda x,y,z:(x/4,y/4,z)
    ridge=hp([P_(s*x,y,z) for s in(-1,1) for x,y,z in((6,27.6,f(27.6)+g),(6,20,h1),(6,17,h1),(6,27.6,lo),(6,17,lo))]); wing=[hp([P_(s*x,y,z) for x,y,z in((3.5,17,h1),(6,17,h1),(3.5,12.3,zw+g),(6,12.3,zw+g),(3.5,17,lo),(6,17,lo),(3.5,12.3,lo),(6,12.3,lo))]) for s in(-1,1)]; tong=hp([P_(s*x,y,z) for s in(-1,1) for x,y,z in((3.5,17,h1),(0,13.4,h1),(3.5,12.3,zw+g),(1.5,10.4,zw+g),(3.5,17,lo),(3.5,12.3,lo),(1.5,10.4,lo))]); strap=(union([ridge,tong]+wing)^prism(st,0,99))-solid_-prism(S.grow(sq(12),-.05),0,zw+.02); chev=S.grow(pp((-6,20),(-6,17),(-3.5,17),(0,13.5),(3.5,17),(6,17),(6,20)),-.07)
    zc=lambda d:zt-(d-26.9)/(38.9-26.9)*(zt-zr); cu=hp([dt(d,t,z) for t in(-5.6,5.6) for d,z in((23.4,zt+.3),(25.8,zt+.3),(33.4,zc(33.4)+.1),(23.4,8.),(33.4,8.))]+[dt(d,0,z) for d,z in((25.8,zt+.44),(33.4,zc(33.4)+.62))]); dia=pp((-14,21.5),(-14,19.5),(-19.5,14),(-21.5,14),(-26,18.5),(-26,20.5),(-20.5,26),(-18.5,26)); cu=(cu^prism(dia,0,99))-solid_
    for i in range(4): u,v=SIDE[i]; r.paint('초록 띠쇠',turn(strap-prism(chev,h1-.1,99),i),GN,(u*3,v*3,5),b=.08); r.paint('짙은 초록 판',turn(prism(chev,h1-.12,H-.07)+loft(chev,H-.07,S.grow(chev,-.07),H),i),DG,(u*3,v*3,8),b=.03); u,v=DIAG[i]; r.paint('구리 마름모',turn(cu,i),CU,(u*3,v*3,5),b=.08,metal=.6)
    k.fam=np.where(k.al,0,-1); ready(r,solid_); F_=[('qram',1.15),('qpump',2.5),('qram',1.15)]; S_=[('qgas',1.6),('qflange',1.9),('qgas',1.6)]; bays(r,O,zs,[S_,F_,S_,F_],'C',un=un,hf=1.05,ins=.12,W=W,main='6e7080',ac=DG,mg=.6,gap=.5,more=drain(W,zs,1.05))
