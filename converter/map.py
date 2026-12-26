"""구역 번호 지도: map.py 출력.png 이름,이름 [칸 크기]"""
import sys,numpy as np,cv2,fine as F
from PIL import Image,ImageDraw,ImageFont
from test3d import get,reg
def level(n):
    a=get(n); ov=get(n+'-team-sharded') if n+'-team-sharded' in reg else None
    al=ov[...,3:4]>127 if ov is not None else None; o=F.build(np.where(al,ov,a) if ov is not None else a); F.merge(o); F.level(o); return a,o
if __name__=='__main__':
    N=sys.argv[2].split(','); S=int(sys.argv[3]) if len(sys.argv)>3 else 760; c=min(len(N),3); out=Image.new('RGB',(S*c,(S+20)*(-(-len(N)//c))),(30,30,34)); f=ImageFont.load_default(size=13)
    for i,n in enumerate(N):
        a,o=level(n); H,W=a.shape[:2]; k=(S-10)//max(H,W); im=Image.fromarray(a,'RGBA').resize((W*k,H*k),Image.NEAREST); bg=Image.new('RGB',im.size,(60,40,60)); bg.paste(im,(0,0),im); d=ImageDraw.Draw(bg)
        U=o.U; s=k/F.UP; e=np.argwhere(U[:,1:]!=U[:,:-1])
        for y,x in e: d.line([((x+1)*s,y*s),((x+1)*s,(y+1)*s)],fill=(255,0,90))
        for y,x in np.argwhere(U[1:]!=U[:-1]): d.line([(x*s,(y+1)*s),((x+1)*s,(y+1)*s)],fill=(255,0,90))
        for r in o.gk:
            q=U==r
            if not q.any(): continue
            dt=cv2.distanceTransform(np.pad(q,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]; y,x=np.unravel_index(dt.argmax(),dt.shape)
            if o.gk[r]=='flat': t=f'{r}:{o.lv.get(("f",r),0):.2f}'; col=(0,255,120)
            else:
                lo=[o.lv[o.side(j,r,1)] for _,j in o.edt[r][0]] if r in o.edt else []; hi=[o.lv[o.side(j,r,-1)] for _,j in o.edt[r][1]] if r in o.edt else []
                t=f'{r}/{np.mean(lo) if lo else 0:.1f}-{np.mean(hi) if hi else 0:.1f}'; col=(255,255,0)
            w=d.textlength(t,font=f); d.rectangle([x*s-w/2-1,y*s-8,x*s+w/2+1,y*s+7],fill=(0,0,0)); d.text((x*s-w/2,y*s-8),t,fill=col,font=f)
        out.paste(bg,(S*(i%c)+5,(S+20)*(i//c)+18)); ImageDraw.Draw(out).text((S*(i%c)+5,(S+20)*(i//c)+1),f'{n} fold={o.fold} 최고 {max(o.lv.values()):.2f}',fill=(255,255,255))
    out.save(sys.argv[1])
