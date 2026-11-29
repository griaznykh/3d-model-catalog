// Snowflake pack: all 4 snowflake ornaments on one plate
// ------------------------------------------------------------
// Combined file merging snowflake-1 .. snowflake-4:
//   * snowflake-1: flat 6-arm snowflake, two branch levels, hanging loop;
//   * snowflake-2: dendrite "stellar plate" crystal with hex tip plates;
//   * snowflake-3: open fern dendrite, airy openwork with pierced plates;
//   * snowflake-4: sectored stellar plate with wide blades and rib slots.
//
// Each flake is a namespaced module with its own local parameters
// (shared helpers `rod` / `hex` are defined once at the top). Flakes are
// laid out in a row with gaps; each keeps its own built-in hanging loop.
// Every model prints flat on the bed: single extruded 2D outline ->
// vertical surfaces only, no supports, no bridges.
//
// Flake footprint (approx, per original files):
//   1: 80 x 95.5 mm   2: 77 x 91.5 mm   3: 75 x 90 mm   4: 75 x 75 mm
//
// Print: PLA/PETG, 0.4 nozzle, 0.2 layer, 2-3 perimeters, 10-15% infill,
//        no supports. Thread a ribbon through the top loop of each flake.

/* [Layout] */
gap = 15;   // horizontal gap between adjacent flakes, mm

/* [Print parameters] */
nozzle = 0.4;
layer  = 0.2;

/* [Hanging loop, shared geometry convention] */
loop_d = 11;           // loop outer diameter
loop_h = 4.5;          // loop hole diameter

// ------------------------------------------------------------ helper modules
// pointy-top hexagon (vertex on the +Y axis)
module hex(r)
    rotate(30) circle(r = r, $fn = 6);

// tapered rod: hull of base / tip circles
module rod(p0, d0, p1, d1)
    hull() { translate(p0) circle(d = d0); translate(p1) circle(d = d1); }

// ----------------------------------------------------------------- snowflake-1
// Flat snowflake: two levels of branches, widths multiples of nozzle.
module snowflake_1() {
    T    = 16 * layer;                 // 3.2  flat thickness
    R    = 40;                         // arm tip radius
    hub_d   = 13;                      // central hub diameter
    wall    = 10 * nozzle;             // 4.0  spine width
    b1 = [17, 15, 8 * nozzle];         // branch level 1: [y base, length, width]
    b2 = [31,  9, 7 * nozzle];         // branch level 2

    module arm() {
        rod([0, 4], wall, [0, R - 8], wall);        // spine
        rod([0, R - 8], wall, [0, R], 6 * nozzle);  // tapered tip
        for (s = [-1, 1]) {                         // branches at +-60 deg
            rod([0, b1[0]], b1[2],
                [s * sin(60) * b1[1], b1[0] + cos(60) * b1[1]], b1[2] / 2);
            rod([0, b2[0]], b2[2],
                [s * sin(60) * b2[1], b2[0] + cos(60) * b2[1]], b2[2] / 2);
        }
    }

    module flake()
        difference() {
            union() {
                circle(d = hub_d);
                for (i = [0:5]) rotate(i * 60) arm();
                rod([0, R - 6], wall, [0, R + 5], wall);               // loop neck
                translate([0, R + loop_d / 2 - 0.5]) circle(d = loop_d);
            }
            translate([0, R + loop_d / 2 - 0.5]) circle(d = loop_h);
        }

    linear_extrude(T) flake();
}

// ----------------------------------------------------------------- snowflake-2
// Dendrite "stellar plate": lace hub, fern branches, hex tip plates.
module snowflake_2() {
    T       = 16 * layer;              // 3.2  flat thickness
    R_tip   = 31;                      // arm tip plate center distance
    plate_r = 7.5;                     // hex plate circumradius (tip plates)
    hub_r   = 9.5;                     // hub hex circumradius
    hole_r  = 2.6;                     // decorative hex holes (hub + plates)
    b2_y    = 22;                      // short upper branch pair base

    module branch(len, d0, d1) {
        rod([0, 0], d0, [0, len], d1);
        for (s = [-1, 1])
            translate([0, len * 0.5]) rotate(s * 55)
                rod([0, 0], 2.6, [0, len * 0.45], 1.6);
    }

    module arm() {
        rod([0, 6], 5.6, [0, R_tip], 3.6);
        translate([0, R_tip]) hex(plate_r);
        for (s = [-1, 1]) {
            translate([0, 13]) rotate(s * 60) branch(12, 3.2, 2.0);
            translate([0, b2_y]) rotate(s * 60) rod([0, 0], 2.8, [0, 5], 1.6);
        }
    }

    module flake()
        difference() {
            union() {
                hex(hub_r);
                for (i = [0:5]) rotate(i * 60) arm();
                rod([0, 36.5], 10 * nozzle, [0, 44], 10 * nozzle);      // loop neck
                translate([0, 47.5]) circle(d = loop_d);
            }
            translate([0, 47.5]) circle(d = loop_h);
            hex(hole_r);
            for (i = [0:5]) rotate(i * 60) translate([0, R_tip]) hex(hole_r);
        }

    linear_extrude(T) flake();
}

// ----------------------------------------------------------------- snowflake-3
// Open fern dendrite: airy openwork, slender spines, pierced hex plates.
module snowflake_3() {
    T       = 16 * layer;              // 3.2  flat thickness
    R_tip   = 31;                      // arm tip plate center distance
    plate_r = 6.2;                      // hex plate circumradius (tip plates)
    hub_r   = 8.0;                      // hub hex circumradius

    module sprig(len, d0) {
        rod([0, 0], d0, [0, len], 1.6);
        translate([0, len * 0.55]) rotate( 52) rod([0, 0], 1.6, [0, len * 0.40], 1.2);
        translate([0, len * 0.55]) rotate(-52) rod([0, 0], 1.6, [0, len * 0.40], 1.2);
    }

    module arm() {
        rod([0, 4], 4.4, [0, R_tip], 2.4);                  // slender spine
        translate([0, R_tip]) hex(plate_r);                 // tip plate
        for (s = [-1, 1]) {
            translate([0, 14]) rotate(s * 62) sprig(12, 2.4); // main branch
            translate([0, 21]) rotate(s * 64) sprig(6, 2.0);  // short branch
        }
    }

    module flake()
        difference() {
            union() {
                hex(hub_r);                                 // small hex hub
                for (i = [0:5]) rotate(i * 60) arm();
                rod([0, 36], 4.0, [0, 44], 4.0);            // loop neck
                translate([0, 49]) circle(d = loop_d);       // loop
            }
            hex(2.8);                                       // hub hex hole
            for (i = [0:5]) rotate(i * 60)
                translate([0, R_tip]) hex(2.2);             // tip plate holes
            translate([0, 49]) circle(d = loop_h);          // loop hole
        }

    linear_extrude(T) flake();
}

// ----------------------------------------------------------------- snowflake-4
// Sectored stellar plate: wide blades, rib slots, corner dendrites.
module snowflake_4() {
    T      = 16 * layer;               // 3.2  flat thickness
    hub_r  = 9.0;                      // hub hex circumradius
    b1_d   = 8 * nozzle;               // 3.2  blade root width
    b2_d   = 60 * nozzle;             // 24.0 blade max width
    b3_d   = 32.5 * nozzle;           // 13.0 blade tip width
    slot_w = 4 * nozzle;              // 1.6  rib slot width
    slot_x = 12.5 * nozzle;           // 5.0  rib slot offset from axis

    module blade() {
        hull() {
            translate([0, 7])  circle(d = b1_d);   // root
            translate([0, 20]) circle(d = b2_d);   // widest
            translate([0, 31]) circle(d = b3_d);   // tip
        }
    }

    module corner(s)
        union() {
            rod([s * 4.2, 29], 2.4, [s * 8, 35], 1.6);
            translate([s * 8, 35]) circle(d = 3.2);
        }

    module arm() {
        blade();
        corner(-1);
        corner(1);
    }

    module flake()
        difference() {
            union() {
                hex(hub_r);                                  // hex hub
                for (i = [0:5]) rotate(i * 60) arm();
                rod([0, 31], b1_d + 2, [0, 42], b1_d);       // loop neck
                translate([0, 46]) circle(d = loop_d);        // loop
            }
            hex(3.4);                                        // hub hex hole
            translate([0, 46]) circle(d = loop_h);            // loop hole
            for (i = [0:5]) rotate(i * 60) {
                for (x = [-slot_x, 0, slot_x])               // 3 rib slots
                    rod([x, 12], slot_w, [x, 27], slot_w);
                translate([0, 31]) hex(2.2);                  // tip hex hole
            }
        }

    linear_extrude(T) flake();
}

// ----------------------------------------------------------------------- pack
// 2 x 2 grid, uniform spacing and centered group:
//   * horizontal gap between the two flakes of each row      = `gap`;
//   * vertical gap between the stacked flakes of each column  = `gap`;
//   * every column stack is centered on Y = 0, every row on X = 0,
//     so the whole pack's bounding box is centered on the origin.
//
// Measured geometry per flake (mm), from a rendered STL:
//   [half_width, half_height, Y offset of the bbox center]
f1 = [35.82, 45.78,  4.64];   // snowflake-1
f2 = [33.34, 45.71,  7.21];   // snowflake-2
f3 = [32.22, 45.81,  8.61];   // snowflake-3
f4 = [35.91, 44.45,  6.97];   // snowflake-4

// place a flake so that its bounding-box center lands exactly on (x, y)
module place(x, y, hy)
    translate([x, y - hy, 0]) children();

module pack() {
    // row X centers: row centered on X=0, horizontal gap `gap`
    x1 = -(f2[0] + gap / 2);   // row 1 left  (snowflake-1)
    x2 =  (f1[0] + gap / 2);   // row 1 right (snowflake-2)
    x3 = -(f4[0] + gap / 2);   // row 2 left  (snowflake-3)
    x4 =  (f3[0] + gap / 2);   // row 2 right (snowflake-4)
    // column Y centers: each stack centered on Y=0, vertical gap `gap`
    y1 =  (f3[1] + gap / 2);   // col 1 top    (snowflake-1)
    y3 = -(f1[1] + gap / 2);   // col 1 bottom (snowflake-3)
    y2 =  (f4[1] + gap / 2);   // col 2 top    (snowflake-2)
    y4 = -(f2[1] + gap / 2);   // col 2 bottom (snowflake-4)

    // row 1
    place(x1, y1, f1[2]) snowflake_1();
    place(x2, y2, f2[2]) snowflake_2();
    // row 2
    place(x3, y3, f3[2]) snowflake_3();
    place(x4, y4, f4[2]) snowflake_4();
}

pack();
