
import moderngl,numpy as np
from PIL import Image
VS="#version 330\nin vec3 p;in vec3 n;in vec2 uv;in float ao;uniform mat4 M;out vec3 N;out vec2 U;out float A;out float Z;void main(){gl_Position=M*vec4(p,1);N=n;U=uv;A=ao;Z=p.z;}"
FS="#version 330\nin vec3 N;in vec2 U;in float A;in float Z;uniform sampler2D t;out vec4 c;void main(){vec3 a=pow(texture(t,U).rgb,vec3(2.2));vec3 l=normalize(vec3(.62,-.34,.66));float d=max(dot(normalize(N),l),0.);vec3 e=mix(vec3(.42,.40,.42),vec3(.52,.55,.62),N.z*.5+.5)*A;c=vec4(pow(a*(e+vec3(.82,.78,.70)*d),vec3(1/2.2)),1);}"
def look(eye,at,fov,asp,n=1,f=2000):
    eye,at=np.array(eye,float),np.array(at,float);d=at-eye;d/=np.linalg.norm(d);r=np.cross(d,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,d)
    V=np.eye(4);V[0,:3],V[1,:3],V[2,:3]=r,u,-d;V[:3,3]=-V[:3,:3]@eye;k=1/np.tan(np.radians(fov)/2);P=np.zeros((4,4));P[0,0]=k/asp;P[1,1]=k;P[2,2]=(f+n)/(n-f);P[2,3]=2*f*n/(n-f);P[3,2]=-1;return (P@V).astype('f4')
class R:
    def __init__(s,w,h):
        s.c=moderngl.create_standalone_context(**({'backend':'egl'} if __import__('sys').platform=='linux' else {}));s.w,s.h=w,h;s.p=s.c.program(vertex_shader=VS,fragment_shader=FS);s.f=s.c.framebuffer([s.c.renderbuffer((w*2,h*2))],s.c.depth_renderbuffer((w*2,h*2)));s.f.use();s.c.enable(moderngl.DEPTH_TEST);s.f.clear(.27,.27,.30)
    def draw(s,tri,rgba,x,y,z,M,ang=0):
        H,W=rgba.shape[:2];a=tri.copy().reshape(-1,6);P=np.stack([(a[:,0]-W/2)/4,-(a[:,1]-H/2)/4,a[:,2]],1);q=P.reshape(-1,3,3);n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9);n=np.repeat(n,3,0);
        C,S=np.cos(np.radians(ang)),np.sin(np.radians(ang));Rz=np.array([[C,-S,0],[S,C,0],[0,0,1]]);P=P@Rz.T+[x,y,z];n=n@Rz.T
        d=np.concatenate([P,n,np.stack([a[:,4]/W,a[:,5]/H],1),a[:,3:4]],1).astype('f4');b=s.c.buffer(d.tobytes());T=s.c.texture((W,H),4,np.ascontiguousarray(bleed(rgba)).tobytes());T.filter=(moderngl.NEAREST,moderngl.NEAREST);T.repeat_x=T.repeat_y=False;T.use(0);s.p['M'].write(M.T.tobytes());s.c.vertex_array(s.p,[(b,'3f 3f 2f 1f','p','n','uv','ao')]).render()
    def save(s,fn):
        im=Image.frombytes('RGB',(s.w*2,s.h*2),s.f.read()).transpose(Image.FLIP_TOP_BOTTOM).resize((s.w,s.h),Image.LANCZOS);im.save(fn)
def bleed(a):
    import cv2;a=a.copy();m=a[...,3]>127
    for _ in range(3):
        k=np.ones((3,3),np.float32);w=cv2.filter2D(m.astype(np.float32),-1,k,borderType=cv2.BORDER_CONSTANT);s=cv2.filter2D((a[...,:3]*m[...,None]).astype(np.float32),-1,k,borderType=cv2.BORDER_CONSTANT);g=(~m)&(w>0);a[g,:3]=(s[g]/w[g][:,None]).astype(np.uint8);m=m|g
    return a
