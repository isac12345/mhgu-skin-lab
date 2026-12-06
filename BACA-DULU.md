# BACA DULU - status proyek skin MHGU

Repo ini publik supaya Claude bisa membacanya tanpa kredensial. Satu perintah:

```sh
git clone --depth 1 https://github.com/isac12345/mhgu-skin-lab.git
```

Lalu baca `HANDOFF.md` (riwayat lengkap) dan folder `diag-latest/` (bukti run
terakhir). Tidak ada token atau kredensial di repo ini.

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
- `diag-latest/` - hasil run terakhir, apa adanya.
