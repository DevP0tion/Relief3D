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
    @Override public boolean pinch(Vec2 a0, Vec2 b0, Vec2 a, Vec2 b){
        if(cam.on && cam.fly){ float d = Math.max(a.dst(b), 1f); if(a.dst(a0) + b.dst(b0) > 0.01f) cam.near(d / gap); gap = d; return true; }
        if(!cam.on || !fingers()) return super.pinch(a0, b0, a, b); float slop = Scl.scl(12f), d0 = Math.max(a0.dst(b0), 1f), now = Angles.angle(a.x, a.y, b.x, b.y), mid = (a.y + b.y) / 2f, grown = a.dst(b) / d0, bent = Angles.angleDist(Angles.angle(a0.x, a0.y, b0.x, b0.y), now);
        if(a.dst(a0) + b.dst(b0) < 0.01f) sense = none;
        if(sense == none){
            float ay = a.y - a0.y, by = b.y - b0.y; angle = now; height = mid; base = grown;
            if(ay * by > 0f && Math.min(Math.abs(ay), Math.abs(by)) > slop && Math.abs(ay + by) > Math.abs(a.x - a0.x + b.x - b0.x) * 1.4f && Math.abs(grown - 1f) < 0.16f && bent < 12f) sense = tilt; else if(Math.abs(grown - 1f) * d0 > slop * 1.6f || bent * Mathf.degRad * d0 > slop * 1.6f) sense = turn; return true;
        }
        if(sense == tilt) cam.pitch = Mathf.clamp(cam.pitch + (height - mid) / Core.graphics.getHeight() * 110f, 6f, 89f); else{ float q = Mathf.mod(now - angle + 180f, 360f) - 180f; cam.yaw += q; }
        angle = now; height = mid; return true;
    }
    @Override public void pinchStop(){ sense = none; super.pinchStop(); }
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
