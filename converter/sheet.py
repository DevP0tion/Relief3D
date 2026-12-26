"""재해석 결과를 한 장에: sheet.py 출력접두 [이름 정규식] [한 장당 수]"""
import sys,re,pickle,numpy as np
from PIL import Image,ImageDraw,ImageFont
import pview
from test3d import reg
L=[n for n in open('solid.txt').read().split() if len(sys.argv)<3 or re.search(sys.argv[2],n)]; L.sort(key=lambda n:(int(reg[n][4]),n)); per=int(sys.argv[3]) if len(sys.argv)>3 else 40; S=320; c=8; f=ImageFont.load_default(size=13)
for k in range(0,len(L),per):
    N=L[k:k+per]; out=Image.new('RGB',(S*c,(S)*(-(-len(N)//c))))
    for i,n in enumerate(N):
        tri,t1,t2,m,zt,g,_,_=pickle.load(open(f'cache/{n}.pkl','rb')); s=max(t1.shape)/16; q=tri.copy(); q[...,2]*=3; nn=q[...,6:9].copy(); nn[...,2]/=3; nn/=np.maximum(np.linalg.norm(nn,axis=-1,keepdims=True),1e-9); q[...,6:9]=nn
        b=t2.astype(float)/255; xy=b[...,:2]*2-1; z=np.sqrt(np.maximum(1-(xy**2).sum(-1),.02))/3; l=np.sqrt((xy**2).sum(-1)+z*z); b[...,0]=xy[...,0]/l*.5+.5; b[...,1]=xy[...,1]/l*.5+.5
        if i==0: v=pview.V(S,S)
        v.it.clear(); v.add(q,t1,(b*255).round().astype(np.uint8),0,0); hz=min(max(float(q[...,2].max())/s*.45,.12),.5); D=s*2.75*(1+max(hz-.25,0)); y,p=np.radians(-28),np.radians(40); at=(0,0,s*hz); eye=(at[0]-np.sin(y)*np.cos(p)*D,at[1]-np.cos(y)*np.cos(p)*D,at[2]+np.sin(p)*D); im=v.render(eye,at,30,R=s*1.7); d=ImageDraw.Draw(im); d.text((4,3),n,fill=(255,255,120),font=f); out.paste(im,(S*(i%c),S*(i//c)))
    out.save(f'{sys.argv[1]}{k//per}.png'); print(k,len(N))
