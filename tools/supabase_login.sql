-- LexStiker v0.1.24 — login pengguna + sinkron akun (sekali jalan).
-- Jalankan SEKALI di Supabase Dashboard -> SQL Editor -> Run.
--
-- Login bersifat OPSIONAL: tanpa login semua fitur tetap bisa
-- dipakai (tamu). Login email+password dan Google memakai Supabase
-- Auth bawaan; file ini hanya membuat tabel sinkron akun:
--   user_data = favorit pack, kreator diikuti, nama kreator.
-- RLS: setiap pengguna HANYA bisa membaca/menulis barisnya sendiri
-- (auth.uid() = user_id). Anon tidak bisa apa-apa di tabel ini.
-- Akun pengguna biasa TIDAK mendapat hak admin: hak admin tetap
-- khusus email admin di tools/supabase_admin.sql (placeholder
-- GANTI_DENGAN_EMAIL_ADMIN_KAMU di file itu tetap harus diganti
-- email admin kamu sendiri sebelum file admin dijalankan).
-- Tidak ada secret/service key di aplikasi.

create table if not exists public.user_data (
  user_id uuid primary key references auth.users (id)
    on delete cascade,
  creator_name text not null default ''
    check (char_length(creator_name) <= 40),
  favorites jsonb not null default '[]'::jsonb
    check (jsonb_typeof(favorites) = 'array'),
  following jsonb not null default '[]'::jsonb
    check (jsonb_typeof(following) = 'array'),
  updated_at timestamptz not null default now()
);

alter table public.user_data enable row level security;

grant select, insert, update on table public.user_data
  to authenticated;

drop policy if exists "user_data_read_own" on public.user_data;
create policy "user_data_read_own"
  on public.user_data
  for select
  to authenticated
  using (auth.uid() = user_id);

drop policy if exists "user_data_insert_own" on public.user_data;
create policy "user_data_insert_own"
  on public.user_data
  for insert
  to authenticated
  with check (auth.uid() = user_id);

drop policy if exists "user_data_update_own" on public.user_data;
create policy "user_data_update_own"
  on public.user_data
  for update
  to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

-- ============================================================
-- LOGIN GOOGLE (setup sekali, bukan SQL — panduan pemilik):
-- 1) Google Cloud Console -> buat project (gratis) -> APIs &
--    Services -> Credentials -> Create OAuth client ID -> Web
--    application. Authorized redirect URI isi PERSIS:
--      https://bkdibgstyvilvaascwee.supabase.co/auth/v1/callback
--    Salin Client ID + Client Secret-nya.
-- 2) Supabase Dashboard -> Authentication -> Providers -> Google:
--    aktifkan, tempel Client ID + Client Secret di situ saja
--    (JANGAN kirim secret lewat chat, jangan taruh di aplikasi).
-- 3) Supabase Dashboard -> Authentication -> URL Configuration:
--    tambahkan Redirect URL PERSIS:
--      lexstiker://login-callback
-- Sesudah itu tombol "Masuk dengan Google" di Profil langsung
-- jalan. Sebelum langkah ini, aplikasi menampilkan pesan jelas
-- bahwa login Google belum diaktifkan, dan login email tetap bisa.
-- ============================================================
