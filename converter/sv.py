"""재해석 미리보기: sv.py 출력 이름,이름 [열 수] [옛것과 비교=1]"""
import sys,time,json,os,numpy as np,cv2,pickle
from PIL import Image
from test3d import get,reg
import fine as F, shape as G
try: import pview      # 미리보기에만 필요(moderngl)
except ImportError: pview=None
import glob
SPEC={}
for f in ['spec.json']+sorted(glob.glob('spec_*.json')):
    if os.path.exists(f): SPEC.update(json.load(open(f)))
FACT=json.load(open('facts.json'))['blocks']; MEAN=json.load(open('mean03.json'))      # MEAN: 명암에서 읽은 몸통의 평균 높이(every.py가 처음 만든 메시 기준)
def preset(n):
    c=FACT.get(n,{}).get('class',''); w=max(int(reg[n][4]),int(reg[n][5]))
    if 'Wall' in c or 'Door' in c: return {'plinth':.72,'aspect':.42,'share':1.2,'step':.30,'autocut':False}
    return {'aspect':.85} if w<=32 else {}
def mean(n):
    return MEAN.get(n,3.3)
def one(n,more={}): return G.mesh(get(n),get(n+'-team-sharded') if n+'-team-sharded' in reg else None,{'mean':mean(n),**preset(n),**SPEC.get(n,{}),**more},detail=__import__('os').environ.get('DET')=='1')
if __name__=='__main__':
    N=sys.argv[2].split(','); c=int(sys.argv[3]) if len(sys.argv)>3 else 3; S=640; ims=[]
    for n in N:
        t=time.time(); tri,t1,t2,o,zt=one(n); s=max(t1.shape)/16; print(n,'삼각형',len(tri),'높이 %.1f'%(tri[...,2].max()*3),'%.1fs'%(time.time()-t),{k:round(v,1) for k,v in o.new.items() if k[0]=='f'})
        row=[]
        for yaw,pit in((-28,34),(18,58)):
            v=pview.V(S,S); q=tri.copy(); q[...,2]*=3; nn=q[...,6:9].copy(); nn[...,2]/=3; nn/=np.maximum(np.linalg.norm(nn,axis=-1,keepdims=True),1e-9); q[...,6:9]=nn
            b=t2.astype(float)/255; xy=b[...,:2]*2-1; z=np.sqrt(np.maximum(1-(xy**2).sum(-1),.02))/3; l=np.sqrt((xy**2).sum(-1)+z*z); b[...,0]=xy[...,0]/l*.5+.5; b[...,1]=xy[...,1]/l*.5+.5; v.add(q,t1,(b*255).round().astype(np.uint8),0,0)
            y,p=np.radians(yaw),np.radians(pit); D=s*3.1; at=(0,0,s*.22); eye=(at[0]-np.sin(y)*np.cos(p)*D,at[1]-np.cos(y)*np.cos(p)*D,at[2]+np.sin(p)*D); row.append(np.array(v.render(eye,at,30,R=s*1.6)))
        ims.append(np.hstack(row))
    rows=[np.hstack(ims[i:i+c]+[np.zeros_like(ims[0])]*(c-len(ims[i:i+c]))) for i in range(0,len(ims),c)]; Image.fromarray(np.vstack(rows)).save(sys.argv[1])
