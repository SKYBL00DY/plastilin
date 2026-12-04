import bpy
import bmesh
import math
from mathutils import Vector, Matrix, noise
from bpy_extras import anim_utils

# Очистка сцены
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)

for mesh in list(bpy.data.meshes):
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)

col_name = "Figurine_Cylinders"
col = bpy.data.collections.get(col_name) or bpy.data.collections.new(col_name)
if col.name not in bpy.context.scene.collection.children:
    bpy.context.scene.collection.children.link(col)


def srgb_to_linear(hex_str):
    hex_str = hex_str.lstrip("#")
    vals = [int(hex_str[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    lin = []
    for c in vals:
        if c <= 0.04045:
            lin.append(c / 12.92)
        else:
            lin.append(((c + 0.055) / 1.055) ** 2.4)
    return (lin[0], lin[1], lin[2], 1.0)


# --- 1. МАТЕРИАЛЫ ПЕРСОНАЖА ---
def create_body_material(name="Plasticine_Night_Purple_HandSculpted"):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new(type="ShaderNodeOutputMaterial")
    out.location = (1120, 0)

    bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
    bsdf.location = (800, 0)

    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = 0.62
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.40
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.28
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.05
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.025

    tex_coord = nodes.new(type="ShaderNodeTexCoord")
    tex_coord.location = (-980, 0)

    noise_node = nodes.new(type="ShaderNodeTexNoise")
    noise_node.location = (-660, 140)
    noise_node.inputs["Scale"].default_value = 2.6
    noise_node.inputs["Detail"].default_value = 6.0
    noise_node.inputs["Roughness"].default_value = 0.58
    noise_node.inputs["Distortion"].default_value = 2.2

    ramp = nodes.new(type="ShaderNodeValToRGB")
    ramp.location = (-260, 150)
    elems = ramp.color_ramp.elements
    ramp.color_ramp.interpolation = 'LINEAR'

    elems[0].position = 0.24
    elems[0].color = (0.015, 0.015, 0.022, 1.0)
    elems[1].position = 0.38
    elems[1].color = srgb_to_linear("#1a0030")
    e3 = elems.new(0.50)
    e3.color = srgb_to_linear("#3e006e")
    e4 = elems.new(0.62)
    e4.color = srgb_to_linear("#8400e6")
    e5 = elems.new(0.74)
    e5.color = (0.08, 0.42, 0.90, 1.0)
    e6 = elems.new(0.85)
    e6.color = (0.018, 0.018, 0.025, 1.0)

    thumb_noise = nodes.new(type="ShaderNodeTexNoise")
    thumb_noise.location = (-660, -120)
    thumb_noise.inputs["Scale"].default_value = 9.5
    thumb_noise.inputs["Detail"].default_value = 5.0
    thumb_noise.inputs["Roughness"].default_value = 0.60
    thumb_noise.inputs["Distortion"].default_value = 0.8

    micro_noise = nodes.new(type="ShaderNodeTexNoise")
    micro_noise.location = (-660, -340)
    micro_noise.inputs["Scale"].default_value = 28.0
    micro_noise.inputs["Detail"].default_value = 8.0
    micro_noise.inputs["Roughness"].default_value = 0.72

    mix_height = nodes.new(type="ShaderNodeMix")
    mix_height.data_type = 'FLOAT'
    mix_height.location = (-260, -220)
    mix_height.inputs["Factor"].default_value = 0.55

    rough_map = nodes.new(type="ShaderNodeMapRange")
    rough_map.location = (240, -100)
    rough_map.inputs["From Min"].default_value = 0.25
    rough_map.inputs["From Max"].default_value = 0.75
    rough_map.inputs["To Min"].default_value = 0.52
    rough_map.inputs["To Max"].default_value = 0.76

    bump = nodes.new(type="ShaderNodeBump")
    bump.location = (480, -240)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.014

    links.new(tex_coord.outputs["Object"], noise_node.inputs["Vector"])
    links.new(noise_node.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    links.new(tex_coord.outputs["Object"], thumb_noise.inputs["Vector"])
    links.new(tex_coord.outputs["Object"], micro_noise.inputs["Vector"])
    links.new(thumb_noise.outputs["Fac"], mix_height.inputs["A"])
    links.new(micro_noise.outputs["Fac"], mix_height.inputs["B"])

    links.new(mix_height.outputs["Result"], rough_map.inputs["Value"])
    if "Roughness" in bsdf.inputs:
        links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])

    links.new(mix_height.outputs["Result"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_face_white_material(name="Plasticine_Face_White"):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new(type="ShaderNodeOutputMaterial")
    out.location = (700, 0)

    bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
    bsdf.location = (400, 0)

    if "Base Color" in bsdf.inputs:
        bsdf.inputs["Base Color"].default_value = (0.93, 0.92, 0.89, 1.0)
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = 0.60
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.04

    tex_coord = nodes.new(type="ShaderNodeTexCoord")
    tex_coord.location = (-400, -100)

    micro_noise = nodes.new(type="ShaderNodeTexNoise")
    micro_noise.location = (-180, -100)
    micro_noise.inputs["Scale"].default_value = 24.0
    micro_noise.inputs["Detail"].default_value = 6.0
    micro_noise.inputs["Roughness"].default_value = 0.68

    bump = nodes.new(type="ShaderNodeBump")
    bump.location = (100, -140)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.006

    links.new(tex_coord.outputs["Object"], micro_noise.inputs["Vector"])
    links.new(micro_noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_brow_material(name="Plasticine_Brow_Dark"):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new(type="ShaderNodeOutputMaterial")
    out.location = (700, 0)

    bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
    bsdf.location = (400, 0)

    if "Base Color" in bsdf.inputs:
        bsdf.inputs["Base Color"].default_value = (0.015, 0.015, 0.022, 1.0)
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = 0.62
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.22

    tex_coord = nodes.new(type="ShaderNodeTexCoord")
    tex_coord.location = (-400, -100)

    micro_noise = nodes.new(type="ShaderNodeTexNoise")
    micro_noise.location = (-180, -100)
    micro_noise.inputs["Scale"].default_value = 24.0
    micro_noise.inputs["Detail"].default_value = 6.0
    micro_noise.inputs["Roughness"].default_value = 0.68

    bump = nodes.new(type="ShaderNodeBump")
    bump.location = (100, -140)
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.006

    links.new(tex_coord.outputs["Object"], micro_noise.inputs["Vector"])
    links.new(micro_noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# --- 2. МАТЕРИАЛ СТУДИЙНОГО ФОНА (НОЧНОЙ ГРАДИЕНТ) ---
def create_backdrop_material(name="Studio_Night_Gradient"):
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name], do_unlink=True)

    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new(type="ShaderNodeOutputMaterial")
    out.location = (800, 0)

    bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
    bsdf.location = (500, 0)
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = 0.85

    tex_coord = nodes.new(type="ShaderNodeTexCoord")
    tex_coord.location = (-500, 0)

    grad = nodes.new(type="ShaderNodeTexGradient")
    grad.gradient_type = 'QUADRATIC'
    grad.location = (-300, 0)

    ramp = nodes.new(type="ShaderNodeValToRGB")
    ramp.location = (-80, 0)
    elems = ramp.color_ramp.elements
    ramp.color_ramp.interpolation = 'EASE'

    elems[0].position = 0.0
    elems[0].color = srgb_to_linear("#1c0638")
    elems[1].position = 0.85
    elems[1].color = srgb_to_linear("#090414")

    links.new(tex_coord.outputs["Generated"], grad.inputs["Vector"])
    links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


mat_body = create_body_material()
mat_white = create_face_white_material()
mat_brow = create_brow_material()
mat_backdrop = create_backdrop_material()


# --- 3. ГЕНЕРАЦИЯ ГЕОМЕТРИИ ПЕРСОНАЖА ---
def sculpt_bm(bm, seed=0.0, dent_amp=0.022, wave_scale=3.2):
    bm.normal_update()
    for v in bm.verts:
        p = v.co + Vector((seed * 11.3, seed * 7.1, seed * 5.7))
        n_big = noise.noise(p * wave_scale)
        n_small = noise.noise(p * (wave_scale * 2.7) + Vector((3.1, -1.7, 4.4)))
        offset = (n_big * 0.65 + n_small * 0.35) * dent_amp
        v.co += v.normal * offset


def attach_obj(name, bm, mat, pivot=(0.0, 0.0, 0.0)):
    piv = Vector(pivot)
    for v in bm.verts:
        v.co -= piv

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = True

    obj = bpy.data.objects.new(name, mesh)
    obj.location = piv
    col.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def make_sphere(name, center, radius, scale=(1.0, 1.0, 1.0), segs=64, rings=44, dent_amp=0.024, seed=1.0, mat=mat_body, pivot=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)

    sx, sy, sz = scale
    cx, cy, cz = center
    for v in bm.verts:
        v.co.x = v.co.x * sx + cx
        v.co.y = v.co.y * sy + cy
        v.co.z = v.co.z * sz + cz

    if dent_amp > 0:
        sculpt_bm(bm, seed=seed, dent_amp=dent_amp, wave_scale=2.6)

    piv = center if pivot is None else pivot
    return attach_obj(name, bm, mat, pivot=piv)


def make_cylinder_between(name, start, end, radius, segs=56, rings=12, bevel_width=0.016, dent_amp=0.015, seed=2.0, mat=mat_body, pivot=None):
    p0 = Vector(start)
    p1 = Vector(end)
    vec = p1 - p0
    length = max(vec.length, 0.01)
    direction = vec.normalized()

    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=radius,
        radius2=radius,
        depth=length,
    )

    if rings > 1:
        bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=rings, use_grid_fill=True)

    if bevel_width > 0.0:
        cap_edges = [
            e for e in bm.edges
            if len(e.link_faces) == 2 and e.link_faces[0].normal.dot(e.link_faces[1].normal) < 0.7
        ]
        if cap_edges:
            bmesh.ops.bevel(
                bm,
                geom=cap_edges,
                offset=min(bevel_width, radius * 0.28, length * 0.12),
                segments=3,
                profile=0.5,
                affect='EDGES',
                clamp_overlap=True,
            )

    rot_quat = Vector((0.0, 0.0, 1.0)).rotation_difference(direction)
    mid = (p0 + p1) * 0.5
    xform = Matrix.Translation(mid) @ rot_quat.to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xform, verts=bm.verts)

    if dent_amp > 0:
        sculpt_bm(bm, seed=seed, dent_amp=dent_amp, wave_scale=4.2)

    piv = mid if pivot is None else pivot
    return attach_obj(name, bm, mat, pivot=piv)


def make_neat_small_smile(name, center_x=0.0, center_z=1.415, width=0.145, lift=0.026, radius=0.013, ring_segs=24, curve_steps=36, mat=mat_white, pivot=(0.0, 0.0, 0.0)):
    head_c = Vector((0.0, -0.02, 1.56))
    head_rx = 0.76 * 1.02
    head_ry = 0.76 * 0.96
    head_rz = 0.76 * 0.98

    pts = []
    for i in range(curve_steps + 1):
        t = (i / curve_steps) * 2.0 - 1.0
        x = center_x + t * (width * 0.5)
        z_arc = center_z + (t * t) * lift
        nx = x / head_rx
        nz = (z_arc - head_c.z) / head_rz
        ny_sq = max(0.0, 1.0 - nx * nx - nz * nz)
        y_surf = head_c.y - math.sqrt(ny_sq) * head_ry - 0.015
        pts.append(Vector((x, y_surf, z_arc)))

    bm = bmesh.new()
    rings = []

    for i, p in enumerate(pts):
        if i == 0:
            tangent = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tangent = (pts[-1] - pts[-2]).normalized()
        else:
            tangent = (pts[i + 1] - pts[i - 1]).normalized()

        outward = Vector((0.0, -1.0, 0.20)).normalized()
        binormal = tangent.cross(outward).normalized()
        normal = binormal.cross(tangent).normalized()

        t_norm = (i / curve_steps) * 2.0 - 1.0
        taper = max(0.28, 1.0 - 0.65 * (t_norm ** 4))
        r_curr = radius * taper

        ring_verts = []
        for s in range(ring_segs):
            ang = (2.0 * math.pi * s) / ring_segs
            offset = (normal * math.cos(ang) + binormal * math.sin(ang)) * r_curr
            ring_verts.append(bm.verts.new(p + offset))
        rings.append(ring_verts)

    for i in range(len(rings) - 1):
        r0 = rings[i]
        r1 = rings[i + 1]
        for s in range(ring_segs):
            s_next = (s + 1) % ring_segs
            bm.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])

    return attach_obj(name, bm, mat, pivot=pivot)


# Контроллер головы на шее
head_pivot = bpy.data.objects.new("Head_Pivot", None)
head_pivot.location = (0.0, -0.02, 0.92)
head_pivot.empty_display_size = 0.15
col.objects.link(head_pivot)

head_obj = make_sphere("Head", (0.0, -0.02, 1.56), 0.76, (1.02, 0.96, 0.98), dent_amp=0.026, seed=1.1, pivot=(0.0, -0.02, 0.92))
torso_obj = make_cylinder_between("Torso", (0.0, 0.0, 0.86), (0.0, 0.0, 0.50), 0.28, dent_amp=0.016, seed=2.3)

# Шарнир левой руки ровно в плече
arm_left_obj = make_cylinder_between(
    "Arm_Left_Wave",
    (0.24, 0.0, 0.78),
    (0.70, -0.02, 0.98),
    0.115,
    dent_amp=0.012,
    seed=3.5,
    pivot=(0.24, 0.0, 0.78),
)
# Шарнир правой руки в плече для лёгкого контр-отклика
arm_right_obj = make_cylinder_between(
    "Arm_Right_Down",
    (-0.24, 0.0, 0.78),
    (-0.64, -0.02, 0.52),
    0.115,
    dent_amp=0.012,
    seed=4.7,
    pivot=(-0.24, 0.0, 0.78),
)
leg_left_obj = make_cylinder_between("Leg_Left", (0.15, 0.0, 0.51), (0.17, -0.02, 0.22), 0.125, dent_amp=0.013, seed=5.9)
leg_right_obj = make_cylinder_between("Leg_Right", (-0.15, 0.0, 0.51), (-0.17, -0.02, 0.22), 0.125, dent_amp=0.013, seed=7.1)

# Глаза на лице под бровями
eye_l = make_sphere("Eye_Left", (-0.23, -0.785, 1.60), 0.064, (1.0, 0.48, 1.0), dent_amp=0.0, seed=8.1, mat=mat_white, pivot=(-0.23, -0.785, 1.60))
eye_r = make_sphere("Eye_Right", (0.23, -0.785, 1.60), 0.064, (1.0, 0.48, 1.0), dent_amp=0.0, seed=8.9, mat=mat_white, pivot=(0.23, -0.785, 1.60))
smile_obj = make_neat_small_smile("Mouth_Smile_Small", center_x=0.0, center_z=1.415, width=0.145, lift=0.026, radius=0.013, ring_segs=24, curve_steps=36, mat=mat_white, pivot=(0.0, -0.02, 0.92))
brow_l = make_cylinder_between("Brow_Left", (-0.31, -0.755, 1.70), (-0.15, -0.785, 1.72), 0.019, rings=4, bevel_width=0.006, dent_amp=0.0015, seed=10.2, mat=mat_brow, pivot=(0.0, -0.02, 0.92))
brow_r = make_cylinder_between("Brow_Right", (0.15, -0.785, 1.72), (0.31, -0.755, 1.70), 0.019, rings=4, bevel_width=0.006, dent_amp=0.0015, seed=11.4, mat=mat_brow, pivot=(0.0, -0.02, 0.92))

for face_part in (head_obj, smile_obj, brow_l, brow_r):
    face_part.parent = head_pivot
    face_part.location = (0.0, 0.0, 0.0)

eye_l.parent = head_pivot
eye_l.location = (-0.23, -0.765, 0.68)

eye_r.parent = head_pivot
eye_r.location = (0.23, -0.765, 0.68)


# --- 4. СОЗДАНИЕ СТУДИЙНОГО ЗАДНИКА (BACKDROP) ---
def create_studio_backdrop():
    bm = bmesh.new()

    w = 12.0
    y_front = -11.5
    y_curve_start = 1.8
    curve_radius = 2.6
    wall_height = 9.5
    arc_steps = 16

    profile_yz = []
    profile_yz.append((y_front, 0.0))
    profile_yz.append((y_curve_start, 0.0))

    for i in range(1, arc_steps + 1):
        ang = (math.pi * 0.5) * (i / arc_steps)
        py = y_curve_start + math.sin(ang) * curve_radius
        pz = curve_radius - math.cos(ang) * curve_radius
        profile_yz.append((py, pz))

    profile_yz.append((y_curve_start + curve_radius, curve_radius + wall_height))

    rows = []
    for py, pz in profile_yz:
        v_left = bm.verts.new((-w, py, pz))
        v_right = bm.verts.new((w, py, pz))
        rows.append((v_left, v_right))

    for i in range(len(rows) - 1):
        l0, r0 = rows[i]
        l1, r1 = rows[i + 1]
        bm.faces.new((l0, r0, r1, l1))

    mesh = bpy.data.meshes.new("Backdrop_Mesh")
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    for poly in mesh.polygons:
        poly.use_smooth = True

    backdrop_obj = bpy.data.objects.new("Studio_Backdrop", mesh)
    col.objects.link(backdrop_obj)
    backdrop_obj.data.materials.append(mat_backdrop)
    return backdrop_obj


create_studio_backdrop()


# --- 5. УЛУЧШЕННОЕ ОСВЕЩЕНИЕ (КОНТРОВИКИ + КЛЮЧ + ЗАПОЛНЕНИЕ + ФОН) ---
def aim_at(obj, target):
    direction = Vector(target) - obj.location
    rot_quat = direction.to_track_quat('-Z', 'Y')
    obj.rotation_euler = rot_quat.to_euler()


# 1) Холодный голубой контрик слева-сзади — подчёркивает левый край головы, плечо и машущую руку
rim_light_data = bpy.data.lights.new(name="Rim_Light_Cyan", type='AREA')
rim_light_data.energy = 680.0
rim_light_data.color = (0.12, 0.78, 1.0)
rim_light_data.size = 2.6

rim_obj = bpy.data.objects.new(name="Rim_Light_Cyan", object_data=rim_light_data)
col.objects.link(rim_obj)
rim_obj.location = (-2.2, 2.4, 2.5)
aim_at(rim_obj, (0.0, -0.1, 1.05))

# 2) Сиренево-фиолетовый контрик справа-сзади — даёт глубокий объём на правом боку и фоне
rim2_light_data = bpy.data.lights.new(name="Rim_Light_Purple", type='AREA')
rim2_light_data.energy = 420.0
rim2_light_data.color = (0.68, 0.18, 1.0)
rim2_light_data.size = 2.6

rim2_obj = bpy.data.objects.new(name="Rim_Light_Purple", object_data=rim2_light_data)
col.objects.link(rim2_obj)
rim2_obj.location = (2.3, 2.1, 2.0)
aim_at(rim2_obj, (0.0, -0.1, 1.0))

# 3) Мягкий фронтальный ключ — раскрывает лицо, мазки пластилина и корпус без жёстких бликов
key_light_data = bpy.data.lights.new(name="Key_Soft_Front", type='AREA')
key_light_data.energy = 260.0
key_light_data.color = (0.92, 0.94, 1.0)
key_light_data.size = 4.5

key_obj = bpy.data.objects.new(name="Key_Soft_Front", object_data=key_light_data)
col.objects.link(key_obj)
key_obj.location = (0.8, -5.2, 2.8)
aim_at(key_obj, (0.0, -0.2, 1.15))

# 4) Лёгкое заполнение снизу-спереди — чтобы шея, подбородок и ноги не уходили в глухую тень
fill_light_data = bpy.data.lights.new(name="Fill_Lower_Soft", type='AREA')
fill_light_data.energy = 110.0
fill_light_data.color = (0.55, 0.72, 1.0)
fill_light_data.size = 4.2

fill_obj = bpy.data.objects.new(name="Fill_Lower_Soft", object_data=fill_light_data)
col.objects.link(fill_obj)
fill_obj.location = (-1.1, -4.5, 0.45)
aim_at(fill_obj, (0.0, -0.1, 0.95))

# 5) Мягкая подсветка задника — убирает чёрный провал вверху кадра
bg_light_data = bpy.data.lights.new(name="Backdrop_Wash", type='AREA')
bg_light_data.energy = 320.0
bg_light_data.color = (0.25, 0.14, 0.55)
bg_light_data.size = 6.5

bg_obj = bpy.data.objects.new(name="Backdrop_Wash", object_data=bg_light_data)
col.objects.link(bg_obj)
bg_obj.location = (0.0, -2.5, 5.2)
aim_at(bg_obj, (0.0, 2.8, 2.6))


# --- 6. НАСТРОЙКА КАМЕРЫ ---
cam_data = bpy.data.cameras.new("Studio_Camera")
cam_data.lens = 50
cam_obj = bpy.data.objects.new("Studio_Camera", cam_data)
col.objects.link(cam_obj)

cam_obj.location = (0.0, -8.8, 1.55)
cam_obj.rotation_euler = (math.radians(87.0), 0.0, 0.0)
bpy.context.scene.camera = cam_obj


# --- 7. ЖИВАЯ АНИМАЦИЯ ПРИВЕТСТВИЯ (РИТМ + OVERLAP + БРОВИ/РУКА + ЖИВОЕ МОРГАНИЕ) ---
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 60
scene.render.fps = 24

# 1) Левая рука: первый мах шире и резче (40° вниз), возврат в 4°, второй мах чуть мягче (32° вниз).
arm_l_keys = [
    (1,   0.0),
    (13, 40.0),
    (28,  4.0),
    (44, 32.0),
    (60,  0.0),
]

# 2) Корпус: качается в своём неровном ритме.
torso_keys = [
    (1,   0.5),
    (11,  2.8),
    (26, -1.2),
    (42,  2.0),
    (60,  0.5),
]

# 3) Голова: отстаёт на 2-3 кадра от махов руки (overlap).
head_keys = [
    (1,  -2.0),
    (16, -9.5),
    (31,  1.5),
    (47, -7.0),
    (60, -2.0),
]

# 4) Правая рука: лёгкий контр-отклик навстречу маху.
arm_r_keys = [
    (1,   0.0),
    (14, -7.5),
    (29,  1.5),
    (45, -5.5),
    (60,  0.0),
]

# 5) Брови: микро-подъём на пиках радости (с небольшим overlap).
brow_z_keys = [
    (1,   0.000),
    (16,  0.014),
    (31,  0.000),
    (47,  0.010),
    (60,  0.000),
]

# 6) Быстрый живой морг на кадрах 20..22
blink_z_keys = [
    (1,   1.00),
    (20,  1.00),
    (21,  0.18),
    (22,  1.00),
    (60,  1.00),
]

for frame, arm_deg in arm_l_keys:
    scene.frame_set(frame)
    arm_left_obj.rotation_euler = (0.0, math.radians(arm_deg), 0.0)
    arm_left_obj.keyframe_insert(data_path="rotation_euler", frame=frame)

for frame, torso_deg in torso_keys:
    scene.frame_set(frame)
    torso_obj.rotation_euler = (0.0, math.radians(torso_deg), 0.0)
    torso_obj.keyframe_insert(data_path="rotation_euler", frame=frame)

for frame, head_deg in head_keys:
    scene.frame_set(frame)
    head_pivot.rotation_euler = (
        math.radians(-3.0),
        math.radians(head_deg),
        math.radians(-head_deg * 0.25),
    )
    head_pivot.keyframe_insert(data_path="rotation_euler", frame=frame)

for frame, arm_r_deg in arm_r_keys:
    scene.frame_set(frame)
    arm_right_obj.rotation_euler = (0.0, math.radians(arm_r_deg), 0.0)
    arm_right_obj.keyframe_insert(data_path="rotation_euler", frame=frame)

for frame, bz in brow_z_keys:
    scene.frame_set(frame)
    for brow in (brow_l, brow_r):
        brow.location = (0.0, 0.0, bz)
        brow.keyframe_insert(data_path="location", frame=frame)

for frame, sz in blink_z_keys:
    scene.frame_set(frame)
    for eye in (eye_l, eye_r):
        eye.scale = (1.0, 1.0, sz)
        eye.keyframe_insert(data_path="scale", frame=frame)

smile_obj.scale = (1.0, 1.0, 1.0)


def iter_fcurves(obj):
    ad = obj.animation_data
    if not ad or not ad.action:
        return []
    action = ad.action
    if hasattr(action, "fcurves"):
        return action.fcurves
    channelbag = anim_utils.action_get_channelbag_for_slot(action, ad.action_slot)
    if channelbag and hasattr(channelbag, "fcurves"):
        return channelbag.fcurves
    return []


animated_objs = (arm_left_obj, head_pivot, torso_obj, arm_right_obj, brow_l, brow_r, eye_l, eye_r)

for obj in animated_objs:
    for fc in iter_fcurves(obj):
        for kp in fc.keyframe_points:
            if obj in (eye_l, eye_r) and kp.co.x in (20.0, 21.0, 22.0):
                kp.interpolation = 'LINEAR'
            else:
                kp.interpolation = 'BEZIER'
                kp.easing = 'AUTO'


def add_subtle_noise(fc, strength_rad=0.008, scale=4.5, seed=1.0):
    mod = fc.modifiers.new(type='NOISE')
    mod.blend_type = 'ADD'
    mod.use_restricted_range = True
    mod.frame_start = 1.0
    mod.frame_end = 60.0
    mod.blend_in = 3.0
    mod.blend_out = 3.0
    mod.scale = scale
    mod.strength = strength_rad
    mod.offset = seed * 13.7


for idx, obj in enumerate((arm_left_obj, head_pivot, torso_obj, arm_right_obj)):
    for fc in iter_fcurves(obj):
        if fc.data_path == "rotation_euler":
            amp = 0.006 if obj == arm_left_obj and fc.array_index == 1 else 0.011
            add_subtle_noise(fc, strength_rad=amp, scale=4.2 + idx * 0.7, seed=idx + fc.array_index + 1.0)

scene.frame_set(1)
print("Готово: освещение усилено, добавлены нижнее заполнение и подсветка задника.")