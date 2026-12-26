"""미리보기: 게임 셰이더와 같은 식으로 그린다"""
import moderngl,numpy as np
from PIL import Image
from view import look
VS="#version 330\nin vec3 p;in vec2 uv;in float ao;in vec3 n;uniform mat4 M;uniform mat4 L;out vec3 N;out vec2 U;out float A;out vec3 W;out vec4 S;void main(){gl_Position=M*vec4(p,1);N=n;U=uv;A=ao;W=p;S=L*vec4(p,1);}"
FS=lambda:open(('../assets' if __import__('os').path.isdir('../assets') else '../mod/assets')+'/shaders/surface.glsl').read()
HEAD="#version 330\nin vec3 N;in vec2 U;in float A;in vec3 W;in vec4 S;uniform sampler2D t1;uniform sampler2D t2;uniform sampler2D sh;uniform vec3 eye;uniform vec3 sun;uniform float flat_;uniform vec4 u_area;out vec4 o;\n"
MAIN="""
void main(){ vec3 g=S.xyz*.5+.5; float s=0.; for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)s+=step(g.z-.0016,texture(sh,g.xy+vec2(i,j)*.0006).r); s/=9.;
 vec4 a=texture(t1,U),b=texture(t2,U); vec3 n=N; float ao=A; if(N.z>.04){ n.xy=b.xy*2.-1.; n.z=sqrt(max(1.-dot(n.xy,n.xy),.02)); ao=b.a; }
 if(flat_>.5){ a=vec4(.20,.19,.20,0); b=vec4(.5,.5,.9,1); n=vec3(0,0,1); ao=1.; }
 vec3 c=surface(a.rgb,normalize(n),normalize(eye-W),sun,b.z,a.a,ao,s,W); o=vec4(c,1); }"""
class V:
    def __init__(s,w,h):
        s.c=moderngl.create_standalone_context(**({'backend':'egl'} if __import__('sys').platform=='linux' else {}));s.w,s.h=w,h;s.p=s.c.program(vertex_shader=VS,fragment_shader=HEAD+FS()+MAIN); s.d=s.c.program(vertex_shader="#version 330\nin vec3 p;uniform mat4 L;void main(){gl_Position=L*vec4(p,1);}",fragment_shader="#version 330\nvoid main(){}")
        s.f=s.c.framebuffer([s.c.renderbuffer((w*2,h*2))],s.c.depth_renderbuffer((w*2,h*2))); s.st=s.c.depth_texture((4096,4096)); s.st.compare_func=''; s.sf=s.c.framebuffer(depth_attachment=s.st); s.it=[]
    def add(s,tri,t1,t2,x,y,z=0):
        a=tri.reshape(-1,9); H,W=t1.shape[0]/4,t1.shape[1]/4; P=np.stack([(a[:,0]-W/2)/4+x,-(a[:,1]-H/2)/4+y,a[:,2]+z],1); d=np.concatenate([P,a[:,3:4]/W,a[:,4:5]/H,a[:,5:9]],1).astype('f4'); T=[]
        for t in(t1,t2): q=s.c.texture((t.shape[1],t.shape[0]),4,t.tobytes()); q.build_mipmaps(); q.filter=(moderngl.LINEAR_MIPMAP_LINEAR,moderngl.LINEAR); q.anisotropy=8; q.repeat_x=q.repeat_y=False; T.append(q)
        s.it.append((s.c.buffer(d.tobytes()),T))
    def render(s,eye,at,fov,R=60):
        sun=np.array([.62,-.34,.66]); sun/=np.linalg.norm(sun)
        g=np.array([[-400,-400,0],[400,-400,0],[400,400,0],[-400,-400,0],[400,400,0],[-400,400,0]],float); g=np.concatenate([g,np.zeros((6,3)),np.tile([0,0,1.],(6,1))],1).astype('f4'); gb=s.c.buffer(g.tobytes())
        at=np.array(at,float); f=-sun; r=np.cross(f,[0,1,0]);r/=np.linalg.norm(r);u=np.cross(r,f); L=np.eye(4); L[0,:3]=r/R;L[1,:3]=u/R;L[2,:3]=f/200; L[:3,3]=-L[:3,:3]@at; L=L.astype('f4')
        s.sf.use(); s.sf.clear(depth=1.); s.c.enable(moderngl.DEPTH_TEST); s.d['L'].write(L.T.tobytes())
        for b,_ in s.it: s.c.vertex_array(s.d,[(b,'3f 6x4','p')]).render()
        M=look(eye,at,fov,s.w/s.h); s.f.use(); s.f.clear(.1,.1,.12); s.st.use(2); p=s.p; p['sh']=2; p['t1']=0; p['t2']=1; p['M'].write(M.T.tobytes()); p['L'].write(L.T.tobytes()); p['eye']=tuple(eye); p['sun']=tuple(sun); p['flat_']=1.
        s.c.vertex_array(p,[(gb,'3f 2f 1f 3f','p','uv','ao','n')]).render(); p['flat_']=0.
        for b,T in s.it: T[0].use(0);T[1].use(1); s.c.vertex_array(p,[(b,'3f 2f 1f 3f','p','uv','ao','n')]).render()
        return Image.frombytes('RGB',(s.w*2,s.h*2),s.f.read()).transpose(Image.FLIP_TOP_BOTTOM).resize((s.w,s.h),Image.LANCZOS)
