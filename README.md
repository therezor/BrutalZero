# Brutal Doom for the CardputerZero

Brutal Doom made to fit the M5Stack CardputerZero: soldiers, tanks and gore in the streets of Los Angeles, at 30 fps on
a 320x170 screen, played with two thumbs.

It is [BDLite](https://github.com/davidxn/BDLite) 1.2 with the story of Extermination Day by Sergeant Mark IV and guns
from [Project Brutality](https://github.com/pa1nki113r/Project_Brutality), on a tuned LZDoom 3.88b.

| | |
|---|---|
| ![A fight in a street with the super shotgun](docs/pictures/street.png) | ![A motorcycle leaning into a curve](docs/pictures/motorcycle.png) |
| Downtown Assault, super shotgun | The motorcycle at 95 km/h |
| ![The view out of a tank as its cannon fires](docs/pictures/tank.png) | ![The cockpit of the walker, with a marine's subtitle](docs/pictures/walker.png) |
| The tank | The walker, and a marine who talks to you |
| ![The gate of Hell between ruined houses](docs/pictures/gate.png) | ![The main menu](docs/pictures/menu.png) |
| Eye of the Storm, rocket launcher | The menu |

- **16 levels** of Extermination Day in three episodes, with a story you walk forward through.
- **People more than monsters**: nine out of ten enemies are soldiers.
- **26 guns** that look and sound like one set.
- **A motorcycle, a tank and a walker** to drive.
- **Co-op and deathmatch** over Wi-Fi, for two to four CardputerZeros.
- **Made for the small screen**: bright enemies, large letters, an arrow to your next goal.
- **Short waits**: 5 to 6 s to the menu, 0.5 to 5 s for a level, always with a moving bar.

## Install

There are two packages with the same engine, guns and rules. They can play with each other.

### From the app store: BrutalZero

It holds the engine, the code of this repository and Freedoom, because the mods may not be passed on (see
[Licences](#licences)). On the first start it fetches BDLite and the guns from their makers' pages on GitHub and prepares
them on the device: 55 MB, about 4 minutes, once.

It then plays the 32 levels of Freedoom. For Extermination Day, the levels this game was made for:

1. Get `EDAY_VANILLA.17.zip` (the version for other mods) from its page on ModDB and put it into `~/Downloads` on the
   CardputerZero.
2. Open the game again. It finds the file and prepares the levels, which takes about 5 minutes, once.

It needs Wi-Fi for the first start and 900 MB of free space. Should it stop half-way, it goes on from there next time.

### Built on your computer: Brutal Doom

This package has everything in it, for your own device only. You need [Docker](https://www.docker.com) and about
15 minutes the first time:

1. Leave `EDAY_VANILLA.17.zip` in `~/Downloads` on your computer. The build fetches everything else.
2. Build the package and copy it to the CardputerZero:

   ```sh
   ./build.sh
   scp build/brutalzero_0.6.0_arm64.deb <user>@<cardputerzero>:
   ```

3. Install it there, and open **Brutal Doom** in the launcher:

   ```sh
   sudo apt install ./brutalzero_0.6.0_arm64.deb
   ```

Both are called `brutalzero`, so one takes the other's place. Saves and settings stay.

It needs Debian 13 for arm64, as on the CardputerZero. `sudo apt remove brutalzero` takes it off again.

Saves and settings are in `~/.local/share/brutalzero` and stay there. Two files you can put into that folder change the game:

- `doom2.wad`: your own Doom II data, used in place of Freedoom.
- `mod.pk3`: another build of the mod, used in place of BDLite.

## Controls

The left thumb moves, the right thumb does the rest from the keys around Space.

| Move and look | Key | Fight | Key |
|---|---|---|---|
| Forward, back | **F / X** | Fire | **Space** |
| Turn | **Z / C** | Jump | **M** |
| Strafe | **D / G** | Kick | **N** |
| Turn around | **Backspace** | Throw a grenade | **B** |
| Open, use, get in | **Enter** | Reload | **J** |
| Map | **Tab** | Guns, by kind | **1** to **7** |
| Menu | **Esc** | Next, previous gun | **K / H** |
| Pause | **P** | Back to the last gun | **L** |
| Save, load | **9, 0** | | |

E, R, V and Q / T still open, reload, kick and change guns, for the left thumb.

- **Aiming**: a tap turns 2 degrees, for somebody far away. Holding the key builds up to full speed in a third of a
  second, and stays slower while you fire. The game aims up and down for you.
- You always run.
- **Map**: it opens on what is around you, and you can walk on. **L / K** zoom it, **J** shows the whole level.
- F, X, Z, C and Space also work in the menus. The Fn arrows move and strafe.
- Easy and Normal cut the damage you take to 40 % and 70 %.

### Vehicles

**E** or **Enter** next to one gets you in or out. People in front get run over. The enemy has tanks as well.

| | Drive | Space | N | M |
|---|---|---|---|---|
| **Motorcycle** | **F** gas, **X** brake, **Z C** lean into the curve | Slide round a corner | | |
| **Tank** | **F X** drive, **Z C** turn the turret; the tracks follow | Cannon | Machine gun | |
| **Walker** | **F X** walk, **Z C** turn | Guns | Rockets | Jump, onto somebody if you like |

The motorcycle has four gears and no gun: 118 km/h is the weapon. Walls and bodies cost speed, and in water it does
40 km/h at most.

## Levels

| Episode | Levels | Setting |
|---|---|---|
| **Extermination Day** | Return to Earth, Roadblocks, Warzone, Dead Streets, Final Destination, Downtown Assault, Eye of the Storm, The Counter-Offensive | An air base in the desert, blocked roads, Los Angeles by night, the underground, the gate of Hell |
| **How it began: Mars** | 7 levels | Hangar, laboratories, a power plant |
| **Castle Wolfenstein** | 1 level | Stone rooms, human enemies only |

- Levels with three keys and long ways back were left out. Marines and their captain talk to you in subtitles, each
  level opens with your task, and an arrow points to the next key, boss or way out.
- Every level was looked at from 50 places on the device. The ones under 30 fps were left out.
- Haze hides the far end of a street, and enemies too far away to make out neither notice you nor shoot.
- Nobody appears behind you: soldiers the pack teleports in later stand on the level from the start.

## Multiplayer

Two to four CardputerZeros on the same Wi-Fi play together: the story as a team, or against each other.

![A friend in the tank, with health and direction at the edge of the screen](docs/pictures/coop.png)

1. One of you picks **Multiplayer > Host co-op** or **Host deathmatch** in the main menu, after choosing the level there.
2. The others pick **Join a game**. The host is found without typing an address.
3. The host presses **Enter** as soon as everybody is in. With four players it starts by itself.

- **Co-op** has all 16 levels. Weapons on the map stay for everybody, and you can't hurt each other. Whoever falls gets up
  again on the same spot with **E**. The edge of the screen shows each friend's health and where they are.
- **Deathmatch** has seven levels, without soldiers and demons. The first to reach the chosen number of frags wins, and a
  new round starts on the same level.
- **Your name** and **your colour** are in the same menu. **Leave the game** is there as well.
- A game can't be joined once it has started. If the host leaves a game of three or four, it ends for all.
- Everybody needs the same version of the game, the same levels (Extermination Day or Freedoom), and the same `doom2.wad` or `mod.pk3` if you use your own.
- If the Wi-Fi keeps boards from seeing each other, as guest networks often do, open the console on the guest with `` ` ``
  and type `bz_join` and the address that the host's screen shows.

## Weapons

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

- Where a map has a weapon you find a gun you don't own yet.
- Soldiers drop assault rifles and the castle's guards MP40s, about one in three. One in nine drops a hand grenade.
  You start with three and can carry six.
- The freezer turns people to ice that shatters. The railgun goes through everyone in line.

## Settings

Open the console with the `` ` `` key and type, for example, `bz_arrow 0`. The game remembers it.

| Setting | What it does |
|---|---|
| `bz_arrow 0` | Hides the arrow to your next goal |
| `bz_company 0` | No extra soldiers where the start of a level is deserted |
| `bz_easeturn 0` | Doom's own two turning speeds |
| `bz_sight 900` | How far enemies see you, in units; 0 is Doom's own rule |
| `r_monsterlight 40` | How much brighter than the room living enemies are; 0 is Doom's own light |
| `r_fxtarget 24` | Milliseconds a picture may take before blood and smoke get less |

## For developers

| Folder | Holds |
|---|---|
| `engine` | The changes to LZDoom as one patch, and its build |
| `mod` | Rules, levels, story (`STORY`), vehicles (`VEHICLES`), menus |
| `mod-freedoom` | Levels and menus for as long as Extermination Day is not there |
| `tools` | Scripts that cut, convert and pack the downloaded data. A gun is one entry in `gun_table.py` |
| `tools/setup` | The first start of the store's package, which runs the same scripts on the device |
| `packaging` | Start script, settings and package descriptions |
| `store` | Icon and pictures for the app store; `app-builder.json` is the entry |

- `./build.sh package` builds both packages again without the engine: `build/*.deb` with everything in it, `build/store/*.deb`
  for the store.
- `./test.sh` installs it in a clean Debian box, starts every level, fires every gun, drives every vehicle, and reads
  back what the panel shows from start-up through the menu into a new game. It also plays network games of three and four
  and compares every tic. A third box goes through the first start of the store's package, and makes sure that nothing of
  the mods is in it.
- [docs/ENGINE.md](docs/ENGINE.md) tells how the game got fast enough, how to measure it, and what was changed in the
  renderer.

## Licences

**This repository** is under the GPL-3.0 (see [LICENSE](LICENSE)), like LZDoom, which `engine/brutalzero.patch` changes:
the scripts, the rules and levels' settings in `mod`, and the patch. Copyright (C) 2026-2027 therezor. Two things in it are
apart from that:

- The four short sounds in `mod/sounds` are cut from recordings that are free for all (CC0); `mod/SNDINFO.ride` names them.
- The pictures in `docs/pictures` and `store` are screenshots and show art of the mods below.

**The package for the store** may be passed on: it holds LZDoom with the patch, this repository's code and Freedoom.
`packaging/copyright` lists them.

**The package with everything in it** is for your own device only. BDLite, Brutal Doom, Project Brutality and Extermination Day (by
Sergeant Mark IV) have no licence that allows passing them on, so don't publish the package or put it in a store. None of
their files are in this repository. Freedoom is BSD-3-Clause.
