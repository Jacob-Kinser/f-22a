// Plays the part of DCS: cockpit parameters, mass bookkeeping and the calls made on each physics step.
// Included after RAPTOR.cpp, so the tests can see inside the flight model as well.
#pragma once
#include <cstdio>
#include <cstring>
#include <functional>
#include <map>

namespace dcs {
    inline std::map<std::string, double>& params() { static std::map<std::string, double> p; return p; }
    inline void* param_handle(const char* name) { return &params()[name]; }
    inline void set_param(void* handle, double value) { *static_cast<double*>(handle) = value; }
    inline bool get_param(const void* handle, double& out, bool) { out = *static_cast<const double*>(handle); return true; }

    struct Flight {
        double altitude = 4000, ground = 0, speed = 200, alpha = 0, beta = 0; // m, m, m/s, deg, deg
        double pitch = 0, roll = 0, ay = 0, wind = 0, pitch_rate = 0;        // rad, rad, m/s2, m/s, rad/s
    };
    inline Flight now;
    inline double fuel_mass = 0; // what DCS believes the fuel weighs

    enum Start { Cold, Hot, Air };

    inline void collect_mass() {
        double dm, x, y, z, ix, iy, iz;
        for (int i = 0; i < 1000 && ed_fm_change_mass(dm, x, y, z, ix, iy, iz); ++i) fuel_mass += dm;
    }

    inline void step(double seconds = 0.006) {
        for (double t = 0; t < seconds - 1e-9; t += 0.006) {
            const double temperature = 288.15 - 0.0065 * now.altitude;
            const double density = 1.225 * pow(temperature / 288.15, 4.2559);
            ed_fm_set_atmosphere(now.altitude, temperature, sqrt(1.4 * 287.05 * temperature), density, density * 287.05 * temperature, now.wind, 0, 0);
            ed_fm_set_surface(now.ground, now.ground, 0, 0, 1, 0);
            ed_fm_set_current_mass_state(19700 + fuel_mass, 0, 0, 0, 1, 1, 1);
            ed_fm_set_current_state(0, now.ay, 0, now.speed, 0, 0, 0, now.altitude, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1);
            ed_fm_set_current_state_body_axis(0, now.ay, 0, now.speed, 0, 0, now.wind, 0, 0, 0, 0, 0, 0, 0, now.pitch_rate,
                0, now.pitch, now.roll, now.alpha / RAPTOR::rad_to_deg, now.beta / RAPTOR::rad_to_deg);
            ed_fm_simulate(0.006);
            collect_mass();
        }
    }

    // A new jet, the way DCS makes one: the old one is released, and fuel is set before the start call.
    inline void spawn(Start start, double fuel = 4000, std::map<int, double> tanks = {}, Flight flight = {}) {
        ed_fm_release();
        params().clear();
        fuel_mass = 0;
        now = flight;
        ed_fm_configure("");
        ed_fm_unlimited_fuel(false);
        ed_fm_set_immortal(false);
        ed_fm_set_internal_fuel(fuel);
        for (auto& [station, amount] : tanks) ed_fm_set_external_fuel(station, amount, 0, 0, 0);
        if (start == Cold) ed_fm_cold_start();
        if (start == Hot) ed_fm_hot_start();
        if (start == Air) ed_fm_hot_start_in_air();
        step();
    }

    inline Flight parked(double elevation = 0) { Flight f; f.altitude = elevation + 2; f.ground = elevation; f.speed = 0; return f; }
    inline void throttle(double zero_to_one) { ed_fm_set_command(ThrottleAxis, float(1 - 2 * zero_to_one)); }
}

void* GetProcAddress(HMODULE, const char* name) {
    if (!strcmp(name, "ed_cockpit_get_parameter_handle")) return (void*)dcs::param_handle;
    if (!strcmp(name, "ed_cockpit_update_parameter_with_number")) return (void*)dcs::set_param;
    if (!strcmp(name, "ed_cockpit_parameter_value_to_number")) return (void*)dcs::get_param;
    return nullptr;
}
