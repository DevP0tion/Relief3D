package relief3d;

import arc.*;
import arc.graphics.*;
import arc.graphics.g2d.*;
import arc.input.*;
import arc.math.*;
import arc.struct.*;
import arc.util.*;
import mindustry.game.EventType.*;
import mindustry.graphics.*;
import mindustry.input.*;
import mindustry.mod.*;

import static mindustry.Vars.*;

public class Relief3D extends Mod{
    public static KeyBind toggle, flyKey, look, reset, sprites;
    public static Relief3D self;
    public final Cam3D cam = new Cam3D();
    public Scene scene;
    private final Capture mute = new Capture();
    private Batch vanilla;
    private boolean failed;

    public Relief3D(){
        self = this;
        if(headless) return;
        toggle = KeyBind.add("r3d_toggle", KeyCode.f9, "relief3d");
        flyKey = KeyBind.add("r3d_fly", KeyCode.f7, "relief3d");
        look = KeyBind.add("r3d_look", KeyCode.altLeft, "relief3d");
        reset = KeyBind.add("r3d_reset", KeyCode.f10, "relief3d");
        sprites = KeyBind.add("r3d_sprites", KeyCode.backtick, "relief3d");
        Meter.key = KeyBind.add("r3d_meter", KeyCode.f3, "relief3d");
    }

    @Override public void init(){
        if(headless) return;
        Puffs.prepare(); Meter.init(); //그리기 처리보다 먼저 걸어야 시간의 경계가 맞는다
        mute.mute = true;
        Events.on(ClientLoadEvent.class, e -> {
            settings();
            if(!Gpu.enough()){ failed = true; Core.app.post(() -> ui.showInfoToast(Gpu.es ? "@r3d.nogles" : "@r3d.nogl", 6f)); return; }
            long begun = Time.millis();
            try{
                scene = new Scene(cam, mods.getMod(Relief3D.class).root); Log.info("Relief 3D: 준비에 @ms (@, @)", Time.timeSinceMillis(begun), Gpu.es ? "OpenGL ES" : "OpenGL", Gpu.pack() == Gpu.astc ? "ASTC" : Gpu.pack() == Gpu.bc7 ? "BC7" : "RGBA");
            }catch(Throwable t){ failed = true; Log.err("Relief 3D 초기화 실패", t); Core.app.post(() -> ui.showException("@r3d.broken", t)); return; }
            cam.position.set(Core.camera.position); cam.width = Core.camera.width; cam.height = Core.camera.height;
            Core.camera = cam; cam.heights = scene::pickHeight; cam.see = scene.see;
            if(mobile) new Palm(cam, scene.sprites).build();
        });
        Events.on(WorldLoadEvent.class, e -> { if(scene != null) scene.reset(); });
        Events.on(TileChangeEvent.class, e -> { if(scene != null) scene.dirty(e.tile); });
        Events.on(TileOverlayChangeEvent.class, e -> { if(scene != null){ scene.land.reset(); scene.land.spoil(e.tile); scene.paved(); } });
        Events.on(TileFloorChangeEvent.class, e -> { if(scene != null) { scene.pools.reset(); scene.land.reset(); scene.land.spoil(e.tile); scene.paved(); } });
        Events.run(Trigger.update, () -> cam.wide = false); Events.run(Trigger.beforeGameUpdate, () -> cam.wide = true); Events.run(Trigger.afterGameUpdate, () -> cam.wide = false); Events.run(Trigger.postDraw, () -> cam.wide = true); //postDraw 뒤에는 서버가 보낸 효과가 만들어진다
        Events.run(Trigger.update, () -> {
            if(failed || scene == null) return; hands();
            boolean game = state.isGame() && !Core.scene.hasField() && !ui.chatfrag.shown();
            if(game && Core.input.keyTap(toggle)) Core.settings.put("r3d-on", !Core.settings.getBool("r3d-on", true));
            cam.on = state.isGame() && Core.settings.getBool("r3d-on", true) && !renderer.isCutscene();
            scene.sprites.on = cam.on && game && (scene.sprites.hold || Core.input.keyDown(sprites)); //글을 쓰는 중이거나 3D가 꺼져 있으면 아무 일도 하지 않는다
            if(cam.on && game){
                if(Core.input.keyTap(flyKey)){ cam.toggleFly(); ui.showInfoToast(cam.fly ? "@r3d.fly" : "@r3d.follow", 4f); }
                if(Core.input.keyTap(reset)) cam.home();
                cam.control();
            }
        });
        //바닐라 2D 그리기는 모으지도 그리지도 않고 넘긴다
        Events.run(Trigger.preDraw, () -> {
            if(!cam.on || failed || scene == null) return;
            if(scene.sprites.on) try{ scene.sprites.gather(); }catch(Throwable t){ fail(t); return; }
            vanilla = Core.batch; Core.batch = mute;
        });
        Events.run(Trigger.postDraw, () -> {
            if(vanilla == null) return;
            Core.batch = vanilla; vanilla = null;
            try{
                if(scene.sprites.on) drain(); scene.render();
            }catch(Throwable t){ fail(t); }
            drain();
        });
    }
    /** 물속의 탄(어뢰)은 게임이 따로 모아 두었다가 땅을 그릴 때 함께 그리고 비운다. 3D에서는 땅을 가끔만 새로 그려 이미 사라진 탄까지 남아 있다가 오류가 나므로 프레임마다 비운다. 스프라이트 보기는 어뢰를 직접 그리므로 땅에 또 찍히지 않게 먼저 비운다. */
    private static java.lang.reflect.Field sunken; static{ try{ sunken = FloorRenderer.class.getDeclaredField("underwaterDraw"); sunken.setAccessible(true); }catch(ReflectiveOperationException e){ sunken = null; } }
    private static void drain(){ if(sunken != null) try{ ((Seq<?>)sunken.get(renderer.blocks.floor)).clear(); }catch(IllegalAccessException e){} }
    /** 게임의 입력 처리기를 3D에 맞는 것으로 바꾼다. 휴대폰에서는 설정에서 키보드 조작을 켜고 끌 때마다 게임이 새로 만든다. */
    private void hands(){ Class<?> c = control.input.getClass(); if(c == DesktopInput.class) control.setInput(new Input3D(cam)); else if(c == MobileInput.class) control.setInput(new Touch3D(cam)); }
    private void fail(Throwable t){ failed = true; cam.on = scene.sprites.on = false; Log.err("Relief 3D 렌더링 오류. 2D로 돌아갑니다.", t); Core.app.post(() -> ui.showException("@r3d.broken", t)); }

    void settings(){
        int see = Core.settings.getInt("r3d-see", 0); if(see > See.trace) Core.settings.put("r3d-see", see == 4 ? See.fade : See.none); //없어진 단계로 저장해 둔 값: 3 키로 납작하게, 4 비쳐 보기 + 키
        ui.settings.addCategory("Relief 3D", t -> {
            Meter.prefs = t;
            t.checkPref("r3d-on", true); boolean es = Gpu.es; //휴대폰은 화면이 촘촘하고 그래픽칩이 느리므로 처음 값을 다르게 둔다
            if(mobile){
                t.sliderPref("r3d-turn", 0, 0, 1, 1, i -> Core.bundle.get("r3d.turn" + i));
                t.checkPref("r3d-button", true);
                t.checkPref("r3d-stick", false);
            }
            t.sliderPref("r3d-scale", es ? Pace.auto : 100, Pace.auto, 100, 5, i -> i == Pace.auto ? Core.bundle.get("r3d.scale.auto") : i + "%");
            t.sliderPref("r3d-height", 100, 30, 150, 5, i -> i + "%");
            t.sliderPref("r3d-relief", 55, 30, 100, 5, i -> i + "%");
            t.sliderPref("r3d-wall", 100, 40, 300, 10, i -> i + "%");
            t.sliderPref("r3d-fly", 26, 6, 60, 1, i -> Strings.autoFixed(i / 8f, 1) + Core.bundle.get("r3d.tiles"));
            t.sliderPref("r3d-dist", es ? 60 : 90, 40, Scene.endless, 10, i -> i >= Scene.endless ? Core.bundle.get("r3d.endless") : i + Core.bundle.get("r3d.tiles"));
            t.sliderPref("r3d-lod", 45, 10, 120, 5, i -> i + Core.bundle.get("r3d.tiles"));
            t.sliderPref("r3d-wallstyle", 1, 0, 1, 1, i -> Core.bundle.get("r3d.wall" + i));
            t.checkPref("r3d-ground", true);
            t.sliderPref("r3d-grass", es ? 15 : 30, 0, 60, 5, i -> i + Core.bundle.get("r3d.tiles"));
            t.checkPref("r3d-shadow", true);
            t.checkPref("r3d-glow", true);
            t.checkPref("r3d-fx", true);
            t.sliderPref("r3d-see", 0, 0, 2, 1, i -> Core.bundle.get("r3d.see" + i));
            t.sliderPref("r3d-smooth", es ? 1 : 2, 0, 3, 1, i -> Core.bundle.get("r3d.aa" + i));
            t.checkPref("r3d-meter", false);
        });
    }
}
