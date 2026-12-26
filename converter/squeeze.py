"""그림 묶음(fineN_a.png 등)을 그래픽카드가 그대로 읽는 BC7 압축 형식으로 바꾼다. 그래픽 메모리가 1/4로 줄고 시작할 때 읽는 시간도 준다.
사용: squeeze.py [폴더=fineout]  ->  폴더/이름.bc7 (밉맵 포함). jar에는 .bc7이 있는 그림의 .png를 넣지 않는다. pack.py 다음에 돌린다.
방식 5와 6만 쓴다(화질 차이는 거의 없고, BC7을 모르는 그래픽카드를 위해 모드가 직접 풀어 줄 때 풀이가 간단하다).
필요: pip install etcpak archspec (0.9.15에서 확인)"""
import sys,os,glob,struct,time,zlib,numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','site'))
import etcpak,cv2
from PIL import Image; Image.MAX_IMAGE_PIXELS=None
from multiprocessing import Pool
def params():
    p=etcpak.BC7CompressBlockParams(); p.m_perceptual=False; p.init_linear_weights(); p.m_mode_mask=0x60; p.m_uber_level=4; return p
def level(a):
    h,w=a.shape[:2]; H,W=-(-h//4)*4,-(-w//4)*4
    if (H,W)!=(h,w): a=np.pad(a,((0,H-h),(0,W-w),(0,0)),mode='edge')
    a=np.ascontiguousarray(a); o=[]
    for y in range(0,H,512): q=a[y:y+512]; o.append(etcpak.compress_bc7(q.tobytes(),W,q.shape[0],params()))
    return b''.join(o)
def one(p):
    t=time.time(); a=np.array(Image.open(p).convert('RGBA')); h,w=a.shape[:2]; f=a.astype(np.float32); L=[]
    while True:
        L.append(level(np.clip(np.round(f),0,255).astype(np.uint8)))
        if f.shape[0]==1 and f.shape[1]==1: break
        f=cv2.resize(f,(max(f.shape[1]//2,1),max(f.shape[0]//2,1)),interpolation=cv2.INTER_AREA).reshape(max(f.shape[0]//2,1),max(f.shape[1]//2,1),4)
    raw=struct.pack('>3i',w,h,len(L))+b''.join(L); z=zlib.compress(raw,9); open(p[:-4]+'.bc7','wb').write(z); return os.path.basename(p),w,h,os.path.getsize(p)/1e6,len(z)/1e6,len(raw)/1e6,time.time()-t
if __name__=='__main__':
    D=sys.argv[1] if len(sys.argv)>1 else 'fineout'; F=sorted(glob.glob(D+'/*_[ab].png')); S=[0,0,0]
    with Pool(2) as p:
        for r in p.imap_unordered(one,F): print('%s %dx%d PNG %.1fMB -> %.1fMB (그래픽 메모리 %.0fMB, 원래 %.0fMB) %.0fs'%(r[0],r[1],r[2],r[3],r[4],r[5],r[5]*4,r[6]),flush=True); S=[S[0]+r[3],S[1]+r[4],S[2]+r[5]]
    print('합 PNG %.1fMB -> %.1fMB, 그래픽 메모리 %.0fMB -> %.0fMB'%(S[0],S[1],S[2]*4,S[2]))
