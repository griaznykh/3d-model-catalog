"""Build the photoreal desk scene -> scene/desk_scene.blend

Run:  blender -b --factory-startup -P scene/build_scene.py
Needs scene/assets/ (python3 scene/fetch_assets.py).

Layout (metres, Z up, camera looks roughly toward +Y):
  desk top centre (0,0,0.75), 1.4 x 0.7 m, oak veneer with satin lacquer
  window in the left wall (x=-1.3), sheer curtain, sun patch through the open half
  back wall y=1.7 with a sideboard, books, vase, frame and a tall plant in the corner
  "ProductSpot" empty marks where render.py puts the model.
"""
import bpy, bmesh, math, os
from math import radians
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
OUT = os.path.join(HERE, "desk_scene.blend")

DESK_W, DESK_D, DESK_TOP, DESK_T = 1.40, 0.70, 0.75, 0.03
ROOM_X0, ROOM_X1, ROOM_Y1, ROOM_H = -1.30, 2.50, 1.70, 2.70
WIN_Y0, WIN_Y1, WIN_Z0, WIN_Z1 = -0.70, 1.00, 0.85, 2.35
WALL_T = 0.16


# ---------------------------------------------------------------- helpers
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def box(name, size, loc, col, bevel=0.0, segs=3):
    """Axis-aligned box with world-space box-mapped UVs (1 UV unit = 1 m)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    col.objects.link(ob)
    box_uv(ob)
    if bevel > 0:
        m = ob.modifiers.new("Bevel", "BEVEL")
        m.width, m.segments, m.limit_method = bevel, segs, "ANGLE"
        m.harden_normals = True
        for p in me.polygons:
            p.use_smooth = True
    return ob


def box_uv(ob, size=1.0):
    me = ob.data
    uv = me.uv_layers.new(name="UVMap") if not me.uv_layers else me.uv_layers[0]
    mw = ob.matrix_world.copy()
    mw.translation = ob.location
    for p in me.polygons:
        n = p.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            co = mw @ me.vertices[me.loops[li].vertex_index].co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            uv.data[li].uv = (u / size, v / size)


def principled(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m


def img(nodes, path, non_color=False):
    n = nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(path, check_existing=True)
    if non_color:
        n.image.colorspace_settings.name = "Non-Color"
    n.interpolation = "Cubic"
    return n


def pbr_mat(name, tex_id, scale_m, tint=None, tint_fac=0.0, rough_mul=1.0,
            rough_add=0.0, normal_str=1.0, rotate=0.0):
    """PBR material from a Poly Haven texture folder. scale_m = real size of the texture."""
    d = os.path.join(ASSETS, "textures", tex_id)
    f = lambda m: next(os.path.join(d, x) for x in os.listdir(d) if f"_{m}." in x)
    mat = new_mat(name)
    nt, nodes, links = mat.node_tree, mat.node_tree.nodes, mat.node_tree.links
    bsdf = principled(mat)
    tc = nodes.new("ShaderNodeTexCoord")
    mp = nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / scale_m, 1 / scale_m, 1)
    mp.inputs["Rotation"].default_value[2] = radians(rotate)
    links.new(tc.outputs["UV"], mp.inputs["Vector"])
    diff, rough, nor = img(nodes, f("Diffuse")), img(nodes, f("Rough"), True), img(nodes, f("nor_gl"), True)
    for n in (diff, rough, nor):
        links.new(mp.outputs["Vector"], n.inputs["Vector"])
    col_out = diff.outputs["Color"]
    if tint is not None:
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY" if tint_fac < 0 else "MIX"
        mix.inputs["Factor"].default_value = abs(tint_fac)
        links.new(col_out, mix.inputs["A"])
        mix.inputs["B"].default_value = (*tint, 1)
        col_out = mix.outputs["Result"]
    links.new(col_out, bsdf.inputs["Base Color"])
    rm = nodes.new("ShaderNodeMath")
    rm.operation = "MULTIPLY_ADD"
    rm.inputs[1].default_value = rough_mul
    rm.inputs[2].default_value = rough_add
    rm.use_clamp = True
    links.new(rough.outputs["Color"], rm.inputs[0])
    links.new(rm.outputs[0], bsdf.inputs["Roughness"])
    nm = nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = normal_str
    links.new(nor.outputs["Color"], nm.inputs["Color"])
    links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def append_collection(blend, cname, target, loc, rot_z=0.0, scale=1.0, hide=()):
    """Append a rigged Poly Haven asset, freeze it as static meshes in its authored pose,
    then place it via one empty. (Its armature + geometry-nodes springs reference helper
    empties at the origin, so moving the live rig tears it apart.)"""
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.collections = [cname]
    c = dst.collections[0]
    target.children.link(c)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    meshes = [o for o in c.all_objects if o is not None and o.type == "MESH"
              and not (hide and any(h in o.name for h in hide))]
    for o in meshes:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        mw = o.matrix_world.copy()
        o.modifiers.clear()
        o.data = me
        o.parent = None
        o.matrix_world = mw
    keep = {o.name for o in meshes}
    for o in [o for o in c.all_objects if o is not None and o.name not in keep]:
        bpy.data.objects.remove(o, do_unlink=True)
    root = bpy.data.objects.new(cname + "_ROOT", None)
    root.empty_display_size = 0.1
    target.objects.link(root)
    for o in meshes:
        o.parent = root
    root.location, root.rotation_euler, root.scale = loc, (0, 0, radians(rot_z)), (scale,) * 3
    return root


def place_asset(blend, cname, target, picks, drop=()):
    """Append one Poly Haven collection and place selected parts of it individually.

    Poly Haven sets are laid out as showcases (several variants side by side, doors on
    animation paths ...). Here every object's world transform is baked, parents and
    constraints removed, and each pick = (name_filters, x, y, z_surface, rot_z_deg, scale)
    becomes its own group re-centred on its footprint and set down on z_surface.
    Objects not picked (or matching `drop`) are deleted.
    """
    with bpy.data.libraries.load(blend, link=False) as (src, dst):
        dst.collections = [cname]
    c = dst.collections[0]
    target.children.link(c)
    bpy.context.view_layer.update()
    obs = [o for o in c.all_objects if o is not None]
    mws = {o.name: o.matrix_world.copy() for o in obs}
    for o in obs:
        for k in list(o.constraints):
            o.constraints.remove(k)
        o.parent = None
        o.animation_data_clear()
    for o in obs:
        o.matrix_world = mws[o.name]
    used = set()
    for i, (filters, x, y, z, rot, sc) in enumerate(picks):
        grp = [o for o in obs if o.type == "MESH" and o.name not in used
               and (not filters or any(f in o.name for f in filters))
               and not any(d in o.name for d in drop)]
        used.update(o.name for o in grp)
        pts = [o.matrix_world @ Vector(b) for o in grp for b in o.bound_box]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        root = bpy.data.objects.new(f"{cname}_{i}_ROOT", None)
        root.empty_display_size = 0.05
        target.objects.link(root)
        root.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)
        bpy.context.view_layer.update()
        for o in grp:
            o.parent = root
            o.matrix_parent_inverse = root.matrix_world.inverted()
        root.location = (x, y, z)
        root.rotation_euler = (0, 0, radians(rot))
        root.scale = (sc,) * 3
    for o in obs:
        if o.name not in used:
            bpy.data.objects.remove(o, do_unlink=True)


def asset(name):
    return os.path.join(ASSETS, "models", name, name + ".blend")


# ---------------------------------------------------------------- build
reset()
scene = bpy.context.scene
C_ROOM, C_DESK, C_PROPS, C_LIGHT, C_CAM = (coll(n) for n in ("Room", "Desk", "Props", "Lighting", "Camera"))
C_EXTRA = coll("Props_Optional")  # off by default, render.py --extras turns it on

# --- materials
m_wall = pbr_mat("Wall_Paint", "plastered_wall", 1.6, tint=(0.80, 0.78, 0.74), tint_fac=0.82,
                 rough_mul=0.25, rough_add=0.72, normal_str=0.35)
m_floor = pbr_mat("Floor_Laminate", "laminate_floor_02", 1.7, rough_mul=0.8, rough_add=0.1, rotate=90)
m_oak = pbr_mat("Desk_Oak", "oak_veneer_01", 1.83, rough_mul=0.35, rough_add=0.28, normal_str=0.25)
b = principled(m_oak)  # thin satin lacquer: soft reflections of the model in the desk
b.inputs["Coat Weight"].default_value = 0.35
b.inputs["Coat Roughness"].default_value = 0.22
# micro smudges / wipe marks in the lacquer roughness
nt = m_oak.node_tree
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6; nz.inputs["Detail"].default_value = 8
cr = nt.nodes.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = 0.35; cr.inputs["From Max"].default_value = 0.75
cr.inputs["To Min"].default_value = 0.12; cr.inputs["To Max"].default_value = 0.34
nt.links.new(nz.outputs["Fac"], cr.inputs["Value"]); nt.links.new(cr.outputs["Result"], b.inputs["Coat Roughness"])

m_white = new_mat("Paint_White_Satin")
b = principled(m_white); b.inputs["Base Color"].default_value = (0.82, 0.82, 0.80, 1); b.inputs["Roughness"].default_value = 0.42
m_ceiling = new_mat("Ceiling")
b = principled(m_ceiling); b.inputs["Base Color"].default_value = (0.85, 0.85, 0.84, 1); b.inputs["Roughness"].default_value = 0.9
m_steel = new_mat("Powder_Coat_Black")
b = principled(m_steel); b.inputs["Base Color"].default_value = (0.018, 0.018, 0.02, 1); b.inputs["Roughness"].default_value = 0.48
nt = m_steel.node_tree
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 900; nz.inputs["Detail"].default_value = 2
bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.05
nt.links.new(nz.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])

m_curtain = new_mat("Curtain_Sheer")
nt = m_curtain.node_tree; nodes = nt.nodes
out = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
for n in list(nodes):
    if n.type == "BSDF_PRINCIPLED":
        nodes.remove(n)
tr = nodes.new("ShaderNodeBsdfTranslucent"); tr.inputs["Color"].default_value = (0.92, 0.90, 0.86, 1)
df = nodes.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = (0.85, 0.84, 0.80, 1)
tp = nodes.new("ShaderNodeBsdfTransparent")
m1 = nodes.new("ShaderNodeMixShader"); m1.inputs[0].default_value = 0.55
m2 = nodes.new("ShaderNodeMixShader"); m2.inputs[0].default_value = 0.25
nt.links.new(df.outputs[0], m1.inputs[1]); nt.links.new(tr.outputs[0], m1.inputs[2])
nt.links.new(m1.outputs[0], m2.inputs[1]); nt.links.new(tp.outputs[0], m2.inputs[2])
nt.links.new(m2.outputs[0], out.inputs["Surface"])

m_sky = new_mat("Window_Outside")
nt = m_sky.node_tree; nodes = nt.nodes
for n in list(nodes):
    if n.type == "BSDF_PRINCIPLED":
        nodes.remove(n)
em = nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 6.0
grad_tc = nodes.new("ShaderNodeTexCoord"); sep = nodes.new("ShaderNodeSeparateXYZ")
ramp = nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].color = (0.78, 0.80, 0.78, 1)  # hazy greenery / buildings, blown out
ramp.color_ramp.elements[1].color = (0.80, 0.88, 1.0, 1)   # sky
ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.35, 0.6
nt.links.new(grad_tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Y"], ramp.inputs[0])
nt.links.new(ramp.outputs[0], em.inputs["Color"])
nt.links.new(em.outputs[0], next(n for n in nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])

# --- room shell
W = ROOM_X1 - ROOM_X0
floor = box("Floor", (W + 1, 4.5, 0.02), ((ROOM_X0 + ROOM_X1) / 2, ROOM_Y1 - 2.25, -0.01), C_ROOM)
floor.data.materials.append(m_floor)
ceil = box("Ceiling", (W + 1, 4.5, 0.02), ((ROOM_X0 + ROOM_X1) / 2, ROOM_Y1 - 2.25, ROOM_H + 0.01), C_ROOM)
ceil.data.materials.append(m_ceiling)
walls = [
    box("Wall_Back", (W + 0.4, WALL_T, ROOM_H), ((ROOM_X0 + ROOM_X1) / 2, ROOM_Y1 + WALL_T / 2, ROOM_H / 2), C_ROOM),
    box("Wall_Right", (WALL_T, 4.5, ROOM_H), (ROOM_X1 + WALL_T / 2, ROOM_Y1 - 2.25, ROOM_H / 2), C_ROOM),
]
# left wall with a window opening (4 pieces)
yA, yB = ROOM_Y1 - 4.5, ROOM_Y1
x = ROOM_X0 - WALL_T / 2
walls += [
    box("Wall_Left_A", (WALL_T, WIN_Y0 - yA, ROOM_H), (x, (yA + WIN_Y0) / 2, ROOM_H / 2), C_ROOM),
    box("Wall_Left_B", (WALL_T, yB - WIN_Y1, ROOM_H), (x, (WIN_Y1 + yB) / 2, ROOM_H / 2), C_ROOM),
    box("Wall_Left_Sill", (WALL_T, WIN_Y1 - WIN_Y0, WIN_Z0), (x, (WIN_Y0 + WIN_Y1) / 2, WIN_Z0 / 2), C_ROOM),
    box("Wall_Left_Top", (WALL_T, WIN_Y1 - WIN_Y0, ROOM_H - WIN_Z1), (x, (WIN_Y0 + WIN_Y1) / 2, (WIN_Z1 + ROOM_H) / 2), C_ROOM),
]
for w in walls:
    w.data.materials.append(m_wall)
# skirting boards
for name, size, loc in [
    ("Skirting_Back", (W, 0.015, 0.08), ((ROOM_X0 + ROOM_X1) / 2, ROOM_Y1 - 0.0075, 0.04)),
    ("Skirting_Left_A", (0.015, WIN_Y0 - yA, 0.08), (ROOM_X0 + 0.0075, (yA + WIN_Y0) / 2, 0.04)),
    ("Skirting_Left_B", (0.015, yB - WIN_Y1, 0.08), (ROOM_X0 + 0.0075, (WIN_Y1 + yB) / 2, 0.04)),
    ("Skirting_Left_C", (0.015, WIN_Y1 - WIN_Y0, 0.08), (ROOM_X0 + 0.0075, (WIN_Y0 + WIN_Y1) / 2, 0.04)),
]:
    box(name, size, loc, C_ROOM, bevel=0.003).data.materials.append(m_white)
# window: inner sill, frame, mullion
box("Window_Sill", (0.26, WIN_Y1 - WIN_Y0 + 0.1, 0.025), (ROOM_X0 - 0.05, (WIN_Y0 + WIN_Y1) / 2, WIN_Z0 + 0.0125),
    C_ROOM, bevel=0.004).data.materials.append(m_white)
fx, ft = ROOM_X0 - 0.09, 0.06
ym, zm = (WIN_Y0 + WIN_Y1) / 2, (WIN_Z0 + WIN_Z1) / 2
for name, size, loc in [
    ("Frame_L", (ft, ft, WIN_Z1 - WIN_Z0), (fx, WIN_Y0 + ft / 2, zm)),
    ("Frame_R", (ft, ft, WIN_Z1 - WIN_Z0), (fx, WIN_Y1 - ft / 2, zm)),
    ("Frame_T", (ft, WIN_Y1 - WIN_Y0, ft), (fx, ym, WIN_Z1 - ft / 2)),
    ("Frame_B", (ft, WIN_Y1 - WIN_Y0, ft), (fx, ym, WIN_Z0 + 0.025 + ft / 2)),
    ("Frame_Mullion", (ft, ft * 1.2, WIN_Z1 - WIN_Z0), (fx, ym, zm)),
]:
    box(name, size, loc, C_ROOM, bevel=0.004).data.materials.append(m_white)

# outside: blown-out "daylight" backdrop, seen only by camera & reflections
bpy.ops.mesh.primitive_plane_add(size=1, location=(ROOM_X0 - 3.0, ym, 1.4), rotation=(0, radians(90), 0))
sky = bpy.context.object; sky.name = "Window_Backdrop"; sky.scale = (4, 8, 1)
for c in sky.users_collection:
    c.objects.unlink(sky)
C_LIGHT.objects.link(sky)
sky.data.materials.append(m_sky)
sky.visible_diffuse = False; sky.visible_shadow = False; sky.visible_volume_scatter = False

# sheer curtain over the back half of the window, with folds
cy0, cy1 = ym - 0.05, WIN_Y1 + 0.12
bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=8, size=1)
cur = bpy.context.object; cur.name = "Curtain"
for c in cur.users_collection:
    c.objects.unlink(cur)
C_ROOM.objects.link(cur)
for v in cur.data.vertices:
    u, t = v.co.x + 0.5, v.co.y + 0.5            # 0..1
    yy = cy0 + u * (cy1 - cy0)
    zz = WIN_Z0 - 0.05 + t * (ROOM_H - 0.08 - WIN_Z0)
    fold = 0.035 * math.sin(u * 2 * math.pi * 7.5) + 0.012 * math.sin(u * 2 * math.pi * 19 + 1.3)
    v.co = Vector((ROOM_X0 + 0.07 + fold * (0.6 + 0.4 * t), yy, zz))
for p in cur.data.polygons:
    p.use_smooth = True
cur.location = (0, 0, 0)
cur.data.materials.append(m_curtain)
rod = box("Curtain_Rod", (0.02, WIN_Y1 - WIN_Y0 + 0.5, 0.02), (ROOM_X0 + 0.07, ym, ROOM_H - 0.07), C_ROOM, bevel=0.009, segs=4)
rod.data.materials.append(m_steel)

# --- desk
top = box("Desk_Top", (DESK_W, DESK_D, DESK_T), (0, 0, DESK_TOP - DESK_T / 2), C_DESK, bevel=0.004, segs=4)
top.data.materials.append(m_oak)
lx, ly, tube = DESK_W / 2 - 0.08, DESK_D / 2 - 0.05, 0.04
leg_h = DESK_TOP - DESK_T
for sx in (-1, 1):
    for sy in (-1, 1):
        box(f"Desk_Leg_{sx}_{sy}", (tube, tube, leg_h), (sx * lx, sy * ly, leg_h / 2), C_DESK, bevel=0.003).data.materials.append(m_steel)
    box(f"Desk_Rail_Side_{sx}", (tube, 2 * ly, tube * 0.75), (sx * lx, 0, leg_h - tube * 0.375), C_DESK, bevel=0.003).data.materials.append(m_steel)
box("Desk_Rail_Back", (2 * lx, tube * 0.75, tube * 0.75), (0, ly, leg_h - tube * 0.375), C_DESK, bevel=0.003).data.materials.append(m_steel)

spot = bpy.data.objects.new("ProductSpot", None)
spot.empty_display_type = "ARROWS"; spot.empty_display_size = 0.1
spot.location = (0.02, -0.04, DESK_TOP)
C_DESK.objects.link(spot)

# --- props (Poly Haven, CC0)
# clamp desk lamp: rigged, so it keeps its own hierarchy (appended first, before anything is baked)
append_collection(asset("desk_lamp_arm_01"), "desk_lamp_arm_01", C_PROPS, (-0.55, 0.30, DESK_TOP), 35, 1.0,
                  hide=("wdg_", "geo_top_wire", "geo_middle_wire"))
CAB_TOP = 0.68
CAB_Y = ROOM_Y1 - 0.36
place_asset(asset("modern_wooden_cabinet"), "modern_wooden_cabinet", C_PROPS, [(None, 0.55, CAB_Y, 0, 0, 1)])
# sideboard top: vase, row of books, framed print, plant
place_asset(asset("ceramic_vase_01"), "ceramic_vase_01", C_PROPS, [(None, -0.42, ROOM_Y1 - 0.30, CAB_TOP, 20, 0.75)])
place_asset(asset("decorative_book_set_01"), "decorative_book_set_01", C_PROPS, [
    ([f"cover{n:02d}" for n in range(1, 12)], 0.08, ROOM_Y1 - 0.20, CAB_TOP, 90, 1),
    (["cover16", "cover17", "cover18"], 0.42, ROOM_Y1 - 0.42, CAB_TOP, 97, 1),   # magazines... standing
])
place_asset(asset("standing_picture_frame_01"), "standing_picture_frame_01", C_PROPS,
            [(None, 0.72, ROOM_Y1 - 0.24, CAB_TOP, -6, 1.35)])
place_asset(asset("potted_plant_02"), "potted_plant_02", C_PROPS, [(None, 1.38, CAB_Y + 0.04, CAB_TOP, 30, 0.75)])
# tall plant in the corner by the window
place_asset(asset("pachira_aquatica_01"), "pachira_aquatica_01", C_PROPS,
            [(["_d"], -0.82, ROOM_Y1 - 0.48, 0, 40, 1.05)])
# desk: clamp lamp on the back edge, pencil cup, note pads + glasses
place_asset(asset("stationery_supplies"), "stationery_supplies", C_PROPS, [
    (["pencil_used"], 0.36, 0.17, DESK_TOP, -58, 1),
], drop=("eraser", "pencilcup"))
place_asset(asset("office_notepads"), "office_notepads", C_PROPS, [
    (["yellow_pad"], 0.50, -0.10, DESK_TOP, -14, 1),
    (["sticky_stack"], 0.40, 0.12, DESK_TOP, 21, 1),
])
place_asset(asset("round_spectacles"), "round_spectacles", C_PROPS, [(None, 0.53, -0.08, DESK_TOP + 0.007, 200, 1)])
place_asset(asset("gamepad"), "gamepad", C_EXTRA, [(None, -0.36, -0.14, DESK_TOP, 25, 1)])
C_EXTRA.hide_render = True
for vl in scene.view_layers:
    vl.layer_collection.children["Props_Optional"].exclude = True
for c in bpy.data.collections:  # Poly Haven rig widget collections
    if c.name.startswith(("wdg_", "hooks", "hlp_")):
        c.hide_render = True
        for ob in c.objects:
            ob.hide_render = True

# --- lighting
# key: daylight through the window (soft area light in the opening, light portal for the world)
win = bpy.data.lights.new("Window_Sky", "AREA")
win.shape = "RECTANGLE"; win.size, win.size_y = WIN_Y1 - WIN_Y0, WIN_Z1 - WIN_Z0
win.energy = 900; win.color = (0.93, 0.96, 1.0)
o = bpy.data.objects.new("Window_Sky", win); C_LIGHT.objects.link(o)
o.location = (ROOM_X0 - WALL_T - 0.02, ym, zm); o.rotation_euler = (0, radians(90), 0)
o.visible_camera = False; o.visible_glossy = True
# sun streak through the open half of the window
sun = bpy.data.lights.new("Sun", "SUN")
sun.energy = 3.2; sun.angle = radians(1.2); sun.color = (1.0, 0.93, 0.84)
o = bpy.data.objects.new("Sun", sun); C_LIGHT.objects.link(o)
o.rotation_euler = Vector((1.0, 0.25, -0.75)).to_track_quat("-Z", "Y").to_euler()  # through the window onto the desk
# soft room bounce from the open side (camera side) -- ceiling light off, just ambience
amb = bpy.data.lights.new("Room_Fill", "AREA")
amb.shape = "RECTANGLE"; amb.size, amb.size_y = 2.0, 1.2; amb.energy = 60; amb.color = (1.0, 0.95, 0.88)
o = bpy.data.objects.new("Room_Fill", amb); C_LIGHT.objects.link(o)
o.location = (0.6, -2.0, 1.9); o.rotation_euler = (radians(-65), 0, 0)
o.visible_camera = False; o.visible_glossy = False

# world: real interior HDRI, low – reflections & ambience from behind the camera
world = bpy.data.worlds.new("World"); scene.world = world; world.use_nodes = True
wn = world.node_tree.nodes
bg = next(n for n in wn if n.type == "BACKGROUND"); bg.inputs["Strength"].default_value = 0.35
env = wn.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(ASSETS, "hdri", "lythwood_room.hdr"))
world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])

# --- camera (render.py re-aims it at the model)
cam_d = bpy.data.cameras.new("Camera")
cam_d.lens = 50; cam_d.sensor_width = 36; cam_d.sensor_fit = "HORIZONTAL"
cam_d.dof.use_dof = True; cam_d.dof.aperture_fstop = 5.6; cam_d.dof.focus_object = spot
cam_d.dof.aperture_blades = 7; cam_d.dof.aperture_rotation = radians(10)
cam = bpy.data.objects.new("Camera", cam_d); C_CAM.objects.link(cam)
cam.location = (-0.25, -0.75, 1.05)
tr = cam.constraints.new("TRACK_TO"); tr.target = spot; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
scene.camera = cam

# --- render settings
r = scene.render
try:
    r.engine = "CYCLES"
except TypeError as e:
    print(e)
cy = scene.cycles
cy.device = "CPU"
cy.samples = 384; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.012
cy.use_denoising = True
try:
    cy.denoiser = "OPENIMAGEDENOISE"
except TypeError:
    pass
cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces = 10, 5, 6, 8
cy.transparent_max_bounces = 16
cy.sample_clamp_indirect = 8.0
cy.caustics_reflective = cy.caustics_refractive = False
cy.blur_glossy = 1.0
r.resolution_x, r.resolution_y, r.resolution_percentage = 2400, 1600, 100  # 3:2 like a DSLR
r.film_transparent = False
vs = scene.view_settings
for name in ("AgX", "Filmic"):
    try:
        vs.view_transform = name; break
    except TypeError:
        pass
try:
    vs.look = "AgX - Base Contrast"
except TypeError:
    pass
vs.exposure = 0.5
scene.unit_settings.system = "METRIC"

bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
bpy.ops.file.make_paths_relative()  # portable: textures resolve relative to the .blend
bpy.ops.wm.save_mainfile(compress=True)
print("saved", OUT)
