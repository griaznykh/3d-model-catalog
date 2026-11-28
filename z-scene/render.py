"""Put an STL on the desk and render a photo-like image.

  blender -b scene/desk_scene.blend -P scene/render.py -- --stl ps5-horizontal-stand/model.stl

Options (after "--"):
  --stl PATH            model in millimetres (OpenSCAD / slicer export)
  --outdir DIR          where to save (default: the STL's folder) -> render_<view>.jpg
  --views LIST          comma list of: top, side, front, hero, low, detail  (default top,side,front)
  --quality Q           fast (default, <1 min/view, 64 spp + denoise) | high (384 spp, full bounces)
  --color HEX           filament colour, default 2b2d31 (graphite PLA). e.g. f2f0ea white, c8102e red
  --finish NAME         pla | matte | silk | petg   (surface roughness/sheen)
  --layer MM            layer height for visible layer lines (default 0.2, 0 = off)
  --rot DEG             extra rotation of the model around Z (default 0)
  --stand-up            rotate the print so its largest face is vertical (for flat prints)
  --offset X,Y          shift on the desk in metres from the default spot
  --res WxH             resolution (default 1800x1200)
  --samples N           override Cycles max samples
  --fstop F             override auto aperture
  --lens MM             focal length (default 50; detail view uses 85)
  --no-sun              disable the sun streak (overcast look, brighter than before)
  --no-shadow           keep all lights (image stays bright) but cast no shadows
  --extras              show optional props (gamepad)
  --no-post             skip film post-processing (grain, vignette, CA)
  --save-blend PATH     also save the composed .blend (for manual tweaking)
"""
import bpy, bmesh, math, os, sys, argparse, time, tempfile, shutil
from math import radians
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--stl", required=True)
ap.add_argument("--outdir")
ap.add_argument("--views", default="top,side,front")
ap.add_argument("--quality", default="fast", choices=("fast", "high"))
ap.add_argument("--color", default="2b2d31")
ap.add_argument("--finish", default="pla")
ap.add_argument("--layer", type=float, default=0.2)
ap.add_argument("--rot", type=float, default=0.0)
ap.add_argument("--stand-up", action="store_true")
ap.add_argument("--offset", default="0,0")
ap.add_argument("--res", default="1800x1200")
ap.add_argument("--samples", type=int)
ap.add_argument("--fstop", type=float)
ap.add_argument("--lens", type=float)
ap.add_argument("--no-sun", action="store_true")
ap.add_argument("--no-shadow", action="store_true")
ap.add_argument("--extras", action="store_true")
ap.add_argument("--no-post", action="store_true")
ap.add_argument("--save-blend")
a = ap.parse_args(argv)

scene = bpy.context.scene
spot = bpy.data.objects["ProductSpot"]
cam = scene.camera


def hex_lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


# ---------------------------------------------------------------- import + clean mesh
bpy.ops.wm.stl_import(filepath=os.path.abspath(a.stl))
ob = bpy.context.selected_objects[0]
ob.data.transform(ob.matrix_world @ Matrix.Scale(0.001, 4))  # STL is in millimetres
ob.matrix_world = Matrix.Identity(4)
ob.name = "Product"
for c in ob.users_collection:
    c.objects.unlink(ob)
scene.collection.objects.link(ob)

bm = bmesh.new()
bm.from_mesh(ob.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(ob.data)
bm.free()

# layer-line coordinates must be in *print* orientation (as exported), so store them now
ob.data.attributes.new("print_pos", "FLOAT_VECTOR", "POINT")
attr = ob.data.attributes["print_pos"]
for i, v in enumerate(ob.data.vertices):
    attr.data[i].vector = v.co.copy()

# orientation on the desk: longest horizontal side across the frame
if a.stand_up:
    ob.data.transform(Matrix.Rotation(radians(90), 4, "X"))
d = ob.dimensions
rz = radians(90) if d.y > d.x else 0.0
ob.data.transform(Matrix.Rotation(rz + radians(a.rot), 4, "Z"))
ob.data.update()
# centre on the spot, resting on the desk
vs = [v.co for v in ob.data.vertices]
mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
ctr = (mn + mx) / 2
ob.data.transform(Matrix.Translation(Vector((-ctr.x, -ctr.y, -mn.z))))
ox, oy = (float(t) for t in a.offset.split(","))
ob.location = spot.location + Vector((ox, oy, 0.0001))
size = mx - mn

bpy.context.view_layer.objects.active = ob
ob.select_set(True)
try:
    bpy.ops.object.shade_smooth_by_angle(angle=radians(32))
except Exception:
    bpy.ops.object.shade_smooth()

# ---------------------------------------------------------------- printed-plastic material
FIN = {  # roughness, coat, sheen
    "pla": (0.36, 0.0, 0.0),
    "matte": (0.62, 0.0, 0.15),
    "silk": (0.16, 0.0, 0.0),
    "petg": (0.12, 0.25, 0.0),
}[a.finish]
mat = bpy.data.materials.new("Printed_Plastic")
mat.use_nodes = True
nt, N, L = mat.node_tree, mat.node_tree.nodes, mat.node_tree.links
bsdf = next(n for n in N if n.type == "BSDF_PRINCIPLED")
col = hex_lin(a.color)
lum = 0.2126 * col[0] + 0.7152 * col[1] + 0.0722 * col[2]
bsdf.inputs["Base Color"].default_value = (*col, 1)
bsdf.inputs["IOR"].default_value = 1.46
bsdf.inputs["Coat Weight"].default_value = FIN[1]
bsdf.inputs["Sheen Weight"].default_value = FIN[2]
# light filaments scatter a little light inside -> soft, non-CG edges
bsdf.inputs["Subsurface Weight"].default_value = 0.25 if lum > 0.25 else 0.06
bsdf.inputs["Subsurface Radius"].default_value = tuple(max(0.2, c) for c in col)
bsdf.inputs["Subsurface Scale"].default_value = 0.0015

attr_n = N.new("ShaderNodeAttribute"); attr_n.attribute_name = "print_pos"
sep = N.new("ShaderNodeSeparateXYZ"); L.new(attr_n.outputs["Vector"], sep.inputs[0])
tc = N.new("ShaderNodeTexCoord")
# roughness: base value + slight blotchy variation (handling, uneven cooling)
nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40; nz.inputs["Detail"].default_value = 4
L.new(tc.outputs["Object"], nz.inputs["Vector"])
rr = N.new("ShaderNodeMapRange")
rr.inputs["To Min"].default_value = FIN[0] - 0.05; rr.inputs["To Max"].default_value = FIN[0] + 0.07
L.new(nz.outputs["Fac"], rr.inputs["Value"]); L.new(rr.outputs["Result"], bsdf.inputs["Roughness"])

height = None
if a.layer > 0:
    lh = a.layer / 1000.0
    # wobble: a few microns of Z-seam / extrusion irregularity
    wn = N.new("ShaderNodeTexNoise"); wn.inputs["Scale"].default_value = 300; wn.inputs["Detail"].default_value = 2
    L.new(attr_n.outputs["Vector"], wn.inputs["Vector"])
    wob = N.new("ShaderNodeMath"); wob.operation = "MULTIPLY_ADD"
    wob.inputs[1].default_value = lh * 0.25; wob.inputs[2].default_value = 0
    L.new(wn.outputs["Fac"], wob.inputs[0])
    zz = N.new("ShaderNodeMath"); zz.operation = "ADD"
    L.new(sep.outputs["Z"], zz.inputs[0]); L.new(wob.outputs[0], zz.inputs[1])
    dv = N.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = lh
    L.new(zz.outputs[0], dv.inputs[0])
    fr = N.new("ShaderNodeMath"); fr.operation = "FRACT"; L.new(dv.outputs[0], fr.inputs[0])
    # rounded bead profile: sin(pi * t)^0.5
    sn = N.new("ShaderNodeMath"); sn.operation = "MULTIPLY"; sn.inputs[1].default_value = math.pi
    L.new(fr.outputs[0], sn.inputs[0])
    s2 = N.new("ShaderNodeMath"); s2.operation = "SINE"; L.new(sn.outputs[0], s2.inputs[0])
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 0.5
    L.new(s2.outputs[0], pw.inputs[0])
    # walls only: fade layer lines out on up-facing (top skin) surfaces
    nrm = N.new("ShaderNodeVectorTransform"); nrm.vector_type = "NORMAL"
    nrm.convert_from, nrm.convert_to = "WORLD", "OBJECT"
    geo = N.new("ShaderNodeNewGeometry"); L.new(geo.outputs["Normal"], nrm.inputs[0])
    ns = N.new("ShaderNodeSeparateXYZ"); L.new(nrm.outputs[0], ns.inputs[0])
    az = N.new("ShaderNodeMath"); az.operation = "ABSOLUTE"
    L.new(ns.outputs["Z" if not a.stand_up else "Y"], az.inputs[0])
    wall = N.new("ShaderNodeMapRange"); wall.inputs["From Min"].default_value = 0.6
    wall.inputs["From Max"].default_value = 0.9; wall.inputs["To Min"].default_value = 1; wall.inputs["To Max"].default_value = 0
    L.new(az.outputs[0], wall.inputs["Value"])
    lines = N.new("ShaderNodeMath"); lines.operation = "MULTIPLY"
    L.new(pw.outputs[0], lines.inputs[0]); L.new(wall.outputs["Result"], lines.inputs[1])
    # top skin: 45° extrusion lines (0.45 mm pitch), subtle
    dg = N.new("ShaderNodeMath"); dg.operation = "ADD"
    L.new(sep.outputs["X"], dg.inputs[0]); L.new(sep.outputs["Y"], dg.inputs[1])
    dg2 = N.new("ShaderNodeMath"); dg2.operation = "DIVIDE"; dg2.inputs[1].default_value = 0.00045 * 1.4142
    L.new(dg.outputs[0], dg2.inputs[0])
    tsin = N.new("ShaderNodeMath"); tsin.operation = "SINE"
    tmul = N.new("ShaderNodeMath"); tmul.operation = "MULTIPLY"; tmul.inputs[1].default_value = 2 * math.pi
    L.new(dg2.outputs[0], tmul.inputs[0]); L.new(tmul.outputs[0], tsin.inputs[0])
    tw = N.new("ShaderNodeMath"); tw.operation = "MULTIPLY"
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1
    L.new(wall.outputs["Result"], inv.inputs[1])
    L.new(tsin.outputs[0], tw.inputs[0]); L.new(inv.outputs[0], tw.inputs[1])
    tsc = N.new("ShaderNodeMath"); tsc.operation = "MULTIPLY"; tsc.inputs[1].default_value = 0.25
    L.new(tw.outputs[0], tsc.inputs[0])
    hsum = N.new("ShaderNodeMath"); hsum.operation = "ADD"
    L.new(lines.outputs[0], hsum.inputs[0]); L.new(tsc.outputs[0], hsum.inputs[1])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = lh * 0.12
    try:
        bump.inputs["Filter Width"].default_value = 0.1
    except KeyError:
        pass
    L.new(hsum.outputs[0], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    # layer grooves catch a bit of grime/shadow -> very slight darkening in the valleys
    dk = N.new("ShaderNodeMix"); dk.data_type = "RGBA"; dk.blend_type = "MULTIPLY"
    dk.inputs["B"].default_value = (0.82, 0.82, 0.82, 1)
    inv2 = N.new("ShaderNodeMath"); inv2.operation = "SUBTRACT"; inv2.inputs[0].default_value = 1
    L.new(pw.outputs[0], inv2.inputs[1])
    dkf = N.new("ShaderNodeMath"); dkf.operation = "MULTIPLY"
    L.new(inv2.outputs[0], dkf.inputs[0]); L.new(wall.outputs["Result"], dkf.inputs[1])
    dkf2 = N.new("ShaderNodeMath"); dkf2.operation = "MULTIPLY"; dkf2.inputs[1].default_value = 0.6
    L.new(dkf.outputs[0], dkf2.inputs[0])
    L.new(dkf2.outputs[0], dk.inputs["Factor"])
    dk.inputs["A"].default_value = (*col, 1)
    L.new(dk.outputs["Result"], bsdf.inputs["Base Color"])
ob.data.materials.clear()
ob.data.materials.append(mat)

# ---------------------------------------------------------------- scene toggles
if a.no_sun:
    bpy.data.objects["Sun"].hide_render = True
    bpy.data.lights["Window_Sky"].energy *= 1.4
    scene.view_settings.exposure += 0.4  # compensate for the lost sun
if a.no_shadow:
    # the model itself casts no shadow: light (sun, window, HDRI) ignores it,
    # everything stays bright but no dark patch under the product
    ob.visible_shadow = False
    scene.view_settings.exposure += 0.25  # softer look -> lift overall brightness a bit
if a.extras:
    for vl in scene.view_layers:
        vl.layer_collection.children["Props_Optional"].exclude = False
    bpy.data.collections["Props_Optional"].hide_render = False

# keep desk props out of the model's footprint (they are placed for a ~30 cm object)
foot = max(size.x, size.y) / 2 + 0.06
for root in [o for o in bpy.data.objects if o.name.endswith("_ROOT")]:
    if abs(root.location.z - spot.location.z) < 0.1:  # sits on the desk
        dv = root.location.xy - ob.location.xy
        if dv.length < foot + 0.08:
            push = dv.normalized() * (foot + 0.08 - dv.length)
            root.location.x += push.x; root.location.y += push.y

# ---------------------------------------------------------------- quality / speed
cy = scene.cycles
r = scene.render
if a.quality == "fast":  # ~<1 min per view on a 16-thread CPU
    cy.samples = a.samples or 64
    cy.adaptive_threshold = 0.04
    cy.adaptive_min_samples = 16
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces = 6, 3, 3
    cy.transmission_bounces, cy.transparent_max_bounces = 4, 8
    cy.sample_clamp_indirect = 5.0
else:
    cy.samples = a.samples or 384
cy.use_denoising = True
try:
    cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    cy.denoising_prefilter = "ACCURATE"
except (TypeError, AttributeError):
    pass
cy.use_light_tree = True
r.use_persistent_data = True  # BVH/textures built once, reused for every view
rx, ry = (int(t) for t in a.res.lower().split("x"))
r.resolution_x, r.resolution_y, r.resolution_percentage = rx, ry, 100
r.image_settings.file_format = "PNG"
r.image_settings.color_depth = "16"

# ---------------------------------------------------------------- photographic post
def post(src, dst):
    import numpy as np
    import OpenImageIO as oiio
    buf = oiio.ImageBuf(src)
    im = buf.get_pixels(oiio.FLOAT)[..., :3].astype(np.float32)  # display-referred 0..1
    h, w, _ = im.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = (w - 1) / 2, (h - 1) / 2
    nx, ny = (xx - cx) / cx, (yy - cy) / cx
    r2 = nx * nx + ny * ny

    def sample(ch, k):  # radial scale of one channel (lateral chromatic aberration)
        sx, sy = cx + (xx - cx) * k, cy + (yy - cy) * k
        x0 = np.clip(np.floor(sx).astype(int), 0, w - 2); y0 = np.clip(np.floor(sy).astype(int), 0, h - 2)
        fx, fy = np.clip(sx - x0, 0, 1), np.clip(sy - y0, 0, 1)
        c = im[..., ch]
        return (c[y0, x0] * (1 - fx) * (1 - fy) + c[y0, x0 + 1] * fx * (1 - fy)
                + c[y0 + 1, x0] * (1 - fx) * fy + c[y0 + 1, x0 + 1] * fx * fy)
    ca = 0.00045 * (w / 2400)
    out_ = np.stack([sample(0, 1 - ca), im[..., 1], sample(2, 1 + ca)], -1)
    # lens vignetting (cos^4-ish, gentle) in linear light
    lin = np.where(out_ <= 0.04045, out_ / 12.92, ((out_ + 0.055) / 1.055) ** 2.4)
    lin *= (1 - 0.22 * r2 ** 1.1)[..., None]
    # sensor noise: luminance-dependent, slightly soft (demosaic), mostly luma
    rng = np.random.default_rng(7)
    g = rng.standard_normal((h, w)).astype(np.float32)
    g = (g + np.roll(g, 1, 0) + np.roll(g, 1, 1) + np.roll(np.roll(g, 1, 0), 1, 1)) / 2.0
    gc = rng.standard_normal((h, w, 3)).astype(np.float32)
    sigma = 0.006 + 0.012 * np.sqrt(np.clip(lin.mean(-1), 0, 1))
    lin = lin + (g[..., None] * 0.85 + gc * 0.25) * sigma[..., None] * np.maximum(lin, 0.02) ** 0.5
    lin = np.clip(lin, 0, 1)
    srgb = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055)
    o = oiio.ImageBuf(oiio.ImageSpec(w, h, 3, oiio.FLOAT))
    o.set_pixels(oiio.ROI(), np.ascontiguousarray(srgb))
    o.specmod().attribute("Compression", "jpeg:93")
    o.write(dst, oiio.UINT8)



# ---------------------------------------------------------------- camera + render per view
VIEWS = {  # azimuth (deg, 0 = from the front/-Y, + = from the right), elevation (deg), fill factor
    "front": (0, 12, 1.2),
    "side": (68, 16, 1.25),    # from the right: window + plant in the background, side light
    "top": (0, 80, 1.1),       # almost straight down, flat-lay
    "hero": (-28, 26, 1.2),
    "low": (-22, 7, 1.3),
    "detail": (-35, 30, 0.75),
}
cd = cam.data
aspect = rx / ry
center = ob.location + Vector((0, 0, size.z / 2))
radius = 0.5 * size.length
aim = bpy.data.objects.new("CameraAim", None); scene.collection.objects.link(aim)
focus = bpy.data.objects.new("FocusPoint", None); scene.collection.objects.link(focus)
for c in cam.constraints:
    if c.type == "TRACK_TO":
        c.target = aim
cd.dof.use_dof = True
cd.dof.focus_object = focus

outdir = os.path.abspath(a.outdir or os.path.dirname(os.path.abspath(a.stl)))
os.makedirs(outdir, exist_ok=True)
tmpdir = tempfile.mkdtemp(prefix="deskrender_")
if a.save_blend:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save_blend), copy=True)

for view in [v.strip() for v in a.views.split(",") if v.strip()]:
    az, el, fill = VIEWS[view]
    cd.lens = a.lens or (85 if view == "detail" else 50)
    hfov = 2 * math.atan(cd.sensor_width / 2 / cd.lens)
    vfov = 2 * math.atan(math.tan(hfov / 2) / aspect)
    dist = max(radius * fill / math.tan(min(hfov, vfov) / 2), 0.22)
    dirv = Vector((math.sin(radians(az)) * math.cos(radians(el)),
                   -math.cos(radians(az)) * math.cos(radians(el)), math.sin(radians(el))))
    cam.location = center + dirv * dist
    # aim slightly above centre so the desk fills the lower part of the frame (not for top-down)
    lift = (size.z * 0.15 + radius * 0.06) * max(0.0, math.cos(radians(el)))
    aim.location = center + Vector((0, 0, lift))
    focus.location = center + dirv * (radius * 0.25 * math.cos(radians(el)))
    if a.fstop:
        cd.dof.aperture_fstop = a.fstop
    else:  # keep ~the whole object acceptably sharp, background soft
        coc, f = 0.00003, cd.lens / 1000
        want = max(size.x, size.y) * 0.4 * math.cos(radians(el)) + size.z * 2
        n = want * f * f / (2 * coc * dist * dist)
        cd.dof.aperture_fstop = min(max(n, 2.8), 8)
    raw = os.path.join(tmpdir, f"{view}.png")
    r.filepath = raw
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    out = os.path.join(outdir, f"render_{view}.{'png' if a.no_post else 'jpg'}")
    if a.no_post:
        shutil.copy(raw, out)
    else:
        post(raw, out)
    print(f"[render] {view}: {time.time() - t0:.0f}s, dist {dist:.2f} m, f/{cd.dof.aperture_fstop:.1f}, "
          f"{cd.lens:.0f} mm -> {out}")
shutil.rmtree(tmpdir, ignore_errors=True)
