"""Headless MHGU skin build: MMD PMX -> rig to MHGU body -> export .arc."""
import glob
import os
import traceback

import addon_utils
import bpy


def log(*a):
    print("[LAB]", *a, flush=True)


def deselect():
    for o in bpy.data.objects:
        o.select_set(False)


def main():
    addon_utils.enable("MT_Framework_Tools", default_set=True)
    addon_utils.enable("mmd_tools", default_set=True)

    pmx = sorted(glob.glob("model/**/*.pmx", recursive=True))
    log("pmx:", pmx)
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
        log(op, "ok")

    bpy.ops.mt_framework.import_arc(filepath=os.path.abspath("test/body.arc"))
    mt = bpy.data.objects["MT_Armature"]
    tpl = [o for o in bpy.data.objects if o.type == "MESH"]
    log("template meshes:", [(o.name, len(o.data.vertices)) for o in tpl])
    slots = sorted(o.name for o in tpl)
    for o in tpl:
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()

    deselect()
    mmd.select_set(True)
    bpy.context.view_layer.objects.active = mmd
    for op in ("mmd_align_body", "mmd_migrate_bones"):
        getattr(bpy.ops.mt_framework, op)()
        log(op, "ok")

    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.find_armature() == mmd]
    deselect()
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.mt_framework.mmd_bind_body()
    log("bind ok, parent:", meshes[0].parent.name if meshes[0].parent else None,
        "vgroups:", len(meshes[0].vertex_groups))

    # The exporter matches template slots by the Mesh_NNN suffix.
    meshes[0].name = slots[0] if slots else "Mesh_0"
    log("renamed to:", meshes[0].name)

    deselect()
    meshes[0].select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    log("selected:", [o.name for o in bpy.context.selected_objects])

    os.makedirs("out", exist_ok=True)
    bpy.ops.mt_framework.export_mod(filepath=os.path.abspath("out/body.arc"))
    log("out:", [(f, os.path.getsize(os.path.join("out", f))) for f in os.listdir("out")])


try:
    main()
except Exception:
    traceback.print_exc()
