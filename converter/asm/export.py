"""조립한 건물을 게임 묶음(pack.py)이 읽는 자료로 쓴다. 사용: export.py 이름 [이름...] | all"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np, math, pickle, time, recipes, dress as D, forge as S, kit

B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))); TALL=3.; ERR=(.12,.30,.80)
def scale(W): return 4 if W<=64 else 3 if W<=96 else 2
def far(parts,uv,lift=0.):
    """먼 거리용: 모서리를 깎지 않은 부품을 합쳐 단계별로 줄인다. 줄인 면은 원래 면보다 오차만큼 속으로 들어갈 수 있으므로 그늘은 그만큼(lift가 더 크면 그만큼) 바깥에서 잰다. lift를 준 넓은 벽은 줄이면서 조금 기운 면의 법선을 바로 세운다(반사된 지평선이 띠로 비치지 않게)"""
    import meshoptimizer as mo
    V=[];F=[];Q=[]; n=0
    for i,p in enumerate(parts): v,f=S.mesh_of(p.m); V.append(v); F.append(f+n); Q.append(np.full(len(f),i)); n+=len(v)
    V,F,Q=map(np.concatenate,(V,F,Q)); P=V[F]; sc=D.scene(P); fn=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); ar=np.linalg.norm(fn,axis=1); ok=ar>1e-7; fn/=np.maximum(ar,1e-12)[:,None]; vis=D.seen(sc,P,fn,ok); k=vis&~((P[...,2].max(1)<.02)&(fn[:,2]<-.5)); F,Q=F[k],Q[k]
    out=[];ids={};L=[]; own=np.zeros(len(V),int); own[F.ravel()]=np.repeat(Q,3); prev=F.reshape(-1).astype(np.uint32); I=prev
    for e in ERR:
        dst=np.zeros(len(I),np.uint32); r=np.zeros(1,np.float32); m=mo.simplify(dst,I,V.astype(np.float32),target_index_count=3,target_error=e,options=mo.SIMPLIFY_ERROR_ABSOLUTE|mo.SIMPLIFY_PRUNE,result_error=r); J=dst[:m]
        if m<3 or m>len(prev): J=prev
        prev=J; T=J.reshape(-1,3); A=V[T]; g=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]); l=np.linalg.norm(g,axis=1); T,A,g,l=T[l>1e-9],A[l>1e-9],g[l>1e-9],l[l>1e-9]; g/=l[:,None]; g=np.where(np.abs(g).max(1,keepdims=True)>.99,np.round(g),g) if lift else g; c=A.mean(1,keepdims=True); ao=D.rays(sc,(A*.8+c*.2+g[:,None]*max(e,lift)).reshape(-1,3),np.repeat(g,3,0),40,9.); idx=[]
        for t in range(len(T)):
            u=uv[own[T[t,0]]]
            for j in range(3):
                key=(int(T[t,j]),*np.round(g[t]*20).astype(int),round(float(ao[t*3+j])*12)); q=ids.get(key)
                if q is None: q=ids[key]=len(out); out.append([*A[t,j],*u,*g[t],ao[t*3+j]])
                idx.append(q)
        L.append(idx)
    return np.array(out),L
def heightmap(P,W,H):
    """위에서 본 높이(원본 한 픽셀에 네 칸). 세워진 면을 스치는 빛줄기가 엉뚱한 값을 내는 일이 있어 윗면만 쓴다"""
    n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); T=P[n[:,2]>1e-4*np.linalg.norm(n,axis=1)]; Z=np.zeros((H*4,W*4)); S_=np.stack([(T[...,0]+W/8)*16,(H/8-T[...,1])*16],-1)
    for t,z in zip(S_,T[...,2]):
        x0,y0=np.maximum(np.floor(t.min(0)-.5).astype(int),0); x1,y1=np.ceil(t.max(0)+.5).astype(int); x1,y1=min(x1,W*4),min(y1,H*4)
        if x1<=x0 or y1<=y0: continue
        X,Y=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5); a,b,c=t; d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(d)<1e-9: continue
        l1=((b[1]-c[1])*(X-c[0])+(c[0]-b[0])*(Y-c[1]))/d; l2=((c[1]-a[1])*(X-c[0])+(a[0]-c[0])*(Y-c[1]))/d; l3=1-l1-l2; k=(l1>=-1e-6)&(l2>=-1e-6)&(l3>=-1e-6); s=np.s_[y0:y1,x0:x1]; Z[s]=np.where(k,np.maximum(Z[s],l1*z[0]+l2*z[1]+l3*z[2]),Z[s])
    return Z
GATES={l[:-2] for l in open(B+'/solid.txt').read().split() if l.endswith('@g')}; HEADS={'laser-drill-rotator','laser-drill-top'}       # HEADS: 몸통 위에서 따로 도는 부품. 밑면이 0이고 윗면을 확정된 높이에 맞춘다
LOGI={'bridge-conveyor':9.61,'bridge-conduit':8.89,'phase-conveyor':10.2,'phase-conduit':10.2,'junction':6.78,'duct-router':8.97,'reinforced-bridge-conduit':7.84,'reinforced-liquid-junction':8.79,'surge-router':10.56,'underflow-duct':9.35}      # 한 칸짜리 물류 건물: 0.4까지 따로 만들던 것. 값은 게임에서 잰 이전 판의 높이
PARTS={'mechanical-drill-rotator':3.2,'mechanical-drill-top':4.8,'pneumatic-drill-rotator':3.2,'pneumatic-drill-top':4.8,'water-extractor-rotator':3.6,'water-extractor-top':6.2,'oil-extractor-rotator':5.4,'oil-extractor-top':6.2,'blast-drill-rotator':4.,'blast-drill-top':6.8,'cultivator-top':5.4,'turbine-condenser-rotator':5.6,'impact-drill-top':8.2,'eruption-drill-top':9.6,'large-cliff-crusher-rotator':5.2,'steam-generator-cap':8.8,'steam-generator-turbine':1.5,'vent-condenser-rotator':3.2,'thruster-top':3.8,'pulverizer-rotator':2.6,'pulverizer-top':9.74}      # 몸통 속이나 위에서 따로 움직이는 부품의 두께. 윗면 높이는 게임의 확정값(tops.txt)
recipes.PEAK.update(LOGI); recipes.PEAK.update(PARTS); HEADS|=set(PARTS)
KEEP={'shock-mine'}      # 이전 판의 모양을 그대로 쓰는 것(포탑 머리와 함께). 다시 만들지 않을 뿐, 자료는 조립한 것이므로 이름표(asm.txt)에는 넣는다
RINGS={'phase-conveyor','phase-conduit'}      # 고리가 몸통과 따로 움직이는 건물: 고리는 이름@r로 따로 담는다
import auto, layered, glob, importlib
for _f in sorted(glob.glob(os.path.dirname(os.path.abspath(__file__))+'/hand_*.py')):      # 손으로 고친 조립법
    try: importlib.import_module(os.path.basename(_f)[:-3])
    except Exception as _e: print('조립법 파일을 읽지 못함',os.path.basename(_f),type(_e).__name__,_e,flush=True)
    else:
        import side as _s; _m=sys.modules[os.path.basename(_f)[:-3]]; [_s.KIT.setdefault(_k,_v) for _k,_v in getattr(_m,'MY',{}).items()]
MORE={'vent-condenser-bottom':5.6}; recipes.PEAK.update(MORE); HANG={'vent-condenser'}      # 다른 층이 몸통인 건물의 받침, 벽 위에 걸쳐지는 뼈대
GLARE={'wave':'wave-top','tsunami':'tsunami-top','sublimate':'sublimate-top','spore-press':'spore-press-top','slag-incinerator':'slag-incinerator-top'}      # 창 위에 따로 그려진 유리 반사 줄
def names():
    """조립할 그림 전부. 문이 달린 건물은 문이 열린 모양도"""
    L=[l for l in open(B+'/solid.txt').read().split() if '@' not in l]+[n for n in recipes.BOOK]; L+=list(auto.FRAMES)+list(LOGI)+list(PARTS)+list(MORE); L=sorted(set(n for n in L if n in kit.reg)-KEEP); return [x for n in L for x in((n,n+'@g') if n in GATES else (n,n+'@r') if n in RINGS else (n,))]
def assemble(r):
    n=r.name
    if n in recipes.BOOK: recipes.BOOK[n](r)
    elif n in auto.FRAMES: auto.frame(r)
    else:
        auto.build(r)
        if r.gate: auto.gate(r)
    D.GROUND=not r.air
def well(r,p,m,z):
    """유리가 깊은 우물 바닥에 깔리지 않게, 조립법이 창 높이(r.win)를 정해 준 건물은 유리를 그 높이에 놓고 우물 전체를 덮는다"""
    from scipy import ndimage as ndi
    if getattr(r,'pane',None) is not None: return m,r.pane/TALL       # 비탈에 난 창처럼 조립법이 유리 높이를 따로 정해 준 것
    w=getattr(r,'win',None); u=m.shape[0]//p.shape[0]; P=np.repeat(np.repeat(p,u,0),u,1); ring=ndi.binary_dilation(P,iterations=2*u)&m
    if w is None or not ring.any() or np.percentile(z[ring],35)>w-1.2: return m,None
    q=ndi.binary_propagation(ndi.binary_erosion(P,iterations=u)&(z<w-.3),mask=(z<w-.3)&ndi.binary_dilation(P,iterations=5*u)); return m&~q,w/TALL
def one(n,verbose=True):
    t=time.time(); full=n; gate=n.endswith('@g'); ring=n.endswith('@r'); n=n[:-2] if gate or ring else n; r=recipes.Rig(n,gate,'ring' if ring else None); assemble(r); W,H=r.k.W,r.k.H; s=scale(W); o=D.dress(r.P,(H*s,W*s),verbose=verbose); uv=D.cell(o.six,o.sn,H*s); t1,t2=D.textures(o)
    ex=lambda P:np.stack([P[...,0]*4+W/2,H/2-P[...,1]*4,P[...,2]/TALL],-1); nm=lambda N:(lambda q:q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1e-9))(N*[1,1,TALL])
    tri=np.concatenate([ex(o.P),o.uv/s,np.repeat(o.sw[:,None,None]/255.,3,1),nm(o.N)],-1)
    z=heightmap(o.P,W,H); m=z>.05
    v,L=far(r.P,uv,getattr(r,'lift',0.)); f=np.concatenate([ex(v[:,:3]),v[:,3:5]/s,nm(v[:,5:8]),v[:,8:9]],1); os.makedirs(B+'/cachel',exist_ok=True)
    if n in GATES:       # 화물이 드나드는 문이 있는 건물: 네 변을 따로 갈아 끼울 수 있게 대각선에서 나눈다. 0 오른쪽(나가는 문), 2 왼쪽(들어오는 문)
        import shape as OLD; tri=np.concatenate([OLD.wedge(tri,W/2,H/2,j) for j in((2,0) if gate else range(4))])
    pane=None
    if r.glass or n in GLARE:
        import fine as F, sv; a2=r.k.a
        if n in GLARE: a2=a2.copy(); a2[sv.G.place(kit.get(n+'-liquid'),H,W)[...,3]>127]=0; a2[sv.G.place(kit.get(GLARE[n]),H,W)[...,3]>60]=[255,255,255,255]
        q=S.Skin(); U,at=well(r,F.glass(a2)[0],m,z); q.U=U.astype(int); pane=F.pane_mesh(a2,q,z/TALL,False,4,at)
    os.makedirs(B+'/win',exist_ok=True); wf=f'{B}/win/{full}.txt'
    if getattr(r,'win',None) is not None: open(wf,'w').write('%.2f'%r.win)
    elif os.path.exists(wf): os.remove(wf)
    n=full; pickle.dump((tri,t1,t2,m,(z/TALL).astype(np.float32),pane,r.k.o.score,r.k.fold),open(f'{B}/cache/{n}.pkl','wb'),4)
    if not gate: pickle.dump((f,L,len(tri)),open(f'{B}/cachel/{n}.pkl','wb'),4)
    msg=f'{n} 높이 {z.max():.2f}/{r.H:.2f} 부품 {len(r.P)} 삼각형 {len(tri)} 먼 단계 {[len(x)//3 for x in L]} 그림 {t1.shape} {time.time()-t:.1f}s'; print(msg,flush=True); return r,o,msg
def windows():
    """몸통에 뚫린 창의 높이(window.txt)에서 조립한 건물만 새 값으로 바꾼다"""
    from scipy import ndimage as ndi
    p=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/../assets/window.txt'; D_={l.split()[0]:l.split()[1] for l in open(p) if l.strip() and l.split()[1]!='-'}; A={}
    def inner(h): cc,_=ndi.label(h); return (cc>0)&~np.isin(cc,list(set(np.unique(np.concatenate([cc[0],cc[-1],cc[:,0],cc[:,-1]])))))
    for n in open(B+'/asm.txt').read().split():
        if '@' in n or n in HEADS or n in recipes.TURN or n in KEEP: continue
        c=pickle.load(open(f'{B}/cache/{n}.pkl','rb')); m,z=c[3],c[4]; cc,_=ndi.label(~m); rim=set(np.unique(np.concatenate([cc[0],cc[-1],cc[:,0],cc[:,-1]]))); hole=(cc>0)&~np.isin(cc,list(rim)); D_.pop(n,None)
        if os.path.exists(f'{B}/win/{n}.txt'): D_[n]=open(f'{B}/win/{n}.txt').read()
        elif hole.sum()>=40:       # 구멍이 여럿이면 가장 낮은 테에 맞춘다(속의 유체와 부품이 낮은 구멍 위로 떠오르지 않게)
            h,_=ndi.label(hole); L=[np.percentile(z[ndi.binary_dilation(h==i,iterations=3)&m],50)*3 for i in np.unique(h[hole]) if (h==i).sum()>=20]; D_[n]='%.2f'%(min(L) if L else np.percentile(z[ndi.binary_dilation(hole,iterations=3)&m],50)*3)
        a=kit.get(n)[...,3]; ys,xs=np.where(inner(a<100)); H,W=a.shape       # 원본 그림에서 뚫린 자리가 가운데에서 얼마나 먼 곳까지 있는지(반너비에 대한 비율)
        if len(xs)>3: A[n]=float(max(abs(xs+.5-W/2).max()/(W/2),abs(ys+.5-H/2).max()/(H/2)))
    open(p,'w').write(''.join(f'{a} {D_.get(a,"-")}'+(f' {A[a]:.3f}' if a in A else '')+'\n' for a in dict.fromkeys(list(D_)+list(A))))
def lifts():
    """함께 쓰는 부품의 높이 차이를 tops.txt의 # heads 앞에 적는다(heads.py는 # heads 뒤만 다시 쓴다)"""
    p=B+'/../assets/tops.txt'; L=open(p).read().rstrip('\n').split('\n'); i=L.index('# heads') if '# heads' in L else len(L); j=L.index('# units') if '# units' in L else i
    U=[f'{u} {n} {v:.2f}' for u,q in sorted(recipes.LIFT.items()) for n,v in sorted(q.items())]; open(p,'w').write('\n'.join(L[:j]+(['# units']+U if U else [])+L[i:])+'\n')
def lists():
    """묶음 프로그램(pack.py)이 읽는 이름표: 조립한 것, 머리와 회전체, 몸통, 걸치는 뼈대"""
    for f,L in(('asm',[n for n in names()+sorted(KEEP) if os.path.exists(f'{B}/{"cache" if "@" in n else "cachel"}/{n}.pkl')]),('asmhead',HEADS),('asmsolid',set(LOGI)|set(MORE)),('asmhang',HANG)): open(f'{B}/{f}.txt','w').write('\n'.join(sorted(L)))
    windows(); lifts()
if __name__=='__main__':
    N=names() if sys.argv[1:]==['all'] else sys.argv[1:]; [one(n) for n in N]; lists()
