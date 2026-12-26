"""몸통에 뚫린 창(안쪽 구멍)의 높이를 적는다: 창으로 보이는 표시판이나 유체가 놓일 자리. window.txt: 이름 높이(게임 단위)"""
import pickle,numpy as np,os
from scipy import ndimage as ndi
out=[]
for n in open('solid.txt').read().split():
    if '@' in n or n.endswith('-top') and not n.startswith('battery') or not os.path.exists(f'cache/{n}.pkl'): continue
    c=pickle.load(open(f'cache/{n}.pkl','rb')); m,z=c[3],c[4]; cc,k=ndi.label(~m); rim=set(np.unique(np.concatenate([cc[0],cc[-1],cc[:,0],cc[:,-1]]))); hole=(cc>0)&~np.isin(cc,list(rim))
    if hole.sum()<40: continue
    ring=ndi.binary_dilation(hole,iterations=3)&m; out.append(f'{n} {np.percentile(z[ring],12)*3:.2f}')
open(('../assets' if os.path.isdir('../assets') else '../mod/assets')+'/window.txt','w').write('\n'.join(out)+'\n'); print(len(out)); print(' | '.join(out))
