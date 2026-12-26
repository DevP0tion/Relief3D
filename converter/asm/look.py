"""미리보기: 게임 셰이더와 같은 식으로 그린다(그림자, 바닥 반사 포함). 시점: 방위, 내려다보는 각, 거리"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__))))
import moderngl,numpy as np,os,math
from PIL import Image
from view import look
SH=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/../assets/shaders/surface.glsl'
VS="#version 330\nin vec3 p;in vec3 n;in vec2 uv;in vec2 uc;uniform mat4 M;uniform mat4 L;out vec3 N;out vec2 U;out vec2 C;out vec3 W;out vec4 S;void main(){gl_Position=M*vec4(p,1);N=n;U=uv;C=uc;W=p;S=L*vec4(p+n*.12,1);}"
FS="""#version 330
in vec3 N;in vec2 U;in vec2 C;in vec3 W;in vec4 S;uniform sampler2D t1;uniform sampler2D t2;uniform sampler2D sh;uniform vec3 eye;uniform vec3 sun;uniform float flat_;uniform float dbg;uniform vec4 u_area;out vec4 o;
#define texture2D texture
SURF
void main(){ vec3 g=S.xyz*.5+.5; float s=0.; for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)s+=step(g.z-.0008,texture(sh,g.xy+vec2(i,j)*.00035).r); s/=9.;
 vec4 a=texture(t1,C),b=texture(t2,U); vec3 n=normalize(N); float ao=b.a; float ne=smoothstep(.955,.985,a.a); vec3 nc=a.rgb; a.rgb*=.82+.18*clamp(ao*1.6,0.,1.); a.a*=clamp((ao-.05)/.35,.15,1.);
 if(flat_>.5){ a=vec4(.33,.33,.35,0); b=vec4(.5,.5,.9,1); n=vec3(0,0,1); ao=1.; }
 float d=dot(n,sun); s*=smoothstep(-.02,.16,d); if(flat_>1.5) { o=vec4(.93,.93,.94,1); return; }
 if(dbg>.5&&flat_<.5){ o=vec4(dbg<1.5?vec3(ao):dbg<2.5?n*.5+.5:dbg<3.5?vec3(s):a.rgb,1); return; }
 vec3 lc=surface(a.rgb,n,normalize(eye-W),sun,b.z,mix(a.a,0.,ne),ao,s,W); if(flat_<.5&&ne>0.){ float f=clamp(dot(n,normalize(eye-W)),0.,1.),f2=f*f; lc=mix(lc,mix(mix(nc*nc*.95,nc*1.06,smoothstep(.05,.75,f)),vec3(1.),.18*f2*f2),ne*.86); } /* 네온관: 켜진 모습 */ o=vec4(lc,1); }"""
class V:
    def __init__(s,w,h,ground=True,back=(.10,.10,.12)):
        s.c=moderngl.create_standalone_context(**({'backend':'egl'} if __import__('sys').platform=='linux' else {})); s.w,s.h=w,h; s.dbg=0; s.back=back; s.ground=ground
        s.p=s.c.program(vertex_shader=VS,fragment_shader=FS.replace('SURF',open(SH).read())); s.d=s.c.program(vertex_shader="#version 330\nin vec3 p;uniform mat4 L;void main(){gl_Position=L*vec4(p,1);}",fragment_shader="#version 330\nvoid main(){}")
        s.f=s.c.framebuffer([s.c.renderbuffer((w*2,h*2))],s.c.depth_renderbuffer((w*2,h*2))); s.st=s.c.depth_texture((4096,4096)); s.st.compare_func=''; s.sf=s.c.framebuffer(depth_attachment=s.st); s.it=[]
        g=np.full((4,4,3),80,np.uint8); s.g=s.c.texture((4,4),3,g.tobytes())
    def clear(s): s.it=[]
    def add(s,o,x=0,y=0,z=0,explode=0.,ang=0):
        import dress as D; t1,t2=o.tex if hasattr(o,'tex') else D.textures(o); H,W=t1.shape[:2]; P=o.P.copy(); 
        if explode: P=P+np.array([p.out for p in o.parts])[o.part][:,None]*explode
        N=o.N; uc=o.uv if hasattr(o,'tex') else np.repeat(D.cell(o.sw,o.sn,H)[:,None],3,1)
        if ang: c,q=math.cos(math.radians(ang)),math.sin(math.radians(ang)); R=np.array([[c,q,0],[-q,c,0],[0,0,1]]); P=P@R; N=N@R
        d=np.concatenate([(P+[x,y,z]).reshape(-1,3),N.reshape(-1,3),(o.uv/[W,H]).reshape(-1,2),(uc/[W,H]).reshape(-1,2)],1).astype('f4'); T=[]
        for t in(t1,t2): q=s.c.texture((W,H),4,np.ascontiguousarray(t).tobytes()); q.build_mipmaps(max_level=2); q.filter=(moderngl.NEAREST,moderngl.NEAREST) if hasattr(o,'tex') else (moderngl.LINEAR_MIPMAP_LINEAR,moderngl.LINEAR); q.anisotropy=8; q.repeat_x=q.repeat_y=False; T.append(q)
        s.it.append((s.c.buffer(d.tobytes()),T))
    def shot(s,at,yaw,pit,dist,fov=24,R=None):
        y,p=math.radians(yaw),math.radians(pit); eye=np.array(at,float)+dist*np.array([math.sin(-y)*math.cos(p)*-1*-1,-math.cos(y)*math.cos(p),math.sin(p)]); return s.render(eye,at,fov,R or dist*.6)
    def render(s,eye,at,fov,R):
        sun=np.array([.62,-.34,.66]); sun/=np.linalg.norm(sun)
        g=np.array([[-400,-400,0],[400,-400,0],[400,400,0],[-400,-400,0],[400,400,0],[-400,400,0]],float); g=np.concatenate([g,np.tile([0,0,1.],(6,1)),np.zeros((6,4))],1).astype('f4'); gb=s.c.buffer(g.tobytes())
        at=np.array(at,float); f=-sun; r=np.cross(f,[0,1,0]);r/=np.linalg.norm(r);u=np.cross(r,f); L=np.eye(4); L[0,:3]=r/R;L[1,:3]=u/R;L[2,:3]=f/200; L[:3,3]=-L[:3,:3]@at; L=L.astype('f4')
        s.sf.use(); s.sf.clear(depth=1.); s.c.enable(moderngl.DEPTH_TEST); s.d['L'].write(L.T.tobytes())
        for b,_ in s.it: s.c.vertex_array(s.d,[(b,'3f 7x4','p')]).render()
        M=look(eye,at,fov,s.w/s.h); s.f.use(); s.f.clear(*s.back); s.st.use(2); s.g.use(3); p=s.p
        for k,v in dict(sh=2,t1=0,t2=1,u_ground=3).items():
            if k in p: p[k]=v
        p['M'].write(M.T.tobytes()); p['L'].write(L.T.tobytes()); p['eye']=tuple(eye); p['sun']=tuple(sun); p['u_area']=(-200,-200,1/400.,1); p['flat_']=1.; p['dbg']=float(s.dbg)
        if s.ground: s.c.vertex_array(p,[(gb,'3f 3f 2f 2f','p','n','uv','uc')]).render()
        p['flat_']=0.
        for b,T in s.it: T[0].use(0);T[1].use(1); s.c.vertex_array(p,[(b,'3f 3f 2f 2f','p','n','uv','uc')]).render()
        return Image.frombytes('RGB',(s.w*2,s.h*2),s.f.read()).transpose(Image.FLIP_TOP_BOTTOM).resize((s.w,s.h),Image.LANCZOS)
