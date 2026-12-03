# MHGU Skin Lab - catatan

## Pipeline (sudah jalan)
1. GitHub Actions: Blender 3.0.1 + MT_Framework_Tools (branch `clean`) + mmd_tools 2.10.3.
2. Model MMD (PMX) diambil dari archive.org: `kuro-games-mmd-model-archive` (WuWa/PGR),
   `ZZZMMD` (ZZZ). Kualitas komunitas, bukan rip resmi.
3. Urutan skrip `build_skin.py`:
   - `mmd_tools.import_model`
   - `mt_framework.mmd_apply_t_pose`, `mmd_bake_grip`
   - `mt_framework.import_arc` (template body.arc)
   - hapus mesh template, `mmd_align_body`, `mmd_migrate_bones`
   - `mmd_bind_body`
   - `make_atlas` (2048) lalu `export_mod(embed_atlas=True)`
   - part lain: import arc template, hapus semua mesh, export kosong
4. Hasil: body.arc ~2.4 MB, 1 part tulis, 285 vertex group.

## Pelajaran
- `test/body.arc` (Alisa, 62 KB) ternyata bukan template mesh yang benar:
  hasil importnya 0 slot mesh. Pakai `test/body_galbrena.arc` (4 mesh, 254 bone).
- `bpy.ops.wm.read_factory_settings` mematikan addon; harus `addon_utils.enable` lagi.
- Nama mesh harus `Mesh_NNN_...` supaya masuk slot template; kalau tidak, auto-slot.
- Vertex group `Bip001_*` dari PMX tidak ada di skeleton MHGU -> weight-nya dibuang
  saat export (bagian itu bisa kaku/amblas).

## Belum
- Uji in-game.
- Split mesh ke 5 part (sekarang semua ke body.arc, 4 part kosong).
- Rapikan weight `Bip001_*`.
