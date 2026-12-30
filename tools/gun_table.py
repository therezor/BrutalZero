"""The guns: all of them are Project Brutality's, so they look like one set. The pictures and sounds are its own, the
way they shoot is written here, for BDLite's enemies and ammunition. make_guns.py turns this table into the game's code.

An animation is a line of these, played from left to right:
  DEGG.EDCB     frames E, D, C and B of the picture DEGG, one tic (1/35 s) each
  D5GB.A-O/2:2  every second frame from A to O, two tics each (J-B runs backwards; frames that do not exist are skipped)
  X.A+Y.B|C     frame A with the muzzle flash Y drawn into it, B or C by chance
  X.A-D&Y       each frame with the frame of the same letter of Y, a faint glow, drawn into it
  <SOUND>       a sound, by its file name        !  the shot        ~  start again if the trigger is still held
  %Actor        throw something out of the gun   {...}  a line of DECORATE as it is
"""
COMMIT = "0ce1a6efee2a39b01d2d7fb7abe500e4e66db308"
REPO = "https://github.com/pa1nki113r/Project_Brutality.git"

def bullets(wide, high, count, damage, puff="HitPuff", tracer="Tracer"):
    trail = "A" * min(count, 5)
    return [f'A_FireBullets({wide}, {high}, {count}, {damage}, "{puff}")', f'{trail}: A_FireCustomMissile("{tracer}", random(-{int(wide)}, {int(wide)}), 0, 0, -12, 0, random(-{int(high)}, {int(high)}))']
def missile(name, height=0): return [f'A_FireCustomMissile("{name}", 0, 0, 0, {height})']
CASE = ['A_SpawnItemEx("BulletCasing", 17, 3, 35, 0, random(3, 6), random(3, 7))']
def beam(damage, side, core, spiral="00 00 00", tics=14, sparse=4):
    # It starts at the barrel. A beam from the middle of the screen would run straight away from the eye, out of sight.
    return f'A_RailAttack({damage}, {side}, 0, "{spiral}", "{core}", RGF_SILENT | RGF_FULLBRIGHT, 0, "HitPuff", 0, 0, 0, {tics}, {sparse}, 0, "none", -9)'
SHELL = '{TNT1 A 0 A_SpawnItemEx("ShotgunCasing", 14, -2, 40, 0, random(2, 4), random(2, 4))}'
QUAKE = ['A_FireCustomMissile("PlayerQuakeSmall", 0, 0, 0, 0)']

# key: which number brings it up. ammo, mag: what it takes and how much fits in (no mag: straight from the pocket).
# gives: ammunition that comes with it. uses: per shot. kick: how far the view jumps. instead: BDLite's gun it replaces.
GUNS = [
 dict(id="Pistol", key=2, name="pistol", ammo="RifleAmmo", mag=15, spawn="D4E0.Z", kick=1,
      draw="<PISTOL_U> DEGG.EDCB", idle="DEGG.A", sound="2XPFIRE1", shot=bullets(1, 1, 1, 14) + CASE,
      fire="! DEGF.A+DEGM.A|C|D|H DEGF.DBD DEGG.A:3 ~",
      reload="D5GB.A-H/2:2 <PSRLOUT> %EmptyClip D5GB.I-O/2:2 D5GB.P-U/2:2 <PSRLIN> D5GB.V-Y D5GB.Z D5GC.AB"),
 dict(id="Revolver", key=2, name="revolver", ammo="RifleAmmo", mag=6, gives=12, spawn="RVIC.A", kick=3,
      draw="<REVOUP> R1V1.ABCD", idle="R1V1.E", sound="REVOFR1", shot=bullets(0.5, 0.5, 1, 38),
      fire="! R4V1.A+R4VM.A R4V1.B+R4VM.B R4V1.C-H R1V1.E:4 ~",
      reload="R6V1.A-D <REVOOPEN> R6V1.E-I:2 R6V1.J-T/2:2 <REVOLOAD> R6V1.U-Z/2:2 R6V2.A-E/2:2 <CYLNSPIN> R6V2.F-I:2 <REVOCLS> R6V2.J-L"),
 dict(id="Deagle", key=2, name="Desert Eagle", ammo="RifleAmmo", mag=8, gives=16, spawn="D4E0.Z", big=1.25, kick=2.5,
      draw="<DEAGEQ1> D4E0.ABCD", idle="D4E0.E", sound="deagf1", shot=bullets(1, 1, 1, 28) + CASE,
      fire="! D2E0.A+D2EM.A D2E0.B+D2EM.B D2E0.C-G D4E0.E:2 ~",
      reload="D0E0.A-N/2:2 <DEAGOUT> %EmptyClip D0E0.O-X/2:2 <DEAGIN> D0E0.Y-Z D0E1.A-H/2:2 D0E1.I-L"),
 dict(id="Smg", key=2, name="UAC submachine gun", ammo="RifleAmmo", mag=40, gives=20, spawn="ATFL.A", kick=0.4,
      draw="<DSRAIEQ> A1F1.ABCD", idle="A1F1.E", sound="DSRAIFR1", shot=bullets(2.5, 2, 1, 8) + CASE,
      fire="! A1F1.F+A1FM.F|I|J|K|L A1F1.GH ~ A1F1.E:2",
      reload="A1F4.A-G <DSRAIFOU> %EmptyClip A1F4.H-T/2:2 A4F1.G-N/2:2 <DSRAIFIN> A4F1.O-R:2 <smg_lower> A1F5.H-L"),
 dict(id="Mp40", key=2, name="MP40", ammo="RifleAmmo", mag=32, gives=20, spawn="AMP4.A", kick=0.5,
      draw="<MP40SELE> MPSE.ABCD", idle="MPSE.E", sound="MP40FIRE", shot=bullets(2, 1.5, 1, 10) + CASE,
      fire="! MPFI.A+MPFI.E|G|H|J MPFI.BC MPFI.D ~ MPSE.E",
      reload="MPR1.A-D MPR1.I-M <MP40CLR> %EmptyClip MPR1.N-Z/3:3 MPR2.A-E/2:2 <MP40CLI> MPR2.F-Z/4:3 MPR3.A-G"),

 dict(id="Shotgun", key=3, name="shotgun", instead="BdShotgun", ammo="Shell", mag=8, gives=4, spawn="SHTC.A", kick=5,
      draw="<SGSPEC2> SH0D.ABCD", idle="SH0G.A", sound="3AWFIRE1", shot=bullets(3.6, 3.6, 9, 7, "ShotgunPuff"),
      fire="! SH0F.A+SH10.B|D|F SH0F.B+SH10.A|C|E SH0F.CGFED <STGNMVMP> SHSP.ABC " + SHELL + " SHSP.CBA <STGNPUMP> SH0F.GFEDC ~",
      begin="SH0G.B-J", each="SSHR.ABC <SHTLOAD1> SSHR.DEFG", end="SH0G.J-B"),
 dict(id="AutoShotgun", key=3, name="auto shotgun", ammo="Shell", mag=12, gives=8, spawn="A9SC.A", kick=3,
      draw="<ASGRSP1> AG51.DCBA", idle="AG10.H", sound="A4SGFIR1", shot=bullets(5.8, 4, 8, 6, "ShotgunPuff"),
      fire="! AG20.AB " + SHELL + " AG20.C-I ~",
      begin="AG30.A-L", each="AG30.MN <ASGIN> AG30.OPQ", end="AG30.L-A"),
 dict(id="SuperShotgun", key=3, name="super shotgun", instead="BdSuperShotgun", ammo="Shell", mag=2, uses=2, gives=6, spawn="SGN3.A", kick=8, again=1,
      draw="<SSGOPEN2> SG1S.DCBA", idle="SHT3.A", sound="SSHFIRE0", shot=bullets(11, 6, 20, 7, "ShotgunPuff") + QUAKE,
      fire="! SHO9.A+SH2M.A SHO9.B+SH2M.B SHO8.C-M",
      reload="SG10.A-G <SSGOPEN> " + SHELL + SHELL.replace("{", " {") + " SG10.H-N/2:2 SG10.O-T/2:2 <SSGINS1> SG10.U-Z/2:2 SG11.C-F <CLIPINQS> SG11.G-O/2:2 SG11.P-T"),
 dict(id="QuadShotgun", key=3, name="quad shotgun", ammo="Shell", mag=4, uses=4, gives=8, spawn="QSPG.A", kick=12, again=1,
      draw="<CLIPINSS> QSGS.DCBA", idle="QSSG.A", sound="QSGFIRE1", shot=bullets(13, 7, 40, 7, "ShotgunPuff") + ['A_FireCustomMissile("PlayerQuakeLarge", 0, 0, 0, 0)', "A_Recoil(4)"],
      fire="! QSF4.A+QSFM.A QSF4.B+QSFM.B QSF4.CDE QSF4.F-O/3:2 QSF4.PQR",
      reload="QSSG.C-F QSSG.I-Q/2:2 <QSGOPN> QSSG.R-U QSSG.V-Z/2:2 QSS1.BCDE:2 <QSGIN> QSS1.FHJ:2 QRS2.KLMN:2 <QSLOADS1> QRS2.O-V/2:2 QSS1.OPQ <QSGCLSE> QSS1.R-Z/2:2 QSS2.ABCD"),

 dict(id="Rifle", key=4, name="assault rifle", instead="BdRifle", ammo="RifleAmmo", mag=30, gives=10, spawn="HIFL.A", kick=0.7,
      draw="<RIFCL_UP> R0F6.ABCD", idle="R0F6.E", sound="arf4", shot=bullets(1, 1, 1, 12) + CASE,
      fire="! R0F8.A+MZ02.B|E|H|J|L R0F8.BCD ~ R0F6.E",
      reload="R2F0.D-L <DMR_MAGOUT> R2F0.M-T/2:2 %EmptyClip R2F0.U-Z/2:2 R2F1.A-D/2:2 <DMR_MAGIN> R2F1.E-O/3:2 <DMR_MAGSLAP> R2F1.P-W/2:2 R2F1.XYZ R2F2.A-G/2"),
 dict(id="Carbine", key=4, name="carbine", ammo="RifleAmmo", mag=36, gives=20, spawn="CB00.Z", kick=0.6,
      draw="<RFMAGUP> 4A1S.ABCD", idle="4AFG.A", sound="4BFLFIR1", shot=bullets(1.5, 1.2, 1, 10) + CASE,
      fire="! 4AFF.A+4AFM.B|D|F 4AFF.BC ~ 4AFG.A:2",
      reload="4A20.A-G <CBMGOUT> 4A20.I-O/2:2 %EmptyClip 4A20.P-W/2:2 <CBMGINN> 4A20.X-Z:2 4A20.O-I/2:2 <RFLMSLP> 4A20.G:3 4A20.F-A"),
 dict(id="Lmg", key=4, name="light machine gun", ammo="RifleAmmo", mag=100, gives=50, spawn="LMPI.A", kick=0.5,
      draw="<LMGUP> LSB7.ABCD", idle="LSB7.E", sound="LFIRE", shot=bullets(3, 2, 1, 11, "MachineGunBulletPuff", "MinigunTracer") + CASE,
      fire="! LMGF.A+LBMZ.A|C|E|F LMGF.BC ~ LMGF.D",
      reload="<LLIDOP> LLBU.A-H/2:2 LLBU.I-L:2 <LMGOUT> %EmptyClip LLBU.M-Q:3 <LMG_IN2> LBM2.A-D:3 LLBU.R-T:2 <LLIDCL> LLBU.UV:3 LLBU.G-A/2:2"),
 dict(id="Mg42", key=4, name="MG42", ammo="RifleAmmo", uses=2, gives=60, spawn="HBUS.D", kick=0.6,
      draw="<MG42SLCT> MGSE.FDCB", idle="MG1R.A", sound="MG42FIR1", shot=bullets(4, 3, 2, 10, "MachineGunBulletPuff", "MinigunTracer") + CASE,
      fire="! MGFI.A+MGMZ.A|C|D MGFI.B+MGMZ.B|E MGFI.C ~ MGFI.D"),
 dict(id="Minigun", key=4, name="minigun", instead="BdMinigun", ammo="RifleAmmo", gives=40, spawn="8GUN.A", kick=0.35,
      draw="<MGRSPC1> MG04.ABCD", idle="CHAG.A", sound="CHGNSHOT", shot=bullets(5, 3.5, 1, 10, "MachineGunBulletPuff", "MinigunTracer") + CASE,
      fire="<CG_WINDU> CHAG.A-H", hold="! CHAF.A+MZ14.A|B CHAF.B ! CHAF.C+MZ14.C|D CHAF.D ! CHAF.E+MZ14.A|B CHAF.F ! CHAF.G+MZ14.C|D CHAF.H ~ <CHAINSTO> CHAG.A-H CHAG.A-H:2"),
 dict(id="Nailgun", key=4, name="nailgun", ammo="RifleAmmo", mag=60, gives=30, spawn="NLMG.F", kick=0.3,
      draw="<NLGNS01> N1N0.ABC", idle="N1N0.D", sound="Nailfr1", shot=missile("BZ_Nail"),
      fire="! N9N0.AB ! N9N0.DE ~ <NLGNSF2> N2N0.JKL",
      reload="<8HAINAMO> N3N0.D-Z/4:2 <NLGNS05> N3N1.A-H/2:2 %EmptyClip N3N1.I-U/4:2 <NLGNS09> N3N1.V-Z/2:2 N3N2.A-Z/5:2 <NLGNS07> N3N3.A-H/2:2"),

 dict(id="RocketLauncher", key=5, name="rocket launcher", instead="BdRocketLauncher", ammo="RocketAmmo", mag=6, gives=2, spawn="RKTL.Z", kick=4,
      draw="<RLANDRAW> RL03.ABCD", idle="RL03.E", sound="RLSHOT2", shot=missile("BdRocket", -8) + QUAKE,
      fire="! RL06.A+RL99.B RL06.B+RL99.C RL06.C-K/2 <RLCYCLE2> RL06.L-Z/2:2 ~",
      reload="<RL_Handling> RL19.A-L/2:2 <RL_MagPop> RL19.P-Z/2:2 RL20.A-J/3:2 <RL_MagPlace> RL20.K-S/2:2 RL20.T-Z/3:2 <RL_Handling> RL21.A-I"),
 dict(id="GrenadeLauncher", key=5, name="grenade launcher", ammo="RocketAmmo", mag=6, gives=4, spawn="SGL0.Z", kick=3,
      draw="<SGLRSP1> SL02.ABCD", idle="SL02.E", sound="SGLFIRE", shot=missile("BZ_LaunchedGrenade"),
      fire="! SL60.ABC SL60.D-Q/2 <SGLCYCL> SL60.R-X SL02.E:2 ~",
      reload="SL03.A-F <5OCKLOAD> SL03.G-Z/3:2 SL04.A-G/3:2 <SGLINC1> SL04.H-V/3:2 SL04.W-Z/2:2 <5OCKSLAP> SL05.A-F/2:2 SL05.G-L"),

 dict(id="Plasma", key=6, name="plasma rifle", instead="BdPlasmaGun", ammo="PlasmaAmmo", mag=50, gives=20, spawn="PL4S.A", kick=0.3,
      draw="<7LSPICK> PLSD.ABCD", idle="4LSG.B-I:2", sound="PLSM9", shot=missile("PlasmaBall"),
      fire="! P1SF.A+P1SF.D|E|F|G P1SF.BC ~ <PLSCOOL> P1SG.BCD P1SG.E:9 P1SG.DCB",
      reload="P1R0.A-J/2:2 <CELLOUT> %EmptyCell P1R0.K-Q/2:3 <CELLIN> P1R0.R-Z/2:2 P1R1.A-D"),
 dict(id="M2Plasma", key=6, name="M2 plasma rifle", ammo="PlasmaAmmo", mag=60, uses=2, gives=40, spawn="M2PR.A", kick=0.8,
      draw="<PLSDRAW> M230.BCDE", idle="M210.A-I:2", sound="PLSM21", shot=missile("BZ_HeavyPlasma"),
      fire="! M211.A-E ~",
      reload="<PLSM2RL> M220.A-I %EmptyCell M220.J-P/2:2 M220.Q-Z/2:2 <CLKICKIN> M221.A-H"),
 dict(id="Freezer", key=6, name="freezer", ammo="PlasmaAmmo", mag=40, gives=40, spawn="FRPK.A", kick=0.8,
      draw="<FRZRRS1> FR03.ABC", idle="FR03.D-M/2:3", sound="FZR_MISSILE1", shot=missile("BZ_IceMissile"),
      fire="! FR10.ABCDEF ~ FR10.GHI",
      reload="<FRZRRL1> FR04.A-Z/3:2 %EmptyCell FR05.A-F/3:2 <FRZRRL2> FR05.G-Z/3:2 FR06.B-I/2:2 FR06.J-N"),
 dict(id="Railgun", key=6, name="railgun", ammo="PlasmaAmmo", uses=10, gives=40, spawn="SRCG.A", kick=3,
      draw="<Railgun_Inspect_1> R008.ABC", idle="R008.D", sound="RAILGF1", extra="DamageType Blast",
      shot=[beam(200, 0, "e0 f0 ff", spiral="40 a0 ff"), beam(0, -11, "40 a0 ff", tics=9, sparse=1), beam(0, 11, "40 a0 ff", tics=9, sparse=1)] + QUAKE,
      fire="! R026.AB R026.C-F R026.H-P/2:2 <RAILCOOL> R026.Q-Z:2 ~"),

 dict(id="Bfg", key=7, name="BFG 9000", instead="BdBFG", ammo="PlasmaAmmo", uses=40, gives=40, spawn="097G.A", kick=6,
      draw="<BFGPICK> 010G.ABCD", idle="011G.A-Z/3:3", sound="BFGFire1", shot=missile("BFGBall") + ['A_FireCustomMissile("PlayerQuakeLarge", 0, 0, 0, 0)'],
      fire="<BFGChargeStart2> 014G.A-Z/3&014M:2 015G.A-H/2&015M:2 ! 015G.I-K&015M 015G.L-T/2:2 ~"),
 dict(id="Flamer", key=7, name="flamethrower", ammo="PlasmaAmmo", gives=60, spawn="FSPW.A", kick=0,
      draw="<FT_Select1> FLS2.ABCD", idle="FRR2.ABC:3", shot=missile("BZ_Flame", -4),
      fire='<FLAMER_START> FRR2.D {TNT1 A 0 A_PlaySound("pb/flamer_loop", CHAN_6, 1.0, true)}',
      hold="! FLF1.AB {TNT1 A 0 A_FireCustomMissile(\"BZ_Flame\", random(-3, 3), 0, 0, -4)} FLF1.CD ~ {TNT1 A 0 A_StopSound(CHAN_6)} <FLAMER_BLAST> F1B1.D-H", loops="CHAN_6"),
 dict(id="DemonTech", key=7, name="demon rifle", ammo="PlasmaAmmo", uses=3, gives=60, spawn="HRPU.A", kick=1,
      draw="<HRRDY> D2T0.ABCD", idle="D5T0.A-M/2:4", sound="HRFRE", shot=missile("BZ_HellBolt"),
      fire="! D3T0.A+D3T2.A|D|G D3T0.B+D3T2.C|F|I D3T0.CDD ~ <HRRSPT1> D3T0.E-S"),
 dict(id="Unmaker", key=7, name="Unmaker", ammo="PlasmaAmmo", uses=2, gives=60, spawn="UNHD.A", kick=0,
      draw="<UNMUP> UNHK.DCBA", idle="UNHG.A-R/2:3", extra="DamageType Explosive",
      shot=['A_FireCustomMissile("BZ_UnmakerBolt", 0, 0, -11, -4)', 'A_FireCustomMissile("BZ_UnmakerBolt", 0, 0, 11, -4)'],
      fire='<UNMCHG> UNHF.A-R/2 {TNT1 A 0 A_PlaySound("pb/unmlop", CHAN_6, 1.0, true)}',
      hold="! UNHR.A+UNFL.A|B|C|D UNHR.B+UNFL.E|F|G UNHR.C+UNFL.H|I|J ~ {TNT1 A 0 A_StopSound(CHAN_6)} <UNMSTO> UNHF.DCBA:2", loops="CHAN_6"),

 dict(id="Chainsaw", key=1, name="chainsaw", instead="BdChainsaw", spawn="CS4W.A", extra='+WEAPON.MELEEWEAPON\n\t+WEAPON.AXEBLOOD', loops="CHAN_WEAPON",
      draw="SAWS.WXYZ <DSSAWZIP> SAWS.A-J <CSAWDRAW> SAWS.K", down="S4WG.A", idle="<CSAWREDY> S4WG.A-H",
      fire='<CSAWSTRT> CSA1.A-D {TNT1 A 0 A_PlaySound("pb/csawful", CHAN_WEAPON, 1.0, true)}',
      hold='{TNT1 A 0 A_AlertMonsters} {TNT1 A 0 A_Saw("pb/csawful", "weapons/chainsaw/cut", 5, "SSawPuff")} CSA1.EF {TNT1 A 0 A_Saw("", "", 5, "SSawPuff")} CSA1.GF ~ {TNT1 A 0 A_StopSound(CHAN_WEAPON)} <CSAWSTOP> CSA1.DCBA'),
]

# What flies out of them: the game's name for the picture, and Project Brutality's
FLYING = {"PBNL": "NLPJ", "PBIC": "FRPJ", "PBGR": "GRNP", "PBHB": "PBAL", "PBHP": "DB20"}
ONLY = {"PBAL": "LM", "FRPJ": "ABC", "DB20": "ADGJNQTW", "NLPJ": "A"}
