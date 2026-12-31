# Gotham Street

A beat 'em up with a gun for the **ZX Spectrum 128, +2, +2A and +3**. Big fighters with exact outlines, three layers of
parallax and up to 50 pictures per second on an unmodified 3.5 MHz machine. And a tape that plays music while it loads.

![Title screen](screenshots/menu.png)

## Download

**[⬇ Download gotham-street.tap](https://github.com/slvslvslv/zx-gotham-street/raw/main/gotham-street.tap)** (version 1.0, 78 KB, one tape for all four machines)

**[⬇ Download gotham-street-plus3.dsk](https://github.com/slvslvslv/zx-gotham-street/raw/main/gotham-street-plus3.dsk)** (version 1.0, disk image for the Spectrum +3)

If nothing happens inside an app like X, open this page in Safari, Chrome or another browser.

## Trailer

![The trailer: the tape loads, the menu, walking, punches, kicks, the gun and crowded fights](gifs/trailer.gif)

All 49 seconds, at full speed but without sound. The version with music is [a video file](https://github.com/slvslvslv/zx-gotham-street/raw/main/video/trailer.mp4) (4 MB), best downloaded on a computer. Everything in it was recorded from the game.

## In motion

Recorded at true speed: the GIFs show every picture for exactly as long as the Spectrum does.

| | |
|---|---|
| ![Walking down the street, three layers move at different speeds](gifs/street.gif) A walk down the street, a drone and a ninja in the way | ![A ninja is beaten with punches, a drone is shot down](gifs/fists.gif) Fists for the ninja, a bullet for the drone |
| ![A flying kick, a kick and a shot](gifs/kicks.gif) A flying kick, a kick and a last shot | ![After an uppercut the hero shoots at a drone](gifs/gun.gif) The gun is best against drones |
| ![An enemy blocks a bullet and is kicked and swept off their feet](gifs/block.gif) Bullets blocked? Kick and sweep | ![Three ruffians at once are beaten one after another](gifs/crowd.gif) Later they come in threes |

## The loader

![The bars of the tape run over the whole picture](gifs/loader.gif)

To hear the tape sing, there is [a video file with sound](https://github.com/slvslvslv/zx-gotham-street/raw/main/video/loader.mp4) (4 MB, 44 seconds of the eight and a half minutes), best downloaded on a computer.

- The classic loading bars leave the border and run over the whole television picture: round the moon, behind the city,
  broken on the water. They show what is on the tape at that moment.
- The music plays while the tape loads, and **the tape sings along**: in front of each part of the game its loading
  noise is the melody of the game's own tune, in step with the sound chip.
- Each window that lights up in the city means that a bit more of the game has been loaded.
- It is still an ordinary tape in the Spectrum's standard format and speed.

The disk version has the same picture and bars, without the music. It loads in a little over 20 seconds.

## Features

- **Three layers of parallax**: moon and towers, the skyline, and the street with its shops. The camera always follows you.
- **Fists, feet and a gun**: jab, cross, uppercut, kick, sweep and flying kick.
- **Waves** that bring more and tougher enemies each time: ruffians, ninjas and drones.
- **A gun that is no way out**: ammo recharges slowly, faster when you hit by hand, and enemies learn to block.
- **Multicolour**: the pavement and the title change colours within the Spectrum's 8×8 blocks, on all four machines.
- **AY music and beeper sound effects** at the same time.
- **Bonuses** for health, ammo and points, a score and a high score.

## How to start it

1. Open `gotham-street.tap` in a ZX Spectrum emulator, for example [Fuse](https://fuse-emulator.sourceforge.net/).
2. Set the machine to **Spectrum 128**, **+2**, **+2A** or **+3**. The game does not run on a 48K.
3. Choose **Tape Loader** in the Spectrum's menu, if the emulator does not start the tape by itself.
4. Press **Space** on the title screen.

At true tape speed loading takes about eight and a half minutes; most emulators can load faster. To see and hear the
loader, switch fast loading off.

On a **Spectrum +3**, insert `gotham-street-plus3.dsk` in drive **A:**, choose **Loader** from the +3 menu, and press
**Space** at the title screen.

## The game

Walk down the street and beat everybody who comes at you. A wave ends when all have been beaten, and nobody can be
outrun. A bullet hurts an enemy once; then they raise their arms and block all others until you hit them by hand. Drones
can be shot at any time. Walk over a heart for health, a bolt for ammo, a star for points. The game is over when your
health is gone.

| | |
|---|---|
| ![Uppercut](screenshots/combo.png) Uppercut | ![Flying kick](screenshots/flying.png) Flying kick |
| ![Sweep](screenshots/sweep.png) Sweep | ![An enemy blocks](screenshots/blocked.png) Blocked: use your fists |
| ![Drone](screenshots/drone.png) A drone | ![Three enemies at once](screenshots/crowd.png) Three at once in wave 7 |
| ![A heart to pick up](screenshots/bonus.png) A heart for health | ![New record](screenshots/record.png) A new record |

## Controls

| Action | Keys |
|---|---|
| Walk | O, P |
| Step in and out | Q, A |
| Jab, cross, uppercut | Space, three times |
| Kick | M |
| Jump | N |
| Flying kick | N, then M |
| Uppercut | A + Space |
| Sweep | A + M |
| Gun | B |

## Source code

The source is in [source](source): the Z80 code, and the Python scripts that draw the graphics and turn them into Z80
code. It builds with Python 3, numpy and [pasmo](https://pasmo.speccy.org/). [Its README](source/README.md) also explains
how the engine and the loader work.

## Good to know

- Speed: up to 50 pictures per second on the 128 and +2. With three enemies close to you it is about 38. The game
  itself keeps its speed. The +2A and +3 are a little slower at drawing, and in crowded fights the picture can tear for
  a moment.
- Tested in emulators only, not yet on a real Spectrum.
- It needs the exact timing of an original Spectrum, so it does not run on a Pentagon and other clones.
- A fan-made game. Not related to DC Comics, Batman or any other owner of the name Gotham.

## Changes

What is new in each version: [CHANGELOG.md](CHANGELOG.md).

## Licence

[MIT](LICENSE): use, change and share the game and its source as you like.
