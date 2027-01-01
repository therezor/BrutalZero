# Inside the engine

How [Brutal Doom for the CardputerZero](../README.md) got fast enough for four Cortex-A53 cores at 1 GHz, and what was
changed in LZDoom 3.88b for a 320x170 screen. All engine changes are in `engine/brutalzero.patch`.

## Frame rate

The game draws one frame per game tic, 35 a second, when the Zero keeps up. What was done for that:

- **Effects governor** (engine): blood, smoke and flares share a pixel budget. It shrinks when logic plus
  drawing takes more than `r_fxtarget` (24 ms), so a big fight loses smoke, not frames. Effects right at the
  camera are hidden.
- **Preloading** (engine): all of BDLite's art and sound loads with the level. LZDoom skipped add-on sounds
  because of a bug, so the first rocket stalled the game.
- **Resting things sleep** (engine): trees, pickups, corpses, casings and blood that lie still skip their full
  update. Replayed fights stay identical tic by tic.
- **No stacked puddles** (engine): blood lies ten deep where a group dies. Only the top three layers are drawn.
- **Fences and spatter in one pass** (engine): LZDoom drew every bit of wire between two holes on its own.
- **Less overhead per sprite and script call** (engine): no model search, no needless angles, no debug clock.
- **Drifting blood** (mod and engine): specks of blood in the air no longer look for walls and people, there are 500
  at most, and in a heavy fight the ones that would not be drawn are left out before any work is done on them.
- **No freezing in a big fight** (engine): when tics cost too much, LZDoom ran up to 17 of them before the next picture,
  which made that one later still. The last level's battle fell to 2 pictures a second. It now runs a little slower instead.
- **Litter is swept** (`BZ_Broom` in `mod/ZSCRIPT`): the oldest spent cases, bullet holes and puddles go first, and two
  armies far away fire a quarter of their bullets.
- **Cheaper effects** (mod): burning barrels smoke only when seen, tracers check for walls 10 to 18 times a tic
  instead of 30 to 70, and there is less smoke and airborne blood. Gibs leave half the trails.
- **A pack cut to size** (`tools/cut_eday.py`): 520 of Extermination Day's 1676 kinds of things, 63 of 185 MB. Its cars and
  lamp posts are 3D models, which this renderer doesn't draw, so the build makes flat pictures of them from 16 sides.
- **Smaller art and sound** (`tools/slim_bdlite.py`): effect sprites at 64 pixels or less, sound at 22 kHz mono.
- **Profile-guided build** for the Cortex-A53, and four drawing threads.

### Measuring

Run this over SSH, play a minute and quit:

```sh
BZLOG=/tmp/frames.txt /usr/share/APPLaunch/bin/brutalzero
```

Each line is the tic, logic ms, drawing ms and the effects scale (1 is everything). In 0.4.5, on a ride with the walker
through the first level, 2 of 240 pictures took longer than 33 ms, the longest 42 ms.

## Loading

| On the device | 0.1.0 | 0.4.0 |
|---|---|---|
| Start to menu | 6.6 s, black screen | 5 to 6 s, keys and a moving bar |
| First level after the start | 6 to 24 s | 2 to 5 s |
| Every level after that | 6 to 24 s | 0.5 to 2 s |

A picture with the keys and a moving bar fills the wait, and each level loads behind its name and a bar.

The engine draws all of this, and the game, straight to the framebuffer (`bz_loading.cpp` in the patch), as APPLaunch
expects of an app. SDL only reads the keys: its KMSDRM driver took up to 6 s to start with a cold card, and the
panel stood still meanwhile. Without such a panel the game draws through SDL.

- **Pictures that need no decoding** (`tools/raw_art.py`): 7000 PNGs and Doom patches become palette pixels packed
  with LZ4. The console command `bz_picsums` prints a checksum of every picture, to compare them with the originals.
- **An index of all pictures** (`tools/make_index.sh`): the engine no longer opens each one to learn its size, which
  took thousands of small reads from the card.
- **Search trees built in advance**, by the engine itself. They took up to 3 s a level.
- **Plain sound files**, and the card reads ahead while the scripts compile.
- **Palette tables** on four threads, with a small cache.

`BZLOADLOG=1` prints how long each step takes.

### The first start of the store's package

`tools/setup/setup.py` fetches the mods and runs the build's own scripts (`tools/make_data.sh`) on the device. The result is
the same as on a computer. Measured on the device, with at least 77 MB of memory left at any time:

| Step | Takes |
|---|---|
| Fetch BDLite and the guns (only the files that are needed, out of Project Brutality's repository) | 1 min |
| Prepare the guns | 2 min |
| Prepare BDLite | 1 min |
| Prepare Extermination Day | 5 min |

Freedoom's levels take 6 to 11 ms a picture there, logic and drawing together.

## Drawing

### No holes in the distance

The levels were made for OpenGL, and this renderer left pieces of far land and sky undrawn, where stripes of earlier
pictures stayed:

- Under one open sky no line counts as a closed wall any more. Low strips between two hills cut off all that lay behind.
- What nothing has drawn by the end gets the sky, and a wall reaches down to the ground where the map lacks a piece of it.
- Where a level's land ends, the ground goes on to the horizon.
- The first level showed a second storey of mountains over its canyon, smaller than the road under it. It is left out.

### Letters for the small screen

`tools/letters.py` draws them: menus, messages and the page after a level use upright, thick letters with a black edge, in
the manner of the game's name on the title. Freedoom's lean over, with a diamond for an O.

### Easy to see

- Living enemies are drawn brighter than the room (`r_monsterlight`), and enemies further than 900 units away neither
  notice you nor shoot (`bz_sight`).
- The tank's view is made from the pack's 3D model (`tools/tank_view.py`): you look out of the hatch, over hull and gun.
- The walker's cockpit fills the lowest fifth of the screen (`tools/walker_view.py`). The pack's own hides everyone nearer
  than 230 units here.
- The horizon tilts when the view rolls (a motorcycle in a curve), which LZDoom's software renderer could not do.

## Changes to the levels

- **Nobody appears behind you** (`tools/hidden_rooms.py`): the pack keeps soldiers in hidden rooms and teleports them in once
  you have a key. They stand on the level from the start instead.
- **No empty starts** (`bz_company`): where the start of a level is deserted, groups of its own far-away soldiers are posted
  on the ground around it.
- **An arrow through teleporters** (`mod/STORY`): it points to the way that leads to the next key, boss or exit.

## Network games

LZDoom only starts them from the command line. `bz_net.cpp` does it from the menu while the program runs:

- **Lobby**: the guest calls out on every network the board is in, and the first host to answer is it. The host sees who is
  there and presses Enter. The screen moves all the time, and Esc leaves it.
- **Same game or none**: a number made from the sizes of all data goes along with the first call. The host refuses a guest
  whose number differs.
- **Lockstep**: only keys travel, and every board works out the whole game by itself. So nothing in the rules may ask whose
  board it is. `mod/STORY`, `mod/VEHICLES` and `bz_company` count all players now.
- **Two players** talk to each other directly. With three or four, all goes through the host.
- **Leaving**: the others drop a player in the same tic, because the removal travels with the host's own commands. A board
  that is switched off counts as gone after 20 seconds.
- **Your settings**: the host's rules arrive as settings. All of yours are kept aside and come back at the end.

On the device as host over Wi-Fi, against a second to fourth player on a computer, with random keys for 54 seconds:

| Game | Pictures a second | Logic + drawing | Over 33.3 ms |
|---|---|---|---|
| Co-op for two, Downtown Assault | 35 | 10.3 + 6.3 ms | 4 of 1878 |
| Deathmatch for four, Eye of the Storm | 35 | 3.9 + 9.1 ms | 4 of 1871 |

`BZSYNC=<file>` writes the state of the game in every tic: all players, the sum of the monsters' places, the random numbers.
The files of two boards must be the same line by line, except for fields 2 to 6, the board's own player. `test.sh` does that
with three and four copies.

## LZDoom faults fixed

- A crash when FluidSynth music has no sound font.
- A five-second limit that could crash the game after the launcher had paused it.
- With more than two players, the host could run a tic before passing it on. Changes of weapon in it never reached the
  others, and the games drifted apart.
- With more than two players, each board removed somebody who left at a different moment.
- Every deathmatch start counted as taken, so two players could begin on one spot and kill each other.

## The Gh0st SDK

The game brings its own engine, so it doesn't use the SDK's drawing or key handling; an SDK app is handed keys in a way
SDL can't read. It follows the SDK's rules for such apps instead: it finds the panel through `LV_LINUX_FBDEV_DEVICE`,
never grabs the keyboard, stops quickly when asked, writes only to its own folder in your home and declares every
library. For network games it asks for the `network` permission.
`gh0st-app-check` from the SDK finds no errors and no warnings in 0.6.0.
