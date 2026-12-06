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

## Yang belum dijalankan

Tes `skip_align=true` (patch v2 dari Claude) belum bisa dijalankan karena file
`mhgu-skin-lab-diag-patch-v2.zip` belum ada di HP. Setelah ada:

```sh
gh workflow run build-skin.yml -R isac12345/mhgu-skin-lab -f skip_align=true
```

Harapan: tinggi mesh sesudah bind 1,5-1,7 dan rasio b_1/tinggi mesh 0,5-0,6.
Kalau tidak, periksa hipotesis berikutnya.

## Isi repo

- `HANDOFF.md` - catatan lengkap pipeline dan temuan.
- `build_skin.py` - skrip build Blender headless.
- `lab_diag.py` - diagnostik (render, skala, round-trip).
- `tools/inspect_arc.py` - pembaca arc tanpa Blender.
- `.github/workflows/build-skin.yml` - CI (xvfb, artifact `diag` + `skin-out`).
- `test/` - template arc (jangan dihapus).
- `diag-latest/` - hasil run terakhir, apa adanya.
