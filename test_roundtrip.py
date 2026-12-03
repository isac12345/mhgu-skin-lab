import os
import traceback

import addon_utils
import bpy

addon_utils.enable("MT_Framework_Tools", default_set=True)
print("addon enabled:", hasattr(bpy.ops, "mt_framework"))

src = os.path.abspath("test/body.arc")
print("src:", src, "exists:", os.path.exists(src))

try:
    bpy.ops.mt_framework.import_arc(filepath=src)
except Exception:
    traceback.print_exc()

print("objects:")
for obj in bpy.data.objects:
    print(" -", obj.name, obj.type)
    obj.select_set(True)
if bpy.data.objects:
    bpy.context.view_layer.objects.active = bpy.data.objects[0]

os.makedirs("out", exist_ok=True)
try:
    bpy.ops.mt_framework.export_mod(filepath=os.path.abspath("out/body.arc"))
except Exception:
    traceback.print_exc()

print("out:", os.listdir("out"))
