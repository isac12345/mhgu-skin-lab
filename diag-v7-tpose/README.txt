# v7: v4 body + LUT tail 255 (tes isolasi) - observasi di game

Tanggal: 6 Des 2026, screenshot 13:41 WIB.
Tujuan tes: memisahkan penyebab v6 hilang: LUT tail 0 vs rebuild container.
Yang dipasang: body v4 (bobot asli, container asli) dengan LUT diubah menjadi
  LUT[0..253] = 0..253, LUT[254] = 255, LUT[255] = 255.
  body.arc md5 446fd16327e025e81f1ad45ab59087a7, size 2190200.
  Empat arc lain = v4 (kosong, tidak diubah).

Hasil singkat: karakter MUNCUL, tetapi T-POSE. Animasi tidak mengenai tulang.
Jadi tail 255 memperbaiki invisibility, tetapi LUT core identity merusak
animasi. v4 (LUT template) beranimasi normal tetapi kepala/rambut/kaki salah.

## Gambar

Asli dari HP: `/sdcard/Pictures/HSIN/HSIN_20261206_134117.png` (disalin ke
`charselect.png`).

- `charselect.png` - layar Character Select, karakter full body, T-pose.
- `crop-full.jpg` - crop karakter 2x.
- `crop-face.jpg` - crop wajah 5x.
- `crop-hands.jpg` - crop tangan/lengan 3x.
- `crop-waist.jpg` - crop pinggang dan pita merah 4x.
- `crop-feet.jpg` - crop kaki 5x.
- `v4-charselect.png`, `v4-charselect-full.jpg` - v4, pose idle normal.
- `v4-itembox.png`, `v4-itembox-face.jpg` - v4, mata tertutup + bar mulut.
- `v4-charselect-feet.jpg` - v4, kaki di tanah.

## Yang terlihat di v7 (dari crop)

1. Karakter full body terlihat. Tidak ada mesh hilang, tidak ada tekstur
   rusak, tidak ada vertex melar. Senjata greatsword di punggung ikut tampil.
2. Pose T: kedua lengan lurus horizontal ke samping, tangan mengepal.
   Badan miring sedikit, kepala menoleh ke kiri. Ini pose bind/rest, bukan
   pose idle Character Select. Bandingkan `v4-charselect-full.jpg`: di v4
   lengan turun, badan tegak, kaki lurus.
3. Wajah: mata TERBUKA (v4 item box matanya tertutup), mulut TERBUKA
   (oval gelap). Tidak ada bar emas di mulut seperti v4. Kepala miring ke
   kiri, jadi wajah tidak menghadap kamera.
4. Rambut: dua cepol samping + hiasan merah utuh. Pita/untaian merah panjang
   di pinggang kanan masih terlepas dan menggantung di udara (bug rambut
   mengambang masih ada). Jalinan abu-abu + tassel merah yang di v4
   mengambang di bahu kanan tidak terlihat jelas di v7; kemungkinan ikut
   pindah ke pinggang karena pose.
5. Kaki: sandal hak tinggi, tumit terangkat (jinjit). Satu kaki tertutup
   kaki lain karena pose menyilang. Di v4 kedua kaki terlihat di tanah,
   tumit sedikit terangkat karena model sepatu hak.
6. Tidak ada bagian tubuh yang tertukar secara ekstrem seperti v4 (kepala
   di lengan kanan). Tapi karena T-pose, sulit menilai apakah kepala sudah
   benar-benar mengikuti tulang kepala saat animasi.

## Perbandingan v4 vs v7

v4 (LUT template, `diag-ingame/`):
- Animasi jalan: pose idle normal, lengan turun.
- Mata tertutup di item box, bar emas di mulut, rambut panjang mengambang
  di bahu/pinggang, kaki jinjit.
- Kepala ikut lengan kanan (dari analisa bobot: byte 10 -> record 12).

v7 (LUT identity + tail 255):
- Karakter muncul (v6 hilang total).
- T-pose, animasi tidak jalan.
- Mata terbuka, mulut terbuka, kepala miring.
- Rambut mengambang masih ada.
- Kaki jinjit masih ada.

Kesimpulan: LUT bukan sekadar tabel skinning; game memakainya untuk
mengaitkan tabel tulang arc dengan animasi. Mengganti core LUT jadi identity
membuat animasi tidak menemukan tulang yang benar -> T-pose. Tail 255 wajib
untuk visibility (v6 tail 0 + rebuild = hilang; v7 tail 255 tanpa rebuild =
muncul).

## Hipotesis untuk Claude

1. LUT template memetakan urutan tulang template (spine-first: pelvis, spine,
   chest, neck, head, lengan kiri, lengan kanan, kaki kiri, kaki kanan) ke
   ID animasi game (canonical: pelvis, paha kanan, lutut kanan, kaki kanan,
   paha kiri, ..., kepala, ...). Nilai LUT template cocok persis dengan
   mapping semantic ini.
2. Exporter menulis tabel tulang mod dalam urutan canonical (b_1..b_19:
   pelvis, paha kanan, lutut kanan, kaki kanan, paha kiri, ..., kepala,
   lengan kanan, ...). Karena itu LUT template memetakan tulang mod ke ID
   animasi yang salah (kepala -> lengan kanan, paha -> spine, dst).
3. LUT identity memperbaiki mapping tabel->ID untuk core, tetapi game
   ternyata tetap T-pose. Kemungkinan game memakai LUT dengan arah
   sebaliknya (ID animasi -> slot tabel) atau memakai urutan tabel template
   sebagai referensi, sehingga identity tidak cocok.
4. Perbaikan yang mungkin (Claude yang putuskan):
   a. Ekspor tabel tulang mod dalam urutan template (spine-first), lalu
      pertahankan LUT template. Dengan begitu LUT template berlaku apa
      adanya dan kepala/rambut/kaki ikut tulang yang benar.
   b. Buat LUT yang memetakan urutan canonical mod ke ID animasi game
      dengan benar, termasuk tail 19..253 (template tail = i-1, bukan i),
      lalu verifikasi di game.
   c. Jangan ulangi v6: tail 0 + rebuild container = hilang.
5. v5 (fold bobot + LUT template) belum pernah dites di game. Fold memindah
   bobot ke b_11 (kepala), tetapi LUT template tetap memetakan b_11 ke
   animasi lengan kanan, jadi fold saja tidak akan memperbaiki kepala.

## File dan perintah

- Repo: `https://github.com/isac12345/mhgu-skin-lab`, commit evidence ini.
- `BACA-DULU.md` bagian "Isolasi v6" dan `diag-lut-inplace/verify.txt`.
- `bone_lut.py` (`fix_arc`, `check_arc`), `build_skin.py`, `weight_fold.py`.
- `test/body_galbrena.arc` (template, 254 tulang, LUT asli).
- Paket: `~/hasil4/skin-out` (v4), `~/hasil5/skin-out` (v5 fold),
  `~/hasil6/skin-package` (v6), `~/hasil7-inplace` (v7 tes ini).
- Cek arc: `python3 tools/inspect_arc.py <file.arc>`.
- Cek LUT: `python3 bone_lut.py <file.arc>` (hati-hati: ini menulis ulang;
  untuk cek saja pakai `check_arc`).

## Yang diminta dari Claude

1. Tentukan mapping LUT/urutan tulang yang benar.
2. Buat paket 5 arc siap pasang (atau patch + CI).
3. Agent hanya akan memasang paket itu dan melaporkan hasil tes user;
   tidak mengedit kode atau membangun sendiri.
