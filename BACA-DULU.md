# BACA DULU - status proyek skin MHGU

Repo ini publik supaya Claude bisa membacanya tanpa kredensial. Satu perintah:

```sh
git clone --depth 1 https://github.com/isac12345/mhgu-skin-lab.git
```

Lalu baca `HANDOFF.md` (riwayat lengkap) dan folder `diag-lut-fix/` (bukti run
terakhir). Tidak ada token atau kredensial di repo ini.

## Laporan singkat (6 Des 2026)

- Run `47563995770` (diagnostik v1): mesh 1,6335 -> 0,3178 setelah
  `mmd_align_body` (skala 0,1945). Export dan round-trip benar. Slot `0xEFFF`
  benar. Masalahnya hanya skala.
- Run `47597062460` (`skip_align=true`): tinggi mesh tetap 1,6335, tetapi
  `mmd_migrate_bones` berhenti dengan error selisih hip 0,6964. Tidak ada bind,
  tidak ada export.
- Run `47597746016` (v3, align ground tapak kaki): skala benar (1,0077), tetapi
  offset sementara bocor ke export sehingga vertex ter-clamp di +-1,0.
- Run `47598348233` (v4, offset disalin sebelum ditimpa): **semua benar**.
  Offset kembali 0,0878, `顶点最大绝对值` 0,85502 (tanpa peringatan clamp),
  bbox `out/body.arc` z = -0,7911 .. 0,8550 (tinggi 1,6461, utuh), preview
  Camellya penuh.
- Bukti: `diag-latest/` (v1), `diag-skip-align/` (v2), `diag-align-ground/`
  (v3), `diag-offset-fix/` (v4).
- Tes di game (6 Des 2026): skin **tampil**, tetapi ada bug bobot tulang.
  Mata tampak tertutup, ada bar aneh di mulut, satu untaian rambut mengambang
  di dekat pinggul, kaki jinjit. Detail + screenshot di `diag-ingame/`.
- Run `47599934149` (v5, lipat bobot): 285 grup, 266 dilipat ke tulang asli,
  0 jatuh ke fallback. Hanya 19 tulang dipakai; grup kepala/rambut `b_11`
  memegang 26.244 vertex (sebelumnya tulang 0/pinggul 25.580). Sisa masalah:
  LUT template masih memetakan byte 10 (kepala) ke record 12 (lengan kanan)
  dan byte 13 ke record 255. Perbaikan LUT ada di v6 (`bone_lut.py`).
- Run `47600785098` (v6, LUT identitas + paket): sukses 2m12s. LUT 0..18
  identitas; byte 10 -> record 10 (head), byte 13 -> record 13 (siku kanan),
  byte 18 -> record 18 (pergelangan kiri), tidak ada 255. Paket 5 arc sudah
  terpasang, hash sama dengan artifact. **Tes game 6 Des 2026: karakter
  hilang sama sekali; v6 gagal.** Isolasi LUT vs rebuild ARC ada di bawah.

## Hasil tes di game (6 Des 2026)

Karakter sekarang terlihat di game: layar pilih karakter, menu item box, dan
desa. Bukti: `diag-ingame/` (3 screenshot + 3 crop detail).

Bug yang terlihat:

1. Mata tampak tertutup di game, padahal di render CI (`preview.png`) terbuka.
2. Ada bar coklat muda menonjol dari mulut ke dagu
   (`detail-face-charselect.png`, `detail-face-itembox.png`).
3. Satu untaian rambut merah panjang terlepas dari kepala dan mengambang di
   dekat pinggul (`detail-face-itembox.png`, sisi kanan).
4. Kaki jinjit: ujung kaki menyentuh tanah, tumit terangkat
   (`detail-feet-charselect.png`).
5. Pose kaku; rata-rata hanya 1,15 tulang memengaruhi tiap vertex.

Analisa statis `body.arc` yang terpasang (`diag-ingame/bone-weights.txt`):

- 58.402 vertex hanya memakai **19 tulang** dari 254.
- 25.580 vertex (44%) memakai tulang 0 (b_1/pinggul), rentang z -0.107..+0.855
  (dari pinggul sampai atas kepala). Jadi rambut/bagian kepala ikut pinggul.
- 1.924 vertex memakai LUT 13 yang memetakan ke **tulang 255**, padahal arc
  hanya punya tulang 0..253. Indeks tidak valid.
- Vertex kepala (z 0.62..0.86) terbagi: 11.626 ke tulang 0 (pinggul) dan 10.088
  ke tulang 12 (lengan kanan).

Dugaan (belum dibuktikan): binder membuang bobot MMD yang tidak punya pasangan
nama, lalu menaruh vertex itu ke b_1 (pinggul). Itu menjelaskan rambut
mengambang, mata/mulut aneh, dan kaki jinjit. Indeks 255 adalah bug terpisah.

Belum dicek: apakah karakter bergerak normal saat jalan/attack. Screenshot
statis tidak bisa menunjukkan itu; user perlu tes gerak.

Arah perbaikan untuk Claude: perbaiki pemetaan bobot (jangan dump ke b_1;
petakan rambut/kepala/kaki ke tulang yang benar, atau transfer bobot dari mesh
template), perbaiki LUT 13, tambah blending. Skala dan offset v4 sudah benar,
jangan diubah.

## Hasil v5 (run 47599934149, sukses) - bobot dilipat ke tulang asli

Perbaikan Claude: `weight_fold.py` melipat 266 vertex group tulang migrasi ke
tulang asli terdekat di rantai induk, lalu normalisasi maksimal 4 pengaruh.

```text
[LAB] fold: 285 grup, 266 dilipat ke tulang asli, 0 jatuh ke fallback b_1
[LAB] fold: tulang dipakai setelah lipat = 19 ; vertex tanpa bobot (-> fallback) = 0
[LAB] fold: 10 tulang dominan: [('b_11', 26244), ('b_8', 10537), ('b_9', 5208),
  ('b_15', 2740), ('b_19', 2739), ('b_14', 1488), ('b_4', 1479), ('b_7', 1472),
  ('b_17', 1206), ('b_13', 889)]
```

`scale_report.json`: `weight_fold.unresolved = []`, `empty_vertices = 0`.
Skala dan offset v4 tidak berubah (`center offset dipulihkan z=0.0878`,
bbox `out/body.arc` tetap z -0,7911 .. 0,8550).

Analisa statis `skin-out/body.arc` v5:

- Tulang 0 (pelvis) turun dari 25.580 vertex menjadi **641** vertex (z 0,008 ..
  0,261). Tidak ada lagi kepala/rambut di pinggul.
- Grup terbesar sekarang LUT 10 (byte 10, `b_11`) dengan 26.280 vertex,
  z -0,107 .. 0,855 (pinggul sampai atas kepala). Ini grup kepala + rambut
  panjang Camellya.
- LUT 13 -> record 255 masih ada (1.924 vertex, z 0,505 .. 0,576). Ini bukan
  dari fold; LUT template yang tidak pernah ditulis ulang exporter.
- Pengaruh per vertex: 1 tulang 50.263, 2 tulang 7.465, 3 tulang 674.

Bukti: `diag-weight-fold/` (log, preview, scale report).

## LUT tulang (ditemukan di v5, diperbaiki di v6)

Exporter menulis nomor record tulang (0-based) ke byte vertex. LUT template
Galbrena memetakan byte itu ke record lain:

```text
byte 10 (b_11, head)   -> LUT 10 -> record 12 (lengan kanan)
byte 13 (b_14, siku)   -> LUT 13 -> record 255 (invalid)
byte 18 (b_19, tangan) -> LUT 18 -> record 2 (lutut kanan)
```

Jadi v5 sudah benar melipat bobot ke `b_11` (head), tetapi LUT masih
mengarahkannya ke lengan kanan. Tanpa perbaikan LUT, tes game v5 tidak akan
menunjukkan hasil fold yang sebenarnya.

v6 menambahkan `bone_lut.py`: setelah export, LUT di `out/*.arc` ditulis
identitas (`LUT[i] = i`, 0 untuk i >= jumlah tulang). Dengan begitu byte 10 ->
record 10 (head), byte 13 -> record 13 (siku kanan), byte 18 -> record 18
(tangan kiri). `build_skin.py` memanggil `bone_lut.fix_arc` untuk body dan
keempat arc kosong, dan build gagal kalau LUT tidak identitas.

Bukti analisa: `diag-weight-fold/bone-lut.txt`.

## Hasil v6 (run 47600785098, sukses) - LUT identitas + paket

`bone_lut.py` menulis LUT identitas setelah export. Log kunci:

```text
[LAB] lut: body.arc 1 MOD -> identitas
[LAB] ROUNDTRIP out/body.arc meshes: 1 verts: [58402] bones: [254]
```

Paket `skin-package` (5 arc) sudah diunduh dan diperiksa:

```text
body.arc sha256 f35a7263686090c578e6b877c7f2c2b718e81da042fd6f8bda64bd5d49989e84
hash skin-out == skin-package
check_arc: True
LUT[0:20] = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19]
byte 10 -> record 10 (head): 26.280 vertex, z -0,107 .. +0,855
byte 13 -> record 13 (siku kanan): 1.924 vertex
byte 18 -> record 18 (pergelangan kiri): 2.962 vertex
tidak ada record 255
```

Sudah dipasang ke
`/sdcard/MHGU/mods/skin-loader-skins/.../skins/Camellya (WuWa)/`; hash kelima
arc sama dengan paket.

**Hasil tes game 6 Des 2026: GAGAL. Karakter tidak terlihat sama sekali**
(bukan cuma cacat mata/rambut). v6 belum diterima.

Catatan penting: template memakai **255** sebagai penanda "tidak ada tulang"
(`LUT[13] = 255`, `LUT[255] = 255`). `bone_lut.fix_arc` v6 menulis **0** untuk
i >= jumlah tulang, jadi `LUT[254] = LUT[255] = 0`. Ini bisa jadi penyebab v6
gagal, di samping rebuild container. Tes isolasi di bawah memakai tail 255.

## Isolasi v6 (6 Des 2026) - LUT identitas tanpa rebuild ARC

v5 dan v6 beda hanya di 256 byte LUT, tetapi v6 juga menulis ulang container
ARC (offset bergeser 64 byte, MOD dikompres ulang). Dua kemungkinan:

1. LUT identitas salah untuk game.
2. Container ARC hasil `bone_lut.fix_arc` ditolak game.

Tes berikut memisahkan keduanya. `body.arc` v4 (bobot asli, container asli)
hanya LUT-nya diganti: `LUT[i] = i` untuk i 0..253, `LUT[254] = 255`,
`LUT[255] = 255`. Tail 255 ini mengikuti template (template memakai 255
sebagai penanda "tidak ada tulang", bukan 0). MOD dikompres ulang level 9 dan
kebetulan panjangnya **persis sama** dengan csz asli (1.338.410 byte), jadi
tidak perlu padding dan offset entry lain tidak berubah. File tetap 2.190.200
byte; header dan tabel entry sama persis dengan v4; entri 0-4 dan 6
byte-identik; di luar 256 byte LUT, MOD sama dengan v4.

```text
body.arc md5 446fd16327e025e81f1ad45ab59087a7
size 2190200 (sama dengan v4)
LUT[0:254] = 0, 1, 2, ..., 253
LUT[254] = 255 ; LUT[255] = 255
```

Sudah dipasang ke slot `Camellya (WuWa)` pada 6 Des 2026 10:23. Tes: tutup game
sepenuhnya, buka lagi, lihat karakter.

- Kalau karakter muncul: LUT identitas benar, biang masalah v6 adalah rebuild
  container ARC. Pakai patch LUT in-place untuk build berikutnya.
- Kalau masih hilang: LUT identitas yang salah. Jangan tebak mapping baru;
  serahkan bukti ke Claude.

## Hasil tes v7 (6 Des 2026 13:41) - muncul, tetapi T-pose

Tes LUT in-place sudah dites user. Karakter **MUNCUL**, tetapi **T-pose**:
kedua lengan lurus horizontal, animasi tidak mengenai tulang. Bukti gambar
di `diag-v7-tpose/` (screenshot Character Select + crop wajah, tangan,
pinggang, kaki, plus pembanding v4).

Kesimpulan sementara:

- Tail 255 wajib untuk visibility (v6 tail 0 + rebuild = hilang).
- Core LUT identity (0..18) merusak mapping animasi -> T-pose.
- v4 (LUT template) beranimasi normal, tetapi kepala/rambut/kaki salah.
- Hipotesis dan analisa lengkap: `diag-v7-tpose/README.txt`.

Bukti v6: `diag-lut-fix/` (log, preview, `lut-check.txt`).

## Hasil v4 (run 47598348233, sukses) - mesh utuh di file

```text
[LAB] align: ground bawaan 0.0878 -> ground tapak kaki -0.7033 (ankle MT z -0.6947)
[LAB] align: center offset dipulihkan z=0.0878 (harus 0.0878)
[LAB] align: skala terukur x/y/z = 1.0077 1.0077 1.0077
[LAB] bound: 椿_mesh parent: MT_Armature vgroups: 285 verts: 58399 dims: 1.289 0.619 1.646
[LAB] ROUNDTRIP out/body.arc meshes: 1 verts: [58402] bones: [254]
  顶点最大绝对值 0.85502 / 上限 1.0  (在 椿_mesh)
out/body.arc: bbox min=(-0.5054 -0.3308 -0.7911) max=(0.7837 0.2878 0.8550)
              size=(1.2891 0.6186 1.6461)
```

Penyebab clamp v3: `mt.get(KEY)` mengembalikan tampilan langsung ke data
properti, jadi variabel "nilai lama" ikut berubah saat `mt[KEY]` ditimpa. v4
menyalin ke list biasa sebelum menimpa, plus cek keras: kalau offset tidak
kembali ke 0,0878, build gagal (merah).

## Paket skin (run 47598565741, `package=true`, sukses)

Artifact `skin-package` berisi:

```text
skins/Camellya/romfs/nativeNX/arc/player/com/f/002/{body,arm,helm,leg,wst}.arc
```

`body.arc` di paket: `meshtype=0xEFFF verts=58402`, bbox z -0,7911 .. 0,8550
(tinggi 1,6461). Sudah dipasang di HP ke
`/sdcard/MHGU/mods/skin-loader-skins/.../skins/Camellya (WuWa)/`, hash kelima
arc sama dengan paket. Tinggal tes di game.

## Blocker v3 (sudah diperbaiki di v4): clamp +-1,0 saat export

Dulu offset z sementara (-0,7033) tidak dipulihkan karena `mt.get(KEY)`
mengembalikan referensi hidup. Akibatnya export memakai offset itu dan mesh
tergeser keluar batas +-1,0. Bukan batas int16 dan bukan model kebesaran;
tidak perlu memecah mesh atau mengecilkan global.

## Hasil v3 (run 47597746016, sukses) - skala sudah benar, offset masih bocor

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

Catatan: template `body.arc` Galbrena hanya 0,8036 tinggi karena itu mesh
sebagian (badan), bukan seluruh tubuh. Rasio `height_vs_template = 2.048`
karena itu menyesatkan; angka yang dipakai rasio `b_1` = 0,596.

## Riwayat v1 (run 47563995770, sukses)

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
- `bone_lut.py` - penulis LUT tulang identitas (v6).
- `lab_diag.py` - diagnostik (render, skala, round-trip).
- `tools/inspect_arc.py` - pembaca arc tanpa Blender.
- `.github/workflows/build-skin.yml` - CI (xvfb, artifact `diag` + `skin-out`).
- `test/` - template arc (jangan dihapus).
- `diag-latest/` - bukti run v1 (align salah skala).
- `diag-skip-align/` - bukti run v2 (skip_align gagal di migrate).
- `diag-align-ground/` - bukti run v3 (skala benar, kena clamp +-1,0).
- `diag-offset-fix/` - bukti run v4 (mesh utuh, siap dipaket).
- `diag-weight-fold/` - bukti run v5 (bobot dilipat, LUT belum diperbaiki).
- `diag-lut-fix/` - bukti run v6 (LUT identitas, paket, siap tes game).
- `diag-lut-inplace/` - isolasi v6: LUT identitas tanpa rebuild container.
- `diag-v7-tpose/` - hasil tes v7: karakter muncul tapi T-pose + crop detail.
- `diag-ingame/` - screenshot tes di game + analisa bobot tulang.
