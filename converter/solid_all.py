"""모든 건물 본체를 재해석 형태로 바꾼다. 사용: solid_all.py [이름 정규식]"""
import sys,os,re,json,pickle,time,signal,warnings; warnings.filterwarnings('ignore')
import numpy as np, cv2, fine as F, sv
from test3d import get,reg
from every import DOME
from multiprocessing import Pool
cv2.setNumThreads(1)
FACT=json.load(open('facts.json'))['blocks']; SKIP=re.compile('Conveyor|Duct|Conduit|Junction|LiquidBridge|ItemBridge|Turret|PayloadRouter|Wall$|MassDriver|ConstructBlock')
def names():
    out=[]
    for n,b in FACT.items():
        c=b['class']; r=b.get('region','').split(' ')[0]
        if n not in reg or n not in sv.MEAN: continue
        if re.search('Conveyor|Duct$|DuctRouter|OverflowDuct|Conduit|Junction|Bridge|Turret|StackRouter|MassDriver|PayloadRouter',c): continue
        out.append(n)
    out+=list(FRAMES)+CASE
    out+=[n for n in reg if re.match(r'(reinforced-)?block-\d$|.*-base$',n) and (n.startswith(('block-','reinforced-block-')) or n[:-5] in FACT) and n in sv.MEAN]
    return out
PEAK={}      # 확정된 건물별 높이(본체)
for l in open('peak03.txt'): b,p,z=l.split(); PEAK.setdefault(p,float(z))
PEAK.update({'battery-top':12.0,'battery-large-top':19.85}); FRAMES=json.load(open('frames.json')); CASE=['battery-top','battery-large-top']; GLARE={'spore-press':'spore-press-top','slag-incinerator':'slag-incinerator-top'}      # CASE: 창이 뚫린 겉껍질, GLARE: 창 위에 그려진 유리 반사 줄
class Late(Exception): pass
def alarm(*a): raise Late()
def one(n):
    signal.signal(signal.SIGALRM,alarm); signal.alarm(400); t=time.time()
    try:
        F.STEPONLY=F.JOIN=False; a=get(n)
        if n in FRAMES: import frame; q=n.split('-top')[0]; tri,t1,t2,o,zt=frame.frame(a,FRAMES[n],under=frame.hull(n)); pickle.dump((tri,t1,t2,o.U>0,zt.astype(np.float32),None,o.score,o.fold),open(f'cache/{n}.pkl','wb'),4); return n,None,len(tri),float(tri[...,2].max()*3),time.time()-t
        more={}; src=n
        if n in CASE: src=n[:-4]; more={'punch':(a[...,3]<128)&(get(src)[...,3]>127),'mean':sv.mean(src)}
        tri,t1,t2,o,zt=sv.one(src,more)
        if n in PEAK:       # 전체 높이는 확정된 값 그대로
            r=PEAK[n]/(tri[...,2].max()*3)
            if abs(r-1)>.03: tri,t1,t2,o,zt=sv.one(src,{**more,'lift':r})
            r=PEAK[n]/(tri[...,2].max()*3)
            if abs(r-1)>.02: tri[...,2]*=r; zt=zt*r
        else: r=1.
        a2=a
        if n in GLARE: a2=a.copy(); a2[sv.G.place(get(n+'-liquid'),*a.shape[:2])[...,3]>127]=0; a2[sv.G.place(get(GLARE[n]),*a.shape[:2])[...,3]>60]=[255,255,255,255]
        g=F.pane_mesh(a2,o,zt,bool(DOME.search(n)),4); f={**FACT.get(n[:-5] if n.endswith('-base') else n,{}).get('fields',{})}; c_=FACT.get(n[:-5] if n.endswith('-base') else n,{}).get('class','')
        inout=[f.get(k,'').split(' ')[0] for k in('inRegion','outRegion')]; doors=[get(k) if k in reg else None for k in inout]
        if 'sideRegion1' in f: doors[1]=('trim',get(f['sideRegion1'].split(' ')[0]))
        if any(d is not None for d in doors):       # 화물이 드나드는 문: 왼쪽은 들어오는 문, 오른쪽은 나가는 문
            G=sv.G; q,u1,u2,o2,z2=sv.one(n,{'gate':doors}); H,W=a.shape[:2]; q=np.concatenate([G.wedge(q,W/2,H/2,k) for k,d in((2,doors[0]),(0,doors[1])) if d is not None]); pickle.dump((q,u1,u2,o2.U>0,z2.astype(np.float32),None,o2.score,o2.fold),open(f'cache/{n}@g.pkl','wb'),4); tri=np.concatenate([G.wedge(tri,W/2,H/2,k) for k in range(4)])
        pickle.dump((tri,t1,t2,o.U>0,zt.astype(np.float32),g,o.score,o.fold),open(f'cache/{n}.pkl','wb'),4); return n,None,len(tri),float(tri[...,2].max()*3),time.time()-t
    except BaseException as e: return n,f'{type(e).__name__} {str(e)[:80]}',0,0,time.time()-t
    finally: signal.alarm(0)
if __name__=='__main__':
    N=names(); 
    if len(sys.argv)>1: N=[n for n in N if re.search(sys.argv[1],n)]
    print('대상',len(N),flush=True); t=time.time(); R=[]
    with Pool(int(os.environ.get('P','1'))) as p:
        for r in p.imap_unordered(one,N,chunksize=1): R.append(r); print(*r,flush=True) if r[1] else None
    L=set(open('solid.txt').read().split()) if os.path.exists('solid.txt') else set(); L|={r[0] for r in R if not r[1]}|{r[0]+'@g' for r in R if not r[1] and os.path.exists(f'cache/{r[0]}@g.pkl')}; open('solid.txt','w').write('\n'.join(sorted(L)))
    open('hang.txt','w').write('\n'.join(FRAMES)); ok=[r for r in R if not r[1]]; print('완료',len(ok),'실패',len(R)-len(ok),'삼각형',sum(r[2] for r in ok),'%.0fs'%(time.time()-t))
