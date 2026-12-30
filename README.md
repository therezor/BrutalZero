# BrutalZero

Brutal Doom for the M5Stack CardputerZero: [BDLite](https://github.com/davidxn/BDLite) 1.2 on a tuned
LZDoom 3.88b, with maps that look like real places and enemies that are mostly human.

| Home screen | Maps | Setting |
|---|---|---|
| **Brutal West** | A Fistful of Doom, 2 maps | Western town, desert pueblo. Every enemy is a gunman |
| **Brutal Area 51** | Area 51, 2 maps | Desert base at night, then its hangars |
| **Brutal City** | Doom City, then Dark Covenant, 12 maps | Night streets, a city park between tower blocks, then older fortress maps |

Demons become BDLite soldiers in about six of seven cases (`mod/common/DECORATE`).

## Controls

| Action | Key | Action | Key |
|---|---|---|---|
| Forward, back | **F / X** | Fire | **Space** |
| Turn | **Z / C** | Use, open doors | **E** or **Enter** |
| Strafe | **D / G** | Reload | **R** |
| Weapon | **1** to **7** | Previous, next weapon | **Q / T** or **, / .** |
| Turn around | **Backspace** | Second fire | **V** |
| Map | **Tab** | Save, load | **S / L** |
| Menu | **Esc** | Pause | **P** |

You always run, and the game aims up and down for you. F, X, Z, C and Space also work in the menus.
The Fn arrows move and strafe. Easy and Normal cut the damage you take to 40 % and 70 %.

## Install

```sh
sudo apt install ./brutalzero_0.1.0_arm64.deb
```

Saves and settings are in `~/.local/share/brutalzero`. Two files there change the game:

- `doom2.wad`: your own Doom II data, used in place of Freedoom.
- `mod.pk3`: another build of the mod, used in place of BDLite.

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
- **Cheaper effects** (mod): burning barrels smoke only when seen, tracers check for walls 16 to 64 times a tic
  instead of 128, and there is less smoke and airborne blood. Gibs leave half the trails.
- **Smaller art and sound** (`tools/slim_bdlite.py`): effect sprites at 64 pixels or less, sound at 22 kHz mono.
- **Profile-guided build** for the Cortex-A53, and four drawing threads.

Two LZDoom faults are fixed as well: a crash when FluidSynth music has no sound font, and a five-second limit
that could crash the game after the launcher had paused it.

To measure on the device, run this over SSH, play a minute and quit:

```sh
BZLOG=/tmp/frames.txt /usr/share/APPLaunch/bin/brutalzero west
```

Each line is the tic, logic ms, drawing ms and the effects scale (1 is everything).

## Build

`./build.sh` needs Docker and writes `build/brutalzero_<version>_arm64.deb`. `./build.sh package` reuses the engine.
`./test.sh` installs the package in a clean Debian box and starts each game.

## Licences

For your own device only. BDLite and Brutal Doom have no licence, and Area 51 may not be used as a base for other
maps, so don't put the package in a store. The map WADs are unmodified and ship with their text files. LZDoom is
GPL-3.0 (`engine/brutalzero.patch` holds the changes) and Freedoom is BSD-3-Clause.
