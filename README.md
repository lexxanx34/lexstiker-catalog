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

## Pack buatan pengguna (upload langsung terbit)

Katalog ini tumbuh dari pack buatan orang asli, bukan pack AI. Di
aplikasi: buka pack → **Kelola pack → Bagikan ke katalog** → isi nama
kreator + kategori (Meme/Reaksi/Lucu/Cinta/Ulang Tahun/Gaming/Lainnya)
→ centang pernyataan hak → **Kirim & terbitkan**. Sejak v0.1.20 pack
**langsung terbit** di Jelajahi semua pengguna tanpa pemeriksaan awal
(keputusan pemilik: approve manual via dashboard terlalu ribet).
ZIP pengiriman (`pack.zip` + `metadata.json`, maks 16 MB, sudah
divalidasi minimal 3 stiker + batas WhatsApp di aplikasi pengirim)
masuk bucket storage `submissions` sebagai `<uuid>.zip`, satu baris
tercatat di tabel `submissions` status `pending`, dan pending langsung
tampil berlabel "dari pengguna • oleh <kreator>". Pengguna tidak perlu
akun/email. Di aplikasi hanya ada publishable key (memang untuk
klien); secret/service key tidak ada di aplikasi dan tidak diminta
lewat chat. Tombol kecil **Lewat email** tetap ada sebagai cadangan
(email terisi otomatis ke **kira-lex@muse.ai** dengan lampiran ZIP
yang sama; jalur email diterbitkan manual dengan
`tools/terima_pack.py`).

Syarat sekali jalan di Supabase pemilik (SQL Editor):
`tools/supabase_auto_terbit.sql` membuka baca publik baris
`pending`/`approved` + file bucket `submissions`. Insert anon tetap
hanya status `pending`; update/delete tetap bukan untuk anon.
Sebelum SQL itu dijalankan, aplikasi tetap menampilkan pack pilihan
GitHub dan pesan halus bahwa pack pengguna belum bisa dimuat.

Cara aplikasi menampilkannya (hemat kuota + aman):

- Daftar Jelajahi hanya mengunduh metadata: `catalog.json` pack
  pilihan + daftar kiriman Supabase (terbaru di depan, maks 100,
  dedupe terhadap pack pilihan). ZIP kiriman **baru diunduh saat
  detail pack dibuka**, lalu divalidasi ketat sebelum preview/pasang
  (ZIP luar persis `pack.zip` + `metadata.json` berhak, traversal/
  duplikat/file asing ditolak, batas WhatsApp penuh). Kiriman rusak
  tampil pesan sederhana, tidak menjatuhkan aplikasi.
- Gagal satu sumber (GitHub/Supabase) tidak menjatuhkan yang lain;
  cache metadata terakhir dipakai bila jaringan putus.

Risiko auto-terbit (jujur): spam, pack comotan, atau konten
bermasalah bisa tampil sebelum ada yang sadar. Mitigasinya:
pernyataan hak wajib dicentang pengirim, teks tanggung jawab kreator
di form + detail pack, tombol **Laporkan pack ini** di detail pack
pengguna (email ke **kira-lex@muse.ai** berisi nama pack/kreator/id
kiriman), dan takedown cepat di bawah. Pack yang sudah didownload
pengguna tidak bisa ditarik dari HP mereka, tapi berhenti tampil
untuk download baru.

Takedown (pemilik, sejak v0.1.23 langsung dari aplikasi):
**Profil → Admin pemilik** → login email+password akun admin →
daftar kiriman terbaru + statistik (total/tampil/dihapus/upload
hari ini, diperbarui otomatis tiap 30 detik selama halaman admin
terbuka) → **Hapus dari katalog** pada pack bermasalah (status
jadi `rejected`, pack langsung hilang dari Beranda/Jelajahi semua
pengguna pada muatan berikutnya; **Tampilkan lagi** mengembalikannya
jadi `approved`). Pack yang sudah didownload orang tidak bisa
ditarik dari HP mereka. Cara lama dari dashboard tetap bisa:
**Table Editor → submissions**, ubah `status` jadi `rejected`.
File ZIP-nya boleh dihapus dari **Storage → submissions** sekalian.
Untuk pack pilihan GitHub (mis. gusnaa): hapus entri `catalog.json`
+ `packs/` + `previews/` lalu push — itu diatur lewat Kira lex,
bukan dari menu admin aplikasi.

Setup admin sekali jalan (pemilik): (1) Supabase Dashboard →
**Authentication → Users → Add user**, buat akun email+password
admin sendiri (password jangan dibagikan ke siapa pun, termasuk
lewat chat); (2) buka `tools/supabase_admin.sql`, ganti
`GANTI_DENGAN_EMAIL_ADMIN_KAMU` dengan email admin itu, jalankan di
**SQL Editor → Run** — file itu sekaligus berisi SQL auto-terbit
baca publik bila belum pernah dijalankan; (3) di aplikasi
**Profil → Admin pemilik**, login dengan email+password yang sama.
Keamanan: tidak ada secret/service key di aplikasi; RLS hanya
mengizinkan user login beremail admin membaca semua kiriman
(termasuk `rejected`), mengubah status, dan menghapus file bucket
`submissions`. Anon tetap insert `pending` + baca
`pending`/`approved`, tanpa update/delete.

Login pengguna (opsional, sejak v0.1.24): di **Profil → Masuk /
Daftar** pengguna bisa masuk pakai **email+password** (daftar,
masuk, lupa password lewat email) atau **Google**. Tanpa login semua
fitur tetap bisa dipakai (tamu) — login hanya menyinkronkan favorit
pack, kreator diikuti, dan nama kreator ke akun (tabel `user_data`,
RLS hanya pemiliknya yang bisa baca/tulis barisnya sendiri), supaya
bisa dipulihkan di HP lain. Data lokal tamu digabung saat pertama
login, tidak ada yang hilang. Upload pack saat login: nama kreator
form terisi dari akun. Akun pengguna biasa tidak mendapat hak
admin; mode admin tetap khusus email admin di atas.

Setup login sekali jalan (pemilik): (1) jalankan
`tools/supabase_login.sql` di **SQL Editor → Run** (membuat tabel
`user_data` + RLS-nya; sebelum ini login tetap jalan, sinkronnya
saja yang menampilkan pesan belum diaktifkan); (2) aktifkan Google:
Google Cloud Console → **APIs & Services → Credentials → Create
OAuth client ID → Web application**, Authorized redirect URI isi
persis `https://bkdibgstyvilvaascwee.supabase.co/auth/v1/callback`,
salin Client ID + Client Secret; Supabase Dashboard →
**Authentication → Providers → Google**, aktifkan dan tempel Client
ID + Secret di situ saja (secret jangan dikirim lewat chat, jangan
ditaruh di aplikasi); lalu **Authentication → URL Configuration**,
tambahkan Redirect URL persis `lexstiker://login-callback`. Sebelum
Google diaktifkan, tombol Google menampilkan pesan jelas dan login
email tetap bisa dipakai.

Batas gratis Supabase: storage 1 GB untuk ZIP kiriman (hapus file
pack rejected/sampah berkala), egress 5 GB/bulan, dan proyek gratis
bisa **pause bila sekitar seminggu tanpa aktivitas** — buka
dashboard-nya untuk mengaktifkan lagi; selama pause, pack pilihan
GitHub tetap tampil dan upload gagal dengan pesan coba lagi/email
cadangan. Trending/favorit/jumlah download tahap berikutnya bila
pengguna dan kiriman sudah ramai.

## Pack kreator dengan izin tertulis

- Pack karya kreator **gusnaa** (profil publik
  https://sticker.ly/user/gusnaa): **KATA MARAH 2026**
  (`kata-marah-2026`), **STIKER ANOMALI #3** (`stiker-anomali-3`),
  **ANOMALI KATA PLENGER** (`anomali-kata-plenger`),
  **KATA - KATA VIRAL 2026** (`kata-kata-viral-2026`),
  **KATA BUCIN LUCU** (`kata-bucin-lucu`),
  **KUCING LUCU VIRAL** (`kucing-lucu-viral`), dan
  **ANOMALI MEME RANDOM** (`anomali-meme-random`). Semua tanpa suara.
  Empat pack lain karya gusnaa — **GIF KUCING LUCU**
  (`gif-kucing-lucu`, bergerak), **GIF KUCING VIRAL**
  (`gif-kucing-viral`, bergerak), **HAPPY NEW YEAR 2027**
  (`happy-new-year-2027`), dan **HARI NATAL** (`hari-natal`) —
  file-nya sudah disiapkan lokal tetapi **belum masuk
  `catalog.json`**: ukuran `.b64`-nya melebihi batas snapshot
  GitHub (210.919 byte/file), jadi menunggu hosting file besar.
  Izin tertulis didapat pemilik via WhatsApp pada 2027-01-01: kreator
  mengizinkan pack-nya (termasuk pack lain miliknya) tampil di
  katalog LexStiker asal memakai watermark/kredit kreator untuk hak
  cipta, dengan nama sesuai nama Sticker.ly-nya, "gusnaa". Sesuai
  keputusan pemilik, stiker ditampilkan bersih tanpa watermark
  visual; syarat kreator dipenuhi lewat kredit kreator yang jelas:
  nama kreator "gusnaa" tampil di katalog (`creator: "gusnaa"`) dan
  di deskripsi pack, serta `pack.json` mencantumkan
  `creator: "gusnaa"` dan `publisher: "gusnaa"`. Pack foto
  anak/bayi milik kreator sengaja tidak diambil. Beberapa stiker
  individual yang tidak aman (mis. gestur jari tengah, karakter
  berhak cipta, wajah orang) dikeluarkan dari pack-nya. Bila
  kreator berubah pikiran, pack dihapus dari katalog (takedown pack
  pilihan di atas).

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

- Internet hanya dipakai saat menu Jelajahi dibuka dan saat pengguna
  menekan Kirim di form Bagikan ke katalog; membuat stiker tetap
  offline. Izin: `INTERNET` + `RECORD_AUDIO` saja.
- Urutan sumber: pack pilihan GitHub + kiriman pengguna Supabase
  (masing-masing online → cache metadata terakhir; gagal satu sumber
  tidak menjatuhkan yang lain; gagal dua-duanya = pesan jelas + tombol
  Coba lagi). Tidak ada katalog bawaan di APK.
- Unduhan dibatasi: katalog ≤512 KB, pack ≤16 MB hasil decode,
  preview ≤600 KB, suara preview ≤300 KB (teks `.b64` dibatasi
  sebanding sebelum decode), timeout 8/12 detik, https saja (redirect
  non-https ditolak), cache preview dipangkas maks 8 MB.
- ZIP hasil download divalidasi ketat sebelum jadi pack lokal
  (path traversal, file raksasa, format salah, dan batas WhatsApp
  ditolak dengan pesan bahasa awam).

## Gelombang kreator 2027-01-01

- **axenero** (https://sticker.ly/user/axenero): 19 pack diam
  terbit di katalog dengan kredit kreator axenero di katalog dan
  publisher pack, stiker bersih tanpa watermark visual. Izin
  diminta pemilik, bukti screenshot menyusul. Pack foto anak,
  wajah nyata/idol, politik, karakter berhak cipta jelas, dan
  brand dilewati; stiker berisiko individual dikeluarkan. Pack
  bergerak axenero ditunda: ukuran ZIP-nya melebihi batas file
  snapshot GitHub (210.919 byte/file), menunggu hosting file
  besar (mis. bucket publik Supabase) — aplikasi sudah mendukung
  URL https langsung untuk field `zip`.
- **rohayati_893** (https://sticker.ly/user/rohayati_893): 20 pack
  diam terbit, kredit kreator rohayati_893, izin diminta pemilik
  bukti menyusul. Pack bocil, wajah nyata/idol, karakter berhak
  cipta jelas, dan brand dilewati.
- **bro_sabro**: 16 pack terbit, **punya_cillcil**: 4 pack,
  **270butterflies**: 20 pack, **april.chiwa**: 20 pack (pack
  2O6LXW "who is this — meme" milik april.chiwa tidak dimasukkan
  bila tidak aman). Semua kredit kreator masing-masing, izin
  diminta pemilik bukti menyusul, kurasi aman sama.

## Gelombang kreator 2027-01-02

- **lumiivy_luna** (https://sticker.ly/user/lumiivy_luna): 0 pack
  terbit. Satu-satunya pack-nya karakter game berhak cipta jelas
  (Dandy's World) dengan watermark TikTok, jadi dilewati.
- **ayrthonss_ofc** (https://sticker.ly/user/ayrthonss_ofc): 12 pack
  terbit (hewan/meme umum; 1 bergerak), kredit kreator ayrthonss_ofc
  di katalog dan publisher pack, stiker bersih tanpa watermark
  visual. Pack anime/karakter berhak cipta, wajah nyata/idol,
  politik, dan brand dilewati; stiker berisiko individual
  (jari tengah, rokok, kata kasar, logo) dikeluarkan.
- **sipaling.stiker** (https://sticker.ly/user/sipaling.stiker):
  20 pack terbit (meme/kucing/kata Indonesia; 1 bergerak), kredit
  kreator sipaling.stiker. Pack anak/bayi, wajah/idol, politik,
  karakter berhak cipta jelas (SpongeBob dll), dan brand dilewati.
- **02h01min** (https://sticker.ly/user/02h01min): 5 pack terbit
  (hewan bergerak, monyet, academia, nubcat, shitpost 3D), kredit
  kreator 02h01min. Pack Snoopy/Hello Kitty/SpongeBob/Friends,
  wajah/idol, politik, dan pack berwatermark PicMix dilewati.

Izin kreator gelombang ini dinyatakan aman oleh pemilik, bukti
screenshot menyusul (belum terverifikasi di chat). Total katalog
149 pack. Bila kreator berubah pikiran, pack dihapus dari katalog
(takedown pack pilihan di atas).
