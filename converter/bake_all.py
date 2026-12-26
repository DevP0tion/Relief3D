"""atlas 전체 변환. 결과: relief.bin (gzip 전)
형식: int 개수, [utf 이름, short w,h, short gw,gh, byte 높이격자(4px, 0.05단위), int 정점수, x short(1/4px), y short, z short(1/256), u short(1/2px), v short, ao byte]"""
import sys,re,struct,io,gzip,time,warnings; sys.path.insert(0,'.'); warnings.filterwarnings('ignore')
import numpy as np, relief as R
from test3d import reg,get
from multiprocessing import Pool
EX=re.compile(r'(-ui$|-full$|-icon|(?<!fore)shadow|^liquid-(water|slag|oil|cryofluid|neoplasm|arkycite|gallium|ozone|hydrogen|nitrogen|cyanogen)$|^fluid-|^ore-|tile-logic|^fire\d|^bubble|^splash|^status-|cracks|rubble|^scorch-\d|-wreck|-glow\d*$|-ventglow|-heat$|-light$|-lights$|-liquid$|-plasma(-\d+)?$|(?<!memory)(?<!world)-cell$|-team|^block-(?!\d+$)|^error|^circle|^particle|^laser$|laser.*-end$|-laser$|minelaser|laser-white|^white$|-arrow$|^factory-|^drill-item|-preview|^shell|^bullet|^missile$|^large-bomb|^mine-bullet|^cloud|^edge|^border|^place-arrow|^bridge-arrow|^logic-node|^select|^alphaaaa|^clear|^crater|^metal-tiles|^cliffmask|overlay|^colored-floor|^dark-panel|^metal-floor|stencil|^crux|^sharded|^cursor|hcircle|^burn|^swirl|-fade|-blur|^nomap|^launchpod|^transfer|^console|-bg$|^parallax-|^fog|^sector|^button|^pane|^scroll|^slider|^check|^cheats|^discord|^logo)')
walls=[]
for l in open('dump/blocks.tsv'):
    b=l.rstrip('\n').split('\t'); k=b[1]
    if 'StaticWall' in k or 'StaticTree' in k or b[4]=='true': walls.append(b[0])
wr=re.compile('^('+'|'.join(sorted(map(re.escape,walls),key=len,reverse=True))+r')(\d*|-large|-\d+|-mid-\d+)$')
names=[]
for n,r in reg.items():
    w,h=int(r[4]),int(r[5])
    if w<4 or h<4 or w>420 or h>420: continue
    if r[1]=='0' and not EX.search(n): names.append(n)
    elif r[1]=='3' and (wr.match(n) or re.match(r'^cliff\d*$',n) or 'boulder' in n): names.append(n)
def one(n):
    a=get(n); m=a[...,3]>127
    if m.sum()<10: return None
    c=a[m][:,:3].astype(int); sat=(c.max(1)-c.min(1)).mean()
    if c.std(0).max()<3 and c.mean()>235: return None            # 흰 단색 = 색칠용 데칼
    try: tri,h,_=R.mesh(a,2.0)
    except Exception as e: return (n,None,str(e)[:80])
    if len(tri)==0: return None
    H,W=m.shape; gw,gh=-(-W//4),-(-H//4); g=np.zeros((gh,gw),np.uint8); T=tri[tri[...,3].min(1)>.0]
    top=np.zeros((H,W)); 
    # 높이 격자: 윗면 삼각형을 4px 칸에 투영
    cx,cy=np.meshgrid(np.arange(gw)*4+2,np.arange(gh)*4+2)
    for t in tri:
        P=t[:,:2]; d=(P[1,1]-P[2,1])*(P[0,0]-P[2,0])+(P[2,0]-P[1,0])*(P[0,1]-P[2,1])
        if abs(d)<1e-4: continue
        x0,x1=max(int((P[:,0].min()-2)//4),0),min(int(P[:,0].max()//4)+1,gw); y0,y1=max(int((P[:,1].min()-2)//4),0),min(int(P[:,1].max()//4)+1,gh)
        if x1<=x0 or y1<=y0: continue
        X,Y=cx[y0:y1,x0:x1],cy[y0:y1,x0:x1]; A=((P[1,1]-P[2,1])*(X-P[2,0])+(P[2,0]-P[1,0])*(Y-P[2,1]))/d; B=((P[2,1]-P[0,1])*(X-P[2,0])+(P[0,0]-P[2,0])*(Y-P[2,1]))/d; G=1-A-B
        q=(A>=0)&(B>=0)&(G>=0); z=A*t[0,2]+B*t[1,2]+G*t[2,2]; s=g[y0:y1,x0:x1]; s[q]=np.maximum(s[q],np.clip(z[q]*20,1,255).astype(np.uint8))
    f=tri.reshape(-1,6); b=io.BytesIO(); nb=n.encode(); b.write(struct.pack('>H',len(nb))+nb+struct.pack('>4h',W,H,gw,gh)+g.tobytes()+struct.pack('>i',len(f)))
    for col,s in((0,4),(1,4),(2,256),(4,2),(5,2)): b.write(np.clip(np.round(f[:,col]*s),-32768,32767).astype('>i2').tobytes())
    b.write((np.clip(f[:,3],0,1)*255).astype(np.uint8).tobytes()); return (n,b.getvalue(),(len(tri),float(tri[...,2].max())))
if __name__=='__main__':
    print('대상',len(names),flush=True); t=time.time()
    if len(sys.argv)>1: print(' '.join(names)); sys.exit()
    with Pool(2) as p: res=[r for r in p.imap_unordered(one,names,chunksize=8) if r]
    bad=[(r[0],r[2]) for r in res if r[1] is None]; ok=sorted([r for r in res if r[1]]); raw=struct.pack('>i',len(ok))+b''.join(r[1] for r in ok)
    open('relief.bin','wb').write(gzip.compress(raw,9)); tr=[r[2][0] for r in ok]
    print('변환',len(ok),'실패',len(bad),bad[:5],'삼각형 합',sum(tr),'중앙값',np.median(tr),'최대',max(tr),'원본MB',len(raw)/1e6,'압축MB',len(gzip.compress(raw,9))/1e6,'%.0fs'%(time.time()-t))
