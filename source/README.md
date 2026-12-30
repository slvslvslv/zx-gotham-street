# The source of Gotham Street

How to build the game, and how it works. What it is: [the main page](../README.md).

## Building

    python3 tape.py

needs Python 3 with numpy, and [pasmo](https://pasmo.speccy.org/). It builds the
game for both kinds of computer (`street.z80` for the 128 and +2, `street3.z80` for the
+2A and +3, for emulators) and packs both on one tape. The first run takes under a
minute, later ones reuse the compiled pictures.

    python3 disk.py

builds the +3's version and its disk.

| File | |
|---|---|
| `engine.asm` | the drawing engine, in step with the television beam |
| `plus3.asm` | the engine's frame for the +2A and +3 |
| `game.asm` | the rules, the menu and the panel |
| `show.asm`, `show.py`, `sing.py` | the show while the tape loads: the program, its picture and tables, the tape's voice |
| `stopwatch.py` | follows `show.asm` instruction by instruction and makes every way through it equally long |
| `resident.asm` | unpacks the game over the show |
| `disk.asm`, `disk.py` | the loader of the +3's disk, and the disk itself |
| `art.py`, `city.py`, `fighters.py`, `cast.py` | the pictures, drawn by code |
| `menu.py`, `tune.py`, `fx.py` | texts, music, effects |
| `blitc.py`, `roof.py`, `pack.py` | turn pictures into Z80 code or packed data |
| `weave.py`, `hold.py` | place the colour changes and the sound between the wall's instructions |
| `build.py`, `tape.py`, `squeeze.py`, `lz.py` | put it all together |
| `t3.json`, `piece3.json` | drawing times on the +2A and +3, measured |

## How

* **No back buffer.** Everything that moves is drawn again for every picture, straight
  on the visible screen, always where the beam is not.
* **Pictures are programs.** Walls, roofs and sprites are Z80 code made by a small
  compiler, which writes with `PUSH`. Poses that are seen for moments only are kept
  packed instead, in half the memory.
* **Multicolour without waiting.** The wall is still being drawn when the beam gets to
  the pavement. Its colour changes stand inside the wall's code, each at its exact clock
  tick, and so do the beeper's.
* **No slow motion.** With three enemies near, one picture in four can't be ready in time. The
  engine then waits almost a whole frame for the beam, and takes the step that is missing in
  that time, music included. Enemies who had to wait for a turn take two steps at once later.
* **Two kinds of Spectrum.** The 128 finds the beam by the *floating bus*. The +2A and +3
  have none and slow the processor down in another way, so there the engine counts its
  own time from the interrupt. Both versions keep everything at the same addresses: the
  tape carries one of them and a patch of 3.7 KB for the other.

## The loader

* **One tape sample and one border colour in each line of the television picture.** The
  loader has no loop that waits for the tape. It looks at the tape once in every 228
  clock ticks and a table with 128 states makes bits of that, while the same ticks draw
  the picture, set the border and play the music. The tape has the ROM's normal speed and
  format, so every emulator and every tape recorder can play it.
* **The first tone.** The show needs almost four seconds to prepare itself, and by then the
  tape is on again. So everything that takes long looks at the tape in between and colours
  the border: the usual red and cyan bars, from the moment the tone begins. If there is no
  tone yet, the picture stays dark and waits for it.
* **Bars as levels.** Every byte of the screen and every line of the border knows how far
  away it is. When the bars move by one step, only what stands at their edges changes.
  The program makes itself a piece of code for each of the 178 distances, all in exact time.
* **The tape sings.** In this format a 0 is one wave of 1710 ticks and a 1 is one of
  3420. Bits that come again after 4, 5, 6, 8, 9 or 12 units sound like notes, and these
  happen to make a chord of F minor, a little flat. So the show plays the game's tune in
  that key, and in front of each block the tape takes over the melody with bytes that
  are nothing but notes, in step with the sound chip. Where the tape has no such note, it
  sings a second voice. The loader reads these bytes like all others, into memory that
  is still free. They are 6.6 of the tape's 79 KB.
* **Errors.** A spoiled block says so; wind the tape back a little and it goes on from
  there. Other blocks pass by. If nothing is heard for ten seconds, the ROM's own loader
  gets a try: that helps emulators with shortcuts for it.

## The disk

It is laid out like the +3 disk that [alecu](https://github.com/alecu) made for
[Umbra](https://github.com/slvslvslv/zx-umbra): a line of BASIC that the +3's menu starts, the
loader, and one file with the packed game, read through +3DOS.

* **Order.** +3DOS works in page 7 and needs the system's variables under the screen. So the
  other pages are read and unpacked first. The last three are only read, and unpacked when
  the disk is closed and its motor off.
* **Bars.** The loader reads 2 KB, then the bars make a step. Their widths come from the
  bytes just read. There are no clock ticks to count here, so one short loop goes over the
  screen instead of a piece of code for each distance.
* **Errors.** If the disk can't be read, the loader says so, opens the file again and goes on
  from the same place, as often as it takes.

## Tested

Only in emulators so far, not on a real Spectrum. The tape loads and plays in Fuse on the
128, +2, +2A and +3; a 48K is told that the game needs 128K. The disk loads and plays in
Fuse on the +3: afterwards the memory is the same as that of the build, also when
reads failed on the way. In a cycle-exact emulator
the 128 version ran 72,000 frames without a wrong line; the other had a wrong colour on
the pavement in 30 of 48,000, and in 2 of 100 the upper picture was not complete in time.
On the 128 less than 2 of 100 frames are missed with up to two enemies near, and about 24 of
100 with three. The game keeps its speed on both.
It needs an original Spectrum's timing, so it does not run on a Pentagon and other
clones, nor on a 48K.

Programs that play it with the gun alone (standing still, backing away, or walking on with
the finger on the button) never got past the first wave in 24 games. One that shoots,
punches and kicks got to wave 7 on average.
