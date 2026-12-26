"""검토용 비교: rv.py 출력.png 이름,이름,... [칸 크기=430]
한 줄에 한 건물: 원본 | 구역 지도(초록 = 평면 번호:높이, 노랑 = 비탈 번호/낮은쪽-높은쪽, 단위는 게임 높이) | 새 형태 두 각도"""
import sys,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
from test3d import get
N=sys.argv[2].split(','); S=int(sys.argv[3]) if len(sys.argv)>3 else 430; import cu,shape as G,fine as F
fo=ImageFont.load_default(size=12); rows=[]
for n in N:
    rgba=get(n); H,W=rgba.shape[:2]; k=(S-4)/max(H,W); a=Image.fromarray(rgba,'RGBA').resize((int(W*k),int(H*k)),0); bg=Image.new('RGB',(S,S),(70,50,80)); bg.paste(a,(2,2),a); mp=bg.copy(); d=ImageDraw.Draw(bg)
    for t in range(0,max(H,W)+1,16): d.line([(2+t*k,0),(2+t*k,6)],fill=(255,255,0)); d.line([(0,2+t*k),(6,2+t*k)],fill=(255,255,0)); d.text((4+t*k,5),str(t),fill=(255,255,0),font=fo)
    d.text((6,S-18),n,fill=(255,255,0),font=fo)
    try: im,o,tri=cu.views(n,S,[(-28,38,1.,.28),(20,62,1.,.25)])
    except Exception as e: print(n,'오류',e); continue
    d=ImageDraw.Draw(mp); U=o.U*50+o.cut; s=k/F.UP
    for y,x in np.argwhere(U[:,1:]!=U[:,:-1]): d.line([(2+(x+1)*s,2+y*s),(2+(x+1)*s,2+(y+1)*s)],fill=(255,0,90))
    for y,x in np.argwhere(U[1:]!=U[:-1]): d.line([(2+x*s,2+(y+1)*s),(2+(x+1)*s,2+(y+1)*s)],fill=(255,0,90))
    for r in o.gk:
        q=(o.U==r)&(o.cut==0)
        if not q.any(): continue
        dt=cv2.distanceTransform(np.pad(q,1).astype(np.uint8),cv2.DIST_L2,5)[1:-1,1:-1]; y,x=np.unravel_index(dt.argmax(),dt.shape)
        if o.gk[r]=='flat': t=f"{r}:{o.new[('f',r)]:.1f}"; c=(0,255,120)
        else:
            lo=[o.new[o.side(j,r,1)] for _,j in o.edt[r][0]] if r in o.edt else []; hi=[o.new[o.side(j,r,-1)] for _,j in o.edt[r][1]] if r in o.edt else []; t=f"{r}/{np.mean(lo) if lo else 0:.0f}-{np.mean(hi) if hi else 0:.0f}"; c=(255,255,0)
        w=d.textlength(t,font=fo); d.rectangle([2+x*s-w/2-1,y*s-6,2+x*s+w/2+1,y*s+8],fill=(0,0,0)); d.text((2+x*s-w/2,y*s-6),t,fill=c,font=fo)
    d.text((6,S-18),f'전체 높이 H={o.H:.1f}  삼각형 {len(tri)}  대칭 {o.fold}',fill=(255,255,255),font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc',12,index=1))
    rows.append(np.hstack([np.array(bg),np.array(mp)]+im)); print(n,'H %.1f'%o.H,'삼각형',len(tri))
Image.fromarray(np.vstack(rows)).save(sys.argv[1])
