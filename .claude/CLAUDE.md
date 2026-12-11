# F-22A Raptor for DCS World

Notes for Claude, started December 2026. This is a fork of a mod whose authors stopped working on it in July 2025; the owner wants its bugs fixed.

- [bugs.md](bugs.md): what's fixed, what needs checking in DCS, what's still broken
- [reference.md](reference.md): lookup tables, and how DCS talks to the flight model

## The mod

Grinnelli Designs' F-22A, v2.1.0 (June 2025), GPLv3. It has two parts:

- **Lua scripts**: cockpit logic, displays, key bindings, weapons, loadouts. DCS reads them directly.
- **The flight model** (EFM, "external flight model"): C++ in `EFM/source/RAPTOR.cpp`, compiled to `bin/f22.dll`, which is gitignored. Edits do nothing in DCS until the DLL is rebuilt.

The jet borrows the F-15C's avionics (`old = 6` in `entry.lua`), so its radar, weapons and countermeasures are really the F-15C's. DCS has to load the F-15C first or the F-22 doesn't work. The README's way of forcing that breaks DCS's integrity check; flying the F-15C once after each DCS launch works too.

| Where | What |
|---|---|
| `entry.lua` | Registers the mod and its DLL |
| `F-22A.lua` | The aircraft: weights, pylons, landing gear, and the numbers the AI flies with |
| `Cockpit/Scripts/Systems/` | Cockpit logic, one file per device (`device_init.lua` lists them) |
| `Cockpit/Scripts/MFD_*`, `PMFD_CENTER`, `UFD_*`, `ICP` | What each display draws |
| `Cockpit/Scripts/clickabledata.lua`, `mainpanel_init.lua` | Clickable controls; gauges and lights |
| `Cockpit/Scripts/command_defs.lua` | Names for DCS's command numbers |
| `Input/F-22A/` | Key and joystick bindings |
| `FM/config.lua` | Landing gear suspension for the player's jet |
| `Weapons/`, `UnitPayloads/` | Weapons; ready-made loadouts |

## Checking a change

DCS is Windows-only, so nothing can be flown on this Mac. These catch what can be caught here:

```sh
python3 -m venv $SCRATCHPAD/venv && $SCRATCHPAD/venv/bin/pip install lupa ziglang    # once per session

$SCRATCHPAD/venv/bin/python .claude/tools/check_lua.py      # every Lua file parses
$SCRATCHPAD/venv/bin/python .claude/tools/test_cockpit.py   # cockpit logic, displays and weapon files, against a fake DCS
.claude/tools/efm/run.sh                                    # flight model, against a fake DCS
.claude/tools/efm/run.sh turn                               # turn rate by fuel load
$SCRATCHPAD/venv/bin/python .claude/tools/make_patch.py     # builds the DLL, zips it with every changed file
```

Every test is a bug that was really in the mod. For a new one, write the test first and see it fail.

The fakes only know what we believe about DCS, so passing isn't proof. Tell the owner what to look for in DCS, and keep the list in `bugs.md` up to date.

`make_patch.py` writes `out/f-22a-patch.zip`, to be unzipped into `Saved Games\DCS\Mods\aircraft\` over an installed v2.1.0. The DLL in it is built with Zig, not the Visual C++ the authors used. For a Visual C++ build, push a `v1.2.3`-style tag: GitHub builds a full release.

When something goes wrong in DCS, ask for `Saved Games\DCS\Logs\dcs.log`.

## Traps

- **Leave existing entries in `Input/` alone.** DCS recognizes a player's saved binding by a hash of the command numbers and values, so changing those loses the binding for everyone. Adding entries is fine.
- `performClickableAction` calls `SetCommand` again on the spot, with that control's own command. Calling it while handling that same command loops until Lua's stack overflows.
- A command sent every update cancels the player's own key for it. Send it once, when something changes.
- `0` is true in Lua. Most `sensor_data` calls return 0 or 1, so compare them with a number.
- Cockpit parameter names are case-sensitive, and a misspelled one just reads 0.
- The flight model's variables outlive the jet. Anything new that changes in flight has to be cleared in `reset_fm_state()`.
- DCS doesn't count this jet's fuel as weight. `ed_fm_change_mass` has to report it, and positive means heavier.
- Models, textures and sounds here are Git LFS pointers, not the real files. For a model, `.claude/tools/model.py` fetches the real one and lists what moves in it.
- `Systems/FCS.lua`, `Missile_System.lua` and `Template_System.lua` aren't loaded, so editing them does nothing.
- A display's `init.lua` has to end with its `try_find_assigned_viewport` line. That call replaces `purposes`, so anything set after it undoes the export.
- Anything sent upstream as a pull request should leave `.claude/` out, and `CONTRIBUTING.md` asks for one topic per request.
