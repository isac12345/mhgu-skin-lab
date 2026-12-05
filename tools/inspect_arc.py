"""Static MHGU ARC/MOD inspector (stdlib only, no Blender).

Usage: python3 tools/inspect_arc.py file.arc [more.arc ...]
Prints per file: bone/mesh counts, per-mesh meshtype/verts/fvf and position
bounds (normalized file units, int16/32767), plus b_1 world position.
Normalized units: 1.0 = full int16 range; bone world_t / dequant = same unit.
"""
import struct
import sys
import zlib


def parse_arc(data):
    assert data[:4] == b"ARC\x00", "bukan ARC"
    _ver, count = struct.unpack_from("<HH", data, 4)
    out = []
    for i in range(count):
        o = 0x0C + 80 * i
        name = data[o:o + 64].split(b"\0", 1)[0].decode("utf-8", "replace")
        _h, csz, flag, ofs = struct.unpack_from("<4I", data, o + 64)
        raw = data[ofs:ofs + csz]
        try:
            body = zlib.decompress(raw)
        except Exception:
            body = raw
        out.append((name, body))
    return out


def inspect_mod(body, label):
    bc, mc, matc = struct.unpack_from("<HHH", body, 6)
    ptr_bone, ptr_mat, ptr_mesh, ptr_vertex = (
        struct.unpack_from("<I", body, o)[0] for o in (36, 44, 48, 52))
    print("  [%s] bones=%d meshes=%d mats=%d" % (label, bc, mc, matc))
    world_off = ptr_bone + bc * 24 + bc * 64
    m = struct.unpack_from("<16f", body, world_off)
    dequant = abs(m[0]) or 1.0
    t = struct.unpack_from("<3f", body, world_off + 48)
    print("    dequant=%.5f  b_1 world_t(file)=(%.4f, %.4f, %.4f)  "
          "/dequant=(%.5f, %.5f, %.5f)" % ((dequant,) + t + tuple(v / dequant for v in t)))
    allmin = [9e9] * 3
    allmax = [-9e9] * 3
    for i in range(mc):
        o = ptr_mesh + 48 * i
        meshtype, vcount = struct.unpack_from("<HH", body, o)
        stride = body[o + 10]
        vstart, vbase, fvf, fstart, fcount, fbase = struct.unpack_from("<6I", body, o + 12)
        lod = body[o + 8]
        info = "    mesh %d: meshtype=0x%04X verts=%d stride=%d fvf=0x%08X faces_idx=%d lod=%d" % (
            i, meshtype, vcount, stride, fvf, fcount, lod)
        if vcount and stride >= 6:
            base = ptr_vertex + vbase + vstart * stride
            mn = [9e9] * 3
            mx = [-9e9] * 3
            for v in range(vcount):
                p = base + v * stride
                if p + 6 > len(body):
                    break
                x, z, y = (s / 32767.0 for s in struct.unpack_from("<3h", body, p))
                y = -y
                for k, val in enumerate((x, y, z)):
                    mn[k] = min(mn[k], val)
                    mx[k] = max(mx[k], val)
            info += "\n        bbox min=(%.4f %.4f %.4f) max=(%.4f %.4f %.4f) size=(%.4f %.4f %.4f)" % (
                tuple(mn) + tuple(mx) + tuple(b - a for a, b in zip(mn, mx)))
            if meshtype == 0xEFFF:
                for k in range(3):
                    allmin[k] = min(allmin[k], mn[k])
                    allmax[k] = max(allmax[k], mx[k])
        print(info)
    if allmax[0] > -9e9:
        sz = [b - a for a, b in zip(allmin, allmax)]
        print("    visible(0xEFFF) bbox size=(%.4f %.4f %.4f)  height_z/dequant-b1_z: see above" % tuple(sz))
    return dequant


def main(paths):
    for p in paths:
        print(p)
        with open(p, "rb") as fh:
            entries = parse_arc(fh.read())
        for name, body in entries:
            if body[:4] == b"MOD\x00":
                inspect_mod(body, name)


if __name__ == "__main__":
    main(sys.argv[1:])
