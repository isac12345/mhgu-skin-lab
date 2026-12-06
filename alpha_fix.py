"""Ganti tekstur '*_BM+A' (peta grayscale 128x128 pada layout UV Galbrena) dengan nilai netral.

Peta itu ikut dipakai shader game. Di UV Camellya (atlas baru) isinya tidak cocok, dan pola
kisi gelapnya muncul sebagai bercak hitam di kulit/stoking. Nilai netral menghilangkan efeknya.
Hanya entri TEX bernama '*_BM+A' yang diubah; entri lain tetap byte-identik.
"""
import importlib
import importlib.util
import os
import zlib

import numpy as np

ADDON = "MT_Framework_Tools"


def _load(modname):
    try:
        return importlib.import_module("%s.%s" % (ADDON, modname))
    except Exception:
        base = os.environ.get("MT_ADDON_DIR", "")
        spec = importlib.util.spec_from_file_location(modname, os.path.join(base, modname + ".py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod


def patch_arc(path, value=255, tex=None, phys=None, out_path=None, log=print):
    tex = tex or _load("MTframework_MHGU_tex")
    phys = phys or _load("MTframework_MHGU_phys")
    with open(path, "rb") as fh:
        entries = phys.arc_entries(fh.read())
    n = 0
    for e in entries:
        if e["body"][:4] != b"TEX\x00" or not e["name"].endswith("_BM+A"):
            continue
        info = tex.parse_tex(e["body"])
        rgba = np.full((info.height, info.width, 4), int(value), dtype=np.uint8)
        rgba[..., 3] = 255
        new = tex.encode_like(e["body"], rgba)
        e["body"] = new
        e["raw"] = zlib.compress(new, 9)
        e["flag"] = (e["flag"] & 0xFF000000) | (len(new) & 0xFFFFFF)
        n += 1
        log("alpha_fix: %s %dx%d -> nilai tetap %d" % (e["name"].split("\\")[-1], info.width, info.height, value))
    if n:
        with open(out_path or path, "wb") as fh:
            fh.write(phys.arc_build(entries))
    return n
