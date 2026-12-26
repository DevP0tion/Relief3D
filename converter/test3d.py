import sys,time; sys.path.insert(0,'.'); import numpy as np; from PIL import Image; import relief as R, view
reg={l.split('\t')[0]:l.rstrip('\n').split('\t') for l in open('dump/regions.tsv')}; pages=[np.array(Image.open(f'dump/page{i}.png').convert('RGBA')) for i in range(4)]
def get(n): r=reg[n]; x,y,w,h=map(int,r[2:6]); return pages[int(r[1])][y:y+h,x:x+w]
if __name__=='__main__':
    names=sys.argv[2].split(','); N=int(sys.argv[3]) if len(sys.argv)>3 else 6; step=30 if len(sys.argv)<5 else float(sys.argv[4]); rows=-(-len(names)//N)
    v=view.R(1500,int(1500*rows/N*.82)+60); cx,cy=(N-1)*step/2,-(rows-1)*step/2; D=N*step*.95; M=view.look((cx,cy-D*.62,D*.78),(cx,cy-1.5,0),36,v.w/v.h); tot=0
    for i,n in enumerate(names):
        if n not in reg: print('없음',n); continue
        a=get(n); t=time.time(); tri,h,_=R.mesh(a,2.0); tot+=len(tri); print(n,a.shape[:2],'tri',len(tri),'h %.2f~%.2f'%(np.nanmin(h),np.nanmax(h)),'%.2fs'%(time.time()-t)); v.draw(tri,a,(i%N)*step,-(i//N)*step,0,M)
    v.save(sys.argv[1]); print('TOTAL',tot)
