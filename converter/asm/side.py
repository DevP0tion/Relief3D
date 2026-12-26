"""옆모습. 원본에는 옆면이 없으므로 건물마다 용도에 맞춰 설계한다(표는 plans.py)
 A 비탈: 원본 바깥 테두리의 기운 면을 옆면으로 읽는다   B 받침 - 들어간 벽 - 윗단   C 들어간 벽의 패널 홈
 들어간 벽에는 원본에 없는 부속을 붙인다. 부속은 윗단 밑에만 있어 위에서는 보이지 않는다(hidden에서 검사)
 색 조각은 윗단 모서리에서 끝나고 옆면으로 내려가지 않는다"""
import numpy as np, math, zlib
from scipy import ndimage as ndi
import forge as S, recipes as Q
from forge import *
OFF=False
# ---- 부속: 벽면이 x=0, 바깥이 +x(깊이 d까지), 가로 y는 가운데가 0, 높이 z는 0부터 h까지. 반환 [(입체, 재질, 깎는 폭)]
MAT={'dark':('4a4b53',.7,.3),'mid':('6e7080',.45,.7),'light':('989aa4',.4,.75),'pale':('b0b9c0',.38,.75),'black':('26272d',.8,.1),'copper':('b98a62',.4,.8),'glow':('ff9a4a',.6,.0),'cool':('7fb7e8',.35,.1),'steel':('c9d0d6',.25,.9)}
bx=lambda x0,x1,y0,y1,z0,z1:M.cube((x1-x0,y1-y0,z1-z0)).translate((x0,y0,z0))
def cyl(p0,p1,r,n=12): return tube(p0,p1,r,n)
def poly_y(P,y0,y1):
    """(x,z) 단면을 y로 뽑는다"""
    c=Q.C([np.array(P,float)]); c=c if c.area()>0 else Q.C([np.array(P[::-1],float)]); m=M.extrude(c,y1-y0); return m.transform(np.array([[1,0,0,0],[0,0,-1,y1],[0,1,0,0]],float))
def poly_x(P,x0,x1):
    """(y,z) 단면을 x로 뽑는다"""
    c=Q.C([np.array(P,float)]); c=c if c.area()>0 else Q.C([np.array(P[::-1],float)]); return M.extrude(c,x1-x0).transform(np.array([[0,0,1,x0],[1,0,0,0],[0,1,0,0]],float))
def frame(w,h,d,t=.28): return bx(0,d,-w/2,w/2,0,h)-bx(-1,d+1,-w/2+t,w/2-t,t,h-t)
def vent(w,h,d):
    """환기구: 틀 안의 비스듬한 살"""
    n=max(int((h-.5)/.62),2); s=(h-.5)/n; L=[(frame(w,h,d*.62),'mid',.07),(bx(0,.06,-w/2+.2,w/2-.2,.2,h-.2),'black',0)]; return L+[(M.hull_points(np.array([(x,y,.25+s*i+z) for y in(-w/2+.24,w/2-.24) for x,z in((.05,s*.86),(.05,s*.62),(d*.5,s*.1),(d*.5,s*.34))])),'light',0) for i in range(n)]
def fins(w,h,d):
    """방열판: 세로 날"""
    n=max(int(w/.58),3); s=w/n; return [(bx(0,d*.3,-w/2,w/2,0,h),'dark',.05)]+[(poly_y([(0,.1),(d*.92,.35),(d*.92,h-.35),(0,h-.1)],-w/2+s*(i+.5)-.11,-w/2+s*(i+.5)+.11),'mid',0) for i in range(n)]
def stack(w,h,d):
    """가로 방열판: 층층이 쌓인 판"""
    n=max(int(h/.5),3); s=h/n; return [(bx(0,d*.45,-w/2+.2,w/2-.2,0,h),'dark',.05)]+[(bx(0,d*.9,-w/2,w/2,s*(i+.5)-.09,s*(i+.5)+.09),'light',0) for i in range(n)]
def door(w,h,d):
    """두꺼운 문: 틀, 문짝, 경첩, 가로 빗장"""
    L=[(frame(w,h,d*.8,.3),'mid',.08),(bx(0,d*.5,-w/2+.3,w/2-.3,0,h-.3),'light',.08)]; y=w/2-.55
    for z in(h*.25,h*.7): L.append((cyl((d*.55,-w/2+.36,z-.35),(d*.55,-w/2+.36,z+.35),.15,8),'steel',0))
    return L+[(bx(d*.5,d*.72,-w/2+.8,y,h*.46,h*.46+.26),'dark',.05),(bx(d*.5,d*.85,y-.3,y,h*.3,h*.66),'dark',.05)]
def safe(w,h,d):
    """금고 문: 둥근 손잡이와 빗장"""
    r=min(w,h)*.24; L=[(frame(w,h,d*.8,.34),'dark',.08),(bx(0,d*.55,-w/2+.34,w/2-.34,.1,h-.34),'light',.1)]; c=(0,h*.5); ring=cyl((d*.55,0,c[1]),(d*.86,0,c[1]),r,16)-cyl((d*.5,0,c[1]),(d*1.1,0,c[1]),r-.17,16); L.append((ring,'steel',0))
    for a in(0,60,120): L.append((bx(d*.62,d*.78,-r+.05,r-.05,-.07,.07).rotate((a,0,0)).translate((0,0,c[1])),'steel',0))
    for y in(-1,1):
        for z in(.22,.78): L.append((bx(d*.4,d*.8,y*(w/2-.55)-.28,y*(w/2-.55)+.28,h*z-.14,h*z+.14),'mid',.05))
    return L
def gate2(w,h,d):
    """양쪽으로 열리는 큰 문: 가운데 이음과 가로 보강대"""
    L=[(frame(w,h+.0,d*.85,.32),'mid',.08)]
    for s in(-1,1): a,b_=sorted((s*.05,s*(w/2-.32))); L.append((bx(0,d*.45,a,b_,0,h-.32),'light',.08)); L+=[(bx(d*.4,d*.62,a+.12,b_-.12,z,z+.24),'dark',.04) for z in(h*.24,h*.58)]
    return L
def pipes(w,h,d,n=None):
    """세로 배관: 양 끝 플랜지와 가운데 고정쇠"""
    r=min(d*.36,.42); n=n or max(min(int(w/(r*2.9)),5),1); s=w/n; L=[]
    for i in range(n): y=-w/2+s*(i+.5); L+=[(cyl((d*.5,y,-.05),(d*.5,y,h+.05),r,12),'light',0),(cyl((d*.5,y,0),(d*.5,y,.3),r*1.32,12)+cyl((d*.5,y,h-.3),(d*.5,y,h),r*1.32,12),'mid',0)]
    return L+[(bx(0,d*.62,-w/2+.05,w/2-.05,h*.5-.17,h*.5+.17),'dark',.04)]
def elbow(w,h,d):
    """옆으로 들어와 아래로 꺾이는 굵은 관과 밸브"""
    r=min(d*.4,h*.13,.5); y=w*.22; z=h*.66; L=[(cyl((d*.5,-w/2,z),(d*.5,y+r*.2,z),r,12)+cyl((d*.5,y,0),(d*.5,y,z+r*.8),r,12),'light',0)]; L+=[(cyl((d*.5,-w/2,z),(d*.5,-w/2+.3,z),r*1.35,12)+cyl((d*.5,y,0),(d*.5,y,.3),r*1.35,12),'mid',0)]; v=cyl((d*.5,-w*.14,z),(d*.95,-w*.14,z),.1,8); wh=cyl((d*.78,-w*.14,z),(d*.95,-w*.14,z),r*1.1,12)-cyl((d*.7,-w*.14,z),(d*1.2,-w*.14,z),r*.72,12); return L+[(v+wh,'accent',0)]
def port(w,h,d):
    """둥근 연결구"""
    r=min(w,h)*.36; z=h*.5; L=[(bx(0,d*.25,-w/2,w/2,.05,h-.05),'mid',.08),(cyl((0,0,z),(d*.8,0,z),r,16)-cyl((d*.3,0,z),(d*1.2,0,z),r*.66,16),'light',0),(cyl((d*.2,0,z),(d*.34,0,z),r*.7,16),'black',0)]
    return L+[(cyl((d*.2,y*r*1.0,z+q*r*1.0),(d*.4,y*r*1.0,z+q*r*1.0),.11,6),'steel',0) for y in(-1,1) for q in(-1,1)]
def cans(w,h,d,col='light'):
    """세워 놓은 통: 띠 둘과 좁아지는 양 끝"""
    r=min(d*.46,.62); n=max(min(int(w/(r*2.25)),5),1); s=w/n; L=[]
    for i in range(n): y=-w/2+s*(i+.5); L+=[(cyl((d*.5,y,h*.1),(d*.5,y,h*.9),r,12)+cyl((d*.5,y,0),(d*.5,y,h),r*.6,12),col,0),(cyl((d*.5,y,h*.24),(d*.5,y,h*.24+.2),r*1.08,12)+cyl((d*.5,y,h*.72),(d*.5,y,h*.72+.2),r*1.08,12),'dark',0)]
    return L
def cells(w,h,d):
    """전지: 색이 칠해진 머리가 달린 통"""
    r=min(d*.44,.56); n=max(int(w/(r*2.35)),1); s=w/n; L=[(bx(0,d*.9,-w/2,w/2,0,h*.16),'dark',.05)]
    for i in range(n): y=-w/2+s*(i+.5); L+=[(cyl((d*.5,y,h*.1),(d*.5,y,h*.78),r,10),'mid',0),(cyl((d*.5,y,h*.78),(d*.5,y,h*.92),r,10),'accent',0),(cyl((d*.5,y,h*.92),(d*.5,y,h),r*.4,6),'steel',0)]
    return L
def coil(w,h,d,n=None):
    """감은 코일: 심과 층층의 고리"""
    r=min(d*.48,.62); n=n or max(min(int(w/(r*2.7)),5),1); s=w/n; L=[]
    for i in range(n):
        y=-w/2+s*(i+.5); m=max(int(h/.62),3); g=h/m; L.append((cyl((d*.5,y,0),(d*.5,y,h),r*.55,6),'dark',0)); L.append((S.union([cyl((d*.5,y,g*(q+.5)-.13),(d*.5,y,g*(q+.5)+.13),r,8) for q in range(m)]),'copper',0))
    return L
def ribs(w,h,d,n=None):
    """버팀벽: 받침과 윗단을 잇는 세로 지지대"""
    n=n or max(int((w+.7)/2.2),1); return [(poly_y([(0,0),(d*.96,0),(d*.96,h*.14),(d*.5,h*.6),(d*.5,h),(0,h)],y-.32,y+.32),'mid',.06) for y in (np.linspace(-w/2+.35,w/2-.35,n) if n>1 else (0.,))]
def jack(w,h,d):
    """유압 실린더 한 쌍: 굵은 통에서 밝은 막대가 나온다"""
    L=[(bx(0,d*.9,-w/2,w/2,0,.32),'dark',.05)]; r=min(d*.44,.55); n=max(min(int(w/(r*3.4)),4),1); s=w/n
    for i in range(n): y=-w/2+s*(i+.5); L+=[(cyl((d*.5,y,.2),(d*.5,y,h*.56),r,10),'mid',0),(cyl((d*.5,y,h*.5),(d*.5,y,h),r*.5,8),'steel',0),(cyl((d*.5,y,h*.5),(d*.5,y,h*.6),r*1.18,10),'accent',0)]
    return L
def strut(w,h,d):
    """V자로 벌어진 유압 버팀대"""
    r=min(d*.32,.4); L=[]
    for s in(-1,1): a=np.array([d*.5,s*w*.1,.15]); b_=np.array([d*.5,s*(w/2-r),h-.1]); q=a+(b_-a)*.55; L+=[(cyl(a,q,r,12),'mid',0),(cyl(q-(b_-a)*.03,b_,r*.52,10),'steel',0),(cyl(q-(b_-a)*.05,q+(b_-a)*.02,r*1.15,12),'accent',0)]
    return L+[(bx(0,d*.8,-w*.18-.2,w*.18+.2,0,.34),'dark',.05)]
def brace(w,h,d):
    """X자 버팀대"""
    L=[(frame(w,h,d*.5,.26),'mid',.06)]; a=math.degrees(math.atan2(h-.4,w-.4)); l=math.hypot(h-.4,w-.4)/2
    return L+[(bx(d*q,d*(q+.24),-l,l,-.15,.15).rotate((s*a,0,0)).translate((0,0,h/2)),'light',.03) for s,q in((1,.1),(-1,.28))]
def panel(w,h,d):
    """볼트로 박은 판"""
    L=[(bx(0,d*.3,-w/2,w/2,.12,h-.12),'mid',.09),(bx(d*.28,d*.42,-w/2+.5,w/2-.5,.62,h-.62),'light',.07)]; return L+[(cyl((d*.25,y*(w/2-.28),z),(d*.45,y*(w/2-.28),z),.12,6),'steel',0) for y in(-1,1) for z in(.4,h-.4)]
def groove(w,h,d):
    """패널 홈(파내는 부속)"""
    return [(M.hull_points(np.array([(-.26,y,z) for y in(-w/2+.25,w/2-.25) for z in(.35,h-.35)]+[(.3,y,z) for y in(-w/2,w/2) for z in(.1,h-.1)])),'cut',0)]
def slot(w,h,d):
    """물건이 드나드는 투입구: 덮개 밑의 어두운 구멍과 받침턱"""
    z=h*.62; return [(bx(0,d*.35,-w/2,w/2,.1,h-.1),'mid',.08),(poly_y([(0,h*.92),(d*.92,z),(d*.92,z-.22),(0,z-.05)],-w/2+.12,w/2-.12),'light',.05),(bx(d*.3,d*.38,-w/2+.35,w/2-.35,h*.24,z-.06),'black',0),(poly_y([(0,h*.24),(d*.8,h*.17),(d*.8,h*.05),(0,h*.05)],-w/2+.2,w/2-.2),'dark',.04)]
def fire(w,h,d,arch=True):
    """화구 문: 둥근 윗단 틀 속에서 달아오른 빛이 보인다"""
    a=[(-w/2+.05,0),(w/2-.05,0),(w/2-.05,h*.58)]+[((w/2-.05)*math.cos(t),h*.58+(h*.38)*math.sin(t)) for t in np.linspace(0,math.pi,9)[1:-1]]+[(-w/2+.05,h*.58)] if arch else [(-w/2+.05,0),(w/2-.05,0),(w/2-.05,h-.05),(-w/2+.05,h-.05)]; k=.66 if arch else .74; inn=[(y*k,h*.1+z*k*1.04) for y,z in a]; L=[(poly_x(a,0,d*.75)-poly_x(inn,-1,d*2),'dark',.08),(poly_x([(y*.98,z) for y,z in inn],.0,.1),'glow',0)]; n=max(int(w/.9),2)
    return L+[(bx(d*.3,d*.45,y-.07,y+.07,h*.1,h*.1+h*.8*k*1.1),'mid',0) for y in np.linspace(-w*k*.34,w*k*.34,n)]
def slit(w,h,d):
    """달아오른 가로 틈"""
    return [(bx(0,d*.6,-w/2,w/2,.1,h-.1)-S.union([bx(d*.15,d*2,-w/2+.35,w/2-.35,h*z-.2,h*z+.2) for z in(.3,.7)]),'dark',.08)]+[(bx(d*.1,d*.2,-w/2+.3,w/2-.3,h*z-.22,h*z+.22),'glow',0) for z in(.3,.7)]
def fan(w,h,d):
    """송풍구: 둥근 틀 속의 날개"""
    r=min(w,h)*.46; z=h/2; L=[(bx(0,d*.2,-w/2,w/2,.02,h-.02),'mid',.07),(cyl((0,0,z),(d*.8,0,z),r,20)-cyl((d*.12,0,z),(d*2,0,z),r-.2,20),'light',0),(cyl((d*.1,0,z),(d*.21,0,z),r-.15,20),'black',0),(cyl((d*.2,0,z),(d*.66,0,z),r*.24,12),'dark',0)]
    for i in range(6): L.append((M.hull_points(np.array([(d*.3,-.05,r*.16),(d*.55,.22,r*.16),(d*.3,-.12,r-.24),(d*.55,.3,r-.24),(d*.36,-.05,r*.16),(d*.61,.22,r*.16),(d*.36,-.12,r-.24),(d*.61,.3,r-.24)])).rotate((60*i,0,0)).translate((0,0,z)),'steel',0))
    return L
def cable(w,h,d):
    """가로로 지나가는 전선 다발과 접속함"""
    r=min(d*.2,.2); L=[(cyl((d*.35,-w/2,z),(d*.35,w/2,z),r,8),'dark' if i%2 else 'copper',0) for i,z in enumerate(np.linspace(h*.3,h*.7,3))]; return L+[(bx(0,d*.75,-.55,.55,h*.16,h*.84),'light',.08),(bx(d*.74,d*.82,-.3,.3,h*.4,h*.6),'accent',0)]+[(bx(0,d*.55,y-.13,y+.13,h*.22,h*.78),'mid',.04) for y in(-w/2+.3,w/2-.3) if w>2.6]
def gauge(w,h,d):
    """둥근 계기와 가는 관"""
    r=min(w*.4,h*.24,.7); z=h*.66; return [(cyl((0,0,z),(d*.55,0,z),r,16)-cyl((d*.4,0,z),(d*2,0,z),r*.76,16),'mid',0),(cyl((d*.3,0,z),(d*.43,0,z),r*.8,16),'pale',0),(bx(d*.42,d*.47,-.05,.05,z-.05,z+r*.55),'accent',0),(cyl((d*.3,0,0),(d*.3,0,z-r*.9),.16,8),'steel',0),(cyl((d*.3,0,h*.12),(d*.3,0,h*.2),.27,8),'mid',0)]
def tankw(w,h,d):
    """들여다보이는 물통 창"""
    return [(frame(w,h,d*.7,.3),'mid',.08),(bx(0,d*.2,-w/2+.25,w/2-.25,.25,h*.62),'cool',0),(bx(0,d*.1,-w/2+.25,w/2-.25,h*.6,h-.25),'black',0)]+[(bx(d*.2,d*.45,-w/2+.25,w/2-.25,z-.08,z+.08),'light',0) for z in(h*.36,h*.68)]
def roll(w,h,d):
    """굴림대: 두 레일 사이의 굵은 가로 롤러 두세 개. 롤러마다 가는 축과 고무 띠"""
    n=min(max(int((h-.2)/1.25),2),4); s=(h-.12)/n; r=min(d*.44,s*.4); L=[(bx(0,d*.92,y,y+.3,0,h),'mid',.06) for y in(-w/2,w/2-.3)]
    for i in range(n):
        z=.06+s*(i+.5); L+=[(cyl((d*.5,-w/2+.2,z),(d*.5,w/2-.2,z),r*.4,8),'steel',0),(cyl((d*.5,-w/2+.5,z),(d*.5,w/2-.5,z),r,14),'mid',0),(union([cyl((d*.5,y-.13,z),(d*.5,y+.13,z),r*1.07,14) for y in((-w*.24,w*.24) if w>1.9 else (0,))]),'dark',0)]
        L+=[(cyl((d*.92,y,z),(d*1.0,y,z),min(r*.5,.13),6),'steel',0) for y in(-w/2+.15,w/2-.15)]
    return L
def drum(w,h,d):
    """가로로 누운 굵은 통과 죔쇠"""
    r=min(d*.49,h*.3); z=h*.5; return [(cyl((d*.5,-w/2+.2,z),(d*.5,w/2-.2,z),r,14)+cyl((d*.5,-w/2,z),(d*.5,w/2,z),r*.7,14),'light',0)]+[(bx(0,d*.98,y-.17,y+.17,z-r*1.2,z+r*1.2),'dark',.05) for y in((-w*.25,w*.25) if w>2.4 else (0,))]
def rack(w,h,d):
    """줄지어 꽂힌 기판"""
    n=max(int((h-.4)/.7),2); s=(h-.4)/n; L=[(frame(w,h,d*.7,.2),'dark',.05)]
    for i in range(n): z=.2+s*(i+.5); L+=[(bx(0,d*.5,-w/2+.25,w/2-.25,z-s*.36,z+s*.36),'mid',.03),(bx(d*.48,d*.58,-w/2+.45,-w/2+.45+w*.22,z-.08,z+.08),'accent',0),(bx(d*.48,d*.56,w*.02,w/2-.5,z-.1,z+.1),'black',0)]
    return L
def armor(w,h,d):
    """겹친 장갑판: 아래가 두껍고 위가 얇은 두 장과 볼트 줄"""
    a=h*.54; L=[(poly_y([(0,.06),(d*.9,.06),(d*.9,a-.22),(d*.68,a),(0,a)],-w/2,w/2),'self',.07),(poly_y([(0,a+.14),(d*.55,a+.14),(d*.55,h-.3),(d*.35,h-.08),(0,h-.08)],-w/2+.12,w/2-.12),'self',.07)]; n=max(int(w/1.9),2)
    return L+[(cyl((d*.85,y,a*.5),(d*1.0,y,a*.5),.15,6)+cyl((d*.5,y,a+.14+(h-a)*.42),(d*.66,y,a+.14+(h-a)*.42),.13,6),'steel',0) for y in np.linspace(-w/2+.42,w/2-.42,n)]
def lens(w,h,d):
    """빛줄기가 나가는 창: 안으로 좁아지는 틀 속의 색 유리"""
    r=min(w*.46,h*.44); z=h*.5; return [(bx(0,d*.35,-w/2,w/2,.06,h-.06),'mid',.08),(cyl((0,0,z),(d*.9,0,z),r,8)-cyl((d*.3,0,z),(d*1.3,0,z),r*.68,8),'light',.05),(cyl((d*.25,0,z),(d*.5,0,z),r*.66,8),'accent',0)]
KIT=dict(armor=armor,lens=lens,vent=vent,fins=fins,stack=stack,door=door,safe=safe,gate=gate2,pipes=pipes,elbow=elbow,port=port,cans=cans,cells=cells,coil=coil,ribs=ribs,jack=jack,strut=strut,brace=brace,panel=panel,groove=groove,slot=slot,fire=fire,slit=slit,fan=fan,cable=cable,gauge=gauge,tank=tankw,roll=roll,drum=drum,rack=rack)

# ---- 몸체를 옆모습에 맞춰 깎고 부속을 붙인다
def rim_profile(r,O):
    """바깥 윤곽에서 안쪽으로 들어가며 본 높이. 반환 (바깥 비탈의 폭, 턱 높이)"""
    import auto; k=r.k; top=auto.topmap(r.body,k.W,k.H); q=2; H_,W_=top.shape; X,Y=np.meshgrid((np.arange(W_)+.5-W_/2)/(4*q),(H_/2-np.arange(H_)-.5)/(4*q)); ins=inside(O,np.stack([X.ravel(),Y.ravel()],1)).reshape(H_,W_); d=ndi.distance_transform_edt(np.pad(ins,1))[1:-1,1:-1]/(4*q); b=np.floor(d/.25).astype(int); P=[]
    for i in range(0,int(min(k.W,k.H)/8/.25)):
        w=ins&(b==i)&(top>.05)
        if w.sum()<8: break
        P.append(float(np.median(top[w])))
    P=np.array(P); i=0
    if len(P)<3: return 0.,float(P[-1]) if len(P) else 4.
    s=np.diff(P); s0=float(np.median(s[:3])) if len(s)>=3 else float(s[0])
    if s0<.09: return 0.,float(P[1])
    while i<len(s) and s[i]>.1 and (i<2 or abs(s[i]-s0)<.5*s0) and i<9: i+=1       # 기울기가 달라지면 거기까지가 바깥 비탈
    return min((i+.5)*.25,2.2),float(P[min(i,len(P)-1)])
def accent_col(r):
    """건물의 강조색(부속의 작은 부분에 쓴다)"""
    import auto; k=r.k; q=(k.fam!=r.main)&(k.fam!=-1)&k.al
    if q.sum()<30: return Q.np.array([.69,.72,.75])
    return auto.F.unlab(np.median(k.o.base[q],0))
MULT={'armor':2.4,'lens':1.2,'fan':1.3,'port':1.3,'gauge':1.2,'door':1.8,'fire':1.9,'safe':1.9,'brace':1.9,'strut':2.1,'elbow':2.6,'groove':1.7,'panel':1.8,'slot':2.,'rack':2.2,'tank':2.6}      # 둥글거나 네모난 부속은 이 비율보다 넓어지면 옆으로 늘리지 않고 나란히 놓는다
def share(row,a,b_,h,gap,g2=.24,least=1.25):
    """벽의 폭을 부속끼리 나눈다. 반환: [(부속, 시작, 폭)]"""
    row=list(row); W_=[]
    while row:
        tw=(b_-a)-gap*(len(row)-1); s=sum(q for _,q in row); W_=[tw*q/s for _,q in row]
        if min(W_)>=least or len(row)==1: break
        row.pop(int(np.argmin(W_)))
    R=[]
    for (nm,_),w_ in zip(row,W_): c_=max(int(w_/(h*MULT.get(nm,99))),1); R+=[(nm,(w_-g2*(c_-1))/c_,g2 if q else gap) for q in range(c_)]
    if not R: return []
    fr=((b_-a)-sum(w_ for _,w_,_ in R)-sum(g for *_,g in R[1:]))/max(len(R)-1,1); y=a; out=[]
    for q,(nm,w_,g) in enumerate(R): y+=(g+fr) if q else 0.; out.append((nm,y,w_)); y+=w_
    return out
def skin(r):
    """옆모습을 만든다. 표의 방식 글자는 앞뒤 벽과 좌우 벽(한 글자면 네 벽 모두)
     A 원본의 바깥 비탈이 절반 넘게 내려오는 벽, 그 밑의 파인 칸 속에 부속   B 들어간 벽 앞에 부속   C 윗단과 거의 같은 폭의 벽을 칸칸이 파고 그 속에 부속   V 밑이 좁고 위로 벌어지는 벽, 파인 칸 속에 부속"""
    import plans, auto
    r.side=None; n=r.name; pl=plans.PLAN.get(n)
    if OFF or pl is None: return
    k=r.k; d=Q.EDGE; al=k.fill(k.al); al=k.sym(al) if k.fold==4 and k.H==k.W else al; O=k.cs(al)^k.tile(d); big=[C([p]) for p in O.to_polygons() if Q.S_area(p)>4]; O=(Q.union2(big) if big else O)-auto.corner(k,d,.4)
    if O.is_empty(): return
    w,zd=rim_profile(r,O)
    if zd<3.4: r.side=dict(zc=.45*zd,O=O,zs=0.,ins=0.); return       # 낮은 받침: 색 조각만 중간에서 끝낸다
    size=min(k.W,k.H)/32; zf=Q.tops(r.body,S.disc(0,0,1.2,12))[0] if r.gate else None; allm=S.union([p.m for p in r.P]); tmk=getattr(r,'tm',None); touch=bool((((k.fam!=r.main)&k.al)|(tmk if tmk is not None and tmk.shape==k.al.shape else False))[[0,1,2,-1,-2,-3]].any()); st=pl['st']
    if st[0]=='A' and not touch:       # 바깥 비탈 위에 색 조각이 걸쳐 있어도 띠처럼 내려온다
        qd=ndi.distance_transform_edt(np.pad(k.al,1))[1:-1,1:-1]; edge=np.minimum.reduce([*np.meshgrid(np.minimum(np.arange(k.W)+1,k.W-np.arange(k.W)),np.minimum(np.arange(k.H)+1,k.H-np.arange(k.H)))]); touch=bool(((k.fam!=r.main)&k.al&(np.minimum(qd,edge)<=max(w-.35,0)*4)).sum()>6)
    slope_=st[0]=='A' and not touch and w>=.7       # 가장자리에 색 조각이 있으면 비탈을 타고 띠처럼 내려오므로 쓰지 않는다
    if st[0]=='A': st='C'
    under_=allm.translate((0,0,-.12)); mainL=np.array(auto.F.unlab(np.median(k.o.base[(k.fam==r.main)&k.al],0))); hf=min(max(.11*zd,.7),1.3); cuts=[]; side=[]; F_=S.grow(O,-.12); rows=lambda j:pl['F'] if j%2 else pl['S']
    gx=np.arange(-k.W/8+.0625,k.W/8,.125); gy=np.arange(k.H/8-.0625,-k.H/8,-.125); GX,GY=np.meshgrid(gx,gy); Mk=inside(O,np.stack([GX.ravel(),GY.ravel()],1)).reshape(GX.shape); ex=[]
    for j in range(4): q=np.rot90(Mk,-j); n_=q.shape[0]; w_=q.shape[1]; far_=np.where(q.any(1),w_-np.argmax(q[:,::-1],axis=1),0)/8-w_/16; ex.append(float(np.percentile(far_[int(n_*.16):int(np.ceil(n_*.84))],14)))
    box=lambda x0,x1,y0,y1,z0,z1,j:bx(x0,x1,y0,y1,z0,z1).rotate((0,0,90.*j))
    T=[st[0] if j%2 else st[-1] for j in range(4)]; si=int(size); i0={1:.62,2:.95,3:1.15}.get(si,1.35); ic=.14 if slope_ else {1:.2,2:.26}.get(si,.32); iv={1:.85,2:1.3,3:1.6}.get(si,1.85); dc={1:.55,2:.8,3:1.}.get(si,1.15); un=.2 if slope_ else .3 if set(T)=={'C'} else min(max(.52*i0,.3),.7)       # 윗단 밑을 비스듬히 깎아 처마처럼 벽과 잇는다
    th=max(w*1.15+.45+un,((.42 if size<3 else .34) if slope_ else pl['sh'])*zd) if w>=.3 else max(un+.8,min(pl['sh'],.25)*zd); th=min(th,.6*zd); hv=.25 if slope_ else min(.45,.16*th); ze=zd-th+un+hv; zs=zd-th; slope=(loft(O,ze,getattr(r,'rim',None) or S.grow(O,-w),zd) if w>=.3 else prism(O,ze,zd)); cs_=allm.slice(max(zs*.6,.6))
    room=lambda q:((S.grow(O,-q)-S.grow(O,-q-.42))-cs_).area()<=.04*(S.grow(O,-q)-S.grow(O,-q-.42)).area()       # 속이 빈 건물은 벽이 얇아지지 않을 만큼만 들인다
    while i0>.3 and not room(i0): i0-=.12
    while iv>.3 and not room(iv): iv-=.12
    while dc>.2 and not room(ic+dc): dc-=.12
    if i0<=.3: T=['C' if q=='B' else q for q in T]
    if iv<=.5: T=['C' if q=='V' else q for q in T]
    ins=[{'B':i0,'C':ic,'V':iv}[q] for q in T]; N=S.grow(O,-min(min(ins),.3))^S.rect(-ex[2]+ins[2],-ex[3]+ins[3],ex[0]-ins[0],ex[1]-ins[1])
    N=N.simplify(.09)      # 귀퉁이에 남는 아주 짧은 변은 모서리를 깎을 때 면을 찢는다
    if N.is_empty() or N.area()<.4*O.area(): N=S.grow(O,-max(ins)); ex=[O.rotate(-90.*j).bounds()[2]-max(ins)+ins[j] for j in range(4)]
    up=loft(N,zs,O,zs+un)+prism(O,zs+un,ze)+slope+prism(O,zd,99); low=prism(N,-1,zs); tk=max([.5]+[dc+.35 for q in T if q=='C']); ring=low-prism(S.grow(N,-tk),-2,zs+1); wedge=lambda ax:prism(Q.union2([Q.C([np.array(q,float)]) for q in(([(0,0),(99,-99),(99,99)],[(0,0),(-99,99),(-99,-99)]) if ax==0 else ([(0,0),(99,99),(-99,99)],[(0,0),(-99,-99),(99,-99)]))]),-3,99)
    waist=S.union([p.m for p in r.P])^ring
    for p in r.P: p.m=(p.m^up)+((p.m^low)-ring)
    F_=F_^S.grow(S.union([p.m for p in r.P]).project(),-.05)       # 윗단이 O보다 조금 좁은 건물에서도 받침과 부속이 위에서 보이지 않게
    if 'V' in T:       # 밑이 좁고 위로 벌어지는 벽
        hull=(loft(N,hf*.7,S.grow(O,-.1),zs+un)-low)-up; hull=hull if T[0]==T[1] else hull^wedge(0 if T[0]=='V' else 1); waist=waist+hull
    fm=prism(F_,0,hf-.22)+loft(F_,hf-.22,S.grow(F_,-.22),hf)
    if pl['foot']=='f':
        x0,y0,x1,y1=F_.bounds(); q=max(max(ins)*2.,.2*(x1-x0)*.5+.4); L=[S.rect(*b) for b in((x0,y0,x0+q,y0+q),(x1-q,y0,x1,y0+q),(x0,y1-q,x0+q,y1),(x1-q,y1-q,x1,y1))]
        if x1-x0>13: m_=q*.5; L+=[S.rect(-m_,y0,m_,y0+q),S.rect(-m_,y1-q,m_,y1),S.rect(x0,-m_,x0+q,m_),S.rect(x1-q,-m_,x1,m_)]
        fm=fm^prism(Q.union2(L),-1,9); waist=waist-(prism(F_,-2,hf*.8)-prism(S.grow(N,-.45),-3,99))
    side.append((fm-prism(S.grow(N,-.45),-3,99),'foot',.1)); post=pl['post'] and 'B' in T
    if post: x0,y0,x1,y1=F_.bounds(); q=i0+.62; L=Q.union2([S.rect(*b) for b in((x0,y0,x0+q,y0+q),(x1-q,y0,x1,y0+q),(x0,y1-q,x0+q,y1),(x1-q,y1-q,x1,y1))])^S.grow(F_,-.12); side.append(((prism(L,hf-.05,zs+un+.01)-prism(S.grow(N,-.1),-1,99))^under_,'post',.09))
    for j in range(4):
        e,q=ex[j],T[j]; sl=N.rotate(-90.*j)^S.rect(e-ins[j]-.09,-99,e-ins[j]-.03,99)
        if sl.is_empty(): continue
        seg=max(sl.decompose(),key=lambda c:c.area()).bounds(); mg={'B':.92 if post else .55,'C':.6 if si==1 else .8,'V':.55 if si==1 else .75}[q]; a,b_=seg[1]+mg,seg[3]-mg; z0,z1=(hf+.1,zs-.06) if q=='B' else (hf+.28,zs-.22) if q=='C' else (hf+.15,zs-.02); dd={'B':i0-.17,'C':dc*.94,'V':iv*.72}[q]
        if zf is not None and j%2==0: z1=min(z1,zf-.62)
        if z1-z0<1.1 or b_-a<1.2: continue
        for nm,y,w_ in share(rows(j),a,b_,z1-z0,.3 if q=='B' else .6,.24 if q=='B' else .45):
            back=e-ins[j]-(dc if q=='C' else 0.); m_=0. if q=='B' else .05
            if q!='B' and nm!='groove': cuts.append(box(back,e+1.,y,y+w_,z0,z1,j))
            for m,mt,bv in KIT[nm](w_-2*m_,z1-z0-2*m_,dd):
                m=m.translate((back if nm!='groove' else e-ins[j],y+w_/2,z0+m_)).rotate((0,0,90.*j))
                if mt=='cut': cuts.append(m)
                else: side.append((m^prism(F_,0,zs+.28)^under_,mt,bv))
    if cuts: waist=waist-S.union(cuts)
    r.P=[p for p in r.P if not p.m.is_empty()]; look=lambda q:dict(col=np.clip(mainL*.56,0,1),rough=.55,metal=.55) if q=='B' else dict(col=np.clip(mainL*.9,0,1),rough=.44,metal=.7)
    if T[0]==T[1] or 'B' not in T: r.metal('들어간 벽',waist,(0,0,-4),b=.1,**look(T[0]))
    else: [r.metal('들어간 벽',waist^wedge(a_),(0,0,-4),b=.1,**look(T[a_])) for a_ in(0,1)]
    r.side=dict(zc=ze-.22,O=O,zs=zs,ins=max(ins),N=N,up=up,zd=zd); r.body=(r.body^up)+(r.body^low)
    G_={}
    for m,mt,bv in side: G_.setdefault((mt,bv),[]).append(m)
    ac=accent_col(r) if getattr(r,'ac',None) is None else np.array(r.ac); tm=n+'-team' in Q.kit.reg
    for (mt,bv),L in G_.items():
        m=S.union(L)
        if mt=='accent' and tm: r.team('옆면 부속',m,(0,0,-3),b=bv); continue
        col,ro,me=(np.clip(mainL*.8,0,1),.45,.7) if mt=='foot' else (np.clip(mainL*.9,0,1),.45,.7) if mt=='post' else (ac,.45,.35) if mt=='accent' else (np.clip(mainL*.86,0,1),.42,.7) if mt=='self' else (np.array([int(MAT[mt][0][i:i+2],16) for i in(0,2,4)])/255.,*MAT[mt][1:]); r.add('받침' if mt=='foot' else '귀퉁이 기둥' if mt=='post' else '옆면 부속',m,col,(0,0,-6 if mt=='foot' else -3),bv,ro,me)
    r.__dict__.pop('top',None)
BODY=('몸체','테두리','밑동','몸통','비탈 몸통')
def hidden(r):
    """옆면 부속이 위에서 보이는 넓이, 제곱 유닛(없어야 한다)"""
    import auto; s=getattr(r,'side',None); X=('옆면 부속','받침','귀퉁이 기둥')
    if not s: return 0.
    a=[p.m for p in r.P if p.name in X]; b=[p.m for p in r.P if p.name not in X]
    if not a or not b: return 0.
    A,B=auto.topmap(S.union(a),r.k.W,r.k.H,4),auto.topmap(S.union(b),r.k.W,r.k.H,4); return float(((A>B+.02)&(A>0)).sum())/256
