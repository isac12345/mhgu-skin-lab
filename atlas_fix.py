"""Perbaiki atlas '*_BM' di arc: isi warna texel transparan dengan warna tetangga opaque (dilation).

Texel transparan di atlas ber-RGB hitam. Saat mip diperkecil, garis tipis (renda) bercampur dengan
hitam itu dan tampil gelap/buram di game. Mengisi RGB texel transparan dengan warna terdekat
mencegahnya. Alpha tidak diubah. Entri lain tetap byte-identik.
"""
import importlib
import importlib.util
import os
import struct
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


def dilate_rgb(rgba, alpha_min=128, iters=24):
    """Salinan rgba dengan RGB texel (alpha < alpha_min) diisi dari tetangga valid terdekat."""
    h, w = rgba.shape[:2]
    rgb = rgba[..., :3].astype(np.float32)
    valid = rgba[..., 3] >= alpha_min
    if valid.all() or not valid.any():
        return rgba.copy(), 0
    filled_total = 0
    for _ in range(iters):
        wt = valid.astype(np.float32)
        wr = rgb * wt[..., None]
        p_wt = np.pad(wt, 1)
        p_wr = np.pad(wr, ((1, 1), (1, 1), (0, 0)))
        acc = np.zeros_like(rgb)
        cnt = np.zeros((h, w), np.float32)
        for dy in (0, 1, 2):
            for dx in (0, 1, 2):
                if dy == 1 and dx == 1:
                    continue
                acc += p_wr[dy:dy + h, dx:dx + w]
                cnt += p_wt[dy:dy + h, dx:dx + w]
        fill = (~valid) & (cnt > 0)
        if not fill.any():
            break
        rgb[fill] = acc[fill] / cnt[fill][:, None]
        valid = valid | fill
        filled_total += int(fill.sum())
    out = rgba.copy()
    out[..., :3] = np.clip(rgb + 0.5, 0, 255).astype(np.uint8)
    # texel opaque asli tidak boleh berubah
    keep = rgba[..., 3] >= alpha_min
    out[keep] = rgba[keep]
    return out, filled_total


def png_bytes(arr):
    """PNG sederhana (uint8, HxW atau HxWx3/4) tanpa dependensi."""
    a = np.ascontiguousarray(arr, dtype=np.uint8)
    if a.ndim == 2:
        ct, ch = 0, 1
    else:
        ct, ch = {3: (2, 3), 4: (6, 4)}[a.shape[2]], a.shape[2]
        ct = ct[0] if isinstance(ct, tuple) else ct
    h, w = a.shape[:2]
    raw = b"".join(b"\x00" + a[y].tobytes() for y in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, ct, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def _shrink(rgba, f):
    h, w = rgba.shape[:2]
    return rgba[:h // f * f, :w // f * f].reshape(h // f, f, w // f, f, -1).mean(axis=(1, 3)).astype(np.uint8)


def patch_arc(path, tex=None, phys=None, diag_dir=None, log=print):
    tex = tex or _load("MTframework_MHGU_tex")
    phys = phys or _load("MTframework_MHGU_phys")
    with open(path, "rb") as fh:
        entries = phys.arc_entries(fh.read())
    cands = [e for e in entries if e["body"][:4] == b"TEX\x00" and e["name"].endswith("_BM")]
    if not cands:
        log("atlas_fix: tidak ada tekstur *_BM")
        return 0
    e = max(cands, key=lambda x: len(x["body"]))
    info = tex.parse_tex(e["body"])
    before = tex.decode_mip(info, 0)
    after, filled = dilate_rgb(before)
    log("atlas_fix: %s %dx%d, texel transparan diisi warna tetangga: %d (%.1f%%)"
        % (e["name"].split("\\")[-1], info.width, info.height, filled,
           100.0 * filled / (info.width * info.height)))
    new = tex.encode_like(e["body"], after)
    e["body"] = new
    e["raw"] = zlib.compress(new, 9)
    e["flag"] = (e["flag"] & 0xFF000000) | (len(new) & 0xFFFFFF)
    with open(path, "wb") as fh:
        fh.write(phys.arc_build(entries))
    if diag_dir:
        os.makedirs(diag_dir, exist_ok=True)
        f = max(1, info.width // 1024)
        for tag, arr in (("sebelum", before), ("sesudah", after)):
            with open(os.path.join(diag_dir, "atlas_%s_rgb.png" % tag), "wb") as fh:
                fh.write(png_bytes(_shrink(arr, f)[..., :3]))
        with open(os.path.join(diag_dir, "atlas_alpha.png"), "wb") as fh:
            fh.write(png_bytes(_shrink(before, f)[..., 3]))
    return 1
