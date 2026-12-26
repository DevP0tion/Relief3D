"""변환의 마지막 단계: 모델을 모두 models.bin 하나에 눌러 담는다. pack.py, lods.py 다음에 한 번 돌린다.
사용: seal.py [폴더=fineout] [기본 메시=relief.bin]  ->  폴더/models.bin (게임에 넣을 것은 이 파일과 그림뿐이다)

모델마다 따로 눌러 담아 두므로 게임은 화면에 처음 나올 때 그 모델만 푼다. 예전처럼 모두 풀어 두면 메모리를 240MB 넘게 쓴다.
정점: x y (1/16픽셀) z (1/256) 그늘(0~255), 그림 u v (1/16픽셀), 법선(127). 같은 정점은 하나로 합치고 번호로 가리킨다.
누르는 순서: 채널마다 앞 정점과의 차이를 구해 아래 바이트끼리, 위 바이트끼리 모으고(번호는 '다음 새 번호 - 번호') zlib으로 누른다. 푸는 쪽은 Pack.java"""
import sys,gzip,struct,zlib,time,numpy as np
from multiprocessing import Pool
def reader(p):
    b=gzip.decompress(open(p,'rb').read()); o=[0]
    def rd(f): r=struct.unpack_from('>'+f,b,o[0]); o[0]+=struct.calcsize('>'+f); return r
    def arr(t,n): a=np.frombuffer(b,t,n,o[0]); o[0]+=a.nbytes; return a
    def word(): l,=rd('H'); s=b[o[0]:o[0]+l].decode(); o[0]+=l; return s
    return rd,arr,word
def base(p):
    rd,arr,word=reader(p); out=[]
    for _ in range(rd('i')[0]):
        n=word(); w,h,gw,gh=rd('4h'); g=arr('u1',gw*gh).tobytes(); c,=rd('i'); a=arr('>i2',c*5).reshape(5,c).astype(np.int64); ao=arr('u1',c).astype(np.int64)
        x,y,z=a[0]/4,a[1]/4,a[2]/256; P=np.stack([x/4,-y/4,z],1).reshape(-1,3,3); N=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); L=np.linalg.norm(N,axis=1,keepdims=True); N=np.repeat(np.round(N/np.maximum(L,1e-12)*127),3,0).astype(np.int64)
        out.append((n,(w,h,gw,gh),g,None,np.column_stack([a[0]*4,a[1]*4,a[2],ao,a[3]*8,a[4]*8,N])))
    return out
def fine(p):
    rd,arr,word=reader(p); out=[]
    for _ in range(rd('i')[0]):
        n=word(); w,h,gw,gh=rd('4h'); g=arr('u1',gw*gh).tobytes(); at=rd('bhhB'); c,=rd('i'); a=arr('>i2',c*5).reshape(5,c).astype(np.int64); nn=arr('i1',c*3).reshape(3,c).astype(np.int64); ao=arr('u1',c).astype(np.int64)
        out.append((n,(w,h,gw,gh),g,at,np.column_stack([a[0],a[1],a[4],ao,a[2],a[3],nn.T])))
    return out
def lods(p):
    rd,arr,word=reader(p); out={}
    for _ in range(rd('i')[0]):
        n=word(); c,=rd('i'); a=arr('>i2',c*5).reshape(5,c).astype(np.int64); nn=arr('i1',c*3).reshape(3,c).astype(np.int64); ao=arr('u1',c).astype(np.int64); L=[arr('>u2',rd('i')[0]).astype(np.int64) for _ in range(3)]
        out[n]=(np.column_stack([a[0],a[1],a[2],ao,a[3],a[4],nn.T]),L)
    return out
def index(s,asm=False):
    """삼각형 낱장(정점 셋씩)을 정점과 번호로. 감긴 방향은 법선에 맞춘다. 조립한 모델은 이미 맞으므로 그대로 둔다(깎은 모서리의 정점 방향은 면과 크게 다를 수 있다)"""
    if asm: return tidy(*np.unique(s,axis=0,return_inverse=True))
    P=np.stack([s[:,0]/16,-s[:,1]/16,s[:,2]/256*4],1).reshape(-1,3,3); back=(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0])*s[::3,6:9]).sum(1)<0; o=np.arange(len(s)).reshape(-1,3); o[back]=o[back][:,[0,2,1]]; s=s[o.reshape(-1)]
    return tidy(*np.unique(s,axis=0,return_inverse=True))
def tidy(v,i):
    """처음 나오는 차례대로 번호를 다시 매긴다"""
    i=i.reshape(-1); u,f=np.unique(i,return_index=True); order=np.argsort(f); new=np.zeros(len(v),np.int64); new[u[order]]=np.arange(len(u)); return v[u[order]],new[i]
def press(v,I):
    assert len(v)<65536 and np.abs(v[:,[0,1,2,4,5]]).max()<32768; P=[]
    for c in range(6): d=np.diff(v[:,c],prepend=0); d=(d+32768)%65536-32768; z=((d<<1)^(d>>63))&65535; P+=[(z&255),(z>>8)]
    for c in range(6,9): P.append(np.diff(v[:,c],prepend=0)&255)
    i=np.concatenate(I); hw=np.concatenate([[0],np.maximum.accumulate(i)[:-1]+1]) if len(i) else i; k=hw-i; assert (k>=0).all(); P+=[k&255,k>>8]
    return zlib.compress(np.concatenate(P).astype(np.uint8).tobytes(),9)
def unpress(b,n,m):
    a=np.frombuffer(zlib.decompress(b),'u1').astype(np.int64); o=0; V=[]
    for c in range(6): z=a[o:o+n]|a[o+n:o+2*n]<<8; o+=2*n; d=(z>>1)^-(z&1); V.append((np.cumsum(d)+32768)%65536-32768)
    for c in range(3): V.append((np.cumsum(a[o:o+n])+128)%256-128); o+=n
    k=a[o:o+m]|a[o+m:o+2*m]<<8; hw=np.concatenate([[0],np.cumsum(k==0)[:-1]]); return np.stack(V,1),hw-k
def one(t):
    n,size,g,at,s,lod=t; out=[]
    if len(s):
        v,i=index(s,bool(at and at[3]&128)); z=press(v,[i]); a,b=unpress(z,len(v),len(i)); assert (a==v).all() and (b==i).all(); out.append((len(v),[len(i)],z,int(s[:,2].min()),int(s[:,2].max())))
    else: out.append((0,[0],b'',0,0))
    if lod:
        v,L=lod; m=[len(x) for x in L]; v,i=tidy(v,np.concatenate(L)); z=press(v,[i]); a,b=unpress(z,len(v),len(i)); assert (a==v).all() and (b==i).all(); out.append((len(v),m,z))
    return n,size,g,at,out,len(s)
if __name__=='__main__':
    D=sys.argv[1] if len(sys.argv)>1 else 'fineout'; t0=time.time(); F=fine(D+'/fine.bin'); have={x[0] for x in F if len(x[4])}; L=lods(D+'/lod.bin'); B=[x for x in base(sys.argv[2] if len(sys.argv)>2 else 'relief.bin') if x[0] not in have]
    with Pool(2) as p: R=p.map(one,[x+(None,) for x in B]+[x+(L.get(x[0]),) for x in F],chunksize=16)
    o=[struct.pack('>ii',0x52334431,len(R))]; big=0; T=[0]*6
    for n,(w,h,gw,gh),g,at,out,c in R:
        nb=n.encode(); o.append(struct.pack('>H',len(nb))+nb+struct.pack('>4h',w,h,gw,gh)+g+(struct.pack('>bhhB',*at) if at else struct.pack('>bhhB',-1,0,0,0))); v,m,z,lo,hi=out[0]; o.append(struct.pack('>HiihhB',v,m[0],len(z),lo,hi,len(out)-1)+z); T[0]+=c; T[1]+=v; T[2]+=len(z); big=max(big,v)
        if len(out)>1: v,m,z=out[1]; o.append(struct.pack('>H4i',v,*m,len(z))+z); T[3]+=v; T[4]+=sum(m); T[5]+=len(z)
    b=b''.join(o); open(D+'/models.bin','wb').write(b); print(f'모델 {len(R)} (기본 {len(B)}) 낱장 정점 {T[0]} -> 합친 정점 {T[1]} (가장 큰 모델 {big}), 형태 {T[2]/1e6:.1f}MB | 단순 메시 정점 {T[3]} 번호 {T[4]} {T[5]/1e6:.1f}MB | 모두 {len(b)/1e6:.1f}MB, {time.time()-t0:.0f}초')
