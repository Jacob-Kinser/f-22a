# Bugs

As of 10 December 2026. None of the fixes have been flown in DCS yet.

Numbers like #22 are issues and pull requests on [grinnellidesigns/f-22a](https://github.com/grinnellidesigns/f-22a/issues).

## Fixed: check these in DCS

Most important first. "FM" ones need the new `f22.dll`.

| | What was wrong | What to check |
|---|---|---|
| FM | **Fuel weighed nothing**, and the jet got *heavier* as it burned (#22) | Full fuel feels clearly heavier than 10%. If it's the other way round, `ed_fm_change_mass` has the sign wrong. From outside, the main wheels don't sink into the ground when parked with full fuel. |
| FM, Lua | **The gear key** (#16, #30) never moved the cockpit handle. It did nothing at all below 100 knots, or when lowering the gear above 275, and at 120 knots it folded the gear on the runway | Every press moves the handle, even parked. Raised early, the gear comes up by itself after takeoff; lowered too fast, it comes down at 275. If the handle flickers or won't move, the F-15C's avionics are fighting us for argument 83: try flipping `ED_FM_FC3_GEAR_HANDLE_POS`. |
| FM, Lua | **HUD gear symbol, flap and speed brake lights** didn't follow the jet (#19, #30) | All of them match it. If one is backwards, flip its `ED_FM_FC3_*_HANDLE_POS` value. |
| FM | **Refuelling** added up to ten times what the tanker gave | It takes longer than before, and stops at full. |
| FM | **Wing tanks:** burned fuel came back whenever something dropped off; dropped tanks kept their fuel; the next jet inherited them | Burn some, fire a missile: the total doesn't jump. Jettison: their fuel goes too. |
| FM | **The jet thought it was on the ground** below 50 m, or much higher over a high airfield. That limits thrust, turns vectoring off and trims nose-up | Landing at Nellis doesn't push the nose up, and steering works there. |
| Lua | **A cockpit script crashed on every spawn** and worked the refuelling door (found by DarkWanderer, #38) | No "stack overflow" in `dcs.log`. The door is shut at spawn. |
| Lua | **The wheel brake key (W)** was cancelled every frame; the left-only and right-only keys stuck on | Each one brakes while held and lets go after. |
| Lua | **Radar scan zone** keys and buttons were cancelled every frame (#23, #31) | They move the scan zone in flight. On the ground, radar buttons are blocked on purpose. |
| FM | **Roll and rudder trim** did nothing (#12) | They trim, gently. Trim reset clears them. |
| FM, Lua | **No fuel flow** after a cold start (#37) or with unlimited fuel | The engine page shows it. |
| Lua | **Letting go of weapon release could fire** if you'd armed with it held | It doesn't. |
| Lua | **Warning lights on a hot start:** false hydraulics and master caution | None. |
| Lua | **Night mode** blacked out the screens once the knob was turned down | They dim instead. |
| Lua | **The AIM-120D-3 and AIM-260 lose their target when fired in TWS** (#24, #5). Those two and the MAKO had two seeker numbers at 140, where DCS's own AIM-120C and this mod's C-7 and C-8 have 15 and 30. They now have 15 and 30. **A best guess, not a proven cause** | In TWS, fire a C-8 and a D-3 at the same distant target. Both should be guided the same way. If the C-8 fails too, the seeker wasn't it: try DCS's own AIM-120C, which the jet also carries. If only that one works, the F-15C's avionics don't guide missiles they don't know. |
| Lua | **MAKOs were credited with kills after visibly missing** (#15). Its fuse went off 30 m from the target and its warhead was given the weight of the whole missile. Both are now the AIM-260's: 18 m and 30 kg | A MAKO that passes well clear doesn't kill. The report came from a server, so lag may be part of it. |

Smaller ones:

- FM: g read wrong when banked or inverted, so the limiter did too. Sideslip at high angle of attack pushed the jet forward on one side. Air starts began near idle thrust. Wind counted as ground speed. Repair didn't fix wings or engines. Losing the right wing and both engines, or the left wing and the tail, didn't count as destroyed. Brakes, flaps and slats carried over to the next flight.
- Lua: the left bay could open on the ground. The ICP's STPT key and the RWR mode key did nothing. The vertical speed readout on the ADI page was blank. "EJECT!!!" showed on screen. The map page asked for a texture that doesn't exist. The left and right gear lights followed the nose gear.
- Loadouts: the double AIM-9X launcher was missing from one pylon. One ready-made loadout used pods that don't exist.
- Builds: GitHub's build machines moved to Visual Studio 2026 in June 2026 and the build asks for 2022, so releases probably couldn't be built. Earlier ones were unoptimized. The fix hasn't been run on GitHub yet.

## Added: displays on other screens

New on 10 December 2026; the mod had no way to do this. Each display asks the monitor setup chosen in DCS's options for a place to draw, by name:

| Display | Its own name | Also answers to |
|---|---|---|
| Left MFD | `F22A_LEFT_MFD` | `LEFT_MFCD` |
| Right MFD | `F22A_RIGHT_MFD` | `RIGHT_MFCD` |
| PMFD, the big one in the middle | `F22A_PMFD` | `CENTER_MFCD` |
| Centre MFD, below it | `F22A_CENTER_MFD` | |
| Left and right UFD | `F22A_LEFT_UFD`, `F22A_RIGHT_UFD` | |
| ICP | `F22A_ICP` | |

The shared names are the ones SimAppPro's `wwtMonitor.lua` has, and the ones the owner's own screen-setup tool writes. So the three WinWing screens should work with the setup already chosen.

What to check in DCS:

- The left MFD, the PMFD and the right MFD show on the three small screens, and still show in the cockpit.
- If nothing shows: the chosen setup has to define those names, and the patched `init.lua` files have to be the ones installed (OvGME puts the old ones back when it disables the mod). An error naming a display's `init.lua` in `dcs.log` means DCS's `ViewportHandling.lua` isn't what the stand-in assumes.
- If a picture is stretched, cut off, or the cockpit shows through it: note which display and page. The pages were drawn for the cockpit's own screens, and none has been seen on a screen of its own.
- To put the centre MFD on a screen, add `F22A_CENTER_MFD = { x = …, y = …, width = …, height = … }` to the setup by hand.

Not done: default bindings for a WinWing MFD's bezel buttons. The mod already lists every screen button in DCS's controls ("MFD Left OSB 1" and so on, 20 a screen), so they can be bound by hand.

## Reported by players, still broken

- **#33 Wheels sink into the ground**, always after an AI lands, sometimes when a player pulls hard on takeoff. Two suspects, both untested:
  - *AI:* `F-22A.lua` lines 78–81. The gear position and strokes changed when the flight model was added; the originals are in the comment just below. Try those.
  - *Player:* the struts probably compress further than the model shows. They start to move at 102.5 kN each, then push back with `1e8 × compression^3.5`, so full fuel compresses them 9 cm, and the model's struts only have 10 cm of travel. Try a higher `main_amortizer_spring_force_factor` in `FM/config.lua`.
- **#35** HSI course is wrong: 100° where the F-15C shows 82°.
- **#7** An airbase's F-22 stock is shared with its F-15Cs. Comes from borrowing the F-15C.
- **#9, #21, #25, #26** Can't spawn, or only the AI can fly it. Probably DCS hasn't loaded the F-15C. See "The mod" in [CLAUDE.md](CLAUDE.md).
- **#27, #28** The 1.4 GB download fails.

## Noticed, not fixed

Worth doing:

- **The autopilot probably does nothing.** The ICP sends DCS's autopilot commands, and the flight model ignores them. Commands 10500–10503 were set aside for one and never written.
- **The AI's engine power is wrong**, but not known which way. The thrust table in `F-22A.lua` (`SFM_Data`) is nearly the F-15C's: 212 kN in afterburner at rest, where the player's jet has 311. But `thrust_sum_max` and `thrust_sum_ab` come to 557 and 686 kN. On the F-15C the two agree.
- **No differential braking from pedals.** The axes only turn both brakes fully on or off.
- **Most damage has no effect.** Rudders, elevons and ailerons keep full power however badly they're hit, and mission editor failures do nothing.
- **APU sounds are probably silent:** `mount_vfs_sound_path` is commented out in `entry.lua`.
- **MAKO numbers are off.** The air-to-air one weighs 160 kg against 590 for the air-to-ground one, whose fuel (840 kg) weighs more than it does.

Minor:

- The refuelling door key (LCtrl+R) and cockpit switch can get out of step.
- Selecting the left or right bay turns the radar on or off.
- The PMFD loses track of the radar's real state.
- The heading shown is true, not magnetic.
- The nosewheel steering keys (562, 606) do nothing.
- The IRST sees further head-on than from behind.
- 360 countermeasures, but `SingleChargeTotal` is 240.
- `gbu32.png` is missing.

## Work by others

- **#38** (DarkWanderer): the spawn crash fix, with tests. Already in here.
- **#39** (DarkWanderer): gives the F-22 its own countermeasures, a first step away from needing the F-15C. Players would have to rebind those keys.
- **#40** (DarkWanderer): start armed on an air start.
- **jmontgome's fork:** tank drag and lower g limits (9.5 clean, 9.0 with tanks), plus fuel fixes like ours.
- **CTTillman1941's fork:** damage and drag changes. Not looked at.

## Looked at, and fine

Vortex effects sharing a buffer; `element_integrity` array bounds; wing side forces; MFD page switching; cockpit buttons firing twice; trigger arming; the `WoW` parameter; `FORMLIGHT_PNT` on the wrong device (it works through argument 714). `Engine_System.lua` sending power on/off twice on a hot start looks like a bug, but the two cancel out, so leave it.
