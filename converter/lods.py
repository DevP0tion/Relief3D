"""먼 거리와 그림자에 쓸 단순 메시를 만든다. 묶음 파일(fine.bin, extra.bin 등)에 들어 있는 메시를 그대로 읽으므로
형태를 어떤 방법으로 만들었는지와 관계없이 쓸 수 있다. pack.py 다음에 한 번 돌린다.
사용: lods.py [폴더=fineout] [묶음 파일...]  ->  폴더/lod.bin
허용 오차는 게임에서 보이는 크기(유닛) 기준이다. 게임은 그 오차가 화면 한 점보다 작아지는 거리부터 해당 단계를 쓴다.
필요: pip install meshoptimizer (0.2.30a0에서 확인)"""
import sys,os,io,re,glob,gzip,struct,time,numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','site'))
import meshoptimizer as mo
from scipy.spatial import cKDTree
from multiprocessing import Pool
ERR=(.12,.30,.80)                     # 단계별 허용 오차(유닛). 게임의 Relief.ERR과 같아야 한다
TALL=3.0                              # 게임이 곱하는 높이(윗면 굴곡만 따로 줄이는 것도 있지만 큰 쪽으로 맞춘다)
SKIP=re.compile(r'[#@]|-treads\d+$')  # 유리판·먼 모양·문 달린 벽, 고리로 말아 쓰는 궤도 띠는 만들지 않는다
def read(p):
    b=gzip.decompress(open(p,'rb').read()); o=0; out=[]
    def rd(f):
        nonlocal o; r=struct.unpack_from('>'+f,b,o); o+=struct.calcsize('>'+f); return r
    n,=rd('i')
    for _ in range(n):
        l,=rd('H'); name=b[o:o+l].decode(); o+=l; w,h,gw,gh=rd('4h'); o+=gw*gh; pg,tx,ty,s,c=rd('bhhBi'); a=np.frombuffer(b,'>i2',c*5,o).reshape(5,c).astype(np.float64); o+=c*10; nn=np.frombuffer(b,'>i1',c*3,o).reshape(3,c).astype(np.float64); o+=c*3; ao=np.frombuffer(b,'u1',c,o).astype(np.float64); o+=c
        if c: out.append((name,w,h,bool(s&64),np.concatenate([a[[0,1]]/16,a[4:5]/256,a[[2,3]]/16,nn/127,ao[None]/255]).T.reshape(-1,3,9)))      # x y z u v nx ny nz ao
    return out

def edges(k):
    e=np.concatenate([k[:,[0,1]],k[:,[1,2]],k[:,[2,0]]]); s=np.sort(e,1); u,i,c=np.unique(s,axis=0,return_inverse=True,return_counts=True); return e,i.reshape(-1),c
def ear(V,p):
    """한 평면 위 볼록 다각형을 가장 덜 찌그러진 귀부터 잘라 삼각형으로"""
    p=list(p); out=[]
    while len(p)>3:
        best=None
        for i in range(len(p)):
            a,b,c=V[p[i-1]],V[p[i]],V[p[(i+1)%len(p)]]; ar=np.linalg.norm(np.cross(b-a,c-a)); q=ar/max(((b-a)**2).sum()+((c-b)**2).sum()+((a-c)**2).sum(),1e-12)
            if best is None or q>best[0]: best=(q,i)
        i=best[1]; out.append((p[i-1],p[i],p[(i+1)%len(p)])); p.pop(i)
    out.append(tuple(p)); return out
def close(V,k,src,tol=.035):
    """한쪽 면은 통짜, 맞은편 면은 여러 토막인 변을 찾아 같은 점에서 나눈다. 그래야 두 면이 이어진 것으로 보고 함께 줄일 수 있다. src: 삼각형마다 처음 속한 삼각형"""
    for _ in range(3):
        e,i,c=edges(k); op=np.where(c[i]==1)[0]; op=op[~((V[e[op,0],2]<.01)&(V[e[op,1],2]<.01))]
        if not len(op): break
        pts=np.unique(e[op]); P=V[pts]; add={}
        for q in range(0,len(op),512):
            o=op[q:q+512]; A,B=V[e[o,0]],V[e[o,1]]; d=B-A; L=np.linalg.norm(d,axis=1); d/=np.maximum(L,1e-9)[:,None]; r=P[None]-A[:,None]; t=(r*d[:,None]).sum(-1); m=np.linalg.norm(r-t[...,None]*d[:,None],axis=-1)
            for x,y in zip(*np.where((m<tol)&(t>.02)&(t<L[:,None]-.02))): add.setdefault(int(o[x]),[]).append((float(t[x,y]),int(pts[y])))
        if not add: break
        n=len(k); new=[]; ns=[]; drop={q%n for q in add}
        for f in drop:
            poly=[]
            for s in range(3): poly.append(int(k[f,s])); poly+=[p for _,p in sorted(add.get(f+s*n,[]))]
            t=ear(V,poly); new+=t; ns+=[src[f]]*len(t)
        d=list(drop); k=np.concatenate([np.delete(k,d,0),np.array(new,dtype=k.dtype).reshape(-1,3)]); src=np.concatenate([np.delete(src,d),np.array(ns,dtype=src.dtype)]); g=(k[:,0]!=k[:,1])&(k[:,1]!=k[:,2])&(k[:,0]!=k[:,2]); k,src=k[g],src[g]
    return k,src

def bary(p,T):
    a,b,c=T; v0,v1,v2=b-a,c-a,p-a; d00,d01,d11,d20,d21=v0@v0,v0@v1,v1@v1,v2@v0,v2@v1; q=d00*d11-d01*d01
    if abs(q)<1e-14: j=int(np.argmin(((T-p)**2).sum(1))); return np.eye(3)[j]
    v=(d11*d20-d01*d21)/q; w=(d00*d21-d01*d20)/q; r=np.clip([1-v-w,v,w],0,1); return r/r.sum()
def scatter(A,step):
    """삼각형 묶음 위에 넓이에 비례해 고르게 뿌린 점: (삼각형 번호, 무게중심 좌표)"""
    ar=np.linalg.norm(np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]),axis=1)/2; n=np.clip((ar/step**2).astype(int)+1,1,400); i=np.repeat(np.arange(len(A)),n); k=np.concatenate([np.arange(x) for x in n]); u=((k+.5)/n[i]); v=(k*.6180339887+.37)%1.; r=np.sqrt(u); return i,np.stack([1-r,r*(1-v),r*v],1),ar[i]/n[i]
def samples(T):
    A=T[...,:3]*[.25,-.25,TALL]; i,b,w=scatter(A,.6); q=(T[i]*b[...,None]).sum(1); n=q[:,5:8]; n=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); g=np.cross(A[:,1]-A[:,0],A[:,2]-A[:,0]); g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-9); return (A[i]*b[...,None]).sum(1),g[i],n,q[:,8],w
def refit(tri,G,smp):
    W=[x for x in tri if not x[0]]
    if not W: return
    S=np.array([1,1,TALL]); A=np.array([[G[v]*S for v in x[1]] for x in W]); N=np.array([x[3] for x in W]); i,b,_=scatter(A,.6); tr=cKDTree(np.concatenate([(A[i]*b[...,None]).sum(1),N[i]*3.],1)); X,g,n,ao,w=smp; d,j=tr.query(np.concatenate([X,g*3.],1)); ok=d<2.5; j=i[j[ok]]; X,n,ao,w=X[ok],n[ok],ao[ok],w[ok]
    if len(X)<3: return
    # 꼭짓점과 면 방향이 같은 것끼리 한 값
    un={}; id_=np.zeros((len(W),3),int); val=[]
    for a,x in enumerate(W):
        for c,v in enumerate(x[1]):
            for k,(m,u) in enumerate(un.setdefault(v,[])):
                if m@x[3]>.8: id_[a,c]=u; break
            else: un[v].append((x[3],len(val))); id_[a,c]=len(val); val.append([x[3][0],x[3][1],x[2][c][8]])
    val=np.array(val); T_=A[j]; v0,v1,v2=T_[:,1]-T_[:,0],T_[:,2]-T_[:,0],X-T_[:,0]; d00,d01,d11,d20,d21=[(p*q).sum(1) for p,q in((v0,v0),(v0,v1),(v1,v1),(v2,v0),(v2,v1))]; dn=np.maximum(d00*d11-d01*d01,1e-12); B=(d11*d20-d01*d21)/dn; C=(d00*d21-d01*d20)/dn; bc=np.clip(np.stack([1-B-C,B,C],1),0,1); bc/=bc.sum(1,keepdims=True)
    m=len(val); M=np.zeros((m,m)); R=np.zeros((m,3)); y=np.stack([n[:,0],n[:,1],ao],1); I=id_[j]
    for a in range(3):
        for c in range(3): np.add.at(M,(I[:,a],I[:,c]),w*bc[:,a]*bc[:,c])
        np.add.at(R,I[:,a],(w*bc[:,a])[:,None]*y)
    lam=.03*max(np.trace(M)/m,1e-6); s=np.linalg.solve(M+np.eye(m)*lam,R+val*lam)
    for a,x in enumerate(W):
        for c in range(3):
            q=s[id_[a,c]]; h=np.array([q[0],q[1],0.]); l=np.linalg.norm(h); h=h/l if l>1e-6 and h@x[3]/l>.3 else x[3]; x[2][c][5:8]=h; x[2][c][8]=min(max(q[2],.2),1.)
def one(it):
    """반환: 이름, 정점(양자화 전 9값), 단계별 번호 목록"""
    name,w,h,solid,t=it; pos=t[...,:3].reshape(-1,3); q=np.round(pos*[16,16,256]).astype(np.int64); u,i=np.unique(q,axis=0,return_inverse=True); P=u/[16.,16,256]; k=i.reshape(-1,3); src=np.arange(len(k)); g=(k[:,0]!=k[:,1])&(k[:,1]!=k[:,2])&(k[:,0]!=k[:,2]); k,src=k[g],src[g]
    V=P*[.25,-.25,TALL]; k,src=close(V,k,src)
    # 정점마다 그 자리에 있던 면들의 무늬 좌표·법선·음영
    wed={}
    for f,s in zip(k,src):
        T=t[s]; TV=T[:,:3]*[.25,-.25,1]
        for v in f: b=bary(P[v]*[.25,-.25,1],TV); a=b@T; n=a[5:8]; wed.setdefault(int(v),[]).append((n/max(np.linalg.norm(n),1e-9),a[3],a[4],a[8]))
    # 옆면의 음영과 법선은 원래 면에서 고르게 뽑은 점들에 맞춰 다시 정한다(정점 값만 물려받으면 모서리의 좁은 그늘이 벽 전체로 번진다)
    T=t; wall=(T[...,7].mean(1)<=.04); smp=samples(T[wall]) if wall.any() else None
    out=[]; ids={}; L=[]; I=k.reshape(-1).astype(np.uint32); G=P*[.25,-.25,1]; prev=I
    for e in ERR:
        dst=np.zeros(len(I),np.uint32); r=np.zeros(1,np.float32); n=mo.simplify(dst,I,V.astype(np.float32),target_index_count=3,target_error=e,options=mo.SIMPLIFY_ERROR_ABSOLUTE|mo.SIMPLIFY_PRUNE,result_error=r); J=dst[:n]
        if n<3 or n>len(prev): J=prev
        prev=J; tri=[]
        for f in J.reshape(-1,3):
            gn=np.cross(G[f[1]]-G[f[0]],G[f[2]]-G[f[0]]); l=np.linalg.norm(gn)
            if l<1e-9: continue
            gn/=l; c=[max(wed[int(v)],key=lambda x:x[0]@gn) for v in f]; top=sum(x[0][2]>.04 for x in c)>=2 if gn[2]>.02 else False; hz=np.array([gn[0],gn[1],0.]); hz/=max(np.linalg.norm(hz),1e-9); q=[]
            for v,x in zip(f,c):
                v=int(v)
                if top: uv=(P[v][0],P[v][1]) if x[0][2]<=.04 else (x[1],x[2]); nn=gn if gn[2]>.05 else np.array([gn[0],gn[1],.05]); ao=1.
                else:
                    y=[z for z in wed[v] if z[0][2]<=.04 and z[0]@hz>.6]
                    if y: x=max(y,key=lambda z:z[0]@hz); uv=(x[1],x[2]); nn=hz; ao=x[3]
                    else: uv=(P[v][0]-hz[0]*.55,P[v][1]+hz[1]*.55); nn=hz; ao=.7
                q.append(np.array([*P[v],uv[0],uv[1],*nn,ao]))
            tri.append((top,[int(v) for v in f],q,hz))
        if smp is not None: refit(tri,G,smp)
        idx=[]
        for _,_,q,_ in tri:
            for a in q:
                key=tuple(np.round(a*[16,16,256,16,16,20,20,20,24]).astype(int)); j_=ids.get(key)
                if j_ is None: j_=ids[key]=len(out); out.append(a)
                idx.append(j_)
        L.append(idx)
    return name,np.array(out).reshape(-1,9),L,len(t)
if __name__=='__main__':
    D=sys.argv[1] if len(sys.argv)>1 else 'fineout'; F=sys.argv[2:] or [p for p in sorted(glob.glob(D+'/*.bin'),key=lambda p:p.endswith('extra.bin')) if os.path.exists(p[:-4]+'0_a.png')]; t0=time.time(); M={}
    for f in F:
        for it in read(f):
            if not SKIP.search(it[0]): M[it[0]]=it          # 같은 이름은 나중 묶음의 것을 쓴다
    ASM=set(open('asm.txt').read().split()) if os.path.exists('asm.txt') else set(); A=[]      # 조립한 건물은 변환기가 만들어 둔 단순 메시를 그대로 쓴다
    for n in sorted(x for x in ASM&set(M) if os.path.exists(f'cachel/{x}.pkl')): import pickle; v,L,c=pickle.load(open(f'cachel/{n}.pkl','rb')); A.append((n,v,L,c)); M.pop(n)
    with Pool(2) as p: R=p.map(one,list(M.values()),chunksize=8)+A
    b=io.BytesIO(); b.write(struct.pack('>i',len(R))); T=[0]*(len(ERR)+1); nv=0
    for name,v,L,n in R:
        assert len(v)<65536; nb=name.encode(); b.write(struct.pack('>H',len(nb))+nb+struct.pack('>i',len(v))); nv+=len(v); T[0]+=n
        for c,q in((0,16),(1,16),(2,256),(3,16),(4,16)): b.write(np.clip(np.round(v[:,c]*q),-32768,32767).astype('>i2').tobytes())
        for c in(5,6,7): b.write(np.clip(np.round(v[:,c]*127),-127,127).astype('>i1').tobytes())
        b.write((np.clip(v[:,8],0,1)*255).astype(np.uint8).tobytes())
        for j,x in enumerate(L): b.write(struct.pack('>i',len(x))+np.array(x,'>u2').tobytes()); T[j+1]+=len(x)//3
    z=gzip.compress(b.getvalue(),9); open(D+'/lod.bin','wb').write(z); print('단순 메시',len(R),'정점',nv,'삼각형(원래, 단계별)',T,[f'{x/T[0]*100:.0f}%' for x in T],'%.1fMB'%(len(z)/1e6),'%.0fs'%(time.time()-t0))
