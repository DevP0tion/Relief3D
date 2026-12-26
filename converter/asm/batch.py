"""여러 건물을 만들어 게임 자료와 확인용 그림을 함께 쓴다: batch.py [이름 정규식]"""
import sys,re,os,time,traceback; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np, export as E, recipes, auto, look, dress as D, kit
from PIL import Image,ImageDraw
OUT=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/preview'; os.makedirs(OUT,exist_ok=True); V={}
GR=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/preview/img'; os.makedirs(GR,exist_ok=True); FONT=None
def comp(L):
    """그림 여러 장을 겹쳐 배경 위에 올린 원본"""
    H,W=L[0][0].shape[:2]; q=np.zeros((H,W,3))+np.array([44,34,58.])
    for a,tint in L:
        h,w=a.shape[:2]; y,x=(H-h)//2,(W-w)//2; al=a[...,3:]/255.; s=np.s_[max(y,0):max(y,0)+min(h,H),max(x,0):max(x,0)+min(w,W)]; c=a[max(-y,0):max(-y,0)+min(h,H),max(-x,0):max(-x,0)+min(w,W)]; al=c[...,3:]/255.; q[s]=c[...,:3]*tint*al+q[s]*(1-al)
    return q.astype(np.uint8)
def sprite(r,h):
    n=r.name; L=[(r.k.a,1.)]
    if n+'-team' in kit.reg: L.append((kit.get(n+'-team'),1.))
    if r.gate:
        i,o,sd=auto.doors(n); L+=[(kit.get(x),1.) for x in(i,sd or o) if x and x in kit.reg]
    H,W=r.k.a.shape[:2]; q=np.zeros((H,W,3))+np.array([44,34,58.])
    for a,_ in L:
        hh,ww=a.shape[:2]; y,x=(H-hh)//2,(W-ww)//2; ys,xs=max(y,0),max(x,0); c=a[max(-y,0):,max(-x,0):][:H-ys,:W-xs]; al=c[...,3:]/255.; q[ys:ys+c.shape[0],xs:xs+c.shape[1]]=c[...,:3]*al+q[ys:ys+c.shape[0],xs:xs+c.shape[1]]*(1-al)
    q=q.astype(np.uint8); m=max(H,W); s=max(1,h//m); q=np.repeat(np.repeat(q,s,0),s,1); im=Image.fromarray(q)
    if max(q.shape[:2])>h or max(q.shape[:2])<h*.8: f=h/max(q.shape[:2]); im=im.resize((round(q.shape[1]*f),round(q.shape[0]*f)),Image.NEAREST if f>1 else Image.LANCZOS)
    e=Image.new('RGB',(h,h),(20,20,22)); e.paste(im,((h-im.width)//2,(h-im.height)//2)); return e
def byid(o):
    """부품마다 다른 색"""
    import copy,colorsys; q=copy.copy(o); n=o.sn; H,W=o.rgb.shape[:2]; q.rgb=np.zeros_like(o.rgb)+.5; q.metal=np.zeros_like(o.metal); q.sw=np.minimum(o.part,n*(H//D.SW)-1); q.team=np.zeros_like(o.team)
    for i in range(len(o.parts)):
        x,y=(i%n)*D.SW,H-D.SW*(1+i//n)
        if y<0: break
        q.rgb[y:y+D.SW,x:x+D.SW]=colorsys.hsv_to_rgb((i*.38197)%1,.35+.45*((i*7)%3)/2,.55+.4*((i*5)%4)/3)
    return q
def view(n,r,o,msg,w=440,h=380):
    """채점용 그림: 원본 | 바로 위에서 | 부품마다 다른 색 / 비스듬히 두 방향"""
    global FONT; from PIL import ImageFont
    if FONT is None:
        import glob; f=[x for x in glob.glob('/usr/share/fonts/**/*.[to]t[fc]',recursive=True) if 'CJK' in x or 'Nanum' in x]+glob.glob('C:/Windows/Fonts/malgun.ttf'); FONT=ImageFont.truetype(f[0],17) if f else ImageFont.load_default()
    v=V.setdefault('a',None) or look.V(420,420); V['a']=v; u=V.setdefault('b',None) or look.V(630,470); V['b']=u; R=max(r.k.W,r.k.H)/8; top=float(o.P[...,2].max()); d=max(R*6.4,top*3.4,30 if R<5 else 0); c=top*.4
    v.clear(); v.add(o); D0=R*1.12/np.tan(np.radians(3)); ov=v.shot((0,0,top*.5),0,89.99,D0+top*.5,6,R*3); v.clear(); v.add(byid(o)); iv=v.shot((0,0,c),25,42,d*1.04)
    u.clear(); u.add(o); cc=top*.46; s1=u.shot((0,0,cc),0,5,d*.86); s2=u.shot((0,0,cc),38,10,d*.88); a=u.shot((0,0,c),25,36,d*.93); b=u.shot((0,0,c),-32,54,d*.93); im=Image.new('RGB',(1260,1390),(12,12,14)); g=ImageDraw.Draw(im); g.text((8,3),msg,fill=(255,230,120),font=FONT); im.paste(sprite(r,420),(0,28)); im.paste(ov,(420,28)); im.paste(iv,(840,28)); im.paste(s1,(0,450)); im.paste(s2,(630,450)); im.paste(a,(0,920)); im.paste(b,(630,920))
    for x,y,t in((0,424,'원본 그림'),(420,424,'모델을 바로 위에서'),(840,424,'부품마다 다른 색'),(0,892,'옆에서: 정면'),(630,892,'옆에서: 모서리'),(0,1362,'비스듬히'),(630,1362,'높은 곳에서')): g.rectangle((x+4,y,x+10+len(t)*15,y+22),fill=(12,12,14)); g.text((x+8,y),t,fill=(210,210,220),font=FONT)
    im.save(f'{GR}/.{n}.png'); os.replace(f'{GR}/.{n}.png',f'{GR}/{n}.png'); im.resize((630,695),Image.LANCZOS).save(f'{OUT}/{n}.png')
if __name__=='__main__':
    N=E.names()
    if len(sys.argv)>1: N=[n for n in N if re.search(sys.argv[1],n)]
    if os.environ.get('SKIP'): N=[n for n in N if not os.path.exists(f'{GR}/{n}.png')]
    if os.environ.get('STAMP'): st=os.path.getmtime(os.environ['STAMP']); N=[n for n in N if not os.path.exists(f'{GR}/{n}.png') or os.path.getmtime(f'{GR}/{n}.png')<st]
    if os.environ.get('LIST'): L_=open(os.environ['LIST']).read().split(); N=[n for n in L_ if n in set(N)]
    if os.environ.get('NOT'): X_=set(open(os.environ['NOT']).read().split()); N=[n for n in N if n not in X_]
    k=int(os.environ.get('PART','0')); m=int(os.environ.get('OF','1')); N=N[k::m]; bad=[]; t0=time.time()
    carry=set()
    if os.environ.get('CARRY'):       # 모양은 그대로이고 그늘만 새로 구운 것: 합격 점수를 그대로 둔다
        import json,glob
        for f in glob.glob(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/preview/scores/*.json'): q=json.load(open(f)); (carry.add(q['name']) if q.get('ok') and 'f' in q and (not q['name'].endswith('@g') or os.environ['CARRY']=='g') and os.path.exists(f'{GR}/{q["name"]}.png') and abs(os.path.getmtime(f'{GR}/{q["name"]}.png')-q['img'])<1 else None)
        print('점수를 이어 쓰는 모델',len(carry),flush=True)
    for n in N:
        t=time.time()
        if os.environ.get('STAMP') and os.path.exists(f'{GR}/{n}.png') and os.path.getmtime(f'{GR}/{n}.png')>=st: continue       # 그사이 손으로 고친 것
        try:
            r,o,msg=E.one(n,False); import side; h_=side.hidden(r); print('   위에서 보이는 옆면 부속',n,'%.2f'%h_,flush=True) if h_>.2 else None; view(n,r,o,f'{n}   부품 {len(r.P)}개   삼각형 {len(o.P)}개   크기 {r.k.W//32}x{r.k.H//32}칸   높이 {o.P[...,2].max():.1f} (한 칸 = 8)')
            if n in carry: f=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+f'/preview/scores/{n}.json'; q=json.load(open(f)); q['img']=os.path.getmtime(f'{GR}/{n}.png'); json.dump(q,open(f,'w'),ensure_ascii=False)
        except BaseException as x:
            if isinstance(x,KeyboardInterrupt): raise
            bad.append(n); print('실패',n,type(x).__name__,str(x)[:120].replace('\n',' '),flush=True); open(f'{OUT}/{n}.err','w').write(traceback.format_exc())
    print('끝',len(N),'실패',len(bad),bad,'%.0fs'%(time.time()-t0),flush=True)
