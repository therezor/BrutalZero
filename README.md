# Brutal Doom for the CardputerZero

[BDLite](https://github.com/davidxn/BDLite) 1.2 on a tuned LZDoom 3.88b, with the story of Extermination Day by
Sergeant Mark IV, made to run at 30 fps or more on the M5Stack CardputerZero and to be readable on its 320x170 screen.

| Episode | Levels | Setting |
|---|---|---|
| **Extermination Day** | 8 | An air base in the desert, blocked roads, Los Angeles by night, the underground, the gate of Hell |
| **How it began: Mars** | 7 | Hangar, laboratories, a power plant |
| **Castle Wolfenstein** | 1 | Stone rooms, human enemies only |

- **A story you walk forward through.** Levels with three keys and long ways back were left out. Marines and their
  captain talk to you in subtitles, each level opens with your task, and an arrow points to the next key, boss or way out,
  through teleporters too (`mod/STORY`; `bz_arrow 0` hides it).
- **Vehicles** (`mod/VEHICLES`). Press **E** or **Enter** next to one to get in or out; people in front get run over.
  - *Motorcycle:* **F** gas, **X** brake, **Z C** lean into the curve, **Space** slides round a corner. It has four gears
    and no gun: 118 km/h is the weapon. Walls and bodies cost speed, and in water it does 40 km/h at most.
  - *Tank:* rolls on when you let go, and the tracks follow where the turret looks. **Space** cannon, **N** machine gun.
    You look out of the hatch, over the hull and the gun; the picture is made from the pack's 3D model (`tools/tank_view.py`).
  - *Walker:* **Space** guns, **N** rockets, **M** jumps, and whoever is below when it lands has had it. Your eyes are as
    high as a soldier's head, and the cockpit fills only the lowest fifth of the screen (`tools/walker_view.py`): the
    pack's own, on this screen, hides everyone nearer than 230 units.
  - The enemy has tanks as well.
- **More people than monsters.** Nine out of ten enemies are soldiers: most demons become BDLite's (`mod/DECORATE`).
- **Measured levels.** Each was looked at from 50 places on the device; the ones under 30 fps were left out.
- **Easy to see.** Living enemies are drawn brighter than the room (`r_monsterlight`), haze hides the far end of a
  street, and enemies further than 900 units away neither notice you nor shoot (`bz_sight`).
- **No empty starts.** Where the start of a level is deserted, groups of its own far-away soldiers are posted on the
  ground around it (`bz_company`).
- **Nobody appears behind you.** The pack keeps soldiers in hidden rooms and teleports them in once you have a key. They
  stand on the level from the start instead (`tools/hidden_rooms.py`).

## Controls

The left thumb moves, the right thumb does the rest from the keys around Space.

| Left thumb | Key | Right thumb | Key |
|---|---|---|---|
| Forward, back | **F / X** | Fire | **Space** |
| Turn | **Z / C** | Jump | **M** |
| Strafe | **D / G** | Kick | **N** |
| Guns, by kind | **1** to **7** | Throw a grenade | **B** |
| | | Reload | **J** |
| Map | **Tab** | Open, use | **Enter** |
| Menu | **Esc** | Back to the last gun | **L** |
| | | Next, previous gun | **K / H** |
| | | Turn around | **Backspace** |
| | | Pause | **P** |
| | | Save, load | **9, 0** |

E, R, V and Q / T still open, reload, kick and change guns, for the left thumb.

- **Turning**: a tap turns 2 degrees, to aim at somebody far away. Holding the key builds up to full speed in a third of
  a second, and stays slower while you fire. `bz_easeturn 0` in the console brings back Doom's own two speeds.
- You always run, and the game aims up and down for you.
- The map opens on what is around you, not on the whole level, and you can walk on. **L / K** zoom it, **J** shows all.
- F, X, Z, C and Space also work in the menus. The Fn arrows move and strafe.
- Easy and Normal cut the damage you take to 40 % and 70 %.

## Weapons

All 26 guns look and sound like [Project Brutality](https://github.com/pa1nki113r/Project_Brutality), so they are one
set. How they shoot is written for this game (`tools/gun_table.py`), with BDLite's enemies and ammunition.

| Key | Guns | Ammunition |
|---|---|---|
| **1** | Chainsaw | |
| **2** | Pistol, revolver, Desert Eagle, submachine gun, MP40 | Bullets |
| **3** | Shotgun, auto shotgun, super shotgun, quad shotgun | Shells |
| **4** | Assault rifle, carbine, light machine gun, MG42, minigun, nailgun | Bullets |
| **5** | Rocket launcher, grenade launcher | Rockets |
| **6** | Plasma rifle, M2 plasma rifle, freezer, railgun | Cells |
| **7** | BFG 9000, flamethrower, demon rifle, Unmaker | Cells |

You start with the pistol. Press a number again for the next gun on that key.

- Where a map has a weapon you find a gun you don't own yet (`mod/ZSCRIPT`).
- Soldiers drop assault rifles and the castle's guards MP40s, about one in three. One in nine drops a hand grenade.
  You start with three and can carry six.
- The freezer turns people to ice that shatters. The railgun goes through everyone in line.

## Install

```sh
sudo apt install ./brutalzero_0.4.0_arm64.deb
```

Saves and settings are in `~/.local/share/brutalzero`. Two files there change the game:

- `doom2.wad`: your own Doom II data, used in place of Freedoom.
- `mod.pk3`: another build of the mod, used in place of BDLite.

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

The horizon tilts when the view rolls (a motorcycle in a curve), which LZDoom's software renderer could not do.

**No holes in the distance** (engine). The levels were made for OpenGL, and this renderer left pieces of far land and sky
undrawn, where stripes of earlier pictures stayed:

- Under one open sky no line counts as a closed wall any more. Low strips between two hills cut off all that lay behind.
- What nothing has drawn by the end gets the sky, and a wall reaches down to the ground where the map lacks a piece of it.
- Where a level's land ends, the ground goes on to the horizon.
- The first level showed a second storey of mountains over its canyon, smaller than the road under it. It is left out.

**Letters made for the small screen** (`tools/letters.py`): menus, messages and the page after a level use upright, thick
letters with a black edge, in the manner of the game's name on the title. Freedoom's lean over, with a diamond for an O.

Two LZDoom faults are fixed as well: a crash when FluidSynth music has no sound font, and a five-second limit
that could crash the game after the launcher had paused it.

To measure on the device, run this over SSH, play a minute and quit:

```sh
BZLOG=/tmp/frames.txt /usr/share/APPLaunch/bin/brutalzero
```

Each line is the tic, logic ms, drawing ms and the effects scale (1 is everything).

## Build

`./build.sh` needs Docker and writes `build/brutalzero_<version>_arm64.deb`. `./build.sh package` reuses the engine.
`./test.sh` installs the package in a clean Debian box, starts every level, fires every gun, and reads back what the
panel shows from start-up through the menu into a new game.

Extermination Day is the one file you fetch by hand: get `EDAY_VANILLA.17.zip`, the version for other mods, from its page
on ModDB and leave it in `~/Downloads`.

The repository holds no game data, only four short sounds of its own (`mod/sounds`). The build downloads BDLite, Freedoom and the guns' files from one
fixed commit of Project Brutality, checks them, and makes the package from them. To add a gun, add an entry to
`tools/gun_table.py`: its animations are one line each.

## The Gh0st SDK

The game brings its own engine, so it doesn't use the SDK's drawing or key handling; an SDK app is handed keys in a way
SDL can't read. It follows the SDK's rules for such apps instead: it finds the panel through `LV_LINUX_FBDEV_DEVICE`,
never grabs the keyboard, stops quickly when asked, writes only to its own folder in your home and declares every
library. `gh0st-app-check` from the SDK is run before a release.

## Licences

For your own device only. BDLite, Brutal Doom, Project Brutality and Extermination Day (by Sergeant Mark IV)
have no licence that allows passing them on, so don't publish the package or put it in a store. LZDoom is GPL-3.0
(`engine/brutalzero.patch` holds the changes) and Freedoom is BSD-3-Clause. The sounds in `mod/sounds` are cut from
recordings that are free for all (CC0); `mod/SNDINFO.ride` names them.
