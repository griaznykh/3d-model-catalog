// PS5 Slim (CFI-2000) horizontal stand
// ------------------------------------------------------------
// Console: 358 x 96 x 216 mm (80 mm Digital) (W x H x D). Two feet, standing on edge under the console:
// the console rests on the support edge between the end hooks, the hooks clip over
// the front and back edges of the console.
//
// FIT: support edge, hooks and thickness are traced 1:1 from the
// reference file in this folder (PS5_SLIM_honeycomb_remix.3mf), which is proven on the console:
// hook slot bottoms 217.3 mm (A) / 215.8 mm (B) apart -> console depth 216 mm.
//   A: disc-side foot (tall end), 66.4 x 225.7 x 15 mm
//   B: foot with flat floor edge (reference cut-outs filled), 51.6 x 222.8 x 15 mm
// The base model ../ps5-horizontal-stand (original PS5) can NOT simply be shortened
// for this console: its support edge follows the curved side of the original PS5.
//
// Design (same as ../ps5-horizontal-stand/model.scad):
//   * modelled honeycomb cells through the whole foot, filleted, slivers filtered;
//   * all surfaces vertical or flat -> no supports, no bridges;
//   * wall / rib / skirt thicknesses are multiples of nozzle width & layer height;
//   * 0.4 mm elephant-foot chamfer, rounded top outer edge;
//   * pure union of extruded 2D layers -> clean F5 preview.
//
// part = "a" | "b"   (reference coordinates, z centred)
//        "print"     (both feet flat on the bed, fits 256 x 256)
//
// Print: PLA/PETG, 0.4 nozzle, 0.2 layer, 3 perimeters, 15% infill, no supports.

part = "print";

/* [Print parameters] */
nozzle  = 0.4;
layer   = 0.2;
wall    = 5 * nozzle;    // 2.0  outer wall
rib     = 4 * nozzle;    // 1.6  honeycomb rib
H       = 15;            // foot thickness (as reference)
plate_t = 0;             // no skirt on the Slim feet

/* [Pattern] */
cell    = 9.0;           // honeycomb cell across-flats
cell_r  = 1.4;           // cell corner fillet / sliver filter radius

/* [Edges] */
foot_ch = 0.4;           // elephant-foot chamfer at bed
top_r   = 0.8;           // rounding of top outer edge
plate_r = 0.6;           // rounding of skirt edge

$fn = 32;

// ------------------------------------------------- reference profiles (traced)
A_BEAM = [[-5.93, -21.17], [0.85, 32.61], [-1.23, 32.89], [2.51, 57.01], [4.97, 56.63], [5.54, 59.72], [6.21, 62.8], [6.81, 65.2], [7.52, 67.59], [8.39, 70.19], [9.66, 73.64], [13.34, 82.9], [14.88, 86.49], [16.62, 90.24], [18.44, 93.89], [20.33, 97.44], [22.31, 100.89], [24.64, 104.66], [25.95, 106.57], [27.33, 108.43], [29.47, 107.92], [29.92, 107.68], [30.19, 107.26], [30.24, 106.93], [30.18, 106.6], [29.95, 105.98], [30.26, 105.74], [30.63, 105.66], [31.15, 105.72], [31.54, 105.84], [31.85, 106.04], [33.17, 109.6], [33.19, 109.92], [33.1, 110.24], [32.52, 111.25], [32.09, 111.66], [31.56, 111.93], [26.4, 112.87], [25.0, 112.85], [23.6, 112.72], [22.21, 112.48], [20.83, 112.12], [19.48, 111.65], [18.17, 111.07], [16.91, 110.39], [15.32, 109.32], [13.84, 108.07], [12.84, 107.05], [11.93, 105.96], [11.11, 104.79], [10.38, 103.55], [9.75, 102.27], [9.24, 100.94], [8.98, 100.12], [-32.65, -74.52], [-32.94, -75.97], [-33.12, -77.44], [-33.19, -78.94], [-33.15, -80.45], [-32.99, -81.97], [-32.72, -83.47], [-32.34, -84.95], [-31.84, -86.39], [-31.24, -87.78], [-30.4, -89.35], [-29.41, -90.86], [-28.48, -92.06], [-27.46, -93.18], [-26.36, -94.21], [-25.18, -95.17], [-23.92, -96.04], [-22.6, -96.81], [-21.24, -97.48], [-19.83, -98.03], [-18.74, -98.38], [31.38, -112.83], [31.85, -112.85], [32.15, -112.75], [32.4, -112.55], [32.62, -112.14], [33.16, -110.24], [33.17, -109.77], [31.97, -105.34], [31.88, -105.13], [31.73, -104.96], [31.42, -104.8], [30.84, -104.67], [30.49, -104.73], [30.2, -104.95], [30.08, -105.15], [30.03, -105.39], [30.32, -108.0], [30.29, -108.29], [30.16, -108.48], [29.86, -108.65], [28.74, -108.9], [28.55, -108.86], [28.44, -108.76], [27.82, -107.37], [27.12, -106.08], [26.31, -104.8], [25.39, -103.54], [24.34, -102.29], [23.15, -101.04], [21.82, -99.78], [20.32, -98.5], [18.62, -97.19], [16.69, -95.81], [14.54, -94.39], [12.18, -92.97], [9.73, -91.59], [5.56, -89.41], [-4.27, -84.54], [-5.51, -83.86], [-6.63, -83.15], [-8.07, -82.08], [-8.72, -81.49], [-9.51, -80.66], [-9.99, -80.07], [-10.66, -79.07], [-11.24, -78.0], [-11.72, -76.85], [-12.1, -75.67], [-12.36, -74.47], [-12.5, -73.26]];
// foot B: the three floor cut-outs of the reference are filled -> flat floor edge
// (straight line through the reference feet, like the original-PS5 stand)
B_BEAM = [[16.69, -102.14], [14.84, -95.73], [13.97, -92.44], [12.42, -85.83], [11.7, -82.39], [11.07, -79.05], [10.5, -75.7], [9.98, -72.34], [9.52, -68.92], [8.77, -62.25], [8.15, -55.4], [7.65, -48.63], [7.26, -41.9], [6.93, -35.11], [6.42, -21.45], [6.05, -7.91], [5.91, -1.15], [5.82, 5.76], [5.79, 12.48], [5.83, 19.34], [6.09, 39.62], [6.35, 53.21], [6.82, 66.79], [7.75, 87.16], [8.28, 97.37], [8.7, 107.52], [8.71, 107.7], [11.06, 107.7], [11.3, 105.89], [11.54, 105.47], [11.8, 105.28], [12.1, 105.18], [12.76, 105.18], [13.06, 105.28], [13.42, 105.58], [13.59, 106.01], [13.61, 110.48], [13.46, 110.94], [13.25, 111.19], [12.97, 111.35], [12.56, 111.42], [-6.72, 110.55], [-8.51, 110.39], [-10.28, 110.06], [-12.01, 109.58], [-13.69, 108.95], [-15.31, 108.17], [-16.86, 107.24], [-17.57, 106.72], [-18.31, 106.18], [-19.66, 105.0], [-20.9, 103.69], [-22.02, 102.29], [-23.01, 100.78], [-23.86, 99.2], [-24.56, 97.54], [-25.11, 95.83], [-25.5, 94.07], [-25.74, 92.29], [-25.81, 90.49], [-25.12, -91.5], [-25.04, -93.24], [-24.8, -94.97], [-24.42, -96.67], [-23.89, -98.33], [-23.22, -99.94], [-22.41, -101.48], [-21.46, -102.95], [-20.4, -104.33], [-19.21, -105.61], [-17.93, -106.78], [-16.54, -107.84], [-15.06, -108.77], [-14.3, -109.17], [-13.51, -109.57], [-11.9, -110.23], [-10.24, -110.75], [-8.53, -111.13], [-6.8, -111.35], [-5.06, -111.42], [24.17, -111.33], [24.48, -111.28], [24.87, -111.04], [25.06, -110.79], [25.16, -110.49], [25.8, -106.6], [25.77, -106.17], [25.57, -105.79], [25.3, -105.56], [25.15, -105.49], [23.95, -105.28], [23.49, -105.31], [23.21, -105.45], [22.99, -105.67], [22.84, -105.95], [22.48, -108.09], [18.64, -108.09], [17.72, -105.38]];

// ---------------------------------------------------------------- helpers
// honeycomb cells, flats facing ±x
module honeycomb(x0, y0, nx, ny) {
    p  = cell + rib;
    dy = p * sin(60);
    for (j = [-ny:ny], i = [-nx:nx])
        translate([x0 + i * p + ((j % 2 == 0) ? 0 : p / 2), y0 + j * dy])
            rotate(30) circle(d = cell / cos(30), $fn = 6);
}

// cells clipped to the inside of the walls; opening (offset -r/+r) fillets
// every corner and drops cells too narrow to print cleanly
module cells(outline, x0, y0) {
    offset(r = cell_r) offset(delta = -cell_r)
        intersection() {
            offset(delta = -wall) polygon(outline);
            honeycomb(x0, y0, 8, 14);
        }
}

module slab(z0, z1) translate([0, 0, z0]) linear_extrude(z1 - z0) children();

function sort_u(v) = len(v) == 0 ? [] :
    let(m = min(v), rest = [for (x = v) if (x > m + 0.01) x]) concat([m], sort_u(rest));

function bbc(P) = [(min([for (p = P) p[0]]) + max([for (p = P) p[0]])) / 2, 0];

// one foot in PRINT orientation (skirt / first face on z = 0), built as a stack of
// 2D layers (union only -> clean preview): footprint at that height minus cells.
//   beam  : full-thickness profile (support edge + hooks + floor edge)
//   plate : skirt profile of the first pt mm ([] = no skirt)
module foot(beam, plate, h, pt) {
    c  = bbc(beam);
    n  = 4;
    zs = concat([for (i = [0:n]) foot_ch * i / n],
                pt > 0 ? [for (i = [0:n]) pt - plate_r + plate_r * sin(90 * i / n)] : [],
                [for (i = [0:n]) h - top_r + top_r * sin(90 * i / n)]);
    z = [for (v = sort_u(zs)) if (v >= 0 && v <= h) v];
    for (i = [0:len(z) - 2]) {
        za = z[i]; zb = z[i + 1]; zm = (za + zb) / 2;
        ch = zm < foot_ch ? foot_ch - zm : 0;
        pr = pt > 0 && zm > pt - plate_r ? plate_r * (1 - cos(asin(min(1, (zm - pt + plate_r) / plate_r)))) : 0;
        tr = zm > h - top_r ? top_r * (1 - cos(asin(min(1, (zm - h + top_r) / top_r)))) : 0;
        slab(za, zb)
            difference() {
                offset(delta = -ch) union() {
                    offset(delta = -tr) polygon(beam);
                    if (pt > 0 && zm < pt) offset(delta = -pr) polygon(plate);
                }
                cells(beam, c[0], c[1]);
            }
    }
}

// ------------------------------------------------------------------ parts
module a_print() foot(A_BEAM, [], H, 0);
module b_print() foot(B_BEAM, [], H, 0);

if (part == "a") translate([0, 0, -H / 2]) a_print();
else if (part == "b") translate([0, 0, -H / 2]) b_print();
else { translate([-30, 0, 0]) a_print(); translate([35, 0, 0]) b_print(); }
