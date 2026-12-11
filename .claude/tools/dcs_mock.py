"""A fake DCS cockpit, just big enough to run the F-22's device scripts.

Real DCS gives each device its own Lua state and shares named parameters, draw
arguments and commands between them. This does the same with lupa (Lua 5.1, the
version DCS uses). The one behaviour that matters most is copied exactly:
dev:performClickableAction() calls SetCommand again, immediately, with the
control's own command. Confirmed in DCS 2.9.31 by upstream PR #38.

    pip install lupa
"""
import collections
import pathlib
import tempfile

from lupa import lua51

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "Cockpit" / "Scripts"
COMMON = pathlib.Path(__file__).resolve().parent / "dcs_common"  # stand-ins for DCS's own shared cockpit scripts

DEVICES = {  # id: script, as in devices.lua / device_init.lua
    1: "Systems/Avionics.lua",
    2: "Systems/Electrical_System.lua",
    3: "Systems/Engine_System.lua",
    4: "Systems/Weapon_System.lua",
    5: "Systems/MFD_System.lua",
    6: "Systems/PMFD_System.lua",
    7: "Systems/ICP_System.lua",
}
MAX_DEPTH = 8  # a command re-entering itself more than this is runaway recursion

PRELUDE = r"""
LockOn_Options = {
    script_path = SCRIPT_PATH, common_script_path = "",
    init_conditions = { birth_place = BIRTH },
}
function get_param_handle(name)
    return {
        set = function(self, v) _param_set(name, v) end,
        get = function(self) return _param_get(name) end,
    }
end
local sensors = setmetatable({}, { __index = function(_, name)
    return function() return _sensor(name) end
end })
function get_base_data() return sensors end
local dev = {}
function dev:listen_command(c) _listen(c) end
function dev:listen_event(_) end
function dev:performClickableAction(c, v, _) _click(c, v) end
function GetSelf() return dev end
function make_default_activity(step) _step(step) end
function dispatch_action(_, c, v) _dispatch(c, v) end
get_cockpit_draw_argument_value = _cockpit_get
get_aircraft_draw_argument_value = _aircraft_get
set_aircraft_draw_argument_value = _aircraft_set
get_aircraft_property = _property
print_message_to_user = _message
local function sound()
    local s = { on = false }
    function s:is_playing() return self.on end
    function s:play_once() self.on = true end
    function s:play_continue() self.on = true end
    function s:stop() self.on = false end
    function s:update() end
    return s
end
function create_sound_host() return { create_sound = function() return sound() end } end
function get_clickable_element_reference() return { update = function() end } end
local real_require = require
function require(name)
    if name == "i_18n" then return { translate = function(s) return s end } end
    return real_require(name)
end
"""


class Runaway(Exception):
    pass


def new_lua():
    # Some scripts hold Latin-1 comments, so don't insist on UTF-8.
    return lua51.LuaRuntime(unpack_returned_tuples=True, encoding="latin-1")


def clickable_args():
    """{(device, command): (cockpit draw argument, low, high)} from clickabledata.lua."""
    lua = new_lua()
    g = lua.globals()
    g.SCRIPT_PATH, g.BIRTH = str(SCRIPTS) + "/", "GROUND_COLD"
    for name in ("_param_set", "_param_get", "_sensor", "_listen", "_click", "_step", "_dispatch",
                 "_cockpit_get", "_aircraft_get", "_aircraft_set", "_property", "_message"):
        g[name] = lambda *a: 0
    lua.execute(PRELUDE)
    lua.execute("class_type = setmetatable({}, {__index = function(_, k) return k end})")
    lua.eval("dofile")(str(SCRIPTS / "clickabledata.lua"))
    found = {}
    for e in g.elements.values():
        limits = e.arg_lim[1] if e.arg_lim else None
        low, high = (limits[1], limits[2]) if hasattr(limits, "values") else (0, 1)
        if e.action and e.action[1]:
            found[(e.device, e.action[1])] = (e.arg[1], low, high)
    return found


def gauge_parameters():
    """{cockpit draw argument: parameter that moves it} from mainpanel_init.lua."""
    lua = new_lua()
    lua.execute("""
        gauges = {}
        function LoRegisterPanelControls() return {} end
        function CreateGauge() local gauge = {}; gauges[#gauges + 1] = gauge; return gauge end
    """)
    lua.eval("dofile")(str(SCRIPTS / "mainpanel_init.lua"))
    return {gauge.arg_number: gauge.parameter_name for gauge in lua.globals().gauges.values()}


Shown = collections.namedtuple("Shown", "viewport purposes always")
PURPOSES = ("GENERAL", "HUD_ONLY_VIEW", "SCREENSPACE_INSIDE_COCKPIT", "SCREENSPACE_OUTSIDE_COCKPIT")


def display(folder, monitor_setup=None, screen=(3440, 2464)):
    """Start one display (MFD_LEFT, ICP...) as DCS does and say where it will draw.

    monitor_setup is the text of the monitor setup chosen in DCS's options; None means the file isn't there.
    Returns the viewport it took, (x, y, width, height) or None for "only in the cockpit", its render purposes by
    name, and whether DCS was told to keep drawing it when the cockpit isn't in view.
    """
    with tempfile.TemporaryDirectory() as saved_games:
        if monitor_setup is not None:
            setups = pathlib.Path(saved_games, "Config", "MonitorSetup")
            setups.mkdir(parents=True)
            (setups / "chosen.lua").write_text(monitor_setup)
        lua = new_lua()
        g = lua.globals()
        g.SCRIPT_PATH, g.COMMON_PATH, g.SAVED_GAMES = str(SCRIPTS) + "/", str(COMMON) + "/", saved_games + "/"
        g.SCREEN_W, g.SCREEN_H = screen
        lua.execute("""
            LockOn_Options = {
                script_path = SCRIPT_PATH, common_script_path = COMMON_PATH,
                screen = { width = SCREEN_W, height = SCREEN_H, aspect = SCREEN_W / SCREEN_H },
            }
            indicator_types = { COMMON = 0, COLLIMATOR = 1, HELMET = 2 }
            render_purpose = {}
            for number, name in ipairs({ "GENERAL", "HUD_ONLY_VIEW", "SCREENSPACE_INSIDE_COCKPIT",
                                         "SCREENSPACE_OUTSIDE_COCKPIT", "GROUND_UNIT_OPERATOR" }) do
                render_purpose[name] = number
            end
            lfs = { writedir = function() return SAVED_GAMES end }
            function get_multimonitor_preset_name() return "chosen" end
        """)
        lua.eval("dofile")(str(SCRIPTS / folder / "init.lua"))
        names = {g.render_purpose[name]: name for name in PURPOSES}
        viewport = tuple(g.dedicated_viewport.values()) if g.dedicated_viewport else None
        return Shown(viewport, [names.get(p, p) for p in g.purposes.values()], bool(g.render_target_always))


def weapon(name):
    """Load Weapons/<name>.lua as DCS does when the mod starts, and return the table it declares."""
    lua = new_lua()
    declared = []
    lua.globals().declare_weapon = declared.append
    lua.execute("""
        function _(text) return text end
        function declare_loadout() end
        function enhanced_a2a_warhead(mass, caliber) return { mass = mass, caliber = caliber } end
        function predefined_warhead(name) return { name = name } end
        setmetatable(_G, { __index = function() return 0 end })   -- DCS's own constants: CAT_AIR_TO_AIR and the like
    """)
    lua.eval("dofile")(str(ROOT / "Weapons" / f"{name}.lua"))
    assert len(declared) == 1, f"{name}.lua declares {len(declared)} weapons"
    return declared[0]


class Device:
    def __init__(self, cockpit, ident, script):
        self.cockpit, self.ident, self.script = cockpit, ident, script
        self.listens, self.step, self.depth, self.deepest = set(), 0.02, 0, 0
        self.lua = new_lua()
        g = self.lua.globals()
        g.SCRIPT_PATH, g.BIRTH = str(SCRIPTS) + "/", cockpit.birth
        g._param_set = cockpit.params.__setitem__
        g._param_get = lambda n: cockpit.params.get(n, 0)
        g._sensor = cockpit.sensor
        g._listen = lambda c: self.listens.add(c) if c else cockpit.errors.append(
            f"{script}: listens for a command that isn't defined in command_defs.lua")
        g._click = self._click
        g._step = lambda s: setattr(self, "step", s)
        g._dispatch = lambda c, v=None: cockpit.dispatched.append(c)
        g._cockpit_get = lambda n: cockpit.args.get(int(n), 0)
        g._aircraft_get = lambda n: cockpit.external.get(int(n), 0)
        g._aircraft_set = lambda n, v: cockpit.external.__setitem__(int(n), v)
        g._property = lambda n: cockpit.properties.get(n, 0)
        g._message = lambda *a: cockpit.messages.append(a[0] if a else None)
        self.lua.execute(PRELUDE)
        self.lua.eval("dofile")(str(SCRIPTS / script))

    def _click(self, command, value):
        arg = self.cockpit.clickables.get((self.ident, command))
        if arg:
            self.cockpit.args[arg[0]] = value
        self.send(command, value)

    def send(self, command, value=1):
        self.depth += 1
        self.deepest = max(self.deepest, self.depth)
        try:
            if self.depth > MAX_DEPTH:
                raise Runaway(f"{self.script}: command {command} keeps re-entering itself")
            self.lua.globals().SetCommand(command, value)
        finally:
            self.depth -= 1

    def call(self, name):
        fn = self.lua.globals()[name]
        if fn:
            fn()


class Cockpit:
    """cockpit = Cockpit("AIR_HOT"); cockpit.click(2, 3001, 1); cockpit.tick(10)"""

    def __init__(self, birth="GROUND_COLD", init=True, **sensors):
        self.birth, self.params, self.args, self.external = birth, {}, {}, {}
        self.properties, self.dispatched, self.messages = {"BAY_DOOR_OPTION": 0}, [], []
        self.sensors = dict(sensors)
        if birth != "GROUND_COLD":
            self.sensors = {"getEngineLeftRPM": 70, "getEngineRightRPM": 70, **self.sensors}
        ground = 0 if birth == "AIR_HOT" else 1
        for wheel in ("Nose", "RightMain", "LeftMain"):
            self.sensors.setdefault(f"get{wheel}LandingGearDown", ground)
            self.sensors.setdefault(f"getWOW_{wheel}LandingGear", ground)
        self.params["WoW"] = ground
        self.clickables, self.errors = clickable_args(), []
        self.devices = {i: Device(self, i, s) for i, s in DEVICES.items()}
        if init:
            for device in self.devices.values():
                self._guard(device, lambda d: d.call("post_initialize"))

    def _guard(self, device, fn):
        try:
            fn(device)
        except Exception as problem:  # keep going, like DCS, but remember it
            self.errors.append(f"{device.script}: {str(problem).splitlines()[0]}")

    def sensor(self, name):
        return self.sensors.get(name, 0)

    def key(self, command, value=1):
        """A key or button binding: every device listening to the command gets it."""
        for device in self.devices.values():
            if command in device.listens:
                self._guard(device, lambda d: d.send(command, value))

    def click(self, ident, command, value=1):
        """A mouse click on a control: the control moves, then its device hears about it."""
        self._guard(self.devices[ident], lambda d: d._click(command, value))

    def tick(self, times=1):
        for _ in range(times):
            for device in self.devices.values():
                self._guard(device, lambda d: d.call("update"))

    def power(self):
        """Battery, generators and engines on, however the jet was started."""
        self.sensors.update(getEngineLeftRPM=70, getEngineRightRPM=70)
        self.tick()  # so the parameters below are up to date
        for switch, param in ((10010, "BATTERY_POWER"), (10011, "L_GEN_POWER"), (10013, "R_GEN_POWER")):
            if not self.params[param]:
                self.devices[3].send(switch)
        self.tick(3)
        assert self.params["MAIN_POWER"] == 1
        return self
