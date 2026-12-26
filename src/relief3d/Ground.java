package relief3d;

import arc.*;
import arc.graphics.*;
import arc.graphics.gl.*;
import arc.math.*;
import arc.struct.*;
import arc.util.*;
import mindustry.content.*;
import mindustry.graphics.*;
import mindustry.world.*;
import mindustry.world.blocks.environment.*;

import java.nio.*;

import static mindustry.Vars.*;

/** 바닥 재질 번호표와 풀잎. */
public class Ground{
    static final int sand = 1, grass = 2, stone = 3, snow = 4, ice = 5, dirt = 6, mud = 7, salt = 8, moss = 9, hot = 10, metal = 11;
    static final int stride = 7, chunk = 16;
    Texture mat; private boolean dirty = true; private int w, h, cw, ch; private byte[] kinds = {}; private IntSeq[] lawns = {}; private boolean[] stir = {}; //stir: 게임이 움직이는 무늬를 입히는 바닥이 있는 네모
    Shader shader; private final int[] patch = new int[2], count = new int[2]; private final int stream, vao; private FloatBuffer buf = Buffers.newFloatBuffer(1 << 12);
    private final FloatSeq near = new FloatSeq(), far = new FloatSeq();

    public Ground(String vert, String frag){
        Twins.now.add(vert, frag, s -> shader = s); Rand r = new Rand(7);
        for(int l = 0; l < 2; l++){ //0 가까운 곳(촘촘), 1 먼 곳(성기고 넓게)
            int n = l == 0 ? 110 : 40; float wide = l == 0 ? 0.10f : 0.19f; FloatBuffer b = Buffers.newFloatBuffer(n * 9 * stride);
            for(int i = 0; i < n; i++){
                float x = r.range(4.3f), y = r.range(4.3f), a = r.random(360f) * Mathf.degRad, len = r.random(0.9f, 2.1f), ph = r.random(6.28f); float[][] v = {{-1, 0}, {1, 0}, {.72f, .5f}, {-1, 0}, {.72f, .5f}, {-.72f, .5f}, {-.72f, .5f}, {.72f, .5f}, {0, 1}};
                for(float[] q : v) b.put(x).put(y).put(q[0] * wide).put(q[1]).put(a).put(len).put(ph);
            }
            Gpu.flip(b); count[l] = n * 9; patch[l] = Gl.genBuffer(); Gl.bindBuffer(Gl.arrayBuffer, patch[l]); Gl.bufferData(Gl.arrayBuffer, count[l] * stride * 4, b, Gl.staticDraw);
        }
        stream = Gl.genBuffer(); Gl.bindBuffer(Gl.arrayBuffer, 0); IntBuffer i = Buffers.newIntBuffer(1); Core.gl30.glGenVertexArrays(1, i); vao = i.get(0);
    }

    public static int kindOf(Floor f){
        if(f == null || f.isLiquid && !(f == Blocks.mud) || f == Blocks.empty || f == Blocks.space || f.cacheLayer == CacheLayer.space) return 0; String n = f.name; int d = n.lastIndexOf('/'); if(d >= 0) n = n.substring(d + 1);
        if(n.contains("metal") || n.contains("panel") || n.contains("core-zone") || n.contains("plating") || n.startsWith("colored-")) return metal;
        if(n.contains("hotrock") || n.contains("magma")) return hot; if(n.contains("snow")) return snow; if(n.contains("ice")) return ice; if(n.contains("salt")) return salt; if(n.contains("moss") || n.endsWith("mat")) return moss;
        if(n.contains("grass")) return grass; if(n.contains("mud")) return mud; if(n.contains("dirt")) return dirt; if(n.contains("sand") || n.contains("regolith") || f.itemDrop == Items.sand && f.playerUnmineable) return sand;
        return stone;
    }

    public void reset(){ dirty = true; }

    private void scan(){
        dirty = false; w = world.width(); h = world.height(); kinds = new byte[w * h]; cw = w / chunk + 1; ch = h / chunk + 1; lawns = new IntSeq[cw * ch]; stir = new boolean[cw * ch]; Pixmap p = new Pixmap(w, h);
        for(int i = 0; i < w * h; i++){ Floor f = world.tiles.geti(i).floor(); int k = kindOf(f); if(f.cacheLayer != CacheLayer.normal && f.cacheLayer != CacheLayer.walls && (!Pools.liquid(f) || f.cacheLayer == CacheLayer.mud)) stir[i / w / chunk * cw + i % w / chunk] = true; kinds[i] = (byte)k; p.setRaw(i % w, i / w, k << 24 | 255); if(k == grass){ int c = i / w / chunk * cw + i % w / chunk; if(lawns[c] == null) lawns[c] = new IntSeq(); lawns[c].add(i); } }
        if(mat != null) mat.dispose(); mat = new Texture(p); mat.setFilter(Texture.TextureFilter.nearest); p.dispose();
    }

    /** 이 네모 안에 게임이 움직이는 무늬를 입히는 바닥(진흙, 우주 등)이 있는지. 유체는 따로 그리므로 치지 않는다. */
    public boolean stirs(float x, float y, float size){
        for(int cy = Math.max((int)(y / 8f / chunk), 0); cy <= Math.min((int)((y + size) / 8f / chunk), ch - 1); cy++) for(int cx = Math.max((int)(x / 8f / chunk), 0); cx <= Math.min((int)((x + size) / 8f / chunk), cw - 1); cx++) if(stir[cy * cw + cx]) return true; return false;
    }

    public void prepare(){ if(dirty || w != world.width() || h != world.height()) scan(); }

    /** 재질표를 묶는다. */
    /** 화면 한 점의 크기를 얼마로 볼지. 표본을 여러 번 재지 않는 방식에서는 조금 작게 보아 잔무늬를 남긴다. */
    float sharp = 1f;
    void bind(Shader s, int unit, boolean fine){ mat.bind(unit); Gl.activeTexture(Gl.texture0); s.setUniformi("u_mat", unit); s.setUniformf("u_tile", 1f / w, 1f / h); s.setUniformf("u_fine", fine ? sharp : 0f); }

    public void gather(Cam3D cam, int tx0, int ty0, int tx1, int ty1, float reach){
        near.clear(); far.clear(); if(cam.eye.z > reach) return;
        for(int cy = Math.max(ty0 / chunk, 0); cy <= Math.min(ty1 / chunk, ch - 1); cy++) for(int cx = Math.max(tx0 / chunk, 0); cx <= Math.min(tx1 / chunk, cw - 1); cx++){
            IntSeq l = lawns[cy * cw + cx]; if(l == null || !cam.cam.frustum.containsSphere((cx + 0.5f) * chunk * 8f, (cy + 0.5f) * chunk * 8f, 0f, 96f)) continue;
            for(int q = 0; q < l.size; q++){
                int i = l.items[q], x = i % w, y = i / w; float px = x * 8f, py = y * 8f, d = Mathf.sqrt(Mathf.sqr(px - cam.eye.x) + Mathf.sqr(py - cam.eye.y) + Mathf.sqr(cam.eye.z)); if(d > reach || !cam.cam.frustum.containsSphere(px, py, 0f, 7f)) continue;
                Tile t = world.tiles.geti(i); if(t.build != null || t.block() instanceof StaticWall || t.block() instanceof Cliff || t.overlay() instanceof OreBlock) continue;
                (d < reach * 0.45f ? near : far).add(px, py, Mathf.randomSeed(i * 7L + 3, 0f, 1f), d);
            }
        }
    }

    public boolean lawn(){ return !near.isEmpty() || !far.isEmpty(); }

    /** 셰이더는 이미 묶여 있어야 한다. */
    public int draw(){
        int tris = 0, a = shader.getAttributeLocation("a_root"), b = shader.getAttributeLocation("a_blade"), t = shader.getAttributeLocation("i_t"); Core.gl30.glBindVertexArray(vao); for(int i = 0; i < 16; i++) Gl.disableVertexAttribArray(i);
        for(int i = 0; i < 2; i++){
            FloatSeq l = i == 0 ? near : far; if(l.isEmpty()) continue; if(buf.capacity() < l.size) buf = Buffers.newFloatBuffer(Mathf.nextPowerOfTwo(l.size)); Gpu.clear(buf); buf.put(l.items, 0, l.size); Gpu.flip(buf); int st = stride * 4;
            Gl.bindBuffer(Gl.arrayBuffer, patch[i]); Gl.enableVertexAttribArray(a); Gl.enableVertexAttribArray(b); Core.gl30.glVertexAttribDivisor(a, 0); Core.gl30.glVertexAttribDivisor(b, 0); Gl.vertexAttribPointer(a, 4, Gl.floatV, false, st, 0); Gl.vertexAttribPointer(b, 3, Gl.floatV, false, st, 16);
            Gl.bindBuffer(Gl.arrayBuffer, stream); Gl.bufferData(Gl.arrayBuffer, l.size * 4, buf, Gl.streamDraw); Gl.enableVertexAttribArray(t); Core.gl30.glVertexAttribDivisor(t, 1); Gl.vertexAttribPointer(t, 4, Gl.floatV, false, 16, 0);
            Core.gl30.glDrawArraysInstanced(Gl.triangles, 0, count[i], l.size / 4); tris += count[i] / 3 * (l.size / 4);
        }
        Gl.bindBuffer(Gl.arrayBuffer, 0); Core.gl30.glBindVertexArray(0); return tris;
    }
}
