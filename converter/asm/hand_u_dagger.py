"""dagger: 어깨가 넓고 앞이 낮은 작은 보행 로봇. 원본에 없는 값: 높이 전부, 배 밑과 정강이의 모양, 등의 배기구(위에서 보이지 않는다)
원본 둘레의 어두운 테는 벽으로 세우지 않고, 그 폭만큼 나온 어두운 몸체로 만든다. 위에서 본 윤곽이 원본과 같아진다"""
from body import *
PEAK.update({'dagger':8.6,'dagger-base':5.2,'dagger-leg':3.7,'large-weapon':7.8})
RIM='565666'; MID='a4a6b0'; DARK='5c5e6e'      # 원본의 989aa4와 6e7080: 금속으로 그리면 차이가 줄어 조금 벌린다
@b('dagger')
def dagger(r):
    k=r.k; full=outer('dagger'); al=k.cs(k.fill(k.al)); eye=tidy(k.cs(k.fill(k.hexs('ffa665','d06b53')))); red=k.cs(k.hexs('d06b53')); light=k.cs(k.hexs('b0b9c0')); dark=k.cs(k.hexs('6e7080')); mid=al-light-dark-eye; w=kit.Kit('large-weapon',plain('large-weapon'),1); arm=S.grow(w.cs(w.fill(w.al)),.12).translate((4,2)); light=light+((arm+arm.mirror((1,0)))^al)-eye; mid=mid-light      # 밝은 어깨는 무기 밑까지 이어진다
    core=hull((3.9,0,1.3,5.3,6.1,(.3,.4)),(2.9,0,1.75,4.9,6.9,(.5,.6)),(1.1,0,2.25,4.5,7.9,(.8,.8)),(-1.7,0,2.25,4.5,8.,(.8,.8)),(-3.9,0,1.4,5.1,6.3,(.4,.5)))
    wide=hull((3.2,0,5.4,5.4,5.95,.25),(1.4,0,5.8,4.9,6.4,(.5,.6)),(-.9,0,5.8,4.8,6.9,(.8,.7)),(-2.4,0,4.6,5.,6.6,(.7,.5)),(-3.9,0,2.9,5.3,5.9,.25))-prism(S.rect(-2.6,.4,2.6,9),0,20)      # 가슴 비탈을 얕게 뚫고 나오지 않게 앞쪽은 몸통 밖에서 끝낸다
    m=within(core+wide,full); body=m; glass=within(hull((1.05,0,.95,6.8,8.1,(.2,.1)),(.1,0,1.3,6.8,8.6,(.42,.1)),(-1.1,0,1.3,6.8,8.5,(.42,.1)),(-2.05,0,1.1,6.6,8.02,(.2,.1))),eye)
    m=m-prism(S.grow(eye,.02),7.45,20)-prism(S.rect(-.85,-9,.85,-3.05),5.3,5.85); m,(c_,l_,d_)=inlay(m,5.7,mid,light,dark,gap=.004,deep=.012); collar=loft(S.grow(eye,.34),7.72,S.grow(eye,.05),8.12)-prism(S.grow(eye,.01),0,20); front=prism(tidy(red),0,60)
    r.metal('차대',m,(0,0,-1),col=RIM,b=.14); r.metal('몸통',c_,(0,0,1),col=MID,b=.02); r.metal('덮개 테',collar-c_-l_,(0,0,2),col=MID,b=.03); r.metal('밝은 장갑',l_,(0,0,3),col='b0b9c0',b=.02); r.metal('뒤 비탈',d_,(0,-3,1),col=DARK,b=.02); r.paint('조종석',glass-front,'ffa665',(0,0,5),b=.015,rough=.3); r.paint('조종석 앞',glass^front,'d06b53',(0,1,5),b=.015,rough=.3)
    r.metal('배기구',union([prism(S.rect(-.9,-3.6,.9,-3.),z,z+.12) for z in(5.38,5.6)])^body,(0,-4,0),col='4a4b53',b=.03)
@b('dagger-base')
def hip(r):
    c=S.grow(r.k.cs(r.k.al),-.45); r.metal('골반',within(hull((1.6,0,1.2,3.1,4.1,.3),(.5,0,2.,2.7,4.4,.45),(-1.2,0,2.,2.7,4.4,.45),(-2.4,0,1.2,3.1,4.1,.3)),c),col='6e7080',b=.16)
    r.metal('회전축',lathe((0,-.4,4.),(0,-.4,r.H),[(0,1.9),(.35,1.9),(.45,1.6),(1,1.6)]),(0,0,2),col='4a4b53',b=.08); r.metal('고관절',lathe((-2.6,-.3,3.5),(2.6,-.3,3.5),[(0,.55),(.12,.7),(.3,.7),(.3,.5),(.7,.5),(.7,.7),(.88,.7),(1,.55)]),(0,0,-2),col='4a4b53',b=.06)
@b('dagger-leg')
def leg(r):
    sole=pp((4,14.6),(7,17),(10,17),(13,15),(19,8),(19,-5),(15,-10),(11,-13.6),(5,-13.6),(2,-10),(2,-5),(4,-2)); lid=pp((7.4,4),(13,4),(16,1),(16,-4),(12.5,-10.5),(5.4,-10.5),(5.4,-5),(7.4,-3)); foot=within(hull((4.25,2.2,.9,.3,.55,.1),(2.4,2.6,2.1,.3,1.,(.4,.1)),(-.7,2.7,2.3,.3,1.75,(1.,.1)),(-1.9,2.5,2.2,.3,1.7,(1.,.1)),(-3.45,2.1,1.5,.3,.8,(.35,.1))),sole)
    r.metal('밑창',loft(S.grow(sole,-.2),0,S.grow(sole,-.06),.32),(0,0,-2),col='4a4b53',b=.06); foot,(up,)=inlay(foot,.62,lid); r.metal('발',foot,(0,0,-1),col=RIM,b=.13); r.metal('발등',up,(0,0,1),col='6e7080',b=.09)
    r.metal('발목',lathe((2.5,-.75,1.4),(2.45,-.7,2.15),[(0,1.1),(.55,1.1),(1,.85)])-foot-up,(0,0,2),col='4a4b53',b=.06); r.metal('정강이',limb((2.48,-.72,1.9,(.75,.85,.4)),(2.1,-.35,3.1,(.6,.7,.5))),(0,0,3),col='6e7080',b=.1); r.metal('무릎',lathe((1.4,-.3,3.1),(2.8,-.3,3.1),[(0,.45),(.15,.57),(.85,.57),(1,.45)]),(2,0,3),col='4a4b53',b=.05)
@b('large-weapon')
def gun(r):
    k=r.k; over=C(); d_=kit.Kit('dagger',plain('dagger'),1); over=S.grow(d_.cs(d_.fill(d_.al)),.05).translate((-4,-2)); al=k.cs(k.fill(k.al)); full=(outer('large-weapon-outline')-over)+S.grow(al,.04); full=S.grow(S.grow(full,.16),-.16).simplify(.07)      # 어두운 테는 몸통 밑에 깔린다: 몸통이 덮는 자리에서는 뺀다
    band=k.cs(k.hexs('ffa665')); light=k.cs(k.hexs('b0b9c0')); dark=k.cs(k.hexs('6e7080')); mid=al-band-light-dark
    m=hull((4.3,.1,1.7,5.1,6.7,(.4,.4)),(2.6,.1,1.8,4.95,7.05,(.8,.7)),(-1.,.05,1.8,4.8,7.8,(1.1,1.)),(-2.9,.1,1.65,5.,7.3,(.95,.8)),(-4.1,.2,1.1,5.5,6.4,(.45,.45)))
    side=hull((.6,-.9,1.,5.3,6.6,(.4,.4)),(-1.,-1.3,1.3,5.,7.1,(.65,.5)),(-2.4,-1.,1.2,5.2,6.8,(.5,.4)))
    m=within(m+side,full)^prism(S.rect(-9,-9,9,3.6),0,60); m=m-lathe((-.62,5.,5.95),(-.62,2.4,5.95),[(0,.53),(1,.53)])-lathe((3.,-1.1,5.95),(1.72,-1.1,5.95),[(0,.52),(1,.52)]); low=prism(S.rect(-9,-9,9,9),0,5.45); jaw=(m^low)^prism(S.grow(full,-.16),0,60); m=m-low
    slot=union([prism(pp((0,y),(12,y),(12,y+1.5),(0,y+1.5)),5.62,6.18) for y in(7.4,9.8,12.2)]); m=m-(slot-prism(S.grow(full,-.16),0,60))
    m,(c_,l_,d_,o_)=inlay(m,6.02,mid,light,dark,band,gap=.004,deep=.012); r.metal('포구 테',within(lathe((-.62,2.6,5.95),(-.62,3.82,5.95),[(0,.54),(.85,.54),(1,.48)],bore=.34,deep=1.),full),(0,3,0),col='4a4b53',b=.03)
    q=prism(S.rect(.9,-3.05,9,1.5),5.58,5.99); wall=m^q; m=m-q; wall=wall^prism(S.grow(full,-.05),0,60); r.metal('옆 장갑',wall,(2,0,0),col='6e7080',b=.04)
    r.metal('회전축',within(lathe((1.95,-1.1,5.95),(1.5,-1.1,5.95),[(0,.3),(.3,.4),(1,.4)]),full),(2,0,0),col='6e7080',b=.04)
    r.metal('아래 덮개',jaw,(0,0,-2),col='4a4b53',b=.1); r.metal('외피',m,(0,0,0),col=RIM,b=.12); r.metal('몸통',c_,(0,0,1),col=MID,b=.015); r.metal('밝은 장갑',l_,(-1,0,2),col='b0b9c0',b=.015); r.metal('어두운 띠',d_,(1,0,2),col=DARK,b=.015); r.paint('색 띠',o_,'ffa665',(0,0,3),b=.015)
