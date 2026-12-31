#!/usr/bin/env python3
"""Terima pack pengguna untuk katalog LexStiker (sisi review).

Pengguna membagikan pack dari aplikasi (Kelola pack -> Bagikan ke
katalog); sejak v0.1.19 ZIP pengiriman (pack.zip + metadata.json)
diupload satu ketuk ke antrean review Supabase gratis: bucket storage
privat "submissions" (file <uuid>.zip) + tabel submissions status
"pending" (pack_name/creator/category/storage_path). Email ke
kira-lex@muse.ai tetap jalur cadangan dengan ZIP yang sama.

Ambil kiriman dari dashboard Supabase pemilik project: Table Editor ->
submissions saring status=pending, lalu Storage -> bucket submissions
-> unduh file storage_path baris itu. Pack TIDAK langsung terbit:
pemeriksa membaca isi/hak/konten dulu, menjalankan script ini untuk
memvalidasi dan menambahkannya ke katalog lokal (catalog.json +
packs/<id>.zip.b64 + previews/<id>/*.b64, lengkap dengan nama
kreator), siap di-push ke repo GitHub katalog. Sesudah diterbitkan/
ditolak, ubah status barisnya jadi approved/rejected di dashboard
supaya antrean bersih. Secret/service key tidak ada di aplikasi dan
tidak diminta lewat chat; akses dashboard hanya lewat akun pemilik.

Pakai:
  python3 tools/terima_pack.py kiriman.zip              # validasi + tambah
  python3 tools/terima_pack.py kiriman.zip --check      # validasi saja
  python3 tools/terima_pack.py kiriman.zip --id meme-x  # id katalog manual
  python3 tools/terima_pack.py --self-test              # uji script sendiri

Validasi sama ketatnya dengan aplikasi/WhatsApp: 3-30 stiker, gambar
WebP 512x512 (diam <=100 KB, bergerak <=500 KB/<=10 detik/frame >=8 ms,
diam dan bergerak tidak campur), suara .opus/.m4a <=256 KB/<=10 detik
(granule Ogg kontinu), tray PNG 96x96 <=50 KB, tanpa path traversal /
entri duplikat / file raksasa, metadata lengkap + pernyataan hak.
Yang tidak lolos ditolak dengan daftar masalah; tidak ada yang ditulis.
"""
import argparse
import base64
import io
import json
import re
import struct
import sys
import tempfile
import unicodedata
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATEGORIES = ["Meme", "Reaksi", "Lucu", "Cinta", "Ulang Tahun", "Gaming", "Lainnya"]
PACK_MIN, PACK_MAX = 3, 30
STATIC_MAX = 100 * 1024
ANIMATED_MAX = 500 * 1024
ANIMATED_MAX_MS = 10_000
SOUND_MAX = 256 * 1024
SOUND_MAX_MS = 10_000
TRAY_MAX = 50 * 1024
MAX_SUBMISSION = 16 * 1024 * 1024
MAX_ENTRY = 2 * 1024 * 1024


# ---------- parsing format (cermin Logic.java) ----------

def webp_info(b):
    """(valid, width, height, animated) dari header WebP."""
    if not b or len(b) < 21 or b[:4] != b"RIFF" or b[8:12] != b"WEBP":
        return (False, -1, -1, False)
    tag = b[12:16]
    if tag == b"VP8X" and len(b) >= 30:
        flags = b[20]
        w = 1 + int.from_bytes(b[24:27], "little")
        h = 1 + int.from_bytes(b[27:30], "little")
        return (True, w, h, bool(flags & 0x02))
    if tag == b"VP8 " and len(b) >= 30 and b[23:26] == b"\x9d\x01\x2a":
        w = struct.unpack_from("<H", b, 26)[0] & 0x3FFF
        h = struct.unpack_from("<H", b, 28)[0] & 0x3FFF
        return (w > 0 and h > 0, w, h, False)
    if tag == b"VP8L" and len(b) >= 25 and b[20] == 0x2F:
        bits = struct.unpack_from("<I", b, 21)[0]
        return (True, 1 + (bits & 0x3FFF), 1 + ((bits >> 14) & 0x3FFF), False)
    return (False, -1, -1, False)


def animated_info(b):
    """(frames, duration_ms, min_frame_ms) dari chunk ANMF."""
    frames, duration, min_ms = 0, 0, None
    if not b or len(b) < 21 or b[:4] != b"RIFF" or b[8:12] != b"WEBP":
        return (0, 0, 0)
    pos = 12
    while pos + 8 <= len(b):
        tag = b[pos:pos + 4]
        size = struct.unpack_from("<I", b, pos + 4)[0]
        if pos + 8 + size > len(b):
            break
        if tag == b"ANMF" and size >= 16:
            dur = int.from_bytes(b[pos + 20:pos + 23], "little")
            frames += 1
            duration += dur
            min_ms = dur if min_ms is None else min(min_ms, dur)
        pos += 8 + size + (size % 2)
    return (frames, duration, min_ms or 0)


def is_ogg_opus(b):
    if not b or len(b) < 36 or b[:4] != b"OggS":
        return False
    payload = 27 + b[26]
    return payload + 8 <= len(b) and b[payload:payload + 8] == b"OpusHead"


def ogg_duration_ms(b):
    if not is_ogg_opus(b):
        return -1
    payload = 27 + b[26]
    if payload + 12 > len(b):
        return -1
    pre_skip = struct.unpack_from("<H", b, payload + 10)[0]
    granules = ogg_granules(b)
    if not granules or granules[-1] <= pre_skip:
        return -1
    return (granules[-1] - pre_skip) * 1000 // 48000


def ogg_granules(b):
    out, pos = [], 0
    if not is_ogg_opus(b):
        return out
    while pos + 27 <= len(b) and b[pos:pos + 4] == b"OggS":
        granule = struct.unpack_from("<q", b, pos + 6)[0]
        segs = b[pos + 26]
        if pos + 27 + segs > len(b):
            return []
        payload = sum(b[pos + 27:pos + 27 + segs])
        if granule != -1:
            out.append(granule)
        pos += 27 + segs + payload
    return out if pos == len(b) else []


def ogg_granule_continuous(b):
    g = ogg_granules(b)
    if len(g) < 2:
        return False
    prev, started = -1, False
    for granule in g:
        if granule == 0 and not started:
            continue
        if prev >= 0:
            step = granule - prev
            if step <= 0 or step > 48000:
                return False
        started, prev = True, granule
    return started and prev > 0


def is_png96(b):
    return (b and len(b) >= 24 and b[0] == 0x89 and b[1:4] == b"PNG"
            and b[12:16] == b"IHDR"
            and struct.unpack_from(">I", b, 16)[0] == 96
            and struct.unpack_from(">I", b, 20)[0] == 96)


# ---------- validasi kiriman ----------

def read_zip(data, label, problems):
    """Baca ZIP jadi dict nama->bytes dengan batas keamanan. None bila gagal."""
    if len(data) > MAX_SUBMISSION:
        problems.append(f"{label} terlalu besar (>16 MB).")
        return None
    entries = {}
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        problems.append(f"{label} bukan file ZIP yang valid.")
        return None
    total = 0
    for info in zf.infolist():
        name = info.filename
        if name.endswith("/"):
            continue
        if (not name or len(name) > 200 or name.startswith(("/", "\\"))
                or ".." in name or "\\" in name or ":" in name or "/" in name):
            problems.append(f"Entri ZIP tidak aman: {name!r}.")
            return None
        if name in entries:
            problems.append(f"Entri ZIP duplikat: {name}.")
            return None
        if info.file_size > MAX_ENTRY and name != "pack.zip":
            problems.append(f"File di dalam ZIP terlalu besar: {name}.")
            return None
        total += info.file_size
        if total > MAX_SUBMISSION:
            problems.append(f"Isi {label} terlalu besar.")
            return None
        entries[name] = zf.read(name)
    if len(entries) > 100:
        problems.append(f"Isi {label} tidak wajar (>100 file).")
        return None
    return entries


def validate_submission(data):
    """Return (problems, submission_dict_or_None)."""
    problems = []
    outer = read_zip(data, "ZIP pengiriman", problems)
    if outer is None:
        return problems, None
    if set(outer) != {"pack.zip", "metadata.json"}:
        problems.append("ZIP pengiriman harus berisi persis pack.zip + "
                        f"metadata.json (sekarang: {sorted(outer)}).")
        return problems, None
    try:
        meta = json.loads(outer["metadata.json"].decode("utf-8"))
    except Exception:
        return ["metadata.json rusak / bukan JSON."], None
    if not isinstance(meta, dict) or meta.get("app") != "LexStiker":
        problems.append("metadata.json bukan kiriman LexStiker.")
    creator = str(meta.get("creator") or "").strip()
    if not creator or len(creator) > 40 or "\n" in creator:
        problems.append("Nama kreator kosong / tidak wajar.")
    category = meta.get("category")
    if category not in CATEGORIES:
        problems.append(f"Kategori tidak dikenal: {category!r}.")
    if meta.get("rightsConfirmed") is not True:
        problems.append("Pernyataan hak tidak terkonfirmasi.")
    pack_name = str(meta.get("packName") or "").strip()
    if not pack_name or len(pack_name) > 60:
        problems.append("Nama pack kosong / terlalu panjang.")

    inner = read_zip(outer["pack.zip"], "pack.zip", problems)
    if inner is None:
        return problems, None
    if "pack.json" not in inner:
        problems.append("pack.zip tidak berisi pack.json.")
        return problems, None
    try:
        pack = json.loads(inner["pack.json"].decode("utf-8"))
    except Exception:
        return problems + ["pack.json rusak / bukan JSON."], None
    if pack.get("app") != "LexStiker":
        problems.append("pack.json bukan pack LexStiker.")
    if str(pack.get("name") or "").strip() != pack_name:
        problems.append("Nama pack di metadata dan pack.json tidak sama.")
    animated = bool(pack.get("animated"))
    if bool(meta.get("animated")) != animated:
        problems.append("Flag bergerak metadata dan pack.json tidak sama.")
    stickers = pack.get("stickers")
    if not isinstance(stickers, list):
        return problems + ["pack.json tidak berisi daftar stiker."], None
    if not (PACK_MIN <= len(stickers) <= PACK_MAX):
        problems.append(f"Pack butuh {PACK_MIN}-{PACK_MAX} stiker "
                        f"(sekarang {len(stickers)}).")
    if meta.get("stickerCount") != len(stickers):
        problems.append("Jumlah stiker metadata tidak sama dengan isi pack.")

    tray = inner.get("tray.png")
    if not tray:
        problems.append("Ikon pack (tray.png) belum ada.")
    elif len(tray) > TRAY_MAX:
        problems.append("Ikon pack terlalu besar (>50 KB).")
    elif not is_png96(tray):
        problems.append("Ikon pack harus PNG 96x96.")

    used = {"pack.json", "tray.png"}
    sound_count = 0
    clean_stickers = []
    for i, s in enumerate(stickers, 1):
        label = f"Stiker {i}"
        if not isinstance(s, dict):
            problems.append(f"{label}: data rusak.")
            continue
        image, sound = s.get("image"), s.get("sound")
        img = inner.get(image) if isinstance(image, str) else None
        if not img or not str(image).endswith(".webp"):
            problems.append(f"{label}: file gambar hilang / bukan .webp.")
        else:
            used.add(image)
            valid, w, h, img_animated = webp_info(img)
            if not valid:
                problems.append(f"{label}: gambar bukan WebP yang valid.")
            elif (w, h) != (512, 512):
                problems.append(f"{label}: ukuran harus 512x512 (sekarang {w}x{h}).")
            elif img_animated != animated:
                problems.append(f"{label}: gambar "
                                + ("diam di pack bergerak." if animated
                                   else "bergerak di pack diam."))
            if animated and img_animated:
                frames, dur, min_ms = animated_info(img)
                if frames < 2:
                    problems.append(f"{label}: animasi hanya {frames} frame.")
                elif dur > ANIMATED_MAX_MS:
                    problems.append(f"{label}: animasi lebih dari 10 detik.")
                elif min_ms < 8:
                    problems.append(f"{label}: ada frame di bawah 8 ms.")
            limit = ANIMATED_MAX if animated else STATIC_MAX
            if len(img) > limit:
                problems.append(f"{label}: gambar terlalu besar "
                                f"({len(img) // 1024} KB, maks {limit // 1024} KB).")
        snd = None
        if sound is not None:
            sound_count += 1
            snd = inner.get(sound) if isinstance(sound, str) else None
            if not isinstance(sound, str) or not (
                    sound.endswith(".opus") or sound.endswith(".m4a")):
                problems.append(f"{label}: nama file suara tidak didukung.")
            elif not snd:
                problems.append(f"{label}: file suara hilang.")
            else:
                used.add(sound)
                if len(snd) > SOUND_MAX:
                    problems.append(f"{label}: suara terlalu besar (>256 KB).")
                elif sound.endswith(".opus"):
                    if not is_ogg_opus(snd):
                        problems.append(f"{label}: suara bukan Opus/Ogg valid.")
                    elif not ogg_granule_continuous(snd):
                        problems.append(f"{label}: granule suara bercelah "
                                        "(WhatsApp menolak).")
                    else:
                        dur = ogg_duration_ms(snd)
                        if dur <= 0:
                            problems.append(f"{label}: durasi suara tidak terbaca.")
                        elif dur > SOUND_MAX_MS:
                            problems.append(f"{label}: suara lebih dari 10 detik.")
        emoji = str(s.get("emoji") or "😀")
        text = str(s.get("text") or "")
        clean_stickers.append({
            "image_bytes": img, "sound_bytes": snd,
            "sound_ext": ".opus" if sound and str(sound).endswith(".opus") else ".m4a",
            "emoji": emoji if 0 < len(emoji) <= 8 else "😀",
            "text": text[:60], "textWhite": bool(s.get("textWhite", True)),
            "soundMs": s.get("soundMs") if isinstance(s.get("soundMs"), int) else -1,
        })
    extra = set(inner) - used
    # file dasar edit (dasar_*.webp) ditoleransi tapi tidak diterbitkan
    extra = {n for n in extra if not n.startswith("dasar_")}
    if extra:
        problems.append(f"File asing di pack.zip: {sorted(extra)}.")
    if meta.get("soundCount") != sound_count:
        problems.append("Jumlah bersuara metadata tidak sama dengan isi pack.")
    if problems:
        return problems, None
    return [], {
        "pack_name": pack_name, "creator": creator, "category": category,
        "animated": animated, "stickers": clean_stickers, "tray": tray,
        "sound_count": sound_count, "app_version": str(meta.get("appVersion") or ""),
    }


# ---------- tambah ke katalog ----------

def slugify(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return (slug[:48].strip("-") or "pack")


def write_b64(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = base64.b64encode(data).decode()
    lines = [encoded[i:i + 76] for i in range(0, len(encoded), 76)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_catalog_pack(sub, pack_id):
    """ZIP pack ternormalisasi: nama file bersih + catalogId + creator."""
    stickers_meta, files = [], {}
    for i, s in enumerate(sub["stickers"], 1):
        image = f"stiker_{i:02d}.webp"
        files[image] = s["image_bytes"]
        sound = None
        if s["sound_bytes"]:
            sound = f"suara_{i:02d}{s['sound_ext']}"
            files[sound] = s["sound_bytes"]
        stickers_meta.append({
            "image": image, "sound": sound, "emoji": s["emoji"],
            "text": s["text"], "textWhite": s["textWhite"],
            "soundMs": s["soundMs"],
        })
    meta = {"app": "LexStiker", "format": 1, "name": sub["pack_name"],
            "animated": sub["animated"], "catalogId": pack_id,
            "creator": sub["creator"], "stickers": stickers_meta}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("pack.json", json.dumps(meta, ensure_ascii=False))
        for name in sorted(files):
            zf.writestr(name, files[name])
        zf.writestr("tray.png", sub["tray"])
    return buf.getvalue(), stickers_meta


def add_to_catalog(sub, root=ROOT, pack_id=None, replace=False):
    catalog_path = root / "catalog.json"
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    existing = {p["id"] for p in catalog["packs"]}
    if pack_id is None:
        base = slugify(sub["pack_name"])
        pack_id, n = base, 2
        while pack_id in existing:
            pack_id = f"{base}-{n}"
            n += 1
    elif not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", pack_id):
        raise SystemExit(f"id katalog tidak valid: {pack_id!r}")
    elif pack_id in existing and not replace:
        raise SystemExit(f"id {pack_id} sudah ada di katalog "
                         "(pakai --replace bila memang mengganti isi).")
    zip_bytes, stickers_meta = build_catalog_pack(sub, pack_id)
    if len(zip_bytes) > MAX_SUBMISSION:
        raise SystemExit("Pack hasil normalisasi >16 MB, ditolak.")
    write_b64(root / "packs" / f"{pack_id}.zip.b64", zip_bytes)
    previews, preview_sounds = [], []
    for i, s in enumerate(sub["stickers"], 1):
        prev = f"previews/{pack_id}/stiker_{i:02d}.webp.b64"
        write_b64(root / prev, s["image_bytes"])
        previews.append(prev)
        if s["sound_bytes"] and s["sound_ext"] == ".opus":
            snd = f"previews/{pack_id}/suara_{i:02d}.opus.b64"
            write_b64(root / snd, s["sound_bytes"])
            preview_sounds.append(snd)
        else:
            preview_sounds.append(None)
    entry = {
        "id": pack_id, "name": sub["pack_name"], "creator": sub["creator"],
        "category": sub["category"],
        "description": f"Pack buatan pengguna oleh {sub['creator']}.",
        "animated": sub["animated"], "stickerCount": len(sub["stickers"]),
        "soundCount": sub["sound_count"], "sizeBytes": len(zip_bytes),
        "zip": f"packs/{pack_id}.zip.b64",
        "previews": previews, "previewSounds": preview_sounds,
    }
    catalog["packs"] = [p for p in catalog["packs"] if p["id"] != pack_id]
    catalog["packs"].append(entry)
    catalog_path.write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return entry


# ---------- self-test (contoh buatan test, TIDAK ke katalog live) ----------

def self_test():
    # Pakai pack katalog asli sebagai bahan pack valid, bungkus jadi
    # kiriman contoh di folder sementara; katalog live tidak disentuh.
    sample_b64 = ROOT / "packs" / "malam-kota.zip.b64"
    pack_zip = base64.b64decode(sample_b64.read_text())
    pack = json.loads(zipfile.ZipFile(io.BytesIO(pack_zip)).read("pack.json"))
    meta = {"app": "LexStiker", "submissionFormat": 1,
            "packName": pack["name"], "creator": "Penguji",
            "category": "Meme", "animated": pack["animated"],
            "stickerCount": len(pack["stickers"]),
            "soundCount": sum(1 for s in pack["stickers"] if s["sound"]),
            "rightsConfirmed": True, "appVersion": "0.1.18",
            "submittedAtMs": 0}

    def submission(meta_over=None, pack_bytes=None):
        m = dict(meta, **(meta_over or {}))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("pack.zip", pack_bytes if pack_bytes is not None else pack_zip)
            zf.writestr("metadata.json", json.dumps(m, ensure_ascii=False))
        return buf.getvalue()

    checks = []
    problems, sub = validate_submission(submission())
    checks.append(("kiriman valid diterima", not problems and sub is not None))
    for label, over in [("tanpa pernyataan hak ditolak",
                         {"rightsConfirmed": False}),
                        ("kategori asing ditolak", {"category": "Acak"}),
                        ("kreator kosong ditolak", {"creator": " "}),
                        ("jumlah stiker bohong ditolak", {"stickerCount": 99})]:
        problems, sub = validate_submission(submission(over))
        checks.append((label, bool(problems) and sub is None))
    # pack 2 stiker ditolak
    inner = zipfile.ZipFile(io.BytesIO(pack_zip))
    small_pack = dict(pack, stickers=pack["stickers"][:2])
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("pack.json", json.dumps(small_pack, ensure_ascii=False))
        for name in inner.namelist():
            if name != "pack.json":
                zf.writestr(name, inner.read(name))
    problems, sub = validate_submission(submission(
        {"stickerCount": 2,
         "soundCount": sum(1 for s in small_pack["stickers"] if s["sound"])},
        buf.getvalue()))
    checks.append(("pack 2 stiker ditolak",
                   any("3-30" in p for p in problems) and sub is None))
    # traversal ditolak
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("../jahat.txt", "x")
        zf.writestr("metadata.json", "{}")
    problems, sub = validate_submission(buf.getvalue())
    checks.append(("path traversal ditolak", bool(problems) and sub is None))
    # tambah ke katalog sementara (bukan live)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "catalog.json").write_text(json.dumps(
            {"app": "LexStiker", "format": 2, "packs": []}))
        problems, sub = validate_submission(submission())
        entry = add_to_catalog(sub, root=root)
        catalog = json.loads((root / "catalog.json").read_text())
        decoded = base64.b64decode(
            (root / entry["zip"]).read_text())
        checks.append(("tambah ke katalog sementara + creator + ukuran cocok",
                       catalog["packs"][0]["creator"] == "Penguji"
                       and len(decoded) == entry["sizeBytes"]
                       and (root / entry["previews"][0]).exists()
                       and (root / entry["previewSounds"][0]).exists()))
    failed = 0
    for label, ok in checks:
        print(("OK   " if ok else "FAIL ") + label)
        failed += 0 if ok else 1
    print(f"terima_pack self-test: {len(checks) - failed}/{len(checks)}")
    return 1 if failed else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("kiriman", nargs="?", help="ZIP pengiriman dari Supabase/email")
    ap.add_argument("--check", action="store_true",
                    help="validasi saja, jangan ubah katalog")
    ap.add_argument("--id", help="id katalog manual (default dari nama pack)")
    ap.add_argument("--replace", action="store_true",
                    help="ganti entri katalog dengan id yang sama")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()
    if not args.kiriman:
        ap.error("beri file ZIP pengiriman, atau --self-test")
    data = Path(args.kiriman).read_bytes()
    problems, sub = validate_submission(data)
    if problems:
        print("DITOLAK, pack tidak masuk katalog:")
        for p in problems:
            print(f"  • {p}")
        return 1
    print(f"Valid: \"{sub['pack_name']}\" oleh {sub['creator']} "
          f"({sub['category']}, {len(sub['stickers'])} stiker, "
          f"{sub['sound_count']} bersuara, "
          f"{'bergerak' if sub['animated'] else 'diam'}).")
    print("Pengingat review manual: periksa isi gambar/suara, hak cipta, "
          "dan konten sebelum push. Script hanya memvalidasi format.")
    if args.check:
        print("--check: katalog tidak diubah.")
        return 0
    entry = add_to_catalog(sub, pack_id=args.id, replace=args.replace)
    print(f"Masuk katalog lokal sebagai id {entry['id']} "
          f"({entry['sizeBytes']} byte). Berikutnya: push file teks "
          "catalog.json + packs/ + previews/ ke repo katalog.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
