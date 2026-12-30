# Brutal Doom for the CardputerZero

[BDLite](https://github.com/davidxn/BDLite) 1.2 on a tuned LZDoom 3.88b, with fifteen levels of the Hell on Earth
Starter Pack, made to run at 30 fps or more on the M5Stack CardputerZero and to be readable on its 320x170 screen.

| Episode | Levels | Setting |
|---|---|---|
| **Los Angeles** | 6 | Streets, offices, a depot and a subway in a burning city |
| **Castle Wolfenstein** | 1 | Stone rooms, human enemies only |
| **Mars Base** | 8 | Hangar, laboratories, a power plant |

- **More people than monsters.** Demons become BDLite soldiers in about six of seven cases (`mod/DECORATE`).
- **Tight levels.** Each level was measured on the device; the ones with long open streets were left out.
- **Easy to see.** Living enemies are drawn brighter than the room (`r_monsterlight`), haze hides the far end of a
  street, and enemies further than 900 units away neither notice you nor shoot (`bz_sight`).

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

## Weapons

You start with a pistol. The rifle comes from the soldiers who carry it: about one in three drops it. Four more
were added to BDLite's own. Each lies beside a weapon of the map and shares its key and ammunition: press the
number again to switch between the two.

| Key | Weapon | What it is for |
|---|---|---|
| **2** | Pistol | What you start with. Exact, fifteen shots, rifle bullets |
| **2** | MP40 | Next to every shotgun. Faster than the rifle, less exact |
| **5** | Grenade launcher | Next to the rocket launcher. Lobs over cover, bursts on contact |
| **6** | Railgun | Next to the plasma gun. Goes through everyone in line, ten cells a shot |
| **7** | Flak cannon | Next to the super shotgun, cartridges next to shell boxes. BDLite has it but never hands it out |

## Install

```sh
sudo apt install ./brutalzero_0.2.2_arm64.deb
```

Saves and settings are in `~/.local/share/brutalzero`. Two files there change the game:

- `doom2.wad`: your own Doom II data, used in place of Freedoom.
- `mod.pk3`: another build of the mod, used in place of BDLite.

## Loading

| On the device | 0.1.0 | 0.2.2 |
|---|---|---|
| Start to menu | 6.6 s, black screen | 4 to 5 s, keys and a moving bar |
| Loading a level | 6 to 24 s | 1.1 to 1.8 s |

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
- **Cheaper effects** (mod): burning barrels smoke only when seen, tracers check for walls 16 to 64 times a tic
  instead of 128, and there is less smoke and airborne blood. Gibs leave half the trails.
- **Smaller art and sound** (`tools/slim_bdlite.py`): effect sprites at 64 pixels or less, sound at 22 kHz mono.
- **Profile-guided build** for the Cortex-A53, and four drawing threads.

Two LZDoom faults are fixed as well: a crash when FluidSynth music has no sound font, and a five-second limit
that could crash the game after the launcher had paused it.

To measure on the device, run this over SSH, play a minute and quit:

```sh
BZLOG=/tmp/frames.txt /usr/share/APPLaunch/bin/brutalzero
```

Each line is the tic, logic ms, drawing ms and the effects scale (1 is everything).

## Build

`./build.sh` needs Docker and writes `build/brutalzero_<version>_arm64.deb`. `./build.sh package` reuses the engine.
`./test.sh` installs the package in a clean Debian box, starts every level, and reads back what the panel shows from
start-up through the menu into a new game.

The repository holds no game data. The build downloads BDLite, the level pack and Freedoom, checks them against known
checksums and makes the package from them.

## The Gh0st SDK

The game brings its own engine, so it doesn't use the SDK's drawing or key handling; an SDK app is handed keys in a way
SDL can't read. It follows the SDK's rules for such apps instead: it finds the panel through `LV_LINUX_FBDEV_DEVICE`,
never grabs the keyboard, stops quickly when asked, writes only to its own folder in your home and declares every
library. `gh0st-app-check` from the SDK is run before a release.

## Licences

For your own device only. BDLite, Brutal Doom and the Hell on Earth Starter Pack (by Sergeant Mark IV) have no licence
that allows passing them on, so don't publish the package or put it in a store. LZDoom is GPL-3.0
(`engine/brutalzero.patch` holds the changes) and Freedoom is BSD-3-Clause.
