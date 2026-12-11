-- Stand-in for DCS's Scripts/Aircrafts/_Common/Cockpit/ViewportHandling.lua, written from how that file is known to
-- behave (the real one isn't redistributable). What matters to the mod:
--   * the monitor setup is Config/MonitorSetup/<chosen setup>.lua, looked for in Saved Games first, then in DCS itself;
--   * it runs with nothing but "screen" to hand, so it can't call math.* or anything else;
--   * a display's own name wins over the shared one;
--   * finding a viewport replaces the display's "purposes", so the call has to come after the display sets them.

function set_full_viewport_coverage(viewport)
	dedicated_viewport        = {viewport.x, viewport.y, viewport.width, viewport.height}
	dedicated_viewport_arcade = dedicated_viewport
	purposes                  = {render_purpose.GENERAL,
	                             render_purpose.HUD_ONLY_VIEW,
	                             render_purpose.SCREENSPACE_OUTSIDE_COCKPIT,
	                             render_purpose.SCREENSPACE_INSIDE_COCKPIT}
	render_target_always      = true
end

function try_find_assigned_viewport(exactly_name, abstract_name)
	local multimonitor_setup_name = "Config/MonitorSetup/"..get_multimonitor_preset_name()..".lua"
	local f
	if lfs then
		f = loadfile(lfs.writedir()..multimonitor_setup_name)
	end
	if not f then
		f = loadfile(multimonitor_setup_name)
	end
	if f then
		local env = {}
		env.screen = LockOn_Options.screen
		setfenv(f, env)
		pcall(f)
		local target_env = env[exactly_name]
		if not target_env and abstract_name then
			target_env = env[abstract_name]
		end
		if target_env then
			set_full_viewport_coverage(target_env)
		end
	end
end
