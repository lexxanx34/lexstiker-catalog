-- LexStiker v0.1.20 — upload pack pengguna LANGSUNG TERBIT.
-- Jalankan SEKALI di Supabase Dashboard -> SQL Editor -> Run.
-- Sesudah ini: baris submissions status pending/approved bisa dibaca
-- publik (tampil di Jelajahi), file bucket submissions bisa diunduh
-- publik (preview/download pack), insert tetap hanya status pending,
-- update/delete tetap TIDAK untuk anon (takedown = pemilik mengubah
-- status baris jadi rejected dari dashboard).

-- 1) Baca baris kiriman yang terbit (pending = baru masuk, langsung
--    tampil; approved = ditandai pemilik; rejected tidak tampil).
grant select on table public.submissions to anon;

drop policy if exists "submissions_public_read_published"
  on public.submissions;
create policy "submissions_public_read_published"
  on public.submissions
  for select
  to anon
  using (status in ('pending', 'approved'));

-- 2) Unduh file ZIP kiriman dari bucket submissions (detail pack di
--    Jelajahi). Bucket tetap privat; policy ini yang membuka baca.
drop policy if exists "submissions_public_read_files"
  on storage.objects;
create policy "submissions_public_read_files"
  on storage.objects
  for select
  to anon
  using (bucket_id = 'submissions');
