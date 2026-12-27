# Relief 3D

A client-side mod that draws Mindustry in 3D. Blocks, units, terrain walls, floors, liquids, smoke, shields and beams all get real depth. Game rules and save files stay untouched.

[한국어](README.ko.md)

![A base drawn in 3D](docs/images/base.jpg)

| The original sprites from the same angle (hold \`) | Mining lasers, shields and power lines |
|---|---|
| ![Flat original sprites](docs/images/sprites.jpg) | ![3D effects](docs/images/effects.jpg) |

## Requirements

- Mindustry v8, build 160.7 or newer. Tested on 160.9.
- PC: a graphics card with OpenGL 3.3 or newer. Not tested on macOS.
- Android: OpenGL ES 3.0 or newer. Checked on a Galaxy S24 FE; other phones are untested.
- Does not work on iOS.

## Install

1. In the game, open **Mods → Mod Browser** and install `Relief 3D`.
2. Restart the game.

PC and Android use the same file. To install from a file, download `relief3d.jar` from [Releases](../../releases) and pick it in **Mods → Import Mod → Import File**.

Servers do not need the mod. You can join rooms that don't have it.

## Controls

### PC

| Key | Action |
|---|---|
| F9 | Switch between 2D and 3D |
| Hold left Alt and move the mouse | Rotate and tilt the view |
| Mouse wheel | Zoom |
| F7 | Free flight. WASD to move, Shift to go faster |
| F10 | Reset the view |
| Hold \` | See the flat original sprites from the same angle |
| F3 | Speed meter |

Keys can be changed in **Settings → Controls**.

### Android

![The screen at phone size](docs/images/phone.jpg)

| Gesture | Action |
|---|---|
| Drag with one finger | Move the view |
| Twist two fingers | Rotate the view |
| Drag two fingers up or down together | Tilt |
| Pinch | Zoom |
| The eye button at the left edge of the screen | Switch between 2D and 3D, reset the view, hold to see the original sprites |

In the settings you can rotate the view with an on-screen pad instead of two fingers, hide the edge button, or show a joystick for free flight.

## Settings

Found in **Settings → Relief 3D**.

| Setting | Default | Notes |
|---|---|---|
| Building and unit height, Terrain wall height | 100% | |
| Draw distance | 90 tiles | The last step draws the whole map |
| Detail distance | 45 tiles | Simpler models are used beyond this |
| Terrain wall style | Continuous cliffs | Can be set to Original blocks |
| Detailed ground materials, Grass blade distance | On, 30 tiles | |
| Shadows, Glow, 3D effects | On | With 3D effects off, smoke, shields and beams are drawn flat, as in the original |
| See hidden places | Off | See through at cursor, or outline hidden things |
| Edge smoothing | MSAA 4x | |
| Render resolution | 100% | Automatic picks a value from the current speed |
| Rotating the view, Edge button, Movement joystick | Two fingers, on, off | Android only |

On Android the defaults are 60 tiles of draw distance, 15 tiles of grass, FXAA and automatic render resolution.

## If it runs slowly

Lower the render resolution first, then the draw distance, then turn off edge smoothing and shadows.

To report a slow scene, press F3 (on Android, turn on **Speed meter** in the settings), click **Copy** in the table, and paste the text into an [issue](../../issues).

## Known issues

- Things that other mods draw directly on the screen are not visible in 3D. Press F9 to see them in 2D.
- Blocks and units added by other mods have no model of their own. Blocks appear as boxes with the original sprite on top, units as flat sprites.
- Items on very distant conveyors may move in small jumps.
- Weather (rain, snow, sandstorms) and ores inside walls are not visible in 3D. Press F9 to see them in 2D.

## How the models were made

Each original sprite was split into its color regions, and every region became a part (a column, a slope, a recess) that was assembled into a model. The outline and colors seen from above follow the original. The sprites carry no height or side view, so those two were newly designed. The [docs](docs) folder explains how each block was read (in Korean).

The models, the converter and the mod code were made with Claude.

## Building

You need JDK 17 or newer and the Mindustry jar.

```bat
build.bat C:\path\to\Mindustry.jar
```

If the environment variable `MINDUSTRY` points to the jar, or `Mindustry.jar` is in the folder above the repository, double-clicking `build.bat` is enough. This also updates the mod if it is already installed in the game (`%APPDATA%\Mindustry\mods\relief3d.zip`). Close the game first.

On Linux and macOS, run `./build.sh /path/to/Mindustry.jar`. This produces `relief3d.jar`. For a jar that also runs on Android, set the environment variable `ANDROID_HOME` to your Android SDK before building. Without it the jar is for PC only.

The Python converter in `converter` is only needed to rebuild the models.

## License

Copyright (C) 2026 물약. Released under [GPL-3.0](LICENSE). Models and textures are derived from the sprites of [Mindustry](https://github.com/Anuken/Mindustry) (GPL-3.0). This is an unofficial mod and is not affiliated with the developers of Mindustry.
