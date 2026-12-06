"""Tulis ulang bone LUT di arc jadi identitas (byte vertex = nomor tulang).

Exporter menulis nomor tulang asli (0-based) ke byte vertex, tetapi LUT
template masih memetakan indeks itu ke tulang lain. Contoh: byte 10 (b_11,
kepala) dipetakan LUT ke record 12 (lengan kanan). Modul ini menulis
LUT[i] = i supaya byte vertex langsung menunjuk tulang yang benar.
"""
import os
import struct
import sys
import zlib

ARC_HDR = 0x0C
ENTRY = 80
BASE = 0x8000


def _entries(data):
    if data[:4] != b"ARC\x00":
        raise ValueError("bukan ARC: %r" % (data[:4],))
    _ver, count = struct.unpack_from("<HH", data, 4)
    out = []
    off = ARC_HDR
    for _ in range(count):
        name = data[off:off + 64].split(b"\0", 1)[0].decode("utf-8", "replace")
        h, csz, flag, ofs = struct.unpack_from("<4I", data, off + 64)
        raw = data[ofs:ofs + csz]
        try:
            body = zlib.decompress(raw)
        except Exception:
            body = raw
        out.append({"name": name, "hash": h, "flag": flag, "raw": raw, "body": body})
        off += ENTRY
    return data[:ARC_HDR], out


def _lut_off(body):
    if body[:4] != b"MOD\x00":
        return None
    bc = struct.unpack_from("<H", body, 6)[0]
    ptr_bone = struct.unpack_from("<I", body, 36)[0]
    off = ptr_bone + bc * 152
    if off + 256 > len(body):
        raise ValueError("LUT di luar data: off=%d len=%d" % (off, len(body)))
    return bc, off


def _build(header, entries):
    table = bytearray()
    body = bytearray()
    need = ARC_HDR + ENTRY * len(entries)
    base = BASE
    if need > base:
        base = ((need + 0xFFFF) // 0x10000) * 0x10000
    pos = base
    for e in entries:
        nm = e["name"].encode("utf-8")
        table += nm.ljust(64, b"\0")[:64]
        table += struct.pack("<4I", e["hash"], len(e["raw"]), e["flag"], pos)
        body += e["raw"]
        pos += len(e["raw"])
        pad = (-pos) % 8
        if pad:
            body += b"\0" * pad
            pos += pad
    return header + bytes(table) + b"\0" * (base - need) + bytes(body)


def check_arc(path):
    """True kalau semua LUT MOD sudah identitas."""
    with open(path, "rb") as f:
        _header, entries = _entries(f.read())
    seen = 0
    for e in entries:
        got = _lut_off(e["body"])
        if got is None:
            continue
        bc, off = got
        seen += 1
        for i in range(256):
            want = i if i < bc else 0
            if e["body"][off + i] != want:
                return False
    return seen > 0


def fix_arc(path):
    """Tulis LUT identitas ke arc. Return jumlah entri MOD yang diubah."""
    with open(path, "rb") as f:
        header, entries = _entries(f.read())
    changed = 0
    for e in entries:
        got = _lut_off(e["body"])
        if got is None:
            continue
        bc, off = got
        body = bytearray(e["body"])
        for i in range(256):
            body[off + i] = i if i < bc else 0
        e["body"] = bytes(body)
        e["raw"] = zlib.compress(e["body"], 9)
        changed += 1
    if not changed:
        raise ValueError("tidak ada entri MOD di %s" % path)
    tmp = path + ".lut.tmp"
    with open(tmp, "wb") as f:
        f.write(_build(header, entries))
    os.replace(tmp, path)
    if not check_arc(path):
        raise RuntimeError("LUT tidak identitas setelah ditulis: " + path)
    return changed


def main(argv):
    if not argv:
        print("usage: python3 bone_lut.py file.arc [...]")
        return 2
    for p in argv:
        n = fix_arc(p)
        print("%s: %d LUT MOD -> identitas" % (p, n))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
