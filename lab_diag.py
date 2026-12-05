"""Diagnostics for build_skin.py (Blender 3.0.1, headless).

Every public function swallows its own exceptions: a diagnostic must never
stop the export. Output goes to ./diag (uploaded as its own artifact).
"""
import json
import math
import os
import traceback

import numpy as np

DIAG = "diag"
REPORT = {}


def log(*a):
    print("[LAB]", *a, flush=True)


def _safe(fn):
    def wrapper(*a, **k):
        try:
            return fn(*a, **k)
        except Exception:
            log("DIAG FAILED in", fn.__name__)
            traceback.print_exc()
            return None
    wrapper.__name__ = fn.__name__
    return wrapper


# ---------------------------------------------------------------- geometry
def world_coords(obj):
    """Rest-pose vertex positions in world space, (N, 3) float32."""
    me = obj.data
    n = len(me.vertices)
    co = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get("co", co)
    m = np.array(obj.matrix_world, dtype=np.float64)
    return (co.reshape(n, 3) @ m[:3, :3].T + m[:3, 3]).astype(np.float32)


def world_normals(obj):
    me = obj.data
    n = len(me.vertices)
    nr = np.empty(n * 3, dtype=np.float32)
    me.vertices.foreach_get("normal", nr)
    m = np.array(obj.matrix_world, dtype=np.float64)[:3, :3]
    out = nr.reshape(n, 3) @ np.linalg.inv(m).T  # inverse-transpose
    ln = np.linalg.norm(out, axis=1, keepdims=True)
    ln[ln < 1e-12] = 1.0
    return (out / ln).astype(np.float32)


def mesh_bbox(meshes):
    pts = [world_coords(o) for o in meshes if len(o.data.vertices)]
    if not pts:
        return None
    a = np.concatenate(pts)
    return a.min(0), a.max(0)


def bone_segments(arm):
    mw = arm.matrix_world
    return {b.name: (np.array(mw @ b.head_local), np.array(mw @ b.tail_local))
            for b in arm.data.bones}


def _fmt(v):
    return "(%.4f %.4f %.4f)" % tuple(float(x) for x in v)


# ------------------------------------------------------------ scale report
@_safe
def measure(tag, arm, meshes):
    """Log mesh height vs bone b_1 height (world space) and store in REPORT."""
    bb = mesh_bbox(meshes)
    bones = bone_segments(arm)
    heads = np.array([h for h, _ in bones.values()])
    rec = {"tag": tag, "meshes": [o.name for o in meshes][:8],
           "bones_total": len(bones)}
    if bb is not None:
        mn, mx = bb
        size = mx - mn
        rec.update(mesh_min=mn.tolist(), mesh_max=mx.tolist(), mesh_size=size.tolist())
        log(tag, "mesh bbox min", _fmt(mn), "max", _fmt(mx), "size", _fmt(size))
    rec.update(bone_head_z_min=float(heads[:, 2].min()), bone_head_z_max=float(heads[:, 2].max()))
    b1 = bones.get("b_1")
    if b1 is not None:
        h, t = b1
        rec.update(b1_head=h.tolist(), b1_tail=t.tolist())
        log(tag, "b_1 head", _fmt(h), "tail", _fmt(t))
        if bb is not None and (mx[2] - mn[2]) > 1e-9:
            ratio = (h[2] - mn[2]) / (mx[2] - mn[2])
            rec["b1_height_over_mesh_height"] = float(ratio)
            log(tag, "b_1 z - mesh min z = %.4f ; mesh height = %.4f ; ratio = %.3f "
                "(manusia normal ~0.50-0.58)" % (h[2] - mn[2], mx[2] - mn[2], ratio))
    try:
        from MT_Framework_Tools.MTframework_MMD_body import mt_body_bones
        slots = mt_body_bones(arm)
        rec["body_slots_z"] = {str(s): float((arm.matrix_world @ b.head_local)[2])
                               for s, b in sorted(slots.items())}
        log(tag, "slot z:", {s: round(z, 4) for s, z in
                             ((int(k), v) for k, v in rec["body_slots_z"].items())})
    except Exception as exc:
        log(tag, "mt_body_bones unavailable:", exc)
    REPORT[tag] = rec
    return rec


@_safe
def log_scale_change(before, after):
    if not before or not after or "mesh_size" not in before or "mesh_size" not in after:
        return
    b, a = before["mesh_size"], after["mesh_size"]
    s = [a[i] / b[i] if b[i] > 1e-12 else float("nan") for i in range(3)]
    REPORT["measured_align_scale_xyz"] = s
    log("align: ukuran mesh sebelum", _fmt(b), "sesudah", _fmt(a),
        "=> skala terukur x/y/z = %.4f %.4f %.4f (bandingkan dengan 'MMD 缩放' di log)" % tuple(s))


@_safe
def compare_to_template(tpl, cur):
    if not tpl or not cur or "mesh_size" not in tpl or "mesh_size" not in cur:
        return
    ratio = cur["mesh_size"][2] / tpl["mesh_size"][2] if tpl["mesh_size"][2] > 1e-9 else float("nan")
    REPORT["height_vs_template"] = ratio
    log("tinggi mesh Camellya / tinggi mesh template Galbrena = %.3f "
        "(sekitar 1.0 = skala cocok; <0.7 atau >1.4 = curiga)" % ratio)


# ----------------------------------------------------- software rasterizer
def soft_raster(points, normals, segs, view, size=900, ref_lines=(), pad=0.08):
    """Orthographic point-splat render, no GPU. Returns (size,size,4) float32.

    view 'front': camera at -Y looking +Y (u=x, v=z). 'side': camera at +X (u=y, v=z).
    segs: list of (head, tail) bone segments, drawn red on top.
    ref_lines: list of (z, (r,g,b)) horizontal guide lines.
    """
    allp = [points] + ([np.array([s[0] for s in segs] + [s[1] for s in segs])] if segs else [])
    allp = np.concatenate(allp)
    if view == "front":
        uvd = lambda p: (p[:, 0], p[:, 2], p[:, 1])
        facing = np.array([0.0, -1.0, 0.0])
    else:
        uvd = lambda p: (p[:, 1], p[:, 2], -p[:, 0])
        facing = np.array([1.0, 0.0, 0.0])
    u, v, _ = uvd(allp)
    cu, cv = (u.min() + u.max()) / 2, (v.min() + v.max()) / 2
    ext = max(u.max() - u.min(), v.max() - v.min(), 1e-6)
    s = size * (1 - 2 * pad) / ext
    img = np.empty((size, size, 4), np.float32)
    img[:] = (0.13, 0.14, 0.16, 1.0)

    def to_px(p):
        pu, pv, pd = uvd(p)
        return ((pu - cu) * s + size / 2).astype(np.int64), ((pv - cv) * s + size / 2).astype(np.int64), pd

    for z, col in ref_lines:
        y = int((z - cv) * s + size / 2)
        if 1 <= y < size - 1:
            for dy in (-1, 0, 1):
                img[y + dy, ::2, :3] = col

    if len(points):
        px, py, depth = to_px(points)
        lam = np.clip(normals @ facing, 0, 1) if normals is not None else np.ones(len(points))
        shade = (0.30 + 0.70 * lam).astype(np.float32)
        order = np.argsort(-depth)  # far first, near last (last write wins)
        px, py, shade = px[order], py[order], shade[order]
        for dx in (0, 1):
            for dy in (0, 1):
                x, y = px + dx, py + dy
                ok = (x >= 0) & (x < size) & (y >= 0) & (y < size)
                img[y[ok], x[ok], :3] = (shade[ok, None] * np.array([0.88, 0.80, 0.74], np.float32))
    for h, t in segs:
        k = np.linspace(0, 1, 40)[:, None]
        pts = h[None, :] * (1 - k) + t[None, :] * k
        x, y, _ = to_px(pts)
        for dx in (0, 1):
            ok = (x + dx >= 0) & (x + dx < size) & (y >= 0) & (y < size)
            img[y[ok], x[ok] + dx, :3] = (1.0, 0.15, 0.15)
    return img


def _save_png(rgba, path):
    import bpy
    h, w = rgba.shape[:2]
    im = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    try:
        im.pixels.foreach_set(rgba.ravel())
        im.filepath_raw = os.path.abspath(path)
        im.file_format = "PNG"
        im.save()
    finally:
        bpy.data.images.remove(im)


@_safe
def soft_preview(tag, arm, meshes, template_bbox=None):
    """Always-works preview: front + side PNG, bones in red, guide lines:
    green = mesh min/max z, blue = b_1 head z, orange = template mesh top z."""
    os.makedirs(DIAG, exist_ok=True)
    pts = np.concatenate([world_coords(o) for o in meshes if len(o.data.vertices)])
    nrm = np.concatenate([world_normals(o) for o in meshes if len(o.data.vertices)])
    segs = list(bone_segments(arm).values())
    guides = [(float(pts[:, 2].min()), (0.2, 1.0, 0.2)), (float(pts[:, 2].max()), (0.2, 1.0, 0.2))]
    b1 = bone_segments(arm).get("b_1")
    if b1 is not None:
        guides.append((float(b1[0][2]), (0.3, 0.5, 1.0)))
    if template_bbox is not None:
        guides.append((float(template_bbox[1][2]), (1.0, 0.6, 0.1)))
    for view in ("front", "side"):
        path = os.path.join(DIAG, "soft_%s_%s.png" % (tag, view))
        _save_png(soft_raster(pts, nrm, segs, view, ref_lines=guides), path)
        log("preview software ditulis:", path)


# -------------------------------------------------------- Workbench render
@_safe
def wb_render(name, arm, meshes, view="front", res=900):
    """Real render via Workbench (camera + sun). Needs a GL context: CI runs
    blender under xvfb-run. Falls back silently (soft_preview still exists)."""
    import bpy
    from mathutils import Vector
    os.makedirs(DIAG, exist_ok=True)
    sc = bpy.context.scene
    bb = mesh_bbox(meshes)
    mn, mx = bb
    ctr = (mn + mx) / 2
    ext = float(max(mx - mn))
    created = []

    # thin red double-triangles standing in for bones (armatures do not render)
    verts, faces = [], []
    w = ext * 0.004
    for h, t in bone_segments(arm).values():
        for off in (np.array([w, 0, 0]), np.array([0, w, 0])):
            i = len(verts)
            verts += [tuple(h), tuple(t), tuple(h + off)]
            faces.append((i, i + 1, i + 2))
    bme = bpy.data.meshes.new("dbg_bones")
    bme.from_pydata(verts, [], faces)
    bobj = bpy.data.objects.new("dbg_bones", bme)
    mat = bpy.data.materials.new("dbg_red")
    mat.diffuse_color = (1, 0.1, 0.1, 1)
    bme.materials.append(mat)
    sc.collection.objects.link(bobj)
    created.append(bobj)

    cam_d = bpy.data.cameras.new("dbg_cam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = ext * 1.3
    cam_d.clip_start, cam_d.clip_end = 0.001, ext * 50
    cam = bpy.data.objects.new("dbg_cam", cam_d)
    d = ext * 5
    if view == "front":
        cam.location = Vector((ctr[0], ctr[1] - d, ctr[2]))
        cam.rotation_euler = (math.pi / 2, 0, 0)
    else:
        cam.location = Vector((ctr[0] + d, ctr[1], ctr[2]))
        cam.rotation_euler = (math.pi / 2, 0, math.pi / 2)
    sun_d = bpy.data.lights.new("dbg_sun", "SUN")
    sun = bpy.data.objects.new("dbg_sun", sun_d)
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    for o in (cam, sun):
        sc.collection.objects.link(o)
        created.append(o)

    world = bpy.data.worlds.new("dbg_world")
    world.color = (0.13, 0.14, 0.16)
    old = dict(engine=sc.render.engine, cam=sc.camera, world=sc.world,
               rx=sc.render.resolution_x, ry=sc.render.resolution_y,
               fp=sc.render.filepath, pct=sc.render.resolution_percentage)
    hidden = {o: o.hide_render for o in bpy.data.objects}
    try:
        for o in bpy.data.objects:
            o.hide_render = not (o in meshes or o is bobj)
        sc.camera = cam
        sc.world = world
        sc.render.engine = "BLENDER_WORKBENCH"
        sc.render.resolution_x = sc.render.resolution_y = res
        sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = "PNG"
        sc.display.shading.light = "STUDIO"
        sc.display.shading.color_type = "TEXTURE"
        sc.display.shading.show_object_outline = False
        sc.render.filepath = os.path.abspath(os.path.join(DIAG, name))
        bpy.ops.render.render(write_still=True)
        log("render Workbench ditulis:", sc.render.filepath, "ada:", os.path.exists(sc.render.filepath))
    finally:
        for o, hr in hidden.items():
            if o.name in bpy.data.objects:
                o.hide_render = hr
        sc.render.engine, sc.camera, sc.world = old["engine"], old["cam"], old["world"]
        sc.render.resolution_x, sc.render.resolution_y = old["rx"], old["ry"]
        sc.render.filepath, sc.render.resolution_percentage = old["fp"], old["pct"]
        for o in created:
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.worlds.remove(world)


# --------------------------------------------------------------- round trip
@_safe
def roundtrip(arc_path):
    """Import an exported arc into a clean scene and count what comes back."""
    import addon_utils
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("MT_Framework_Tools", default_set=True)
    before = {o.name for o in bpy.data.objects}
    bpy.ops.mt_framework.import_arc(filepath=os.path.abspath(arc_path))
    new = [o for o in bpy.data.objects if o.name not in before]
    meshes = [o for o in new if o.type == "MESH"]
    arms = [o for o in new if o.type == "ARMATURE"]
    rec = {"arc": arc_path, "meshes": len(meshes), "armatures": len(arms),
           "bones": [len(a.data.bones) for a in arms],
           "mesh_info": [{"name": m.name, "verts": len(m.data.vertices),
                          "polys": len(m.data.polygons), "vgroups": len(m.vertex_groups)}
                         for m in meshes]}
    bb = mesh_bbox(meshes) if meshes else None
    if bb is not None:
        rec["bbox_min"], rec["bbox_max"] = bb[0].tolist(), bb[1].tolist()
    REPORT["roundtrip_" + os.path.basename(arc_path)] = rec
    log("ROUNDTRIP", arc_path, "meshes:", rec["meshes"], "verts:",
        [m["verts"] for m in rec["mesh_info"]], "bones:", rec["bones"])
    if not meshes:
        log("ROUNDTRIP: 0 mesh setelah import balik => exporter tidak menulis mesh")
    return rec


@_safe
def dump_report():
    os.makedirs(DIAG, exist_ok=True)
    with open(os.path.join(DIAG, "scale_report.json"), "w") as fh:
        json.dump(REPORT, fh, indent=2, default=float)
    log("scale_report.json ditulis")
