"""Tulis ulang posisi skeleton Camellya ke file (varian WRITEBACK=1).

Exporter hanya menulis ulang posisi tulang jika armature punya tepat 254 tulang. Alur lama punya 520
(266 tulang migrasi) sehingga bagian tulang di file tetap milik Galbrena dan sendi (pergelangan,
pergelangan kaki) berputar di titik yang salah. Di sini:
  1. tulang migrasi dihapus (bobotnya sudah dilipat ke tulang asli oleh weight_fold),
  2. keturunan 19 tulang badan ikut bergeser sebesar geseran leluhur badannya (jari, rantai fisika,
     titik pegangan senjata tetap pada offset lokal semula),
  3. bagian tulang yang ditulis exporter disalin ke keempat arc lain (identik pada template).
Hanya translasi yang ditulis; rotasi tidak berubah sehingga animasi tetap cocok.
"""
import os
import struct
import zlib


def plan_shifts(parent_of, body_names, delta, orig_names):
    """{tulang non-badan: delta leluhur badan terdekat}. Murni, tanpa Blender."""
    shifts = {}
    for name in orig_names:
        if name in body_names:
            continue
        a = parent_of.get(name)
        hops = 0
        while a is not None and a not in body_names and hops < 1024:
            a = parent_of.get(a)
            hops += 1
        if a is not None and a in body_names:
            shifts[name] = delta[a]
    return shifts


def fit_skeleton(mt, orig_names, old_heads, log=print, report=None):
    import bpy
    from mathutils import Vector
    from MT_Framework_Tools.MTframework_MMD_body import mt_body_bones

    body = {b.name: b for b in mt_body_bones(mt).values()}
    delta = {n: Vector(b.head_local) - Vector(old_heads[n]) for n, b in body.items() if n in old_heads}
    moved = {n: d for n, d in delta.items() if d.length > 1e-6}
    parent_of = {b.name: (b.parent.name if b.parent else None) for b in mt.data.bones}
    shifts = plan_shifts(parent_of, set(body), delta, orig_names)
    log("fit: tulang badan %d, bergeser %d (maks %.4f); keturunan ikut bergeser: %d"
        % (len(body), len(moved), max([d.length for d in moved.values()] or [0.0]), len(shifts)))

    prev = bpy.context.view_layer.objects.active
    bpy.context.view_layer.objects.active = mt
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        eb = mt.data.edit_bones
        for b in eb:
            b.use_connect = False
        extra = [b.name for b in eb if b.name not in orig_names]
        for n in extra:
            eb.remove(eb[n])
        for n, d in shifts.items():
            b = eb.get(n)
            if b is not None and d.length > 1e-9:
                b.head = b.head + d
                b.tail = b.tail + d
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")
    if prev is not None:
        bpy.context.view_layer.objects.active = prev
    n_now = len(mt.data.bones)
    log("fit: tulang migrasi dihapus %d ; sisa tulang %d (harus %d)" % (len(extra), n_now, len(orig_names)))
    if report is not None:
        report["skeleton_fit"] = {"removed": len(extra), "remaining": n_now, "body_moved": len(moved),
                                  "descendants_shifted": len(shifts),
                                  "max_body_shift": max([d.length for d in moved.values()] or [0.0])}
    if n_now != len(orig_names):
        raise RuntimeError("jumlah tulang %d != %d, write-back tidak akan jalan" % (n_now, len(orig_names)))


def _mods_of(entries):
    return [e for e in entries if e["body"][:4] == b"MOD\x00"]


def copy_bone_section(src_arc, dst_arcs, tex=None, phys=None, log=print, report=None):
    """Salin bagian tulang (info+matriks+LUT) dari MOD di src_arc ke MOD di setiap dst_arc."""
    if phys is None:
        from MT_Framework_Tools import MTframework_MHGU_phys as phys
    with open(src_arc, "rb") as fh:
        src_entries = phys.arc_entries(fh.read())
    sm = _mods_of(src_entries)[0]["body"]
    bc = struct.unpack_from("<H", sm, 6)[0]
    pb = struct.unpack_from("<I", sm, 36)[0]
    size = bc * 152 + 256
    sec = sm[pb:pb + size]
    done = 0
    for dst in dst_arcs:
        if not os.path.exists(dst):
            continue
        with open(dst, "rb") as fh:
            entries = phys.arc_entries(fh.read())
        mods = _mods_of(entries)
        if not mods:
            continue
        e = mods[0]
        b = e["body"]
        if struct.unpack_from("<H", b, 6)[0] != bc or struct.unpack_from("<I", b, 36)[0] != pb:
            log("copy_bone_section: tata letak beda, lewati", dst)
            continue
        nb = b[:pb] + sec + b[pb + size:]
        e["body"] = nb
        e["raw"] = zlib.compress(nb, 9)
        e["flag"] = (e["flag"] & 0xFF000000) | (len(nb) & 0xFFFFFF)
        with open(dst, "wb") as fh:
            fh.write(phys.arc_build(entries))
        done += 1
        log("copy_bone_section:", os.path.basename(src_arc), "->", os.path.basename(dst))
    if report is not None:
        report["bone_section_copied_to"] = done
    return done
