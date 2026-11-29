// Flat snowflake Christmas ornament
// ------------------------------------------------------------
// One flat 6-arm snowflake with two levels of branches and a built-in
// hanging loop on top of the upper arm. Prints flat on the bed:
//   * single extruded 2D outline -> all surfaces vertical, no supports, no bridges;
//   * spine / branch / loop widths are multiples of the nozzle width;
//   * pure union minus one loop hole -> clean F5 preview.
//
// Size: ~80 x 95.5 x 3.2 mm (arm span x height x thickness).
//
// Print: PLA/PETG, 0.4 nozzle, 0.2 layer, 2-3 perimeters, 10-15% infill,
//        no supports. Thread a ribbon through the top loop.

/* [Print parameters] */
nozzle = 0.4;
layer  = 0.2;
T      = 16 * layer;   // 3.2  flat thickness

/* [Shape] */
R      = 40;           // arm tip radius (center to tip)
hub_d  = 13;           // central hub diameter
wall   = 10 * nozzle;  // 4.0  spine width
b1     = [17, 15, 8 * nozzle];  // branch level 1: [y base, length, width]
b2     = [31,  9, 7 * nozzle];  // branch level 2

/* [Hanging loop] */
loop_d = 11;           // loop outer diameter
loop_h = 4.5;          // loop hole diameter

$fn = 64;

// ---------------------------------------------------------------- helpers
// tapered rod: hull of base / tip circles
module rod(p0, d0, p1, d1)
    hull() { translate(p0) circle(d = d0); translate(p1) circle(d = d1); }

// one arm along +Y: spine + two branch levels
module arm() {
    rod([0, 4], wall, [0, R - 8], wall);       // spine
    rod([0, R - 8], wall, [0, R], 6 * nozzle); // tapered tip
    for (s = [-1, 1]) {                        // branches at +-60 deg
        rod([0, b1[0]], b1[2],
            [s * sin(60) * b1[1], b1[0] + cos(60) * b1[1]], b1[2] / 2);
        rod([0, b2[0]], b2[2],
            [s * sin(60) * b2[1], b2[0] + cos(60) * b2[1]], b2[2] / 2);
    }
}

// ------------------------------------------------------------------- part
module flake()
    difference() {
        union() {
            circle(d = hub_d);
            for (i = [0:5]) rotate(i * 60) arm();
            rod([0, R - 6], wall, [0, R + 5], wall);        // loop neck
            translate([0, R + loop_d / 2 - 0.5]) circle(d = loop_d);
        }
        translate([0, R + loop_d / 2 - 0.5]) circle(d = loop_h);
    }

linear_extrude(T) flake();
