package relief3d;

import arc.*;
import arc.input.*;
import arc.math.*;
import arc.math.geom.*;
import arc.scene.ui.layout.*;
import arc.util.*;
import mindustry.gen.*;
import mindustry.input.*;

import static mindustry.Vars.*;

/** 휴대폰의 입력 처리기. 끌면 손가락 밑의 땅이 따라오고, 두 손가락으로 돌리고 기울인다. 나머지는 바닐라와 같다. */
public class Touch3D extends MobileInput{
    /** 시점을 돌리는 방식(설정 r3d-turn): 0 두 손가락, 1 화면의 원판 */
    static boolean fingers(){ return Core.settings.getInt("r3d-turn", 0) == 0; }
    private static final int none = 0, turn = 1, tilt = 2;
    final Cam3D cam; private final Vec2 moved = new Vec2(), at = new Vec2(), home = new Vec2();
    private int sense; private float angle, height, base, gap = 1f; //sense: 두 손가락이 하고 있는 일, angle height gap: 지난번의 각도와 높이와 간격, base: 확대를 시작한 간격의 비율

    public Touch3D(Cam3D cam){ this.cam = cam; }

    /** 손짓을 받는 자리. 휴대폰용 게임은 빌드하면서 두 손가락 처리(pinch, pinchStop)를 고쳐 쓸 수 없게 묶으므로 물려받는 대신 여기서 받고, 나머지는 그대로 넘긴다. */
    private static class Hand implements GestureDetector.GestureListener{
        final Touch3D to; Hand(Touch3D to){ this.to = to; }
        @Override public boolean touchDown(float x, float y, int pointer, KeyCode button){ return to.touchDown(x, y, pointer, button); }
        @Override public boolean tap(float x, float y, int count, KeyCode button){ return to.tap(x, y, count, button); }
        @Override public boolean longPress(float x, float y){ return to.longPress(x, y); }
        @Override public boolean fling(float vx, float vy, KeyCode button){ return to.fling(vx, vy, button); }
        @Override public boolean pan(float x, float y, float dx, float dy){ return to.pan(x, y, dx, dy); }
        @Override public boolean panStop(float x, float y, int pointer, KeyCode button){ return to.panStop(x, y, pointer, button); }
        @Override public boolean zoom(float from, float now){ return to.zoom(from, now); }
        @Override public boolean pinch(Vec2 a0, Vec2 b0, Vec2 a, Vec2 b){ return to.twist(a0, b0, a, b); }
        @Override public void pinchStop(){ to.sense = none; }
    }
    /** 게임이 만든 손짓 감지기의 자리에 우리 것을 넣는다. 차례(감지기 다음에 이 처리기)는 그대로 둔다. */
    @Override public void add(){
        var list = Core.input.getInputProcessors(); list.removeAll(p -> p instanceof GestureDetector g && g.getListener() instanceof Hand); super.add();
        int i = list.indexOf(detector, true); if(i >= 0) list.set(i, detector = new GestureDetector(20, 0.5f, 0.3f, 0.15f, new Hand(this)));
    }

    /** 게임은 화면 좌표를 한 축씩 따로 묻는다. 3D에서는 두 축을 함께 알아야 하므로 지금 다루는 손가락의 자리를 알려 둔다. */
    private void touch(float x, float y){ cam.tapX = x; cam.tapY = y; }
    @Override public boolean touchDown(int x, int y, int pointer, KeyCode button){ touch(x, y); return super.touchDown(x, y, pointer, button); }
    @Override public boolean touchUp(int x, int y, int pointer, KeyCode button){ touch(x, y); return super.touchUp(x, y, pointer, button); }
    @Override public boolean longPress(float x, float y){ touch(x, y); return super.longPress(x, y); }
    @Override public boolean tap(float x, float y, int count, KeyCode button){ touch(x, y); return super.tap(x, y, count, button); }
    @Override public void update(){ cam.tapX = cam.tapY = Float.NaN; super.update(); }

    @Override public boolean pan(float x, float y, float dx, float dy){
        touch(x, y); if(!cam.on) return super.pan(x, y, dx, dy);
        if(cam.fly){ if(!Core.scene.hasDialog()) cam.swing(dx, dy); return false; }
        float k = Core.camera.width / Core.graphics.getWidth(); cam.drag(x, y, dx, dy, moved); return super.pan(x, y, moved.x / k, moved.y / k);
    }

    /** 두 손가락. 나란히 위아래로 끌면 기울이고, 비틀면 돌리고, 벌리면 확대한다. 처음 움직인 모양으로 무엇인지 정한다. */
    private boolean twist(Vec2 a0, Vec2 b0, Vec2 a, Vec2 b){
        if(cam.on && cam.fly){ float d = Math.max(a.dst(b), 1f); if(a.dst(a0) + b.dst(b0) > 0.01f) cam.near(d / gap); gap = d; return true; }
        if(!cam.on || !fingers()) return false; float slop = Scl.scl(12f), d0 = Math.max(a0.dst(b0), 1f), now = Angles.angle(a.x, a.y, b.x, b.y), mid = (a.y + b.y) / 2f, grown = a.dst(b) / d0, bent = Angles.angleDist(Angles.angle(a0.x, a0.y, b0.x, b0.y), now);
        if(a.dst(a0) + b.dst(b0) < 0.01f) sense = none;
        if(sense == none){
            float ay = a.y - a0.y, by = b.y - b0.y; angle = now; height = mid; base = grown;
            if(ay * by > 0f && Math.min(Math.abs(ay), Math.abs(by)) > slop && Math.abs(ay + by) > Math.abs(a.x - a0.x + b.x - b0.x) * 1.4f && Math.abs(grown - 1f) < 0.16f && bent < 12f) sense = tilt; else if(Math.abs(grown - 1f) * d0 > slop * 1.6f || bent * Mathf.degRad * d0 > slop * 1.6f) sense = turn; return true;
        }
        if(sense == tilt) cam.pitch = Mathf.clamp(cam.pitch + (height - mid) / Core.graphics.getHeight() * 110f, 6f, 89f); else{ float q = Mathf.mod(now - angle + 180f, 360f) - 180f; cam.yaw += q; }
        angle = now; height = mid; return true;
    }
    @Override public boolean zoom(float from, float to){ if(!cam.on || !fingers()) return !cam.fly && super.zoom(from, to); return sense == turn && !cam.fly && super.zoom(from * base, to); }

    /** 화면 가장자리에서 저절로 밀릴 때도 화면의 방향으로 민다. */
    @Override protected void autoPan(){
        if(!cam.on){ super.autoPan(); return; } at.set(Core.camera.position); super.autoPan(); moved.set(Core.camera.position).sub(at); cam.along(moved); Core.camera.position.set(at).add(moved);
    }

    /** 게임에서는 유닛이 카메라를 따라온다. 자유 비행 중에는 제자리에 둔다. */
    @Override protected void updateMovement(Unit unit){
        if(!cam.on || !cam.fly){ super.updateMovement(unit); return; } home.set(Core.camera.position); Core.camera.position.set(player); super.updateMovement(unit); Core.camera.position.set(home);
    }
}
