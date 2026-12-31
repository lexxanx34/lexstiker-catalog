-- LexStiker v0.1.23 — mode admin pemilik + auto-terbit (sekali jalan).
-- Jalankan SEKALI di Supabase Dashboard -> SQL Editor -> Run.
--
-- SEBELUM Run, ganti SATU baris ini dengan email admin kamu sendiri
-- (email yang sama dengan akun yang kamu buat di Supabase
-- Authentication -> Users -> Add user):
--     GANTI_DENGAN_EMAIL_ADMIN_KAMU
-- Contoh hasil akhirnya:  'lexxanx34@gmail.com'
-- (itu hanya contoh bentuknya; pakai email kamu yang sebenarnya).
--
-- Isi file ini menggabungkan:
--  1) SQL auto-terbit baca publik (supabase_auto_terbit.sql), bila
--     belum pernah dijalankan: baris pending/approved + file bucket
--     submissions bisa dibaca publik, insert anon hanya pending.
--  2) Hak admin: HANYA user login dengan email admin di atas yang
--     boleh membaca SEMUA kiriman (termasuk rejected), mengubah
--     status (rejected = hapus dari katalog, approved = tampilkan
--     lagi), dan menghapus file ZIP kiriman dari storage.
-- Anon/pengguna biasa tetap TIDAK bisa update/delete apa pun.
-- Tidak ada secret/service key di aplikasi; admin login email +
-- password akunnya sendiri dari menu Profil -> Admin pemilik.

-- ============================================================
-- 1) AUTO-TERBIT: baca publik kiriman yang tampil
-- ============================================================
grant select on table public.submissions to anon;

drop policy if exists "submissions_public_read_published"
  on public.submissions;
create policy "submissions_public_read_published"
  on public.submissions
  for select
  to anon
  using (status in ('pending', 'approved'));

drop policy if exists "submissions_public_read_files"
  on storage.objects;
create policy "submissions_public_read_files"
  on storage.objects
  for select
  to anon
  using (bucket_id = 'submissions');

-- ============================================================
-- 2) ADMIN: hanya email admin yang login
--    Ganti GANTI_DENGAN_EMAIL_ADMIN_KAMU di semua tempat di bawah
--    dengan email admin kamu (huruf kecil semua).
-- ============================================================
grant select, update on table public.submissions to authenticated;

drop policy if exists "submissions_admin_read_all"
  on public.submissions;
create policy "submissions_admin_read_all"
  on public.submissions
  for select
  to authenticated
  using (
    lower(coalesce(auth.jwt() ->> 'email', ''))
      = 'GANTI_DENGAN_EMAIL_ADMIN_KAMU'
  );

drop policy if exists "submissions_admin_update_status"
  on public.submissions;
create policy "submissions_admin_update_status"
  on public.submissions
  for update
  to authenticated
  using (
    lower(coalesce(auth.jwt() ->> 'email', ''))
      = 'GANTI_DENGAN_EMAIL_ADMIN_KAMU'
  )
  with check (
    lower(coalesce(auth.jwt() ->> 'email', ''))
      = 'GANTI_DENGAN_EMAIL_ADMIN_KAMU'
    and status in ('pending', 'approved', 'rejected')
  );

-- Admin boleh menghapus file ZIP kiriman dari bucket submissions
-- (mis. membersihkan pack yang sudah dihapus dari katalog).
drop policy if exists "submissions_admin_delete_files"
  on storage.objects;
create policy "submissions_admin_delete_files"
  on storage.objects
  for delete
  to authenticated
  using (
    bucket_id = 'submissions'
    and lower(coalesce(auth.jwt() ->> 'email', ''))
      = 'GANTI_DENGAN_EMAIL_ADMIN_KAMU'
  );

-- Admin juga boleh membaca file bucket saat login (preview/detail).
drop policy if exists "submissions_admin_read_files"
  on storage.objects;
create policy "submissions_admin_read_files"
  on storage.objects
  for select
  to authenticated
  using (
    bucket_id = 'submissions'
    and lower(coalesce(auth.jwt() ->> 'email', ''))
      = 'GANTI_DENGAN_EMAIL_ADMIN_KAMU'
  );
