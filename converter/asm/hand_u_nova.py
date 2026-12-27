"""nova: 어깨에 날처럼 앞으로 뻗은 치료 광선기를 얹고 등에 추진기 두 개를 멘 가벼운 지원 로봇(canBoost: 떠오른다). 원본에 없는 값: 높이 전부, 배 밑, 뒤로 꺾인 다리, 뒤의 분사구, 발사구의 렌즈(위에서 보이지 않는다)
원본 둘레의 어두운 테는 그 폭만큼 나온 어두운 몸체로 만든다"""
from body import *
PEAK.update({'nova':8.7,'nova-base':5.2,'nova-leg':4.,'heal-weapon':8.3})
RIM='565666'; MID='a4a6b0'; DARK='5c5e6e'; LIGHT='b0b9c0'; IRON='4a4b53'; LEAF='62ae7e'; GLOW='84f490'
@b('nova')
def nova(r):
    k=r.k; full=outer('nova',.4,.32).simplify(.1); al=k.cs(k.fill(k.al)); tip=k.comp(23,12); lens=k.comp(23,18); eye=tidy(k.cs(k.fill(tip|lens))); tail=k.cs(k.comp(23,30)); cross=k.cs(k.comp(23,25))
    glow=k.cs(k.hexs(GLOW)&~lens&~k.comp(23,30)); leaf=k.cs(k.hexs(LEAF)&~tip&~k.comp(23,25)); light=k.cs(k.hexs(LIGHT)); dark=k.cs(k.hexs('6e7080')); mid=al-light-dark-eye-tail-cross-glow-leaf
    core=hull((3.8,0,1.15,5.,5.8,(.25,.25)),(2.6,0,2.05,4.5,6.8,(.6,.5)),(1.1,0,2.2,4.2,7.7,(.9,.8)),(-1.3,0,2.2,4.2,7.6,(.9,.8)),(-3.85,0,1.3,5.,6.2,(.4,.4)))
    arm=hull((2.6,2.9,.7,5.4,6.1,.2),(1.4,3.1,1.7,5.1,6.7,(.5,.4)),(-1.3,3.4,2.1,5.1,6.75,(.55,.4)),(-3.,2.9,1.4,5.3,6.2,.3))
    pod=hull((-1.6,2.,.8,4.9,6.9,(.4,.3)),(-3.1,2.,1.1,4.4,6.75,(.5,.5)),(-4.1,1.95,1.,5.,6.35,(.45,.3)),(-4.7,1.95,.75,5.3,5.95,(.2,.15)))
    full=(full^S.rect(-9,-4.72,9,9))+S.rect(-1.5,-3.72,1.5,-2.5); web=hull((-3.1,1.2,.9,4.9,6.2,(.3,.3)),(-3.75,1.2,.8,5.,6.05,(.25,.25)),(-4.25,1.35,.55,5.1,5.9,(.2,.2))); m=within(core+both(arm)+both(pod)+both(web),full); dome=within(M.hull_points(np.array([(0,1.45,8.55),(0,2.3,7.15),(0,2.3,6.5)]+[(g*x,y,z) for g in(-1,1) for x,y,z in((.45,.35,r.H),(.42,-.45,r.H-.06),(1.02,.75,7.95),(1.05,-.35,7.95),(.55,-1.05,7.75),(1.05,.75,6.5),(1.05,-.35,6.5),(.55,-1.05,6.5))],float)),eye)
    jet=both(lathe((2.,-3.1,5.05),(2.,-4.3,4.45),[(0,.6),(.55,.6),(.6,.72),(1,.62)],n=14,bore=.44,deep=.5)); m=m-prism(S.rect(-.6,-9,.6,-3.3),5.2,5.78)
    m,(c_,l_,d_,x_,t_,g_,f_,e_)=inlay(m,5.85,mid,light,dark,cross,tail,glow,leaf,eye,gap=.004,deep=.012); front=prism(tidy(k.cs(tip)),0,60)
    r.metal('차대',m,(0,0,-1),col=RIM,b=.13); r.metal('몸통',c_,(0,0,1),col=MID,b=.02); r.metal('밝은 장갑',l_,(0,0,3),col=LIGHT,b=.02); r.metal('추진기 덮개',d_,(0,-3,1),col='868899',b=.02)
    r.paint('등판',x_+f_+(e_-dome),LEAF,(0,0,3),b=.02); r.paint('밝은 등판',t_+g_,GLOW,(0,-1,3),b=.02); r.paint('덮개',dome-front,GLOW,(0,0,5),b=.03,rough=.3); r.paint('덮개 앞',dome^front,LEAF,(0,1,5),b=.03,rough=.3)
    slits=union([prism(S.rect(-.6,-3.6,.6,-3.2),z,z+.13) for z in(5.3,5.52)])^within(core,full); r.metal('배기구',slits,(0,-4,0),col=IRON,b=.03); axle=both(lathe((1.6,.1,5.5),(4.,.1,5.5),[(0,.62),(.36,.62),(.37,.76),(.62,.76),(.63,.62),(1,.62)],n=14)); r.metal('어깨 축',within(axle,full),(0,0,-3),col=IRON,b=.05); r.metal('분사구',within(jet,full),(0,-3,-2),col=IRON,b=.04)
@b('nova-base')
def hip(r):
    c=S.grow(r.k.cs(r.k.al),-.45); r.metal('골반',within(hull((1.7,0,1.1,3.2,4.,.3),(.4,0,2.1,2.75,4.35,(.4,.5)),(-1.5,0,2.3,2.75,4.35,(.4,.6)),(-3.,0,1.2,3.3,4.1,.3)),c),col='6e7080',b=.16)
    r.metal('회전축',lathe((0,-.4,4.),(0,-.4,r.H),[(0,1.8),(.35,1.8),(.45,1.5),(1,1.5)],n=14),(0,0,2),col=IRON,b=.08); r.metal('고관절',lathe((-2.8,-.5,3.5),(2.8,-.5,3.5),[(0,.6),(.1,.75),(.24,.75),(.24,.5),(.76,.5),(.76,.75),(.9,.75),(1,.6)],n=14),(0,0,-2),col=IRON,b=.06)
@b('nova-leg')
def leg(r):
    k=r.k; sole=outer('nova-leg',.4,.32).simplify(.1); up=k.cs(k.comp(39,20)); heel=k.cs(k.comp(38,31)).simplify(.12)
    foot=within(hull((5.2,3.6,1.1,.3,.8,(.2,.1)),(3.4,3.8,2.,.3,1.15,(.35,.1)),(1.4,3.7,2.1,.3,1.7,(.7,.1)),(-1.6,3.5,2.3,.3,1.8,(.8,.1)),(-4.2,3.3,1.2,.3,.9,(.35,.1))),sole)
    arch=M.hull_points(np.array([(x,y,z) for x in(0,9) for y,z in((-1.9,-1),(1.7,-1),(-1.9,0),(1.7,0),(-1.2,.62),(1.,.62))],float)); foot=foot-arch-prism(pp((12.7,30),(15.7,30),(14.6,11.5),(13.6,11.5)),.5,9)
    r.metal('밑창',loft(S.grow(sole,-.2),0,S.grow(sole,-.06),.32)-arch,(0,0,-2),col=IRON,b=.06); foot,(u_,h_)=inlay(foot,.55,up,heel,gap=.004,deep=.012); r.metal('발',foot,(0,0,-1),col=RIM,b=.13); r.metal('발등',u_+h_,(0,0,1),col='787a8b',b=.02)
    boot=hull((1.45,4.05,.9,.9,1.72,.12),(.9,4.05,.9,.9,2.05,(.35,.1)),(-1.1,3.95,.95,.9,2.15,(.35,.1)),(-1.95,4.,.8,.9,1.65,.2)); r.metal('발목 덮개',within(boot,S.grow(up,-.12)),(0,0,2),col='787a8b',b=.08)
    r.metal('발목',lathe((2.9,.5,1.5),(4.5,.5,1.5),[(0,.6),(.12,.75),(.88,.75),(1,.6)],n=14),(2,0,2),col=IRON,b=.05)
    shin=hull((1.05,3.7,.55,1.2,2.,.2),(-.2,3.6,.75,1.3,2.9,(.3,.3)),(-1.7,3.4,.7,2.2,3.7,(.3,.3)),(-2.3,3.4,.5,2.6,3.5,.2))
    r.metal('정강이',within(shin,sole),(0,0,3),col='6e7080',b=.12); r.metal('무릎',lathe((2.4,-1.7,3.1),(4.35,-1.7,3.1),[(0,.42),(.12,.55),(.88,.55),(1,.42)],n=14),(2,0,3),col=IRON,b=.05)
    r.metal('허벅지',M.batch_hull([lathe((2.35,-1.7,3.1),(3.05,-1.7,3.1),[(0,.38),(.2,.48),(.8,.48),(1,.38)],n=14),lathe((2.1,-.45,3.5),(2.95,-.45,3.5),[(0,.5),(.2,.62),(.8,.62),(1,.5)],n=14)]),(0,0,4),col=RIM,b=.08)
@b('heal-weapon')
def gun(r):
    k=r.k; d_=kit.Kit('nova',plain('nova'),1); over=S.grow(d_.cs(d_.fill(d_.al)),.05).translate((-4.5,0)); al=k.cs(k.fill(k.al)); full=(outer('heal-weapon-outline',.4,.32).simplify(.1)-over)+S.grow(al,.04); full=S.grow(S.grow(full,.16),-.16).simplify(.07)-S.rect(-9,-9,-1.03,-1.2)      # 어두운 테는 몸통 밑에 깔린다
    glow=k.cs(k.hexs(GLOW,'80ec8e')); leaf=k.cs(k.hexs(LEAF,'65b581')); light=k.cs(k.hexs(LIGHT)); dark=k.cs(k.hexs('6e7080')); mid=al-glow-leaf-light-dark; light=light+((S.grow(light,.09)-al)^S.rect(-1.5,-9,-.9,2.3))
    m=hull((4.75,-.4,1.45,5.3,6.95,(.25,.25)),(3.,0,1.8,4.95,7.4,(.8,.75)),(1.,0,1.8,4.75,r.H,(1.25,1.)),(-1.3,0,1.8,4.75,8.15,(1.2,1.)),(-3.25,0,1.65,5.35,6.8,(.4,.6)))
    joint=hull((.77,-1.7,1.15,5.3,7.65,(.3,.3)),(.2,-1.7,1.2,5.2,7.75,(.4,.4)),(-1.9,-1.5,1.,5.4,7.4,(.3,.3)))
    m=within(m+joint,full); m=m-lathe((-.88,6.,6.02),(-.88,3.9,6.02),[(0,.45),(1,.45)],n=14); low=prism(S.rect(-9,-9,9,9),0,5.5); jaw=(m^low)^prism(S.grow(full,-.16),0,60); m=m-low
    r.metal('발사구 테',within(lathe((-.88,3.6,6.02),(-.88,4.5,6.02),[(0,.46),(.85,.46),(1,.41)],n=14,bore=.31,deep=.5),full),(0,3,0),col=IRON,b=.03); r.paint('렌즈',lathe((-.88,3.7,6.02),(-.88,4.15,6.02),[(0,.31),(1,.31)],n=14),GLOW,(0,4,0),b=.02,rough=.3)
    m,(d_,f_,g_)=inlay(m,6.3,dark,leaf,glow,gap=.004,deep=.012); m,(c_,l_)=inlay(m,7.02,mid,light,gap=.004,deep=.012); m=m-prism(tidy(light),7.03,60)      # 수직 벽에서 밝은 판과 겹치는 몸체를 덜어 낸다
    q=prism(S.rect(.9,-.9,9,2.6),5.94,6.6); fin=union([prism(S.rect(.9,y,9,y+.2),5.94,6.6) for y in(-1.25,-1.59,-1.93)]); wall=((m^q)^prism(S.grow(full,-.12),0,60)); pit=(m^fin)^prism(S.grow(full,-.3),0,60); m=m-q-fin+pit; r.metal('옆 장갑',wall,(2,0,0),col=MID,b=.04); r.metal('조준축',within(lathe((1.2,.4,6.27),(1.77,.4,6.27),[(0,.62),(.72,.62),(.74,.44),(1,.44)],n=14),full),(2,0,0),col=IRON,b=.03)
    r.metal('아래 덮개',jaw,(0,0,-2),col=IRON,b=.1); r.metal('외피',m,(0,0,0),col=RIM,b=.12); r.metal('몸통',c_,(0,0,1),col=MID,b=.015); r.metal('밝은 장갑',l_,(-1,0,2),col=LIGHT,b=.015); r.metal('어두운 판',d_,(1,0,2),col=DARK,b=.015)
    r.paint('방출판',g_,GLOW,(0,1,3),b=.015,rough=.35); r.paint('방출판 밑동',f_,LEAF,(0,0,3),b=.015)
