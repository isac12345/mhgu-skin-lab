# Gunlance "Sunny Side Panic" - spesifikasi desain

Status: konsep + data teknis. Belum ada build.
Yang menulis script Blender: Claude. Agent: menyiapkan data, menjalankan CI,
memasang, dan mencatat hasil tes.

## Tujuan

Tetap gunlance (moveset tidak berubah). Model diganti total menjadi benda
rumahan yang lucu, bukan recolor dan bukan sekadar retexture:

- "Gun" (bilah + laras) menjadi spatula raksasa dengan botol saus tomat
  sebagai laras.
- Perisai menjadi wajan penggorengan dengan telur mata sapi.

Tidak ada partikel atau ledakan baru. Skin Loader hanya mengganti model dan
tekstur. Efek "wah" datang dari bentuk, warna, dan benda yang tidak disangka,
bukan dari VFX.

## Data senjata dasar (sudah dicek)

- Arc dasar: `romfs/nativeNX/arc/weapon/w09/001.arc` (gunlance = w09).
- Ukuran 66.962 byte, 17 entri; 7 entri nyata:
  - `weapon\w09\gun001\gun001_BM` - TEX 128x256 DXT5, 9 mip.
  - `weapon\w09\gun001\gun001_BM+A` - TEX 128x256 ATI1 (mask), 9 mip.
  - `weapon\common\env_w000_BM` - TEX 64x64 DXT1, 7 mip (shared).
  - `weapon\w09\gun001\gun001` - MRL 2.848 byte.
  - `weapon\w09\gun001\gun001` - MOD 23.788 byte, 3 tulang.
  - `weapon\w09\gun001\sld001` - MRL 2.848 byte.
  - `weapon\w09\gun001\sld001` - MOD 8.132 byte, 1 tulang.
- Format skin senjata Skin Loader: `weaponskins/<nama>/skin.json` + `w09.arc`.
- `skin.json`: `{"name": "Sunny Side Panic", "base": {"w09": 1}}`.
  Nama maksimal 31 byte.
- Dipilih di Options > Mod Options > Skin Loader > Weapons > Gunlance.

## Siluet dan bagian

Panjang total 1,0-1,1x arc dasar. Jangan lebih dari 1,15x.

### Gun mesh (3 tulang dasar)

- Spatula raksasa: bilah pipih agak melengkung, ujung membulat, lima celah
  memanjang. Sisi luar baja, sisi dalam lebih gelap. Panjang bilah 30-35%
  panjang total.
- Gagang spatula menjadi batang: silinder ramping, dililit karet merah di
  bagian pegangan. Ujung pegangan diberi cincin logam.
- Botol saus tomat menempel di atas gagang, dari pangkal sampai 55-65%
  panjang batang. Botol bening berisi saus merah, tutup merah, nozzle
  menghadap ke ujung bilah. Nozzle ini menjadi muzzle.
- Pelatuk kecil di bawah gagang, dengan pelindung berbentuk lengkung kawat.
- Opsional: cincin api biru tipis di pangkal bilah (geometri padat, bukan
  transparan), hanya kalau preview tidak terlihat aneh.

### Shield mesh (1 tulang dasar)

- Wajan penggorengan bundar, diameter 0,30-0,35 panjang total, tebal
  maksimal 0,06. Dinding wajan hitam non-stick, bibir baja.
- Telur mata sapi di sisi dalam wajan (sisi yang menghadap pemain saat
  dibawa), supaya terlihat di gameplay orang ketiga. Putih telur tidak
  beraturan, kuning telur cembung dengan highlight.
- Satu strip bacon pipih di bibir wajan, tidak menjuntai.
- Gagang wajan pendek mengarah ke bawah/belakang, menjadi kait perisai.
  Pastikan tidak menembus lengan atau badan.
- Opsional: dua sampai tiga kepulan uap putih dari telur, geometri padat
  kecil (bukan kartu alpha), hanya kalau preview bagus.

### Detail lucu

- Kuning telur sedikit gepeng di satu sisi, seperti baru diangkat.
- Saus tomat di mulut botol terlihat menggantung, tetapi tetap geometri
  padat supaya tidak ada masalah transparansi.
- Garis-garis spatula dan wajan dibuat tegas, bukan tekstur fotorealistis.

## Warna dan material

Maksimal 5 material. Tanpa emission, tanpa teks atau logo.

| Material | Warna | Pemakaian |
|---|---|---|
| M_Steel | `#B8B8B8`, gelap `#6E6E6E` | bilah spatula, bibir wajan |
| M_Black | `#1A1A1A` | wajan non-stick, karet gagang |
| M_Tomato | `#C0392B`, highlight `#E74C3C` | saus, tutup botol, bacon |
| M_EggWhite | `#F5F0E6` | putih telur, uap |
| M_Yolk | `#F2A900`, highlight `#FFD24A` | kuning telur |

Atlas: satu tekstur 1024x1024 DXT5 untuk warna, satu mask 1024x1024 ATI1
untuk alpha. Mask hampir seluruhnya putih; hitam hanya jika ada bagian yang
benar-benar perlu bolong. Pertahankan nama entri TEX dan env map.

## Anggaran geometri

- Total maksimal 6.000 segitiga (target 3.000-4.500).
- Gun mesh: 3 tulang dasar. Shield mesh: 1 tulang dasar.
- Semua vertex harus punya bobot; maksimal 4 pengaruh per vertex.
- Jangan menambah tulang yang harus dianimasikan game.
- Botol saus dan nozzle dibobot ke tulang gun yang bergerak saat tembak
  kalau nama tulangnya jelas; kalau tidak, ke tulang root.
- Wajan, telur, bacon, dan uap dibobot ke tulang shield.
- Pertahankan origin, sumbu maju, dan skala arc dasar.
- Duri/tepi tajam tidak boleh menembus tubuh saat idle, guard, atau sheathe.

## Larangan teknis

- Jangan memakai kartu alpha untuk telur, uap, atau saus. Semua geometri padat.
- Jangan mengubah env map `weapon/common/env_w000_BM`.
- Jangan mengganti nama entri atau jumlah tulang.
- Jangan mengandalkan animasi telur atau uap; game tidak punya tulangnya.
- Jangan membuat wajan terlalu lebar hingga menembus punggung saat sheathe.

## Langkah build untuk Claude

1. Import `w09/001.arc` dengan MT Framework Tools. Catat nama tulang, rest
   transform, material slot, UV, bounding box, dan posisi sheathed.
2. Buat mesh Gun dan Shield sesuai siluet. UV unwrap ke atlas baru.
   Lukis tekstur dari palet; buat mask alpha.
3. Bobotkan ke tulang dasar. Cek tidak ada vertex tanpa bobot.
4. Ekspor MOD/MRL/TEX ke salinan arc dasar; pertahankan 17 entri dan env map.
5. Pemeriksaan statis: jumlah/nama tulang, bobot, trip count, dimensi tekstur,
   jumlah entri, tidak ada NaN, bounding box.
6. Render preview front/side/back, unsheathed dan sheathed, plus pose guard.
7. Paketkan `w09.arc` + `skin.json`; unggah sebagai artifact.
8. Agent memasang ke `skin-loader-skins/romfs/nativeNX/arc/weaponskins/`
   dan user memilih skin di menu Weapons.

## Tes di game

- Equip gunlance apa saja, pilih skin.
- Idle, draw, sheathe, poke, shell, wyvern fire, guard, run.
- Cek: posisi di tangan, arah wajan, botol saus, clipping lengan/punggung,
  tekstur melar, warna terlalu terang/gelap, telur terlihat dari belakang.
- Screenshot front/side/back, sheathed, guard, dan saat menyerang.

## Risiko

- Wajan lebar bisa clipping saat guard/run.
- Gagang wajan bisa menembus lengan.
- Botol saus bisa menutupi pandangan saat aiming.
- Tulang gunlance mungkin tidak menganimasikan botol; muzzle bisa statis.
- Atlas asli 128x256 kecil; naik ke 1024 menambah memori, perlu tes.
- Ini karya orisinal. Tidak menyalin model atau karakter berhak cipta.

## Alternatif kalau tema sarapan kurang

- Sapu + serokan: gagang kayu, bulu sapu kuning, serokan biru.
- Lolipop + donat: stik putih, permen merah, donat sprinckel.
- Payung lipat + keranjang piknik: kain merah, rangka hitam, keranjang rotan.

Semua tetap gunlance, hanya model dan teksturnya yang diganti.
