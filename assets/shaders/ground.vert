attribute vec4 a_position; uniform mat4 u_proj; uniform mat4 u_sun; uniform vec4 u_rect; uniform float u_low; //u_low: 다른 판과 겹치는 가장자리에서 밑에 깔리게 낮추는 만큼
varying vec4 v_sun; varying vec3 v_world;
void main(){ vec4 w = vec4(u_rect.xy + a_position.xy * u_rect.zw, -u_low, 1.0); v_world = w.xyz; v_sun = u_sun * w; gl_Position = u_proj * w; }
