// How hard the jet can turn without slowing down, by fuel load.  Run with ./run.sh turn
// Matches what a player measured before fuel had any weight (issue #22): 15 deg/s clean, 14 with full weapons.
#include "../../../EFM/source/RAPTOR.cpp"
#include "fake_dcs.h"

int main() {
    const double altitude = 4572, cas = 405 * 0.514444; // 15,000 ft, 405 knots indicated
    const double temperature = 288.15 - 0.0065 * altitude, pressure = 101325 * pow(temperature / 288.15, 5.2559);
    const double impact = 101325 * (pow(1 + 0.2 * pow(cas / 340.29, 2), 3.5) - 1);
    const double mach = sqrt(5 * (pow(impact / pressure + 1, 2.0 / 7) - 1));
    const double speed = mach * sqrt(1.4 * 287.05 * temperature);

    dcs::spawn(dcs::Air, 8200, {}, { .altitude = altitude, .speed = speed, .roll = 1.4, .pitch_rate = 0.2 });
    ed_fm_unlimited_fuel(true);
    dcs::throttle(1);
    dcs::step(10); // into full afterburner

    double lift = 0, alpha_found = 0;
    for (double alpha = 5; alpha < 45; alpha += 0.25) {
        dcs::now.alpha = alpha;
        double low = -1, high = 1;
        for (int i = 0; i < 14; ++i) { // find the stick position that holds this angle of attack
            double stick = (low + high) / 2;
            ed_fm_set_command(JoystickPitch, float(stick));
            dcs::step(1);
            (RAPTOR::common_moment.z > 0 ? high : low) = stick;
        }
        const double a = alpha / RAPTOR::rad_to_deg;
        const double forward = RAPTOR::common_force.x * cos(a) - RAPTOR::common_force.y * sin(a);
        if (forward < 0) break; // now it slows down
        lift = RAPTOR::common_force.x * sin(a) + RAPTOR::common_force.y * cos(a);
        alpha_found = alpha;
    }

    printf("15,000 ft, 405 knots (Mach %.2f), full afterburner, %.1f deg angle of attack\n", mach, alpha_found);
    for (double weapons : { 0.0, 1370.0 })
        for (double fuel : { 0.0, 0.1, 0.5, 1.0 }) {
            const double g = lift / ((RAPTOR::empty_mass + weapons + fuel * RAPTOR::max_internal_fuel) * 9.81);
            printf("  %-13s %3.0f%% fuel: %4.1f deg/s, %3.1f g\n", weapons ? "full weapons," : "no weapons,", fuel * 100, sqrt(g * g - 1) * 9.81 / speed * RAPTOR::rad_to_deg, g);
        }
}
