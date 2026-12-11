// Flight model tests. Each one is a bug that was really in the mod.  Run with ./run.sh
#include "../../../EFM/source/RAPTOR.cpp"
#include "fake_dcs.h"

static int failures;
static bool current_ok;

#define CHECK(condition, ...) do { if (!(condition)) { if (current_ok) { printf("FAIL  %s - ", current_name); printf(__VA_ARGS__); printf("\n"); } current_ok = false; } } while (0)
#define NEAR(value, target, slack) CHECK(fabs((value) - (target)) <= (slack), #value " is %.4f, expected %.4f", double(value), double(target))
static const char* current_name;

static void run(const char* name, const std::function<void()>& test) {
    current_name = name; current_ok = true;
    test();
    if (current_ok) printf("pass  %s\n", name); else ++failures;
}

static float* draw_args() { static float args[1000]; ed_fm_set_draw_args_v2(args, 1000); return args; }
static float* cockpit_args() { static float args[1000]; ed_fm_set_fc3_cockpit_draw_args_v2(args, 1000); return args; }
static const std::map<int, double> two_tanks = { {2, 1866.0}, {10, 1866.0} };

int main() {
    using namespace dcs;

    // ---- fuel -------------------------------------------------------------------------------------------------

    run("fuel has weight (#22)", [] {
        spawn(Air, 8200);
        NEAR(fuel_mass, 8200, 1);
        throttle(1); step(60);
        CHECK(ed_fm_get_internal_fuel() < 8150, "nothing burned");
        NEAR(fuel_mass, ed_fm_get_internal_fuel(), 1);
        spawn(Cold, 3000, {}, parked());
        NEAR(fuel_mass, 3000, 1);
        spawn(Hot, 5000, two_tanks, parked());
        NEAR(fuel_mass, 5000 + 2 * 1866, 2);
    });

    run("fuel burns at a sane rate and engines quit when it runs out", [] {
        spawn(Air, 8200, {}, { .altitude = 100, .speed = 250 });
        throttle(1); step(30);
        double before = ed_fm_get_internal_fuel(); step(10);
        double flow = (before - ed_fm_get_internal_fuel()) / 10;
        CHECK(flow > 10 && flow < 25, "full afterburner burns %.1f kg/s", flow);
        spawn(Air, 60, {}, { .altitude = 100, .speed = 250 });
        throttle(1); step(60);
        CHECK(RAPTOR::left_engine_state != RAPTOR::RUNNING, "engine ran on an empty tank");
    });

    run("tanks empty first, and stay burnt", [] {
        spawn(Air, 8200, two_tanks);
        throttle(1); step(60);
        double used = 2 * 1866 - ed_fm_get_external_fuel();
        CHECK(used > 50, "tanks untouched (%.1f kg used)", used);
        NEAR(ed_fm_get_internal_fuel(), 8200, 0.01);
        NEAR(fuel_mass, 8200 + ed_fm_get_external_fuel(), 1);
        double left = ed_fm_get_external_fuel();
        ed_fm_set_external_fuel(2, 1866, 0, 0, 0); // DCS does this whenever something else drops off
        ed_fm_set_external_fuel(10, 1866, 0, 0, 0);
        NEAR(ed_fm_get_external_fuel(), left, 1);
    });

    run("dropping one tank keeps the other's fuel", [] {
        spawn(Air, 8200, two_tanks);
        throttle(1); step(60);
        double left = ed_fm_get_external_fuel();
        ed_fm_set_external_fuel(2, 0, 0, 0, 0);
        NEAR(ed_fm_get_external_fuel(), left / 2, 1);
        step();
        NEAR(fuel_mass, 8200 + left / 2, 2);
    });

    run("jettisoned tanks take their fuel with them", [] {
        spawn(Air, 8200, two_tanks);
        ed_fm_set_command(178, 1);
        step();
        NEAR(ed_fm_get_external_fuel(), 0, 0.01);
        NEAR(fuel_mass, 8200, 1);
    });

    run("a new jet does not inherit the last one's tanks", [] {
        spawn(Air, 8200, two_tanks);
        spawn(Air, 8200);
        NEAR(ed_fm_get_external_fuel(), 0, 0.01);
    });

    run("rearming on the ground refills tanks", [] {
        spawn(Hot, 2000, two_tanks, parked());
        throttle(1); step(60);
        CHECK(ed_fm_get_external_fuel() < 2 * 1866 - 50, "nothing burned");
        ed_fm_set_external_fuel(2, 1866, 0, 0, 0);
        ed_fm_set_external_fuel(10, 1866, 0, 0, 0);
        NEAR(ed_fm_get_external_fuel(), 2 * 1866, 1);
    });

    run("refuelling adds what the tanker gives", [] {
        spawn(Air, 4000);
        throttle(0); step();
        double before = ed_fm_get_internal_fuel();
        for (int i = 0; i < 100; ++i) ed_fm_refueling_add_fuel(0.3);
        NEAR(ed_fm_get_internal_fuel(), before + 30, 0.01);
        for (int i = 0; i < 10; ++i) ed_fm_refueling_add_fuel(50);
        NEAR(ed_fm_get_internal_fuel(), before + 530, 0.01);
        step();
        NEAR(fuel_mass, ed_fm_get_internal_fuel(), 1);
    });

    run("refuelling tops up the tanks, and stops at full", [] {
        spawn(Air, 8000, two_tanks);
        throttle(1); step(400);
        for (int i = 0; i < 2000; ++i) ed_fm_refueling_add_fuel(5);
        NEAR(ed_fm_get_internal_fuel(), 8200, 0.01);
        NEAR(ed_fm_get_external_fuel(), 2 * 1866, 1);
    });

    run("unlimited fuel still shows fuel flow", [] {
        spawn(Air, 4000);
        ed_fm_unlimited_fuel(true);
        throttle(1); step(5);
        NEAR(ed_fm_get_internal_fuel(), 4000, 1);
        CHECK(ed_fm_get_param(ED_FM_ENGINE_1_FUEL_FLOW) > 0.5, "fuel flow reads %.3f", ed_fm_get_param(ED_FM_ENGINE_1_FUEL_FLOW));
    });

    run("cockpit is told fuel flow and tank fuel (#37)", [] {
        spawn(Hot, 4000, two_tanks, parked());
        step(2);
        CHECK(params()["EFM_FF_L"] > 0.05 && params()["EFM_FF_R"] > 0.05, "flow %.3f / %.3f", params()["EFM_FF_L"], params()["EFM_FF_R"]);
        NEAR(params()["EFM_EXT_FUEL"], ed_fm_get_external_fuel(), 1);
        spawn(Cold, 4000, {}, parked());
        step(1);
        NEAR(params()["EFM_FF_L"], 0, 0.001);
        ed_fm_set_command(EnginesOn, 1);
        step(50);
        CHECK(params()["EFM_FF_L"] > 0.05, "no flow after a cold start");
    });

    // ---- handles and switches -----------------------------------------------------------------------------------

    run("gear, flap and speed brake handles reach the cockpit (#16, #30, #19)", [] {
        spawn(Hot, 4000, {}, parked());
        NEAR(ed_fm_get_param(ED_FM_FC3_GEAR_HANDLE_POS), 1, 0);
        NEAR(ed_fm_get_param(ED_FM_FC3_SPEED_BRAKE_HANDLE_POS), 0, 0);
        NEAR(ed_fm_get_param(ED_FM_FC3_FLAPS_HANDLE_POS), 0, 0);
        ed_fm_set_command(AirBrakes, 1);
        NEAR(ed_fm_get_param(ED_FM_FC3_SPEED_BRAKE_HANDLE_POS), 1, 0);
        now = { .altitude = 500, .speed = 100 };
        step(3);
        NEAR(ed_fm_get_param(ED_FM_FC3_FLAPS_HANDLE_POS), 1, 0); // gear down and slow: flaps come down by themselves
        ed_fm_set_command(gearToggle, 1);
        NEAR(ed_fm_get_param(ED_FM_FC3_GEAR_HANDLE_POS), 0, 0);
    });

    run("the gear handle moves in the cockpit (#16, #30)", [] {
        auto handle_is = [](double expected) {
            NEAR(cockpit_args()[83], expected, 0);      // 0 is down, 1 is up
            NEAR(params()["GEAR_HANDLE"], expected, 0);
        };
        spawn(Air); handle_is(1);
        spawn(Hot, 4000, {}, parked()); handle_is(0);
        ed_fm_set_command(gearToggle, 1); step(1); handle_is(1); // even parked
        ed_fm_set_command(gearDown, 1); step(1); handle_is(0);
        ed_fm_set_command(gearUp, 1); step(1); handle_is(1);
        spawn(Air, 4000, {}, { .altitude = 500, .speed = 200 });
        ed_fm_set_command(gearToggle, 1); step(1); handle_is(0); // even going too fast for the gear to follow
    });

    run("the gear follows its handle once it is safe", [] {
        spawn(Hot, 4000, {}, parked());
        ed_fm_set_command(gearToggle, 1);
        step(6);
        NEAR(RAPTOR::gear_pos, 1, 0); // parked
        now.speed = 130; step(6);
        NEAR(RAPTOR::gear_pos, 1, 0); // 250 knots, but still on the runway
        now.altitude = 30; step(6);
        NEAR(RAPTOR::gear_pos, 0, 0); // flying
        now.speed = 180; step();
        ed_fm_set_command(gearToggle, 1);
        step(6);
        NEAR(RAPTOR::gear_pos, 0, 0); // 350 knots: too fast to lower it
        now.speed = 120; step(2);
        CHECK(RAPTOR::gear_pos > 0.1, "did not come down after slowing to 230 knots");
        now.speed = 180; step(6);
        NEAR(RAPTOR::gear_pos, 1, 0); // sped up while it was moving: it doesn't stop half way
    });

    run("the gear works in slow flight", [] {
        spawn(Air, 4000, {}, { .altitude = 500, .speed = 40 });
        ed_fm_set_command(gearToggle, 1); step(6);
        NEAR(RAPTOR::gear_pos, 1, 0);
        ed_fm_set_command(gearToggle, 1); step(6);
        NEAR(RAPTOR::gear_pos, 0, 0);
    });

    run("left and right brake keys work one wheel each", [] {
        spawn(Hot, 4000, {}, parked());
        auto brakes = [] { return 10 * ed_fm_get_param(ED_FM_SUSPENSION_1_RELATIVE_BRAKE_MOMENT) + ed_fm_get_param(ED_FM_SUSPENSION_2_RELATIVE_BRAKE_MOMENT); };
        NEAR(brakes(), 0, 0);
        ed_fm_set_command(961, 1); NEAR(brakes(), 10, 0);
        ed_fm_set_command(963, 1); NEAR(brakes(), 11, 0);
        ed_fm_set_command(962, 1); NEAR(brakes(), 1, 0);
        ed_fm_set_command(964, 1); NEAR(brakes(), 0, 0);
        ed_fm_set_command(WheelBrakeOn, 1); NEAR(brakes(), 11, 0);
        ed_fm_set_command(WheelBrakeOff, 1); NEAR(brakes(), 0, 0);
    });

    run("roll and rudder trim do something (#12)", [] {
        spawn(Air);
        step(1);
        double aileron = RAPTOR::aileron_command, rudder = RAPTOR::rudder_command;
        for (int i = 0; i < 100; ++i) ed_fm_set_command(trimRight, 1);
        step(1);
        CHECK(RAPTOR::aileron_command > aileron + 0.05, "aileron %.3f to %.3f", aileron, RAPTOR::aileron_command);
        for (int i = 0; i < 100; ++i) ed_fm_set_command(ruddertrimLeft, 1);
        step(1);
        CHECK(RAPTOR::rudder_command > rudder + 0.05, "rudder %.3f to %.3f", rudder, RAPTOR::rudder_command);
        ed_fm_set_command(resetTrim, 1);
        step(1);
        NEAR(RAPTOR::aileron_command, aileron, 0.01);
        for (int i = 0; i < 5000; ++i) ed_fm_set_command(trimLeft, 1);
        CHECK(RAPTOR::roll_trim >= -1, "roll trim ran away to %.1f", RAPTOR::roll_trim);
    });

    // ---- ground and air -----------------------------------------------------------------------------------------

    run("knows when it is on the ground, at any field elevation", [] {
        for (double elevation : { -350.0, 0.0, 570.0, 2000.0 }) {
            spawn(Hot, 4000, {}, parked(elevation));
            step(0.1);
            CHECK(RAPTOR::on_ground, "parked at %.0f m: thinks it is flying", elevation);
            now.altitude = elevation + 60; now.speed = 75;
            step(0.1);
            CHECK(!RAPTOR::on_ground, "60 m above a field at %.0f m: thinks it is on the ground", elevation);
            now.altitude = elevation + 15;
            step(0.1);
            CHECK(!RAPTOR::on_ground, "15 m above a field at %.0f m, on approach: thinks it is on the ground", elevation);
        }
    });

    run("wind is not ground speed", [] {
        spawn(Hot, 4000, {}, parked());
        now.wind = 15;
        step(0.1);
        NEAR(RAPTOR::ground_speed_knots, 0, 0.1);
    });

    run("g reads right upside down", [] {
        spawn(Air);
        NEAR(RAPTOR::g, 1, 0.01);
        now.roll = RAPTOR::pi; step(); NEAR(RAPTOR::g, -1, 0.01);
        now.roll = 0; now.pitch = RAPTOR::pi / 2; step(); NEAR(RAPTOR::g, 0, 0.01);
        now.pitch = 0; now.ay = 8 * 9.81; step(); NEAR(RAPTOR::g, 9, 0.01);
    });

    run("sideslip drag is the same both ways", [] {
        double x[2];
        for (int side = 0; side < 2; ++side) {
            spawn(Air, 4000, {}, { .alpha = 25, .beta = side ? 4.0 : -4.0 });
            step(0.5);
            x[side] = RAPTOR::common_force.x;
        }
        CHECK(fabs(x[0] - x[1]) < 0.01 * fabs(x[0]), "left %.0f N, right %.0f N", x[0], x[1]);
    });

    run("air start has the thrust its throttle asks for", [] {
        spawn(Air);
        NEAR(RAPTOR::left_throttle_output, 0.67 + 0.43 * RAPTOR::left_throttle_input, 0.01);
        NEAR(RAPTOR::right_throttle_output, 0.67 + 0.43 * RAPTOR::right_throttle_input, 0.01);
    });

    // ---- damage and starting again ------------------------------------------------------------------------------

    run("repair actually repairs", [] {
        spawn(Hot, 4000, {}, parked());
        ed_fm_on_damage(int(DamageElement::WingInLeft), 0.0);
        ed_fm_on_damage(int(DamageElement::Engine1), 0.0);
        step(0.1);
        CHECK(RAPTOR::left_wing_integrity < 0.1 && RAPTOR::left_engine_integrity < 0.1, "damage did not register");
        ed_fm_repair();
        step(0.1);
        NEAR(RAPTOR::left_wing_integrity, 1, 0);
        NEAR(RAPTOR::left_engine_integrity, 1, 0);
    });

    run("losing either wing and the tail destroys the jet", [] {
        for (auto wing : { DamageElement::WingInLeft, DamageElement::WingInRight }) {
            spawn(Air);
            ed_fm_on_damage(int(wing), 0.0);
            CHECK(!RAPTOR::is_destroyed, "destroyed by one wing");
            ed_fm_on_damage(int(DamageElement::Tail), 0.0);
            CHECK(RAPTOR::is_destroyed, "element %d and the tail gone, and still flying", int(wing));
            ed_fm_repair();
            CHECK(!RAPTOR::is_destroyed, "still destroyed after repair");
        }
    });

    run("a new jet starts clean", [] {
        spawn(Air);
        ed_fm_set_command(AirBrakes, 1);
        ed_fm_set_command(WheelBrakeOn, 1);
        now.ay = 80; now.alpha = 20; step(3);
        spawn(Cold, 4000, {}, parked());
        NEAR(RAPTOR::airbrake_pos, 0, 0.01);
        NEAR(RAPTOR::wheel_brake, 0, 0);
        NEAR(RAPTOR::slats_pos, 0, 0.01);
        NEAR(RAPTOR::g_assist_pos, 0, 0.01);
        NEAR(RAPTOR::flaps_pos, 0, 0.01);
        NEAR(draw_args()[21], 0, 0.01);
    });

    printf("\n%s\n", failures ? "Some tests FAILED" : "All flight model tests passed");
    return failures ? 1 : 0;
}
