"""Headless MHGU skin build: MMD PMX -> rig to MHGU body -> export .arc."""
import glob
import os
import traceback

import addon_utils
import bpy


def log(*a):
    print("[LAB]", *a, flush=True)


def enable():
    addon_utils.enable("MT_Framework_Tools", default_set=True)
    addon_utils.enable("mmd_tools", default_set=True)
    log("mt:", hasattr(bpy.ops, "mt_framework"), "mmd:", hasattr(bpy.ops, "mmd_tools"))


def deselect():
    for o in bpy.data.objects:
        o.select_set(False)


def mmd_objects():
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE" and o.name != "MT_Armature"]
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() not in (None,) and o.find_armature().name != "MT_Armature"]
    return arms, meshes


def main():
    enable()

    pmx = sorted(glob.glob("model/**/*.pmx", recursive=True))
    log("pmx:", pmx)
    if not pmx:
        return
    bpy.ops.mmd_tools.import_model(
        filepath=os.path.abspath(pmx[0]),
        scale=0.08,
        types={"MESH", "ARMATURE", "PHYSICS", "DISPLAY", "MORPHS"},
        clean_model=True,
        rename_bones=False,
    )
    arms, meshes = mmd_objects()
    log("mmd arms:", [o.name for o in arms], "meshes:", len(meshes))
    if not arms:
        return
    mmd = arms[0]
    log("mmd bones:", len(mmd.data.bones))

    deselect()
    mmd.select_set(True)
    bpy.context.view_layer.objects.active = mmd
    for op in ("mmd_apply_t_pose", "mmd_bake_grip"):
        try:
            getattr(bpy.ops.mt_framework, op)()
            log(op, "ok")
        except Exception:
            traceback.print_exc()

    bpy.ops.mt_framework.import_arc(filepath=os.path.abspath("test/body.arc"))
    mt = bpy.data.objects.get("MT_Armature")
    log("mt armature:", mt.name if mt else None, "bones:", len(mt.data.bones) if mt else 0)

    deselect()
    mmd.select_set(True)
    bpy.context.view_layer.objects.active = mmd
    for op in ("mmd_align_body", "mmd_migrate_bones"):
        try:
            getattr(bpy.ops.mt_framework, op)()
            log(op, "ok")
        except Exception:
            traceback.print_exc()

    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == mmd]
    deselect()
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0] if meshes else mmd
    try:
        bpy.ops.mt_framework.mmd_bind_body()
        log("bind ok")
    except Exception:
        traceback.print_exc()

    log("materials:")
    for m in meshes:
        log(" mesh:", m.name, "verts:", len(m.data.vertices), "mats:", [s.material.name for s in m.material_slots if s.material])

    os.makedirs("out", exist_ok=True)
    try:
        bpy.ops.mt_framework.export_mod(filepath=os.path.abspath("out/body.arc"))
        log("export ok:", os.path.exists("out/body.arc"), os.path.getsize("out/body.arc") if os.path.exists("out/body.arc") else 0)
    except Exception:
        traceback.print_exc()


try:
    main()
except Exception:
    traceback.print_exc()
