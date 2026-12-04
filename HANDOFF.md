# HANDOFF: MHGU skin mod dari model MMD (Camellya WuWa)

Dokumen ini untuk Claude yang melanjutkan pekerjaan. Semua akses ada di GitHub,
tidak ada Blender di HP. Baca sampai habis sebelum mengubah apa pun.

## 1. Tujuan
Membuat skin karakter baru untuk MHGU Recomp (Android) dari model MMD, lalu
memasangnya lewat mod Skin Loader. Contoh yang sedang dikerjakan: Camellya
(Wuthering Waves). Karakter Hsin belum ada modelnya di sumber publik mana pun.

## 2. Repo dan CI
- Repo privat: https://github.com/isac12345/mhgu-skin-lab (branch `main`)
- Workflow: `.github/workflows/build-skin.yml` (workflow_dispatch)
- Skrip build: `build_skin.py`
- Runner: `ubuntu-22.04`, Blender 3.0.1 (tarball resmi), addon
  `Daozaa/MT_Framework_Tools` branch `clean`, `mmd_tools` 2.10.3.
- Model diunduh di CI dari archive.org (tidak disimpan di repo):
  `https://archive.org/download/kuro-games-mmd-model-archive/Wuthering%20Waves/Camellya/Camellya.zip`
  isi PMX: `椿_更新/椿.pmx` (Camellya = 椿).
- Jalankan: `gh workflow run build-skin.yml -R isac12345/mhgu-skin-lab`
- Ambil hasil: `gh run download <run-id> -R isac12345/mhgu-skin-lab -n skin-out`
- Repo berisi template arc untuk build: `test/body_galbrena.arc`,
  `test/parts/{arm,helm,leg,wst}.arc` (diambil dari skin Galbrena yang sudah ada).

## 3. Alur skrip yang sudah jalan
Urutan di `build_skin.py` (semua headless, tanpa GUI):
1. `addon_utils.enable("MT_Framework_Tools")`, `enable("mmd_tools")`.
2. `bpy.ops.mmd_tools.import_model(filepath=pmx, scale=0.08,
   types={MESH,ARMATURE,PHYSICS,DISPLAY,MORPHS}, clean_model=True, rename_bones=False)`.
3. Pilih armature MMD, `mt_framework.mmd_apply_t_pose`, lalu `mmd_bake_grip`.
4. `mt_framework.import_arc(filepath="test/body_galbrena.arc")` -> objek `MT_Armature`.
5. Hapus semua mesh milik `MT_Armature` (template) supaya slot kosong.
6. `mt_framework.mmd_align_body`, lalu `mt_framework.mmd_migrate_bones`.
7. Pilih mesh MMD, `mt_framework.mmd_bind_body` (weight dipindah ke nama bone MHGU).
8. `mt_framework.make_atlas(size="2048")` lalu
   `mt_framework.export_mod(filepath="out/body.arc", embed_atlas=True)`.
9. Untuk `arm/helm/leg/wst`: `wm.read_factory_settings(use_empty=True)` lalu
   enable addon lagi (WAJIB, reset mematikan addon), `import_arc(template part)`,
   hapus semua mesh, `export_mod` tanpa seleksi -> arc kosong (0 part, ~1.1 MB).

## 4. Status terakhir
- Build sukses, `out/body.arc` ~2.16 MB, atlas 2048 (15 tekstur, sumber turun ke 23%).
- Sudah dipasang ke HP: skin `Camellya (WuWa)` di
  `/sdcard/MHGU/mods/skin-loader-skins/romfs/nativeNX/arc/player/com/f/002/`
  (5 arc: body, arm, helm, leg, wst).
- Uji in-game pertama: karakter TIDAK terlihat sama sekali. Screenshot user:
  hanya senjata yang tampil, hunter hilang total (berarti arc kosong untuk
  4 part bekerja: armor vanilla tidak muncul, tapi body kita juga tidak render).
- Build terakhir (run `47108501985`) belum diuji user: mesh sekarang otomatis
  masuk slot 0 dengan `meshtype=0xEFFF` (slot yang dirender), file sudah
  dipasang ulang ke folder skin yang sama.

## 5. Temuan teknis penting (jangan diulang salahnya)
- Template `test/body.arc` (Alisa, 62 KB) TIDAK bisa dipakai: hasil import
  0 slot mesh, 19 bone. Pakai `test/body_galbrena.arc`: 4 mesh, 254 bone,
  133.956 vert.
- Nama objek template: `Mesh_001_0x14d40022_LODx255_MatID:16_Group:0_DisplayMode:4_Type`.
  Exporter membaca awalan NNN sebagai indeks slot. Di build pertama mesh diberi
  nama `Mesh_001_...` sehingga masuk slot 1 (kemungkinan shadow) -> tidak dirender.
  Build terakhir membiarkan nama `椿_mesh` -> auto-slot 0 `0xEFFF` (visible).
  Log exporter: "自动放进分件 0（第 1 槽，meshtype=0xEFFF）".
- `meshtype != 0xEFFF` = shadow/low, tidak tampil. Cek selalu log ini.
- Dimensi mesh setelah bind: `0.249 x 0.119 x 0.318`. Ini KECIL. Belum
  diverifikasi apakah tinggi mesh sudah sama dengan skeleton MHGU. Curiga
  `mmd_align_body` tidak menskalakan mesh (operator mengembalikan `scale`,
  skrip tidak mencatatnya). Perlu diukur: posisi `b_1` di `MT_Armature`.
- `mmd_bind_body` mengganti vertex group ke nama bone MHGU. Group MMD yang tidak
  punya padanan (`Bip001_*`, aksesori) dibuang saat export -> vertex itu tanpa
  weight (bisa kaku/amblas). Perlu mapping ke bone terdekat.
- Material: satu slot arc hanya membawa satu MatId (warisan template). Karena
  itu atlas dipakai supaya seluruh karakter cukup satu material/tekstur.
  Kalau atlas gagal, export jalan tanpa tekstur (parameter `embed_atlas=False`).
- `bpy.ops.wm.read_factory_settings(use_empty=True)` mematikan addon. Setelah
  reset, panggil `addon_utils.enable("MT_Framework_Tools", default_set=True)`.
- Exporter menulis ke path yang diberikan (tidak memakai suffix `.new` di
  pemakaian kita), dan butuh template dari `MT_LastImportPath` (hasil import_arc).

## 6. Cara pasang dan tes di HP
- Folder skin: `/sdcard/MHGU/mods/skin-loader-skins/romfs/nativeNX/arc/skins/<Nama>/romfs/nativeNX/arc/player/com/f/002/{body,arm,helm,leg,wst}.arc`
- Restart game, lalu `Options > Mod Options > Skin Loader > Hunters`, pilih skin.
- Armor female apa saja. Jangan taruh dua set armor dalam satu folder (di-skip).
- Hapus skin: hapus foldernya di `skins/`.
- Kalau hasil aneh, user bisa ganti skin lain lewat menu yang sama.

## 7. Langkah berikutnya (urut dari paling murah)
1. Minta user tes build terakhir (slot 0 `0xEFFF`). Kalau muncul tapi kecil,
   lanjut nomor 2. Kalau masih hilang, lanjut nomor 3.
2. Ukur skala: setelah `import_arc`, log head/tail bone `b_1` di `MT_Armature`
   dan tinggi mesh MMD. Bandingkan. Bila beda, set scale manual sebelum bind
   atau set `scene.MT_Framework_MMD_Props.mhgu_armature/mmd_armature` eksplisit.
   Catat nilai `scale` yang dikembalikan `align_body`.
3. Render bukti di CI (tanpa game): setelah bind, tambah kamera + light,
   `bpy.ops.render.render(write_still=True)` dengan Workbench/EEVEE ke
   `out/preview.png`, upload sebagai artifact. Ini cara tercepat melihat apakah
   mesh benar-benar ada, skalanya, dan warnanya.
4. Verifikasi round-trip: import `out/body.arc` di scene baru, hitung jumlah mesh
   dan vertex. Kalau 0, exporter tidak menulis mesh (bukan masalah game).
5. Kalau geometri sudah benar tapi tekstur salah: cek atlas (`make_atlas`
   size 4096 untuk kualitas), dan cek alpha material.
6. Kalau sudah tampil: pertimbangkan split mesh ke 5 part (sekarang seluruh
   karakter di body.arc, 4 part kosong). Split per region/material lebih rapi
   untuk physics dan LOD.
7. Rapikan weight `Bip001_*` dengan assign ke bone MHGU terdekat.

## 8. Batasan dan aturan
- JANGAN build di HP. Semua lewat GitHub Actions.
- JANGAN minta atau pakai kredensial Facebook user. Hanya file/link.
- Model MMD dari archive.org adalah rip komunitas; repo privat, pemakaian pribadi.
- Jangan commit file model besar ke repo; ambil di CI.
- gh CLI di HP sudah login sebagai `isac12345`; repo privat.

## 9. Sumber model lain (kalau mau ganti karakter)
- WuWa/PGR: `kuro-games-mmd-model-archive` (archive.org), berisi Aalto, Camellya,
  Changli, Jinhsi, Shorekeeper, Yinlin, Lucia, Luna, dll.
- ZZZ: item `ZZZMMD` (archive.org).
- Ganti URL zip dan glob PMX di `build_skin.py` (saat ini otomatis ambil `*.pmx`).
