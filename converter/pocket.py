"""휴대폰용 그림 묶음. 휴대폰의 그래픽칩은 BC7을 읽지 못하므로 같은 그림을 ASTC로도 압축해 둔다.
사용: pocket.py [폴더=fineout]  ->  폴더/이름.astc (밉맵 포함). squeeze.py와 같은 그림을 읽으며, pack.py 다음에 돌린다.
색(_a)은 6x6 덩어리, 법선·거칠기·그늘(_b)은 5x5 덩어리로 압축한다. 원본과의 차이는 PC용 BC7과 비슷하고 그래픽 메모리는 절반쯤 쓴다.
필요: pip install astc-encoder-py (0.1.12에서 확인)"""
import sys,os,glob,struct,time,zlib,numpy as np
import cv2, astc_encoder as A
from PIL import Image; Image.MAX_IMAGE_PIXELS=None
from multiprocessing import Pool
def level(x,s,a,b):
    h,w=a.shape[:2]; o=[]; step=b*100                       #덩어리 줄에 맞춰 잘라 압축한다
    for y in range(0,h,step): q=np.ascontiguousarray(a[y:y+step]); o.append(x.compress(A.ASTCImage(A.ASTCType.U8,w,q.shape[0],1,q.tobytes()),s))
    d=b''.join(o); assert len(d)==-(-w//b)*-(-h//b)*16; return d
def one(p):
    t=time.time(); b=6 if p.endswith('_a.png') else 5; x=A.ASTCContext(A.ASTCConfig(A.ASTCProfile.LDR,b,b,1,98)); s=A.ASTCSwizzle.from_str('RGBA'); a=np.array(Image.open(p).convert('RGBA')); h,w=a.shape[:2]; f=a.astype(np.float32); L=[]
    while True:
        L.append(level(x,s,np.clip(np.round(f),0,255).astype(np.uint8),b))
        if f.shape[0]==1 and f.shape[1]==1: break
        f=cv2.resize(f,(max(f.shape[1]//2,1),max(f.shape[0]//2,1)),interpolation=cv2.INTER_AREA).reshape(max(f.shape[0]//2,1),max(f.shape[1]//2,1),4)
    raw=struct.pack('>4i',w,h,len(L),b)+b''.join(L); z=zlib.compress(raw,9); open(p[:-4]+'.astc','wb').write(z); return os.path.basename(p),w,h,b,len(z)/1e6,len(raw)/1e6,time.time()-t
if __name__=='__main__':
    D=sys.argv[1] if len(sys.argv)>1 else 'fineout'; S=[0,0]
    with Pool(2) as p:
        for r in p.imap_unordered(one,sorted(glob.glob(D+'/*_[ab].png'))): print('%s %dx%d ASTC %dx%d -> %.1fMB (그래픽 메모리 %.0fMB) %.0fs'%(r[0],r[1],r[2],r[3],r[3],r[4],r[5],r[6]),flush=True); S=[S[0]+r[4],S[1]+r[5]]
    print('합 %.1fMB, 그래픽 메모리 %.0fMB'%tuple(S))
