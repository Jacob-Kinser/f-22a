# Reference

## Cockpit

**Devices:** 1 avionics, 2 electrical, 3 engine, 4 weapon, 5 MFD, 6 PMFD, 7 ICP. (FCS is commented out.)

**Pylons:** 1 left side bay, 2 left wing, 3–5 main bay left (outside to inside), 6 centre (smoke, IRST), 7–9 main bay right (inside to outside), 10 right wing, 11 right side bay. Wing tanks go on 2 and 10; a full one is about 1,866 kg.

**Bay select:** 1 left, 2 centre, 3 right, 4 all.

**MFD pages:** 0 menu, 1 engine, 2 FCS, 3 fuel, 4 ADI, 5 bay, 6 checklist, 7 SMS (left) or RWR (right), 8 HSI.
**PMFD pages:** 0 menu, 1 radar, 2 map, 3 system, 4 config, 5 SFM. All radar buttons are blocked on the ground on purpose.

### Displays on other screens

Each display's `init.lua` ends with:

```lua
dofile(LockOn_Options.common_script_path.."ViewportHandling.lua")
try_find_assigned_viewport("F22A_PMFD", "CENTER_MFCD")   -- its own name, then a shared one (optional)
```

DCS's `ViewportHandling.lua` reads the monitor setup chosen in the options (`Config/MonitorSetup/<name>.lua`, Saved Games first, then the DCS install). If the setup has a table by either name (`{ x, y, width, height }`, in pixels from the corner of DCS's window), the display is drawn there as well as in the cockpit. Its own name wins. The names are listed in [bugs.md](bugs.md).

`dcs_mock.display(folder, setup_text)` runs one display's `init.lua` against a monitor setup and returns where it would draw. `tools/dcs_common/` holds stand-ins for the DCS files those scripts load. Its `ViewportHandling.lua` is written from memory of DCS's, not copied from it.

### Commands the mod defines

| Number | What |
|---|---|
| 10000–10004 | Bay select |
| 10005 | Dogfight mode |
| 10006, 10024 | Bay override in the air |
| 10007, 10008 | Master arm |
| 10009, 10010 | Battery |
| 10011–10014 | Generators: left (11, 12), right (13, 14) |
| 10015, 10016 | Air refuelling door |
| 10017, 10018 | Day/night |
| 10019, 10020 | Parking brake |
| 10021, 10022 | Trigger, first and second stage |
| 10025 | APU |
| 10026 | Weapon release; sent on press **and** on release |
| 10027 | UFD swap |
| 10028, 10029 | Engine cutoffs |
| 10038, 10039 | Wheel brakes on, off |
| 10041–10053 | ICP keys (10044 is STPT) |
| 10054, 10055 | Clipboards |
| 10056–10058 | Brake axes: left, right, both |
| 10061–10080, 10091–10110 | Left, right MFD buttons |
| 10111–10130, 10131–10150 | Centre MFD, PMFD buttons |
| 10151–10154 | Light knobs |
| 10500–10503 | Autopilot; declared, but nothing handles them |
| 10505–10512 | Light toggles; probably dead |

### DCS commands the mod uses

62, 389, 408 autopilot (attitude, altitude, cancel) · 68 gear · 73 speed brake · 74, 75 wheel brakes on, off · 82 jettison weapons · 83 eject · 84, 85 gun · 86 radar · 103, 104 zoom · 141, 142, 230 radar scan up, down, stop · 155 refuelling door · 178 jettison tanks · 285 RWS/TWS · 286 RWR mode · 315 power · 350, 351 weapon release on, off · 394 PRF · 562, 606 nosewheel steering (nothing handles them) · 961–964 left on, left off, right on, right off wheel brakes · 1315 previous steerpoint · 1587 kneeboard

### Cockpit animation arguments

| Argument | What |
|---|---|
| 71, 74, 181, 500 | Stick, canopy, pedals; the F-15C's avionics move these |
| 83 | Gear handle: 0 is down, 1 is up |
| 700–703 | Battery, APU switch, left and right generator |
| 704–707 | Knobs: MFD, UFD, console, flood |
| 708–712 | Master arm, taxi, parking brake, jettison, AAR switch |
| 713–715 | AAR, formation, nav light knobs |
| 716–718 | Map lights; day/night |
| 719–721 | MFD masks |
| 723–725 | Gear lights: nose, left, right |
| 750–755 | Flood, panel; clipboards; flood colour; photo |
| 760–768 | Garfield; toe brakes (761, 762); trigger detent; pickle; cutoffs (765 right, 767 left); throttles (766 right, 768 left) |
| 801–820, 821–840, 841–860, 861–880 | Buttons: left MFD, PMFD, right MFD, centre MFD |
| 881, 885, 889–918 | UFD, ICP buttons |

The F-15C avionics drive these, and the Lua reads them: 0 AAR ready · 27, 28 ILS · 32 compass · 35, 36 course pointer, deviation · 42, 43 flaps moving, down (wrong for this jet) · 114 cabin pressure · 117 master caution · 126, 256 fire L, R · 140, 141 waypoint pointer, ILS flag · 200 speed brake (wrong for this jet) · 207, 219 generators L, R · 208 hydraulics · 220 oil · 225 bingo · 251 canopy · 254, 255 chaff, flare · 267–270 distance digits · 275–278 course digits, to/from · 501 ILS/NAV

### Outside animation arguments

0, 3, 5 gear nose, right, left (1 is down) · 1, 4, 6 their struts · 2 nosewheel steering · 9, 10 flaps R, L · 11, 12 ailerons · 15, 16 tails R, L · 17, 18 rudders · 21, 182, 184 speed brake · 22 refuelling door · 28, 29 afterburner R, L · 89, 90 nozzles R, L · 114 destroyed · 324, 325 engine spin R, L · 600–602 bays centre, left, right · 603 leading edge flaps · 604–609 lights: taxi, landing, formation, white, anti-collision, AAR · 610, 611 clamshells R, L · 612, 613 nav lights · 614, 615 gun door, spin · 616–618 ground power cart · 619 canopy tint · 620 Garfield · 621 visor · 622, 623 thrust vectoring R, L

## Weapons

Each file in `Weapons/` declares one missile and its launcher loadouts. `dcs_mock.weapon("AIM_260A")` loads one and returns the table it declares. The five radar missiles keep DCS's own AIM-120C seeker numbers (`sensor.FOV` 15°, `sensor.max_w_LOS` 30°/s); a test holds them there.

## Flight model

DCS runs it in 0.006 s steps, calling `ed_fm_simulate`, then `ed_fm_change_mass` until that returns false.

**Axes:** X forward, Y up, Z right. A positive moment rolls right (X), yaws the nose **left** (Y), pitches up (Z). `aoa` and `aos` are radians, `alpha` and `beta` degrees. Positive beta is wind from the right.

**Weight:** 19,700 kg empty, up to 8,200 kg (18,078 lb) internal fuel.

**Engines:** off → starting (44 s) → running → shutdown. Output is 0.67 + 0.43 × throttle: full military at 1.025, afterburner above 1.035. They flame out at 25 kg of internal fuel.

**"On the ground"** means gear down, under 5 m above the surface, and below Mach 0.3. It limits thrust, slows the engines' response, turns thrust vectoring off and adds nose-up trim for takeoff.

**Landing gear:** strut 0 is the nose, 1 left, 2 right. Both `F-22A.lua` (AI) and `FM/config.lua` (player) describe it. `gear_switch` is the handle, and `gear_pos` follows it, except that the gear won't fold under 5 m or start down above 275 knots.

**Height:** `ed_fm_set_surface` gives the ground and the ground-plus-objects, both above sea level.

**Talking to the cockpit:** `CockpitManager` can set or read any cockpit parameter by name. It sends the scripts fuel flow (`EFM_FF_L`, `EFM_FF_R`, kg/s) and tank fuel (`EFM_EXT_FUEL`, kg). Tell the F-15C avionics things through the `ED_FM_FC3_*` cases in `ed_fm_get_param`.

**Fuel calls:** `ed_fm_set_external_fuel` comes at spawn, on rearming, and again in flight whenever something drops off, always with the tank's *starting* amount. `ed_fm_refueling_add_fuel` is kg to add right now, negative when defuelling.

**Fuel weight:** in `ed_fm_change_mass`, positive is heavier, and the first report has to be the whole fuel load. The community A-4E-C works this way and weighs what it should. DCS's sample code has the sign backwards, and this mod had copied it. That DCS adds no fuel weight itself is clear from issue #22.

### How it turns

15,000 ft, 405 knots indicated, full afterburner, holding speed (`run.sh turn`):

| Fuel | No weapons | Full weapons |
|---|---|---|
| Weightless, as in v2.1.0 | 14.6°/s | 13.6°/s |
| 10% | 14.0°/s | 13.1°/s |
| 50% | 12.0°/s | 11.3°/s |
| 100% | 10.2°/s | 9.7°/s |

A player measured 15 and 14°/s in v2.1.0 whatever the fuel load (issue #22), so the estimate is good.
