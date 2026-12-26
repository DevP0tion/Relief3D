"""cache/(건물), cachew/(지형 벽), 덧그림을 묶어 fineout/에 쓴다. 큰 그림의 무늬는 2배, 작은 그림과 유리는 4배 해상도"""
import sys,os,io,re,gzip,glob,struct,pickle,warnings; warnings.filterwarnings('ignore')
import numpy as np, cv2, fine as F
from PIL import Image
from test3d import reg
import bake_fine as BF
SIZE=4096
def half(t,s): return t if s==4 else cv2.resize(t,None,fx=s/4,fy=s/4,interpolation=cv2.INTER_AREA)
import json; UNIT=set(json.load(open('units.json')))
MARK=re.compile(r'(heat|chamber|reactor|redirector|router|source)(er)?-top[12]$|electrolyzer-.*-output[12]$|(assembler|module|heater)-side[12]$|heater-top[12]$|plastanium-compressor-top$|^illuminator-top$|^(duct-)?unloader-center$|^(mender|mend-projector|overdrive-projector|overdrive-dome|combustion-generator|rtg-generator)-top$')      # 부품이 아니라 표면에 칠한 표식
SOLID=set(open('solid.txt').read().split()) if os.path.exists('solid.txt') else set(); SOLID|=set(open('asmsolid.txt').read().split()) if os.path.exists('asmsolid.txt') else set(); HANG=set(open('hang.txt').read().split()) if os.path.exists('hang.txt') else set(); HANG|=set(open('asmhang.txt').read().split()) if os.path.exists('asmhang.txt') else set(); EXTRA='--extra' in sys.argv      # --extra: 새 몸통만 따로 묶는다(시험용)
OUT='extra' if EXTRA else os.environ.get('OUT','fineout'); PRE='extra' if EXTRA else 'fine'; ONLY=re.compile(os.environ.get('ONLY',''));  seen=set()      # 시험용: ONLY에 맞는 것만 OUT에 묶는다
ASM=set(open('asm.txt').read().split()) if os.path.exists('asm.txt') else set()      # 부품을 조립해 만든 건물: 펼친 그림을 그대로 쓴다
HEAD=set(open('head.txt').read().split()) if os.path.exists('head.txt') else set(); HEAD|=set(open('asmhead.txt').read().split()) if os.path.exists('asmhead.txt') else set(); SOLID|=HEAD      # 포탑 머리와 회전체
items=[]; far=[]; skip=set(open('skip.txt').read().split()) if os.path.exists('skip.txt') else set()
for d in('cachep','cache','cachew'):      # 통째로 만든 소품이 같은 이름의 이전 결과를 대신한다
    for f in sorted(glob.glob(d+'/*.pkl')):
        n=os.path.basename(f)[:-4]
        if n in skip or MARK.search(n) or n in seen or not ONLY.search(n) or EXTRA and n not in (ASM if '--asm' in sys.argv else SOLID): continue
        seen.add(n)
        if n.endswith(('#far','#crown')): far.append((n,pickle.load(open(f,'rb'))[0])); continue
        tri,a,b,m,z,g,_,_=pickle.load(open(f,'rb')); s=a.shape[1]*4//m.shape[1] if n in ASM else (1 if n.endswith('-treads') else 2 if 'logic' in n or 'pine' in n or max(m.shape)>64*4 else 4) if d=='cachep' else (2 if max(m.shape)<=128*4 else 1) if n in UNIT else 4 if max(m.shape)<=(64 if n in SOLID else 48)*4 and d=='cache' else 2; items.append((n,tri,*((a,b) if n in ASM else (half(a,s),half(b,s))),BF.grid(z,m),(m.shape[1]//4,m.shape[0]//4),s))
        if g: gs=2 if max(m.shape)>32*4 else 4; ga=half(g[1],gs); items.append((n+'#glass',g[0],ga,np.zeros_like(ga),np.zeros((-(-m.shape[0]//16),-(-m.shape[1]//16)),np.uint8),(m.shape[1]//4,m.shape[0]//4),gs))
have={i[0] for i in items}; size={i[0]:i[5] for i in items}
for n in ([] if EXTRA else reg):
    if '-team' in n and not n.endswith('-team-top') and n.split('-team')[0] in have or MARK.search(n) and any(n.startswith(k+'-') for k in size):
        _,a,b,_,_=BF.decal(n); body=max((k for k in size if n.startswith(k+'-')),key=len); bw,bh=size[body]; py,px=max(bh*4-a.shape[0],0),max(bw*4-a.shape[1],0); a,b=[np.pad(t,((py//2,py-py//2),(px//2,px-px//2),(0,0))) for t in(a,b)]; H,W=a.shape[:2]; q=2 if n.startswith('core-') or MARK.search(n) else 1; sm=lambda t:half(t,2) if q==2 else cv2.resize(t,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA); items.append((n,np.zeros((0,3,9),np.float32),sm(a),sm(b),np.zeros((-(-H//16),-(-W//16)),np.uint8),(W//4,H//4),q))
items.sort(key=lambda t:(-t[2].shape[0],-t[2].shape[1])); pages=[]; pos={}; x=y=rowh=0; pg=-1
for it in items:
    h,w=it[2].shape[:2]; PAD=8 if it[6]==4 else 4; W,H=w+2*PAD,h+2*PAD
    if pg<0 or x+W>SIZE: x=0; y+=rowh; rowh=0
    if pg<0 or y+H>SIZE: pg+=1; x=y=rowh=0; pages.append([np.zeros((SIZE,SIZE,4),np.uint8) for _ in range(2)])
    for k in(0,1): pages[pg][k][y:y+H,x:x+W]=np.pad(it[2+k],((PAD,PAD),(PAD,PAD),(0,0)),mode='edge')
    pos[it[0]]=(pg,x+PAD,y+PAD); x+=W; rowh=max(rowh,H)
for n,tri in far:       # 멀리서 쓰는 메시와 숲 안쪽 메시: 그림은 본체 것을 함께 쓴다
    it=next(t for t in items if t[0]==n.split('#')[0]); pos[n]=pos[it[0]]; items.append((n,tri,it[2],it[3],np.zeros((1,1),np.uint8),it[5],it[6]))
b=io.BytesIO(); b.write(struct.pack('>i',len(items)))
for n,tri,t1,t2,g,(W,H),s in items:
    f=tri.reshape(-1,9); nb=n.encode(); b.write(struct.pack('>H',len(nb))+nb+struct.pack('>4h',W,H,g.shape[1],g.shape[0])+g.tobytes()+struct.pack('>bhhB',*pos[n],s|(128 if n in ASM else 0)|(8 if n in ASM and n in UNIT else 0)|(16 if n.split('#')[0] in HEAD else 64 if n.split('#')[0] in SOLID and n not in HANG else 32 if n in HANG else 0))+struct.pack('>i',len(f)))
    for c,q in((0,16),(1,16),(3,16),(4,16),(2,256)): b.write(np.clip(np.round(f[:,c]*q),-32768,32767).astype('>i2').tobytes())
    for c in(6,7,8): b.write(np.clip(np.round(f[:,c]*127),-127,127).astype('>i1').tobytes())
    b.write((np.clip(f[:,5],0,1)*255).astype(np.uint8).tobytes())
os.makedirs(OUT,exist_ok=True); [os.remove(p) for p in glob.glob(f'{OUT}/{PRE}*')]
open(f'{OUT}/{PRE}.bin','wb').write(gzip.compress(b.getvalue(),9))
for i,p in enumerate(pages):
    h=SIZE
    while h>256 and not p[0][h-256:].any() and not p[1][h-256:].any(): h-=256
    for k in(0,1): Image.fromarray(p[k][:h]).save(f'{OUT}/{PRE}{i}_{"ab"[k]}.png')
print('항목',len(items),'쪽',len(pages),'마지막 높이',h,'삼각형',sum(len(t[1]) for t in items),'용량MB',sum(os.path.getsize(p) for p in glob.glob(f'{OUT}/{PRE}*'))/1e6)
import collections; c=collections.Counter()
for it in items: h,w=it[2].shape[:2]; k='벽' if '-wall' in it[0] and it[6]==2 and it[5][0]<=64 and os.path.exists(f'cachew/{it[0]}.pkl') else '유리' if '#' in it[0] else '팀' if '-team' in it[0] else f'건물{it[6]}배'; c[k]+=(h+16)*(w+16)/1e6
print({k:round(v,1) for k,v in c.items()},'합',round(sum(c.values()),1))
