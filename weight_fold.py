"""Lipat bobot vertex group tulang hasil migrasi ke tulang asli (254) terdekat.

Latar belakang: mmd_bind_body memindahkan bobot ke tulang migrasi (Bow_*, Bip001_*, ...).
Exporter hanya menulis tulang asli, jadi bobot tulang migrasi dibuang dan vertex-nya
jatuh ke b_1 (pinggul) atau ke indeks tulang >= 254 (tidak valid di game).
Bagian murni (resolve_targets, fold_vertex) tidak butuh Blender dan bisa diuji sendiri.
"""


def resolve_targets(group_names, parent_of, orig, fallback):
    """nama grup -> (tujuan, daftar_tak_terselesaikan).

    Tujuan = nama tulang asli terdekat di rantai induk (atau fallback jika tidak ada).
    """
    out = {}
    unresolved = []
    for name in group_names:
        if name in orig:
            out[name] = name
            continue
        cur = parent_of.get(name)
        hops = 0
        while cur is not None and cur not in orig and hops < 1024:
            cur = parent_of.get(cur)
            hops += 1
        if cur is not None and cur in orig:
            out[name] = cur
        else:
            out[name] = fallback
            unresolved.append(name)
    return out, sorted(unresolved)


def fold_vertex(influences, targets, max_inf=4):
    """[(grup, bobot)] -> [(tulang asli, bobot ternormalisasi)], maksimal max_inf."""
    sums = {}
    for g, w in influences:
        if w > 0:
            t = targets[g]
            sums[t] = sums.get(t, 0.0) + w
    items = sorted(sums.items(), key=lambda kv: (-kv[1], kv[0]))[:max_inf]
    total = sum(w for _, w in items)
    return [(n, w / total) for n, w in items] if total > 0 else []


def fold_mesh(obj, mt, orig, fallback, log=print, report=None):
    """Terapkan ke mesh Blender: ganti semua vertex group dengan grup tulang asli saja."""
    parent_of = {b.name: (b.parent.name if b.parent else None) for b in mt.data.bones}
    names = {g.index: g.name for g in obj.vertex_groups}
    targets, unresolved = resolve_targets(names.values(), parent_of, orig, fallback)
    moved = {n: t for n, t in targets.items() if n != t}
    log("fold: %d grup, %d dilipat ke tulang asli, %d jatuh ke fallback %s"
        % (len(names), len(moved), len(unresolved), fallback))
    new = []
    empty = 0
    counts = {}
    for v in obj.data.vertices:
        for g in v.groups:
            if g.weight > 0:
                counts[names[g.group]] = counts.get(names[g.group], 0) + 1
        res = fold_vertex([(names[g.group], g.weight) for g in v.groups], targets)
        if not res:
            empty += 1
            res = [(fallback, 1.0)]
        new.append(res)
    obj.vertex_groups.clear()
    groups = {n: obj.vertex_groups.new(name=n) for n in sorted({n for r in new for n, _ in r})}
    for i, res in enumerate(new):
        for n, w in res:
            groups[n].add([i], w, 'REPLACE')
    dominant = {}
    for res in new:
        top = res[0][0]
        dominant[top] = dominant.get(top, 0) + 1
    top10 = sorted(dominant.items(), key=lambda kv: -kv[1])[:10]
    log("fold: tulang dipakai setelah lipat = %d ; vertex tanpa bobot (-> fallback) = %d"
        % (len(groups), empty))
    log("fold: 10 tulang dominan:", top10)
    if report is not None:
        report["weight_fold"] = {"groups_before": len(names), "groups_after": len(groups),
                                 "folded": len(moved), "unresolved": unresolved[:30],
                                 "empty_vertices": empty, "top10_dominant": top10,
                                 "groups": sorted(([n, targets[n], counts.get(n, 0)] for n in targets),
                                                  key=lambda x: -x[2])}
    return len(groups)
