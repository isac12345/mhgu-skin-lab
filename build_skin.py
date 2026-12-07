"""Headless MHGU skin build: MMD PMX -> rig to MHGU body -> export .arc."""
import glob
import os
import sys
import traceback

import addon_utils
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bone_lut  # noqa: E402
import lab_diag as D  # noqa: E402


def log(*a):
    print("[LAB]", *a, flush=True)


def deselect():
    for o in bpy.data.objects:
        o.select_set(False)


def main():
    addon_utils.enable("MT_Framework_Tools", default_set=True)
    addon_utils.enable("mmd_tools", default_set=True)

    pmx = sorted(glob.glob("model/**/*.pmx", recursive=True))
    bpy.ops.mmd_tools.import_model(
        filepath=os.path.abspath(pmx[0]),
        scale=0.08,
        types={"MESH", "ARMATURE", "PHYSICS", "DISPLAY", "MORPHS"},
        clean_model=True,
        rename_bones=False,
    )
    mmd = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    log("mmd:", mmd.name, "bones:", len(mmd.data.bones))

    deselect()
    mmd.select_set(True)
    bpy.context.view_layer.objects.active = mmd
    for op in ("mmd_apply_t_pose", "mmd_bake_grip"):
        getattr(bpy.ops.mt_framework, op)()

    tpl = os.environ.get("TPL", "test/body_galbrena.arc")
    bpy.ops.mt_framework.import_arc(filepath=os.path.abspath(tpl))
    mt = bpy.data.objects["MT_Armature"]
    tpl_meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == mt]
    log("tpl:", tpl, "mt bones:", len(mt.data.bones), "tpl meshes:", len(tpl_meshes),
        [o.name for o in tpl_meshes[:3]], "verts:", sum(len(o.data.vertices) for o in tpl_meshes))
    slot = tpl_meshes[0].name if tpl_meshes else "000_body"
    os.makedirs("diag", exist_ok=True)
    tpl_rec = D.measure("template", mt, tpl_meshes)
    orig_names = {b.name for b in mt.data.bones}  # 254 tulang asli, sebelum migrasi
    old_heads = {b.name: tuple(b.head_local) for b in mt.data.bones}
    tpl_bb = D.mesh_bbox(tpl_meshes)
    D.soft_preview("template", mt, tpl_meshes)
    for o in tpl_meshes:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()

    pre_meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == mmd]
    before_rec = D.measure("mmd_before_align", mt, pre_meshes)

    deselect()
    mmd.select_set(True)
    bpy.context.view_layer.objects.active = mmd
    skip_align = os.environ.get("SKIP_ALIGN") == "1"
    for op in ("mmd_align_body", "mmd_migrate_bones"):
        if op == "mmd_align_body" and skip_align:
            log("SKIP_ALIGN=1: mmd_align_body dilewati (tinggi mesh tetap)")
            continue
        if op == "mmd_align_body" and os.environ.get("ALIGN_GROUND", "ankle") == "ankle":
            from MT_Framework_Tools.MTframework_MHGU import CENTER_OFFSET_OBJ_KEY, get_object_center_offset
            from MT_Framework_Tools.MTframework_MMD_body import mt_body_bones
            slots = mt_body_bones(mt)
            ankle_z = sum((mt.matrix_world @ slots[s].head_local).z for s in (4, 7)) / 2
            true_ground = ankle_z - 0.0086
            off = get_object_center_offset(mt, bpy.context.scene)
            _old = mt.get(CENTER_OFFSET_OBJ_KEY)
            old = None if _old is None else [float(v) for v in _old]  # salin SEBELUM ditimpa
            log("align: ground bawaan %.4f -> ground tapak kaki %.4f (ankle MT z %.4f)"
                % (off.z, true_ground, ankle_z))
            mt[CENTER_OFFSET_OBJ_KEY] = [off.x, off.y, true_ground]
            try:
                getattr(bpy.ops.mt_framework, op)()
            finally:
                if old is None:
                    del mt[CENTER_OFFSET_OBJ_KEY]
                else:
                    mt[CENTER_OFFSET_OBJ_KEY] = [float(v) for v in old]
            back = get_object_center_offset(mt, bpy.context.scene)
            log("align: center offset dipulihkan z=%.4f (harus %.4f)" % (back.z, off.z))
            if abs(back.z - off.z) > 1e-6:
                raise RuntimeError("center offset gagal dipulihkan: %.6f != %.6f" % (back.z, off.z))
            log(op, "ok (ground tapak kaki)")
            continue
        getattr(bpy.ops.mt_framework, op)()
        log(op, "ok")

    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == mmd]
    after_rec = D.measure("after_align", mt, meshes)
    D.log_scale_change(before_rec, after_rec)
    D.compare_to_template(tpl_rec, after_rec)
    D.soft_preview("after_align", mt, meshes, tpl_bb)
    deselect()
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.mt_framework.mmd_bind_body()
    d = meshes[0].dimensions
    log("bound:", meshes[0].name, "parent:", meshes[0].parent.name,
        "vgroups:", len(meshes[0].vertex_groups), "verts:", len(meshes[0].data.vertices),
        "dims: %.3f %.3f %.3f" % (d.x, d.y, d.z))
    log("scale: mesh.scale", tuple(round(v, 5) for v in meshes[0].scale),
        "mesh world scale", tuple(round(v, 5) for v in meshes[0].matrix_world.to_scale()),
        "MT world scale", tuple(round(v, 5) for v in mt.matrix_world.to_scale()))
    bound_rec = D.measure("after_bind", mt, [meshes[0]])
    D.compare_to_template(tpl_rec, bound_rec)
    D.soft_preview("after_bind", mt, [meshes[0]], tpl_bb)

    # Lipat bobot tulang migrasi ke tulang asli terdekat (exporter hanya menulis 254 tulang asli)
    import weight_fold as WF
    from MT_Framework_Tools.MTframework_MMD_body import mt_body_bones
    WF.fold_mesh(meshes[0], mt, orig_names, mt_body_bones(mt)[1].name, log=log, report=D.REPORT)

    deselect()
    meshes[0].select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    log("selected:", [o.name for o in bpy.context.selected_objects])

    textured = False
    try:
        bpy.ops.mt_framework.make_atlas(size="2048")
        textured = True
    except Exception:
        traceback.print_exc()

    D.wb_render("preview.png", mt, [meshes[0]], "front")
    D.wb_render("preview_side.png", mt, [meshes[0]], "side")
    deselect()
    meshes[0].select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]

    if os.environ.get("WRITEBACK") == "1":
        import skeleton_fit
        try:
            skeleton_fit.fit_skeleton(mt, orig_names, old_heads, log=log, report=D.REPORT)
            D.soft_preview("after_fit", mt, [meshes[0]], tpl_bb)
        except Exception:
            traceback.print_exc()
            D.REPORT["writeback_error"] = traceback.format_exc()
            log("WRITEBACK gagal; export lanjut tanpa write-back")
        deselect()
        meshes[0].select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]

    os.makedirs("out", exist_ok=True)
    bpy.ops.mt_framework.export_mod(filepath=os.path.abspath("out/body.arc"), embed_atlas=textured)
    if os.environ.get("IDENTITY_LUT") == "1":  # JANGAN dipakai: bikin T-pose di game
        log("lut: body.arc", bone_lut.fix_arc("out/body.arc"), "MOD -> identitas")
    _alpha = os.environ.get("ALPHA_VALUE", "off")
    if _alpha != "off":
        import alpha_fix
        log("alpha_fix: entri diubah =", alpha_fix.patch_arc("out/body.arc", int(_alpha), log=log))
    if os.environ.get("ATLAS_FIX", "1") == "1":
        import atlas_fix
        try:
            log("atlas_fix: entri diubah =", atlas_fix.patch_arc("out/body.arc", diag_dir="diag", log=log))
        except Exception:
            traceback.print_exc()
            log("atlas_fix gagal; lanjut tanpa")
    log("out:", [(f, os.path.getsize(os.path.join("out", f))) for f in os.listdir("out")])

    # Empty arcs for the remaining slots so vanilla armor pieces do not show.
    base = os.environ.get("PARTS", "test/parts")
    for part in ("arm", "helm", "leg", "wst"):
        src = os.path.join(base, part + ".arc")
        if not os.path.exists(src):
            log("no template for", part)
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        addon_utils.enable("MT_Framework_Tools", default_set=True)
        bpy.ops.mt_framework.import_arc(filepath=os.path.abspath(src))
        for o in [o for o in bpy.data.objects if o.type == "MESH"]:
            bpy.data.objects.remove(o, do_unlink=True)
        deselect()
        bpy.ops.mt_framework.export_mod(filepath=os.path.abspath("out/%s.arc" % part))
        if os.environ.get("IDENTITY_LUT") == "1":
            bone_lut.fix_arc("out/%s.arc" % part)
        log(part, "empty export:", os.path.getsize("out/%s.arc" % part))

    if os.environ.get("WRITEBACK") == "1":
        import skeleton_fit
        try:
            skeleton_fit.copy_bone_section("out/body.arc", ["out/%s.arc" % p for p in ("arm", "helm", "leg", "wst")],
                                           log=log, report=D.REPORT)
        except Exception:
            traceback.print_exc()
            log("copy_bone_section gagal")
    log("out:", [(f, os.path.getsize(os.path.join("out", f))) for f in sorted(os.listdir("out"))])

    # Round trip: import the exported body.arc into a clean scene and count meshes.
    D.roundtrip("out/body.arc")


_failed = False
try:
    main()
except Exception:
    traceback.print_exc()
    _failed = True
finally:
    D.dump_report()
if _failed:
    sys.exit(1)
