"""정밀 변환 결과를 묶는다. fine.bin(gzip) + fineN_a.png(색+금속성), fineN_b.png(노멀xy+거칠기+차폐)
항목: utf 이름, short w,h, short gw,gh, byte 높이격자, byte 쪽, short 타일x,y(텍셀), int 정점수, x,y,u,v short(1/16px), z short(1/256), nx,ny,nz byte(1/127), ao byte. 정점수 0 = 무늬만"""
import sys,struct,io,gzip,warnings; warnings.filterwarnings('ignore')
import numpy as np, fine as F
from PIL import Image
from test3d import get,reg
PAD=8
import re
ROT=re.compile('conduit-(top|bottom)|duct-(top|bottom)')
DOME=re.compile('conduit|duct|^reinforced-liquid')      # 원본의 반사 줄이 휘어 있는 것: 둥근 유리
def grid(z,m):
    H,W=m.shape; gw,gh=-(-W//16),-(-H//16); g=np.zeros((gh,gw),np.uint8)
    for y in range(gh):
        for x in range(gw):
            q=m[y*16:y*16+16,x*16:x*16+16]; k=z[y*16:y*16+16,x*16:x*16+16][q]
            if q.mean()>.3: g[y,x]=np.clip(np.median(k)*20,1,255)
    return g
PLAIN={'illuminator-top':(222,226,236)}      # 비스듬한 흰 줄은 유리에 비친 빛을 그린 것이라 한 가지 색으로 고른다
def decal(n):
    """덧그림(팀 표식 등): 입체는 만들지 않고 그려진 명암만 뺀다"""
    if '-team' not in n and n not in PLAIN: return paired(n)
    F.STEPONLY=F.JOIN=False; a=get(n); a=np.dstack([np.full(a.shape[:2]+(3,),PLAIN[n],np.uint8),a[...,3]]) if n in PLAIN else a; o=F.build(a); H,W=o.m.shape; cl=np.unique((o.base*200).round().astype(int).reshape(-1,3),axis=0,return_inverse=True)[1].reshape(H,W)+1; cl[~o.m]=0; cl=np.where(o.m,F.cleanup(cl,o.m,110),0); cu=F.upscale(cl,o.m,.8); cols=np.zeros((cl.max()+1,3))
    for i in np.unique(cl[o.m]): cols[i]=F.unlab(o.base[cl==i].mean(0))
    return painted(cl,o.m,cols,cu)
def painted(cl,m,cols,cu):
    import cv2; H,W=m.shape; rgb=F.fill(cols[cu],cu>0); al=cv2.GaussianBlur((cu>0).astype(np.float32),(0,0),.8); return np.zeros((0,3,9),np.float32),(np.dstack([rgb,al])*255).round().astype(np.uint8),np.zeros((H*4,W*4,4),np.uint8),None,None
def paired(n):
    """방향 표식은 같은 모양을 밝은 면(1)과 어두운 면(2)으로 두 장 그려 두었다. 짝을 이룬 두 색의 가운데가 명암을 뺀 본래 색이다. 작은 표식도 지우지 않고 원본의 색 조각을 그대로 남긴다"""
    from relief import oklab
    a=get(n); m=a[...,3]>127; t=n[:-1]+('2' if n[-1]=='1' else '1'); b=get(t) if n[-1] in '12' and t in reg else a; b=b if b.shape==a.shape and ((b[...,3]>127)==m).mean()>.97 else a; H,W=m.shape
    la,lb=[oklab(q[...,:3].reshape(-1,3).astype(float)).reshape(H,W,3) for q in(a,b)]; mid=np.where((b[...,3]>127)[...,None],(la+lb)/2,la); code=(np.round(mid*60).astype(int)*[1,1000,1000000]).sum(-1); code[~m]=10**9; u,inv,c=np.unique(code.ravel(),return_inverse=True,return_counts=True); inv=inv.reshape(H,W); big=[i for i in range(len(u)) if u[i]!=10**9 and c[i]>=max(6,.012*m.sum())]
    if not big: big=[int(np.argmax(np.where(u==10**9,0,c)))]
    C=np.array([mid[inv==i].mean(0) for i in big]); cl=np.where(m,np.argmin(((mid[:,:,None]-C[None,None])**2).sum(-1),-1)+1,0); cu=F.upscale(cl,m,.8); cols=np.zeros((len(big)+1,3))
    for i in range(len(big)): cols[i+1]=F.unlab(mid[cl==i+1].mean(0))
    return painted(cl,m,cols,cu)
def run(names,decals,out,size=2048):
    def mk(n):
        F.STEPONLY=bool(ROT.search(n)); F.JOIN=bool(ROT.search(n)); return F.mesh(get(n),get(n+'-team-sharded') if n+'-team-sharded' in reg else None)
    items=[(n,)+mk(n) for n in names]+[(n,)+decal(n) for n in decals if n in reg]
    for it in list(items):          # 유리는 '이름#glass' 항목으로 따로 둔다
        if it[4] is None: continue
        g=F.pane_mesh(get(it[0]),it[4],it[5],bool(DOME.search(it[0])),4 if not DOME.search(it[0]) else 2 if it[0].endswith('-0') else 1)
        if g: items.append((it[0]+'#glass',g[0],g[1],np.zeros_like(g[1]),None,None)); print('유리',it[0],'가장자리 %.2f'%g[2],'삼각형',len(g[0]))
    items.sort(key=lambda t:-t[2].shape[0]); pages=[]; pos={}; x=y=rowh=0; pg=-1
    for it in items:
        h,w=it[2].shape[:2]; W,H=w+2*PAD,h+2*PAD
        if pg<0 or x+W>size: x=0; y+=rowh; rowh=0
        if pg<0 or y+H>size: pg+=1; x=y=rowh=0; pages.append([np.zeros((size,size,4),np.uint8) for _ in range(2)])
        for k in(0,1): pages[pg][k][y:y+H,x:x+W]=np.pad(it[2+k],((PAD,PAD),(PAD,PAD),(0,0)),mode='edge')
        pos[it[0]]=(pg,x+PAD,y+PAD); x+=W; rowh=max(rowh,H)
    b=io.BytesIO(); b.write(struct.pack('>i',len(items)))
    for n,tri,t1,t2,o,z in items:
        H,W=t1.shape[0]//4,t1.shape[1]//4; g=grid(z,o.U>0) if o is not None else np.zeros((-(-H//4),-(-W//4)),np.uint8); f=tri.reshape(-1,9); nb=n.encode()
        b.write(struct.pack('>H',len(nb))+nb+struct.pack('>4h',W,H,g.shape[1],g.shape[0])+g.tobytes()+struct.pack('>bhh',*pos[n])+struct.pack('>i',len(f)))
        for c,s in((0,16),(1,16),(3,16),(4,16),(2,256)): b.write(np.clip(np.round(f[:,c]*s),-32768,32767).astype('>i2').tobytes())
        for c in(6,7,8): b.write(np.clip(np.round(f[:,c]*127),-127,127).astype('>i1').tobytes())
        b.write((np.clip(f[:,5],0,1)*255).astype(np.uint8).tobytes())
    open(f'{out}/fine.bin','wb').write(gzip.compress(b.getvalue(),9))
    for i,p in enumerate(pages):
        h=size
        while h>256 and not p[0][h//2:].any() and not p[1][h//2:].any(): h//=2
        for k in(0,1): Image.fromarray(p[k][:h]).save(f'{out}/fine{i}_{"ab"[k]}.png')
    print('항목',len(items),'쪽',len(pages),'삼각형',sum(len(t[1]) for t in items))
if __name__=='__main__':
    import os; os.makedirs('fineout',exist_ok=True)
    C=[f'{p}-top-{i}' for p in('conduit','pulse-conduit') for i in range(5)]
    run('laser-drill laser-drill-rotator laser-drill-top thorium-reactor graphite-press silicon-smelter core-shard cultivator cultivator-top cultivator-bottom liquid-tank liquid-tank-bottom liquid-container liquid-container-bottom liquid-router liquid-router-bottom mechanical-pump cryofluid-mixer cryofluid-mixer-bottom bridge-conduit bridge-conduit-end'.split()+C,['core-shard-team-sharded','core-shard-team-crux','core-shard-team-malis','core-shard-team'],'fineout')
