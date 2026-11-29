// Dendrite snowflake Christmas ornament ("stellar plate" crystal)
// ------------------------------------------------------------
// Natural-form 6-arm snowflake: solid hexagonal hub with a lace hole,
// tapered spines, fern-like branches with second-order branchlets,
// hexagonal crystal plates at every arm tip (each pierced by a small
// hex hole), and a built-in hanging loop on the top arm. Prints flat
// on the bed:
//   * single extruded 2D outline -> all surfaces vertical, no supports, no bridges;
//   * spine / branch / loop widths are multiples of the nozzle width;
//   * pure union minus 8 vertical holes -> clean F5 preview.
//
// Size: 77 x 91.5 x 3.2 mm (arm span x height x thickness).
//
// Print: PLA/PETG, 0.4 nozzle, 0.2 layer, 2-3 perimeters, 10-15% infill,
//        no supports. Thread a ribbon through the top loop.

/* [Print parameters] */
nozzle = 0.4;
layer  = 0.2;
T      = 16 * layer;          // 3.2  flat thickness

/* [Shape] */
R_tip   = 31;                  // arm tip plate center distance
plate_r = 7.5;                 // hex plate circumradius (tip plates)
hub_r   = 9.5;                 // hub hex circumradius
hole_r  = 2.6;                 // decorative hex holes (hub + plates)
b2_y    = 22;                  // short upper branch pair base

/* [Hanging loop] */
loop_d = 11;                   // loop outer diameter
loop_h = 4.5;                  // loop hole diameter

$fn = 96;

// ---------------------------------------------------------------- helpers
// pointy-top hexagon (vertex on the +Y axis)
module hex(r)
    rotate(30) circle(r = r, $fn = 6);

// tapered rod: hull of base / tip circles
module rod(p0, d0, p1, d1)
    hull() { translate(p0) circle(d = d0); translate(p1) circle(d = d1); }

// one side branch with second-order branchlets, along local +Y
module branch(len, d0, d1) {
    rod([0, 0], d0, [0, len], d1);
    for (s = [-1, 1])
        translate([0, len * 0.5]) rotate(s * 55)
            rod([0, 0], 2.6, [0, len * 0.45], 1.6);
}

// one arm along +Y: tapered spine, two branch levels, tip plate
module arm() {
    rod([0, 6], 5.6, [0, R_tip], 3.6);
    translate([0, R_tip]) hex(plate_r);
    for (s = [-1, 1]) {
        translate([0, 13]) rotate(s * 60) branch(12, 3.2, 2.0);
        translate([0, b2_y]) rotate(s * 60) rod([0, 0], 2.8, [0, 5], 1.6);
    }
}

// ------------------------------------------------------------------- part
module flake()
    difference() {
        union() {
            hex(hub_r);
            for (i = [0:5]) rotate(i * 60) arm();
            rod([0, 36.5], 10 * nozzle, [0, 44], 10 * nozzle);  // loop neck
            translate([0, 47.5]) circle(d = loop_d);
        }
        translate([0, 47.5]) circle(d = loop_h);
        hex(hole_r);
        for (i = [0:5]) rotate(i * 60) translate([0, R_tip]) hex(hole_r);
    }

linear_extrude(T) flake();
