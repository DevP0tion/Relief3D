"""한 건물을 크게 여러 각도로: cu.py 출력 이름 [크기] [yaw,pitch,거리배율,중심높이비 ...]"""
import sys,time,numpy as np
from PIL import Image
import pview, sv
def views(n,S,A,mesh=None):
    tri,t1,t2,o,zt=mesh or sv.one(n); s=max(t1.shape)/16; q=tri.copy(); q[...,2]*=3; nn=q[...,6:9].copy(); nn[...,2]/=3; nn/=np.maximum(np.linalg.norm(nn,axis=-1,keepdims=True),1e-9); q[...,6:9]=nn
    b=t2.astype(float)/255; xy=b[...,:2]*2-1; z=np.sqrt(np.maximum(1-(xy**2).sum(-1),.02))/3; l=np.sqrt((xy**2).sum(-1)+z*z); b[...,0]=xy[...,0]/l*.5+.5; b[...,1]=xy[...,1]/l*.5+.5; T2=(b*255).round().astype(np.uint8); out=[]
    v=pview.V(S,S); v.add(q,t1,T2,0,0)
    for yaw,pit,k,hz in A:
        y,p=np.radians(yaw),np.radians(pit); D=s*3.1*k; at=(0,0,s*hz); eye=(at[0]-np.sin(y)*np.cos(p)*D,at[1]-np.cos(y)*np.cos(p)*D,at[2]+np.sin(p)*D); out.append(np.array(v.render(eye,at,30,R=s*1.6)))
    return out,o,tri
if __name__=='__main__':
    S=int(sys.argv[3]) if len(sys.argv)>3 else 900; A=[tuple(map(float,a.split(','))) for a in sys.argv[4:]] or [(-28,34,.8,.22),(18,58,.8,.2)]
    Image.fromarray(np.hstack(views(sys.argv[2],S,A)[0])).save(sys.argv[1])
