// Open fern dendrite snowflake (airy, most openwork of the set)
// ------------------------------------------------------------
// 6-arm snowflake built around open space: nothing fills the gaps
// between the arms except air. Slender tapered spines, two pairs of
// thin second-order branches near the outer half, small pierced hex
// crystal plates on arm tips, minimal hub with one hex hole and a
// built-in hanging loop on the top arm. Prints flat on the bed:
//   * single extruded 2D outline -> all surfaces vertical, no supports;
//   * all bar widths are multiples of the nozzle width;
//   * pure union minus 9 vertical holes -> clean F5 preview.
//
// Size: ~75 x 90 x 3.2 mm (arm span x height x thickness).
//
// Print: PLA/PETG, 0.4 nozzle, 0.2 layer, 2-3 perimeters, 10-15% infill,
//        no supports. Thread a ribbon through the top loop.

/* [Print parameters] */
nozzle = 0.4;
layer  = 0.2;
T      = 16 * layer;          // 3.2  flat thickness

/* [Shape] */
R_tip   = 31;                  // arm tip plate center distance
plate_r = 6.2;                 // hex plate circumradius (tip plates)
hub_r   = 8.0;                 // hub hex circumradius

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

// thin branch with second-order branchlets, along local +Y
module sprig(len, d0) {
    rod([0, 0], d0, [0, len], 1.6);
    translate([0, len * 0.55]) rotate( 52) rod([0, 0], 1.6, [0, len * 0.40], 1.2);
    translate([0, len * 0.55]) rotate(-52) rod([0, 0], 1.6, [0, len * 0.40], 1.2);
}

// one arm along +Y: slender tapered spine, airy branches on the
// outer half only, pierced hex plate on the tip
module arm() {
    rod([0, 4], 4.4, [0, R_tip], 2.4);                  // slender spine
    translate([0, R_tip]) hex(plate_r);                // tip plate
    for (s = [-1, 1]) {
        translate([0, 14]) rotate(s * 62) sprig(12, 2.4); // main branch
        translate([0, 21]) rotate(s * 64) sprig(6, 2.0); // short branch
    }
}

// ------------------------------------------------------------------- part
module flake()
    difference() {
        union() {
            hex(hub_r);                                  // small hex hub
            for (i = [0:5]) rotate(i * 60) arm();
            rod([0, 36], 4.0, [0, 44], 4.0);             // loop neck
            translate([0, 49]) circle(d = loop_d);       // loop
        }
        hex(2.8);                                        // hub hex hole
        for (i = [0:5]) rotate(i * 60)
            translate([0, R_tip]) hex(2.2);              // tip plate holes
        translate([0, 49]) circle(d = loop_h);           // loop hole
    }

linear_extrude(T) flake();
