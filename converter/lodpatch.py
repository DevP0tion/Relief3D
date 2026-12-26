"""조립한 건물의 먼 거리 메시만 lod.bin에서 바꿔 끼운다(시험용으로 빨리 넣을 때). 사용: lodpatch.py [폴더=fineout]"""
import sys,gzip,struct,pickle,numpy as np
D=sys.argv[1] if len(sys.argv)>1 else 'fineout'; b=gzip.decompress(open(D+'/lod.bin','rb').read()); o=4; n,=struct.unpack_from('>i',b,0); E={}
for _ in range(n):
    s=o; l,=struct.unpack_from('>H',b,o); name=b[o+2:o+2+l].decode(); o+=2+l; c,=struct.unpack_from('>i',b,o); o+=4+c*14
    for k in range(3): q,=struct.unpack_from('>i',b,o); o+=4+q*2
    E[name]=b[s:o]
import os
for name in open('asm.txt').read().split():
    if not os.path.exists(f'cachel/{name}.pkl'): continue
    v,L,_=pickle.load(open(f'cachel/{name}.pkl','rb')); assert len(v)<65536; nb=name.encode(); r=struct.pack('>H',len(nb))+nb+struct.pack('>i',len(v))
    for c,q in((0,16),(1,16),(2,256),(3,16),(4,16)): r+=np.clip(np.round(v[:,c]*q),-32768,32767).astype('>i2').tobytes()
    for c in(5,6,7): r+=np.clip(np.round(v[:,c]*127),-127,127).astype('>i1').tobytes()
    r+=(np.clip(v[:,8],0,1)*255).astype(np.uint8).tobytes()
    for x in L: r+=struct.pack('>i',len(x))+np.array(x,'>u2').tobytes()
    E[name]=r
open(D+'/lod.bin','wb').write(gzip.compress(struct.pack('>i',len(E))+b''.join(E.values()),6)); print('단순 메시',len(E))
