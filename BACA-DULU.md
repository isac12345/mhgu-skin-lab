# BACA DULU - status proyek skin MHGU

Repo ini publik supaya Claude bisa membacanya tanpa kredensial. Satu perintah:

```sh
git clone --depth 1 https://github.com/isac12345/mhgu-skin-lab.git
```

Lalu baca `HANDOFF.md` (riwayat lengkap) dan folder `diag-latest/` (bukti run
terakhir). Tidak ada token atau kredensial di repo ini.

## Laporan singkat (6 Des 2026)

- Run `47563995770` (diagnostik v1): mesh 1,6335 -> 0,3178 setelah
  `mmd_align_body` (skala 0,1945). Export dan round-trip benar. Slot `0xEFFF`
  benar. Masalahnya hanya skala.
- Run `47597062460` (`skip_align=true`): tinggi mesh tetap 1,6335, tetapi
  `mmd_migrate_bones` berhenti dengan error selisih hip 0,6964. Tidak ada bind,
  tidak ada export. Job tetap hijau karena `blender | tee` memakai exit code
  `tee`.
- Run `47597746016` (v3, align ground tapak kaki): **skala sudah benar**.
  `measured_align_scale_xyz` = 1,0077, mesh after_bind 1,6461 tinggi, rasio
  `b_1` 0,596, `mmd_migrate_bones` lolos, export dan round-trip OK, preview
  Workbench menampilkan Camellya penuh bertekstur.
- Sisa masalah: exporter membatasi vertex ke +-1,0 (int16). Mesh setinggi
  1,6461 terpotong mulai z 1,0. `out/body.arc` bbox z = 0..1,0. Jadi bagian
  atas tubuh hilang di file.
- Langkah berikut (Claude): atasi clamp +-1,0. Pilihan: pecah mesh penuh ke
  slot body/leg/arm/helm/wst seperti karakter resmi, atau perbaiki penanganan
  koordinat exporter. Setelah preview benar, baru `package=true`.
- Bukti: `diag-latest/` (v1), `diag-skip-align/` (v2), `diag-align-ground/`
  (v3).

## Hasil v3 (run 47597746016, sukses) - skala sudah benar

Log kunci:

```text
[LAB] align: ground bawaan 0.0878 -> ground tapak kaki -0.7033 (ankle MT z -0.6947)
[LAB] mmd_migrate_bones ok
[LAB] after_bind mesh bbox min (-0.6557 -0.1934 -0.7033) max (0.6335 0.4253 0.9428)
[LAB] after_bind mesh size (1.2891 0.6186 1.6461)
[LAB] after_bind b_1 z - mesh min z = 0.9803 ; mesh height = 1.6461 ; ratio = 0.596
[LAB] align: skala terukur x/y/z = 1.0077 1.0077 1.0077
[LAB] bound: 椿_mesh parent: MT_Armature vgroups: 285 verts: 58399 dims: 1.289 0.619 1.646
[LAB] ROUNDTRIP out/body.arc meshes: 1 verts: [58402] bones: [254]
```

`soft_after_bind_front.png` di `diag-align-ground/` menunjukkan mesh mengisi
bingkai bone (kepala di atas, kaki di bawah), tidak lagi kecil di tengah.

Perbaikan yang dipakai: selama `mmd_align_body` saja, center offset z diganti
dengan `ankle MT z - 0.0086` (di run ini -0.7033), lalu nilai asli
dikembalikan. Build gagal sekarang membuat job merah (`set -o pipefail` +
`sys.exit(1)`).

## Blocker v3: clamp +-1,0 saat export

```text
  顶点最大绝对值 1.64611 / 上限 1.0  (在 椿_mesh)
  *** 注意: 顶点超出 ±1.0 (最大 1.6461, 在 椿_mesh) —— 超出部分会被 int16
  钳位**压扁/截断**。把模型整体挪进 ±1.0 范围内再导出。
```

`out/body.arc` hasil inspect: `bbox min=(-0.5054 -0.3308 0.0000)
max=(0.7837 0.2878 1.0000) size=(1.2891 0.6186 1.0000)`. Mesh asli 1,6461
tinggi, jadi 0,646 bagian atas terpotong/flatten.

Catatan: template `body.arc` Galbrena hanya 0,8036 tinggi karena itu mesh
sebagian (badan), bukan seluruh tubuh. Rasio `height_vs_template = 2.048`
karena itu menyesatkan; angka yang dipakai rasio `b_1` = 0,596.

Yang belum dicoba: pecah mesh ke beberapa slot (`Mesh_NNN` -> body/leg/arm/
helm/wst), atau skala turun global agar seluruh tubuh masuk +-1,0. Pilihan
kedua akan membuat karakter lebih kecil dari hunter, jadi kemungkinan besar
salah. Karakter resmi memakai beberapa arc per bagian; exporter mendukung
`Mesh_NNN` numbering (lihat log: "名字里没有 Mesh_NNN 序号").

## Status terakhir (run 47563995770, sukses)

- Model Camellya ada, tekstur benar, export benar (round-trip: 1 mesh, 58.402
  vertex, 254 bone).
- Masalahnya skala: `mmd_align_body` mengecilkan mesh dari tinggi 1,6335 ke
  0,3178 (faktor 0,1945). Tinggi skeleton 1,59. Jadi mesh cuma ~20% skeleton.
- Slot sudah benar: `meshtype=0xEFFF`, otomatis di slot 0.
- Render: `diag-latest/preview.png` (mesh terlihat), `soft_after_bind_front.png`
  (mesh kecil di antara garis bone), `soft_template_front.png` (pembanding).

## Angka kunci (dari `diag-latest/scale_report.json`)

- `measured_align_scale_xyz`: 0,1945
- `height_vs_template`: 0,395
- mesh sebelum align: 1,2793 x 0,6139 x 1,6335
- mesh sesudah align/bind: 0,2488 x 0,1194 x 0,3178
- skeleton (bone head z): -0,6108 .. 0,9820

## Hasil tes skip_align (run 47597062460, GAGAL di tengah)

Flag `skip_align=true` sudah dicoba. `mmd_align_body` terlewati dan tinggi mesh
tetap 1,6335, tetapi `mmd_migrate_bones` menolak jalan:

```text
Error: 请重新对齐身体骨骼：MT b_1 (-0.011082, -0.029808, 0.277036)，
MMD 下半身 (0.000000, -0.003704, 0.972871)，误差 0.696413 > 0.0001
```

Blender berhenti sebelum bind. `out/` kosong, artifact `skin-out` tidak ada,
`preview.png` dan render after_bind tidak dibuat. Job tetap hijau karena
`blender ... | tee` memakai exit code `tee`, bukan Blender. Bukti lengkap di
`diag-skip-align/`.

Catatan penting: di `scale_report.json`, `mmd_before_align.b1_head` sama persis
dengan `template.b1_head`. Itu bone MT, bukan bone MMD. Posisi hip MMD yang
sebenarnya ada di pesan error: z = 0,9729. Jarak hip-di-atas-kaki template =
0,2770 - (-0,6947) = 0,9717, hampir sama dengan 0,9729. Artinya model MMD
sebenarnya sudah seukuran skeleton sebelum align; skala 0,1945 dari
`mmd_align_body` yang keliru.

Hipotesis berikutnya: align hanya boleh menggeser/merotasi (turun ~0,696),
tanpa menskalakan; atau skala dikembalikan setelah align.

## Isi repo

- `HANDOFF.md` - catatan lengkap pipeline dan temuan.
- `build_skin.py` - skrip build Blender headless.
- `lab_diag.py` - diagnostik (render, skala, round-trip).
- `tools/inspect_arc.py` - pembaca arc tanpa Blender.
- `.github/workflows/build-skin.yml` - CI (xvfb, artifact `diag` + `skin-out`).
- `test/` - template arc (jangan dihapus).
- `diag-latest/` - bukti run v1 (align salah skala).
- `diag-skip-align/` - bukti run v2 (skip_align gagal di migrate).
- `diag-align-ground/` - bukti run v3 (skala benar, kena clamp +-1,0).
