//바닥 재질. 원본 그림의 색 위에 재질별 굴곡과 알갱이를 얹는다
//번호: 0 없음, 1 모래, 2 풀, 3 돌, 4 눈, 5 얼음, 6 흙, 7 진흙, 8 소금, 9 이끼, 10 달아오른 돌, 11 금속판
uniform sampler2D u_mat; uniform vec2 u_tile; uniform float u_fine;
float g_fw;
float keep(float f){ return 1.0 - smoothstep(0.22, 0.55, f * g_fw); } //화면 한 점보다 잔 무늬는 뺀다(멀리서 어른거리지 않게)
int matAt(vec2 p){ vec2 q = p + (vec2(noise(p * 0.9, 0.0), noise(p * 0.9 + 9.0, 0.0)) - 0.5) * 2.2; return int(texture2D(u_mat, (floor((q + 4.0) / 8.0) + 0.5) * u_tile).r * 255.0 + 0.5); }
//가장 가까운 두 점까지의 거리와 칸의 난수
vec3 cells(vec2 p){
    vec2 c = floor(p), f = p - c; float a = 9.0, b = 9.0, id = 0.0;
    //점은 칸의 0.15~0.85에만 있다. 그 네모가 이미 찾은 두 번째 거리보다 멀면 결과가 바뀌지 않으므로 난수를 구하지 않는다
    for(int i = 0; i < 9; i++){ int j = (i + 4) % 9; vec2 o = vec2(float(j % 3 - 1), float(j / 3 - 1)), k = c + o, z = max(abs(o + 0.5 - f) - 0.35, 0.0); if(dot(z, z) >= b) continue; float h = hash(k + 1.3); vec2 v = o + 0.15 + 0.7 * vec2(h, hash(k * 1.7 + 8.1)) - f; float d = dot(v, v); if(d < a){ b = a; a = d; id = h; }else b = min(b, d); }
    return vec3(sqrt(a), sqrt(b), id);
}
//cells와 같고, 가장 가까운 두 점으로 가는 벡터(v)와 두 번째 칸의 난수(id2)도 돌려준다
vec3 cellsd(vec2 p, out vec4 v, out float id2){
    vec2 c = floor(p), f = p - c; float a = 9.0, b = 9.0, id = 0.0; v = vec4(1.0); id2 = 0.0;
    for(int i = 0; i < 9; i++){ int j = (i + 4) % 9; vec2 o = vec2(float(j % 3 - 1), float(j / 3 - 1)), k = c + o, z = max(abs(o + 0.5 - f) - 0.35, 0.0); if(dot(z, z) >= b) continue; float h = hash(k + 1.3); vec2 w = o + 0.15 + 0.7 * vec2(h, hash(k * 1.7 + 8.1)) - f; float d = dot(w, w); if(d < a){ b = a; a = d; v = vec4(w, v.xy); id2 = id; id = h; }else if(d < b){ b = d; v.zw = w; id2 = h; } }
    return vec3(max(sqrt(a), 0.001), max(sqrt(b), 0.001), id);
}
//무늬 한 겹(높이, 기울기 x, 기울기 y). s: 촘촘함, e: 기울기를 재는 간격
vec3 octave(vec2 p, vec2 s, float e){ vec3 n = noised(p * s); n.yz *= s * dull(e * s); return n; }
vec3 gritd(vec2 p, vec2 s, float f, float e){ float k = keep(f); return k > 0.0 ? octave(p, s, e) * k : vec3(0.0); }
//칸 사이의 틈 exp(-(먼 점 - 가까운 점) * w). g: 기울기(칸 좌표)
float crease(vec3 c, vec4 v, float w, float e, out vec2 g){ float h = exp(-(c.y - c.x) * w); g = w * (v.zw / c.y - v.xy / c.x); float t = length(g) * e; g *= h * (t > 0.02 ? (1.0 - exp(-t)) / t : 1.0) * min((c.y * c.y - c.x * c.x) / (max(length(v.zw - v.xy), 0.01) * e), 1.0); return h; } //마지막 비율: 골의 한가운데에서 기울기가 뒤집힐 때 간격 e만큼 부드럽게
//재질의 굴곡. 반환: 높이와 기울기. e: 기울기를 재는 간격(가까이서는 촘촘하게, 멀리서는 화면 한 점만큼)
vec3 relief(vec2 p, int m, float e){
    if(m == 1){ //모래: 바람이 만든 잔물결과 알갱이
        vec3 n = noised(p * 0.16); float w = dot(p, vec2(0.82, 0.57)) * 2.5 + n.x * 7.0, q = 0.5 + 0.5 * sin(w), am = smoothstep(0.30, 0.72, noise(p * 0.065 + 4.0, 0.0)) * keep(0.4) * 0.13; vec2 dw = vec2(0.82, 0.57) * 2.5 + n.yz * 1.12;
        return vec3(pow(q, 1.7), 0.85 * pow(q, 0.7) * cos(w) * dw * exp(-e * e * dot(dw, dw) / 24.0)) * am + octave(p, vec2(1.3), e) * 0.07 + gritd(p, vec2(5.5), 5.5, e) * 0.035 + gritd(p, vec2(11.0), 11.0, e) * 0.026;
    }
    if(m == 2) return octave(p, vec2(0.55), e) * 0.30 + octave(p, vec2(1.7), e) * 0.16 + gritd(p, vec2(6.0, 3.2), 5.0, e) * 0.09;
    if(m == 4) return octave(p, vec2(0.28), e) * 0.55 + octave(p, vec2(0.8), e) * 0.17 + gritd(p, vec2(8.0), 8.0, e) * 0.018;
    if(m == 5) return octave(p, vec2(0.35), e) * 0.10 + octave(p, vec2(2.1), e) * 0.015;
    vec4 v; float id2; vec2 g;
    if(m == 6 || m == 7){
        vec3 o = octave(p, vec2(0.7), e) * 0.22 + octave(p, vec2(1.9), e) * 0.15 + gritd(p, vec2(5.0), 5.0, e) * 0.06;
        if(m == 6){ vec3 c = cellsd(p * 0.62, v, id2); float r = sqrt(max(0.0, 0.06 - c.x * c.x)); if(c.z > 0.72 && r > 0.0) o += vec3(r, v.xy * 0.62 / max(r, sqrt(e * 0.076))) * 1.1; } //박힌 자갈
        return o;
    }
    if(m == 8){ vec3 n = noised(p * 0.5), c = cellsd(p * 0.21 + n.x * 0.12, v, id2); float h = crease(c, v, 13.0, e * 0.21, g); return vec3(h, g * 0.21 + n.yz * 0.06 * (g.x + g.y)) * 0.30 + octave(p, vec2(2.4), e) * 0.05 + gritd(p, vec2(9.0), 9.0, e) * 0.025; }
    if(m == 9) return octave(p, vec2(0.9), e) * 0.30 + octave(p, vec2(2.3), e) * 0.20 + gritd(p, vec2(6.0), 6.0, e) * 0.06;
    if(m == 11) return gritd(p, vec2(14.0, 0.7), 14.0, e) * 0.006;
    //돌: 갈라진 틈, 거친 면. X, Y: 뒤틀린 좌표가 자리에 따라 변하는 정도
    vec3 a = noised(p * 0.45), b = noised(p * 0.45 + 7.0); vec2 q = p + (vec2(a.x, b.x) - 0.5) * 2.4, X = vec2(1.0, 0.0) + a.yz * 1.08, Y = vec2(0.0, 1.0) + b.yz * 1.08;
    vec3 c = cellsd(q * 0.135, v, id2), o = octave(p, vec2(0.9), e) * 0.13 + octave(p, vec2(2.6), e) * 0.08 + gritd(p, vec2(6.5), 6.5, e) * 0.045; vec2 l = v.zw - v.xy; float gap = max(length(l), 0.01);
    o.x += c.z * 0.05; if(c.y * c.y - c.x * c.x < gap * e * 0.135) o.yz += (l.x * X + l.y * Y) / gap * (id2 - c.z) * 0.05 / e; //칸마다 높이가 조금씩 다르다
    float big = keep(0.75), on = keep(1.4); if(big > 0.0) big *= smoothstep(0.46, 0.62, noise(p * 0.043 + 11.0, 0.0)); if(on > 0.0) on *= smoothstep(0.42, 0.60, noise(p * 0.08 + 2.0, 0.0));
    if(big > 0.0){ float h = crease(c, v, 34.0, e * 0.135, g); o -= vec3(h, (g.x * X + g.y * Y) * 0.135) * 0.24 * big; }
    if(on > 0.0){ vec3 d = cellsd(q * 0.47 + 3.0, v, id2); float h = crease(d, v, 16.0, e * 0.47, g); o -= vec3(h, (g.x * X + g.y * Y) * 0.47) * 0.10 * on; }
    return o;
}
vec3 at(sampler2D t, vec2 uv, float l){ return textureLod(t, uv, l).rgb; } //비스듬한 땅을 자세히 읽는 필터는 본래 색에만 쓰고, 곁다리로 읽는 것은 보통 방법으로 읽는다
vec3 floorAt(sampler2D t, vec2 uv){ float d = 0.17 * u_area.z; return at(t, uv, 0.0) * 0.32 + (at(t, uv + vec2(d, 0.0), 0.0) + at(t, uv - vec2(d, 0.0), 0.0) + at(t, uv + vec2(0.0, d), 0.0) + at(t, uv - vec2(0.0, d), 0.0)) * 0.17; }
float lum(vec3 c){ return dot(c, vec3(0.3, 0.59, 0.11)); }
//t: 위에서 본 바닥 그림. slope: 지면의 기울기. 반환: 빛까지 계산한 색(감마 공간)
vec3 terrain(sampler2D t, vec3 pos, vec2 slope, vec3 sun, float s, float wet){
    vec2 p = pos.xy, uv = (p - u_area.xy) * u_area.z; vec3 shade = mix(vec3(0.52, 0.53, 0.64), vec3(1.0), s);
    if(u_fine < 0.1) return texture2D(t, uv).rgb * shade;
    float dx = length(dFdx(p)), dy = length(dFdy(p)); g_fw = max(dx, dy) * u_fine; vec3 c = texture2D(t, uv).rgb; if(g_fw < 0.45) c = mix(floorAt(t, uv), c, smoothstep(0.10, 0.45, g_fw)); int m = matAt(p); if(m == 0) return c * shade;
    float far = smoothstep(0.35, 1.6, g_fw), e = max(0.055, g_fw * 0.8), h = 0.0; vec2 g = vec2(0.0);
    if(far < 0.995){ vec3 rl = relief(p, m, e); h = rl.x; g = rl.yz * (1.0 - far);
    //그려진 얼룩도 도드라지게
    float k = 0.30, r = k * u_area.z; float tx = float(textureSize(t, 0).x) * u_area.z, l = max(0.5 * log2(dx * dy * tx * tx), 0.0); vec2 gl = vec2(lum(at(t, uv + vec2(r, 0.0), l)) - lum(at(t, uv - vec2(r, 0.0), l)), lum(at(t, uv + vec2(0.0, r), l)) - lum(at(t, uv - vec2(0.0, r), l))) / (2.0 * k);
    g += gl * (m == 11 ? 1.5 : m == 1 ? 0.8 : m == 2 ? 0.5 : m == 3 || m == 10 ? 2.0 : 1.0) * (1.0 - far); } //멀어서 보이지 않는 굴곡은 계산하지 않는다
    vec3 n = normalize(vec3(-g - slope, 1.0)), v = normalize(u_eye - pos); float nl = max(dot(n, sun), 0.0) / sun.z, amb = 0.5 + 0.5 * n.z;
    float a = noise(p * 0.11, 0.0) - 0.5, b = noise(p * 0.45 + 5.0, 0.0) - 0.5; float L = lum(c);
    //재질별 색의 얼룩과 알갱이
    if(m == 1){ float gr = (noise(p * 9.0, 0.0) - 0.5) * keep(9.0) + (hash(floor(p * 13.0)) - 0.5) * 0.7 * keep(13.0); c *= 1.0 + a * 0.12 + gr * 0.22; }
    else if(m == 2){ float bl = noise(vec2(p.x * 7.0 + p.y * 2.0, p.y * 2.6), 0.0) - 0.5; c *= 0.86 + a * 0.26 + b * 0.22 + bl * 0.42 * keep(6.0); c.r *= 1.0 + a * 0.25; }
    else if(m == 4) c *= vec3(0.96, 0.975, 1.0) * (1.0 + a * 0.06);
    else if(m == 5){ vec3 w = cells(p * 0.12 + noise(p * 0.3, 0.0) * 0.4); float cr = exp(-(w.y - w.x) * 55.0) * keep(1.5); c = mix(c * (0.90 + a * 0.16), vec3(0.95, 0.97, 1.0), cr * 0.55); }
    else if(m == 6) c *= 0.98 + a * 0.24 + b * 0.18 + (keep(7.0) > 0.0 ? (noise(p * 7.0, 0.0) - 0.5) * 0.24 * keep(7.0) : 0.0);
    else if(m == 7) c *= 0.88 + a * 0.24;
    else if(m == 8) c *= 0.97 + b * 0.10 + (hash(floor(p * 10.0)) - 0.5) * 0.10 * keep(10.0);
    else if(m == 9) c *= 0.90 + a * 0.22 + (noise(p * 3.2, 0.0) - 0.4) * 0.45 * keep(3.2);
    else if(m == 11) c *= 1.0 + (noise(p * vec2(16.0, 0.8), 0.0) - 0.5) * 0.10 * keep(16.0) + a * 0.10;
    else{ c *= 0.98 + a * 0.20 + b * 0.16 + (keep(6.0) > 0.0 ? (noise(p * 6.0, 0.0) - 0.5) * 0.20 * keep(6.0) : 0.0); }
    float deep = clamp(1.0 + min(h + 0.05, 0.0) * 1.7 * (m == 3 || m == 10 ? 1.0 : 0.0) * (1.0 - far), 0.35, 1.0); //틈 속은 어둡다
    vec3 o = c * deep * mix(vec3(0.52, 0.53, 0.64) * mix(0.82, 1.0, amb), vec3(clamp(0.34 + 0.66 * nl, 0.30, 1.42)), s);
    //윤기: 얼음, 젖은 진흙, 금속, 눈의 반짝임
    float gloss = m == 5 ? 1.0 : m == 7 ? 0.55 : m == 11 ? 0.75 : wet * 0.6; float nv = max(dot(n, v), 0.03), nh = max(dot(n, normalize(sun + v)), 0.0);
    if(gloss > 0.01){ vec3 rr = reflect(-v, n); rr.z = abs(rr.z); float F = m == 11 ? 0.22 : 0.05 + 0.75 * pow(1.0 - nv, 5.0); o += (sky(rr, m == 11 ? 0.45 : 0.18) * F * (m == 11 ? c * 1.6 : vec3(1.0)) * 0.55 + vec3(1.0, 0.96, 0.88) * pow(nh, m == 11 ? 40.0 : 150.0) * s * 0.55) * gloss; }
    if(m == 4 || m == 8){ vec2 q = p * 3.4; float sp = hash(floor(q)), tw = step(0.985, fract(sp * 7.0 + dot(v.xy, vec2(3.1, 2.3)) * 1.5)) * step(0.55, sp) * smoothstep(0.42, 0.05, length(fract(q) - 0.5)); o += tw * s * keep(3.4) * 0.55; }
    if(m == 10){ float hot = smoothstep(0.10, 0.32, c.r - c.b) * smoothstep(0.35, 0.60, c.r); vec2 q = p * 0.3; float f = noise(q + vec2(u_time * 0.10, -u_time * 0.07), 0.0) * 0.6 + noise(q * 2.3 - u_time * 0.08, 0.0) * 0.4; o = mix(o, texture2D(t, uv).rgb * (0.80 + 0.55 * f), hot); }
    return o;
}
