"""손으로 고친 조립법 0. layered.py 뒤에 읽혀 같은 이름을 덮어쓴다"""
from layered import *
import recipes as Q, auto, kit, side as SD, plans
from plans import PLAN, plan
from side import bx, cyl, poly_y, poly_x
F=auto.F
none=lambda k:np.zeros_like(k.al)

# ---- 옆면: side.skin과 같은 규칙이되, 윗단은 조립법이 만든 모양 그대로 두고 zs 밑만 들어간 벽으로 깎는다(윗단을 그림에서 다시 재지 않아 귀퉁이에 가시가 남지 않는다)
def shape_of(r):
    k=r.k; al=k.fill(k.al); al=k.sym(al) if k.fold==4 and k.H==k.W else al; O=k.cs(al)^k.tile(EDGE); big=[C([p]) for p in O.to_polygons() if S_area(p)>4]; return (union2(big) if big else O)-auto.corner(k,EDGE,.4)
def skin0(r,zs,un=None,ins=None,O=None,hf=None,zc=None,rows=None,zd=None,wall=None,post=None,mg=0.,rw=.5):
    """zs: 들어간 벽의 꼭대기, un: 그 위 처마 밑의 비스듬한 높이, ins: 들어간 깊이, hf: 받침 높이, rows: 변마다의 부속(0 오른쪽, 1 위, 2 왼쪽, 3 아래), post: 귀퉁이 기둥의 폭"""
    k=r.k; pl=PLAN[r.name]; O=shape_of(r) if O is None else O; size=min(k.W,k.H)/32; i0={1:.62,2:.95,3:1.15}.get(int(size),1.35) if ins is None else ins; un=min(max(.52*i0,.3),.7) if un is None else un; allm=union([p.m for p in r.P]); zf=tops(r.body,disc(0,0,1.2,12))[0] if r.gate else None; ins=i0
    if ins:
        cs_=allm.slice(max(zs*.6,.6) if zf is None else min(zs*.6,zf*.55))
        while ins>.3 and ((S.grow(O,-ins)-S.grow(O,-ins-.42))-cs_).area()>.04*(S.grow(O,-ins)-S.grow(O,-ins-.42)).area(): ins-=.12
        gx=np.arange(-k.W/8+.0625,k.W/8,.125); gy=np.arange(k.H/8-.0625,-k.H/8,-.125); GX,GY=np.meshgrid(gx,gy); Mk=S.inside(O,np.stack([GX.ravel(),GY.ravel()],1)).reshape(GX.shape); ex=[]
        for j in range(4): q=np.rot90(Mk,-j); n_=q.shape[0]; w_=q.shape[1]; far_=np.where(q.any(1),w_-np.argmax(q[:,::-1],axis=1),0)/8-w_/16; ex.append(float(np.percentile(far_[int(n_*.16):int(np.ceil(n_*.84))],14)))
        N=S.grow(O,-min(ins,.3))^S.rect(-ex[2]+ins,-ex[3]+ins,ex[0]-ins,ex[1]-ins)
        if N.is_empty() or N.area()<.4*O.area(): N=S.grow(O,-ins); ex=None
        N=N.simplify(.09)      # 귀퉁이에 남는 아주 짧은 변을 없앤다
    else: N=O; ex=None
    hf=min(max(.11*zs/.66,.7),1.3) if hf is None else hf; up=(loft(N,zs,O,zs+un) if ins else prism(O,zs,zs+un))+prism(O,zs+un,99); upx=getattr(r,'upx',None); up=up if upx is None else up+(upx^prism(O,-1,99)); low=prism(N,-1,zs); ring=low-prism(S.grow(N,-rw),-2,zs+1)-(upx if upx is not None else M()); mainL=np.array(F.unlab(np.median(k.o.base[(k.fam==r.main)&k.al],0))) if getattr(r,'mc',None) is None else np.array(r.mc); wc=np.clip(mainL*.56,0,1) if wall is None else k.rgb(wall); waist=union([p.m for p in r.P])^ring
    for p in r.P: p.m=(p.m^up)+(((p.m^low)-ring)-(up if upx is not None else M()))
    cuts=[]; side=[]; F_=S.grow(O,-.03)
    if ins:
        fm=prism(F_,0,hf-.22)+loft(F_,hf-.22,S.grow(F_,-.22),hf)
        if pl['foot']=='f':
            x0,y0,x1,y1=F_.bounds(); q=max(ins*2.,.2*(x1-x0)*.5+.4); L=[S.rect(*b_) for b_ in((x0,y0,x0+q,y0+q),(x1-q,y0,x1,y0+q),(x0,y1-q,x0+q,y1),(x1-q,y1-q,x1,y1))]
            if x1-x0>13: m_=q*.5; L+=[S.rect(-m_,y0,m_,y0+q),S.rect(-m_,y1-q,m_,y1),S.rect(x0,-m_,x0+q,m_),S.rect(x1-q,-m_,x1,m_)]
            fm=fm^prism(union2(L),-1,9); waist=waist-(prism(F_,-2,hf*.8)-prism(S.grow(N,-.45),-3,99))
        if pl['foot']!='n': side.append((fm-prism(S.grow(N,.05-rw),-3,99),'foot',.1))
        if pl['post'] or post:
            x0,y0,x1,y1=F_.bounds(); q=ins+(.62 if post is None else post); L=union2([S.rect(*b_) for b_ in((x0,y0,x0+q,y0+q),(x1-q,y0,x1,y0+q),(x0,y1-q,x0+q,y1),(x1-q,y1-q,x1,y1))])^S.grow(F_,-.12); side.append((prism(L,hf-.05,zs+un+.01)-prism(S.grow(N,-.1),-1,99),'post',.09))
    dd=(ins-.17) if ins else .3
    for j in range(4):
        Oj=O.rotate(-90.*j); e=ex[j] if ex else Oj.bounds()[2]; Nj=N.rotate(-90.*j); sl=Nj^S.rect(e-ins-.09,-99,e-ins-.03,99); row=list(rows[j]) if rows is not None and rows[j] is not None else list(pl['F'] if j%2 else pl['S'])
        if sl.is_empty() or not row: continue
        seg=max(sl.decompose(),key=lambda c:c.area()).bounds(); a,b_=seg[1],seg[3]; m_=((.62 if post is None else post) if (pl['post'] or post) and ins else 0.)+(.3 if ins else .45)+mg; a+=m_; b_-=m_; z0=(hf if ins else .5)+.1; z1=zs-.06
        if zf is not None and j%2==0: z1=min(z1,zf-.62)
        if z1-z0<1.1 or b_-a<1.2: continue
        gap=.3
        while row:
            tw=(b_-a)-gap*(len(row)-1); s=sum(q for _,q in row); W_=[tw*q/s for _,q in row]
            low_=[q/(.8 if nm in('ribs','srib') else 1.25) for (nm,_),q in zip(row,W_)]
            if min(low_)>=1. or len(row)==1: break
            i_=int(np.argmin(low_)); [row.pop(t) for t in sorted({i_,len(row)-1-i_},reverse=True)]
        h=z1-z0; row=[(nm if ins or nm=='groove' else 'groove',q) for nm,q in row]; R2=[]
        for (nm,_),w_ in zip(row,W_):
            c_=max(int(w_/(h*{'armor':2.4,'lens':1.2,'fan':1.3,'port':1.3,'gauge':1.2,'door':1.8,'fire':1.9,'safe':1.9,'brace':1.9,'strut':2.1,'elbow':2.6,'groove':1.7,'panel':1.8,'slot':2.,'rack':2.2,'tank':2.6}.get(nm,99))),1); R2+=[(nm,(w_-.24*(c_-1))/c_)]*c_
        gap=((b_-a)-sum(w_ for _,w_ in R2))/max(len(R2)-1,1); y=a if len(R2)>1 else a+((b_-a)-R2[0][1])/2
        for nm,w_ in R2:
            for m,mt,bv in SD.KIT[nm](w_,h,dd):
                m=m.translate((e-ins,y+w_/2,z0)).rotate((0,0,90.*j)); (cuts.append(m) if mt=='cut' else side.append((m^prism(F_,0,zs+.28),mt,bv)))
            y+=w_+gap
    if cuts:
        waist=waist-union(cuts)
        if not ins:
            for p in r.P: p.m=p.m-union(cuts)
    r.P=[p for p in r.P if not p.m.is_empty()]; r.metal('들어간 벽' if ins else '벽',waist,(0,0,-4),col=wc if ins else mainL,b=.1,rough=.55,metal=.55); G_={}
    for m,mt,bv in side: G_.setdefault((mt,bv),[]).append(m)
    ac=getattr(r,'ac',None); ac=SD.accent_col(r) if ac is None else ac; tm=r.name+'-team' in kit.reg
    for (mt,bv),L in G_.items():
        m=union(L)
        if mt=='accent' and tm: r.team('옆면 부속',m,(0,0,-3),b=bv); continue
        col,ro,me=(np.clip(mainL*.8,0,1),.45,.7) if mt=='foot' else (np.clip(mainL*.9,0,1),.45,.7) if mt=='post' else (ac,.45,.35) if mt=='accent' else (np.clip(mainL*.86,0,1),.42,.7) if mt=='self' else (np.array([int(SD.MAT[mt][0][i:i+2],16) for i in(0,2,4)])/255.,*SD.MAT[mt][1:]); r.add('받침' if mt=='foot' else '귀퉁이 기둥' if mt=='post' else '옆면 부속',m,col,(0,0,-6 if mt=='foot' else -3),bv,ro,me)
    zd=zs+un+1. if zd is None else zd; r.side=dict(zc=zs+un+.12 if zc is None else zc,O=O,zs=zs,ins=ins,N=N,up=up,zd=zd); r.body=(r.body^up)+(r.body^low); r.__dict__.pop('top',None)
def chamf(c,q):
    """네모난 윤곽의 네 귀퉁이를 q만큼 깎는다"""
    x0,y0,x1,y1=c.bounds(); return c^S.C([np.array([(x0+q,y0),(x1-q,y0),(x1,y0+q),(x1,y1-q),(x1-q,y1),(x0+q,y1),(x0,y1-q),(x0,y0+q)],float)])
def skin1(r,zs,un=None,ins=None,O=None,hf=None,zc=None,rows=None,zd=None,wall=None,post=None,mg=0.,rw=None,dep=None,cc=.4,gap=.62,tone=.8,dg=None,dgi=0.,st=None,ic=None):
    """skin0과 같되 벽을 칸칸이 파고 그 속에 부속을 넣는 방식. 표의 글자: A 밑으로 갈수록 벌어지는 비탈 벽, C 윗단과 거의 같은 면의 곧은 벽, V 밑이 좁은 벽, B 들어간 벽 앞에 부속. 두 글자면 앞뒤 벽과 좌우 벽이 다르다. 비탈도 처마 안쪽에만 있어 위에서 보이지 않는다
    ins: B의 들어간 깊이(A에서는 벽 꼭대기의 들어간 깊이), dep: 칸의 깊이, cc: 벽 귀퉁이를 깎는 폭, gap: 칸 사이의 기둥 폭, tone: 벽의 밝기, dg: 팔각 몸체에서 비스듬한 네 벽의 부속, dgi: 그 벽을 더 들이는 깊이, st: 표의 글자 대신 쓸 방식(윗단의 비탈이 길게 내려오는 A 건물의 아랫벽은 'C'), ic: C 벽이 윗단에서 들어간 깊이"""
    k=r.k; pl=PLAN[r.name]; st=pl['st'] if st is None else st; T=[st[0] if j%2 else st[-1] for j in range(4)]; O=shape_of(r) if O is None else O; si=min(int(min(k.W,k.H)/32),4); q_=lambda *a:a[si-1]; iB=q_(.62,.95,1.15,1.35) if ins is None else ins; iA=q_(.55,.8,1.05,1.25) if ins is None else ins; iC=q_(.2,.26,.32,.36) if ic is None else ic; iV=q_(.8,1.2,1.5,1.75); dC=q_(.55,.8,1.,1.15) if dep is None else dep; dA=q_(.46,.64,.78,.9) if dep is None else dep
    top=dict(A=iA,B=iB,C=iC,V=.12); bot=dict(A=.14,B=iB,C=iC,V=iV); bk=dict(A=iA+dA,B=iB,C=iC+dC,V=iV+.1); dd_=dict(A=dA*.98,B=iB-.17,C=dC*.97,V=iV*.74); un=(.3 if set(T)=={'C'} else min(max(.52*max(top[t] for t in T),.3),.7)) if un is None else un; zf=tops(r.body,disc(0,0,1.2,12))[0] if r.gate else None; hf=min(max(.11*zs/.66,.7),1.3) if hf is None else hf; upx=getattr(r,'upx',None)
    gx=np.arange(-k.W/8+.0625,k.W/8,.125); gy=np.arange(k.H/8-.0625,-k.H/8,-.125); GX,GY=np.meshgrid(gx,gy); Mk=S.inside(O,np.stack([GX.ravel(),GY.ravel()],1)).reshape(GX.shape); ex=[]
    for j in range(4): q=np.rot90(Mk,-j); n_=q.shape[0]; w_=q.shape[1]; far_=np.where(q.any(1),w_-np.argmax(q[:,::-1],axis=1),0)/8-w_/16; ex.append(float(np.percentile(far_[int(n_*.16):int(np.ceil(n_*.84))],14)))
    ed=max(float((q@np.array([1,1])).max()) for q in O.to_polygons())/math.sqrt(2)-dgi if dg else 0.; sq=lambda q:S.rect(-q,-q,q,q).rotate(45.)
    NN=lambda f:chamf((S.grow(O,-min(min(f(t) for t in T),.3))^S.rect(-ex[2]+f(T[2]),-ex[3]+f(T[3]),ex[0]-f(T[0]),ex[1]-f(T[1]))).simplify(.09),cc) if not dg else (S.rect(-ex[2]+f(T[2]),-ex[3]+f(T[3]),ex[0]-f(T[0]),ex[1]-f(T[1]))^sq(ed-f(T[1]))^S.grow(O,-.01)).simplify(.05); Nt,Nb,N=NN(lambda t:top[t]),NN(lambda t:bot[t]),NN(lambda t:min(top[t],bot[t])); rw=max(bk[t]-min(top[t],bot[t]) for t in T)+.35 if rw is None else rw
    up=loft(Nt,zs,O,zs+un)+prism(O,zs+un,99); up=up if upx is None else up+(upx^prism(O,-1,99)); low=prism(N,-1,zs); ring=low-prism(S.grow(N,-rw),-2,zs+1)-(upx if upx is not None else M()); mainL=np.array(F.unlab(np.median(k.o.base[(k.fam==r.main)&k.al],0))) if getattr(r,'mc',None) is None else np.array(r.mc)
    zk=hf*.7; shell=prism(Nb,-1,zk+.001)+loft(Nb,zk,Nt,zs); waist=(union([p.m for p in r.P])^ring)^shell
    for p in r.P: p.m=(p.m^up)+(((p.m^low)-ring)-(up if upx is not None else M()))
    F_=S.grow(O,-.03) if 'V' not in T else S.grow(Nb,.3)^S.grow(O,-.03); lim=S.grow(O,-.03); cuts=[]; side=[]; core=prism(S.grow(N,.05-rw),-3,99); fm=prism(F_,0,hf-.22)+loft(F_,hf-.22,S.grow(F_,-.22),hf)
    if pl['foot']!='n': side.append((fm-prism(S.grow(Nb,-.3),-3,99),'foot',.1)); waist=waist-prism(S.grow(Nb,.01)-S.grow(Nb,-.28),-2,hf-.25)
    if (pl['post'] or post) and 'B' in T: x0,y0,x1,y1=F_.bounds(); q=iB+(.62 if post is None else post); L=union2([S.rect(*b_) for b_ in((x0,y0,x0+q,y0+q),(x1-q,y0,x1,y0+q),(x0,y1-q,x0+q,y1),(x1-q,y1-q,x1,y1))])^S.grow(F_,-.12); side.append((prism(L,hf-.05,zs+un+.01)-prism(S.grow(Nt,-.1),-1,99),'post',.09))
    def seat_(j,an,t,e,row,a,b_):
        """벽 하나(또는 홈으로 나뉜 벽 토막 하나)에 부속 한 줄을 놓는다"""
        z0,z1=(hf+.1,zs-.06) if t=='B' else (hf+.3,zs-.24); g_=.3 if t=='B' else gap
        if zf is not None and j%2==0 and j<4: z1=min(z1,zf-.62)
        if z1-z0<1.1 or b_-a<.7: return
        while row:
            tw=(b_-a)-g_*(len(row)-1); s=sum(q for _,q in row); W_=[tw*q/s for _,q in row]; lo_=[q/(.8 if nm in('ribs','srib') else 1.25) for (nm,_),q in zip(row,W_)]
            if min(lo_)>=1. or len(row)==1: break
            i_=int(np.argmin(lo_)); [row.pop(x) for x in sorted({i_,len(row)-1-i_},reverse=True)]
        y=a; tl_=(iA-.14)/(zs-zk) if t=='A' else 0.; fit=(lambda m,y0:m.rotate((0,-math.degrees(math.atan(tl_)),0)).translate((e-(.14+(z0-zk)*tl_)-dA,y0,z0))) if t=='A' else (lambda m,y0:m.translate((e-bk[t],y0,z0)))
        for (nm,_),w_ in zip(row,W_):
            D=dA if t=='A' else bk[t]-bot[t]; e_=0. if t=='B' else .05
            if t!='B': cuts.append(fit(poly_y([(0,0),(max(D-.35,.1),0),(D+.4,-.24),(D+3,-.24),(D+3,z1-z0),(0,z1-z0)],-w_/2,w_/2),y+w_/2).rotate((0,0,an)))
            for m,mt,bv in SD.KIT[nm](w_-2*e_,z1-z0-2*e_,dd_[t]): side.append((fit(m.translate((0,0,e_)),y+w_/2).rotate((0,0,an))^prism(lim,0,zs+.28),mt,bv))
            y+=w_+g_
    for j in range(8 if dg else 4):
        an=90.*j if j<4 else 45.+90.*(j-4); t=T[j] if j<4 else T[1]; e=ex[j] if j<4 else ed; row=(list(rows[j]) if rows is not None and rows[j] is not None else list(pl['F'] if j%2 else pl['S'])) if j<4 else plans.row(dg); Nj=(Nt^Nb).rotate(-an); sl=Nj^S.rect(e-max(top[t],bot[t])-.09,-99,e-max(top[t],bot[t])-.03,99)
        if sl.is_empty() or not row: continue
        S_=sorted((c.bounds() for c in sl.decompose()),key=lambda q:q[1]); S_=S_ if isinstance(row[0],list) else [max(S_,key=lambda q:q[3]-q[1])]; L_=row if isinstance(row[0],list) else [row]; m_=(((.62 if post is None else post) if pl['post'] or post else 0.)+.3 if t=='B' else q_(.55,.72,.85,1.))+mg
        for seg,row in zip(S_,L_): seat_(j,an,t,e,list(row),seg[1]+m_,seg[3]-m_)
    waist=waist-union(cuts) if cuts else waist
    r.P=[p for p in r.P if not p.m.is_empty()]; look=lambda t:dict(col=np.clip(mainL*.56,0,1) if t=='B' else np.clip(mainL*tone,0,1),rough=.55 if t=='B' else .45,metal=.55 if t=='B' else .7); wedge=lambda ax:prism(union2([C([np.array(q,float)]) for q in(([(0,0),(99,-99),(99,99)],[(0,0),(-99,99),(-99,-99)]) if ax==0 else ([(0,0),(99,99),(-99,99)],[(0,0),(-99,-99),(99,-99)]))]),-3,99)
    if wall is not None: r.metal('들어간 벽',waist,(0,0,-4),col=k.rgb(wall) if isinstance(wall,str) else wall,b=.11,rough=.48,metal=.65)
    elif (T[0]=='B')==(T[1]=='B'): r.metal('들어간 벽',waist,(0,0,-4),b=.11,**look(T[0]))
    else: [r.metal('들어간 벽',waist^wedge(a_),(0,0,-4),b=.11,**look(T[a_])) for a_ in(0,1)]
    G_={}; ac=getattr(r,'ac',None); ac=SD.accent_col(r) if ac is None else ac; tm=r.name+'-team' in kit.reg
    for m,mt,bv in side: G_.setdefault((mt,bv),[]).append(m)
    for (mt,bv),L in G_.items():
        m=union(L)
        if mt=='accent' and tm: r.team('옆면 부속',m,(0,0,-3),b=bv); continue
        col,ro,me=(np.clip(mainL*.8,0,1),.45,.7) if mt=='foot' else (np.clip(mainL*.9,0,1),.45,.7) if mt=='post' else (ac,.45,.35) if mt=='accent' else (np.clip(mainL*.86,0,1),.42,.7) if mt=='self' else (np.array([int(SD.MAT[mt][0][i:i+2],16) for i in(0,2,4)])/255.,*SD.MAT[mt][1:]); r.add('받침' if mt=='foot' else '귀퉁이 기둥' if mt=='post' else '옆면 부속',m,col,(0,0,-6 if mt=='foot' else -3),bv,ro,me)
    zd=zs+un+1. if zd is None else zd; r.side=dict(zc=zs+un+.12 if zc is None else zc,O=O,zs=zs,ins=max(top[t] for t in T),N=N,up=up,zd=zd); r.body=(r.body^up)+(r.body^low); r.__dict__.pop('top',None)
def fin(r,body,zs,only=None,main=0,**kw):
    """옆면 설계, 팀 색 판, 남은 색 조각 판을 붙인다. 부속의 강조색은 원본의 색 조각 전체에서 얻고, 덧댈 색 조각은 only에서만 만든다(None이면 전부)"""
    k=r.k; r.body=body; r.o=k.o; r.T,r.g=(.3,.02) if k.W<=32 else (.42,.03); r.main=main; r.fam=k.fam; (skin1 if set(PLAN[r.name]['st'])-{'B'} else skin0)(r,zs,**kw); auto.teams(r)
    if only is not None: mask_fam(k,~only)
    auto.accents(r,k.fam,None)
def insul(y,x,z0,z1,r,n=5,top='copper',sg=12):
    """애자: 심에 끼운 둥근 갓 여러 장과 꼭지"""
    s=(z1-z0)/(n+.55); return [(cyl((x,y,z0),(x,y,z1-.12),r*.62,8),'dark',0),(union([cyl((x,y,z0+s*(i+.1)),(x,y,z0+s*(i+.1)+s*.62),r*(1-.05*i),sg) for i in range(n)]),'pale',0),(cyl((x,y,z1-s*.5),(x,y,z1),r*.5,8),top,0)]
def term(w,h,d,lite=False):
    """전력 단자: 바탕판 가운데의 둥근 접속구와 양옆의 애자(반쯤 벽에 박혀 있다)"""
    r=min(h*.34,w*.2); z=h*.5; q=min(.5,d*.8,w*.1); y=w/2-q-.28; L=[(bx(0,d*.26,-w/2,w/2,.04,h-.04),'dark',.07),(cyl((d*.2,0,z),(d*.86,0,z),r,18)-cyl((d*.42,0,z),(d*2,0,z),r*.72,18),'light',.05),(cyl((d*.3,0,z),(d*.6,0,z),r*.71,18)-cyl((d*.2,0,z),(d*2,0,z),r*.44,12),'accent',0),(cyl((d*.3,0,z),(d*.8,0,z),r*.22,8),'steel',0)]
    for s in(-1,1): L+=insul(s*y,d*.95-q,.12,h-.1,q,4 if h<5.6 else 5,sg=9) if lite else insul(s*y,d*.95-q,.12,h-.1,q)
    return L
def terml(w,h,d):
    """삼각형을 줄인 전력 단자"""
    return term(w,h,d,True)
SD.KIT.update(term=term,terml=terml)

plan("diode|B38p+|term|term")
@b('diode')
def diode(r):
    """바깥으로 내려가는 비탈과 안으로 내려가는 비탈이 마루에서 만나는 테두리. 어두운 바닥에는 화살표 층(-arrow)이 놓이므로 비워 둔다"""
    k,H=r.k,r.H; tl=oct_(16,14.2)^k.tile(EDGE); zf=H-1.2; out=block(tl,H,1.5,oct_(12.3,9.6)); well=loft(oct_(8.1,6.2),zf,oct_(11.7,9.),H+.01); body=out-well; rim=k.hexs('b0b9c0')
    r.metal('몸체',body,col=tint(k,rim),b=.14); r.metal('어두운 바닥',prism(oct_(8.2,6.3),zf-.6,zf+.02),(0,0,3),col='4a4b53',b=.03,rough=.6,metal=.4); fin(r,body,4.7,none(k),O=tl)

def chute(w,h,d):
    """물건이 드나드는 자리: 두꺼운 틀 속의 굴, 바닥의 굴림대 셋, 비스듬한 덮개"""
    t=min(.4,.13*w); a,b_=h*.2,h*.7; L=[(bx(0,d*.72,-w/2,w/2,0,h)-bx(d*.08,9,-w/2+t,w/2-t,a,b_),'mid',.08),(bx(0,d*.12,-w/2+t-.05,w/2-t+.05,a-.05,b_+.05),'black',0),(poly_y([(d*.5,b_+.42),(d*.98,b_+.1),(d*.98,b_-.12),(d*.5,b_+.02)],-w/2+t*.5,w/2-t*.5),'light',.04)]
    return L+[(cyl((x,-w/2+t-.03,a+.12),(x,w/2-t+.03,a+.12),.15,10),'steel',0) for x in(d*.24,d*.56)]
SD.KIT.update(chute=chute)
plan('duct-unloader|B36p+|chute|vent')
@b('duct-unloader')
def dunload(r):
    """네 비탈이 가운데 판으로 모이는 낮은 지붕과, 지붕 귀퉁이의 평평한 어깨에 하나씩 놓인 마름모 받침. 가운데는 색 판(-center)과 화살표(-arrow)가 놓이는 얕은 자리"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('989aa4','4a4b53')); r.mc=gl; tl=oct_(16,11.6)^k.tile(EDGE); zd=8.35; zp=H-.3; foot=oct_(15.32,5.8); roof=loft(foot,zd,oct_(9.,7.4),H)-prism(oct_(8,6.6),zp-.3,H+1); base=prism(tl,0,zd); body=base+roof
    r.metal('몸체',base-seat(foot,zd,.4),col=gl,b=.14); r.metal('네 비탈 지붕',roof,(0,0,3),col=gl,b=.14); r.metal('가운데 판',prism(oct_(7.95,6.55),zp-.6,zp),(0,0,6),col='6e7080',b=.04)
    for i in range(4): c=turn(pp((-16,11.7),(-16,10.2),(-13.6,7.6),(-12.8,7.6),(-7.6,12.8),(-7.6,13.6),(-10.2,16),(-11.7,16)),i)^S.grow(tl,-.05); u,v=DIAG[i]; r.metal('귀퉁이 받침',prism(c,zd-.3,zd+.55),(u*3,v*3,3),col='8a8c98',b=.13)
    fin(r,body,6.45,O=tl)

def dg(*P):
    """대각선(오른쪽 위) 방향의 점들: (가운데에서의 거리, 옆으로 벗어난 폭, 높이) → 좌표. 볼록 덩어리로 만든다"""
    q=math.sqrt(.5); return M.hull_points(np.array([((d-w)*q,(d+w)*q,z) for d,w,z in P],float))
def quad(c,i):
    """i번째 대각 방향(0 오른쪽 위부터 90도씩)의 사분면만"""
    return c^S.rect(0,0,99,99).rotate(90.*i)
@b('eruption-drill-top')
def edtop(r):
    """가운데 통에서 대각선으로 뻗어 내려가는 용마루 모양의 보 넷이 끝의 갈라진 발로 몸통 테두리를 딛는다. 보 사이마다 파란 결정이 받침쇠에 물려 통에 꽂혀 있다"""
    k,H=r.k,r.H; gray=k.cs(k.sym(k.al&(k.fam==0))); blue=k.fam>1; hub=oct_(14,10.6); zh=H-1.05; zr=lambda d:8.15-(d-4.)*.235; e=.52
    roof=dg(*[(d,s*6,zr(d)-6*e) for d in(3.,17.) for s in(-1,1)],*[(d,0,zr(d)) for d in(3.,17.)],*[(d,s*6,-1) for d in(3.,17.) for s in(-1,1)]); under=dg(*[(d,s*7,3.1) for d in(0.,11.3) for s in(-1,1)],*[(d,s*7,-1.) for d in(0.,12.9) for s in(-1,1)]); qg=quad(gray,0); arm=(prism(qg,0,20)^roof)-under-prism(S.grow(hub,-.3),-1,99)-(prism(qg-S.grow(qg,-.34),.75,2.5)^dg(*[(d,s*8,z) for d in(12.2,20.) for s in(-1,1) for z in(-1,4)]))
    for i in range(4): u,v=DIAG[(i+3)%4]; r.metal('보와 발',turn(arm,i),(u*4,v*4,0),b=.16)
    r.metal('가운데 통',loft(oct_(7,3.4),0,oct_(8.6,4.8),1.5)+loft(oct_(8.6,4.8),1.5,oct_(13,9.4),3.4)+prism(hub,3.4,zh-.35)+loft(hub,zh-.35,S.grow(hub,-.3),zh),(0,0,2),col='6e7080',b=.12)
    cry=lambda P,z:[(x/4,y/4,z) for x,y in P]; top=[(-9,28.5,None),(-1.5,36,None),(1.5,36,None),(9,28.5,None),(9,22.5,None),(0,13.5,None),(-9,22.5,None)]; zc=lambda y:H-(y-10)/26*2.5; pl=lambda y:zc(y)-.22
    gem=M.hull_points(np.array([(x/4,y/4,pl(y)) for x,y,_ in top]+[(x/4*.98,y/4,pl(y)-.75) for x,y,_ in top]+[(x/4,y/4,4.3) for x,y in((-4.5,22),(4.5,22),(4.5,12),(-4.5,12))])); chev=pp((-9,17.5),(-1.5,10),(1.5,10),(9,17.5),(9,23.8),(0,14.8),(-9,23.8)); hold=prism(chev,5.6,20)^M.hull_points(np.array([(x,y/4,z) for x in(-3,3) for y,z in((4,-1),(4,zc(10)),(10,zc(10)),(40,zc(40)),(40,-1))]))
    for i in range(4): u,v=SIDE[i]; r.paint('파란 결정',turn(gem-chev_(chev),i),k.mid('6468c8','d0efff'),(u*4,v*4,4),b=.2,rough=.25,metal=.25); r.paint('결정 받침쇠',turn(hold,i),'8ca8e8',(u*3,v*3,7),b=.16)
def chev_(c): return prism(S.grow(c,-.12),-1,99)

def ring4(*P):
    """위쪽 변의 점들(가운데가 0,0인 픽셀, 왼쪽에서 오른쪽)을 네 번 돌려 만든 윤곽"""
    L=[]; Q_=list(P)
    for i in range(4): L+=Q_; Q_=[(y,-x) for x,y in Q_]
    return pp(*L)
def above(y0,z0,y1,z1,w=9.,top=40.):
    """위쪽 변에서 (y0,z0)과 (y1,z1)을 지나는 기운 면의 위쪽 공간. 비탈진 홈을 파거나 윗면을 비스듬히 자를 때 쓴다"""
    return M.hull_points(np.array([(x,y,z) for x in(-w,w) for y,z in((y0,z0),(y1,z1),(y0,top),(y1,top))]))
def drape(body,c,t,z0=0.):
    """몸체의 겉을 두께 t로 타고 넘는 조각. 속은 몸체 안까지 차 있어 틈이 없다"""
    x0,y0,x1,y1=c.bounds(); m=t+.4; return S.thick(body^prism(S.rect(x0-m,y0-m,x1+m,y1+m),-1,99),t)^prism(c,z0,99)
def octy(w,h,c,x0,x1,z=0.):
    """벽에 붙는 팔각 판: 폭 w, 높이 h, 귀퉁이 깎기 c"""
    return poly_x([(-w/2+c,z),(w/2-c,z),(w/2,z+c),(w/2,z+h-c),(w/2-c,z+h),(-w/2+c,z+h),(-w/2,z+h-c),(-w/2,z+c)],x0,x1)
def slab(w,h,d):
    """방벽의 장갑판: 귀퉁이를 깎은 두꺼운 판과 그 위의 솟은 판, 네 귀의 볼트"""
    c=min(w,h)*.2; g=min(w,h)*.17; L=[(octy(w,h-.1,c,0,d*.6,.05),'self',.1),(octy(w-2*g,h-.1-2*g,c*.8,0,d*.95,.05+g),'self',.12)]
    return L+[(cyl((d*.5,y*(w/2-c*.62),z),(d*.78,y*(w/2-c*.62),z),.15,6),'steel',0) for y in(-1,1) for z in(.05+c*.75,h-.05-c*.75)]
def srib(w,h,d):
    """몸체와 같은 색의 버팀벽"""
    return [(poly_y([(0,0),(d*.92,0),(d*.92,h*.09),(d*.6,h*.15),(d*.6,h*.85),(d*.92,h*.91),(d*.92,h),(0,h)],-.3,.3),'self',.06)]
SD.KIT.update(slab=slab,srib=srib)
plan('carbide-wall-large|B34p+|srib1 slab4 srib1 slab4 srib1|srib1 slab4 srib1 slab4 srib1')
@b('carbide-wall-large')
def carbwl(r):
    """바깥 비탈 위의 물결 고리 단, 거기서 다시 올라간 별 모양 단, 그 가운데의 밝은 팔각 판"""
    k,H=r.k,r.H; z2=H-.42; z1=H-1.95; ze=H-3.3; tl=k.tile(EDGE)-auto.corner(k,EDGE,.5); ro=ring4((-15.5,28),(-4.5,28),(0,23.5),(4.5,28),(15.5,28)); ri=ring4((-9.5,24),(-4.5,19),(4.5,19),(9.5,24)); st=ring4((-9.5,16),(-5.5,12),(5.5,12),(9.5,16)); k.fam=np.where(k.fam>=0,0,-1); sl=k.hexs('c8a5c8','50477b')
    base=prism(tl,0,ze)+loft(tl,ze,ro,z1)-prism(S.grow(ri,.02),z1-.42,99); hill=loft(S.grow(ri,-.12),z1-.44,st,z2); col=tint(k,k.hexs('88769a')); r.metal('몸체',base,col=col,b=.2); r.metal('안쪽 비탈',hill,(0,0,5),col=tint(k,sl),b=.14); r.metal('물결 고리',plate(ro-ri,z1-.5,z1+.34,.1),(0,0,3),col=col,b=.05); r.metal('별 모양 판',plate(st,z2-.3,z2+.02,.1),(0,0,8),col=col,b=.05); r.metal('가운데 팔각 판',plate(oct_(8,3.6),z2-.2,H,.14),(0,0,12),col='c8a5c8',b=.05)
    fin(r,base+hill,ze-1.1,O=tl)

plan('coal-centrifuge|B34p|vent fan vent|pipes slot pipes')
@b('coal-centrifuge')
def coalc(r):
    """팔각 테두리 안의 골 속에 도는 통이 서 있고, 네 변의 연두 띠가 테두리를 넘어 골을 지나 통의 지붕까지 문다"""
    k,H=r.k,r.H; tl=k.tile(EDGE)-auto.corner(k,EDGE,.4); ze,zr,zv=5.2,6.35,3.7; ro,ri,va=oct_(28,18.5),oct_(24,10.5),oct_(16.4,8.7); dr,li=oct_(14.2,7.5),pp((0,6.2),(6.2,0),(0,-6.2),(-6.2,0))
    well=loft(va,zv,ri,zr+.01)+prism(va,zv-.01,zv+.02); base=prism(tl,0,ze)+loft(tl,ze,ro,zr)-well; drum=loft(va,zv-.05,dr,6.3)+loft(dr,6.3,li,H-.32); body=base+drum; band=pp((-8,33),(-2.6,33),(0,29.6),(2.6,33),(8,33),(8,28),(5,24.2),(8,20.4),(8,14.6),(2.6,9),(-2.6,9),(-8,14.6),(-8,20.4),(-5,24.2),(-8,28))^tl; gr=k.fam>1
    r.metal('몸체',base,b=.18); r.metal('도는 통',drum,(0,0,5),b=.16); r.metal('통 꼭지',plate(pp((0,5.4),(5.4,0),(0,-5.4),(-5.4,0)),H-.6,H,.1),(0,0,9),col='b0b9c0',b=.05)
    s=drape(body,band,.36,1.); cl=drape(body,pp((-8.6,28.2),(-5.4,24),(5.4,24),(8.6,28.2)),.55,zr-1.)
    r.ac=tint(k,gr); fin(r,body,3.6,none(k),O=tl)
    lim=prism(S.grow(tl,-.02),ze-.22,99)
    for i in range(4): u,v=SIDE[i]; r.paint('연두 띠',turn(s^lim,i),tint(k,gr),(u*4,v*4,4),b=.12); r.paint('띠 죔쇠',turn(cl,i),'cbd87e',(u*4,v*4,7),b=.1)

plan('junction|B34p+|chute|chute')
@b('junction')
def junc(r):
    """물건이 십자로 엇갈려 지나가는 낮은 상자. 어두운 골 속의 낮은 덮개, 골을 두르는 네 변의 막대와 귀퉁이 쇠, 귀퉁이마다 단추 하나"""
    k,H=r.k,r.H; tl=oct_(16,12.2)^k.tile(EDGE); moat=oct_(12,7.7); zm,zb=4.35,4.95; body=prism(tl,0,zb)-prism(moat,zm,99); r.metal('몸체',body,col='6e7080',b=.14); r.metal('어두운 골',prism(S.grow(moat,.1),zm-.5,zm+.02),(0,0,2),col='4a4b53',b=.03,rough=.65,metal=.35)
    lid=prism(oct_(8,4.6),zm-.1,H-1.15)+loft(oct_(8,4.6),H-1.15,oct_(5,2.9),H); r.metal('가운데 덮개',lid,(0,0,6),b=.12)
    for i in range(4):
        u,v=SIDE[i]; r.metal('변 막대',turn(prism(S.rect(-1.98,3.02,1.98,4)^tl,zb,zb+.62),i),(u*3,v*3,3),col='6e7080',b=.13); u,v=DIAG[i]; c=turn(pp((-8,16),(-8,11.8),(-11.8,8),(-16,8),(-16,12.2),(-12.2,16)),i)^tl; r.metal('귀퉁이 쇠',prism(c,zb,zb+1.05),(u*3,v*3,4),b=.15); r.metal('단추',turn(prism(pp((-7.6,10.9),(-5.1,8.4),(-8.4,5.1),(-10.9,7.6)),zm-.1,zb+.62),i),(u*2,v*2,6),col='6e7080',b=.13)
    fin(r,body,3.75,O=tl,hf=.8)

def lames(w,h,d):
    """비늘처럼 겹쳐 내려오는 장갑판 세 장: 아래로 갈수록 밖으로 나오고, 판마다 아래 가장자리에 대갈못이 박힌다"""
    n=3; s=(h-.1)/n; L=[]; m=max(int(w/1.5),2)
    for i in range(n): z=.05+s*i; L.append((poly_y([(0,z),(d*.88,z),(d*.88,z+.3),(d*.7,z+s+.02),(0,z+s+.02)],-w/2,w/2),'self',.07)); L+=[(cyl((d*.8,y,z+.34),(d*.95,y,z+.34),.12,6),'steel',0) for y in np.linspace(-w/2+.4,w/2-.4,m)]
    return L
SD.KIT.update(lames=lames)
plan('copper-wall-large|B32p+|srib1 lames4 srib1 lames4 srib1|srib1 lames4 srib1 lames4 srib1')
@b('copper-wall-large')
def copwl(r):
    """테두리 단에서 솟은 비탈 판, 그 위의 별 모양 단과 X자 쇠. 귀퉁이마다 밝은 판이 비탈에 낮게 물려 있다. 바깥 비탈은 변의 가운데에만 있다"""
    k,H=r.k,r.H; k.fam=np.where(k.fam>=0,0,-1); mid,lit='b18768','c8a58f'; zf,zs,e=H-1.75,H-.55,k.W/8-EDGE; tl=k.tile(EDGE)-auto.corner(k,EDGE,.45); star=ring4((-12,20),(-9.5,20),(-5.5,16),(5.5,16),(9.5,20),(12,20),(12,15.5),(15.5,12))
    cut=union(around(M.hull_points(np.array([(x*s,y,z) for s in(-1,1) for x,y,z in((6.45,e+.3,zf-.85-.3*1.02),(5.35,7.,zf),(6.45,e+.3,zf+1.),(5.35,7.,zf+1.))])))); base=prism(tl,0,zf)-cut; hill=loft(oct_(24,20.5),zf,oct_(16,12.),zs-.12); col=tint(k,k.hexs(mid)); cor=[turn(pp((-24,20.5),(-20.5,24),(-12,24),(-12,15.5),(-15.5,12),(-24,12)),i)-S.grow(star,.02) for i in range(4)]; r.metal('몸체',base-seat(oct_(24,20.5),zf),col=col,b=.18); r.metal('비탈 판',hill-prism(S.grow(union2(cor),.03),zf-1,99),(0,0,3),col=k.mid(lit,'8f665b'),b=.14)
    for i in range(4): u,v=DIAG[i]; r.metal('귀퉁이 판',prism(cor[i],zf-.3,zf+.6),(u*3,v*3,4),col=lit,b=.16)
    r.metal('별 모양 단',prism(star,zf-.2,zs),(0,0,6),col=col,b=.14); x=ring4((-12,5.5),(-12,7.7),(-10.8,10.8),(-7.7,12),(-5.5,12),(-1.5,8),(1.5,8),(5.5,12),(7.7,12),(10.8,10.8)); r.metal('X자 쇠',prism(x,zs-.2,H),(0,0,10),col=lit,b=.15); fin(r,base+hill,zf-1.75,O=tl)

def pilled(w,h,d):
    """귀퉁이를 깎은 장갑판에 비스듬한 밝은 쇠 네 개가 박힌 것(윗면의 무늬와 같은 짜임)"""
    c=min(w,h)*.2; L=[(octy(w,h-.1,c,0,d*.62,.05),'self',.11),(octy(w*.46,h*.46,c*.55,0,d*.95,h*.27),'self',.12)]
    for y in(-1,1):
        for z in(-1,1): L.append((bx(d*.5,d*.8,-.42,.42,-.17,.17).rotate((45.*y*z*-1,0,0)).translate((0,y*(w/2-c*1.02),h*.5+z*(h*.5-c*1.02))),'accent',.05))
    return L
SD.KIT.update(pilled=pilled)
plan('beryllium-wall-large|B34p+|srib1 pilled4 srib1 pilled4 srib1|srib1 pilled4 srib1 pilled4 srib1')

def corner_band(a,b_,e):
    """왼쪽 위 귀퉁이를 비스듬히 가로지르는 띠의 윤곽: 가운데에서 잰 |x|+|y|가 a에서 b_까지, 칸 끝 e(모두 픽셀)"""
    return pp((-e,a-e),(-e,min(b_-e,e)),(-min(b_-e,e),e),(-(a-e),e))
plan('door|B34p+|gate|gate','door-large|B32p+|gate|gate')
@b('door')
def door1(r):
    """비탈 지붕 위의 팔각 고리와 그 안의 밝은 팔각 문판. 귀퉁이마다 어두운 띠가 비탈을 가로질러 문다"""
    k,H=r.k,r.H; tl=k.tile(EDGE)-auto.corner(k,EDGE,.4); z1=H-.62; ze=H-1.85; ring=oct_(12,5.6); base=prism(tl,0,ze)+loft(tl,ze,ring,z1); g=k.hexs('b1c6d1','75788e')&~k.box(8,8,24,24); r.metal('몸체',base,col=tint(k,g),b=.16); r.metal('팔각 고리',plate(oct_(11.7,5.4)-oct_(8.3,3.7),z1-.2,z1+.3,.08),(0,0,4),col='9a9fb4',b=.05); r.metal('문판',plate(oct_(7.9,3.5),z1-.2,H,.12),(0,0,7),col='b1c6d1',b=.05)
    s=drape(base,corner_band(21.4,26.6,15.4)^S.grow(tl,-.02),.3,ze-.12)
    for i in range(4): u,v=DIAG[i]; r.add('귀퉁이 띠',turn(s,i),'565354',(u*3,v*3,3),b=.09,rough=.55,metal=.4)
    fin(r,base,ze-1.05,none(k),O=tl)
@b('door-large')
def door2(r):
    """세 단으로 솟는 문: 팔각 테 단, 네 변 가운데가 들어간 고리 단, 가운데 판. 귀퉁이마다 어두운 띠가 비탈을 가로질러 문다"""
    k,H=r.k,r.H; tl=k.tile(EDGE)-auto.corner(k,EDGE,.5); ze,z1,z2=H-3.75,H-2.45,H-1.05; mid='9a9fb4'; sl=tint(k,k.hexs('b1c6d1','75788e')); base=prism(tl,0,ze)+loft(tl,ze,oct_(28,17.5),z1); r2=ring4((-9.5,19),(-7.5,19),(-4.5,16),(4.5,16),(7.5,19),(9.5,19))
    n2=prism(pp((-4.4,16),(4.4,16),(7.4,19),(7.4,25),(-7.4,25),(-7.4,19)),0,40)^above(4.,z2,6.,z1-.02); hill=loft(oct_(24,14.5),z1,oct_(19,9.6),z2)-union(around(n2)); cap=loft(oct_(12,7.5),z2,oct_(8,4.6),H)
    r.metal('몸체',base-seat(oct_(24,14.5),z1),col=sl,b=.18); r.metal('팔각 테',plate(oct_(27.8,17.4)-oct_(24.2,14.6),z1-.3,z1+.26,.08),(0,0,3),col=mid,b=.05); r.metal('안쪽 비탈',hill-seat(oct_(12,7.5),z2),(0,0,5),col=sl,b=.14); r.metal('네 귀 고리',plate((r2-oct_(12.3,7.6))^S.grow(r2,-.05),z2-.3,z2+.24,.08),(0,0,8),col=mid,b=.05); r.metal('가운데 판',cap,(0,0,12),col=sl,b=.14); r.metal('판 윗면',plate(oct_(7.6,4.4),H-.2,H+.0),(0,0,14),col=mid,b=.03) if False else None
    s=drape(base,corner_band(45.4,54.6,31.3)^S.grow(tl,-.02),.42,ze-.15)
    for i in range(4): u,v=DIAG[i]; r.add('귀퉁이 띠',turn(s,i),'565354',(u*3,v*3,3),b=.12,rough=.55,metal=.4)
    fin(r,base+hill+cap,ze-1.2,none(k),O=tl)

plan('graphite-press|B34p+|jack|chute3 srib1 chute3')
@b('graphite-press')
def gpress(r):
    """낮은 뿔대 꼭대기가 네모나게 파인 누름 틀이고, 그 속에서 뾰족한 누름 머리가 솟는다. 뿔대의 네 비탈에는 홈이 하나씩 파여 있고, 테두리에는 변마다 검은 완충 쇠 셋이 물려 있다"""
    k,H=r.k,r.H; tl=k.tile(EDGE)-auto.corner(k,EDGE,.6); ze,z1,zr,zp=8.15,9.35,12.35,9.9; zn=9.55; base=prism(tl,0,ze)+loft(tl,ze,oct_(28,22.6),z1); pit=loft(oct_(8,5.),zp,oct_(16,12.6),zr+.02); niche=prism(S.rect(-1.,4.36,1.,6.1),zn,40); hill=loft(oct_(24,18.6),z1,oct_(17.3,13.6),zr)-pit-union(around(niche)); head=loft(oct_(8.2,5.1),zp-.05,disc(0,0,.68,16),H)
    r.metal('몸체',base-seat(oct_(24,18.6),z1),b=.2); r.metal('누름 틀',hill,(0,0,4),b=.16); r.metal('누름 머리',head,(0,0,12),b=.14); br=M.hull_points(np.array([(x,y,z) for x in(-.98,.98) for y,z in((5.02,zn),(6.4,zn+.12),(6.4,z1-.5),(5.02,z1-.5))])); body=base+hill
    for i in range(4): u,v=SIDE[i]; r.metal('받침 쐐기',turn(br,i),(u*2,v*2,6),col='6e7080',b=.1); r.metal('홈 바닥',turn(prism(S.rect(-1.,4.38,1.,5.04),zn-.5,zn+.02),i),(u,v,3),b=.02)
    cap_=lambda x:S.C([np.array([(x/4+math.cos(t),7.+math.sin(t)) for t in np.linspace(math.pi,2*math.pi,9)]+[(x/4+1.,8.2),(x/4-1.,8.2)])])^S.grow(tl,-.02); st=[drape(base+(br if x==0 else M()),cap_(x),.45,ze-.15) for x in(-12,0,12)]
    for i in range(4):
        u,v=SIDE[i]
        for m in st: r.add('검은 완충 쇠',turn(m,i),'515151',(u*4,v*4,2),b=.13,rough=.6,metal=.3)
    fin(r,body,ze-1.2,none(k),O=tl)

def flange(w,h,d):
    """관 이음: 볼트로 죈 둥근 플랜지와 목이 있는 관 구멍, 위아래의 받침쇠"""
    r=min(w*.36,h*.34); z=h*.5; L=[(octy(min(w,h*1.05),h-.12,.3,0,d*.3,.06),'mid',.07),(cyl((d*.2,0,z),(d*.62,0,z),r,18),'light',.06),(cyl((d*.5,0,z),(d*.98,0,z),r*.72,16)-cyl((d*.55,0,z),(d*2,0,z),r*.52,16),'light',.05),(cyl((d*.5,0,z),(d*.66,0,z),r*.55,16),'black',0)]
    return L+[(cyl((d*.6,r*.86*math.cos(a),z+r*.86*math.sin(a)),(d*.74,r*.86*math.cos(a),z+r*.86*math.sin(a)),.1,6),'steel',0) for a in np.arange(6)*math.pi/3]
SD.KIT.update(flange=flange)
def seat2(c,hole,z,d=.3):
    """위에 얹히는 부품에 가려질 자리를 덜어 낸다. 뚫린 창 둘레는 남겨 창 안에서 틈이 보이지 않게 한다"""
    return prism(S.grow(c,-d)-S.grow(hole,.5),z-.6,z+.6)
def bott(w,h,d):
    """세워 놓은 가스통: 양 끝이 좁아지는 몸통과 죔쇠 띠, 꼭지"""
    r=min(d*.48,.6); n=max(min(int(w/(r*2.4)),4),1); s=w/n; R=[(math.cos(a),math.sin(a)) for a in np.arange(10)*math.pi/5]; L=[(bx(0,d*.8,-w/2,w/2,0,h*.09),'dark',.04)]
    for i in range(n): y=-w/2+s*(i+.5); L+=[(M.hull_points(np.array([(d*.5+r*q*a,y+r*q*b_,z) for a,b_ in R for q,z in((.62,h*.05),(1.,h*.14),(1.,h*.8),(.45,h*.92))])),'light',0),(cyl((d*.5,y,h*.9),(d*.5,y,h),r*.34,6),'steel',0)]
    return L+[(bx(0,d*.99,-w/2+.02,w/2-.02,h*.52,h*.52+.24),'dark',.04)]
def pipeb(w,h,d):
    """세로 배관: 양 끝의 굵은 이음과 가운데 죔쇠"""
    r=min(d*.4,.44); n=max(min(int(w/(r*2.7)),5),1); s=w/n; L=[]
    for i in range(n): y=-w/2+s*(i+.5); L+=[(cyl((d*.5,y,-.05),(d*.5,y,h+.05),r,10),'light',0),(cyl((d*.5,y,0),(d*.5,y,.32),r*1.3,8)+cyl((d*.5,y,h-.32),(d*.5,y,h),r*1.3,8),'mid',0)]
    return L+[(bx(0,d*.95,-w/2+.05,w/2-.05,h*.5-.15,h*.5+.15),'dark',.04)]
def hotv(w,h,d):
    """열 배출구: 두꺼운 틀 속에서 달아오른 바닥이 가로 살 사이로 보인다"""
    n=max(int((h-.7)/.95),2); s=(h-.7)/n; L=[(SD.frame(w,h,d*.9,.36),'dark',.1),(bx(0,d*.16,-w/2+.3,w/2-.3,.3,h-.3),'glow',0)]
    return L+[(poly_y([(d*.22,.35+s*(i+.5)+.16),(d*.7,.35+s*(i+.5)-.02),(d*.7,.35+s*(i+.5)-.2),(d*.22,.35+s*(i+.5)-.06)],-w/2+.3,w/2-.3),'dark',0) for i in range(n)]
SD.KIT.update(bott=bott,pipeb=pipeb,hotv=hotv)
plan('liquid-router|B34p+|flange|flange')
@b('liquid-router')
def lrouter(r):
    """바깥 비탈과 안쪽 비탈이 마루에서 만나는 낮은 고리 뚜껑과 유리창. 네 벽마다 관 이음이 하나씩 있다"""
    k,H=r.k,r.H; tl=oct_(16,14.2)^k.tile(EDGE); hol=oct_(8,5.6); body=block(tl,H,1.3,oct_(12.3,9.8))-loft(hol,H-.85,oct_(11.6,9.1),H+.01)-prism(hol,-1,99); r.metal('몸체',body,col=tint(k,k.al&(k.fam==0)),b=.14); r.metal('창 테',(prism(S.grow(hol,.24),H-1.5,H-.62)-prism(hol,-1,99))^prism(oct_(12,9.4),0,99),(0,0,4),col='b0b9c0',b=.07); r.glass=True; win(r,H-1.35); fin(r,body,5.35,none(k),O=tl)

plan('heat-redirector|B30p+|stack2 hotv2 stack2|stack2 hotv2 stack2')
@b('heat-redirector')
def heatre(r):
    """가운데로 갈수록 가팔라지는 네모 지붕 위에 뼈 모양의 방열 갈비 여덟 개가 눕고, 가운데 돔을 주황 열판 여덟 개가 문다. 네 변의 주황 판 밑에는 열이 드나드는 틈이 있다"""
    k,H=r.k,r.H; tl=k.tile(EDGE)-auto.corner(k,EDGE,.55); ze,z1=8.7,12.9; mid=pp((-3,20),(3,20),(20,3),(20,-3),(3,-20),(-3,-20),(-20,-3),(-20,3)); shoulder=oct_(20,11.5); top=oct_(11,3.2); roof=prism(tl,0,ze)+loft(tl,ze,shoulder,z1); dome=loft(shoulder,z1,top,H-.45); body=roof+dome; gr=k.sym(k.hexs('6e7080')); org=k.sym(k.fam>1); col=tint(k,k.hexs('989aa4','4a4b53'))
    r.metal('지붕',roof-seat(shoulder,z1),col=col,b=.2); r.metal('가운데 돔',dome,(0,0,5),col=col,b=.18); r.metal('꼭대기 판',plate(pp((0,10.4),(10.4,0),(0,-10.4),(-10.4,0)),H-.8,H,.14),(0,0,10),col='6e7080',b=.06)
    for q,_ in auto.mates(k,[w for w in k.comps(gr,100) if not w[k.H//2,k.W//2]]):
        c=k.cs(q)^S.grow(tl,-.1); m=drape(body,c,.62,2.); m=m-S.thick(M(),0) if False else m
        for w,j,f in [t for t in _]: s=m.mirror((1,0,0)) if f else m; x,y=S.centre(k.cs(w)); r.metal('방열 갈비',turn(s,j),(x*.4,y*.4,4),col='7d8090',b=.18)
    for q,_ in auto.mates(k,k.comps(org,30)):
        c=k.cs(q)^S.grow(tl,-.02); edge=q[:2].any() or q[-2:].any() or q[:,:2].any() or q[:,-2:].any(); m=drape(body,c,.45 if edge else .8,ze-.15 if edge else 5.)
        for w,j,f in _: s=m.mirror((1,0,0)) if f else m; x,y=S.centre(k.cs(w)); r.paint('가장자리 열판' if edge else '열판',turn(s,j),k.mid('fdb380','bc5452'),(x*.5,y*.5,5),b=.14)
    fin(r,body,ze-1.35,none(k),O=tl)

plan('electrolyzer|B32p+|bott2 flange2 bott2|pipeb2 term2 pipeb2')
@b('electrolyzer')
def elyz0(r):
    """두 단으로 오르는 팔각 몸통 가운데의 얕은 십자 물창. 물창 네 귀퉁이에 낮은 초록 전극이 하나씩 서고, 네 변에는 비스듬히 누운 말굽 모양의 유체 출구가 물창 끝까지 이어진다"""
    k,H=r.k,r.H; tl=oct_(48,39.4)^k.tile(EDGE); ze,z1,zp,zw=8.9,10.6,13.1,12.1; gm,gl='6e7080',tint(k,k.hexs('989aa4','4a4b53')); green=tint(k,k.hexs('92dd7e','3a5651')); q90=lambda *P:ring4(*P)
    wn=ring4((-4,11.5),(-4,21.5),(0,25.5),(4,21.5),(4,11.5)); fo=ring4((-9,15.5),(-9,27),(9,27),(9,15.5)); step=oct_(34,24.6); plat=oct_(27,18.4); hole=prism(wn,-1,99)
    base=prism(tl,0,ze)+loft(tl,ze,oct_(41.5,31.8),z1); hill=loft(step,z1,plat,zp); fun=loft(wn,zw,fo^S.grow(plat,-.02),zp+.01); body=(base+hill)-hole-fun
    r.metal('몸체',base-hole-seat2(step,wn,z1),col=gl,b=.2); r.metal('윗단',hill-hole-fun,(0,0,4),col=gl,b=.16)
    band=pp((12.5,37),(16.5,41),(31.5,41),(41,31.5),(41,16.5),(37,12.5),(34.3,15.5),(34.3,24.6),(24.6,34.3),(15.5,34.3)); shoe=pp((-11,28.5),(-11,42.5),(-5.5,48),(5.5,48),(11,42.5),(11,28.5),(4.4,21.9),(0,26.2),(-4.4,21.9))^S.grow(tl,-.02); ey=pp((0,43.5),(5,38.5),(5,34),(1.5,30.5),(-1.5,30.5),(-5,34),(-5,38.5)); zt=lambda y:zp+.75-(y/4-6.7)*.78
    ramp=M.hull_points(np.array([(x,y,z) for x in(-3,3) for y,z in((5.4,zw+.1),(6.7,zp+.75),(12.2,zt(48.8)),(12.2,ze-.12),(5.4,ze-.12))])); sh=(prism(shoe,ze-.12,99)^ramp)-prism(ey,-1,99)-hole; knob=prism(S.grow(ey,.05),z1-.5,99)^M.hull_points(np.array([(x,y,z) for x in(-3,3) for y,z in((7.,z1+1.35),(11.5,z1+.15),(11.5,z1-.5),(7.,z1-.5))]))
    for i in range(4):
        u,v=SIDE[i]; r.paint('유체 출구',turn(sh,i),green,(u*5,v*5,4),b=.16); r.metal('출구 꼭지',turn(knob,i),(u*5,v*5,2),col=gm,b=.1); u,v=DIAG[(i+3)%4]; r.metal('테두리 띠',turn(plate(band,z1-.3,z1+.4,.08),i),(u*3,v*3,3),col=gm,b=.1)
        at=lambda c:turn(c.translate((4.25,4.25)),i); r.metal('전극 받침',prism(at(oct_(8.4,4.6)),zp-.6,zp+.75)-turn(prism(pp((3.9,30),(3.9,3.9),(30,3.9),(0,0)),-1,99),0)*0 if False else prism(at(oct_(8.2,4.4)),zp-.6,zp+.85)-hole-prism(fo,-1,zp-.2),(u*3,v*3,6),col=gm,b=.16); r.paint('전극',loft(at(oct_(5.6,2.9)),zp+.8,at(oct_(3.4,1.7)),H),k.mid('92dd7e','3a5651'),(u*3,v*3,10),b=.16)
        pl=turn(pp((4.3,12.),(4.3,15.5),(9,20.3),(9,15.5),(15.5,9),(20.3,9),(15.5,4.3),(12.,4.3)),i); m=drape(body,pl,.4,zw-.6)-prism(at(oct_(8.2,4.4)),-1,99)-hole; r.paint('물창 귀퉁이 판',m,'3a8f64',(u*2,v*2,8),b=.1)
    r.ac=green; r.glass=True; win(r,zw-.45); fin(r,body,ze-1.35,none(k),O=tl)

def side_cut(P,w=40.):
    """(y,z) 단면을 x 방향으로 길게 뽑은 덩어리. 위쪽 변의 팔이나 날의 옆모습을 깎을 때 쓴다"""
    c=C([np.array(P,float)]); c=c if c.area()>0 else C([np.array(P[::-1],float)]); return M.extrude(c,2*w).transform(np.array([[0,0,1,-w],[1,0,0,0],[0,1,0,0]],float))
@b('blast-drill-rotator')
def bdrot(r):
    """민 팔각 축에서 뻗은 네 날개. 목은 바깥으로 내려가고 머리는 바깥으로 갈수록 솟으며, 머리 바깥면은 아래로 갈수록 안으로 들어가는 깎는 날. 목과 머리가 만나는 골에 도드라진 돌기가 박힌다"""
    k,H=r.k,r.H; hub=oct_(16,9.6); r.metal('축',loft(oct_(13.2,7.6),0,hub,1.7)+prism(hub,1.7,H),(0,0,2),b=.26)
    out=pp((-8,12),(-8,20.4),(-12,24.4),(-12,28.4),(-16,32.4),(-16,39.6),(-14.6,41.8),(-11.8,44),(11.8,44),(14.6,41.8),(16,39.6),(16,32.4),(12,28.4),(12,24.4),(8,20.4),(8,12)); body=loft(S.grow(out,-.55),0,out,1.5)+prism(out,1.5,9)
    pro=side_cut([(3.,3.2),(4.,3.02),(7.02,1.85),(10.25,3.72),(10.62,3.72),(11.,3.35),(10.72,1.5),(9.85,0.),(8.35,0.),(7.55,.62),(5.6,.72),(3.,.45)]); arm=(body^pro)-prism(S.grow(hub,-.25),-1,99); nub=pp((-3.6,32),(-6.5,29),(-1.6,24),(1.6,24),(6.5,29),(3.6,32)); nu=loft(S.grow(nub,.12),1.4,nub,2.35)+loft(nub,2.35,S.grow(nub,-.3),2.8)
    for i in range(4): u,v=SIDE[i]; r.metal('깎는 날개',turn(arm,i),(u*3,v*3,0),b=.15); r.metal('돌기',turn(nu,i),(u*3,v*3,2),col='b0b9c0',b=.07)

@b('cultivator-top')
def culttop(r):
    """유리 지붕의 팔각 테를 네 팔이 떠받친다. 팔은 물통 테두리에 걸치는 레일 두 줄과 그 끝을 묶는 보라 이음쇠, 안쪽의 삼각 덧판"""
    k,H=r.k,r.H; ring,gl=oct_(20.4,11.6),oct_(16,8.4); r.metal('유리 테',(prism(ring,H-1.75,H-.75)+loft(ring,H-.75,S.grow(gl,.42),H))-prism(gl,-1,99),(0,0,4),b=.14)
    rail=side_cut([(4.55,H-.62),(5.15,H-.8),(6.85,4.05),(7.25,3.72),(7.9,2.95),(7.9,2.05),(7.1,2.75),(6.8,2.7),(6.8,0.),(6.1,0.),(6.1,2.8),(5.1,3.55),(4.55,3.65)]); bars=(prism(S.rect(2.,4.4,2.95,7.9)+S.rect(-2.95,4.4,-2.,7.9),-1,99)^rail)-prism(ring,-1,99)
    gus=prism(pp((3.9,18),(3.9,24.6),(8.1,28.6),(8.1,18))+pp((-3.9,18),(-3.9,24.6),(-8.1,28.6),(-8.1,18)),-1,99)^side_cut([(4.4,H-1.05),(5.15,H-1.12),(7.2,3.85),(7.2,3.2),(5.15,3.75),(4.4,3.75)]); gus=gus-prism(ring,-1,99)
    pur=M.hull_points(np.array([(x*s,y,z) for s in(-1,1) for x,y,z in((.9,6.05,3.0),(.9,6.05,4.25),(1.92,7.02,4.25),(1.92,7.02,3.0),(1.98,7.05,4.2),(1.98,7.88,3.2),(1.98,7.88,2.1),(1.98,7.05,2.8))]))
    for i in range(4): u,v=SIDE[i]; r.metal('레일',turn(bars,i),(u*3,v*3,0),b=.12); r.metal('삼각 덧판',turn(gus,i),(u*2,v*2,1),col='6e7080',b=.05); r.paint('보라 이음쇠',turn(pur,i),tint(k,k.fam>1),(u*4,v*4,3),b=.13)

plan('blast-mixer|B34p+|pipeb2 chute3 pipeb2|bott2 srib1 bott2')
@b('blast-mixer')
def bmixer(r):
    """섞는 통이 든 팔각 우물. 테두리 귀퉁이마다 X자 판이 비탈에 박혀 있고, 네 변의 주황 갈래 쇠가 테두리를 넘어 우물 안까지 문다. 통에는 주황 덧쇠 넷"""
    k,H=r.k,r.H; tl=k.tile(EDGE)-auto.corner(k,EDGE,.45); ze,zr,zv=6.35,7.85,4.1; rim=oct_(22,10.4); col=tint(k,k.hexs('6e7080','b0b9c0')); well=loft(oct_(16.8,8.),zv,oct_(21.6,10.2),zr+.01); base=(prism(tl,0,ze)+loft(tl,ze,rim,zr))-well; va,dr=oct_(16.4,7.9),oct_(13.4,6.6); drum=loft(va,zv-.05,dr,6.5)+loft(dr,6.5,pp((0,7.4),(7.4,0),(0,-7.4),(-7.4,0)),H-.35); body=base+drum
    r.metal('몸체',base,col=col,b=.18); r.metal('섞는 통',drum,(0,0,5),col=col,b=.16); r.metal('통 꼭지',plate(pp((0,5.6),(5.6,0),(0,-5.6),(-5.6,0)),H-.7,H,.12),(0,0,9),b=.05)
    xp=pp((3.6,22),(10.4,22),(22,10.4),(22,3.6),(29,10.4),(23.4,16.2),(29.7,23.7),(23.7,29.7),(16.2,23.4),(10.4,29))
    ys=(pp((-4,20),(-4,22),(-10,28.4),(-10,33),(-5.4,33),(0,27),(5.4,33),(10,33),(10,28.4),(4,22),(4,20),(2.8,17.8),(0,16.6),(-2.8,17.8)))^S.grow(tl,-.02); wy=drape(base,ys,.42,3.)^prism(S.rect(-9,-9,9,9),0,99); lim=prism(k.tile(-9),ze-.12,99)+prism(oct_(24,13),0,99)
    pad=pp((8.6,15),(3.2,9.6),(9.6,3.2),(15,8.6),(15,10.6),(10.6,15)); pd=drape(drum,pad,.5,3.)
    for i in range(4):
        u,v=DIAG[(i+3)%4]; r.metal('X자 판',turn(plate(xp,ze-.3,zr+.24,.26),i),(u*3,v*3,4),b=.07); r.paint('통 덧쇠',turn(pd,i),k.mid('fdb380','eb8778'),(u*2,v*2,8),b=.14); u,v=SIDE[i]; r.paint('갈래 쇠',turn(wy^lim,i),k.mid('fdb380','eb8778'),(u*4,v*4,5),b=.12)
    fin(r,body,ze-1.25,none(k),O=tl)

# ---- 뼈대: 납작하게 만든 들보를 네모 뿔 지붕 모양으로 기울여 얹는다
def onroof(m,r0,zt,sl,R=60.):
    """높이 0에 납작하게 만든 덩어리를, 가운데 반폭 r0까지는 높이 zt로 들어 올리고 그 밖은 네 방향으로 기울기 sl만큼 내려가게 비튼다"""
    e=.0; L=[(m^prism(S.rect(-r0,-r0,r0,r0),-50,50)).translate((0,0,zt))]; w=C([np.array([(-r0,r0),(r0,r0),(R,R),(-R,R)][::-1],float)]); w=w if w.area()>0 else C([np.array([(-r0,r0),(r0,r0),(R,R),(-R,R)],float)])
    for i,(a,b_) in enumerate(((0,-sl),(sl,0),(0,sl),(-sl,0))): L.append((m^prism(turn(w,i),-50,50)).transform(np.array([[1,0,0,0],[0,1,0,0],[a,b_,1,zt+sl*r0]],float)))
    return union([x for x in L if not x.is_empty()])
def beam(c,t,ch=.4,lo=.3):
    """윤곽 c의 들보 단면: 위 모서리를 ch, 아래 모서리를 lo만큼 깎은 두께 t의 납작한 덩어리(윗면이 높이 0)"""
    return loft(S.grow(c,-lo),-t,c,-t+lo*1.4)+prism(c,-t+lo*1.4,-ch)+loft(c,-ch,S.grow(c,-ch),0)
@b('exponential-reconstructor-top')
def exptop(r):
    """가운데 팔각 고리가 가장 높고 네 팔이 귀퉁이로 내려가는 들보 뼈대. 귀퉁이에서 굵은 기둥이 발판을 딛고 서며, 기둥과 팔 사이를 삼각 보강재가 받친다. 팔마다 덧판 하나"""
    k=r.k; zt=16.19; r0=11.5; R=28.; zc=9.4; sl=(zt-zc)/(R-r0); c=k.cs(k.sym(k.al))^k.tile(.12); col=tint(k,k.hexs('b0b9c0','6e7080')); r.metal('뼈대',onroof(beam(c,2.5,.5,.45),r0,zt,sl),(0,0,2),col=col,b=.12)
    zz=lambda d:zt-sl*(d/math.sqrt(2)-r0); st=pp((66.5,84),(54.6,84),(84,54.6),(84,66.5))
    for i in range(4):
        u,v=DIAG[(i+3)%4]; r.metal('덧판',turn(onroof(loft(st,-.2,st,.2)+loft(st,.2,S.grow(st,-.25),.5),r0,zt,sl),i),(u*4,v*4,5),b=.06)
        leg=dg(*[(d,w,z) for d,w,z in((33.9,-2.2,zz(33.9)-1.6),(33.9,2.2,zz(33.9)-1.6),(38.9,-.35,zz(38.)-2.2),(38.9,.35,zz(38.)-2.2),(36.6,-2.6,zz(36.6)-1.6),(36.6,2.6,zz(36.6)-1.6),(34.4,-1.9,.7),(34.4,1.9,.7),(38.6,-.4,.7),(38.6,.4,.7),(36.7,-2.3,.7),(36.7,2.3,.7))]); foot=dg(*[(d,w,z) for z in(0,.8) for d,w in((33.8,-2.4),(33.8,2.4),(39.1,-.3),(39.1,.3),(36.4,-2.9),(36.4,2.9))]); gus=dg(*[(d,w,z) for w in(-1.,1.) for d,z in((34.6,zz(34.6)-2.),(27.8,zz(27.8)-2.2),(34.6,1.9))])
        r.metal('귀퉁이 기둥',turn(leg,i),(u*3,v*3,0),col='7d8090',b=.18); r.metal('발판',turn(foot,i),(u*3,v*3,-2),col='6e7080',b=.14); r.metal('보강재',turn(gus-leg,i),(u*2,v*2,-1),col='6e7080',b=.12)

@b('payload-void-top')
def pvtop(r):
    """화물을 삼키는 구덩이의 입 테두리. 안쪽이 높고 바깥으로 비탈진 두꺼운 주황 고리를 어두운 목 고리와 대각선 다리 넷이 받친다"""
    k=r.k; zt=16.; out=k.cs(k.sym(k.fill(k.al))); inn=k.cs(k.sym(k.fill(k.al)&~k.al)); col=tint(k,k.al); o1,i1=S.grow(out,-1.05),S.grow(inn,.6); r.paint('주황 고리',prism(out,13.6,14.7)+loft(out,14.7,o1,zt)-loft(inn,14.95,i1,zt+.01)-prism(inn,-1,99),col,(0,0,6),b=.15)
    neck=loft(S.grow(out,-1.25),10.2,S.grow(out,-.45),12.9)+prism(S.grow(out,-.45),12.9,13.62)-prism(S.grow(inn,.3),-1,99); r.metal('목 고리',neck,(0,0,3),col='6e7080',b=.13)
    for i in range(4):
        u,v=DIAG[(i+3)%4]; leg=dg(*[(d,w,z) for w in(-1.9,1.9) for d,z in((13.1,12.6),(16.2,12.6))],*[(d,w,z) for w in(-1.3,1.3) for d,z in((14.3,.6),(16.3,.6))]); foot=dg(*[(d,w,z) for w in(-1.8,1.8) for z in(0,.7) for d in(13.8,16.7)]); br=dg(*[(d,w,z) for d,w,z in((14.6,-4.6,10.3),(14.6,4.6,10.3),(15.6,-4.6,10.3),(15.6,4.6,10.3),(14.8,-1.2,6.2),(14.8,1.2,6.2),(15.8,-1.2,6.2),(15.8,1.2,6.2))]); r.metal('받침 다리',turn(leg,i),(u*3,v*3,0),col='6e7080',b=.16); r.metal('다리 날개',turn((br^prism(S.grow(out,-.9)-S.grow(inn,.4),0,12.7))-leg-neck,i),(u*3,v*3,1),col='565861',b=.1); r.metal('다리 발판',turn(foot,i),(u*3,v*3,-2),col='565861',b=.12)

def trafo(w,h,d):
    """변압기 권선: 위아래 판 사이에 세운 굵은 구리 권선과 검은 절연 띠"""
    r=min(d*.47,.72); n=max(min(int(w/(r*2.35)),4),1); s=w/n; L=[(bx(0,d*.92,-w/2,w/2,0,h*.1)+bx(0,d*.92,-w/2,w/2,h*.9,h),'mid',.05)]; m=max(int(h/1.1),3)
    for i in range(n): y=-w/2+s*(i+.5); L+=[(cyl((d*.5,y,h*.05),(d*.5,y,h*.95),r,12),'copper',0),(union([cyl((d*.5,y,z-.07),(d*.5,y,z+.07),r*1.07,10) for z in np.linspace(h*.1,h*.9,m+2)[1:-1]]),'dark',0)]
    return L
SD.KIT.update(trafo=trafo)
def dcut(P): return side_cut(P).rotate((0,0,-45.))
plan('impact-reactor|B32p+|pipeb2 trafo3 chute4 trafo3 pipeb2|trafo3 flange3 term4 flange3 trafo3')
@b('impact-reactor')
def impact(r):
    """플라스마가 도는 팔각 고리 창. 바깥 테의 솟은 턱과 가운데 기둥 사이가 뚫려 있고, 대각선마다 주황 죔쇠가 다리처럼 창 위를 건너 기둥을 붙든다"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('6e7080','b0b9c0')); og=k.mid('fdb380','bc5452'); tl=k.tile(EDGE)-auto.corner(k,EDGE,.7); ze,z1,zr=7.4,8.75,11.9; wo,hu=oct_(44,14.6),oct_(28,9.6); dia=lambda a:pp((0,a),(a,0),(0,-a),(-a,0)); hole=prism(wo-hu,-1,99); foot=oct_(52,20.6)
    base=(prism(tl,0,ze)+loft(tl,ze,oct_(56,44.6),z1))-prism(wo,-1,99); rim=loft(foot,z1,oct_(45.3,15.2),zr)-prism(wo,-1,99); hub=prism(hu,0,zr-.4)+loft(hu,zr-.4,S.grow(hu,-.25),zr)-loft(oct_(20,8.4),10.2,oct_(26.4,9.),zr+.01); core=loft(oct_(20,8.4),10.15,dia(15.),12.05)-loft(dia(9.6),11.25,dia(13.6),12.06); body=base+rim+hub+core
    r.metal('몸체',base-(prism(S.grow(foot,-.3)-S.grow(wo,.5),z1-.6,z1+.6)),col=gl,b=.2); r.metal('창 턱',rim,(0,0,4),col=gl,b=.16); r.metal('가운데 기둥',hub,(0,0,3),col=gl,b=.16); r.metal('마름모 단',core,(0,0,7),col=gl,b=.14); r.metal('마름모 바닥',plate(dia(9.4),11.,11.35),(0,0,9),b=.06)
    cl=pp((8,19.5),(11.8,23.3),(15,25.5),(26,36.5),(26,40.5),(30.5,45),(32.5,45),(45,32.5),(45,30.5),(40.5,26),(36.5,26),(25.5,15),(23.3,11.8),(19.5,8)); br=prism(cl,-1,99)^dcut([(4.7,10.4),(4.7,10.95),(6.95,H),(11.05,H),(13.9,9.3),(13.9,8.5),(10.6,8.5),(10.35,11.45),(6.7,11.45),(6.5,10.4)])
    cb=pp((36,64),(36,46.5),(46.5,36),(64,36),(64,44),(49.8,44),(44,49.8),(44,64))^S.grow(tl,-.02); c1=drape(base,cb,.5,ze-.2); me=pp((-12,56),(-12,52),(-4.6,43),(4.6,43),(12,52),(12,56)); c2=drape(base+rim,me,.45,z1-.6)-prism(S.grow(wo,.09),-1,99)
    for i in range(4): u,v=DIAG[(i+3)%4]; r.paint('창을 건너는 죔쇠',turn(br,i),og,(u*4,v*4,8),b=.18); r.paint('귀퉁이 꺾쇠',turn(c1,i),og,(u*6,v*6,4),b=.13); u,v=SIDE[i]; r.paint('변 죔쇠',turn(c2,i),og,(u*5,v*5,6),b=.12)
    r.ac=og; win(r,11.4); fin(r,body,ze-1.3,none(k),O=tl)

def crush(w,h,d):
    """분쇄 턱: 두꺼운 틀 속에서 맞물려 도는 이 달린 굵은 굴대 둘(반쯤 벽 속에 들어가 있다)"""
    t=min(.4,h*.12); r=min((h-2*t)*.25,1.15); xc=d*.97-r; L=[(SD.frame(w,h,d*.72,t),'mid',.09),(bx(0,d*.1,-w/2+t-.05,w/2-t+.05,t-.05,h-t+.05),'black',0)]; n=max(int((w-2*t)/(r*.95)),3); s=(w-2*t)/n; box=bx(.02,d*.97,-w,w,t*.6,h-t*.6)
    for j,z in enumerate((t+(h-2*t)*.25,t+(h-2*t)*.75)):
        L.append((cyl((xc,-w/2+t-.02,z),(xc,w/2-t+.02,z),r*.78,14)^box,'light',0)); L.append((union([bx(-r,r,y-.13,y+.13,-r,r).rotate((0,45.*j+22.5,0)).translate((xc,0,z)) for y in [-w/2+t+s*(i+.5+(.5 if j else 0)) for i in range(n-j)]])^box,'steel',.03))
    return L
def crushb(w,h,d):
    """이를 성기고 굵게 둔 분쇄 턱(넓은 벽에서 삼각형을 줄인다): 두꺼운 틀 속에서 맞물려 도는 이 달린 굵은 굴대 둘(반쯤 벽 속에 들어가 있다)"""
    t=min(.4,h*.12); r=min((h-2*t)*.25,1.15); xc=d*.97-r; L=[(SD.frame(w,h,d*.72,t),'mid',.09),(bx(0,d*.1,-w/2+t-.05,w/2-t+.05,t-.05,h-t+.05),'black',0)]; n=min(max(int((w-2*t)/(r*1.45)),3),9); s=(w-2*t)/n; q_=min(s*.2,.3); box=bx(.02,d*.97,-w,w,t*.6,h-t*.6)
    for j,z in enumerate((t+(h-2*t)*.25,t+(h-2*t)*.75)):
        L.append((cyl((xc,-w/2+t-.02,z),(xc,w/2-t+.02,z),r*.78,14)^box,'light',0)); L.append((union([bx(-r,r,y-q_,y+q_,-r,r).rotate((0,45.*j+22.5,0)).translate((xc,0,z)) for y in [-w/2+t+s*(i+.5+(.5 if j else 0)) for i in range(n-j)]])^box,'steel',0))
    return L
SD.KIT.update(crush=crush,crushb=crushb)
plan('large-cliff-crusher|B32f|jack2 crush4 jack2|chute2 crush3 chute2')
@b('large-cliff-crusher')
def lcliff(r):
    """팔각 단 위에 솟은 분화구 모양의 가운데 통. 네 변의 주황 죔쇠가 단에서 비탈을 타고 분화구 안까지 넘어간다. 비탈 귀퉁이마다 마름모 디딤판, 단 귀퉁이마다 긴 알약 쇠, 처마마다 주황 덧쇠"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('4a4b53','989aa4')); og=k.mid('e2a76a','7c514a'); tl=k.tile(EDGE)-auto.corner(k,EDGE,.6); ze,z1,zr,zc=7.7,9.7,H-.48,12.3; ter=oct_(38.5,25.5); foot=oct_(32,20.6); rim=oct_(17.6,9.8)
    base=prism(tl,0,ze)+loft(tl,ze,ter,z1); pit=loft(oct_(10,4.6),zc,oct_(16.8,9.3),zr+.01); cone=loft(foot,z1,rim,zr)-pit; body=base+cone; r.metal('몸체',base-seat(foot,z1),col=gl,b=.2); r.metal('분화구 통',cone,(0,0,5),col=gl,b=.18); r.metal('통 바닥',plate(oct_(9.6,4.4),zc-.4,zc+.16,.06),(0,0,9),col='6e7080',b=.04)
    ax=pp((-3.6,33),(-8,28.8),(-8,25.6),(-5,22.6),(-5,14.5),(-2,11.6),(2,11.6),(5,14.5),(5,22.6),(8,25.6),(8,28.8),(3.6,33)); a=drape(cone+prism(ter,z1-1.5,z1),ax,.48,z1-.6); e1=drape(base,pp((13.7,49),(13.7,47.5),(19.4,41.8),(23.4,38),(26.6,38),(30.4,41.8),(24.7,49))^S.grow(tl,-.02),.48,ze-.16); e2=drape(base,pp((-7.6,49),(-7.6,47.6),(-2.6,42.8),(2.6,42.8),(7.6,47.6),(7.6,49))^S.grow(tl,-.02),.48,ze-.16)
    pill=pp((25,37),(25,33.4),(33.4,25),(37,25),(37,29.6),(29.6,37)); pl=drape(base,pill,.5,z1-.8)
    for i in range(4):
        u,v=SIDE[i]; r.paint('축 죔쇠',turn(a,i),og,(u*4,v*4,7),b=.14); r.paint('처마 덧쇠',turn(e1,i)+turn(e1.mirror((1,0,0)),i),og,(u*5,v*5,4),b=.12); r.paint('처마 가운데 덧쇠',turn(e2,i),og,(u*5,v*5,4),b=.12)
        u,v=DIAG[(i+3)%4]; r.metal('알약 쇠',turn(pl,i),(u*4,v*4,3),col='989aa4',b=.15); r.metal('마름모 디딤판',turn(plate(pp((14.6,20),(19,24.4),(24.4,19),(20,14.6)),z1,12.75,.14),i),(u*3,v*3,6),col='6e7080',b=.05)
    fin(r,body,ze-1.3,none(k),O=tl)
@b('large-cliff-crusher-rotator')
def lcrot(r):
    """바위를 부수는 날 머리: 좁은 자루에서 벌어진 팔각 몸통과 두 단으로 좁아지는 뿔, 넓은 윗판"""
    k,H=r.k,r.H; o=oct_(10,2.7); f=lambda a:S.grow(o,-a); r.metal('자루',prism(disc(0,0,1.45,16),0,1.),(0,0,-2),col='6e7080',b=.1); r.metal('날 몸통',loft(f(.62),.7,o,1.75)+prism(o,1.75,2.55)+loft(o,2.55,f(.32),2.95),(0,0,1),b=.14); r.metal('날 뿔',loft(f(.42),2.9,f(1.),4.05)+loft(f(1.),4.05,oct_(4.1,1.7),H-.12),(0,0,3),b=.12); r.metal('윗판',plate(disc(0,0,.92,16),H-.5,H,.08),(0,0,5),col='6e7080',b=.04)

plan('heat-router|B32p+|fins2 port2 fins2|stack2 port2 stack2')
@b('heat-router')
def heatro(r):
    """반듯한 네모 뿔 지붕 위에 톱니 모양의 방열판이 가운데에서 비탈로 뻗어 나가고, 그 가운데에 X자 발열통이 솟는다. 귀퉁이 비탈마다 방열 막대 둘, 네 변에는 주황 열판"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('989aa3','4b4c54')); og=k.mid('ffb380','bd5453'); tl=k.tile(EDGE)-auto.corner(k,EDGE,.55); ze,z1=8.2,10.9; g=k.sym(k.hexs('6e7080')); L=k.comps(g,30); flat=oct_(24,21); roof=prism(tl,0,ze)+loft(tl,ze,flat,z1); r.metal('지붕',roof,col=gl,b=.2)
    big=max(L,key=lambda w:w.sum()); gear=drape(roof,k.cs(k.fill(big|k.box(k.W//2-20,k.H//2-20,k.W//2+20,k.H//2+20)))^S.grow(tl,-.1),.46,z1-2.6); r.metal('톱니 방열판',gear,(0,0,4),col='7d8090',b=.14)
    bars=[w for w in L if 40<w.sum()<110 and not w[k.H//2,k.W//2]]
    for q,G_ in auto.mates(k,bars):
        m=drape(roof,k.cs(q),.5,5.)
        for w,j,f in G_: s=m.mirror((1,0,0)) if f else m; x,y=S.centre(k.cs(w)); r.metal('방열 막대',turn(s,j),(x*.4,y*.4,3),col='7d8090',b=.13)
    for q,G_ in auto.mates(k,k.comps(k.sym(k.fam>1),60)):
        m=drape(roof,k.cs(q)^S.grow(tl,-.02),.62,ze-.16)
        for w,j,f in G_: s=m.mirror((1,0,0)) if f else m; x,y=S.centre(k.cs(w)); r.paint('가장자리 열판',turn(s,j),og,(x*.5,y*.5,4),b=.15)
    xo=ring4((-10.5,19),(-8.5,19),(-2.6,13),(2.6,13),(8.5,19),(10.5,19),(14.7,14.7)); xi=ring4((-9.5,12),(-5.6,8),(5.6,8),(9.5,12)); zg=z1+.44; r.metal('X자 테두리 단',plate(S.grow(xo,.32),zg-.3,zg+.34,.1),(0,0,6),col=gl,b=.05); r.metal('X자 발열통',loft(xo,zg+.3,S.grow(xi,.2),H-.55),(0,0,8),col=gl,b=.16); r.metal('X자 윗판',plate(xi,H-.7,H,.14),(0,0,12),col='6e7080',b=.06)
    fin(r,roof,ze-1.35,none(k),O=tl)

# ---- 화물 건물: 벽으로 둘러싼 바닥과 문
def gate_parts(r):
    """문 그림(factory-in/out)에서 [(변 방향 부호, 바닥 윤곽, 기둥 윤곽들, 화살표 윤곽들)]"""
    k=r.k; out=[]
    for sx,n in((-1,auto.doors(r.name)[0]),(1,auto.doors(r.name)[1])):
        if not n or n not in kit.reg: continue
        g=kit.Kit(n,fold=1); lum=g.L; al=g.al; mid=(lum[al].min()+lum[al].max())/2; lt=al&(lum>mid); post=[]; arr=[]
        for w in g.comps(lt,20): ys,_=np.where(w); (post if ys.min()<=2 or ys.max()>=g.H-3 else arr).append(g.cs(w))
        out.append((sx,g.cs(g.fill(al)),post,arr,F.unlab(np.median(g.o.base[al&~lt],0)),F.unlab(np.median(g.o.base[lt],0))))
    return out
def gate_cut(r):
    """벽에서 덜어 낼 자리: 문 그림이 덮는 곳 전체(문기둥 자리까지). 칸 밖으로 조금 더 나간다"""
    R=r.k.W/8; L=[]
    for sx,fl,post,arr,_,_2 in gate_parts(r):
        e=fl^S.rect(*((R-.3,-99,R,99) if sx>0 else (-R,-99,-R+.3,99))); y0,y1=e.bounds()[1],e.bounds()[3]; L+=[fl,S.rect(*((R-.05,y0,R+1,y1) if sx>0 else (-R-1,y0,-R+.05,y1)))]
    return union2(L)
def gate_clear(r):
    """문이 난 변에서 바닥이 되는 자리(문기둥은 뺀다)"""
    return gate_cut(r)-union2([c for _,_1,P,_2,_3,_4 in gate_parts(r) for c in P])
def gates(r,zf,zp,env=None):
    """문이 난 변의 바닥 띠, 문기둥, 화살표. zf 바닥 높이, zp 기둥 높이, env 벽의 바깥 비탈(기둥의 바깥쪽도 같은 비탈로 깎는다)"""
    tl=r.k.tile(EDGE); inner=getattr(r,'pit',None); r.upx=prism(S.grow(gate_cut(r),.02)-S.rect(-r.k.W/8*.7,-r.k.W/8*.7,r.k.W/8*.7,r.k.W/8*.7),zf-.62,99)
    for sx,fl,post,arr,cd,cl in gate_parts(r):
        st=(gate_clear(r)^S.rect(*((0,-99,99,99) if sx>0 else (-99,-99,0,99)))^S.grow(tl,-.02)); st=st-(S.grow(inner,-.02) if inner is not None else S.rect(-r.k.W/8*.6,-r.k.W/8*.6,r.k.W/8*.6,r.k.W/8*.6)); edge=S.rect(*((r.k.W/8-EDGE-.55,-99,99,99) if sx>0 else (-99,-99,-(r.k.W/8-EDGE-.55),99)))
        r.metal('문 바닥',prism(st,zf-.45,zf-.42)+prism(st,zf-.42,zf-.3)+prism(st-edge,zf-.3,zf)+(prism(st^edge,zf-.3,zf)^M.hull_points(np.array([(sx*x,y,z) for y in(-99,99) for x,z in((r.k.W/8-EDGE-.6,zf-1),(r.k.W/8-EDGE-.6,zf),(r.k.W/8-EDGE-.5,zf),(r.k.W/8-EDGE+.05,zf-.28),(r.k.W/8-EDGE+.05,zf-1))]))),(sx*5,0,0),col=cd,b=0.,rough=.6,metal=.5)
        for c in post:
            x,y=S.centre(c); sy=1 if y>0 else -1; c=(c^tl).simplify(.03); b_=c.bounds(); a0,a1=sorted((abs(b_[1]),abs(b_[3]))); a2=a0+(a1-a0)*.62; zl=zf+(zp-zf)*.4      # 벽에 닿는 쪽은 벽 높이, 바닥 쪽 끝으로 갈수록 낮아진다
            r.metal('문기둥',prism(c,zf-.1,zp)-M.hull_points(np.array([(u,sy*v,z) for u in(-99,99) for v,z in((a0-1.,zl-(zp-zl)/(a2-a0)),(a2,zp),(a0-1.,99.),(a2,99.))]))^(env if env is not None else prism(tl,-1,99)),(sx*2,sy*2,2),col=cl,b=.16)
        for c in arr: r.metal('화살표',plate(c^S.grow(tl,-.65),zf-.2,zf+.24,.08),(sx*3,0,3),col=cl,b=.04)
def rimmask(k,*hx):
    """건물 가장자리에 닿은 색 조각만"""
    q=np.zeros_like(k.m)
    for w in k.comps(k.hexs(*hx),6):
        if w[0].any() or w[-1].any() or w[:,0].any() or w[:,-1].any(): q|=w
    return q
plan('payload-void|B30p+|roll2 crushb4 roll2|pipeb2 crushb3 pipeb2')
@b('payload-void')
def pvoid(r):
    """화물을 삼키는 구덩이: 고른 비탈의 벽, 벽 안쪽 가운데의 두꺼운 선반, 귀퉁이마다 마름모 기둥, 화살표가 그려진 낮은 바닥"""
    k,H=r.k,r.H; tl=k.tile(EDGE)-auto.corner(k,EDGE,.8); zf,ze,zw=5.4,11.7,13.15; gl=tint(k,k.hexs('b0b9c0','6e7080')); pit=k.cs(k.sym(~rimmask(k,'b0b9c0','6e7080'))); r.pit=pit; top=S.rect(-18.35,-18.35,18.35,18.35); wall=prism(tl,0,ze)+loft(tl,ze,top,zw)-prism(pit,zf-.3,99); lumps=[k.cs(w) for w in k.comps(k.sym(k.hexs('989aa4')),60)]; cl=prism(gate_cut(r),zf-.3,99) if r.gate else M(); wall=wall-cl
    r.metal('벽',wall,col=gl,b=.2); r.metal('바닥',prism(S.grow(pit,-.02)-(gate_clear(r)-pit if r.gate else C()),zf-.45,zf),(0,0,-2),col='4a4b53',b=.04,rough=.6,metal=.5)
    for c in lumps:
        x,y=S.centre(c); dg_=abs(abs(x)-abs(y))<1.5
        if r.gate and not dg_ and abs(x)>abs(y): continue
        if dg_: r.metal('귀퉁이 기둥돌',plate(c,zf-.2,H,.4),(np.sign(x)*3,np.sign(y)*3,4),b=.12)
        else: i=[j for j in range(4) if np.dot(SIDE[j],(x,y))>1][0]; m=prism(c,zf,zw+.42)^turn(side_cut([(14.8,10.6),(18.8,7.6),(18.8,zw+.42),(14.8,zw+.42)]),i); r.metal('벽 선반',m,(np.sign(round(x))*4,np.sign(round(y))*4,3),b=.17)
    for w in k.comps(k.sym(k.hexs('6e7080')&~rimmask(k,'b0b9c0','6e7080')),40):
        c=k.cs(w); x,y=S.centre(c)
        if r.gate and abs(x)>4 and abs(y)<1: continue
        r.metal('바닥 표시',plate(c,zf-.2,zf+.24,.08),(x*.3,y*.3,2),col='6e7080',b=.04)
    if r.gate: gates(r,zf,zw-.35,prism(tl,0,ze)+loft(tl,ze,top,zw))
    lo_=plans.row('gpan2 vent3 gpan2'); fin(r,wall+prism(pit,0,zf),ze-1.4,none(k),O=tl,zd=ze,ins=.8,rw=.36,rows=[lo_,None,lo_,None] if r.gate else None)

def ramp(y0,z0,y1,z1,w=60.):
    """위쪽 변에서 (y0,z0)과 (y1,z1)을 지나는 기운 면의 위쪽 공간(양쪽으로 넉넉히 이어진다)"""
    s=(z1-z0)/(y1-y0); a,b_=y0-3.,y1+3.; return side_cut([(a,z0-3.*s),(b_,z1+3.*s),(b_,200.),(a,200.)],w)
def patch(w,h,d):
    """접속반: 두 줄로 늘어선 둥근 단자와 옆 단자로 늘어뜨린 전선"""
    n=max(int((w-.5)/1.15),2); s=(w-.6)/n; zt,zb=h*.8,h*.42; ys=[-w/2+.3+s*(i+.5) for i in range(n)]; L=[(octy(w,h-.1,.28,0,d*.32,.05),'mid',.08)]
    L.append((union([cyl((d*.2,y,z),(d*.52,y,z),.3,8) for y in ys for z in(zt,zb)]),'dark',0)); q=h*.27
    for z,i0,mt in((zt,0,'accent'),(zb,1 if n>2 else 0,'black')):
        for i in range(i0,n-1,2): a,b_=ys[i],ys[i+1]; P=[(d*.42,a,z),(d*.8,a+s*.04,z-q*.35),(d*.86,a+s*.26,z-q*.92),(d*.86,b_-s*.26,z-q*.92),(d*.8,b_-s*.04,z-q*.35),(d*.42,b_,z)]; L.append((union([cyl(u,v,.13,6) for u,v in zip(P,P[1:])]),mt,0))
    return L
SD.KIT.update(patch=patch)
plan('logic-processor|B34p+|vent2 rack3 vent2|stack2 patch3 stack2')
@b('logic-processor')
def logicp(r):
    """귀퉁이가 깎인 상자의 평평한 판 위에 넓고 낮은 팔각 돔(칩), 돔 둘레의 비스듬한 막대 넷. 네 변의 보라 죔쇠와 귀퉁이의 갈라진 보라 덮개가 판에서 처마까지 문다"""
    k,H=r.k,r.H; pu=k.mid('bf92f8','665c9f'); gl=tint(k,k.hexs('b0b9c0','6e7080')); tl=oct_(32,24.6)^k.tile(EDGE); ze,z1=9.1,11.25; pl=oct_(24,16.5); base=prism(tl,0,ze)+loft(tl,ze,pl,z1); dome=loft(oct_(12,7.4),z1-.02,oct_(9.6,5.8),z1+1.75)+loft(oct_(9.6,5.8),z1+1.75,oct_(4.4,1.9),H)
    r.metal('몸체',base-seat(oct_(12,7.4),z1),col=gl,b=.18); r.metal('팔각 돔',dome,(0,0,6),col=gl,b=.18); q=math.sqrt(.5); bar=dg(*[(d/4,w/4,z) for w in(-5.2,5.2) for d,z in((15.3,z1-.2),(15.3,z1+.62),(19.9,z1+.3),(20.2,z1-.2))])
    a=drape(base,pp((-13.5,32),(-6,24.5),(-6,18.5),(0,12.6),(6,18.5),(6,24.5),(13.5,32),(4.5,32),(0,27.5),(-4.5,32))^S.grow(tl,-.02),.42,ze-.12); co=drape(base,pp((19,28),(19,24.5),(24.5,19),(28,19),(33.5,24.5),(29.5,28.5),(25.4,24.4),(24.4,25.4),(28.5,29.5),(24.5,33.5))^S.grow(tl,-.02),.42,ze-.12)
    for i in range(4): u,v=SIDE[i]; r.paint('보라 죔쇠',turn(a,i),pu,(u*4,v*4,4),b=.13); u,v=DIAG[(i+3)%4]; r.paint('귀퉁이 덮개',turn(co,i),pu,(u*4,v*4,4),b=.11); r.metal('비스듬한 막대',turn(bar,i),(u*2,v*2,5),col='b0b9c0',b=.12)
    r.ac=pu; fin(r,base+dome,ze-1.3,none(k),O=tl)

plan('electric-heater|B34p+|windb2 hotv3 windb2|windb2 terml3 windb2')
@b('electric-heater')
def eheat0(r):
    """평평한 판 가운데에서 X자로 뻗은 낮은 열판 언덕과 그 꼭대기의 얕은 팔각 접시. 팔마다 둥근 마개 하나. 네 변 가운데의 얕은 홈에는 주황 발열 판이 두 장씩 기대어 있고, 그 사이가 열이 나가는 자리다"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('989aa4','4a4b53')); og=k.mid('fdb380','bc5452'); tl=k.tile(EDGE)-auto.corner(k,EDGE,.55); ze,z1=7.35,9.05; X=ring4((-17.5,23),(-15.5,23),(-12.5,20),(-9.5,20),(-5.5,16),(5.5,16),(9.5,20),(12.5,20),(15.5,23),(17.5,23))
    nt=prism(pp((-7.5,23),(7.5,23),(11.5,27),(11.5,33),(-11.5,33),(-11.5,27)),0,40)^ramp(5.75,z1,7.83,ze); base=prism(tl,0,ze)+loft(tl,ze,oct_(27,21.5),z1)-union(around(nt)); arm=dg(*[(d,w,z) for s_ in(-1,1) for d,w,z in((2.4,s_*1.2,H-.75),(2.4,s_*1.75,z1+1.35),(2.4,s_*2.05,z1-.3),(6.,s_*1.1,z1+.92),(7.3,s_*.8,z1+.5),(7.3,s_*2.3,z1+.1),(7.3,s_*2.3,z1-.3))]); hill=loft(oct_(16,5.6),z1-.02,oct_(10.2,3.9),H)+(prism(X,z1-.02,40)^(union(around(arm))+prism(X,z1-.02,z1+.32))); bowl=loft(oct_(6.2,1.8),H-.95,oct_(9.3,3.5),H+.01)
    r.metal('몸체',base-seat(oct_(16,5.6),z1),col='6e7080',b=.18); r.metal('X자 열판 언덕',hill-bowl,(0,0,5),col=gl,b=.18); r.metal('접시 바닥',prism(oct_(6.6,2.),H-1.35,H-.93),(0,0,8),col='6e7080',b=.03)
    for x,y in DIAG: c=disc(x*3.16,y*3.16,.92,16); lo,hi=tops(hill,c); r.metal('둥근 마개',plate(c,z1,hi+.14,.12),(x*2.5,y*2.5,6),col='6e7080',b=.04)
    o1=prism(pp((3,33),(3,23),(7.4,23),(11,26.6),(11,33))^S.grow(tl,-.02),ze-.12,99)-ramp(5.75,z1+.42,7.83,ze+.42)
    for i in range(4): u,v=SIDE[i]; [r.paint('발열 판',turn(m,i),og,(u*4+t*v,v*4-t*u,4),b=.13) for m,t in((o1,1),(o1.mirror((1,0,0)),-1))]
    r.ac=og; fin(r,base+hill-bowl,ze-1.25,none(k),O=tl)

plan('cryofluid-mixer|B32p+|pipeb2 tank4 pipeb2|bott3 flange2 bott3')
@b('cryofluid-mixer')
def cryom(r):
    """네 귀퉁이의 평평한 받침대마다 둥근 뚜껑이 하나, 가운데에 팔각 유리창을 두른 낮은 고리. 받침대 사이의 골이 처마까지 내려가고 그 비탈에 파란 세모 판이, 고리의 네 변에는 파란 쐐기 판이 박혀 있다"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('b0b9c0','6e7080')); bl=k.mid('88a4ff','5757c0'); tl=k.tile(EDGE)-auto.corner(k,EDGE,.55); ze,zp,zv,zr,zf=6.7,8.5,7.7,H-.2,7.3; deck=oct_(28,24.4); hol=oct_(12,6.3); ring=oct_(16,7.2); foot=oct_(20.6,10.4)
    base=prism(tl,0,ze)+loft(tl,ze,deck,zp); s=(ze-zv)/(7.83-5.8); vz=lambda y:zv+(y-5.8)*s
    val=M.hull_points(np.array([(0,4.6,vz(5.8)),(0,5.8,vz(5.8))]+[(x*2.3,8.4,vz(8.4)) for x in(-1,1)]+[(x*q_,y,40.) for x in(-1,1) for q_,y in((1.5,4.4),(1.9,5.4),(3.6,8.4))]+[(x*q_,y,zp) for x in(-1,1) for q_,y in((1.4,4.4),(1.75,5.4),(3.4,8.4))])); well=prism(hol,-1,99); base=base-union(around(val)); tower=loft(foot,zv-.9,ring,zr)
    r.metal('몸체',base-well-prism(S.grow(foot,-.6)-S.grow(hol,.4),zv-.6,99),col=gl,b=.17); r.metal('창 고리',tower-well,(0,0,5),col=gl,b=.16); r.metal('우물 바닥',prism(S.grow(hol,-.02),0,.04),(0,0,2),col='2e2f34',b=0.,rough=.8,metal=.2)
    pad_=pp((12.4,23.2),(12.4,18.7),(18.7,12.4),(23.2,12.4),(27.6,16.8),(27.6,24.2),(24.2,27.6),(16.8,27.6))
    for i in range(4):
        u,v=DIAG[(i+3)%4]; r.metal('귀퉁이 받침대',plate(turn(pad_,i),zp-.5,zp+.36,.16),(u*3,v*3,4),b=.05); r.metal('둥근 뚜껑',plate(turn(disc(5,5,1.28,20),i),zp+.3,zp+.66,.0)+plate(turn(disc(5,5,.92,20),i),zp+.6,zp+1.06,.14),(u*3,v*3,8),col='b0b9c0',b=.06)
        u,v=SIDE[i]; tr=pp((0,23.6),(9.2,32.8),(-9.2,32.8))^S.grow(tl,-.02); r.paint('파란 세모 판',turn(prism(tr,ze-.12,99)-ramp(5.8,zv+.34,7.83,ze+.34),i),bl,(u*4,v*4,3),b=.11)
        we=pp((-6,12.1),(6,12.1),(6,16),(4.6,16.4),(.5,20.5),(-.5,20.5),(-4.6,16.4),(-6,16)); r.paint('파란 쐐기 판',turn(drape(tower,we,.2,zv)-well,i),'6f80e8',(u*3,v*3,8),b=.08)
    r.ac=bl; r.glass=True; win(r,H-.95); fin(r,base+tower-well,ze-1.15,none(k),O=tl)

plan('large-constructor|B30p+|strut2 jack2 gate4 jack2 strut2|rack2 cable3 rack2')
@b('large-constructor')
def lconst(r):
    """어두운 바닥을 두른 지그재그 둑. 둑 위에는 회색 판이 놓이고, 변마다 주황 죔쇠 셋이 바깥 비탈에서 둑을 넘어 구덩이 가장자리까지 문다"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('989aa4','4a4b53')); og=k.mid('e2a76a','7c514a'); r.mc=gl; tl=k.tile(EDGE)-auto.corner(k,EDGE,.8); ze,zd,zt,zi,zf=7.5,8.75,H-.5,7.7,4.7
    pit=ring4((-53.5,58),(-44.5,49),(-40.5,49),(-30.5,59),(-23.5,52),(-18.5,52),(-14.5,56),(14.5,56),(18.5,52),(23.5,52),(30.5,59),(40.5,49),(44.5,49),(53.5,58)); fi=ring4((-53,64.5),(-46.5,58),(-38.5,66),(-31,66.5),(-27,62.5),(-22.5,58),(-20.5,58),(-16.5,62),(16.5,62),(20.5,58),(22.5,58),(27,62.5),(31,66.5),(38.5,66),(46.5,58),(53,64.5)); fo=ring4((-64.5,70),(-59.5,70),(-56.5,67),(-50.5,67),(-43.5,74),(-16.5,74),(-10.5,68),(10.5,68),(16.5,74),(43.5,74),(50.5,67),(56.5,67),(59.5,70),(64.5,70)); r.pit=pit
    cut=prism(gate_cut(r),zf-.3,99) if r.gate else M(); hole=loft(pit,zi,fi^S.grow(fo,-.2),zt+.01)+prism(pit,zf-.3,zi+.01); deck=prism(tl,0,ze)+loft(tl,ze,S.rect(-18.75,-18.75,18.75,18.75),zd); ridge=loft(S.grow(fo,.5)^S.rect(-18.9,-18.9,18.9,18.9),zd-.02,fo,zt); full=(deck+ridge)-hole; body=full-cut
    r.metal('벽과 둑',body,col=gl,b=.15); r.metal('바닥',prism(S.grow(pit,-.02)-(gate_clear(r)-pit if r.gate else C()),zf-.45,zf),(0,0,-2),col='2e2f34',b=.04,rough=.6,metal=.45); gc=gate_cut(r) if r.gate else C()
    fl=pp((4.6,67.4),(4.6,62.6),(16.8,62.6),(20.8,58.6),(22.2,58.6),(26.5,62.8),(26.5,66.8),(33,73.4),(16.8,73.4),(10.8,67.4)); co=pp((45,72),(39,66),(46.5,58.6),(53,65.1),(65.1,53),(58.6,46.5),(66,39),(72,45),(66.4,50.3),(66.4,56.8),(69.4,59.8),(69.4,64.2),(64.2,69.4),(59.8,69.4),(56.8,66.4),(50.3,66.4))
    m0=pp((-14.5,81),(-14.5,80),(-4,69.5),(-4,61.5),(-9.5,56),(9.5,56),(4,61.5),(4,69.5),(14.5,80),(14.5,81)); m1=pp((38,66),(31,58.7),(39,50.7),(46.5,58),(38.5,66),(53.5,81),(40.5,81),(31.6,72)); lim=S.grow(tl,-.02); a0=drape(full,m0^lim,.5,ze-.12)-prism(pit,-1,zi-.02); a1=drape(full,m1^lim,.5,ze-.12)-prism(pit,-1,zi-.02); T1=[a1,a1.mirror((1,0,0))]
    for i in range(4):
        u,v=SIDE[i]
        for c in(fl,fl.mirror((1,0))): m=prism(turn(c,i)-gc,zt-.2,zt+.26); r.metal('둑 윗판',m,(u*3,v*3,3),col='6e7080',b=.1) if not m.is_empty() else None
        q=DIAG[(i+3)%4]; m=prism(turn(co,i)-gc,zt-.2,zt+.26); r.metal('귀퉁이 윗판',m,(q[0]*3,q[1]*3,3),col='6e7080',b=.1)
        if r.gate and i%2: continue
        r.paint('주황 죔쇠',turn(a0,i),og,(u*4,v*4,5),b=.13); [r.paint('비스듬한 죔쇠',turn(m,i),og,(u*4,v*4,5),b=.13) for m in T1]
    X,Y=rad(k)
    for w in k.comps(k.sym(k.hexs('4a4b53')&k.fill(k.sym(k.hexs('2e2f34')))&(np.maximum(X,Y)<48)),40):
        c=k.cs(w)-gc; x,y=S.centre(c)
        if c.area()>.8: r.metal('바닥 표시',plate(c,zf-.2,zf+.2,.07),(x*.3,y*.3,2),col='4a4b53',b=.04)
    for i in range(4):
        c=turn(pp((-9.3,56),(-1.5,48.2),(1.5,48.2),(9.3,56)),i)-gc
        if c.area()>.8: x,y=S.centre(c); r.metal('바닥 표시',plate(c,zf-.2,zf+.2,.07),(x*.3,y*.3,2),col='4a4b53',b=.04)
    if r.gate: gates(r,zf,zt-.35,prism(tl,0,ze)+loft(tl,ze,S.rect(-18.75,-18.75,18.75,18.75),zd)+prism(S.rect(-18.7,-18.7,18.7,18.7),zd-.1,zd+.35)+loft(S.rect(-18.7,-18.7,18.7,18.7),zd+.35,S.rect(-17.9,-17.9,17.9,17.9),zt-.35))
    r.ac=og; fin(r,body+prism(pit,0,zf),ze-1.3,none(k),O=tl,zd=ze,ins=.8,rw=.36)

def lever(w,h,d):
    """손잡이 달린 개폐기: 세로 홈에서 비스듬히 나온 손잡이와 양옆의 표시등"""
    L=[(octy(w,h-.1,.3,0,d*.34,.05),'mid',.08),(bx(d*.3,d*.42,-.34,.34,h*.2,h*.8),'black',0),(union([bx(d*.3,d*.5,y-.1,y+.1,h*.16,h*.84) for y in(-.44,.44)]),'light',.03)]
    L+=[(cyl((d*.3,0,h*.42),(d*.86,0,h*.68),.17,10),'steel',0),(cyl((d*.7,0,h*.6),(d*.97,0,h*.735),.27,12),'accent',.03)]
    for y in(-1,1):
        x=y*(w*.5-.5)
        if w>2.6: L+=[(union([cyl((d*.3,x,z),(d*.46,x,z),.2,10) for z in(h*.3,h*.7)]),'accent' if y>0 else 'pale',0)]
    return L
def jbox(w,h,d):
    """전선 단자함: 볼트로 죈 덮개가 있는 상자와 위아래로 이어지는 전선관, 옆으로 나가는 관"""
    b_=min(w*.62,h*1.05); z0,z1=h*.24,h*.8; r=min(.24,d*.36); L=[(bx(0,d*.72,-b_/2,b_/2,z0,z1),'mid',.09),(bx(d*.6,d*.9,-b_/2+.22,b_/2-.22,z0+.22,z1-.22),'light',.07),(bx(d*.88,d*.96,-b_*.17,b_*.17,(z0+z1)/2-.13,(z0+z1)/2+.13),'accent',0)]
    L+=[(union([cyl((d*.42,y,z1-.05),(d*.42,y,h+.05),r,10) for y in(-b_*.24,b_*.24)]+[cyl((d*.42,0,-.05),(d*.42,0,z0+.05),r,10)]),'copper',0),(union([cyl((d*.42,y,z1-.02),(d*.42,y,z1+.2),r*1.45,8) for y in(-b_*.24,b_*.24)]+[cyl((d*.42,0,z0-.2),(d*.42,0,z0+.02),r*1.45,8)]),'dark',0)]
    if w-b_>1.4: L+=[(cyl((d*.42,s*(b_/2-.05),z0+.35),(d*.42,s*w/2,z0+.35),r,10),'copper',0) for s in(-1,1)]+[(bx(0,d*.72,s*(w/2-.2)-.14,s*(w/2-.2)+.14,z0+.35-r*1.5,z0+.35+r*1.5),'dark',.03) for s in(-1,1)]
    return L
SD.KIT.update(lever=lever,jbox=jbox)

plan('slag-incinerator|B36p+|chute|hotv')
@b('slag-incinerator')
def slaginc(r):
    """광재가 고이는 우물 둘레의 솟은 고리 턱에서 네 변으로 주황 홈통 판이 비탈져 내려간다. 귀퉁이마다 낮은 덩이 하나. 우물 위 유리와 광재는 다른 층이 그린다"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('989aa4','4a4b53')); og=k.mid('fdb380','bc5452'); r.mc=gl; tl=k.tile(EDGE)-auto.corner(k,EDGE,.45); ze,z1,zr=7.25,8.15,H-.34; hol=disc(0,0,.86,24); crest=oct_(7.4,3.)
    lane=union(around(prism(S.rect(-1.53,1.2,1.53,9),0,99)^ramp(1.85,zr,3.83,ze))); base=prism(tl,0,ze)+loft(tl,ze,oct_(14.4,6.4),z1); ring=loft(oct_(11,4.7),z1-.02,crest,zr); bowl=loft(hol,H-1.75,oct_(6.6,2.6),zr+.01)+prism(hol,H-3.4,99); body=(base+ring)-lane-bowl
    r.metal('몸체',(base-lane-bowl)-seat(oct_(11,4.7),z1),col=gl,b=.15); r.metal('고리 턱',(ring-lane-bowl),(0,0,4),col='6e7080',b=.12); r.metal('우물 바닥',prism(S.grow(hol,-.01),H-3.7,H-3.35),(0,0,1),col='2e2f34',b=.02,rough=.7,metal=.3)
    c=pp((-6,17),(-6,11.6),(-1.6,7.2),(1.6,7.2),(6,11.6),(6,17),(4.2,17),(0,12.6),(-4.2,17))^S.grow(tl,-.02); m=prism(c,ze-.1,99)-ramp(1.85,H,3.83,ze+.34)
    for i in range(4): u,v=SIDE[i]; r.paint('주황 홈통 판',turn(m,i),og,(u*3,v*3,3),b=.1)
    pl=pp((7.4,12.9),(5.6,11.1),(11.1,5.6),(12.9,7.4))
    for i in range(4): u,v=DIAG[(i+3)%4]; r.metal('귀퉁이 판',turn(plate(pl,z1-.2,z1+.26,.1),i),(u*2,v*2,3),col='6e7080',b=.04)
    r.ac=og; win(r,H-1.95); fin(r,body,ze-1.05,none(k),O=tl)

plan('switch|B36p+|lever|patch','world-switch|B36p+|patch|lever')
@b('switch','world-switch')
def switch0(r):
    """어두운 받침 위에 놓인 밝은 고리와 그 안의 둥근 누름 단추. 고리의 네 변에 보라 칸이 끼워져 있고, 받침 귀퉁이마다 네모 덩이가 하나씩 있다"""
    k,H=r.k,r.H; pu=k.mid('ffd27e','d4806b') if r.name[0]=='w' else k.mid('bf92f8','8a73c6'); r.mc=k.rgb('6e7080'); tl=k.tile(EDGE)-auto.corner(k,EDGE,.4); zb,zr,zi=5.35,H-.42,H-1.05; ro,rt,ri=oct_(12.3,8.4),oct_(9.8,6.7),oct_(8,5.6); base=prism(tl,0,zb); ring=prism(ro,zb-.3,zb+.25)+loft(ro,zb+.25,rt,zr)-prism(ri,zi-.3,99)
    r.metal('받침',base-seat(ro,zb),col='4a4b53',b=.14,rough=.55,metal=.55) if False else r.metal('몸체',base,col='4a4b53',b=.14,rough=.55,metal=.55); r.metal('밝은 고리',ring-prism(tl,-1,zb),(0,0,3),col='b0b9c0',b=.13); r.metal('고리 안바닥',prism(S.grow(ri,.05),zi-.5,zi),(0,0,2),col='4a4b53',b=.03,rough=.6,metal=.4)
    bt=disc(0,0,1.27,28); r.metal('누름 단추',plate(bt,zi-.1,H,.2),(0,0,6),col='6e7080',b=.05)
    for i in range(4):
        u,v=DIAG[(i+3)%4]; c=turn(pp((8.3,17),(8.3,12.9),(12.9,8.3),(17,8.3),(17,17)),i)^S.grow(tl,-.03); r.metal('귀퉁이 덩이',prism(c,zb-.3,zb+.5),(u*3,v*3,2),col='6e7080',b=.13)
        u,v=SIDE[i]; s=drape(ring,S.rect(-1.,1.9,1.,3.2),.13,zb+.02)-prism(ri,-1,99); r.paint('보라 칸',turn(s,i),pu,(u*2,v*2,5),b=.05)
    r.ac=pu; fin(r,base+ring,zb-1.,none(k),O=tl)

plan('solar-panel|B34f|brace|jbox')
@b('solar-panel')
def solar1(r):
    """전지판이 얕게 앉은 사진틀 모양의 윗단. 바깥 비탈과 안쪽 비탈이 마루에서 만나고, 판에는 줄무늬 칸 넷이 있다"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('b0b9c0','6e7080')); r.mc=gl; tl=k.tile(EDGE)-auto.corner(k,EDGE,.35); ze=H-1.0; top=oct_(12.2,9.9); pn=oct_(8.1,6.1); zp=H-.75; well=loft(pn,zp,oct_(11.6,9.5),H+.01)+prism(pn,zp-.4,99); body=prism(tl,0,ze)+loft(tl,ze,top,H)-well; r.metal('몸체',body,col=gl,b=.13); kw=dict(rough=.2,metal=.55)
    r.add('전지판',prism(S.grow(pn,-.01),zp-.6,zp-.1),'464a60',(0,0,2),b=.02,**kw); [r.add('밝은 칸',plate(S.rect(-3,y,3,y+1)^S.grow(pn,-.03),zp-.2,zp+.02,.05),'545873',(0,0,4),b=.02,**kw) for y in(0,-2)]
    r.ac=k.rgb('545873'); fin(r,body,ze-.95,none(k),O=tl)

plan('solar-panel-large|B30f+|brace3 jbox3 brace3|vent3 term3 vent3')
@b('solar-panel-large')
def solar3(r):
    """테두리 안의 줄무늬 전지판과 가운데의 단자함. 밝은 줄은 살짝 높은 띠, 비스듬한 밝은 줄은 그 위의 얇은 조각"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('b0b9c0','6e7080')); r.mc=gl; tl=k.tile(EDGE)-auto.corner(k,EDGE,.5); zt=H-1.35; zp=zt-.75; ze=zt-.85; ob,oi=oct_(40,33.6),oct_(43.6,37.); base=prism(tl,0,ze)+loft(tl,ze,oct_(44.4,37.8),zt)-loft(ob,zp,oi,zt+.01)-prism(S.grow(ob,-.4),zp-.7,99); r.metal('몸체',base,col=gl,b=.17)
    foot,rid,flo=oct_(20,13),oct_(16.6,10.9),oct_(12.4,8.6); pan=S.grow(ob,.1)-S.grow(foot,-.3); sl=union2([S.rect(-11,(40-8*i)/4-1,11,(40-8*i)/4) for i in range(10)])^pan; dq=k.cs(k.family(24,11)); kw=dict(rough=.2,metal=.55,b=.05)
    r.add('어두운 판',prism(pan,zp-.6,zp+.1),'464a60',(0,0,2),**kw); r.add('밝은 줄',prism(sl,zp+.02,zp+.3),'545873',(0,0,4),**kw); lo,hi=dq^(pan-S.grow(sl,.02)),S.grow(dq^sl,-.02); r.add('비스듬한 줄',prism(lo,zp+.02,zp+.13)+prism(hi,zp+.2,zp+.33),'73789a',(0,0,6),b=.0,rough=.2,metal=.55)
    box=prism(foot,zp-.5,zp+.5)+loft(foot,zp+.5,rid,H)-loft(flo,H-.75,rid^S.grow(rid,-.12),H+.01)-prism(flo,H-1.1,99); r.metal('단자함',box,(0,0,6),col=gl,b=.16); r.metal('함 바닥',prism(S.grow(flo,.15),H-1.4,H-.95),(0,0,7),b=.05); r.paint('노란 고리 표시',plate(k.cs(k.hexs('f8c166')),H-1.05,H-.68),'f8c166',(0,0,10),b=.07)
    r.ac=k.rgb('f8c166'); fin(r,base+prism(pan,0,zp),ze-.95,none(k),O=tl)

@b('water-extractor-rotator')
def werot(r):
    """물속에서 함께 도는 네 개의 퍼 올리는 날. 날마다 가운데는 바깥쪽이, 양옆은 안쪽이 높은 두 단이고 아래로 갈수록 안쪽으로 좁아진다. 뚜껑(-top) 밑에 숨는 낮은 십자 팔이 네 날을 가운데 축에 잇는다"""
    k,H=r.k,r.H; zh,zl=H,H-1.05; c=pp((-4.6,12),(4.6,12),(8,15.4),(8,24.6),(4.6,28),(-4.6,28),(-8,24.6),(-8,15.4)); blk=(M.hull_points(np.array([(x,y,0.) for x,y in((-1.15,3.3),(1.15,3.3),(1.5,3.8),(1.5,5.),(1.05,5.7),(-1.05,5.7),(-1.5,5.),(-1.5,3.8))]+[(float(x),float(y),1.7) for x,y in c.to_polygons()[0]]))+prism(c,1.7,9)); w=S.rect(-1.,0,1.,9)
    mid=side_cut([(2.8,-1),(2.8,zl),(5.,zl),(6.,zh),(7.3,zh),(7.3,-1)]); lat=side_cut([(2.8,-1),(2.8,zh),(4.,zh),(5.,zl),(7.3,zl),(7.3,-1)]); m=(blk^prism(w,-1,9)^mid)+((blk-prism(S.grow(w,-.0),-1,9))^lat)
    for i in range(4): u,v=SIDE[i]; r.metal('퍼 올리는 날',turn(m,i),(u*3,v*3,0),b=.17)
    arm=M.hull_points(np.array([(x*q,y,z) for x in(-1,1) for q,y,z in((.62,0,.35),(.62,0,1.5),(.85,3.2,.35),(.85,3.2,1.35))])); r.metal('십자 팔과 축',(union(around(arm))+loft(oct_(8.6,3.7),.0,oct_(7.6,3.2),2.2))-union(around(m)),(0,0,-2),col='6e7080',b=.12)

plan('vent-condenser-bottom|B30p|fins2 flange2 fins2|fins2 pipeb2 fins2')
@b('vent-condenser-bottom')
def vbot(r):
    """깊은 우물을 두른 지그재그 둑. 귀퉁이마다 X자 뼈대가 딛는 비스듬한 받침 띠가 바깥으로 내려가고, 초록 덮개가 둑의 안팎 비탈을 타고 넘는다"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('989aa4','4a4b53')); gr=k.mid('92dd7e','3a5651'); r.mc=gl; O=(k.cs(k.sym(k.fill(k.al)))^k.tile(EDGE)).simplify(.03); ze,zc,zi,zf=4.2,H-.4,3.5,.9; T_=[(-32.5,41),(-13.5,41),(-9,36.6),(9,36.6),(13.5,41),(32.5,41)]; co=ring4(*T_); ci=ring4((-27.2,34.6),(-22.8,39),(-16.5,39),(-11.5,34),(-8.5,34),(-5.5,31),(5.5,31),(8.5,34),(11.5,34),(16.5,39),(22.8,39),(27.2,34.6)); pit=ring4((-18,32.5),(-10.5,25),(10.5,25),(18,32.5))
    bd=pp((21,29.5),(29.5,21),(49,40.5),(40.5,49)); bands=union2(around(bd)); full=prism(O,0,ze)+loft(O,ze,co^S.grow(O,-.05),zc); hole=(loft(pit,zi,ci,zc+.01)-prism(bands,-1,99))+prism(pit,zf-.3,99); rp=ramp(8.93,zc+.12,14.7,ze+.12).rotate((0,0,-45.)); rq=ramp(8.93,zc-.1,14.7,ze-.1).rotate((0,0,-45.)); body=full-hole-union(around(prism(bd,-1,99)^rq))
    r.metal('몸체',body,col=gl,b=.15); r.metal('우물 바닥',prism(S.grow(pit,-.01),zf-.5,zf),(0,0,-2),col='2f2d39',b=.03,rough=.7,metal=.3)
    m=((prism(bd^S.grow(O,-.02),-1,99)-rp)^ramp(8.93,zc-.12,14.7,ze-.12).rotate((0,0,-45.)))-prism(pit,-1,99); g0=pp((-9,34.6),(-5.5,31),(5.5,31),(9,34.6),(9,43.6),(4.5,48.2),(-4.5,48.2),(-9,43.6))^S.grow(O,-.02); g1=pp((17,37.6),(23,31.6),(37.4,46),(35.5,48.2),(25.4,48.2),(18.4,41.2),(17,41))^S.grow(O,-.02); fb=full-hole; a0=drape(fb,g0,.4,2.6)-prism(pit,-1,zi-.02); a1=drape(fb,g1,.4,2.6)-prism(S.grow(pit,.02),-1,zi)-prism(S.grow(bd,.03),-1,99); lim=prism(k.tile(-9),ze-.1,99)+prism(S.rect(-10.9,-10.9,10.9,10.9),0,99); a0,a1=a0^lim,a1^lim
    for i in range(4):
        u,v=DIAG[(i+3)%4]; r.metal('뼈대 받침 띠',turn(m,i),(u*3,v*3,3),col='989aa4',b=.13); u,v=SIDE[i]; r.paint('초록 덮개',turn(a0,i),gr,(u*4,v*4,4),b=.12); [r.paint('귀퉁이 초록 덮개',turn(t,i),gr,(u*4,v*4,4),b=.11) for t in(a1,a1.mirror((1,0,0)))]
    r.ac=gr; fin(r,body+prism(pit,0,zf),ze-.85,none(k),O=O,hf=.62,un=.4)

@b('water-extractor-top')
def wetop(r):
    """굵은 축이 떠받치는 두꺼운 팔각 갓. 얕은 고리 홈 속의 꼭지에서 바깥으로 회색, 파란 띠, 회색 비탈이 차례로 내려간다. 갓 밑의 바깥쪽이 비어 있어 날이 그 아래로 돈다"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('b0b9c0','6e7080')); bl=k.mid('88a4ff','5757c0'); z=lambda q:H-(q-8.)/12*1.25; o20,o16,o12,o8=oct_(20,9.7),oct_(16,6.7),oct_(12,4.7),oct_(8,2.7); dia=pp((0,5.6),(5.6,0),(0,-5.6),(-5.6,0)); zu=H-2.2
    cap=loft(S.grow(o20,-.45),zu,o20,zu+.4)+prism(o20,zu+.4,z(20))+loft(o20,z(20),o16,z(16))+loft(o16,z(16),o12,z(12))+loft(o12,z(12),o8,H); bowl=loft(dia,H-.5,S.grow(o8,-.14),H+.01)
    r.metal('갓',cap-bowl,(0,0,4),col=gl,b=.14); r.paint('파란 띠',(loft(S.grow(o16,-.04),z(16)+.18,o12,z(12)+.18)+prism(S.grow(o16,-.04),z(16)-.3,z(16)+.18))-prism(o12,-1,99),bl,(0,0,7),b=.08); r.metal('가운데 꼭지',plate(S.grow(dia,-.16),H-.9,H-.04,.16),(0,0,9),col='989aa4',b=.05)
    tr=pp((-6,20.4),(-1.4,15.8),(1.4,15.8),(6,20.4))^S.grow(o20,-.012); t=drape(cap,tr,.09,z(20)-.34)-prism(o16,-1,99)
    for i in range(4): u,v=SIDE[i]; r.metal('비탈의 세모 판',turn(t,i),(u*2,v*2,5),col='989aa4',b=.03)
    r.metal('축',loft(oct_(8.4,3.5),0,oct_(7.4,3.05),2.5)+loft(oct_(9.6,4.),2.5,oct_(11.8,4.9),zu+.02)+prism(oct_(9.6,4.),2.2,2.5),(0,0,-2),col='6e7080',b=.13)

def facet(w,h,d):
    """마름모꼴로 깎인 두꺼운 장갑판: 귀퉁이를 깎은 바탕판 위에 네 면이 비탈진 덩어리가 솟고, 네 귀에 볼트가 박힌다"""
    c=min(w,h)*.18; g=min(w,h)*.1; q=min(w,h)*.34; L=[(octy(w,h-.1,c,0,d*.42,.05),'self',.09)]
    a=[(d*.4,y*(w/2-g),z) for y in(-1,1) for z in(.05+g+c*.6,h-.05-g-c*.6)]+[(d*.4,y*(w/2-g-c*.6),z) for y in(-1,1) for z in(.05+g,h-.05-g)]; b_=[(d*.97,y*(w/2-q),z) for y in(-1,1) for z in(.05+q,h-.05-q)]; L.append((M.hull_points(np.array(a+b_)),'self',.1))
    return L+[(cyl((d*.4,y*(w/2-c*.55),z),(d*.6,y*(w/2-c*.55),z),.13,6),'steel',0) for y in(-1,1) for z in(.05+c*.62,h-.05-c*.62)]
SD.KIT.update(facet=facet)
plan('tungsten-wall-large|B34p+|srib1 facet4 srib1 facet4 srib1|srib1 facet4 srib1 facet4 srib1')
@b('tungsten-wall-large','beryllium-wall-large')
def tungwl(r):
    """귀퉁이가 깎인 비탈 위에 놓인 X자 판. 변의 가운데는 얕게 파이고, 판의 네 귀에는 밝은 쇠가 박힌 긴 홈이, 가운데에는 낮은 팔각 뿔대가 있다"""
    k,H=r.k,r.H; k.fam=np.where(k.fam>=0,0,-1); mid,lit,dk=('468464','76bd7a','476058') if r.name[0]=='b' else ('6e7080','989aa4','4a4b53'); sl=k.mid(lit,dk); r.ac=k.rgb(lit); z1=H-1.2; ze=H-2.75; tl=k.tile(EDGE)-auto.corner(k,EDGE,.95); top=ring4((-18.5,26),(-9.3,26),(-4.3,21),(4.3,21),(9.3,26),(18.5,26)); r.mc=sl
    notch=prism(pp((-4.3,21),(4.3,21),(9.3,26),(9.3,33),(-9.3,33),(-9.3,26)),0,40)^ramp(5.25,z1-.32,7.83,ze); base=prism(tl,0,ze)+loft(tl,ze,oct_(26,18.5),z1-.3)-union(around(notch)); pill=pp((14.6,21.8),(11.8,19),(19,11.8),(21.8,14.6),(21.8,16.4),(16.4,21.8)); pills=[turn(pill,i) for i in range(4)]
    foot=oct_(17,6.6); xp=loft(top,z1-.32,S.grow(top,-.1),z1)-prism(S.grow(foot,-.3),-1,99)-prism(union2(pills),z1-.24,99); boss=loft(foot,z1-.02,oct_(10.6,3.9),H-.2)
    r.metal('몸체',base-prism(S.grow(top,-.4),z1-.9,99),col=sl,b=.18); r.metal('X자 판',xp,(0,0,3),col=mid,b=.1); r.metal('가운데 뿔대',boss,(0,0,6),col=sl,b=.16); r.metal('뿔대 윗판',plate(oct_(9.9,3.6),H-.4,H,.12),(0,0,9),col=mid,b=.05)
    for c in pills: x,y=S.centre(c); r.metal('홈 속 밝은 쇠',plate(S.grow(c,-.06),z1-.5,z1-.06,.06),(x*.6,y*.6,5),col=lit,b=.03)
    fin(r,base+xp+boss,ze-1.1,none(k),O=tl)

plan('router|B36p+|chute|chute')
@b('router')
def router0(r):
    """사방으로 물건이 드나드는 상자. 네 변의 낮은 어두운 판과 귀퉁이 덩이 사이로 비탈진 네모 뚜껑이 낮게 솟고, 그 위에 볼록한 둥근 단추가 있다"""
    k,H=r.k,r.H; tl=k.tile(EDGE)-auto.corner(k,EDGE,.35); zb=5.95; zl=H-.36; r.mc=k.rgb('6e7080'); base=prism(tl,0,zb); foot=oct_(12.2,10.4); lid=prism(foot,zb-.02,zb+.35)+loft(foot,zb+.35,oct_(8.6,7.3),zl); r.metal('몸체',base-seat(foot,zb),col='4a4b53',b=.13,rough=.55,metal=.55); r.metal('비탈 뚜껑',lid,(0,0,4),col=tint(k,k.hexs('6e7080','989aa4')),b=.17)
    r.metal('둥근 단추',prism(disc(0,0,1.02,28),zl-.02,zl+.12)+loft(disc(0,0,1.02,28),zl+.12,disc(0,0,.72,28),H),(0,0,8),col='989aa4',b=.06)
    for i in range(4): u,v=DIAG[(i+3)%4]; c=turn(pp((8.2,17),(8.2,12.7),(12.7,8.2),(17,8.2),(17,17)),i)^S.grow(tl,-.03); r.metal('귀퉁이 덩이',prism(c,zb-.3,zb+.62),(u*3,v*3,2),col='6e7080',b=.14)
    fin(r,base+lid,zb-1.05,none(k),O=tl)

plan('surge-router|B36p+|chute|trafo')
@b('surge-router')
def srouter(r):
    """평평한 가운데 판을 두른 비탈 고리와, 그 고리에서 네 변으로 내려가는 귀. 귀 사이의 네 귀퉁이를 두꺼운 금빛 덮개가 채운다. 덮개의 귀퉁이는 비스듬히 깎여 있다"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('989aa4','4a4b53')); go=k.mid('ffd27e','d4806b'); r.mc=gl; tl=k.tile(EDGE)-auto.corner(k,EDGE,.85); ze,z1=7.15,8.55; r12,r8=oct_(12.2,8.9),oct_(8.7,6.1); base=prism(tl,0,ze)+loft(tl,ze,r12,z1); ring=loft(r12,z1,r8,H-.24); body=base+ring
    r.metal('몸체',base-seat(r12,z1),col=gl,b=.15); r.metal('비탈 고리',ring,(0,0,4),col=gl,b=.15); r.metal('가운데 판',plate(oct_(7.9,5.5),H-.5,H,.12),(0,0,8),col='6e7080',b=.05)
    c=pp((5.6,17),(5.6,16),(1.7,12.1),(8.6,12.1),(12.1,8.6),(12.1,1.7),(16,5.6),(17,5.6),(17,17))^S.grow(tl,-.02); go_=prism(c,ze-.05,40)^(prism(tl,0,ze+.42)+loft(tl,ze+.42,oct_(12.,8.),z1+.62)+prism(oct_(12.,8.),z1,z1+.62))
    for i in range(4): u,v=DIAG[(i+3)%4]; r.paint('금빛 귀퉁이 덮개',turn(go_,i),go,(u*3,v*3,3),b=.13)
    r.ac=go; fin(r,body,ze-1.05,none(k),O=tl)

def gpan(w,h,d):
    """가로 홈이 파인 두꺼운 장갑 뚜껑: 귀를 깎은 바탕판, 홈 셋이 파인 솟은 판, 네 귀의 볼트와 아래의 손잡이 턱"""
    c=min(w,h)*.16; g=min(w,h)*.13; hh=h-.1-2*g; P=octy(w-2*g,hh,c*.8,0,d*.92,.05+g); n=3; s=hh/(n+1)
    for i in range(n): z=.05+g+s*(i+1); P=P-poly_y([(d*.62,z-.05),(d*2,z-.05-d*.55),(d*2,z+.05+d*.55),(d*.62,z+.05)],-w*.5+g+.32,w*.5-g-.32)
    return [(octy(w,h-.1,c,0,d*.5,.05),'self',.08),(P,'self',.06)]+[(cyl((d*.45,y*(w/2-c*.62),z),(d*.66,y*(w/2-c*.62),z),.14,6),'steel',0) for y in(-1,1) for z in(.05+c*.7,h-.05-c*.7)]
def solen(w,h,d):
    """가로로 누운 굵은 코일: 바탕판에서 불룩하게 나온 구리 권선, 양 끝의 테와 위로 올라가는 단자 기둥"""
    r=min(h*.33,1.75); z=h*.46; xc=d*.96-r; a=w/2-.42; box=bx(.02,d*.97,-w,w,.1,h-.1); n=max(int((2*a-.7)/.62),3); s=(2*a-.7)/n; L=[(octy(w,h-.1,.3,0,d*.3,.05),'mid',.08),(cyl((xc,-a+.2,z),(xc,a-.2,z),r*.8,16)^box,'dark',0)]
    L.append((union([cyl((xc,-a+.35+s*(i+.5)-s*.36,z),(xc,-a+.35+s*(i+.5)+s*.36,z),r*.97,16) for i in range(n)])^box,'copper',0)); L.append((union([cyl((xc,y-.17,z),(xc,y+.17,z),r*1.16,16) for y in(-a+.17,a-.17)])^box,'light',0))
    return L+[(cyl((d*.55,y*a*.62,z+r*.55),(d*.55,y*a*.62,h-.12),.16,8),'steel',0) for y in(-1,1)]+[(cyl((d*.55,y*a*.62,h-.62),(d*.55,y*a*.62,h-.34),.27,8),'accent',0) for y in(-1,1)]
def windb(w,h,d):
    """벽에 반쯤 묻힌 굵은 세로 권선: 위아래의 철심 판 사이에 구리 권선이 서고 검은 절연 띠가 감겨 있다"""
    n=max(int(w/1.55),2); s=w/n; r=min(s*.43,.95); xc=d*.95-r; box=bx(.02,d*.97,-w,w,0,h); m=max(int(h/1.7),2); L=[(bx(0,d*.98,-w/2,w/2,0,h*.1)+bx(0,d*.98,-w/2,w/2,h*.9,h),'mid',.06)]; Y=[-w/2+s*(i+.5) for i in range(n)]
    return L+[(union([cyl((xc,y,h*.08),(xc,y,h*.92),r*.93,14) for y in Y])^box,'copper',0),(union([cyl((xc,y,z-.1),(xc,y,z+.1),r,14) for y in Y for z in np.linspace(h*.1,h*.9,m+2)[1:-1]])^box,'dark',0)]
def iris(w,h,d):
    """위상 빛이 새어 나오는 팔각 창: 네 귀를 볼트로 죈 바탕판, 두꺼운 팔각 테, 안쪽의 색 유리와 그 앞의 가는 살"""
    r=min(w,h)*.42; z=h*.5; oc=lambda q,x0,x1:poly_x([(q*math.cos(a),z+q*math.sin(a)) for a in (np.arange(8)+.5)*math.pi/4],x0,x1); c=.35; L=[(octy(w,h-.1,c,0,d*.32,.05),'mid',.08),(oc(r,d*.2,d*.94)-oc(r*.72,d*.1,9),'light',.09),(oc(r*.73,0,d*.42),'accent',0),(union([bx(d*.52,d*.74,y-.08,y+.08,z-r*.68,z+r*.68) for y in(-r*.25,r*.25)]+[bx(d*.5,d*.72,-r*.68,r*.68,z-.08,z+.08)]),'dark',.02)]
    return L+[(cyl((d*.25,y*(w/2-.42),t),(d*.5,y*(w/2-.42),t),.16,6),'steel',0) for y in(-1,1) for t in(.5,h-.5)]
SD.KIT.update(gpan=gpan,solen=solen,windb=windb,iris=iris)
plan('block-3|A32p|gpan3 vent2 gpan3|vent2 gpan3 vent2')
@b('block-3')
def block3(r):
    """세 칸 포탑의 받침. 비탈진 갓 위의 평평한 판에 톱니 모양의 도는 고리가 앉고, 판의 네 귀퉁이에는 사다리꼴 판, 변마다 마름모 판이 하나씩 박혀 있다. 고리 속은 얕게 파여 포탑 머리의 축이 앉는다"""
    k,H=r.k,r.H; r.mc=k.rgb('989aa4'); tl=k.tile(EDGE)-auto.corner(k,EDGE,.5); zp=H-.72; ze=zp-2.35; pl=oct_(40,36.5); out=ring4((-22,28),(-13.5,28),(-8.5,23),(8.5,23),(13.5,28),(22,28)); hol=ring4((-12,15.6),(-8.5,12),(-5.5,12),(0,17.5),(5.5,12),(8.5,12),(12,15.6))+union2([disc(x*4.13,y*4.13,1.16,20) for x,y in DIAG])
    body=prism(tl,0,ze)+loft(tl,ze,pl,zp)-prism(S.grow(hol,.02),zp-.34,99); r.metal('몸체',body,col='989aa4',b=.2); r.metal('톱니 고리',plate(out-hol,zp-.5,H,.17),(0,0,6),col='b0b9c0',b=.06)
    tz=pp((-36,32.4),(-36,25.4),(-34,23.4),(-23.4,34),(-25.4,36),(-32.4,36)); di=pp((-4.3,32),(0,36.3),(4.3,32),(0,27.7))
    for i in range(4): u,v=DIAG[i]; r.metal('귀퉁이 사다리꼴 판',turn(plate(tz,zp-.3,zp+.42,.14),i),(u*3,v*3,4),col='b0b9c0',b=.05); u,v=SIDE[i]; r.metal('마름모 판',turn(plate(di,zp-.3,zp+.42,.14),i),(u*3,v*3,4),col='b0b9c0',b=.05)
    fin(r,body,ze-1.35,none(k),O=tl)

plan('copper-wall|A32p|slab|slab')
@b('copper-wall')
def copw1(r):
    """구리 방벽 한 칸: 귀퉁이가 깎인 비탈 갓 위에 귀퉁이만 살짝 깎인 네모 판 하나. 갓 아래로는 밑이 조금 벌어진 벽을 두고, 변마다 파인 칸에 볼트로 죈 장갑판 한 장을 끼운다"""
    k,H=r.k,r.H; k.fam=np.where(k.fam>=0,0,-1); mid,lit='b18768','c8a58f'; r.mc=k.rgb(mid); tl=oct_(16,13.4)^k.tile(EDGE); zp=H-.52; ze=zp-1.25; body=prism(tl,0,ze)+loft(tl,ze,oct_(12.1,9.3),zp); r.metal('몸체',body,col=mid,b=.15); r.metal('가운데 판',plate(oct_(8.25,5.2),zp-.3,H,.13),(0,0,5),col=lit,b=.05)
    fin(r,body,ze-.95,none(k),O=tl)

plan('phase-conduit|C34p|iris|flange')
@b('phase-conduit')
def phcond(r):
    """회색 비탈 지붕의 꼭대기에 파란 깃이 비탈을 이어 낮게 솟고, 그 안쪽은 얕은 팔각 그릇이며 바닥에 둥근 판이 있다. 벽에는 위상 코일과 관 이음"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('b0b9c0','6e7080')); bl=k.mid('88a4ff','5757c0'); r.mc=gl; tl=k.tile(EDGE)-auto.corner(k,EDGE,.4); z1=H-.95; ze=z1-1.3; foot,rim=oct_(12.2,8.8),oct_(8.4,5.8); inn=S.grow(rim,-.1); bowl=loft(oct_(5.3,2.3),H-1.15,S.grow(rim,-.2),H+.01)
    base=prism(tl,0,ze)+loft(tl,ze,foot,z1)-prism(inn,H-1.7,99); r.metal('몸체',base,col=gl,b=.15); r.paint('파란 깃',loft(foot,z1,rim,H)-prism(inn,-1,99),bl,(0,0,4),b=.11); r.metal('안쪽 그릇',prism(S.grow(inn,-.01),H-1.7,H-.05)-bowl,(0,0,7),col=gl,b=.05); r.metal('둥근 바닥판',plate(disc(0,0,1.2,24),H-1.3,H-.93,.1),(0,0,10),col='989aa4',b=.04)
    r.ac=bl; fin(r,base+prism(inn,0,H-1.1),ze-.95,none(k),O=tl)

plan('power-node|A32p|solen|terml')
@b('power-node')
def pnode(r):
    """팔각 말뚝 위의 회색 비탈 지붕, 그 꼭대기 모서리에 끼운 낮은 노란 고리와 고리 안의 둥근 접속 단추"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('b0b9c0','6e7080')); r.mc=gl; tl=oct_(16,10.6)^k.tile(EDGE); z1=H-.82; ze=z1-1.3; inn=oct_(8,4.5); base=prism(tl,0,ze)+loft(tl,ze,oct_(12.35,6.85),z1)-prism(inn,z1-.16,99); r.metal('몸체',base,col=gl,b=.14); r.paint('노란 고리',plate(oct_(12,6.6)-inn,z1-.3,z1+.4,.15),'fbd267',(0,0,4),b=.06); r.metal('접속 단추',plate(disc(0,0,1.03,24),z1-.3,H,.18),(0,0,7),col='b0b9c0',b=.06)
    r.ac=k.rgb('fbd267'); fin(r,base,ze-.95,none(k),O=tl)

plan('power-node-large|A32p|windb|solen')
@b('power-node-large')
def pnodel(r):
    """팔각 말뚝 위의 회색 비탈 지붕, 꼭대기에 반쯤 묻힌 굵은 노란 고리, 고리 속 낮은 바닥의 팔각 접속판. 여덟 벽에 변압기 권선과 단자가 번갈아 들어 있다"""
    k,H=r.k,r.H; gl=tint(k,k.hexs('b0b9c0','6e7080')); r.mc=gl; tl=oct_(32,14.7)^k.tile(EDGE); z1=H-.72; ze=z1-1.8; inn=oct_(19,5.5); base=prism(tl,0,ze)+loft(tl,ze,oct_(26.4,9.8),z1)-prism(inn,z1-.3,99); r.metal('몸체',base,col=gl,b=.18); r.paint('노란 고리',plate(oct_(26,9.5)-inn,z1-.5,z1+.5,.24),'fbd267',(0,0,5),b=.08); r.metal('팔각 접속판',plate(oct_(12,3.6),z1-.5,H,.22),(0,0,9),col='b0b9c0',b=.07)
    r.ac=k.rgb('fbd267'); fin(r,base,ze-1.1,none(k),O=tl,dg='gpan')

plan('tungsten-wall|A|facet|facet')
@b('tungsten-wall')
def tungw1(r):
    """텅스텐 방벽 한 칸: 귀퉁이가 크게 깎인 비탈 갓과 평평한 테, 그 위의 밝은 팔각 판. 곧은 벽의 파인 칸에 네 면이 비탈진 장갑판이 물려 있다"""
    k,H=r.k,r.H; k.fam=np.where(k.fam>=0,0,-1); mid,lit='6e7080','989aa4'; r.mc=k.rgb(mid); r.ac=k.rgb(lit); tl=oct_(16,12.6)^k.tile(EDGE); zp=H-.5; ze=zp-2.9; body=prism(tl,0,ze)+loft(tl,ze,oct_(12.15,7.2),zp); r.metal('몸체',body,col=mid,b=.15); r.metal('가운데 판',plate(oct_(7.2,3.6),zp-.3,H,.13),(0,0,5),col=lit,b=.05)
    fin(r,body,ze-.42,none(k),O=tl,cc=.75,st='C',ic=.14,un=.18)

def junk(w,h,d):
    """고철 땜질: 크기와 기울기가 제각각인 헌 철판 네 장을 겹쳐 대고 볼트로 박았다"""
    g=np.random.default_rng(int(w*37)+int(h*53)); box=bx(.0,d*.98,-w/2,w/2,.04,h-.04); L=[(bx(0,d*.3,-w/2,w/2,.04,h-.04),'dark',.06)]
    for i,(y,z,a,c_,mt,x1) in enumerate(((-.24,.31,.62,.58,'self',.56),(.27,.68,.6,.56,'light',.7),(-.27,.76,.5,.44,'mid',.82),(.25,.25,.54,.42,'self',.88))):
        t=float(g.uniform(2.,6.))*(1 if i%2 else -1); ww,hh=w*a,h*c_; m=bx(d*.1,d*x1,-ww/2,ww/2,-hh/2,hh/2).rotate((t,0,0)).translate((0,y*w,z*h)); L.append((m^box,mt,.07)); q=[(sy*(ww/2-.3),sz*(hh/2-.3)) for sy,sz in((-1,-1),(1,1),(-1,1),(1,-1))][:4 if i%2 else 3]; ct,st=math.cos(math.radians(t)),math.sin(math.radians(t))
        L.append((union([cyl((d*(x1-.1),y*w+a_*ct-b_*st,z*h+a_*st+b_*ct),(d*(x1+.1),y*w+a_*ct-b_*st,z*h+a_*st+b_*ct),.14,6) for a_,b_ in q])^box,'steel',0))
    return L
SD.KIT.update(junk=junk)
plan('scrap-wall-gigantic|A|junk3 vent2 pipeb2 junk3|junk3 fan3 slab2 junk3')
@b('scrap-wall-gigantic')
def scrapg(r):
    """네 단으로 낮게 솟은 고철 방벽: 바깥 비탈, 변마다 넓은 마디가 있는 고리 띠, 귀퉁이가 튀어나온 둘째 고리로 올라가는 비탈 네 개와 귀퉁이의 평평한 판, 다시 비탈, 가운데의 두 겹 테"""
    k,H=r.k,r.H; k.fam=np.where(k.fam>=0,0,-1); mid,lit='9a9fb4','b1c6d1'; sl=k.mid(lit,'75788e'); r.mc=k.rgb(mid); r.ac=k.rgb(lit); tl=k.tile(EDGE)-auto.corner(k,EDGE,.6); ze,z1,z2,z3=9.3,14.05,15.4,16.55
    Ao=ring4((-43.5,52),(-15.5,52),(-11.5,56),(11.5,56),(15.5,52),(43.5,52)); Ai=ring4((-40.5,48),(-15.5,48),(-11.5,44),(11.5,44),(15.5,48),(40.5,48)); Bo=ring4((-31.5,36),(-28.5,36),(-24.5,32),(24.5,32),(28.5,36),(31.5,36)); Bi,Co,Ci=oct_(28,16.5),oct_(16,12.5),oct_(12,8.5)
    base=prism(tl,0,ze)+loft(tl,ze,oct_(52.3,43.8),z1)+prism(Ao,z1-2.2,z1); rp=M.hull_points(np.array([(x,y,z) for x in(-7,7) for y,z in((12.05,z1-.3),(12.05,z1),(8.,z2-.02),(7.6,z2-.02),(7.6,z1-.3))])); step=prism(Bo,z1-.05,z2)+union(around(rp)); top=loft(Bi,z2,Co,z3); body=base+step+top
    r.metal('몸체',base-prism(S.grow(Bo,-.5),z1-.6,99),col=sl,b=.2); r.metal('둘째 단',step-prism(S.grow(Bi,-.4),z2-.6,99),(0,0,4),col=sl,b=.14); r.metal('셋째 단',top,(0,0,8),col=sl,b=.16)
    r.metal('바깥 고리 띠',plate(Ao-Ai,z1-.3,z1+.5,.14),(0,0,3),col=mid,b=.06); r.metal('둘째 고리',plate(Bo-Bi,z2-.3,z2+.38,.13),(0,0,6),col=mid,b=.06); r.metal('안쪽 테',plate(Co-Ci,z3-.3,z3+.36,.12),(0,0,10),col=mid,b=.05); r.metal('가운데 판',plate(S.grow(Ci,-.05),z3-.3,H,.16),(0,0,12),col=lit,b=.06)
    c=pp((-47.6,28.4),(-39.9,28.4),(-28.4,39.9),(-28.4,47.6),(-40.3,47.6),(-47.6,40.3))
    for i in range(4): u,v=DIAG[i]; r.metal('귀퉁이 평판',turn(plate(c,z1-.3,z1+.42,.14),i),(u*3,v*3,4),col=lit,b=.06)
    fin(r,body,ze-.5,none(k),O=tl,st='C',ic=.16,un=.2)

plan('reinforced-block-4|A32p|gpan3 vent2 gpan3|bxrib2 gpan3 bxrib2')
@b('reinforced-block-4')
def rb4(r):
    """톱니 윤곽의 처마 비탈 위에, 구멍 여덟이 뚫린 낮은 테가 놓이고 구멍으로는 밖으로 기운 바닥이 보인다. 가운데 팔각 둔덕은 대각선으로 엇갈린 X자 비탈길 둘이 가르며, 갈라진 꼭대기에 십자 판이 남는다"""
    k,H=r.k,r.H; r.mc=k.rgb('6e7080'); sl=tint(k,k.hexs('989aa4','4a4b53')); arm_c='7f818c'; O=ring4((-45.5,64),(-22.5,64),(-15.5,57),(-12.5,57),(-5.5,64),(5.5,64),(12.5,57),(15.5,57),(22.5,64),(45.5,64))^k.tile(EDGE); fo=ring4((-39.5,53),(-31.5,53),(-19.5,41),(-16.5,41),(-9.5,48),(9.5,48),(16.5,41),(19.5,41),(31.5,53),(39.5,53)); fi=ring4((-25,36.5),(-15.5,27),(-9.5,33),(9.5,33),(15.5,27),(25,36.5)); zd=10.45; ze=zd-2.45; zf=zd+.62; zt=H-.42
    p1=pp((-9,41.5),(-9,39.5),(-6.5,37),(6.5,37),(9,39.5),(9,41.5),(6.5,44),(-6.5,44)); p2=pp((31,42.5),(31,39.5),(39.5,31),(42.5,31),(46,34.5),(46,37.5),(37.5,46),(34.5,46)); holes=union2(around(p1)+around(p2)); base=prism(O,0,ze)+loft(O,ze,S.grow(fo,.1),zd)
    k1=prism(S.grow(p1,.03),-1,99)^ramp(9.2,zd+.2,11.05,zd-.55); k2=turn(prism(S.grow(turn(p2,1),.03),-1,99)^ramp(12.3,zd+.2,14.8,zd-.55).rotate((0,0,45.)),3); base=base-union(around(k1)+around(k2))
    d0,d1,w=16.5/math.sqrt(2)/4,61.5/math.sqrt(2)/4,11.5/math.sqrt(2)/4; zr=lambda d:zt-(d-d0)/(d1-d0)*(zt-zd-.06); fr=loft(oct_(33.2,9.6),zd-.02,oct_(24.3,5.6),zt); cut=dg(*[(d,s_*w,z) for s_ in(-1,1) for d,z in((d0,zr(d0)),(d1+1,zr(d1+1)),(d0,40.),(d1+1,40.))]); arm=dg(*[(d,s_*w,z) for s_ in(-1,1) for d,z in((d0-.3,zr(d0)-.02),(d0,zr(d0)),(d1-.05,zr(d1-.05)),(d1-.05,zd-.4),(d0-.3,zd-.4))]); hill=fr-union(around(cut)); arms=union(around(arm))-prism(pp((0,14),(14,0),(0,-14),(-14,0)),-1,99)
    top=union2([pp((-5.5,24),(5.5,24),(9,20.5),(2.5,14),(-2.5,14),(-9,20.5)),pp((5.5,-24),(-5.5,-24),(-9,-20.5),(-2.5,-14),(2.5,-14),(9,-20.5)),pp((24,5.5),(24,-5.5),(20.5,-9),(14,-2.5),(14,2.5),(20.5,9)),pp((-24,-5.5),(-24,5.5),(-20.5,9),(-14,2.5),(-14,-2.5),(-20.5,-9)),pp((0,16.5),(16.5,0),(0,-16.5),(-16.5,0))])
    r.metal('몸체',base-prism(S.grow(oct_(33,9.5),-.5),zd-.7,99),col=sl,b=.17); r.metal('구멍 난 테',plate((fo-fi)-holes,zd-.35,zf,.16),(0,0,3),col='6e7080',b=.06); r.metal('팔각 둔덕',hill-arms,(0,0,6),col=sl,b=.16)
    for i in range(4): u,v=DIAG[(i+3)%4]; r.metal('X자 비탈길',turn(arm-prism(pp((0,14),(14,0),(0,-14),(-14,0)),-1,99),i),(u*4,v*4,7),col=arm_c,b=.14)
    r.metal('십자 판',plate(top,zt-.3,H,.14),(0,0,11),col='6e7080',b=.06)
    fin(r,base+hill+arms,ze-1.35,none(k),O=O,dg='slab',dgi=1.6,mg=-.25)
