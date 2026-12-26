"""건물 그림 전체를 정밀 변환해 cache/에 하나씩 저장한다. 사용: every.py [이름 정규식] (있으면 그것만 다시)"""
import sys,os,re,json,time,pickle,signal,warnings; warnings.filterwarnings('ignore')
import numpy as np, cv2, fine as F
from test3d import get,reg
from multiprocessing import Pool
cv2.setNumThreads(1); os.makedirs('cache',exist_ok=True)
B={l.split('\t')[0]:l.split('\t')[1] for l in open('dump/blocks.tsv')}
TUR=sorted([b for b,c in B.items() if 'Turret' in c],key=len,reverse=True)
ROT=re.compile('conduit-(top|bottom)|duct-(top|bottom)'); DOME=re.compile('conduit|duct|^reinforced-liquid')
JOIN=re.compile(r'conduit-(top|bottom)|duct-|^duct|conveyor|^plated-|^armored-|junction-|payload-.*(edge|top|bottom)')
UNIT=set(json.load(open('units.json'))) if os.path.exists('units.json') else set()       # 유닛은 돌려 그리므로 포탑처럼 밝기 차이를 단차로 읽는다
def turret(n): return n in UNIT or any(n==t or n.startswith(t+'-') for t in TUR) and not n.endswith('-base')
def rail(a):       # 벨트 난간은 칠한 색이 달라도 기본 벨트의 회색 난간과 같은 높이로 읽는다
    c=a[...,:3].astype(int); q=a.copy(); q[c.max(-1)-c.min(-1)>40,:3]=get('conveyor-0-0')[0,10,:3]; return q
class Late(Exception): pass
def alarm(*a): raise Late()
def one(n):
    signal.signal(signal.SIGALRM,alarm); signal.alarm(150); t=time.time()
    try:
        a=get(n); F.STEPONLY=bool(ROT.search(n)) or turret(n) or 'conveyor' in n and 'bridge' not in n and not n.startswith('phase'); F.JOIN=bool(JOIN.search(n)); m=a[...,3]>127
        if m.sum()<10: return n,'빈 그림',0,0,0
        belt='conveyor' in n and F.STEPONLY; tri,t1,t2,o,zt=F.mesh(a,rail(a) if belt else get(n+'-team-sharded') if n+'-team-sharded' in reg else None)
        g=F.pane_mesh(a,o,zt,bool(DOME.search(n)),4 if not DOME.search(n) else 2 if n.endswith('-0') else 1)
        pickle.dump((tri,t1,t2,o.U>0,zt.astype(np.float32),g,o.score,o.fold),open(f'cache/{n}.pkl','wb'),4); return n,None,len(tri),float(tri[...,2].max()) if len(tri) else 0,time.time()-t
    except BaseException as e: return n,f'{type(e).__name__} {str(e)[:70]}',0,0,time.time()-t
    finally: signal.alarm(0)
if __name__=='__main__':
    S=json.load(open('names.json'))+json.load(open('units.json')); 
    if '--units' in sys.argv: S=[n for n in S if n in UNIT]
    elif len(sys.argv)>1: S=[n for n in S if re.search(sys.argv[1],n)]
    S.sort(key=lambda n:-int(reg[n][4])*int(reg[n][5])); t=time.time(); R=[]
    with Pool(int(os.environ.get("JOBS","2"))) as p:
        for r in p.imap_unordered(one,S,chunksize=1): R.append(r); print(*r,flush=True) if r[1] or r[4]>25 else None
    ok=[r for r in R if not r[1]]; print('완료',len(ok),'실패',len(R)-len(ok),'삼각형 합',sum(r[2] for r in ok),'최대',sorted([(r[2],r[0]) for r in ok])[-6:],'%.0fs'%(time.time()-t),flush=True); json.dump(R,open('every.json','w'))
