# Katalog LexStiker

Isi menu **Jelajahi** di aplikasi LexStiker: pack stiker siap pakai yang
bisa didownload lalu ditambah ke WhatsApp. Repo publik GitHub pengguna:
**lexxanx34/lexstiker-catalog** (display name LexXanx). Aplikasi membaca
katalog dari:

```
https://raw.githubusercontent.com/lexxanx34/lexstiker-catalog/main/catalog.json
```

## Kenapa semua file `.b64` (teks)?

Jalur push yang tersedia hanya menerima file teks UTF-8 — binary
ZIP/WebP/Opus ditolak. Jadi setiap file binary disimpan sebagai teks
base64 dibungkus 76 karakter/baris, dan aplikasi men-decode-nya dengan
batas ukuran ketat sebelum dan sesudah decode. Isinya sama persis;
ukuran teks ±33% lebih besar dari binary-nya.

## Isi folder ini (semua teks, siap di-push)

- `catalog.json` — daftar pack (nama, kategori, jumlah stiker/bersuara,
  ukuran ZIP hasil decode, lokasi file `.b64` pack + preview).
- `packs/<id>.zip.b64` — base64 ZIP pack format impor LexStiker
  (`pack.json` + `tray.png` + `stiker_*.webp` + `suara_*.opus`), sudah
  divalidasi batas WhatsApp (512×512, diam ≤100 KB, bergerak
  ≤500 KB/≤10 detik, suara Opus ≤256 KB/≤10 detik, tray PNG 96×96
  ≤50 KB). `sizeBytes` di katalog = ukuran ZIP hasil decode; aplikasi
  menolak download yang ukurannya tidak sama persis.
- `previews/<id>/stiker_*.webp.b64` dan `suara_*.opus.b64` — gambar +
  suara preview per stiker, ditampilkan sebelum download.
- `tools/generate_catalog.py` — generator pack awal. Semua gambar
  digambar prosedural dan suara nada sintetis, jadi **original dan
  legal** (tanpa karakter/merek/karya orang lain).

## Pack buatan pengguna (upload lewat aplikasi)

Katalog ini tumbuh dari pack buatan orang asli, bukan pack AI. Di
aplikasi: buka pack → **Kelola pack → Bagikan ke katalog** → isi nama
kreator + kategori (Meme/Reaksi/Lucu/Cinta/Ulang Tahun/Gaming/Lainnya)
→ centang pernyataan hak → **Kirim untuk diperiksa**. Aplikasi
memvalidasi pack (minimal 3 stiker, batas WhatsApp, maks 16 MB) lalu
membuka email terisi otomatis ke **kira-lex@muse.ai** dengan lampiran
ZIP pengiriman (`pack.zip` + `metadata.json`). Tanpa aplikasi email,
share sheet umum dibuka dan pengguna mengirim file-nya ke alamat yang
sama. Ini jalur review tahap awal yang gratis tanpa server/akun/token
di APK — pack **tidak langsung terbit**.

Alur review (manual, sebelum push):

1. Unduh lampiran ZIP dari email. Periksa isinya sendiri: gambar dan
   suara tiap stiker, nama pack/kreator, kategori.
2. Tolak bila: karya orang lain tanpa hak (meme wajah/karakter/merek
   terkenal yang bukan buatan pengirim), konten menyinggung/berbahaya,
   spam, atau nama kreator meniru orang lain. Pengirim sudah mencentang
   pernyataan hak di aplikasi, tapi itu bukan pengganti pemeriksaan.
3. Validasi format + tambah ke katalog lokal:
   `python3 tools/terima_pack.py kiriman.zip --check` dulu, lalu tanpa
   `--check`. Script menolak yang tidak lolos batas WhatsApp dan
   menulis entri katalog lengkap dengan field `creator` (tampil di
   Jelajahi sebagai "oleh <kreator>") + preview `.b64`.
4. Push file teks yang berubah ke `main`. Pack muncul di Jelajahi
   semua pengguna tanpa update aplikasi.

Takedown: pemilik karya / orang yang keberatan email ke
**kira-lex@muse.ai** menyebut nama pack + kreatornya. Pack yang
terbukti bermasalah dihapus dari `catalog.json` + `packs/` +
`previews/` lalu di-push; pack yang sudah didownload pengguna tidak
bisa ditarik dari HP mereka, tapi berhenti tampil untuk download baru.

Batas jujur tahap ini: review manual lewat email (tidak instan, antre
bila ramai). Upload langsung satu ketuk + trending/favorit butuh
server/database gratis (mis. Supabase) yang akunnya dibuat pemilik
sekali, plus moderasi yang lebih serius — tahap berikutnya bila
pengguna dan kiriman sudah ramai.

## Cara update katalog

1. Pack awal: jalankan `python3 tools/generate_catalog.py`
   (butuh Pillow + ffmpeg libopus) — catalog.json + semua `.b64`
   dibuat ulang.
2. Pack baru manual: buat ZIP format impor LexStiker, encode base64
   terbungkus 76 char/baris ke `packs/<id>.zip.b64`, preview ke
   `previews/<id>/*.b64`, lalu tambah entri di `catalog.json`
   (`sizeBytes` = ukuran ZIP asli sebelum encode; aplikasi menolak
   entri >16 MB hasil decode, path `../`, atau alamat non-https).
3. Commit + push file teks itu ke branch `main`. Pengguna melihat
   katalog baru saat membuka menu Jelajahi lagi, tanpa update aplikasi.
4. Pack yang sudah didownload pengguna tidak berubah; kalau isi pack
   diganti, beri `id` baru supaya status "sudah terpasang" tetap benar.

## Batas yang dijaga aplikasi

- Internet hanya dipakai saat menu Jelajahi dibuka; membuat stiker
  tetap offline. Izin: `INTERNET` + `RECORD_AUDIO` saja.
- Urutan sumber: katalog online → cache katalog terakhir → pesan gagal
  jelas + tombol Coba lagi. Tidak ada katalog bawaan di APK.
- Unduhan dibatasi: katalog ≤512 KB, pack ≤16 MB hasil decode,
  preview ≤600 KB, suara preview ≤300 KB (teks `.b64` dibatasi
  sebanding sebelum decode), timeout 8/12 detik, https saja (redirect
  non-https ditolak), cache preview dipangkas maks 8 MB.
- ZIP hasil download divalidasi ketat sebelum jadi pack lokal
  (path traversal, file raksasa, format salah, dan batas WhatsApp
  ditolak dengan pesan bahasa awam).
