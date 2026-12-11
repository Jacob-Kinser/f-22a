"""Cockpit tests. Each one is a bug that was really in the mod.

    python test_cockpit.py            run everything
    python test_cockpit.py pickle     run the tests with "pickle" in the name
"""
import math
import sys
import traceback

from dcs_mock import Cockpit, display, gauge_parameters, weapon

AVIONICS, ELECTRICAL, ENGINE, WEAPON, MFD, PMFD, ICP = range(1, 8)
LBS = 2.20462


def near(value, target, slack=0.01):
    assert abs(value - target) <= slack, f"expected {target}, got {value}"


# --- every device -------------------------------------------------------------

def test_scripts_survive_every_command():
    for birth in ("GROUND_COLD", "GROUND_HOT", "AIR_HOT"):
        c = Cockpit(birth)
        c.tick(5)
        c.power()
        for device in c.devices.values():
            for command in sorted(device.listens):
                for value in (1, 0, -1):
                    c._guard(device, lambda d: d.send(command, value))
            c.tick(2)
        assert not c.errors, f"{birth}: {sorted(set(c.errors))[:4]}"


# --- electrical ---------------------------------------------------------------

def test_spawn_leaves_the_refuelling_door_alone():
    c = Cockpit("AIR_HOT")
    assert not c.errors, c.errors
    assert c.dispatched.count(155) == 0, f"air-refuel sent {c.dispatched.count(155)} times on spawn"


def test_refuelling_door_moves_once_per_click():
    c = Cockpit("AIR_HOT")
    c.dispatched.clear()
    c.click(ELECTRICAL, 3001, 1)
    c.tick()
    assert c.dispatched.count(155) == 1 and c.params["AAR"] == 1, (c.dispatched.count(155), c.params["AAR"])
    c.click(ELECTRICAL, 3001, 0)
    c.tick()
    assert c.dispatched.count(155) == 2 and c.params["AAR"] == 0


def test_refuelling_door_keys():
    for key in (10015, 10016):
        c = Cockpit("AIR_HOT")
        c.dispatched.clear()
        for expected in (1, 0):
            c.key(key)
            c.tick()
            assert c.params["AAR"] == expected and c.args[712] == expected, (key, expected, c.params["AAR"])
        assert c.dispatched.count(155) == 2 and not c.errors, c.errors


def test_light_knobs():
    c = Cockpit("AIR_HOT")
    c.click(ELECTRICAL, 3002, 0.7)
    c.tick()
    assert not c.errors, c.errors
    near(c.params["AAR_KNOB"], 0.7)


# --- weapons ------------------------------------------------------------------

def test_pickle_press_and_release():
    c = Cockpit("AIR_HOT").power()
    c.key(10008)  # master arm on
    c.dispatched.clear()
    c.key(10026)
    assert c.dispatched == [350], c.dispatched
    c.key(10026)
    assert c.dispatched == [350, 351], c.dispatched


def test_pickle_cannot_fire_on_release():
    c = Cockpit("AIR_HOT").power()
    c.dispatched.clear()
    c.key(10026)  # pressed while safe
    c.key(10008)  # armed while held
    c.key(10026)  # let go
    assert 350 not in c.dispatched, "weapon released when the button was let go"


def test_pickle_stops_when_disarmed_mid_press():
    c = Cockpit("AIR_HOT").power()
    c.key(10008)
    c.dispatched.clear()
    c.key(10026)
    c.key(10008)  # safe while held
    c.key(10026)
    assert c.dispatched == [350, 351], c.dispatched
    c.key(10008)
    c.dispatched.clear()
    c.key(10026)
    assert c.dispatched == [350], "next press is out of step"


def test_air_override_keeps_left_bay_shut_on_the_ground():
    c = Cockpit("GROUND_HOT").power()
    c.key(10118)  # bay select: centre to left
    c.tick()
    assert c.params["BAY_STATION"] == 1
    c.key(10006)
    c.key(10008)
    c.tick(60)
    assert c.external.get(601, 0) < 0.1, f"left bay opened to {c.external[601]:.2f}"


# --- engines ------------------------------------------------------------------

def test_single_wheel_brake_keys_let_go():
    for key in (10056, 10057):
        c = Cockpit("GROUND_HOT")
        c.key(key, 1)
        c.tick()
        assert 74 in c.dispatched, "brake never came on"
        c.key(10039, 1)
        c.tick()
        assert c.params["L_TOE"] <= 0 and c.params["R_TOE"] <= 0, "brake stuck on"


def test_idle_brakes_do_not_cancel_the_brake_key():
    c = Cockpit("GROUND_HOT")
    c.tick(5)
    c.dispatched.clear()
    c.tick(50)
    assert c.dispatched.count(75) == 0, f"brakes-off sent {c.dispatched.count(75)} times while idle"


def test_wheel_brakes_come_off_once_released():
    c = Cockpit("GROUND_HOT")
    c.tick(5)
    c.dispatched.clear()
    c.key(10038)
    c.tick(3)
    assert 74 in c.dispatched
    c.dispatched.clear()
    c.key(10039)
    c.tick(5)
    assert c.dispatched.count(75) == 1 and 74 not in c.dispatched, c.dispatched


# --- radar and ICP ------------------------------------------------------------

def test_scan_zone_is_left_alone_until_used():
    c = Cockpit("AIR_HOT").power()
    c.dispatched.clear()
    c.tick(50)
    assert 230 not in c.dispatched, f"scan stop sent {c.dispatched.count(230)} times in 50 ticks"


def test_scan_zone_buttons():
    c = Cockpit("AIR_HOT").power()
    for arg, command in ((840, 141), (839, 142)):
        c.dispatched.clear()
        c.args[arg] = 1
        c.tick(5)
        assert c.dispatched.count(command) == 5 and 230 not in c.dispatched
        c.args[arg] = 0
        c.tick(5)
        assert c.dispatched.count(230) == 1, f"scan stop sent {c.dispatched.count(230)} times on release"


def test_icp_steerpoint_key():
    c = Cockpit("AIR_HOT").power()
    c.key(10044)
    assert 1587 in c.dispatched


def test_rwr_mode_key():
    c = Cockpit("AIR_HOT").power()
    c.key(10005)  # dogfight mode puts the RWR page on the right screen
    c.tick()
    assert c.params["RMFD_PAGE"] == 7
    c.dispatched.clear()
    c.key(10105)
    assert 286 in c.dispatched


# --- displays -----------------------------------------------------------------

def test_night_mode_keeps_dimmed_screens_visible():
    c = Cockpit("AIR_HOT").power()
    c.key(10018)
    for knob, expected in ((1, 0.1), (0.5, 0.05)):
        c.args[704] = c.args[705] = knob
        c.tick()
        near(c.params["MFD_OPACITY"], expected)
        near(c.params["UFD_OPACITY"], expected)


def test_eject_has_no_debug_message():
    c = Cockpit("AIR_HOT")
    c.click(AVIONICS, 3011)
    assert 83 in c.dispatched and not c.messages, c.messages


def test_hot_start_has_hydraulic_pressure():
    c = Cockpit("AIR_HOT")
    c.tick(2)
    assert c.params["L_HYD_VALUE"] > 3900 and c.params["R_HYD_VALUE"] > 3900, c.params["L_HYD_VALUE"]
    assert c.params["HYD_LIGHT"] == 0, "hydraulic warning on a healthy jet"


def test_speed_brake_light_follows_the_speed_brake():
    c = Cockpit("AIR_HOT").power()
    c.external[21] = 0
    c.tick()
    assert c.params["SPD_BRK_LIGHT"] == 0
    c.external[21] = 0.6
    c.tick()
    assert c.params["SPD_BRK_LIGHT"] == 1


def test_flap_lights():
    c = Cockpit("AIR_HOT").power()
    for left, right, moving, down in ((0, 0, 0, 0), (0.4, 0.4, 1, 0), (1, 1, 0, 1), (0.3, -0.3, 0, 0)):
        c.external[10], c.external[9] = left, right
        c.tick()
        got = c.params["FLAPS_MOVE"], c.params["FLAPS_DOWN"]
        assert got == (moving, down), f"flaps {left}/{right}: moving, down = {got}"


def test_fuel_flow_comes_from_the_flight_model():
    c = Cockpit("AIR_HOT").power()
    c.params.update(EFM_FF_L=2.0, EFM_FF_R=1.0)
    c.tick()
    near(c.params["L_FF_VALUE"], 2.0 * LBS * 3600)
    near(c.params["R_FF_VALUE"], 1.0 * LBS * 3600)


def test_tank_fuel_comes_from_the_flight_model():
    c = Cockpit("AIR_HOT", getTotalFuelWeight=5000).power()
    c.params["EFM_EXT_FUEL"] = 500
    c.tick(2)
    near(c.params["FUELTANK"], 500 * LBS)


def test_gear_handle_and_lights_are_wired_up():
    gauges = gauge_parameters()
    assert gauges.get(83) == "GEAR_HANDLE", "nothing moves the gear handle"
    assert [gauges[n] for n in (723, 724, 725)] == ["N_GEAR_LIGHT", "L_GEAR_LIGHT", "R_GEAR_LIGHT"]


# --- screens on other monitors ------------------------------------------------
# The mod had no way to put a display on a second screen. Each display now asks DCS's monitor setup for a viewport
# under its own name; the two side screens and the big centre one also answer to the names most setups already have.

SCREENS = {  # display: (its own viewport name, the shared name it also answers to)
    "MFD_LEFT": ("F22A_LEFT_MFD", "LEFT_MFCD"),
    "MFD_RIGHT": ("F22A_RIGHT_MFD", "RIGHT_MFCD"),
    "PMFD_CENTER": ("F22A_PMFD", "CENTER_MFCD"),
    "MFD_CENTER": ("F22A_CENTER_MFD", None),
    "UFD_LEFT": ("F22A_LEFT_UFD", None),
    "UFD_RIGHT": ("F22A_RIGHT_UFD", None),
    "ICP": ("F22A_ICP", None),
}
MAIN_VIEW = """
    _ = function(p) return p end
    name = _('test')
    Viewports = { Center = { x = 0, y = 0, width = 3440, height = 1440, viewDx = 0, viewDy = 0, aspect = 3440 / 1440 } }
    UIMainView = Viewports.Center
    GU_MAIN_VIEWPORT = Viewports.Center
"""
SHARED = """
    LEFT_MFCD = { x = 0, y = 1568, width = 768, height = 768 }
    CENTER_MFCD = { x = 1373, y = 1568, width = 768, height = 768 }
    RIGHT_MFCD = { x = 2670, y = 1568, width = 768, height = 768 }
"""


def test_each_display_goes_to_a_viewport_of_its_own_name():
    for folder, (own, _) in SCREENS.items():
        shown = display(folder, MAIN_VIEW + f"{own} = {{ x = 10, y = 20, width = 300, height = 400 }}")
        assert shown.viewport == (10, 20, 300, 400), f"{folder} doesn't answer to {own}"
        assert shown.always and "SCREENSPACE_INSIDE_COCKPIT" in shown.purposes, f"{folder}: {shown.purposes}"


def test_side_and_main_displays_answer_to_the_shared_mfd_names():
    expected = {"MFD_LEFT": (0, 1568, 768, 768), "PMFD_CENTER": (1373, 1568, 768, 768),
                "MFD_RIGHT": (2670, 1568, 768, 768)}
    for folder in SCREENS:
        shown = display(folder, MAIN_VIEW + SHARED)
        assert shown.viewport == expected.get(folder), f"{folder} drew at {shown.viewport}"


def test_a_display_s_own_name_wins_over_the_shared_one():
    shown = display("PMFD_CENTER", MAIN_VIEW + SHARED + "F22A_PMFD = { x = 5, y = 6, width = 7, height = 8 }")
    assert shown.viewport == (5, 6, 7, 8), shown.viewport


def test_displays_stay_in_the_cockpit_without_a_viewport():
    for setup in (MAIN_VIEW, "this is not Lua", None):
        for folder in SCREENS:
            shown = display(folder, setup)
            assert shown.viewport is None and shown.purposes == ["GENERAL"] and not shown.always, (folder, shown)


# --- weapons ------------------------------------------------------------------

RADAR_MISSILES = ("AIM_120_C7", "AIM_120_C8", "AIM_120_D3", "AIM_260A", "MAKO_A2A_C")


def test_radar_missiles_have_the_game_s_own_seeker_numbers():
    # Players lose the D-3 and the AIM-260 in TWS (#24, #5). Those two and the MAKO had 140 for both numbers, where
    # DCS's own AIM-120C and this mod's C-7 and C-8 have 15 and 30.
    for name in RADAR_MISSILES:
        sensor = weapon(name).sensor
        near(math.degrees(sensor.FOV), 15)
        near(math.degrees(sensor.max_w_LOS), 30)


def test_the_mako_scores_no_hits_the_aim_260_wouldn_t():
    # MAKOs were credited with kills after visibly missing (#15): the fuse went off 30 m out, and the warhead was
    # given the weight of the whole missile.
    mako, aim_260 = weapon("MAKO_A2A_C"), weapon("AIM_260A")
    near(mako.proximity_fuze.radius, aim_260.proximity_fuze.radius)
    for warhead in ("warhead", "warhead_air"):
        near(mako[warhead].mass, aim_260[warhead].mass)
        assert mako[warhead].mass < mako.M / 2, f"{warhead} weighs {mako[warhead].mass} of the missile's {mako.M} kg"


if __name__ == "__main__":
    wanted = sys.argv[1] if len(sys.argv) > 1 else ""
    tests = [(n, f) for n, f in list(globals().items()) if n.startswith("test_") and wanted in n]
    failed = 0
    for name, test in tests:
        try:
            test()
            print("pass ", name)
        except Exception as problem:
            failed += 1
            detail = str(problem) or traceback.extract_tb(problem.__traceback__)[-1].line
            print("FAIL ", name, "-", detail.splitlines()[0][:150])
    print(f"\n{len(tests) - failed} of {len(tests)} passed")
    sys.exit(1 if failed else 0)
