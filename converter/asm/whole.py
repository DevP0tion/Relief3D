"""유닛이나 포탑 하나를 게임처럼 조립한 채점용 그림: python local/models.py --whole 이름
자리는 게임이 그린 호출(converter/rest.tsv의 draw 줄), 높이는 조립법과 게임이 쓰는 규칙(Scene.stand, tops.txt)에서 온다"""
import sys,os,copy,json; import numpy as np, batch as B, export as E, recipes, dress as D, look, kit; from PIL import Image,ImageDraw,ImageFont
C=kit._B; SKIP={'circle','particle','circle-shadow','circle-end'}; BG=np.array([44,34,58])/255
def own(n,e):
    """똑같은 그림을 함께 쓰는 이름들 가운데 이 유닛의 것(게임의 Entry.of와 같다)"""
    q=[t for t in kit.reg if kit.reg[t][1:6]==kit.reg[e][1:6] and (t==n or t.startswith(n+'-'))] if e in kit.reg else []; return e if e in q or not q else min(q,key=len)
def rows(n):
    L=[l.rstrip('\n').split('\t') for l in open(C+'/rest.tsv',encoding='utf-8')]; L=[a for a in L if a[0]=='draw' and a[1]==n and int(a[14],16)&0xffffff]      # 검은 호출은 비껴 그린 그림자라 크기를 잴 때도 뺀다
    if not L: raise SystemExit(f'{n}: rest.tsv에 없는 이름')
    E={a[4] for a in L}; name={e:own(n,e) for e in E}
    for e in E:      # 외곽선까지 그려진 무기(mega의 heal-weapon-mount)는 같은 그림을 쓰는 외곽선 이름으로 적혀 있을 수 있다
        if '-outline' in e and e.replace('-outline','') not in E and e in kit.reg: name[e]=next((t for t in kit.reg if '-outline' not in t and kit.reg[t][1:6]==kit.reg[e][1:6]),name[e])
    return sorted([(float(a[2]),int(a[3]),name[a[4]],*map(float,a[5:13]),int(a[14],16),a[15]=='true') for a in L],key=lambda t:(t[0],t[1]))
def comp(n,half,s=4,cell=True):
    """게임이 그린 호출을 2D로 겹친 원본"""
    N=int(round(half*2*s)); q=np.zeros((N,N,4)); X,Y=np.meshgrid((np.arange(N)+.5)/s-half,half-(np.arange(N)+.5)/s)
    for _,_,e,x,y,w,h,a,b,c,d,col,add in rows(n):
        rgb=np.array([col&255,col>>8&255,col>>16&255])/255.; al=(col>>24)/254.
        if add or e in SKIP or e not in kit.reg or rgb.sum()<.05 or not cell and e.endswith('-cell'): continue
        t=kit.get(e).astype(float)/255; H,W=t.shape[:2]; dx,dy=X-x,Y-y; u=np.floor(((a*dx+c*dy)/w+.5)*W).astype(int); v=np.floor((.5-(b*dx+d*dy)/h)*H).astype(int); k=(u>=0)&(u<W)&(v>=0)&(v<H)
        p=np.zeros((N,N,4)); p[k]=t[v[k],u[k]]; p[...,:3]*=rgb; m=p[...,3:]*min(al,1); q[...,:3]=p[...,:3]*m+q[...,:3]*(1-m); q[...,3:]=m+q[...,3:]*(1-m)
    return q
def bg(q): return Image.fromarray(((q[...,:3]+BG*(1-q[...,3:])).clip(0,1)*255).astype(np.uint8)).resize((420,420),0)
def full(n):
    for k in(f'block-{n}-full',f'unit-{n}-full'):
        if k in kit.reg: f=kit.get(k).astype(float)/255; F=np.zeros((max(f.shape[:2]),)*2+(4,)); y,x=[(len(F)-t)//2 for t in f.shape[:2]]; F[y:y+f.shape[0],x:x+f.shape[1]]=f; F[...,:3]*=F[...,3:]; return F
    return np.zeros((4,4,4))
def tops():
    T={}
    for l in open(C+'/../assets/tops.txt',encoding='utf-8'):
        a=l.split()
        if len(a)==3 and a[0]!='#': T.setdefault(a[0],{})[a[1]]=float(a[2])
    return T
UNITS={l.split('\t')[0]:l.split('\t')[1]=='true' for l in open(C+'/dump/units.tsv',encoding='utf-8')}
def make(n):
    r=recipes.Rig(n); E.assemble(r); s=E.scale(r.k.W); return r,D.dress(r.P,(r.k.H*s,r.k.W*s),verbose=False)
def place(o,k,x,y,w,h,a,b,c,d,z,zs=1.,tilt=0.):
    """2x2 행렬에는 좌우 뒤집힘(음수 폭)이 들어 있다. tilt: 길이 방향으로 1유닛마다 올라가는 높이"""
    q=copy.copy(o); sx,sy=w/(k.W/4),h/(k.H/4); A=np.array([[a*sx,b*sy],[c*sx,d*sy]]); P,N=o.P.copy(),o.N.copy(); lx=P[...,0].copy(); P[...,:2]=P[...,:2]@A.T+[x,y]; P[...,2]=P[...,2]*zs+z+lx*tilt; N[...,:2]=N[...,:2]@np.linalg.inv(A); N[...,2]/=zs; N/=np.maximum(np.linalg.norm(N,axis=-1,keepdims=True),1e-9); q.P,q.N=P,N; return q
def build(n):
    """(부품 이름, 놓은 모델) 목록, 만들지 않은 부품"""
    unit=n in UNITS; T=tops().get(n,{}); M={}; L=[]; miss=set(); LIMB={'-foot':(-.9,0),'-leg-base':(7.2,-13.8),'-leg':(11.7,4.8),'-joint':(13.2,0)}; R=rows(n); legged=any(t[2].endswith(('-joint-base','-foot')) or t[2]==n+'-leg-base' for t in R)
    for _,_,e,x,y,w,h,a,b,c,d,col,add in R:
        if add or e in SKIP or e not in kit.reg or (col&0xffffff)==0 or '-outline' in e or '-cell' in e or '-treads' in e or e.endswith(('-heat','-glow','-liquid')) or not unit and T.get(e)==0: continue
        have=e in recipes.BOOK or not unit and e not in recipes.TURN and os.path.exists(f'{C}/cachel/{e}.pkl')
        if not have: miss.add(e); continue
        if e not in M: M[e]=make(e)
        r,o=M[e]; H=float(o.P[...,2].max()); z=0.; zs=1.; tilt=0.; k=next((k for k in LIMB if e.endswith(k)),None) if unit and legged else None
        if k: z,g=LIMB[k]; tilt=g/(r.k.W/4)
        elif unit: z=recipes.LIFT.get(n,{}).get(e,0.)
        elif e in T: z=T[e]-H
        else: zs=T.get('%'+e,1.)
        L.append((e,place(o,r.k,x,y,w,h,a,b,c,d,z,zs,tilt)))
    return L,sorted(miss)
def over(n,L,out):
    """위에서 본 윤곽을 원본과 겹쳐 견준 그림. 겹침 = 둘 다 있는 넓이 / 어느 하나라도 있는 넓이(팀 색 칸은 뺀다)"""
    import cv2; s=16; T=[(e,o) for e,o in L]; R=rows(n); half=max(max(abs(t[3])+abs(t[5])/2,abs(t[4])+abs(t[6])/2) for t in R if t[2] in kit.reg and t[2] not in SKIP)*1.06; half=max(half,max(np.abs(o.P[...,:2]).max() for _,o in T)*1.03); N=int(half*2*s)
    a=comp(n,half,s,False)[...,3]>.5; m=np.zeros((len(a)*4,)*2,np.uint8)      # 네 배로 그려 줄인다: 채우기가 가장자리를 한 점씩 넓힌다
    for _,o in T:
        q=np.stack([(o.P[...,0]+half)*s,(half-o.P[...,1])*s],-1)
        for t in np.round(q*64).astype(np.int32): cv2.fillConvexPoly(m,t,1,shift=4)
    m=m.reshape(len(a),4,len(a),4).mean((1,3))>=.5; iou=(a&m).sum()/max((a|m).sum(),1); u=look.V(560,560); D0=half/np.tan(np.radians(3)); top=max(float(o.P[...,2].max()) for _,o in T); [u.add(o) for _,o in T]; M=u.shot((0,0,top/2),0,89.99,D0+top/2,6,half*3)
    O=Image.fromarray(((comp(n,half,s)[...,:3]+BG*(1-comp(n,half,s)[...,3:])).clip(0,1)*255).astype(np.uint8)).resize((560,560),0); X=np.zeros(a.shape+(3,),np.uint8)+np.array([20,20,24],np.uint8); X[a&m]=(95,95,105); X[a&~m]=(255,70,70); X[m&~a]=(70,150,255); X=Image.fromarray(X).resize((560,560)); B2=Image.blend(O,M,.5)
    c=[cv2.findContours(cv2.resize(a.astype(np.uint8),(560,560),interpolation=0),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)[0]]; Q=np.array(M).copy(); cv2.drawContours(Q,c[0],-1,(255,220,60),1); M=Image.fromarray(Q)
    S=Image.new('RGB',(1120,1220),(12,12,14)); g=ImageDraw.Draw(S); f=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',16) if os.path.exists('C:/Windows/Fonts/malgun.ttf') else ImageFont.load_default()
    for i,(t,im) in enumerate((('원본(게임이 겹쳐 그린 것)',O),('모델을 바로 위에서. 노란 선 = 원본의 윤곽',M),(f'윤곽 견주기: 겹침 {iou:.3f}   빨강 = 모델에 모자란 곳, 파랑 = 넘친 곳',X),('반씩 섞어 겹친 것(색 자리 견주기)',B2))): S.paste(im,(i%2*560,i//2*610+28)); g.text((i%2*560+6,i//2*610+4),t,font=f,fill=(255,230,120))
    p=f'{out}/{n}-top.png'; S.save(p); print(f'{n} 위에서 본 윤곽의 겹침 {iou:.3f} -> {p}',flush=True)
def view(n,out):
    L,miss=build(n)
    if not L: raise SystemExit(f'{n}: 만들어진 부품이 없습니다. 없는 것: {miss}')
    P=np.concatenate([o.P.reshape(-1,3) for _,o in L]); tri=len(P)//3; R=max(np.abs(P[:,:2]).max(),max(kit.reg and [max(abs(t[3])+abs(t[5])/2,abs(t[4])+abs(t[6])/2) for t in rows(n) if t[2] in kit.reg and t[2] not in SKIP] or [1])*.9); top=P[:,2].max(); d=max(R*6.4,top*3.4); u=look.V(420,420); c=(0,0,top*.46); D0=R*1.12/np.tan(np.radians(3)); names=sorted({e for e,_ in L})
    def shot(f,at,yaw,pit,dist,fov=24): u.clear(); [u.add(f(e,o)) for e,o in L]; return u.shot(at,yaw,pit,dist,fov,R*3)
    def flat(e,o):
        import colorsys; q=copy.copy(o); q.rgb=np.zeros_like(o.rgb)+np.array(colorsys.hsv_to_rgb(names.index(e)*.38197%1,.6,.85)); q.metal=np.zeros_like(o.metal); q.team=np.zeros_like(o.team); return q
    same=lambda e,o:o; near=d*.62
    I=[('원본 완성 그림(-full)',bg(full(n))),('게임이 겹쳐 그린 원본',bg(comp(n,R*1.12))),('모델을 바로 위에서',shot(same,(0,0,top/2),0,89.99,D0+top/2,6)),('그림마다 다른 색',shot(flat,c,215,42,d)),
       ('정면',shot(same,c,180,5,d)),('옆',shot(same,c,90,5,d)),('뒤',shot(same,c,0,5,d)),('비스듬히(앞)',shot(same,c,145,32,d)),
       ('가까이: 앞 비스듬히',shot(same,c,205,16,near)),('가까이: 옆 위',shot(same,c,90,38,near)),('비스듬히(뒤)',shot(same,c,325,32,d)),('부품마다 다른 색',shot(lambda e,o:B.byid(o),c,145,32,d))]
    S=Image.new('RGB',(1680,3*445+24),(12,12,14)); g=ImageDraw.Draw(S); f=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',16) if os.path.exists('C:/Windows/Fonts/malgun.ttf') else ImageFont.load_default()
    top2=sum(1 for _ in names); g.text((6,2),f'{n}   그림 {top2}종   삼각형 {tri}개   높이 {P[:,2].min():.1f}~{top:.1f} (한 칸 = 8)'+(f'   아직 만들지 않은 부품: {", ".join(miss)}' if miss else ''),font=f,fill=(255,230,120))
    for i,(t,im) in enumerate(I): S.paste(im,(i%4*420,i//4*445+48)); g.text((i%4*420+6,i//4*445+26),t,font=f,fill=(220,220,230))
    p=f'{out}/{n}-whole.png'; S.save(p); over(n,L,out); print(f'{n} 그림 {top2}종 삼각형 {tri} 높이 {top:.2f} 없는 부품 {miss} -> {p}',flush=True)
