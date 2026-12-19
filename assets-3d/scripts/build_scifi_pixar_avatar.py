"""
High-Detail Procedural Blender 4.x / 5.x Builder for LiuWhite's Sci-Fi Pixar 3D Character
-----------------------------------------------------------------------------------------
Faithfully sculpted from `assets-3d/reference/pixar-studio.jpg`, `pixar-turnaround.jpg`,
and `pixar-vibe.jpg` with:
  - Sculpted Pixar head topology (orbital sockets, soft cheeks, sculpted nose/ears/eyelids)
  - Packed procedural 2D textures (Pixar rosy skin map, multi-ring chestnut iris, holographic UI)
  - Multi-layered sharply-tapered 60/40 center-parted fluffy black hair
  - Smooth rounded-square rose-pink AR glasses (no polygonal gaps)
  - Continuous lofted oversized burgundy crewneck sweatshirt with curved collegiate chest print
  - Seamless sculpted sleeves, waving Pixar hand with smartwatch, left hand tucked in pocket
  - Sleek cream studio headphones & draped silver chain
  - Unified sculpted charcoal tapered pants with rolled cuffs & detailed retro sneakers
  - Anti-gravity sci-fi pedestal, non-clipping dual counter-rotating holo rings, floating props

Run headless:
  blender --background --python assets-3d/scripts/build_scifi_pixar_avatar.py -- \
    --output public/models/avatar.glb \
    --qa-dir /tmp/avatar-qa
"""

import argparse
import math
import os
import sys
import tempfile
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1 :] if "--" in argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="public/models/avatar.glb")
    parser.add_argument("--qa-dir", default="")
    return parser.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ==============================================================================
# MATERIAL & TEXTURE HELPERS (Blender 4.x & 5.x Compatible)
# ==============================================================================
def make_material(
    name: str,
    color=(0.8, 0.8, 0.8, 1.0),
    roughness=0.5,
    metallic=0.0,
    emission_color=None,
    emission_strength=0.0,
    alpha=1.0,
    coat=0.0,
    subsurface=0.0,
    specular=0.5,
):
    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None and hasattr(mat, "use_nodes"):
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if subsurface > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.015
    if emission_color is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emission_color
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        elif hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    return mat


def create_image_from_rgba(name: str, rgba: np.ndarray, colorspace="sRGB"):
    """Create a packed Blender Image from a (H, W, 4) float32 array in [0, 1] (saved, loaded as FILE, and packed)."""
    h, w, _ = rgba.shape
    tmp_img = bpy.data.images.new(name=f"_tmp_{name}", width=w, height=h, alpha=True)
    flipped = np.ascontiguousarray(np.flipud(np.clip(rgba, 0.0, 1.0)), dtype=np.float32)
    tmp_img.pixels.foreach_set(flipped.ravel())
    tmp_img.update()
    tmp_path = os.path.join(tempfile.gettempdir(), f"vibe_blog_{name}.png")
    tmp_img.filepath_raw = tmp_path
    tmp_img.file_format = "PNG"
    tmp_img.save()
    bpy.data.images.remove(tmp_img)

    img = bpy.data.images.load(tmp_path)
    img.name = name
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    img.pack()
    try:
        os.remove(tmp_path)
    except OSError:
        pass
    return img


def make_textured_material(
    name: str,
    image,
    roughness=0.5,
    metallic=0.0,
    coat=0.0,
    subsurface=0.0,
    specular=0.45,
    emission_image=None,
    emission_strength=0.0,
):
    mat = make_material(
        name,
        roughness=roughness,
        metallic=metallic,
        coat=coat,
        subsurface=subsurface,
        specular=specular,
    )
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.location = (-340, 260)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    if emission_image is not None and emission_strength > 0.0:
        etex = nt.nodes.new("ShaderNodeTexImage")
        etex.image = emission_image
        etex.location = (-340, -60)
        if "Emission Color" in bsdf.inputs:
            nt.links.new(etex.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def generate_pixar_face_texture(size=512):
    """Synthesize warm Pixar peach skin with rosy cheeks, warm nose tip, subtle eye & lip shading."""
    u = np.linspace(0.0, 1.0, size, dtype=np.float32)
    v = np.linspace(0.0, 1.0, size, dtype=np.float32)
    uu, vv = np.meshgrid(u, v)  # uu: 0..1 left-to-right (front face centered at 0.5), vv: 0..1 top-to-bottom

    # Warm healthy Pixar peach-apricot skin base (sRGB space)
    base = np.array([0.955, 0.745, 0.605], dtype=np.float32)
    rgb = np.ones((size, size, 3), dtype=np.float32) * base

    # Subtle vertical skin warmth gradient (slightly warmer forehead/cheeks, softly shaded under-chin)
    chin_shade = np.clip((vv - 0.72) / 0.25, 0.0, 1.0)
    rgb -= chin_shade[..., None] * np.array([0.055, 0.068, 0.058], dtype=np.float32)

    # Soft rosy cheek blush on both sides of front face
    for cx in (0.375, 0.625):
        d2 = ((uu - cx) / 0.088) ** 2 + ((vv - 0.565) / 0.058) ** 2
        blush = np.exp(-d2 * 1.45) * 0.34
        blush_col = np.array([0.96, 0.44, 0.40], dtype=np.float32)
        rgb = rgb * (1.0 - blush[..., None]) + blush_col * blush[..., None]

    # Subtle warm nose tip & bridge glow
    d_nose = ((uu - 0.50) / 0.038) ** 2 + ((vv - 0.545) / 0.042) ** 2
    nose_warm = np.exp(-d_nose * 1.8) * 0.20
    nose_col = np.array([0.95, 0.54, 0.44], dtype=np.float32)
    rgb = rgb * (1.0 - nose_warm[..., None]) + nose_col * nose_warm[..., None]

    # Soft orbital warmth around eyes
    for ex in (0.415, 0.585):
        d_eye = ((uu - ex) / 0.062) ** 2 + ((vv - 0.455) / 0.048) ** 2
        eye_ao = np.exp(-d_eye * 1.7) * 0.09
        rgb -= eye_ao[..., None] * np.array([0.09, 0.12, 0.11], dtype=np.float32)

    # Soft natural Pixar lip tint around mouth region
    d_lip = ((uu - 0.50) / 0.062) ** 2 + ((vv - 0.668) / 0.022) ** 2
    lip_mask = np.exp(-d_lip * 2.4) * 0.36
    lip_col = np.array([0.84, 0.42, 0.38], dtype=np.float32)
    rgb = rgb * (1.0 - lip_mask[..., None]) + lip_col * lip_mask[..., None]

    # Gentle skin micro-grain so it feels tactile, not plastic
    rng = np.random.default_rng(42)
    grain = (rng.normal(0.0, 0.005, (size, size, 1))).astype(np.float32)
    rgb = np.clip(rgb + grain, 0.0, 1.0)
    rgba = np.concatenate([rgb, np.ones((size, size, 1), dtype=np.float32)], axis=-1)
    return create_image_from_rgba("Pixar_Face_Skin_Tex", rgba, colorspace="sRGB")


def generate_pixar_iris_texture(size=256):
    """Synthesize rich chestnut-brown Pixar iris with limbal ring, radial fibers & lower honey glow."""
    x = np.linspace(-1.0, 1.0, size, dtype=np.float32)
    y = np.linspace(-1.0, 1.0, size, dtype=np.float32)
    xx, yy = np.meshgrid(x, y)
    r = np.sqrt(xx * xx + yy * yy)
    theta = np.arctan2(yy, xx)

    # Rich warm dark espresso-chestnut iris (pops crisply behind rose-tinted lenses!)
    iris_dark = np.array([0.055, 0.025, 0.016], dtype=np.float32)
    iris_mid = np.array([0.19, 0.090, 0.045], dtype=np.float32)
    iris_amber = np.array([0.48, 0.24, 0.10], dtype=np.float32)

    # Radial fiber streaks
    fibers = 0.5 + 0.5 * (
        0.5 * np.sin(theta * 24.0 + r * 6.0)
        + 0.35 * np.sin(theta * 47.0 - r * 4.0)
        + 0.15 * np.cos(theta * 73.0)
    )
    t_rad = np.clip((r - 0.35) / 0.55, 0.0, 1.0)
    col = iris_mid[None, None, :] * (0.78 + 0.35 * fibers[..., None])

    # Warm lower-crescent bounce light (classic Pixar eye appeal!)
    lower_glow = np.clip((yy - 0.05) / 0.75, 0.0, 1.0) * np.exp(-((r - 0.65) / 0.22) ** 2)
    col = col * (1.0 - lower_glow[..., None] * 0.55) + iris_amber[None, None, :] * (lower_glow[..., None] * 0.55)

    # Upper eyelid soft shadow cast across top of iris
    top_shadow = np.clip((-yy - 0.18) / 0.65, 0.0, 1.0)
    col *= (1.0 - 0.45 * top_shadow[..., None])

    # Crisp dark outer limbal ring
    limbal = np.clip((r - 0.76) / 0.16, 0.0, 1.0)
    col = col * (1.0 - limbal[..., None] * 0.85) + iris_dark[None, None, :] * (limbal[..., None] * 0.85)

    # Deep black center pupil
    pupil = np.clip((0.50 - r) / 0.042, 0.0, 1.0)
    pupil_col = np.array([0.012, 0.010, 0.014], dtype=np.float32)
    col = col * (1.0 - pupil[..., None]) + pupil_col[None, None, :] * pupil[..., None]

    # Soft off-white outside iris edge
    outside = np.clip((r - 0.94) / 0.05, 0.0, 1.0)
    sclera_col = np.array([0.96, 0.95, 0.94], dtype=np.float32)
    col = col * (1.0 - outside[..., None]) + sclera_col[None, None, :] * outside[..., None]

    rgba = np.concatenate([np.clip(col, 0.0, 1.0), np.ones((size, size, 1), dtype=np.float32)], axis=-1)
    return create_image_from_rgba("Pixar_Iris_Tex", rgba, colorspace="sRGB")


def generate_fabric_texture(name, base_srgb, grain_amp=0.025, stripe_freq=90.0, size=256):
    """Synthesize subtle tactile woven cotton/twill fabric texture."""
    u = np.linspace(0.0, 1.0, size, dtype=np.float32)
    v = np.linspace(0.0, 1.0, size, dtype=np.float32)
    uu, vv = np.meshgrid(u, v)
    weave = (np.sin(uu * stripe_freq * math.pi) * np.sin(vv * stripe_freq * math.pi)) * grain_amp
    rng = np.random.default_rng(101)
    noise = rng.normal(0.0, grain_amp * 0.45, (size, size)).astype(np.float32)
    delta = (weave + noise)[..., None]
    rgb = np.clip(np.array(base_srgb, dtype=np.float32)[None, None, :] + delta, 0.0, 1.0)
    rgba = np.concatenate([rgb, np.ones((size, size, 1), dtype=np.float32)], axis=-1)
    return create_image_from_rgba(name, rgba, colorspace="sRGB")


def generate_holo_laptop_screen(w=512, h=320):
    """Synthesize sleek dark-teal + rose sci-fi code & audio waveform UI for the floating laptop."""
    u = np.linspace(0.0, 1.0, w, dtype=np.float32)
    v = np.linspace(0.0, 1.0, h, dtype=np.float32)
    uu, vv = np.meshgrid(u, v)

    # Deep cyber slate background with soft cyan corner glow
    bg = np.zeros((h, w, 3), dtype=np.float32)
    bg[..., 0] = 0.04 + 0.05 * (1.0 - vv)
    bg[..., 1] = 0.09 + 0.14 * np.exp(-((uu - 0.72) ** 2 + (vv - 0.35) ** 2) * 5.0)
    bg[..., 2] = 0.14 + 0.18 * np.exp(-((uu - 0.72) ** 2 + (vv - 0.35) ** 2) * 5.0)

    # Top window bar & traffic lights
    bar = (vv < 0.09)
    bg[bar] = np.array([0.07, 0.12, 0.17], dtype=np.float32)
    for cx, col in ((0.055, [0.95, 0.38, 0.50]), (0.088, [0.95, 0.76, 0.30]), (0.121, [0.24, 0.88, 0.76])):
        dot = ((uu - cx) ** 2 * (w / h) ** 2 + (vv - 0.045) ** 2) < 0.014 ** 2
        bg[dot] = np.array(col, dtype=np.float32)

    # Left panel: crisp syntax-highlighted code lines
    code_lengths = [0.22, 0.34, 0.28, 0.38, 0.18, 0.32, 0.36, 0.25, 0.30, 0.16, 0.35, 0.27]
    for idx, length in enumerate(code_lengths):
        y0 = 0.16 + idx * 0.062
        y1 = y0 + 0.022
        indent = 0.05 + (0.035 if idx in (1, 2, 3, 6, 7, 8) else 0.0)
        mask = (vv >= y0) & (vv <= y1) & (uu >= indent) & (uu <= indent + length)
        c = [0.25, 0.90, 0.84] if idx % 3 == 0 else ([0.95, 0.48, 0.62] if idx % 3 == 1 else [0.76, 0.86, 0.94])
        bg[mask] = np.array(c, dtype=np.float32)

    # Right panel: glowing audio/AI sine waveform card
    card = (uu >= 0.52) & (uu <= 0.94) & (vv >= 0.16) & (vv <= 0.86)
    bg[card] = bg[card] * 0.65 + np.array([0.04, 0.10, 0.14], dtype=np.float32)
    wave_y = 0.50 + 0.14 * np.sin((uu - 0.52) * 28.0) * np.exp(-((uu - 0.73) / 0.18) ** 2)
    wave_mask = card & (np.abs(vv - wave_y) < 0.016)
    bg[wave_mask] = np.array([0.22, 0.96, 0.88], dtype=np.float32)

    wave2_y = 0.50 + 0.10 * np.cos((uu - 0.52) * 19.0 + 1.1) * np.exp(-((uu - 0.73) / 0.20) ** 2)
    wave2_mask = card & (np.abs(vv - wave2_y) < 0.011)
    bg[wave2_mask] = np.array([0.96, 0.42, 0.58], dtype=np.float32)

    # Subtle border glow
    border = (uu < 0.015) | (uu > 0.985) | (vv < 0.015) | (vv > 0.985)
    bg[border] = np.array([0.22, 0.85, 0.82], dtype=np.float32)

    rgba = np.concatenate([np.clip(bg, 0.0, 1.0), np.ones((h, w, 1), dtype=np.float32)], axis=-1)
    return create_image_from_rgba("Holo_Laptop_Screen_Tex", rgba, colorspace="sRGB")


# ==============================================================================
# PRIMITIVE & LOFTING HELPERS (Also imported by blender_prepare_glb.py)
# ==============================================================================
def set_smooth(obj):
    if obj.type != "MESH":
        return
    for poly in obj.data.polygons:
        poly.use_smooth = True


def link_obj(obj, parent=None, mat=None):
    if obj.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    if mat is not None and obj.type in ("MESH", "CURVE", "FONT"):
        if len(obj.data.materials) == 0:
            obj.data.materials.append(mat)
        else:
            obj.data.materials[0] = mat
    return obj


def create_empty(name, location=(0, 0, 0), parent=None):
    emp = bpy.data.objects.new(name, None)
    emp.location = location
    return link_obj(emp, parent=parent)


def create_uv_sphere(name, radius=0.1, segments=32, rings=20, location=(0, 0, 0), scale=(1, 1, 1), rotation=(0, 0, 0), parent=None, mat=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=rings, radius=radius)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.scale = scale
    obj.rotation_euler = rotation
    set_smooth(obj)
    return link_obj(obj, parent=parent, mat=mat)


def create_cylinder(name, radius1=0.1, radius2=0.1, depth=0.3, vertices=32, location=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1), parent=None, mat=None, cap_ends=True):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=cap_ends,
        cap_tris=False,
        segments=vertices,
        radius1=radius1,
        radius2=radius2,
        depth=depth,
    )
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    obj.scale = scale
    set_smooth(obj)
    return link_obj(obj, parent=parent, mat=mat)


def create_capsule(name, p1, p2, r1=0.05, r2=0.045, segments=24, parent=None, mat=None):
    v1 = Vector(p1)
    v2 = Vector(p2)
    diff = v2 - v1
    length = diff.length
    mid = (v1 + v2) * 0.5
    quat = Vector((0, 0, 1)).rotation_difference(diff.normalized())
    cyl = create_cylinder(
        name,
        radius1=r1,
        radius2=r2,
        depth=length,
        vertices=segments,
        location=mid,
        rotation=quat.to_euler(),
        parent=parent,
        mat=mat,
    )
    create_uv_sphere(f"{name}_cap1", radius=r1, segments=18, rings=12, location=p1, parent=parent, mat=mat)
    create_uv_sphere(f"{name}_cap2", radius=r2, segments=18, rings=12, location=p2, parent=parent, mat=mat)
    return cyl


def create_box(name, size=(0.1, 0.1, 0.1), bevel=0.01, location=(0, 0, 0), rotation=(0, 0, 0), parent=None, mat=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=3, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = location
    obj.rotation_euler = rotation
    set_smooth(obj)
    return link_obj(obj, parent=parent, mat=mat)


def create_torus_arc(name, major_r=0.8, minor_r=0.02, start_deg=0, end_deg=360, steps=64, location=(0, 0, 0), rotation=(0, 0, 0), parent=None, mat=None):
    curve_data = bpy.data.curves.new(name=name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = minor_r
    curve_data.bevel_resolution = 6
    spline = curve_data.splines.new("POLY")
    closed = abs((end_deg - start_deg) - 360) < 0.1
    count = steps if closed else steps + 1
    spline.points.add(count - 1)
    for i in range(count):
        t = i / steps
        ang = math.radians(start_deg + (end_deg - start_deg) * t)
        spline.points[i].co = (major_r * math.cos(ang), major_r * math.sin(ang), 0.0, 1.0)
    if closed:
        spline.use_cyclic_u = True
    obj = bpy.data.objects.new(name, curve_data)
    obj.location = location
    obj.rotation_euler = rotation
    return link_obj(obj, parent=parent, mat=mat)


def create_curve_tube(name, points, radii, bevel_depth=0.032, bevel_res=6, closed=False, parent=None, mat=None, spline_type="NURBS"):
    curve_data = bpy.data.curves.new(name=name, type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = bevel_depth
    curve_data.bevel_resolution = bevel_res
    curve_data.use_fill_caps = not closed
    spline = curve_data.splines.new(spline_type)
    spline.points.add(len(points) - 1)
    for i, (pt, rad) in enumerate(zip(points, radii)):
        spline.points[i].co = (pt[0], pt[1], pt[2], 1.0)
        spline.points[i].radius = rad
    if closed:
        spline.use_cyclic_u = True
    elif spline_type == "NURBS":
        spline.use_endpoint_u = True
        spline.order_u = min(4, len(points))
    obj = bpy.data.objects.new(name, curve_data)
    return link_obj(obj, parent=parent, mat=mat)


def create_lofted_tube(name, sections, radial_segs=28, cap_bottom=True, cap_top=True, parent=None, mat=None, uv_scale=(1.0, 1.0)):
    """
    Loft a smooth tubular mesh from a list of sections:
    Each section is (center_xyz, rx, ry, rot_euler_or_None, fold_fn_or_None).
    Generates clean quad rings + planar/cylindrical UVs.
    """
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    rings = []
    n_sec = len(sections)
    for si, sec in enumerate(sections):
        center = Vector(sec[0])
        rx = sec[1]
        ry = sec[2]
        rot = sec[3] if len(sec) > 3 and sec[3] is not None else Euler((0, 0, 0))
        fold_fn = sec[4] if len(sec) > 4 else None
        mat_r = rot.to_matrix()

        ring = []
        for ri in range(radial_segs):
            ang = 2.0 * math.pi * ri / radial_segs
            ca = math.cos(ang)
            sa = math.sin(ang)
            r_mult = 1.0 if fold_fn is None else fold_fn(ang, si / max(1, n_sec - 1))
            local = Vector((ca * rx * r_mult, sa * ry * r_mult, 0.0))
            world_pt = center + (mat_r @ local)
            ring.append(bm.verts.new(world_pt))
        rings.append(ring)

    bm.verts.ensure_lookup_table()
    for si in range(n_sec - 1):
        v0 = si / max(1, n_sec - 1) * uv_scale[1]
        v1 = (si + 1) / max(1, n_sec - 1) * uv_scale[1]
        for ri in range(radial_segs):
            rn = (ri + 1) % radial_segs
            f = bm.faces.new((rings[si][ri], rings[si][rn], rings[si + 1][rn], rings[si + 1][ri]))
            u0 = ri / radial_segs * uv_scale[0]
            u1 = (ri + 1) / radial_segs * uv_scale[0]
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    if cap_bottom and len(rings) > 0:
        c_bot = bm.verts.new(Vector(sections[0][0]))
        for ri in range(radial_segs):
            rn = (ri + 1) % radial_segs
            bm.faces.new((rings[0][rn], rings[0][ri], c_bot))
    if cap_top and len(rings) > 0:
        c_top = bm.verts.new(Vector(sections[-1][0]))
        for ri in range(radial_segs):
            rn = (ri + 1) % radial_segs
            bm.faces.new((rings[-1][ri], rings[-1][rn], c_top))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    set_smooth(obj)
    return link_obj(obj, parent=parent, mat=mat)


def create_smooth_path_tube(name, centers, radii, radial_segs=20, cap_start=True, cap_end=True, parent=None, mat=None, fold_amp=0.0):
    """Build a seamless smooth organic sleeve/limb/finger tube along a 3D centerline with parallel-transport frames."""
    pts = [Vector(p) for p in centers]
    n = len(pts)
    tangents = []
    for i in range(n):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == n - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        tangents.append(t)

    # Initial normal frame
    up = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.92 else Vector((1, 0, 0))
    normal = tangents[0].cross(up).normalized()
    binormal = tangents[0].cross(normal).normalized()

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    rings = []

    for i in range(n):
        t = tangents[i]
        if i > 0:
            rot_q = tangents[i - 1].rotation_difference(t)
            normal = (rot_q @ normal).normalized()
            binormal = t.cross(normal).normalized()

        rad = radii[i]
        rx, ry = (rad, rad) if isinstance(rad, (int, float)) else rad
        s_frac = i / max(1, n - 1)
        ring = []
        for ri in range(radial_segs):
            ang = 2.0 * math.pi * ri / radial_segs
            fold = 1.0
            if fold_amp > 0.0:
                # Subtle fabric sleeve folds around mid-elbow & wrist
                fold += fold_amp * math.sin(s_frac * math.pi * 5.0 + math.cos(ang * 2.0)) * math.sin(s_frac * math.pi)
            offset = (normal * (math.cos(ang) * rx) + binormal * (math.sin(ang) * ry)) * fold
            ring.append(bm.verts.new(pts[i] + offset))
        rings.append(ring)

    for i in range(n - 1):
        v0 = i / max(1, n - 1)
        v1 = (i + 1) / max(1, n - 1)
        for ri in range(radial_segs):
            rn = (ri + 1) % radial_segs
            f = bm.faces.new((rings[i][ri], rings[i][rn], rings[i + 1][rn], rings[i + 1][ri]))
            u0 = ri / radial_segs
            u1 = (ri + 1) / radial_segs
            for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                loop[uv_layer].uv = uv

    if cap_start:
        # Smooth rounded start cap
        r_start = radii[0] if isinstance(radii[0], (int, float)) else 0.5 * (radii[0][0] + radii[0][1])
        c0 = bm.verts.new(pts[0] - tangents[0] * (r_start * 0.45))
        for ri in range(radial_segs):
            rn = (ri + 1) % radial_segs
            bm.faces.new((rings[0][rn], rings[0][ri], c0))
    if cap_end:
        r_end = radii[-1] if isinstance(radii[-1], (int, float)) else 0.5 * (radii[-1][0] + radii[-1][1])
        c1 = bm.verts.new(pts[-1] + tangents[-1] * (r_end * 0.55))
        for ri in range(radial_segs):
            rn = (ri + 1) % radial_segs
            bm.faces.new((rings[-1][ri], rings[-1][rn], c1))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    set_smooth(obj)
    return link_obj(obj, parent=parent, mat=mat)


# ==============================================================================
# SCULPTED PIXAR CHARACTER COMPONENTS
# ==============================================================================
def create_sculpted_pixar_head(parent, mat_face, mat_skin):
    """
    Sculpt an expressive Pixar head with orbital eye sockets, cheekbones,
    integrated soft nose bridge & tip, gentle lip contour, and tapered friendly jaw.
    Front faces -Y.
    """
    mesh = bpy.data.meshes.new("Head_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=48, radius=0.168)
    uv_layer = bm.loops.layers.uv.new("UVMap")

    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Slightly tall Pixar cranium & soft facial oval
        z *= 1.10
        x *= 1.01
        y *= 0.99

        # Forehead fullness & gentle cranium taper at top
        if z > 0.04:
            t = min(1.0, (z - 0.04) / 0.15)
            x *= 1.0 + 0.03 * math.sin(t * math.pi)
            if y > 0:  # fuller back cranium
                y *= 1.0 + 0.05 * math.sin(t * math.pi)

        # Smooth friendly jawline tapering softly to rounded chin
        if z < 0.0:
            t = min(1.0, abs(z) / 0.185)
            jaw_taper = 1.0 - 0.25 * (t ** 1.55)
            x *= jaw_taper
            if y < 0:
                # Subtle chin protrusion at very bottom center
                chin_mask = math.exp(-((x / 0.055) ** 2 + ((z + 0.155) / 0.035) ** 2))
                y -= 0.014 * chin_mask
                y *= 1.0 - 0.08 * (t ** 1.3)
            else:
                # Taper back of neck/occiput slightly
                y *= 1.0 - 0.16 * (t ** 1.4)

        # Front face sculptural anatomy (y < 0)
        if y < -0.02:
            # 1. Soft Pixar cheek fullness
            for sx in (-0.082, 0.082):
                cheek = math.exp(-(((x - sx) / 0.058) ** 2 + ((z + 0.032) / 0.048) ** 2))
                y -= 0.015 * cheek
                x += math.copysign(0.008 * cheek, sx)

            # 2. Gentle orbital eye sockets so eyes sit naturally inside face
            for sx in (-0.056, 0.056):
                socket = math.exp(-(((x - sx) / 0.040) ** 2 + ((z - 0.008) / 0.030) ** 2))
                y += 0.014 * socket

            # 3. Subtle brow ridge above sockets
            brow = math.exp(-(((abs(x) - 0.052) / 0.044) ** 2 + ((z - 0.056) / 0.018) ** 2))
            y -= 0.007 * brow

            # 4. Integrated Pixar nose (soft bridge + cute rounded nose tip + subtle wings)
            bridge = math.exp(-(((x / 0.017) ** 2) + ((z + 0.006) / 0.032) ** 2))
            nose_tip = math.exp(-(((x / 0.021) ** 2) + ((z + 0.032) / 0.017) ** 2))
            nostril_wings = (
                math.exp(-((((abs(x) - 0.018) / 0.012) ** 2) + ((z + 0.036) / 0.011) ** 2))
            )
            y -= 0.011 * bridge + 0.024 * nose_tip + 0.009 * nostril_wings

            # 5. Gentle mouth muzzle / upper & lower lip cushion + recessed smile crease
            muzzle = math.exp(-(((x / 0.058) ** 2) + ((z + 0.082) / 0.034) ** 2))
            y -= 0.008 * muzzle

            # Curved smile crease line
            smile_z = -0.084 + 0.014 * ((x / 0.046) ** 2)
            if abs(x) < 0.052:
                smile_band = math.exp(-(((z - smile_z) / 0.0055) ** 2)) * (1.0 - (x / 0.052) ** 4)
                y += 0.0065 * smile_band
                # Soft lower lip pillow right beneath smile
                low_lip = math.exp(-(((z - (smile_z - 0.011)) / 0.009) ** 2)) * math.exp(-((x / 0.036) ** 2))
                y -= 0.005 * low_lip

        v.co = Vector((x, y, z))

    # Front-projected clean UVs centered on face (-Y -> u=0.5, v=0.5)
    for f in bm.faces:
        for loop in f.loops:
            co = loop.vert.co
            az = math.atan2(co.x, -co.y)  # 0 at front (-Y)
            u = 0.5 + (az / math.pi) * 0.5
            v_uv = 0.5 - (co.z / 0.37)
            loop[uv_layer].uv = (max(0.01, min(0.99, u)), max(0.01, min(0.99, v_uv)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("Head_Mesh", mesh)
    set_smooth(obj)
    link_obj(obj, parent=parent, mat=mat_face)

    # Sculpted Pixar ears with recessed inner concha
    for side, sx in (("R", -1.0), ("L", 1.0)):
        emesh = bpy.data.meshes.new(f"Ear_{side}")
        ebm = bmesh.new()
        bmesh.ops.create_uvsphere(ebm, u_segments=24, v_segments=18, radius=0.034)
        for v in ebm.verts:
            ex, ey, ez = v.co.x, v.co.y, v.co.z
            ex *= 0.45
            ey *= 0.78
            ez *= 1.12
            # Indent the front-outer concha slightly for realistic sculpted ear
            if ey < 0 and (ex * sx) > -0.004:
                d_concha = math.exp(-(((ez + 0.002) / 0.019) ** 2 + ((ey + 0.006) / 0.015) ** 2))
                ex -= sx * 0.007 * d_concha
            v.co = Vector((ex, ey, ez))
        ebm.to_mesh(emesh)
        ebm.free()
        eobj = bpy.data.objects.new(f"Ear_{side}", emesh)
        eobj.location = (sx * 0.165, 0.008, -0.018)
        eobj.rotation_euler = (math.radians(5), 0, sx * math.radians(-14))
        set_smooth(eobj)
        link_obj(eobj, parent=parent, mat=mat_skin)

    return obj


def create_pixar_eyes_and_brows(head_pivot, mat_sclera, mat_iris_tex, mat_cornea, mat_highlight, mat_skin, mat_lash, mat_hair, mat_lip):
    """Build expressive Pixar eyes with textured iris, sculpted eyelids, lash lines, eyebrows & warm smile."""
    for side, sx in (("R", -1.0), ("L", 1.0)):
        ex = sx * 0.056
        ey = -0.146
        ez = 0.009

        # Sclera eyeball seated cleanly in orbital socket
        create_uv_sphere(
            f"Sclera_{side}",
            radius=0.031,
            segments=32,
            rings=22,
            location=(ex, ey, ez),
            scale=(1.04, 0.72, 1.02),
            parent=head_pivot,
            mat=mat_sclera,
        )

        # Textured front-facing iris disc (UV-mapped circle facing -Y!)
        imesh = bpy.data.meshes.new(f"Iris_{side}")
        ibm = bmesh.new()
        uv_layer = ibm.loops.layers.uv.new("UVMap")
        r_iris = 0.0215
        segs = 32
        center_v = ibm.verts.new(Vector((0.0, -0.0025, 0.0)))
        ring_v = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            ring_v.append(ibm.verts.new(Vector((math.cos(a) * r_iris, 0.001, math.sin(a) * r_iris))))
        for i in range(segs):
            jn = (i + 1) % segs
            f = ibm.faces.new((center_v, ring_v[i], ring_v[jn]))
            a0 = 2.0 * math.pi * i / segs
            a1 = 2.0 * math.pi * jn / segs
            uvs = [
                (0.5, 0.5),
                (0.5 + 0.48 * math.cos(a0), 0.5 - 0.48 * math.sin(a0)),
                (0.5 + 0.48 * math.cos(a1), 0.5 - 0.48 * math.sin(a1)),
            ]
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv
        bmesh.ops.recalc_face_normals(ibm, faces=ibm.faces)
        for f in ibm.faces:
            if f.normal.y > 0:
                f.normal_flip()
        ibm.to_mesh(imesh)
        ibm.free()
        iobj = bpy.data.objects.new(f"Iris_{side}", imesh)
        iobj.location = (ex, ey - 0.0222, ez)
        iobj.rotation_euler = (0, 0, sx * math.radians(-6))
        set_smooth(iobj)
        link_obj(iobj, parent=head_pivot, mat=mat_iris_tex)

        # Dual Pixar catchlights (large upper-right + small lower-left sparkle)
        create_uv_sphere(
            f"EyeSpecMain_{side}",
            radius=0.0056,
            segments=16,
            rings=12,
            location=(ex + 0.0075, ey - 0.0252, ez + 0.0085),
            scale=(1.0, 0.35, 1.0),
            parent=head_pivot,
            mat=mat_highlight,
        )
        create_uv_sphere(
            f"EyeSpecSub_{side}",
            radius=0.0026,
            segments=12,
            rings=8,
            location=(ex - 0.0065, ey - 0.0249, ez - 0.0065),
            scale=(1.0, 0.35, 1.0),
            parent=head_pivot,
            mat=mat_highlight,
        )

        # Sculpted upper eyelid fold (warm Pixar charm!)
        lid_pts = [
            (ex - sx * 0.032, ey - 0.006, ez + 0.003),
            (ex - sx * 0.015, ey - 0.021, ez + 0.024),
            (ex + sx * 0.005, ey - 0.023, ez + 0.027),
            (ex + sx * 0.023, ey - 0.017, ez + 0.018),
            (ex + sx * 0.033, ey - 0.005, ez + 0.002),
        ]
        create_curve_tube(
            f"UpperEyelid_{side}",
            lid_pts,
            [0.12, 0.32, 0.36, 0.28, 0.12],
            bevel_depth=0.016,
            parent=head_pivot,
            mat=mat_skin,
        )

        # Crisp dark upper lash line hugging top rim of eye
        lash_pts = [
            (ex - sx * 0.029, ey - 0.010, ez + 0.002),
            (ex - sx * 0.012, ey - 0.0225, ez + 0.020),
            (ex + sx * 0.008, ey - 0.0235, ez + 0.022),
            (ex + sx * 0.026, ey - 0.016, ez + 0.012),
            (ex + sx * 0.032, ey - 0.007, ez + 0.001),
        ]
        create_curve_tube(
            f"UpperLash_{side}",
            lash_pts,
            [0.08, 0.17, 0.19, 0.16, 0.08],
            bevel_depth=0.014,
            parent=head_pivot,
            mat=mat_lash,
        )

        # Subtle lower eyelid rim
        low_pts = [
            (ex - sx * 0.026, ey - 0.011, ez - 0.006),
            (ex, ey - 0.022, ez - 0.018),
            (ex + sx * 0.027, ey - 0.011, ez - 0.007),
        ]
        create_curve_tube(
            f"LowerEyelid_{side}",
            low_pts,
            [0.10, 0.18, 0.10],
            bevel_depth=0.014,
            parent=head_pivot,
            mat=mat_skin,
        )

        # Expressive friendly arched eyebrows (sitting clearly visible below bangs!)
        eb_pts = [
            (ex - sx * 0.030, ey - 0.018, ez + 0.044),
            (ex - sx * 0.008, ey - 0.026, ez + 0.053),
            (ex + sx * 0.016, ey - 0.024, ez + 0.052),
            (ex + sx * 0.034, ey - 0.012, ez + 0.043),
        ]
        create_curve_tube(
            f"Eyebrow_{side}",
            eb_pts,
            [0.24, 0.34, 0.28, 0.10],
            bevel_depth=0.022,
            parent=head_pivot,
            mat=mat_hair,
        )

    # Subtle crisp smile line tucked right inside the sculpted lip crease (NOT a floating sausage!)
    smile_pts = [
        (-0.042, -0.145, -0.072),
        (-0.022, -0.156, -0.081),
        (0.0, -0.160, -0.084),
        (0.022, -0.156, -0.081),
        (0.042, -0.145, -0.072),
    ]
    create_curve_tube(
        "Smile_Seam",
        smile_pts,
        [0.05, 0.11, 0.12, 0.11, 0.05],
        bevel_depth=0.014,
        parent=head_pivot,
        mat=mat_lip,
    )


def create_pixar_fluffy_hair(head_pivot, mat_hair):
    """
    Build rich, soft, sharply-tapered 60/40 center-parted Pixar black hair
    matching pixar-studio.jpg & pixar-turnaround.jpg (no blunt banana tubes!).
    """
    # 1. Sculpted organic cranial hair volume (covers back & crown seamlessly, leaves face & forehead clear)
    mesh = bpy.data.meshes.new("Hair_VolumeCap")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=44, v_segments=32, radius=0.178)
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        # Shift & sculpt into a natural fluffy hair silhouette
        z = z * 0.96 + 0.042
        y = y * 1.02 + 0.022
        x *= 1.03
        # Cut/tuck the front hairline back cleanly above the forehead so forehead & eyebrows show!
        if y < -0.03 and z < 0.155:
            pull = max(0.0, (0.155 - z) / 0.22) * max(0.0, (-y - 0.03) / 0.14)
            y += 0.105 * pull
            z += 0.042 * pull
        # Gently carve center-part valley near top front
        if z > 0.13 and y < 0.04:
            part_dip = math.exp(-(((x - 0.012) / 0.024) ** 2))
            z -= 0.012 * part_dip
        # Soft organic wave modulation
        ang = math.atan2(y, x)
        wave = 0.004 * math.sin(ang * 7.0 + z * 16.0)
        x += math.cos(ang) * wave
        y += math.sin(ang) * wave
        # Taper softly around nape
        if z < -0.04 and y > 0.03:
            t = min(1.0, (-0.04 - z) / 0.12)
            x *= 1.0 - 0.26 * t
            y *= 1.0 - 0.14 * t
        v.co = Vector((x, y, z))
    bm.to_mesh(mesh)
    bm.free()
    cap = bpy.data.objects.new("Hair_VolumeCap", mesh)
    set_smooth(cap)
    link_obj(cap, parent=head_pivot, mat=mat_hair)

    # 2. Sharply tapered flowing Pixar hair locks (bevel tapers to 0.06 at tips!)
    # Format: (points, radii_multipliers) — bevel_depth = 0.032
    part_x = 0.010  # charming slightly off-center 55/45 part
    locks = [
        # --- Front Right swooping comma bangs (character's right = -X) ---
        ([(part_x - 0.006, -0.015, 0.208), (-0.048, -0.120, 0.192), (-0.098, -0.160, 0.132), (-0.128, -0.148, 0.068), (-0.122, -0.135, 0.036)], [0.55, 1.15, 1.05, 0.55, 0.06]),
        ([(part_x - 0.012, -0.035, 0.204), (-0.038, -0.138, 0.172), (-0.068, -0.168, 0.118), (-0.088, -0.164, 0.075)], [0.45, 0.92, 0.78, 0.05]),
        ([(part_x - 0.008, -0.048, 0.196), (-0.022, -0.148, 0.156), (-0.036, -0.168, 0.112)], [0.35, 0.65, 0.05]),
        ([(-0.042, 0.005, 0.205), (-0.115, -0.082, 0.172), (-0.165, -0.105, 0.095), (-0.178, -0.078, 0.028), (-0.168, -0.058, -0.012)], [0.60, 1.12, 0.95, 0.52, 0.06]),
        ([(-0.065, 0.025, 0.195), (-0.145, -0.045, 0.148), (-0.186, -0.052, 0.068), (-0.184, -0.028, 0.005)], [0.55, 1.00, 0.78, 0.06]),
        # Right sideburn lock tucked cleanly in front of ear
        ([(-0.125, -0.030, 0.110), (-0.165, -0.045, 0.048), (-0.168, -0.038, -0.008), (-0.156, -0.025, -0.042)], [0.45, 0.62, 0.42, 0.05]),

        # --- Front Left swooping comma bangs (character's left = +X) ---
        ([(part_x + 0.008, -0.015, 0.208), (0.060, -0.118, 0.190), (0.112, -0.156, 0.128), (0.138, -0.144, 0.064), (0.130, -0.130, 0.032)], [0.55, 1.15, 1.02, 0.52, 0.06]),
        ([(part_x + 0.014, -0.035, 0.202), (0.048, -0.136, 0.168), (0.080, -0.166, 0.112), (0.098, -0.160, 0.070)], [0.45, 0.90, 0.72, 0.05]),
        ([(part_x + 0.010, -0.048, 0.195), (0.030, -0.146, 0.152), (0.046, -0.166, 0.106)], [0.35, 0.62, 0.05]),
        ([(0.048, 0.005, 0.204), (0.122, -0.080, 0.170), (0.170, -0.100, 0.092), (0.180, -0.072, 0.025), (0.168, -0.052, -0.014)], [0.60, 1.12, 0.92, 0.50, 0.06]),
        ([(0.070, 0.025, 0.194), (0.150, -0.042, 0.146), (0.188, -0.048, 0.065), (0.184, -0.025, 0.002)], [0.55, 1.00, 0.76, 0.06]),
        # Left sideburn lock
        ([(0.128, -0.028, 0.110), (0.166, -0.044, 0.046), (0.169, -0.036, -0.010), (0.156, -0.022, -0.044)], [0.45, 0.62, 0.42, 0.05]),

        # --- Fluffy Crown Volume & Signature Pixar Stray Tufts ---
        ([(part_x - 0.005, 0.020, 0.214), (-0.068, -0.015, 0.222), (-0.148, -0.025, 0.162), (-0.188, 0.005, 0.078), (-0.182, 0.028, 0.005)], [0.70, 1.25, 1.10, 0.72, 0.08]),
        ([(part_x + 0.005, 0.020, 0.214), (0.074, -0.015, 0.220), (0.152, -0.022, 0.160), (0.190, 0.008, 0.075), (0.182, 0.030, 0.004)], [0.70, 1.25, 1.08, 0.70, 0.08]),
        ([(part_x, 0.002, 0.215), (-0.032, -0.028, 0.236), (-0.068, -0.032, 0.225)], [0.32, 0.55, 0.04]),
        ([(part_x + 0.008, 0.012, 0.215), (0.042, -0.018, 0.232), (0.078, -0.015, 0.218)], [0.30, 0.50, 0.04]),

        # --- Mid-Sides & Behind-Ear Volume ---
        ([(-0.020, 0.065, 0.208), (-0.105, 0.055, 0.185), (-0.176, 0.055, 0.105), (-0.182, 0.065, 0.012), (-0.155, 0.072, -0.052)], [0.75, 1.20, 1.05, 0.65, 0.08]),
        ([(0.020, 0.065, 0.208), (0.108, 0.055, 0.185), (0.178, 0.055, 0.105), (0.182, 0.065, 0.012), (0.155, 0.072, -0.052)], [0.75, 1.20, 1.05, 0.65, 0.08]),

        # --- Back Crown & Layered Nape Locks (360° turnaround polish!) ---
        ([(-0.015, 0.095, 0.195), (-0.095, 0.125, 0.152), (-0.152, 0.120, 0.058), (-0.145, 0.115, -0.035), (-0.112, 0.105, -0.092)], [0.75, 1.22, 1.02, 0.62, 0.08]),
        ([(0.015, 0.095, 0.195), (0.095, 0.125, 0.152), (0.152, 0.120, 0.058), (0.145, 0.115, -0.035), (0.112, 0.105, -0.092)], [0.75, 1.22, 1.02, 0.62, 0.08]),
        ([(0.0, 0.110, 0.185), (-0.055, 0.168, 0.118), (-0.078, 0.172, 0.020), (-0.068, 0.152, -0.065), (-0.052, 0.125, -0.112)], [0.75, 1.18, 1.00, 0.58, 0.08]),
        ([(0.0, 0.110, 0.185), (0.055, 0.168, 0.118), (0.078, 0.172, 0.020), (0.068, 0.152, -0.065), (0.052, 0.125, -0.112)], [0.75, 1.18, 1.00, 0.58, 0.08]),
        ([(0.0, 0.125, 0.165), (0.0, 0.182, 0.075), (0.0, 0.172, -0.028), (0.0, 0.138, -0.105)], [0.80, 1.18, 0.88, 0.08]),
        ([(-0.028, 0.140, 0.075), (-0.035, 0.155, -0.025), (-0.025, 0.128, -0.112)], [0.65, 0.72, 0.07]),
        ([(0.028, 0.140, 0.075), (0.035, 0.155, -0.025), (0.025, 0.128, -0.112)], [0.65, 0.72, 0.07]),
    ]
    for idx, (pts, rads) in enumerate(locks):
        create_curve_tube(
            f"Hair_Lock_{idx}",
            pts,
            rads,
            bevel_depth=0.030,
            bevel_res=6,
            parent=head_pivot,
            mat=mat_hair,
        )


def create_pixar_ar_glasses(head_pivot, mat_frame, mat_lens, mat_glow_teal):
    """
    Build sleek rounded-square thin dark-metal rose-tinted glasses matching pixar-studio.jpg.
    Uses smooth superellipse loops (n=3.4) with 48 points — zero polygonal gaps!
    """
    glasses_grp = create_empty("Glasses_Group", (0, -0.176, 0.008), parent=head_pivot)

    def superellipse_points(cx, cy, cz, rx, rz, power=3.2, steps=48):
        pts = []
        for i in range(steps):
            a = 2.0 * math.pi * i / steps
            ca, sa = math.cos(a), math.sin(a)
            x = cx + math.copysign(abs(ca) ** (2.0 / power), ca) * rx
            z = cz + math.copysign(abs(sa) ** (2.0 / power), sa) * rz
            # Subtle browline wrap curvature around face
            y = cy + 0.008 * ((x - cx) / rx) ** 2 + (0.006 if abs(x) > abs(cx) else 0.0)
            pts.append((x, y, z))
        return pts

    for side, sx in (("R", -1.0), ("L", 1.0)):
        gx = sx * 0.062
        rim_pts = superellipse_points(gx, -0.007, 0.0, rx=0.049, rz=0.041, power=3.2, steps=48)
        create_curve_tube(
            f"Glasses_Rim_{side}",
            rim_pts,
            [1.0] * len(rim_pts),
            bevel_depth=0.0028,
            bevel_res=6,
            closed=True,
            parent=glasses_grp,
            mat=mat_frame,
            spline_type="POLY",
        )

        # Single-wall ultra-clean meniscus rose-pink tinted lens (zero double-wall haze!)
        lmesh = bpy.data.meshes.new(f"Glasses_Lens_{side}")
        lbm = bmesh.new()
        center_f = lbm.verts.new(Vector((gx, -0.0082, 0.0)))
        ring_f = [lbm.verts.new(Vector((p[0], p[1] - 0.0005, p[2]))) for p in rim_pts]
        n = len(rim_pts)
        for i in range(n):
            jn = (i + 1) % n
            lbm.faces.new((center_f, ring_f[jn], ring_f[i]))
        bmesh.ops.recalc_face_normals(lbm, faces=lbm.faces)
        for f in lbm.faces:
            if f.normal.y > 0:
                f.normal_flip()
        lbm.to_mesh(lmesh)
        lbm.free()
        lobj = bpy.data.objects.new(f"Glasses_Lens_{side}", lmesh)
        set_smooth(lobj)
        link_obj(lobj, parent=glasses_grp, mat=mat_lens)

        # Sleek metal temples wrapping cleanly back over the tops of the ears
        tx = sx * 0.111
        temple_pts = [
            (tx, 0.002, 0.011),
            (sx * 0.145, 0.045, 0.010),
            (sx * 0.168, 0.145, 0.005),
            (sx * 0.167, 0.195, -0.008),
            (sx * 0.158, 0.212, -0.032),
        ]
        create_curve_tube(
            f"Glasses_Temple_{side}",
            temple_pts,
            [1.0, 0.92, 0.88, 0.85, 0.72],
            bevel_depth=0.0026,
            bevel_res=5,
            parent=glasses_grp,
            mat=mat_frame,
        )
        # Subtle sci-fi AR status micro-dot on temple hinge
        create_uv_sphere(
            f"Glasses_AR_LED_{side}",
            radius=0.0036,
            segments=12,
            rings=8,
            location=(sx * 0.120, 0.012, 0.011),
            parent=glasses_grp,
            mat=mat_glow_teal,
        )

    # Curved metal nose bridge
    bridge_pts = [
        (-0.014, -0.006, 0.010),
        (0.0, -0.009, 0.015),
        (0.014, -0.006, 0.010),
    ]
    create_curve_tube("Glasses_Bridge", bridge_pts, [1.0, 1.0, 1.0], bevel_depth=0.0026, parent=glasses_grp, mat=mat_frame)


def create_collegiate_chest_print(torso_obj, parent, mat_cream):
    """
    Create crisp curved collegiate typography ("CHAMPIONS / NEVER SAY / 1999 / HORTLE")
    matching pixar-studio.jpg and shrinkwrap it cleanly onto the sweatshirt chest!
    """
    font_path = None
    for cand in (
        r"C:\Windows\Fonts\georgiab.ttf",
        r"C:\Windows\Fonts\timesbd.ttf",
        r"C:\Windows\Fonts\impact.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
    ):
        if os.path.exists(cand):
            font_path = cand
            break
    bfont = bpy.data.fonts.load(font_path) if font_path else None

    def add_chest_text(name, body, size, z_pos, scale_x=1.0, arch=0.0, space_char=1.02):
        fdata = bpy.data.curves.new(name=name, type="FONT")
        fdata.body = body
        fdata.size = size
        fdata.align_x = "CENTER"
        fdata.align_y = "CENTER"
        fdata.space_character = space_char
        fdata.extrude = 0.0012
        fdata.resolution_u = 4
        if bfont is not None:
            fdata.font = bfont
        fobj = bpy.data.objects.new(name, fdata)
        bpy.context.scene.collection.objects.link(fobj)
        fobj.location = (0.0, -0.175, z_pos)
        fobj.rotation_euler = (math.radians(90), 0.0, 0.0)
        fobj.scale = (scale_x, 1.0, 1.0)

        # Convert FONT -> MESH in world space so we can curve & shrinkwrap cleanly
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        eval_obj = fobj.evaluated_get(depsgraph)
        mesh = bpy.data.meshes.new_from_object(eval_obj)
        bpy.data.objects.remove(fobj, do_unlink=True)

        mobj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(mobj)
        # Bake transform + gentle arch + wrap onto torso front
        mat_xform = Matrix.Translation((0.0, -0.175, z_pos)) @ Euler((math.radians(90), 0.0, 0.0)).to_matrix().to_4x4() @ Matrix.Diagonal((scale_x, 1.0, 1.0, 1.0))
        for v in mesh.vertices:
            p = mat_xform @ v.co
            if arch != 0.0:
                p.z -= arch * (p.x ** 2)
            # Curve gently around the chest cylinder before shrinkwrap
            p.y += 1.65 * (p.x ** 2)
            v.co = p
        mesh.update()

        sw = mobj.modifiers.new("ChestWrap", "SHRINKWRAP")
        sw.target = torso_obj
        sw.wrap_method = "PROJECT"
        sw.use_positive_direction = True
        sw.use_negative_direction = True
        sw.use_project_y = True
        sw.offset = 0.0022

        mobj.parent = parent
        mobj.data.materials.append(mat_cream)
        return mobj

    add_chest_text("Print_Champions", "CHAMPIONS", size=0.025, z_pos=1.158, scale_x=0.98, arch=2.1, space_char=1.06)
    add_chest_text("Print_NeverSay", "NEVER SAY", size=0.015, z_pos=1.132, scale_x=1.02, arch=1.6, space_char=1.08)
    add_chest_text("Print_1999", "1999", size=0.014, z_pos=1.112, scale_x=1.05, arch=0.0, space_char=1.12)
    add_chest_text("Print_Hortle", "HORTLE", size=0.052, z_pos=1.064, scale_x=0.78, arch=0.45, space_char=1.03)

    # Crisp curved bottom pennant accent bar under HORTLE
    bar_pts = [(-0.088 + 0.176 * (i / 16), -0.165, 1.024 + 0.009 * (1.0 - ((i / 8.0) - 1.0) ** 2)) for i in range(17)]
    bar = create_curve_tube("Print_Underline", bar_pts, [1.0] * len(bar_pts), bevel_depth=0.0032, bevel_res=4, parent=parent, mat=mat_cream, spline_type="POLY")
    # Convert curve to mesh so Shrinkwrap projects smoothly
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bmesh_data = bpy.data.meshes.new_from_object(bar.evaluated_get(dg))
    bpy.data.objects.remove(bar, do_unlink=True)
    bobj = bpy.data.objects.new("Print_Underline", bmesh_data)
    link_obj(bobj, parent=parent, mat=mat_cream)
    sw = bobj.modifiers.new("ChestWrap", "SHRINKWRAP")
    sw.target = torso_obj
    sw.wrap_method = "PROJECT"
    sw.use_positive_direction = True
    sw.use_negative_direction = True
    sw.use_project_y = True
    sw.offset = 0.0022


def create_sculpted_sweatshirt_torso(parent, mat_burgundy, mat_burgundy_rib, mat_cream, mat_white):
    """
    Build a tailored, continuous oversized Pixar crewneck sweatshirt torso
    (integrated ribbed hem + relaxed waist gathers + smooth dropped shoulders + ribbed collar).
    Zero floating hula-hoops, zero egg silhouette!
    """
    # Vertical loft sections from bottom ribbed hem (Z=0.812) up to collar base (Z=1.285)
    # Each tuple: (center_xyz, rx, ry, rot, fold_fn)
    def waist_fold(ang, t):
        # Soft relaxed sweatshirt drape ripples around waist & lower chest
        return 1.0 + 0.018 * math.sin(ang * 3.0 + 0.6) + 0.012 * math.cos(ang * 5.0 - 0.4)

    def chest_shape(ang, t):
        # Slightly flatter back (+Y), fuller chest (-Y), subtle boxy shoulder fullness
        sa = math.sin(ang)
        front_boost = 0.035 * max(0.0, -sa)
        back_flat = -0.025 * max(0.0, sa)
        return 1.0 + front_boost + back_flat + 0.008 * math.cos(ang * 4.0)

    # Ribbed bottom waistband (integrated cleanly!)
    hem_sections = [
        ((0.0, 0.004, 0.808), 0.168, 0.114, None, None),
        ((0.0, 0.004, 0.822), 0.175, 0.118, None, None),
        ((0.0, 0.004, 0.842), 0.178, 0.121, None, None),
        ((0.0, 0.004, 0.860), 0.176, 0.120, None, None),
    ]
    create_lofted_tube("Sweatshirt_RibHem", hem_sections, radial_segs=44, cap_bottom=True, cap_top=False, parent=parent, mat=mat_burgundy_rib, uv_scale=(2.0, 1.0))

    # Main oversized sweatshirt body billowing gently above ribbed hem
    body_sections = [
        ((0.0, 0.004, 0.854), 0.180, 0.122, None, None),
        ((0.0, 0.002, 0.880), 0.200, 0.135, None, waist_fold),
        ((0.0, 0.000, 0.925), 0.206, 0.138, None, waist_fold),
        ((0.0, -0.002, 0.990), 0.204, 0.138, None, chest_shape),
        ((0.0, -0.004, 1.060), 0.206, 0.140, None, chest_shape),
        ((0.0, -0.004, 1.130), 0.212, 0.138, None, chest_shape),
        ((0.0, -0.002, 1.195), 0.214, 0.130, None, chest_shape),
        ((0.0, 0.000, 1.242), 0.185, 0.112, None, None),
        ((0.0, 0.002, 1.272), 0.125, 0.092, None, None),
        ((0.0, 0.002, 1.288), 0.082, 0.074, None, None),
    ]
    torso = create_lofted_tube("Sweatshirt_Torso", body_sections, radial_segs=48, cap_bottom=True, cap_top=True, parent=parent, mat=mat_burgundy, uv_scale=(3.0, 3.0))

    # Integrated ribbed crewneck collar hugging neck cleanly
    collar_sections = [
        ((0.0, -0.002, 1.268), 0.092, 0.084, Euler((math.radians(7), 0, 0)), None),
        ((0.0, -0.004, 1.286), 0.086, 0.080, Euler((math.radians(7), 0, 0)), None),
        ((0.0, -0.005, 1.302), 0.074, 0.070, Euler((math.radians(7), 0, 0)), None),
    ]
    create_lofted_tube("Sweatshirt_Collar", collar_sections, radial_segs=36, cap_bottom=False, cap_top=True, parent=parent, mat=mat_burgundy_rib)

    # Crisp white inner t-shirt trim peeking subtly at neckline (pixar-vibe.jpg touch!)
    create_torus_arc(
        "InnerTee_Rim",
        major_r=0.068,
        minor_r=0.009,
        location=(0.0, -0.005, 1.304),
        rotation=(math.radians(7), 0, 0),
        parent=parent,
        mat=mat_white,
    )

    # Crisp collegiate chest print wrapped tightly to torso surface
    create_collegiate_chest_print(torso, parent, mat_cream)
    return torso


def create_sculpted_arms_and_hands(char_root, right_arm_pivot, mat_burgundy, mat_burgundy_rib, mat_skin, mat_titanium, mat_glow_teal, mat_holo_glass):
    """Build seamless continuous sleeves, friendly waving Pixar right hand, and left hand tucked in pocket."""
    # --- LEFT ARM (relaxed bent elbow, hand tucked naturally into left pants pocket like pixar-studio.jpg!) ---
    # Smooth rounded shoulder cap blending sleeve into dropped sweatshirt shoulder
    create_uv_sphere("LeftShoulder_Blend", radius=0.070, segments=24, rings=16, location=(0.188, -0.003, 1.182), scale=(1.02, 0.94, 0.95), parent=char_root, mat=mat_burgundy)
    left_pts = [
        (0.168, -0.002, 1.185),
        (0.208, -0.003, 1.158),
        (0.240, 0.002, 1.090),
        (0.256, 0.005, 1.012),
        (0.242, -0.018, 0.945),
        (0.204, -0.048, 0.878),
        (0.168, -0.064, 0.832),
    ]
    left_rads = [0.068, 0.066, 0.062, 0.058, 0.055, 0.049, 0.043]
    create_smooth_path_tube("LeftSleeve_Mesh", left_pts, left_rads, radial_segs=24, cap_start=False, parent=char_root, mat=mat_burgundy, fold_amp=0.040)
    # Ribbed wrist cuff neatly meeting pocket opening
    create_smooth_path_tube(
        "LeftSleeve_Cuff",
        [(0.175, -0.060, 0.842), (0.158, -0.068, 0.818)],
        [0.044, 0.039],
        radial_segs=22,
        parent=char_root,
        mat=mat_burgundy_rib,
    )
    # Visible thumb/wrist edge tucking into pocket
    create_uv_sphere(
        "LeftHand_PocketTuck",
        radius=0.032,
        segments=18,
        rings=14,
        location=(0.146, -0.074, 0.798),
        scale=(0.82, 0.62, 1.05),
        parent=char_root,
        mat=mat_skin,
    )

    # --- RIGHT ARM (parented to RightArm_Pivot at (-0.175, 0, 1.19) for gentle waving animation!) ---
    create_uv_sphere("RightShoulder_Blend", radius=0.070, segments=24, rings=16, location=(-0.012, -0.003, -0.008), scale=(1.02, 0.94, 0.95), parent=right_arm_pivot, mat=mat_burgundy)
    right_pts = [
        (0.008, 0.0, -0.004),
        (-0.036, -0.004, -0.028),
        (-0.096, -0.014, -0.095),
        (-0.132, -0.022, -0.142),
        (-0.158, -0.038, -0.105),
        (-0.185, -0.060, -0.020),
        (-0.204, -0.074, 0.048),
    ]
    right_rads = [0.068, 0.065, 0.060, 0.057, 0.053, 0.048, 0.041]
    create_smooth_path_tube("RightSleeve_Mesh", right_pts, right_rads, radial_segs=24, cap_start=False, parent=right_arm_pivot, mat=mat_burgundy, fold_amp=0.042)
    create_smooth_path_tube(
        "RightSleeve_Cuff",
        [(-0.200, -0.072, 0.036), (-0.210, -0.078, 0.062)],
        [0.042, 0.037],
        radial_segs=22,
        parent=right_arm_pivot,
        mat=mat_burgundy_rib,
    )

    # Wrist + sleek Cyber Watch with glowing teal bezel
    create_smooth_path_tube(
        "RightWrist",
        [(-0.208, -0.077, 0.055), (-0.216, -0.082, 0.088)],
        [0.028, 0.026],
        radial_segs=18,
        parent=right_arm_pivot,
        mat=mat_skin,
    )
    create_torus_arc("RightArm_CyberWatch", major_r=0.031, minor_r=0.007, location=(-0.212, -0.079, 0.072), rotation=(math.radians(-16), math.radians(14), 0), parent=right_arm_pivot, mat=mat_titanium)
    create_torus_arc("RightArm_WatchGlow", major_r=0.034, minor_r=0.0032, location=(-0.212, -0.082, 0.074), rotation=(math.radians(-16), math.radians(14), 0), parent=right_arm_pivot, mat=mat_glow_teal)

    # Sculpted Pixar Waving Hand (contoured palm + thenar pad + 5 organically tapered curved fingers!)
    hand_grp = create_empty("RightHand_Group", (-0.220, -0.085, 0.116), parent=right_arm_pivot)
    hand_grp.rotation_euler = (math.radians(-6), math.radians(14), math.radians(10))

    # Contoured palm
    create_uv_sphere("RightPalm", radius=0.040, segments=26, rings=18, location=(0.0, 0.0, 0.0), scale=(0.94, 0.50, 1.05), parent=hand_grp, mat=mat_skin)
    # Soft thumb-base pad (thenar eminence)
    create_uv_sphere("RightThenar", radius=0.024, segments=18, rings=12, location=(0.024, -0.007, -0.012), scale=(0.95, 0.72, 1.15), parent=hand_grp, mat=mat_skin)

    # 5 Pixar fingers (from thumb on inner +X side to pinky on outer -X side, waving toward viewer!)
    fingers = [
        # Thumb (inner side toward body, angled warmly outward)
        ([(0.028, -0.006, -0.008), (0.048, -0.014, 0.014), (0.062, -0.018, 0.036)], [0.0125, 0.0108, 0.0086]),
        # Index
        ([(0.022, -0.002, 0.034), (0.030, -0.008, 0.062), (0.035, -0.012, 0.088)], [0.0108, 0.0094, 0.0076]),
        # Middle
        ([(0.004, -0.002, 0.039), (0.006, -0.008, 0.070), (0.007, -0.013, 0.098)], [0.0110, 0.0095, 0.0078]),
        # Ring
        ([(-0.014, -0.002, 0.035), (-0.018, -0.007, 0.064), (-0.021, -0.011, 0.089)], [0.0104, 0.0090, 0.0074]),
        # Pinky
        ([(-0.030, -0.001, 0.025), (-0.038, -0.005, 0.048), (-0.043, -0.008, 0.068)], [0.0092, 0.0080, 0.0066]),
    ]
    for idx, (fpts, frads) in enumerate(fingers):
        create_smooth_path_tube(f"RightFinger_{idx}", fpts, frads, radial_segs=14, parent=hand_grp, mat=mat_skin)


def create_sculpted_pants_and_sneakers(char_root, mat_pants, mat_shoe_cream, mat_shoe_suede, mat_shoe_sole, mat_burgundy, mat_sock):
    """
    Build tailored dark charcoal Pixar chinos (with smooth hips, tapered legs, rolled cuffs)
    and detailed Pixar low-top retro sneakers matching pixar-studio.jpg!
    """
    # Continuous tailored hip/pelvis block (tucked cleanly under sweatshirt rib hem at Z=0.83)
    hip_sections = [
        ((0.0, 0.005, 0.665), 0.146, 0.096, None, None),
        ((0.0, 0.005, 0.705), 0.172, 0.106, None, None),
        ((0.0, 0.005, 0.755), 0.178, 0.114, None, None),
        ((0.0, 0.005, 0.805), 0.174, 0.114, None, None),
        ((0.0, 0.005, 0.840), 0.164, 0.108, None, None),
    ]
    create_lofted_tube("Pants_Hips", hip_sections, radial_segs=36, cap_bottom=True, cap_top=True, parent=char_root, mat=mat_pants, uv_scale=(2.0, 1.0))

    # Tapered trouser legs with gentle knee bend & rolled ankle cuffs (pixar-studio.jpg!)
    for side, sx in (("R", -1.0), ("L", 1.0)):
        leg_pts = [
            (sx * 0.088, 0.005, 0.775),
            (sx * 0.094, 0.000, 0.675),
            (sx * 0.098, -0.008, 0.545),
            (sx * 0.101, -0.006, 0.435),
            (sx * 0.103, 0.004, 0.320),
            (sx * 0.104, 0.006, 0.258),
        ]
        leg_rads = [
            (0.086, 0.094),
            (0.082, 0.088),
            (0.072, 0.076),
            (0.066, 0.070),
            (0.059, 0.062),
            (0.055, 0.058),
        ]
        create_smooth_path_tube(f"Pants_Leg_{side}", leg_pts, leg_rads, radial_segs=26, parent=char_root, mat=mat_pants, fold_amp=0.028)

        # Clean rolled-up denim/chino ankle cuff
        create_torus_arc(
            f"Pants_RolledCuff_{side}",
            major_r=0.056,
            minor_r=0.013,
            steps=32,
            location=(sx * 0.104, 0.006, 0.264),
            parent=char_root,
            mat=mat_pants,
        )

        # Cream ankle sock connecting cleanly into sneaker collar
        create_cylinder(
            f"Sock_{side}",
            radius1=0.043,
            radius2=0.045,
            depth=0.062,
            vertices=24,
            location=(sx * 0.104, 0.006, 0.228),
            parent=char_root,
            mat=mat_sock,
        )

        # --- DETAILED PIXAR RETRO SNEAKER (grounded cleanly at Z = 0.145) ---
        yaw = math.radians(11 if side == "R" else -11)
        shoe_grp = create_empty(f"Shoe_{side}", (sx * 0.106, -0.012, 0.145), parent=char_root)
        shoe_grp.rotation_euler = (0, 0, yaw)

        # Sculpted shoe-last profile lofted from heel (+Y = +0.085) to rounded toe (-Y = -0.145)
        def make_shoe_loft(name, z_base, height_scale, width_scale, mat):
            # Profiles along Y from heel (+0.082) to toe (-0.135)
            # (y_pos, half_width, top_z, bot_z)
            prof = [
                (0.084, 0.034, 0.068, 0.012),
                (0.062, 0.047, 0.082, 0.004),
                (0.025, 0.050, 0.080, 0.000),
                (-0.022, 0.051, 0.072, 0.000),
                (-0.072, 0.053, 0.056, 0.002),
                (-0.112, 0.047, 0.043, 0.006),
                (-0.136, 0.031, 0.028, 0.012),
            ]
            secs = []
            for yp, hw, tz, bz in prof:
                zc = z_base + 0.5 * (tz + bz) * height_scale
                rz = max(0.006, 0.5 * (tz - bz) * height_scale)
                secs.append(((0.0, yp, zc), hw * width_scale, rz, Euler((math.radians(90), 0, 0)), None))
            return create_lofted_tube(name, secs, radial_segs=24, cap_bottom=True, cap_top=True, parent=shoe_grp, mat=mat)

        # Gum rubber bottom outsole
        make_shoe_loft(f"Shoe_Outsole_{side}", z_base=0.0, height_scale=0.18, width_scale=1.06, mat=mat_shoe_sole)
        # Chunky off-white cream midsole
        make_shoe_loft(f"Shoe_Midsole_{side}", z_base=0.010, height_scale=0.34, width_scale=1.05, mat=mat_shoe_cream)
        # Main contoured leather upper
        make_shoe_loft(f"Shoe_Upper_{side}", z_base=0.024, height_scale=0.86, width_scale=0.98, mat=mat_shoe_cream)

        # Suede toe-cap mudguard overlay
        create_uv_sphere(
            f"Shoe_ToeCap_{side}",
            radius=0.046,
            segments=22,
            rings=14,
            location=(0.0, -0.098, 0.044),
            scale=(1.08, 1.05, 0.56),
            parent=shoe_grp,
            mat=mat_shoe_suede,
        )
        # Padded ankle collar ring
        create_torus_arc(
            f"Shoe_Collar_{side}",
            major_r=0.047,
            minor_r=0.011,
            steps=28,
            location=(0.0, 0.022, 0.084),
            rotation=(math.radians(-12), 0, 0),
            parent=shoe_grp,
            mat=mat_shoe_suede,
        )
        # Padded sneaker tongue
        create_uv_sphere(
            f"Shoe_Tongue_{side}",
            radius=0.036,
            segments=18,
            rings=12,
            location=(0.0, -0.024, 0.086),
            scale=(0.95, 0.85, 0.62),
            rotation=(math.radians(24), 0, 0),
            parent=shoe_grp,
            mat=mat_shoe_cream,
        )
        # Signature burgundy side stripes (both outer & inner sides, matching pixar-studio.jpg!)
        for stripe_s in (-1.0, 1.0):
            create_box(
                f"Shoe_Stripe_{side}_{'O' if stripe_s > 0 else 'I'}",
                size=(0.010, 0.068, 0.020),
                bevel=0.003,
                location=(stripe_s * 0.048, -0.015, 0.056),
                rotation=(math.radians(16), 0, stripe_s * math.radians(4)),
                parent=shoe_grp,
                mat=mat_burgundy,
            )
        # 4 Crisp criss-crossed cream shoelaces across vamp
        for li in range(4):
            ly = -0.032 - li * 0.017
            lz = 0.082 - li * 0.007
            lace_pts = [(-0.025, ly, lz - 0.004), (0.0, ly - 0.004, lz + 0.005), (0.025, ly, lz - 0.004)]
            create_curve_tube(f"Shoe_Lace_{side}_{li}", lace_pts, [1.0, 1.0, 1.0], bevel_depth=0.0036, bevel_res=4, parent=shoe_grp, mat=mat_sock)


def create_headphones_and_chain(char_root, mat_headphone, mat_cushion, mat_silver, mat_glow_rose, mat_titanium):
    """Build sleek cream studio over-ear headphones around neck + snug metallic chain necklace."""
    # Draped silver chain sitting cleanly on front sweatshirt collar (proud of chest fabric)
    chain_pts = [
        (-0.074, -0.025, 1.292),
        (-0.074, -0.098, 1.264),
        (-0.048, -0.136, 1.216),
        (0.0, -0.146, 1.196),
        (0.048, -0.136, 1.216),
        (0.074, -0.098, 1.264),
        (0.074, -0.025, 1.292),
    ]
    create_curve_tube("Silver_Chain", chain_pts, [0.9] * len(chain_pts), bevel_depth=0.0045, bevel_res=6, parent=char_root, mat=mat_silver)

    # Studio Over-Ear Headphones resting naturally around neck (pixar-vibe.jpg!)
    hp_grp = create_empty("Headphones_Group", (0.0, -0.008, 1.295), parent=char_root)
    # Contoured headband wrapping behind neck
    band_pts = [
        (-0.108, -0.046, 0.002),
        (-0.118, 0.018, 0.018),
        (-0.082, 0.095, 0.028),
        (0.0, 0.118, 0.032),
        (0.082, 0.095, 0.028),
        (0.118, 0.018, 0.018),
        (0.108, -0.046, 0.002),
    ]
    create_curve_tube("HP_Band", band_pts, [0.75, 0.92, 1.05, 1.10, 1.05, 0.92, 0.75], bevel_depth=0.014, bevel_res=6, parent=hp_grp, mat=mat_headphone)

    for side, sx in (("R", -1.0), ("L", 1.0)):
        cup_loc = (sx * 0.104, -0.056, -0.004)
        cup_rot = (math.radians(14), math.radians(sx * -76), math.radians(sx * -12))
        # Outer matte-cream acoustic shell
        create_cylinder(f"HP_Shell_{side}", radius1=0.048, radius2=0.042, depth=0.028, vertices=32, location=cup_loc, rotation=cup_rot, parent=hp_grp, mat=mat_headphone)
        # Plush inner ear cushion
        cush_loc = (sx * 0.088, -0.054, -0.002)
        create_torus_arc(f"HP_Cushion_{side}", major_r=0.036, minor_r=0.014, steps=32, location=cush_loc, rotation=cup_rot, parent=hp_grp, mat=mat_cushion)
        # Subtle metallic accent ring + rose LED rim on outside of earcup
        ring_loc = (sx * 0.120, -0.059, -0.006)
        create_torus_arc(f"HP_Ring_{side}", major_r=0.032, minor_r=0.0038, steps=32, location=ring_loc, rotation=cup_rot, parent=hp_grp, mat=mat_glow_rose)
        create_cylinder(f"HP_Cap_{side}", radius1=0.028, radius2=0.028, depth=0.006, vertices=28, location=ring_loc, rotation=cup_rot, parent=hp_grp, mat=mat_titanium)


# ==============================================================================
# MAIN SCENE BUILDER
# ==============================================================================
def build_character_scene():
    # Generate packed procedural Pixar & Sci-Fi textures
    face_img = generate_pixar_face_texture(512)
    iris_img = generate_pixar_iris_texture(256)
    burgundy_img = generate_fabric_texture("Sweatshirt_Fabric_Tex", (0.48, 0.11, 0.155), grain_amp=0.010, stripe_freq=110.0)
    pants_img = generate_fabric_texture("Pants_Twill_Tex", (0.20, 0.21, 0.225), grain_amp=0.010, stripe_freq=115.0)
    laptop_img = generate_holo_laptop_screen(512, 320)

    # Pixar Character Materials (AgX & Three.js ACESFilmic balanced!)
    mat_face = make_textured_material("Skin_Pixar_Face", face_img, roughness=0.46, subsurface=0.14, specular=0.38)
    mat_skin = make_material("Skin_Pixar", (0.87, 0.51, 0.34, 1.0), roughness=0.46, subsurface=0.14, specular=0.38)
    mat_hair = make_material("Hair_Black_Soft", (0.024, 0.021, 0.023, 1.0), roughness=0.58, coat=0.08, specular=0.32)
    mat_lash = make_material("Eye_Lash", (0.015, 0.012, 0.014, 1.0), roughness=0.45, specular=0.2)
    mat_sclera = make_material("Eye_White", (0.97, 0.96, 0.95, 1.0), roughness=0.10, coat=0.75)
    mat_iris_tex = make_textured_material("Eye_Iris_Tex", iris_img, roughness=0.08, coat=0.95, specular=0.6)
    mat_cornea = make_material("Eye_Cornea", (1.0, 1.0, 1.0, 1.0), roughness=0.02, alpha=0.12, coat=1.0)
    mat_highlight = make_material("Eye_Highlight", (1.0, 1.0, 1.0, 1.0), roughness=0.0, emission_color=(1, 1, 1, 1), emission_strength=2.2)
    mat_lip = make_material("Mouth_Seam", (0.44, 0.19, 0.17, 1.0), roughness=0.48)

    mat_burgundy = make_textured_material("Sweatshirt_Burgundy", burgundy_img, roughness=0.84, specular=0.22)
    mat_burgundy_rib = make_material("Sweatshirt_Rib", (0.165, 0.011, 0.020, 1.0), roughness=0.88, specular=0.18)
    mat_cream = make_material("Print_Cream", (0.91, 0.85, 0.72, 1.0), roughness=0.60, specular=0.25)
    mat_white = make_material("Tee_White", (0.93, 0.91, 0.87, 1.0), roughness=0.78)
    mat_silver = make_material("Chain_Silver", (0.90, 0.92, 0.95, 1.0), roughness=0.14, metallic=0.96)
    mat_pants = make_textured_material("Pants_Charcoal", pants_img, roughness=0.82, specular=0.22)

    mat_shoe_cream = make_material("Shoe_Cream", (0.90, 0.87, 0.80, 1.0), roughness=0.44, coat=0.12)
    mat_shoe_suede = make_material("Shoe_Suede", (0.78, 0.74, 0.66, 1.0), roughness=0.72)
    mat_shoe_sole = make_material("Shoe_Gum", (0.50, 0.34, 0.21, 1.0), roughness=0.62)
    mat_sock = make_material("Sock_Cream", (0.92, 0.90, 0.85, 1.0), roughness=0.82)

    # Rose-Pink AR Glasses & Studio Headphones
    mat_glasses_frame = make_material("Glasses_Frame", (0.045, 0.045, 0.055, 1.0), roughness=0.18, metallic=0.90)
    mat_glasses_lens = make_material(
        "Glasses_Lens_AR",
        (0.92, 0.26, 0.40, 1.0),
        roughness=0.04,
        metallic=0.02,
        emission_color=(0.90, 0.28, 0.42, 1.0),
        emission_strength=0.06,
        alpha=0.28,
        coat=1.0,
    )
    mat_headphone = make_material("Headphones_Cream", (0.89, 0.85, 0.78, 1.0), roughness=0.28, coat=0.42)
    mat_cushion = make_material("Headphones_Cushion", (0.34, 0.30, 0.28, 1.0), roughness=0.74)

    # Sci-Fi Stage Materials
    mat_titanium = make_material("SciFi_Titanium", (0.075, 0.085, 0.11, 1.0), roughness=0.24, metallic=0.88, coat=0.38)
    mat_titanium_light = make_material("SciFi_Alloy", (0.60, 0.64, 0.70, 1.0), roughness=0.20, metallic=0.94)
    mat_glow_teal = make_material(
        "SciFi_Glow_Teal",
        (0.14, 0.88, 0.82, 1.0),
        roughness=0.10,
        emission_color=(0.14, 0.88, 0.82, 1.0),
        emission_strength=2.6,
    )
    mat_glow_rose = make_material(
        "SciFi_Glow_Rose",
        (0.95, 0.38, 0.54, 1.0),
        roughness=0.10,
        emission_color=(0.95, 0.38, 0.55, 1.0),
        emission_strength=2.4,
    )
    mat_holo_glass = make_material(
        "SciFi_Holo_Glass",
        (0.18, 0.82, 0.84, 1.0),
        roughness=0.08,
        metallic=0.1,
        emission_color=(0.16, 0.80, 0.84, 1.0),
        emission_strength=1.5,
        alpha=0.52,
    )
    mat_laptop_screen = make_textured_material(
        "HoloLaptop_ScreenMat",
        laptop_img,
        roughness=0.12,
        coat=0.6,
        emission_image=laptop_img,
        emission_strength=1.35,
    )
    mat_vinyl = make_material("Vinyl_Disc", (0.025, 0.025, 0.032, 1.0), roughness=0.14, metallic=0.38, coat=0.92)

    # Root Hierarchy (EXACT pivot names for OrbitalStage3D.astro!)
    scene_root = create_empty("AvatarSceneRoot", (0, 0, 0))
    pedestal_grp = create_empty("Pedestal_Group", (0, 0, 0), parent=scene_root)
    char_root = create_empty("CharRoot", (0, 0, 0), parent=scene_root)
    head_pivot = create_empty("Head_Pivot", (0, 0, 1.475), parent=char_root)
    right_arm_pivot = create_empty("RightArm_Pivot", (-0.175, 0, 1.190), parent=char_root)
    ring_outer_pivot = create_empty("RingOuter_Pivot", (0, 0.28, 1.15), parent=scene_root)
    ring_inner_pivot = create_empty("RingInner_Pivot", (0, 0.23, 1.15), parent=scene_root)
    prop_laptop_pivot = create_empty("PropLaptop_Pivot", (0.76, 0.04, 1.32), parent=scene_root)
    prop_vinyl_pivot = create_empty("PropVinyl_Pivot", (-0.76, 0.04, 1.14), parent=scene_root)
    prop_core_pivot = create_empty("PropCore_Pivot", (0.58, 0.30, 1.74), parent=scene_root)

    # ==========================================================
    # 1. ANTI-GRAVITY SCI-FI PEDESTAL (top deck at Z = 0.145)
    # ==========================================================
    create_cylinder("Pedestal_Base", radius1=0.56, radius2=0.50, depth=0.072, vertices=56, location=(0, 0, 0.036), parent=pedestal_grp, mat=mat_titanium)
    create_cylinder("Pedestal_Deck", radius1=0.455, radius2=0.445, depth=0.048, vertices=56, location=(0, 0, 0.096), parent=pedestal_grp, mat=mat_titanium_light)
    create_cylinder("Pedestal_TopPad", radius1=0.395, radius2=0.395, depth=0.026, vertices=56, location=(0, 0, 0.132), parent=pedestal_grp, mat=mat_titanium)
    create_torus_arc("Pedestal_EnergyRing_Teal", major_r=0.468, minor_r=0.010, steps=72, location=(0, 0, 0.084), parent=pedestal_grp, mat=mat_glow_teal)
    create_torus_arc("Pedestal_EnergyRing_Rose", major_r=0.402, minor_r=0.0075, steps=72, location=(0, 0, 0.143), parent=pedestal_grp, mat=mat_glow_rose)
    for i in range(4):
        ang = math.radians(45 + i * 90)
        fx = math.cos(ang) * 0.508
        fy = math.sin(ang) * 0.508
        create_box(f"Pedestal_Fin_{i}", size=(0.115, 0.044, 0.048), bevel=0.008, location=(fx, fy, 0.060), rotation=(0, 0, ang), parent=pedestal_grp, mat=mat_titanium_light)

    # ==========================================================
    # 2. TAILORED PANTS & DETAILED RETRO SNEAKERS
    # ==========================================================
    create_sculpted_pants_and_sneakers(
        char_root, mat_pants, mat_shoe_cream, mat_shoe_suede, mat_shoe_sole, mat_burgundy, mat_sock
    )

    # ==========================================================
    # 3. OVERSIZED BURGUNDY SWEATSHIRT, ARMS, HANDS, HEADPHONES
    # ==========================================================
    create_sculpted_sweatshirt_torso(char_root, mat_burgundy, mat_burgundy_rib, mat_cream, mat_white)
    create_cylinder("Neck", radius1=0.060, radius2=0.052, depth=0.145, vertices=28, location=(0, 0.002, 1.330), parent=char_root, mat=mat_skin)
    create_headphones_and_chain(char_root, mat_headphone, mat_cushion, mat_silver, mat_glow_rose, mat_titanium)
    create_sculpted_arms_and_hands(
        char_root, right_arm_pivot, mat_burgundy, mat_burgundy_rib, mat_skin, mat_titanium, mat_glow_teal, mat_holo_glass
    )

    # ==========================================================
    # 4. PIXAR HEAD, EYES, FLUFFY PARTED HAIR & ROSE AR GLASSES
    # ==========================================================
    create_sculpted_pixar_head(head_pivot, mat_face, mat_skin)
    create_pixar_eyes_and_brows(
        head_pivot, mat_sclera, mat_iris_tex, mat_cornea, mat_highlight, mat_skin, mat_lash, mat_hair, mat_lip
    )
    create_pixar_fluffy_hair(head_pivot, mat_hair)
    create_pixar_ar_glasses(head_pivot, mat_glasses_frame, mat_glasses_lens, mat_glow_teal)

    # ==========================================================
    # 5. NON-CLIPPING DUAL HOLO RINGS & DETAILED FLOATING PROPS
    #    Ring pivots stay un-rotated in Blender (arcs stand upright in XZ plane),
    #    so in glTF Y-up they lie in the XY plane and Three.js `rotation.z`
    #    spins them 100% in-plane like a sci-fi halo behind the character!
    # ==========================================================
    ring_outer_pivot.rotation_euler = (0, 0, 0)
    create_torus_arc("HoloRing_Outer_Arc1", major_r=0.90, minor_r=0.011, start_deg=14, end_deg=166, steps=64, rotation=(math.radians(90), 0, 0), parent=ring_outer_pivot, mat=mat_titanium_light)
    create_torus_arc("HoloRing_Outer_Arc2", major_r=0.90, minor_r=0.011, start_deg=194, end_deg=346, steps=64, rotation=(math.radians(90), 0, 0), parent=ring_outer_pivot, mat=mat_titanium_light)
    create_torus_arc("HoloRing_Outer_Glow", major_r=0.922, minor_r=0.005, start_deg=0, end_deg=360, steps=80, rotation=(math.radians(90), 0, 0), parent=ring_outer_pivot, mat=mat_glow_teal)
    for k in range(4):
        a = math.radians(k * 90)
        create_box(f"OuterNode_{k}", size=(0.052, 0.024, 0.024), bevel=0.005, location=(0.90 * math.cos(a), 0, 0.90 * math.sin(a)), rotation=(0, -a, 0), parent=ring_outer_pivot, mat=mat_glow_rose)

    # Inner ring (R=0.75, upright in XZ plane -> spins cleanly in-plane in Three.js!)
    ring_inner_pivot.rotation_euler = (0, 0, 0)
    create_torus_arc("HoloRing_Inner_Main", major_r=0.75, minor_r=0.0065, start_deg=0, end_deg=360, steps=72, rotation=(math.radians(90), 0, 0), parent=ring_inner_pivot, mat=mat_glow_rose)
    create_torus_arc("HoloRing_Inner_Accent", major_r=0.725, minor_r=0.009, start_deg=24, end_deg=156, steps=48, rotation=(math.radians(90), 0, 0), parent=ring_inner_pivot, mat=mat_titanium)
    create_torus_arc("HoloRing_Inner_Accent2", major_r=0.725, minor_r=0.009, start_deg=204, end_deg=336, steps=48, rotation=(math.radians(90), 0, 0), parent=ring_inner_pivot, mat=mat_titanium)

    # Floating Cyber Laptop (detailed deck + keyboard + textured glowing UI screen!)
    prop_laptop_pivot.rotation_euler = (math.radians(10), math.radians(-12), math.radians(-26))
    create_box("HoloLaptop_Base", size=(0.25, 0.165, 0.012), bevel=0.004, location=(0, 0, 0), parent=prop_laptop_pivot, mat=mat_titanium_light)
    create_box("HoloLaptop_Keyboard", size=(0.205, 0.078, 0.004), bevel=0.001, location=(0, 0.016, 0.006), parent=prop_laptop_pivot, mat=mat_titanium)
    create_box("HoloLaptop_Trackpad", size=(0.068, 0.044, 0.002), bevel=0.001, location=(0, -0.048, 0.006), parent=prop_laptop_pivot, mat=mat_titanium)
    create_box("HoloLaptop_ScreenFrame", size=(0.25, 0.010, 0.158), bevel=0.003, location=(0, 0.078, 0.082), rotation=(math.radians(-16), 0, 0), parent=prop_laptop_pivot, mat=mat_titanium)

    # UV-mapped glowing screen plane facing -Y
    smesh = bpy.data.meshes.new("HoloLaptop_ScreenGlow")
    sbm = bmesh.new()
    suv = sbm.loops.layers.uv.new("UVMap")
    sw, sh = 0.114, 0.069
    sv0 = sbm.verts.new(Vector((-sw, 0.0, -sh)))
    sv1 = sbm.verts.new(Vector((sw, 0.0, -sh)))
    sv2 = sbm.verts.new(Vector((sw, 0.0, sh)))
    sv3 = sbm.verts.new(Vector((-sw, 0.0, sh)))
    sf = sbm.faces.new((sv0, sv1, sv2, sv3))
    for loop, uv in zip(sf.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
        loop[suv].uv = uv
    bmesh.ops.recalc_face_normals(sbm, faces=sbm.faces)
    for f in sbm.faces:
        if f.normal.y > 0:
            f.normal_flip()
    sbm.to_mesh(smesh)
    sbm.free()
    sobj = bpy.data.objects.new("HoloLaptop_ScreenGlow", smesh)
    sobj.location = (0, 0.071, 0.082)
    sobj.rotation_euler = (math.radians(-16), 0, 0)
    link_obj(sobj, parent=prop_laptop_pivot, mat=mat_laptop_screen)

    # Floating Cyber Vinyl Record (glossy disc + concentric groove rings + burgundy label + spindle!)
    prop_vinyl_pivot.rotation_euler = (math.radians(74), math.radians(15), math.radians(24))
    create_cylinder("HoloVinyl_Disc", radius1=0.150, radius2=0.150, depth=0.009, vertices=56, location=(0, 0, 0), parent=prop_vinyl_pivot, mat=mat_vinyl)
    create_cylinder("HoloVinyl_Label", radius1=0.054, radius2=0.054, depth=0.012, vertices=40, location=(0, 0, 0), parent=prop_vinyl_pivot, mat=mat_burgundy)
    create_torus_arc("HoloVinyl_LabelTrim", major_r=0.044, minor_r=0.0022, steps=40, location=(0, 0, 0.006), parent=prop_vinyl_pivot, mat=mat_cream)
    create_cylinder("HoloVinyl_Spindle", radius1=0.007, radius2=0.007, depth=0.018, vertices=18, location=(0, 0, 0), parent=prop_vinyl_pivot, mat=mat_silver)
    for gr in (0.082, 0.108, 0.130):
        create_torus_arc(f"HoloVinyl_Groove_{int(gr*100)}", major_r=gr, minor_r=0.0012, steps=48, location=(0, 0, 0.0046), parent=prop_vinyl_pivot, mat=mat_titanium)
    create_torus_arc("HoloVinyl_GlowRim", major_r=0.153, minor_r=0.005, steps=56, location=(0, 0, 0), parent=prop_vinyl_pivot, mat=mat_glow_rose)

    # Floating AI Data Core Crystal (octahedral crystal + dual gyro rings)
    core_mesh = bpy.data.meshes.new("AI_Core_Crystal")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.062)
    bm.to_mesh(core_mesh)
    bm.free()
    core_obj = bpy.data.objects.new("AI_Core_Crystal", core_mesh)
    link_obj(core_obj, parent=prop_core_pivot, mat=mat_glow_teal)
    create_torus_arc("AI_Core_Orbit1", major_r=0.102, minor_r=0.0048, steps=48, rotation=(math.radians(60), math.radians(25), 0), parent=prop_core_pivot, mat=mat_glow_rose)
    create_torus_arc("AI_Core_Orbit2", major_r=0.088, minor_r=0.0038, steps=48, rotation=(math.radians(-48), math.radians(62), 0), parent=prop_core_pivot, mat=mat_titanium_light)

    return scene_root


def render_qa_views(qa_dir: str):
    os.makedirs(qa_dir, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 680
    scene.render.resolution_y = 800
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"

    world = bpy.data.worlds.new("QAWorld")
    scene.world = world
    if world.node_tree is None and hasattr(world, "use_nodes"):
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.11, 0.105, 0.135, 1.0)
    bg.inputs["Strength"].default_value = 0.88

    def add_light(name, loc, energy, color, size=2.0):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.color = color
        ldata.size = size
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = loc
        direction = Vector((0, 0, 1.05)) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.collection.objects.link(lobj)

    add_light("Key", (2.2, -3.0, 2.8), 260, (1.0, 0.96, 0.90), 2.5)
    add_light("Rim", (-2.4, 2.6, 2.2), 185, (0.95, 0.55, 0.68), 2.2)
    add_light("Fill", (-2.2, -2.0, 1.4), 105, (0.72, 0.92, 0.92), 2.5)

    cam_data = bpy.data.cameras.new("QACam")
    cam_data.lens = 50
    cam = bpy.data.objects.new("QACam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    scene.camera = cam

    views = [
        ("front", (0.0, -3.55, 1.12), (0, 0, 1.00)),
        ("face", (0.12, -1.15, 1.48), (0, 0, 1.47)),
        ("three_quarter", (2.25, -2.75, 1.24), (0, 0, 1.00)),
        ("back", (0.15, 3.55, 1.18), (0, 0, 1.02)),
    ]
    for label, loc, tgt in views:
        cam.location = loc
        direction = Vector(tgt) - Vector(loc)
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(qa_dir, f"qa_{label}.png")
        bpy.ops.render.render(write_still=True)


def export_clean_glb(output_path: str):
    for obj in list(bpy.context.scene.objects):
        if obj.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(obj, do_unlink=True)

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=output_path,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
        export_image_format="WEBP",
        export_draco_mesh_compression_enable=False,
    )
    size_kb = os.path.getsize(output_path) / 1024
    tri_count = sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type == "MESH")
    print(f"[build_scifi_pixar_avatar] Exported {output_path} ({size_kb:.1f} KB, ~{tri_count} polys)")


def main():
    args = parse_args()
    clear_scene()
    build_character_scene()
    export_clean_glb(args.output)
    if args.qa_dir:
        render_qa_views(args.qa_dir)


if __name__ == "__main__":
    main()
