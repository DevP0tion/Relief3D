package relief3d;

import arc.*;
import arc.math.*;
import arc.math.geom.*;
import arc.util.*;
import mindustry.gen.*;
import mindustry.input.*;

import static mindustry.Vars.*;

/** 화면이 돌아가 있어도 W가 화면 위쪽이 되도록 이동 방향만 바꾼 입력 처리기. 나머지는 바닐라와 같다. */
public class Input3D extends DesktopInput{
    final Cam3D cam;
    private final Vec2 move = new Vec2();
    private long pickHold, pickTap, dropHold, dropTap;

    public Input3D(Cam3D cam){ this.cam = cam; }

    @Override protected void updateMovement(Unit unit){
        if(!cam.on || (!cam.fly && Math.abs(Mathf.mod(cam.yaw + 180f, 360f) - 180f) < 0.5f)){ super.updateMovement(unit); return; }
        boolean boosted = unit instanceof Mechc && unit.isFlying();
        float speed = unit.speed();
        if(cam.fly){
            move.setZero(); unit.vel.approachDelta(Vec2.ZERO, unit.speed() * unit.type.accel / 2f);
        }else{
            move.set(Core.input.axis(Binding.moveX), Core.input.axis(Binding.moveY)).nor().rotate(-cam.yaw).scl(speed);
            if(Core.input.keyDown(Binding.mouseMove)) move.add(Core.input.mouseWorld().sub(player).scl(1f / 25f * speed)).limit(speed);
        }
        if(unit.type.omniMovement && player.shooting && unit.type.hasWeapons() && unit.type.faceTarget && !boosted) unit.lookAt(Angles.mouseAngle(unit.x, unit.y));
        else unit.lookAt(unit.prefRotation());
        unit.movePref(move);
        unit.aim(Core.input.mouseWorldX(), Core.input.mouseWorldY(), true);
        unit.controlWeapons(true, player.shooting && !boosted);
        player.boosting = !cam.fly && Core.input.keyDown(Binding.boost);
        player.mouseX = unit.aimX(); player.mouseY = unit.aimY();
        if(unit instanceof Payloadc){
            if(Core.input.keyTap(Binding.pickupCargo)){ tryPickupPayload(); pickTap = Time.millis(); }
            if(Core.input.keyDown(Binding.pickupCargo) && Time.timeSinceMillis(pickHold) > 20 && Time.timeSinceMillis(pickTap) > 200){ tryPickupPayload(); pickHold = Time.millis(); }
            if(Core.input.keyTap(Binding.dropCargo)){ tryDropPayload(); dropTap = Time.millis(); }
            if(Core.input.keyDown(Binding.dropCargo) && Time.timeSinceMillis(dropHold) > 20 && Time.timeSinceMillis(dropTap) > 200){ tryDropPayload(); dropHold = Time.millis(); }
        }
    }
}
