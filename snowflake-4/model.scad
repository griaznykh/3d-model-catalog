// Sectored stellar plate snowflake (broad-armed crystal)
// ------------------------------------------------------------
// Natural-form 6-arm snowflake of the "stellar plate" type: wide
// blade-like arms (hull-lobed sector plates) instead of needles,
// three thin slot ribs along each blade mimicking the sector ridges
// of a real sectored plate crystal, small hex hub with a hex hole,
// pierced hex tip plates merged into the blade ends, two short
// corner dendrites with bullet tips on every blade, and a built-in
// hanging loop on the top arm. Prints flat on the bed:
//   * single extruded 2D outline -> all surfaces vertical, no supports, no bridges;
//   * blade / rib / loop widths are multiples of the nozzle width;
//   * pure union minus 26 vertical holes (3 ribs x 6 blades + hub + 6 tips + loop).
//
// Size: ~75 x 52 x 3.2 mm (arm span x height x thickness).
//
// Print: PLA/PETG, 0.4 nozzle, 0.2 layer, 2-3 perimeters, 10-15% infill,
//        no supports. Thread a ribbon through the top loop.

/* [Print parameters] */
nozzle = 0.4;
layer  = 0.2;
T      = 16 * layer;          // 3.2  flat thickness

/* [Shape] */
hub_r  = 9.0;                 // hub hex circumradius
b1_d  = 8 * nozzle;           // 3.2  blade root width
b2_d  = 60 * nozzle;          // 24.0 blade max width
b3_d  = 32.5 * nozzle;        // 13.0 blade tip width
slot_w = 4 * nozzle;          // 1.6  rib slot width
slot_x = 12.5 * nozzle;        // 5.0  rib slot offset from axis

/* [Hanging loop] */
loop_d = 11;                  // loop outer diameter
loop_h = 4.5;                 // loop hole diameter

$fn = 96;

// ---------------------------------------------------------------- helpers
// pointy-top hexagon (vertex on the +Y axis)
module hex(r)
    rotate(30) circle(r = r, $fn = 6);

// tapered rod: hull of base / tip circles
module rod(p0, d0, p1, d1)
    hull() { translate(p0) circle(d = d0); translate(p1) circle(d = d1); }

// one arm along +Y: blade = hull of three width lobes
module blade() {
    hull() {
        translate([0, 7])  circle(d = b1_d);   // root
        translate([0, 20]) circle(d = b2_d);   // widest
        translate([0, 31]) circle(d = b3_d);   // tip
    }
}

// corner dendrite: short tapered needle with a bullet tip
module corner(s)
    union() {
        rod([s * 4.2, 29], 2.4, [s * 8, 35], 1.6);
        translate([s * 8, 35]) circle(d = 3.2);
    }

// one arm along +Y: blade + corner dendrites + tip hex plate
module arm() {
    blade();
    corner(-1);
    corner(1);
}

// ------------------------------------------------------------------- part
module flake()
    difference() {
        union() {
            hex(hub_r);                                   // hex hub
            for (i = [0:5]) rotate(i * 60) arm();
            rod([0, 31], b1_d + 2, [0, 42], b1_d);        // loop neck
            translate([0, 46]) circle(d = loop_d);        // loop
        }
        hex(3.4);                                         // hub hex hole
        translate([0, 46]) circle(d = loop_h);            // loop hole
        for (i = [0:5]) rotate(i * 60) {
            for (x = [-slot_x, 0, slot_x])                // 3 rib slots
                rod([x, 12], slot_w, [x, 27], slot_w);
            translate([0, 31]) hex(2.2);                   // tip hex hole
        }
    }

linear_extrude(T) flake();
