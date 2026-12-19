"""
Blender Web 3D Avatar Preparation Script (vibe-blog-3d)
------------------------------------------------------
Run locally inside Blender 4.x / 5.x (GUI Scripting tab or headless CLI) to turn any
raw Image-to-3D model (from Miora / Hunyuan3D / Tripo3D / Meshy / Rodin) into a clean,
web-ready `public/models/avatar.glb` normalized for OrbitalStage3D.astro.

Usage (from project root):
  blender --background --python assets-3d/scripts/blender_prepare_glb.py -- \
    --input assets-3d/raw-avatar.glb \
    --output public/models/avatar.glb \
    --height 1.72 \
    --decimate 0.04 \
    --max-tex-size 2048 \
    --clean-base \
    --add-scifi-stage
"""

import argparse
import math
import os
import sys
import numpy as np
import bpy
import bmesh
from mathutils import Vector


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Input sculpted .glb/.gltf/.fbx/.obj from Miora/Hunyuan3D/Tripo3D/Meshy")
    parser.add_argument("--output", default="public/models/avatar.glb", help="Output .glb path")
    parser.add_argument("--height", type=float, default=1.70, help="Target character height in meters")
    parser.add_argument("--decimate", type=float, default=1.0, help="Decimate ratio (e.g. 0.04 for 1.5M -> ~60k polys)")
    parser.add_argument("--max-tex-size", type=int, default=2048, help="Max texture dimension in pixels (e.g. 2048)")
    parser.add_argument("--clean-base", action="store_true", help="Remove stray wooden display base protruding around feet")
    parser.add_argument("--add-scifi-stage", action="store_true", help="Attach anti-gravity pedestal, rotating holo rings & floating props around the sculpted avatar")
    parser.add_argument("--qa-dir", default="", help="Optional directory to render multi-angle QA PNGs")
    return parser.parse_args(argv)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_model(filepath: str):
    ext = os.path.splitext(filepath)[1].lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=filepath)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=filepath)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=filepath)
    else:
        raise ValueError(f"Unsupported model extension: {ext}")


def resize_textures(max_size: int):
    """Downscale oversized 4K/8K packed textures cleanly for crisp fast-loading WebGL WebP export."""
    if max_size <= 0:
        return
    for img in bpy.data.images:
        w, h = img.size[0], img.size[1]
        if w > max_size or h > max_size:
            scale = max_size / max(w, h)
            nw = max(64, int(round(w * scale)))
            nh = max(64, int(round(h * scale)))
            print(f"[blender_prepare_glb] Scaling texture {img.name}: {w}x{h} -> {nw}x{nh}")
            img.scale(nw, nh)
            img.pack()


def clean_stray_wood_base(obj):
    """
    Surgically remove ONLY the crescent wooden display base protruding beside the right shoe
    (in single-image reconstructions of pixar-studio.jpg) while keeping BOTH sneakers 100% intact!
    """
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    # 1. Weld split UV-seam vertices first so the mesh becomes watertight for clean decimation
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0002)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    zs = [v.co.z for v in bm.verts]
    z_min, z_max = min(zs), max(zs)
    h = max(z_max - z_min, 1e-4)

    # Sample BaseColor texture (Image_0) for warm brown wood detection ONLY near the base plane
    base_img = None
    for mat in obj.data.materials:
        if mat and mat.node_tree:
            for node in mat.node_tree.nodes:
                if node.type == "TEX_IMAGE" and node.image and node.image.colorspace_settings.name == "sRGB":
                    base_img = node.image
                    break

    img_w = img_h = 0
    pixels = None
    if base_img is not None:
        img_w, img_h = base_img.size[0], base_img.size[1]
        if img_w > 0 and img_h > 0:
            pixels = np.empty(img_w * img_h * 4, dtype=np.float32)
            base_img.pixels.foreach_get(pixels)
            pixels = pixels.reshape((img_h, img_w, 4))

    uv_layer = bm.loops.layers.uv.active

    # Preserve BOTH shoes completely!
    # Left shoe lives in X > 0.005 (zero wood ever touches it!).
    # Right shoe lives inside X in [-0.128, 0.005], Y in [-0.115, 0.092].
    # Crescent wooden slab extends far out to X=-0.264, Y=-0.377, Y=+0.155 strictly below Z = z_min + 0.052*h.
    to_del = set()
    z_cut = z_min + 0.054 * h
    for v in bm.verts:
        p = v.co
        if p.z >= z_cut:
            continue
        # Never touch the left sneaker (X > 0.015) unless far outside foot Y bounds
        if p.x > 0.015 and -0.135 <= p.y <= 0.105:
            continue

        # Clearly protruding crescent wood slab outside sneaker bounding envelope
        far_wood = (
            p.x < -0.128
            or p.y < -0.125
            or p.y > 0.102
        )
        if far_wood:
            to_del.add(v)
            continue

        # Right at the contact seam on the outer/lower side of the right shoe, remove ONLY warm wood-colored vertices
        if pixels is not None and uv_layer is not None and p.x < -0.045 and p.z < z_min + 0.046 * h and v.link_loops:
            uv = v.link_loops[0][uv_layer].uv
            px = min(img_w - 1, max(0, int(uv.x * img_w)))
            py = min(img_h - 1, max(0, int(uv.y * img_h)))
            r, g, b = pixels[py, px, 0], pixels[py, px, 1], pixels[py, px, 2]
            # Strict warm golden-brown wood color (far warmer/darker than cream leather upper & midsole)
            if 0.28 < r < 0.72 and 0.14 < g < 0.50 and b < 0.28 and (r - b) > 0.24 and (g - b) > 0.10:
                to_del.add(v)

    if to_del:
        print(f"[blender_prepare_glb] Removing {len(to_del)} stray wooden base vertices...")
        bmesh.ops.delete(bm, geom=list(to_del), context="VERTS")

    # Keep ONLY the largest connected component (drops any detached wood islands/crumbs cleanly)
    bm.verts.ensure_lookup_table()
    visited = bytearray(len(bm.verts))
    components = []
    for v in bm.verts:
        if visited[v.index]:
            continue
        comp = []
        stack = [v]
        visited[v.index] = 1
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if not visited[ov.index]:
                    visited[ov.index] = 1
                    stack.append(ov)
        components.append(comp)

    if len(components) > 1:
        components.sort(key=len, reverse=True)
        crumbs = [v for comp in components[1:] for v in comp]
        print(f"[blender_prepare_glb] Pruning {len(components)-1} detached crumbs ({len(crumbs)} verts)...")
        bmesh.ops.delete(bm, geom=crumbs, context="VERTS")

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.validate(clean_customdata=False)
    mesh.update()


def normalize_character(target_height: float, decimate_ratio: float, z_offset: float = 0.0, clean_base: bool = False):
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError("No mesh objects found in imported file.")

    for obj in meshes:
        if clean_base:
            clean_stray_wood_base(obj)
        else:
            # Always weld split UV seam vertices before decimation so no cracks appear
            if decimate_ratio < 0.99:
                bm = bmesh.new()
                bm.from_mesh(obj.data)
                bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.0002)
                bm.to_mesh(obj.data)
                bm.free()
                obj.data.update()

    # Apply decimation first while mesh is in local space so final bounds are exact
    for obj in meshes:
        bpy.context.view_layer.objects.active = obj
        if decimate_ratio < 0.99:
            before_polys = len(obj.data.polygons)
            mod = obj.modifiers.new(name="WebDecimate", type="DECIMATE")
            mod.decimate_type = "COLLAPSE"
            mod.ratio = decimate_ratio
            mod.use_collapse_triangulate = True
            bpy.ops.object.modifier_apply(modifier=mod.name)
            print(f"[blender_prepare_glb] Decimated {obj.name}: {before_polys} -> {len(obj.data.polygons)} polys")
        for poly in obj.data.polygons:
            poly.use_smooth = True

    # Compute exact world bounds from actual vertices (not coarse bound_box)
    all_pts = []
    for obj in meshes:
        mat_w = obj.matrix_world
        for v in obj.data.vertices:
            all_pts.append(mat_w @ v.co)

    min_z = min(p.z for p in all_pts)
    max_z = max(p.z for p in all_pts)
    current_height = max(max_z - min_z, 1e-4)
    scale_factor = target_height / current_height

    # Center X & Y on the legs/feet (bottom 35% of height) so waving arms never push feet off pedestal center!
    lower_pts = [p for p in all_pts if p.z <= min_z + 0.35 * current_height]
    if lower_pts:
        center_x = 0.5 * (min(p.x for p in lower_pts) + max(p.x for p in lower_pts))
        center_y = 0.5 * (min(p.y for p in lower_pts) + max(p.y for p in lower_pts))
    else:
        center_x = 0.5 * (min(p.x for p in all_pts) + max(p.x for p in all_pts))
        center_y = 0.5 * (min(p.y for p in all_pts) + max(p.y for p in all_pts))

    # Name the root `CharRoot` so OrbitalStage3D.astro automatically animates subtle breathing float!
    root = bpy.data.objects.new("CharRoot", None)
    bpy.context.scene.collection.objects.link(root)

    top_level = [o for o in bpy.context.scene.objects if o.parent is None and o != root]
    for obj in top_level:
        obj.parent = root

    root.location = (-center_x * scale_factor, -center_y * scale_factor, -min_z * scale_factor + z_offset)
    root.scale = (scale_factor, scale_factor, scale_factor)
    bpy.context.view_layer.update()
    print(f"[blender_prepare_glb] Normalized height={target_height:.2f}m (scale={scale_factor:.3f}), grounded at Z={z_offset:.3f}m")


def attach_scifi_stage():
    """Attach refined anti-gravity sci-fi pedestal, non-clipping in-plane rotating holo rings & detailed floating props."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    import build_scifi_pixar_avatar as bsa

    mat_titanium = bsa.make_material("SciFi_Titanium", (0.075, 0.085, 0.11, 1.0), roughness=0.24, metallic=0.88, coat=0.38)
    mat_alloy = bsa.make_material("SciFi_Alloy", (0.60, 0.64, 0.70, 1.0), roughness=0.20, metallic=0.94)
    mat_glow_teal = bsa.make_material("SciFi_Glow_Teal", (0.14, 0.88, 0.82, 1.0), roughness=0.10, emission_color=(0.14, 0.88, 0.82, 1.0), emission_strength=2.6)
    mat_glow_rose = bsa.make_material("SciFi_Glow_Rose", (0.95, 0.38, 0.54, 1.0), roughness=0.10, emission_color=(0.95, 0.38, 0.55, 1.0), emission_strength=2.4)
    mat_vinyl = bsa.make_material("Vinyl_Disc", (0.025, 0.025, 0.032, 1.0), roughness=0.14, metallic=0.38, coat=0.92)
    mat_burgundy = bsa.make_material("Vinyl_Burgundy", (0.20, 0.02, 0.035, 1.0), roughness=0.55)
    mat_cream = bsa.make_material("Vinyl_Cream", (0.91, 0.85, 0.72, 1.0), roughness=0.55)
    mat_silver = bsa.make_material("Vinyl_Silver", (0.90, 0.92, 0.95, 1.0), roughness=0.14, metallic=0.96)

    laptop_img = bsa.generate_holo_laptop_screen(512, 320)
    mat_laptop_screen = bsa.make_textured_material(
        "HoloLaptop_ScreenMat",
        laptop_img,
        roughness=0.12,
        coat=0.6,
        emission_image=laptop_img,
        emission_strength=1.35,
    )

    pedestal_grp = bsa.create_empty("Pedestal_Group", (0, 0, 0))
    ring_outer_pivot = bsa.create_empty("RingOuter_Pivot", (0, 0.30, 1.15))
    ring_inner_pivot = bsa.create_empty("RingInner_Pivot", (0, 0.25, 1.15))
    prop_laptop_pivot = bsa.create_empty("PropLaptop_Pivot", (0.78, 0.04, 1.32))
    prop_vinyl_pivot = bsa.create_empty("PropVinyl_Pivot", (-0.78, 0.04, 1.14))
    prop_core_pivot = bsa.create_empty("PropCore_Pivot", (0.58, 0.32, 1.74))

    # Pedestal (top pad at Z = 0.145)
    bsa.create_cylinder("Pedestal_Base", radius1=0.56, radius2=0.50, depth=0.072, vertices=56, location=(0, 0, 0.036), parent=pedestal_grp, mat=mat_titanium)
    bsa.create_cylinder("Pedestal_Deck", radius1=0.455, radius2=0.445, depth=0.048, vertices=56, location=(0, 0, 0.096), parent=pedestal_grp, mat=mat_alloy)
    bsa.create_cylinder("Pedestal_TopPad", radius1=0.395, radius2=0.395, depth=0.026, vertices=56, location=(0, 0, 0.132), parent=pedestal_grp, mat=mat_titanium)
    bsa.create_torus_arc("Pedestal_EnergyRing_Teal", major_r=0.468, minor_r=0.010, steps=72, location=(0, 0, 0.084), parent=pedestal_grp, mat=mat_glow_teal)
    bsa.create_torus_arc("Pedestal_EnergyRing_Rose", major_r=0.402, minor_r=0.0075, steps=72, location=(0, 0, 0.143), parent=pedestal_grp, mat=mat_glow_rose)
    for i in range(4):
        ang = math.radians(45 + i * 90)
        bsa.create_box(f"Pedestal_Fin_{i}", size=(0.115, 0.044, 0.048), bevel=0.008, location=(math.cos(ang) * 0.508, math.sin(ang) * 0.508, 0.060), rotation=(0, 0, ang), parent=pedestal_grp, mat=mat_alloy)

    # Dual Counter-Rotating Holo Rings (arcs upright in XZ plane so Three.js rotation.z spins cleanly in-plane!)
    ring_outer_pivot.rotation_euler = (0, 0, 0)
    bsa.create_torus_arc("HoloRing_Outer_Arc1", major_r=0.92, minor_r=0.011, start_deg=14, end_deg=166, steps=64, rotation=(math.radians(90), 0, 0), parent=ring_outer_pivot, mat=mat_alloy)
    bsa.create_torus_arc("HoloRing_Outer_Arc2", major_r=0.92, minor_r=0.011, start_deg=194, end_deg=346, steps=64, rotation=(math.radians(90), 0, 0), parent=ring_outer_pivot, mat=mat_alloy)
    bsa.create_torus_arc("HoloRing_Outer_Glow", major_r=0.942, minor_r=0.005, start_deg=0, end_deg=360, steps=80, rotation=(math.radians(90), 0, 0), parent=ring_outer_pivot, mat=mat_glow_teal)
    for k in range(4):
        a = math.radians(k * 90)
        bsa.create_box(f"OuterNode_{k}", size=(0.052, 0.024, 0.024), bevel=0.005, location=(0.92 * math.cos(a), 0, 0.92 * math.sin(a)), rotation=(0, -a, 0), parent=ring_outer_pivot, mat=mat_glow_rose)

    ring_inner_pivot.rotation_euler = (0, 0, 0)
    bsa.create_torus_arc("HoloRing_Inner_Main", major_r=0.77, minor_r=0.0065, start_deg=0, end_deg=360, steps=72, rotation=(math.radians(90), 0, 0), parent=ring_inner_pivot, mat=mat_glow_rose)
    bsa.create_torus_arc("HoloRing_Inner_Accent", major_r=0.745, minor_r=0.009, start_deg=24, end_deg=156, steps=48, rotation=(math.radians(90), 0, 0), parent=ring_inner_pivot, mat=mat_titanium)
    bsa.create_torus_arc("HoloRing_Inner_Accent2", major_r=0.745, minor_r=0.009, start_deg=204, end_deg=336, steps=48, rotation=(math.radians(90), 0, 0), parent=ring_inner_pivot, mat=mat_titanium)

    # Floating Cyber Laptop with glowing code/waveform UI
    prop_laptop_pivot.rotation_euler = (math.radians(10), math.radians(-12), math.radians(-26))
    bsa.create_box("HoloLaptop_Base", size=(0.25, 0.165, 0.012), bevel=0.004, parent=prop_laptop_pivot, mat=mat_alloy)
    bsa.create_box("HoloLaptop_Keyboard", size=(0.205, 0.078, 0.004), bevel=0.001, location=(0, 0.016, 0.006), parent=prop_laptop_pivot, mat=mat_titanium)
    bsa.create_box("HoloLaptop_Trackpad", size=(0.068, 0.044, 0.002), bevel=0.001, location=(0, -0.048, 0.006), parent=prop_laptop_pivot, mat=mat_titanium)
    bsa.create_box("HoloLaptop_ScreenFrame", size=(0.25, 0.010, 0.158), bevel=0.003, location=(0, 0.078, 0.082), rotation=(math.radians(-16), 0, 0), parent=prop_laptop_pivot, mat=mat_titanium)

    smesh = bpy.data.meshes.new("HoloLaptop_ScreenGlow")
    sbm = bmesh.new()
    suv = sbm.loops.layers.uv.new("UVMap")
    sw, sh = 0.114, 0.069
    sf = sbm.faces.new((
        sbm.verts.new(Vector((-sw, 0.0, -sh))),
        sbm.verts.new(Vector((sw, 0.0, -sh))),
        sbm.verts.new(Vector((sw, 0.0, sh))),
        sbm.verts.new(Vector((-sw, 0.0, sh))),
    ))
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
    bsa.link_obj(sobj, parent=prop_laptop_pivot, mat=mat_laptop_screen)

    # Floating Cyber Vinyl Record
    prop_vinyl_pivot.rotation_euler = (math.radians(74), math.radians(15), math.radians(24))
    bsa.create_cylinder("HoloVinyl_Disc", radius1=0.150, radius2=0.150, depth=0.009, vertices=56, parent=prop_vinyl_pivot, mat=mat_vinyl)
    bsa.create_cylinder("HoloVinyl_Label", radius1=0.054, radius2=0.054, depth=0.012, vertices=40, parent=prop_vinyl_pivot, mat=mat_burgundy)
    bsa.create_torus_arc("HoloVinyl_LabelTrim", major_r=0.044, minor_r=0.0022, steps=40, location=(0, 0, 0.006), parent=prop_vinyl_pivot, mat=mat_cream)
    bsa.create_cylinder("HoloVinyl_Spindle", radius1=0.007, radius2=0.007, depth=0.018, vertices=18, parent=prop_vinyl_pivot, mat=mat_silver)
    for gr in (0.082, 0.108, 0.130):
        bsa.create_torus_arc(f"HoloVinyl_Groove_{int(gr*100)}", major_r=gr, minor_r=0.0012, steps=48, location=(0, 0, 0.0046), parent=prop_vinyl_pivot, mat=mat_titanium)
    bsa.create_torus_arc("HoloVinyl_GlowRim", major_r=0.153, minor_r=0.005, steps=56, parent=prop_vinyl_pivot, mat=mat_glow_rose)

    # Floating AI Core Crystal
    core_mesh = bpy.data.meshes.new("AI_Core_Crystal")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.062)
    bm.to_mesh(core_mesh)
    bm.free()
    bsa.link_obj(bpy.data.objects.new("AI_Core_Crystal", core_mesh), parent=prop_core_pivot, mat=mat_glow_teal)
    bsa.create_torus_arc("AI_Core_Orbit1", major_r=0.102, minor_r=0.0048, steps=48, rotation=(math.radians(60), math.radians(25), 0), parent=prop_core_pivot, mat=mat_glow_rose)
    bsa.create_torus_arc("AI_Core_Orbit2", major_r=0.088, minor_r=0.0038, steps=48, rotation=(math.radians(-48), math.radians(62), 0), parent=prop_core_pivot, mat=mat_alloy)


def export_glb(output_path: str):
    for obj in list(bpy.context.scene.objects):
        if obj.type in ("CAMERA", "LIGHT"):
            bpy.data.objects.remove(obj, do_unlink=True)
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=output_path,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_draco_mesh_compression_enable=False,
        export_image_format="WEBP",
        export_image_quality=88,
        export_animations=True,
    )
    size_kb = os.path.getsize(output_path) / 1024
    tri_count = sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type == "MESH")
    print(f"[vibe-blog-3d] Exported web-ready GLB: {output_path} ({size_kb:.1f} KB, ~{tri_count} polys)")


def main():
    args = parse_args()
    clear_scene()
    import_model(args.input)
    resize_textures(args.max_tex_size)
    normalize_character(
        args.height,
        args.decimate,
        z_offset=0.145 if args.add_scifi_stage else 0.0,
        clean_base=args.clean_base,
    )
    if args.add_scifi_stage:
        attach_scifi_stage()
    export_glb(args.output)
    if args.qa_dir:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)
        import build_scifi_pixar_avatar as bsa
        bsa.render_qa_views(args.qa_dir)


if __name__ == "__main__":
    main()
