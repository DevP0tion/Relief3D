//이어진 절벽
uniform vec3 u_toSun; varying vec3 v_n; varying vec4 v_col; varying vec2 v_info;
ROCK
void main(){
    float keep = opened(); if(keep < 0.999 && u_sift > 0.5 && sifted(keep)) discard;
    if(buried()){ gl_FragColor = vec4(finish(vec3(0.0), 1.0), keep); return; }
    vec3 p = v_world, n0 = normalize(v_n), v = normalize(u_eye - p); float kind = floor(v_info.x + 0.5), side = smoothstep(0.75, 0.35, n0.z), fw = max(length(dFdx(p)), length(dFdy(p)));
    float e = max(0.10, fw * 0.7), h; vec4 cr = craggy(p, kind, side, fw, e); h = cr.x; vec3 g = cr.yzw - n0 * dot(cr.yzw, n0); //면을 따라가는 기울기만 쓴다
    vec3 n = normalize(n0 - g * 1.25 * (1.0 - smoothstep(0.5, 2.0, fw)));
    float tone = rockNoise(p * 0.21 + 2.0), spot = rockNoise(p * 0.6 + 7.0); float blot = kind > 1.5 && kind < 2.5 ? 0.25 : kind > 4.5 || kind > 2.5 && kind < 3.5 ? 0.45 : 1.0; vec3 c = v_col.rgb * 0.84 * (0.88 + 0.22 * tone + blot * (0.13 * smoothstep(0.50, 0.70, spot) - 0.13 * smoothstep(0.42, 0.24, spot)) + (h - 0.45) * 0.24 * blot);
    if(side > 0.0) c *= mix(1.0, 0.80 + 0.34 * rockNoise(vec3(p.xy * 0.12, p.z * 1.7)), side); //지층
    float ao = clamp(0.42 + 0.60 * smoothstep(-0.2, 8.0, p.z) , 0.0, 1.0) * clamp(0.62 + h * 0.62, 0.4, 1.0); ao = mix(1.0, ao, max(side, 0.35));
    float rough = 0.86; if(kind > 1.5 && kind < 2.5){ c = mix(c, vec3(0.93, 0.96, 1.0), smoothstep(0.45, 0.8, n.z) * 0.6); rough = 0.7; } if(kind > 2.5 && kind < 3.5) rough = 0.16; if(kind > 4.5) rough = 0.5;
    float nl = dot(n, u_toSun), s = nl > -0.02 ? lit(0.0012) * smoothstep(-0.02, 0.16, nl) : 0.0; vec3 o = surface(c, n, v, u_toSun, rough, 0.0, ao, s, p);
    gl_FragColor = vec4(finish(o, 1.0), keep);
}
