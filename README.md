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
