#!/usr/bin/env python3
"""Generator katalog awal LexStiker: pack ORIGINAL buatan sendiri.

Semua gambar digambar prosedural (geometri monokrom perak di hitam +
aksen violet, gaya Set B keluarga Lex) dan semua suara nada sintetis
original — tidak ada karakter/merek/karya orang lain.

Output (SEMUA file teks UTF-8, siap di-push ke repo GitHub
lexxanx34/lexstiker-catalog lewat jalur yang hanya menerima teks):
  ~/workspace/lexstiker-catalog/catalog.json
  ~/workspace/lexstiker-catalog/packs/<id>.zip.b64
      base64 ZIP format impor LexStiker, dibungkus 76 char/baris
  ~/workspace/lexstiker-catalog/previews/<id>/stiker_*.webp.b64
  ~/workspace/lexstiker-catalog/previews/<id>/suara_*.opus.b64
Aplikasi men-decode .b64 dengan batas ukuran ketat sebelum/sesudah
decode. Tidak ada lagi salinan katalog di assets aplikasi.

Jalankan: python3 tools/generate_catalog.py
Butuh: Pillow + ffmpeg (libopus).
"""
import base64
import io
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import wave
import zipfile

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
S = 512
SILVER = (217, 218, 222)
WHITE = (245, 245, 247)
GRAY = (142, 142, 150)
DARK = (10, 10, 12)
VIOLET = (124, 58, 237)


def font(size):
    return ImageFont.truetype(FONT, size)


def base_canvas():
    img = Image.new("RGB", (S, S), (5, 5, 6))
    d = ImageDraw.Draw(img)
    for y in range(S):
        t = y / S
        r = int(23 * (1 - t) + 0 * t)
        g = int(24 * (1 - t) + 0 * t)
        b = int(29 * (1 - t) + 2 * t)
        d.line([(0, y), (S, y)], fill=(r, g, b))
    # bintang kecil tetap (deterministik)
    for (x, y, r) in [(60, 70, 7), (150, 42, 5), (305, 58, 6), (425, 48, 5),
                      (468, 122, 6), (212, 108, 4), (92, 162, 4), (452, 210, 4)]:
        star(d, x, y, r, WHITE)
    return img


def star(d, cx, cy, r, fill):
    pts = []
    for i in range(8):
        ang = math.pi / 2 + i * math.pi / 4
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(ang), cy - rad * math.sin(ang)))
    d.polygon(pts, fill=fill)


def skyline(d, base_y=400):
    buildings = [(30, 250, 90), (105, 190, 70), (165, 285, 95), (250, 215, 75),
                 (315, 300, 85), (392, 235, 65), (448, 290, 60)]
    for (x, top, w) in buildings:
        d.rectangle([x, top, x + w, base_y], fill=(28, 29, 35))
        d.rectangle([x, top, x + w, top + 4], fill=GRAY)
        for wy in range(top + 22, base_y - 18, 34):
            for wx in range(x + 12, x + w - 14, 26):
                if (wx * 7 + wy * 13) % 5 in (0, 1):
                    d.rectangle([wx, wy, wx + 10, wy + 13], fill=(235, 232, 210))
    d.rectangle([0, base_y, S, base_y + 6], fill=SILVER)


def moon(d, cx=256, cy=215, r=105, shift=52):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE)
    d.ellipse([cx - r + shift, cy - r - 30, cx + r + shift, cy + r - 30],
              fill=(8, 8, 10))


def bars(d, heights=(90, 150, 90), cy=225):
    xs = [176, 240, 304]
    for i, (x, h) in enumerate(zip(xs, heights)):
        color = VIOLET if i == 1 else WHITE
        d.rounded_rectangle([x, cy - h // 2, x + 34, cy + h // 2], 17, fill=color)


def bubble(d, cx=256, cy=215):
    d.rounded_rectangle([cx - 150, cy - 95, cx + 150, cy + 80], 42, fill=WHITE)
    d.polygon([(cx - 70, cy + 74), (cx - 95, cy + 140), (cx - 5, cy + 80)], fill=WHITE)
    for i, x in enumerate([cx - 72, cx, cx + 72]):
        d.ellipse([x - 17, cy - 24, x + 17, cy + 10],
                  fill=VIOLET if i == 1 else DARK)


def sun(d, cx=256, cy=250, r=82):
    for i in range(12):
        ang = i * math.pi / 6
        x1, y1 = cx + (r + 22) * math.cos(ang), cy + (r + 22) * math.sin(ang)
        x2, y2 = cx + (r + 58) * math.cos(ang), cy + (r + 58) * math.sin(ang)
        d.line([(x1, y1), (x2, y2)], fill=SILVER, width=13)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE)
    d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=VIOLET)


def check(d, cx=256, cy=225, scale=1.0):
    d.ellipse([cx - 118, cy - 118, cx + 118, cy + 118], outline=SILVER, width=14)
    pts = [(cx - 62 * scale, cy + 2), (cx - 18 * scale, cy + 48 * scale),
           (cx + 68 * scale, cy - 52 * scale)]
    d.line(pts, fill=VIOLET, width=30, joint="curve")


def arrow_up(d, cx=256, cy=225):
    d.polygon([(cx, cy - 125), (cx + 88, cy - 25), (cx + 38, cy - 25),
               (cx + 38, cy + 115), (cx - 38, cy + 115), (cx - 38, cy - 25),
               (cx - 88, cy - 25)], fill=WHITE)
    d.rectangle([cx - 38, cy + 78, cx + 38, cy + 115], fill=VIOLET)


def heart(d, cx=256, cy=225, r=105):
    d.ellipse([cx - r, cy - r * 0.72, cx, cy + r * 0.28], fill=WHITE)
    d.ellipse([cx, cy - r * 0.72, cx + r, cy + r * 0.28], fill=WHITE)
    d.polygon([(cx - r * 0.94, cy - r * 0.05), (cx + r * 0.94, cy - r * 0.05),
               (cx, cy + r * 1.05)], fill=WHITE)
    star(d, cx + 58, cy - 58, 20, VIOLET)


def coffee(d, cx=256, cy=240):
    d.rounded_rectangle([cx - 105, cy - 70, cx + 85, cy + 95], 26, fill=WHITE)
    d.arc([cx + 55, cy - 48, cx + 150, cy + 62], -70, 70, fill=WHITE, width=24)
    d.rectangle([cx - 105, cy - 70, cx + 85, cy - 34], fill=VIOLET)
    for x in (cx - 55, cx - 5, cx + 45):
        pts = [(x + 16 * math.sin(t / 22.0), cy - 105 - t) for t in range(0, 80, 6)]
        d.line(pts, fill=GRAY, width=11)


def signal(d, cx=256, cy=300, lost=False):
    heights = [42, 82, 122, 162]
    for i, h in enumerate(heights):
        x = cx - 128 + i * 68
        color = GRAY if lost and i >= 2 else (VIOLET if i == 3 else WHITE)
        d.rounded_rectangle([x, cy - h, x + 42, cy], 10, fill=color)
    if lost:
        d.line([(cx - 130, cy - 185), (cx + 140, cy + 25)], fill=VIOLET, width=20)


def battery(d, cx=256, cy=225, level=0.18):
    d.rounded_rectangle([cx - 155, cy - 72, cx + 125, cy + 72], 30,
                        outline=WHITE, width=16)
    d.rounded_rectangle([cx + 138, cy - 34, cx + 168, cy + 34], 12, fill=WHITE)
    w = int(248 * level)
    d.rounded_rectangle([cx - 139, cy - 56, cx - 139 + w, cy + 56], 18, fill=VIOLET)


def big_glyph(d, text, cy=225, size=190, color=WHITE):
    f = font(size)
    bbox = d.textbbox((0, 0), text, font=f)
    w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((S - w) / 2 - bbox[0], cy - h / 2 - bbox[1]), text, font=f, fill=color)


def draw_motif(d, motif):
    if motif == "moon":
        moon(d); skyline(d)
    elif motif == "skyline":
        skyline(d); moon(d, 428, 92, 36, 18)
    elif motif == "star":
        star(d, 256, 225, 132, SILVER); star(d, 356, 128, 26, VIOLET)
    elif motif == "bars":
        bars(d)
    elif motif == "bubble":
        bubble(d)
    elif motif == "sun":
        sun(d)
    elif motif == "check":
        check(d)
    elif motif == "arrow":
        arrow_up(d)
    elif motif == "heart":
        heart(d)
    elif motif == "coffee":
        coffee(d)
    elif motif == "signal":
        signal(d)
    elif motif == "signal_lost":
        signal(d, lost=True)
    elif motif == "battery":
        battery(d)
    elif motif == "zzz":
        big_glyph(d, "Zzz", size=150)
        star(d, 392, 128, 22, VIOLET)
    elif motif == "question":
        big_glyph(d, "?", size=230)
        d.ellipse([238, 348, 274, 384], fill=VIOLET)
    elif motif == "exclaim":
        big_glyph(d, "!", size=230)
        d.ellipse([238, 348, 274, 384], fill=VIOLET)
    elif motif == "wave":
        for row, color in enumerate([GRAY, WHITE, VIOLET]):
            pts = [(60 + x, 190 + row * 62 + 30 * math.sin(x / 58.0 + row))
                   for x in range(0, 393, 8)]
            d.line(pts, fill=color, width=17)
    elif motif == "target":
        for r, color in [(128, GRAY), (94, WHITE), (58, GRAY)]:
            d.ellipse([256 - r, 225 - r, 256 + r, 225 + r], outline=color, width=17)
        d.ellipse([232, 201, 280, 249], fill=VIOLET)
    elif motif == "steps":
        for i in range(4):
            x, y = 96 + i * 84, 330 - i * 62
            d.rounded_rectangle([x, y, x + 76, y + 30], 12,
                                fill=VIOLET if i == 3 else WHITE)
        star(d, 420, 92, 24, VIOLET)
    elif motif == "clock":
        d.ellipse([138, 107, 374, 343], outline=WHITE, width=18)
        d.line([(256, 225), (256, 148)], fill=WHITE, width=20)
        d.line([(256, 225), (316, 258)], fill=VIOLET, width=20)
        d.ellipse([240, 209, 272, 241], fill=VIOLET)
    else:
        raise ValueError("motif tidak dikenal: " + motif)


def sticker_image(motif, text):
    img = base_canvas()
    d = ImageDraw.Draw(img)
    draw_motif(d, motif)
    # teks bawah bold outline (gaya sama editor LexStiker)
    size = 66
    while size > 26:
        f = font(size)
        if d.textlength(text, font=f) <= 452:
            break
        size -= 4
    f = font(size)
    bbox = d.textbbox((0, 0), text, font=f)
    w = bbox[2] - bbox[0]
    x, y = (S - w) / 2 - bbox[0], S - 96 - bbox[1]
    d.text((x, y), text, font=f, fill=WHITE,
           stroke_width=max(6, size // 7), stroke_fill=DARK)
    return img


def animated_frames(motif, text, frames=24):
    out = []
    for i in range(frames):
        t = i / frames
        img = base_canvas()
        d = ImageDraw.Draw(img)
        if motif == "bounce_star":
            cy = 225 - int(62 * abs(math.sin(t * math.pi)))
            star(d, 256, cy, 118, SILVER)
            star(d, 368, cy - 84, 24, VIOLET)
            d.ellipse([176, 356, 336, 380], fill=(40, 41, 48))
        elif motif == "pulse_bars":
            hs = [int(96 + 62 * math.sin(t * 2 * math.pi + k * 2.1)) for k in range(3)]
            bars(d, tuple(hs))
        elif motif == "eclipse":
            shift = int(18 + 74 * (0.5 - 0.5 * math.cos(t * 2 * math.pi)))
            moon(d, shift=shift)
            skyline(d)
        elif motif == "wave_move":
            for row, color in enumerate([GRAY, WHITE, VIOLET]):
                pts = [(60 + x, 190 + row * 62 +
                        30 * math.sin(x / 58.0 + row + t * 2 * math.pi))
                       for x in range(0, 393, 8)]
                d.line(pts, fill=color, width=17)
        else:
            raise ValueError(motif)
        size = 66
        while size > 26 and d.textlength(text, font=font(size)) > 452:
            size -= 4
        f = font(size)
        bbox = d.textbbox((0, 0), text, font=f)
        d.text(((S - (bbox[2] - bbox[0])) / 2 - bbox[0], S - 96 - bbox[1]),
               text, font=f, fill=WHITE,
               stroke_width=max(6, size // 7), stroke_fill=DARK)
        out.append(img)
    return out


def synth_wav(notes, path):
    """notes: [(freq_hz, detik)] nada sintetis original, envelope halus."""
    rate = 48000
    frames = bytearray()
    for freq, dur in notes:
        n = int(rate * dur)
        for i in range(n):
            t = i / rate
            env = min(1.0, i / (rate * 0.012)) * max(0.0, 1.0 - i / n) ** 0.55
            v = (math.sin(2 * math.pi * freq * t)
                 + 0.28 * math.sin(4 * math.pi * freq * t)) / 1.28
            frames += struct.pack("<h", int(32767 * 0.62 * env * v))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(bytes(frames))
    return int(sum(d for _, d in notes) * 1000)


def encode_opus(wav_path, opus_path):
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", wav_path, "-ac", "1",
         "-ar", "48000", "-c:a", "libopus", "-b:a", "32k",
         "-application", "audio", "-map_metadata", "-1", opus_path],
        check=True)


def write_b64(path, data):
    """Tulis bytes sebagai teks base64 dibungkus 76 char/baris + newline akhir."""
    text = base64.encodebytes(data).decode("ascii")  # 76 char/baris
    with open(path, "w", encoding="ascii", newline="\n") as f:
        f.write(text)
    return len(text)


# (motif, teks, emoji, nada suara atau None)
PACKS = [
    {
        "id": "malam-kota", "name": "Malam Kota", "category": "Malam",
        "description": "Bulan, skyline, dan bintang monokrom buat obrolan malam. "
                       "Sebagian stiker bersuara nada lembut.",
        "animated": False,
        "stickers": [
            ("moon", "malam", "🌙", [(880, 0.35), (1318.5, 0.55)]),
            ("skyline", "in city", "🏙️", [(659.3, 0.3), (880, 0.5)]),
            ("star", "bersinar", "✨", [(1568, 0.3), (2093, 0.5)]),
            ("bars", "tenang", "🎧", [(523.3, 0.45), (659.3, 0.55)]),
            ("zzz", "ngantuk", "😴", [(440, 0.5), (349.2, 0.7)]),
            ("clock", "pulang dulu", "🕙", [(784, 0.3), (587.3, 0.55)]),
        ],
    },
    {
        "id": "halo-lex", "name": "Halo Lex", "category": "Sapaan",
        "description": "Sapaan singkat monokrom: halo, makasih, sampai jumpa. "
                       "Bersuara nada cerah.",
        "animated": False,
        "stickers": [
            ("bubble", "halo", "👋", [(523.3, 0.22), (659.3, 0.22), (784, 0.45)]),
            ("bars", "tes suara", "🔊", [(1174.7, 0.14), (1174.7, 0.2)]),
            ("heart", "makasih", "💛", [(784, 0.35), (1046.5, 0.55)]),
            ("sun", "pagi!", "☀️", [(659.3, 0.25), (880, 0.45)]),
            ("check", "siap", "👍", [(880, 0.2), (1318.5, 0.4)]),
            ("star", "sampai jumpa", "✨", [(1046.5, 0.3), (784, 0.55)]),
        ],
    },
    {
        "id": "reaksi-monokrom", "name": "Reaksi Monokrom", "category": "Reaksi",
        "description": "Reaksi chat sehari-hari, tegas hitam-perak-violet. "
                       "Ketuk di WhatsApp buat dengar suaranya.",
        "animated": False,
        "stickers": [
            ("bubble", "wkwk", "😂", [(988, 0.12), (784, 0.12), (988, 0.12), (784, 0.2)]),
            ("arrow", "gas!", "🔥", [(523.3, 0.18), (784, 0.18), (1046.5, 0.4)]),
            ("check", "mantap", "😎", [(659.3, 0.25), (988, 0.45)]),
            ("question", "eh?", "🤔", [(784, 0.3), (1174.7, 0.45)]),
            ("exclaim", "kaget", "😲", [(1568, 0.16), (2093, 0.35)]),
            ("target", "setuju", "🎯", [(880, 0.3), (880, 0.45)]),
            ("wave", "santai", "🌊", [(587.3, 0.5), (739.99, 0.6)]),
            ("heart", "oke banget", "🥰", [(880, 0.3), (1108.7, 0.5)]),
        ],
    },
    {
        "id": "semangat-pagi", "name": "Semangat Pagi", "category": "Semangat",
        "description": "Buat mulai hari dan lanjut kerja: semangat, fokus, bisa. "
                       "Nada naik yang membangkitkan.",
        "animated": False,
        "stickers": [
            ("sun", "semangat", "☀️", [(523.3, 0.22), (659.3, 0.22), (784, 0.5)]),
            ("arrow", "bisa!", "💪", [(659.3, 0.2), (988, 0.45)]),
            ("target", "fokus", "🎯", [(880, 0.55)]),
            ("steps", "lanjut", "👣", [(587.3, 0.2), (739.99, 0.2), (880, 0.45)]),
            ("coffee", "ngopi dulu", "☕", [(493.9, 0.35), (659.3, 0.5)]),
            ("star", "hari baru", "✨", [(1046.5, 0.3), (1568, 0.55)]),
        ],
    },
    {
        "id": "lucu-aman", "name": "Lucu Aman", "category": "Lucu",
        "description": "Lelucon ringan yang aman buat semua grup: laper, sinyal "
                       "hilang, baterai tipis.",
        "animated": False,
        "stickers": [
            ("coffee", "laper", "🍽️", [(392, 0.3), (329.6, 0.5)]),
            ("signal_lost", "sinyal hilang", "📶", [(880, 0.18), (659.3, 0.18), (440, 0.4)]),
            ("battery", "baterai tipis", "🔋", [(1174.7, 0.14), (1174.7, 0.14), (1174.7, 0.3)]),
            ("clock", "loading…", "⏳", [(659.3, 0.22), (659.3, 0.22), (659.3, 0.4)]),
            ("zzz", "tidur dulu", "😴", [(349.2, 0.55), (261.6, 0.75)]),
            ("question", "dompet mana?", "👀", [(784, 0.25), (587.3, 0.45)]),
        ],
    },
    {
        "id": "bergerak-violet", "name": "Bergerak Violet", "category": "Bergerak",
        "description": "Stiker bergerak monokrom-violet: bintang memantul, bar "
                       "suara berdenyut, gerhana bulan. Bersuara.",
        "animated": True,
        "stickers": [
            ("bounce_star", "yeay", "⭐", [(880, 0.2), (1318.5, 0.4)]),
            ("pulse_bars", "dengar", "🎧", [(523.3, 0.3), (784, 0.3), (1046.5, 0.45)]),
            ("eclipse", "gerhana", "🌙", [(440, 0.5), (659.3, 0.6)]),
            ("wave_move", "mengalir", "🌊", [(587.3, 0.45), (880, 0.55)]),
        ],
    },
]


def webp_bytes(img, max_bytes):
    # Grafis datar: lossless sering lebih kecil + tajam; ambil yang terkecil.
    candidates = []
    buf = io.BytesIO()
    img.save(buf, "WEBP", lossless=True, method=6)
    candidates.append(buf.getvalue())
    for q in (80, 64, 48, 32):
        buf = io.BytesIO()
        img.save(buf, "WEBP", quality=q, method=6)
        candidates.append(buf.getvalue())
    ok = [c for c in candidates if len(c) <= max_bytes]
    if not ok:
        raise SystemExit("webp tetap > %d byte" % max_bytes)
    return min(ok, key=len)


def animated_webp_bytes(frames, max_bytes):
    # Grafis datar monokrom: lossless jauh lebih kecil daripada lossy
    # (terukur ~20-26KB vs ~51-85KB per stiker) dan tetap tajam.
    buf = io.BytesIO()
    frames[0].save(buf, "WEBP", save_all=True, append_images=frames[1:],
                   duration=40, loop=0, lossless=True, method=6)
    data = buf.getvalue()
    if len(data) <= max_bytes:
        return data
    for q in (70, 56, 42, 30):
        buf = io.BytesIO()
        frames[0].save(buf, "WEBP", save_all=True, append_images=frames[1:],
                       duration=40, loop=0, quality=q, method=6)
        data = buf.getvalue()
        if len(data) <= max_bytes:
            return data
    raise SystemExit("animated webp tetap > %d byte" % max_bytes)


def main():
    tmp = os.path.join(ROOT, ".tmp-gen")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    catalog = {"app": "LexStiker", "format": 2, "packs": []}
    for pack in PACKS:
        pid = pack["id"]
        preview_dir = os.path.join(ROOT, "previews", pid)
        shutil.rmtree(preview_dir, ignore_errors=True)
        os.makedirs(preview_dir)
        entries = {}          # nama di ZIP -> bytes
        meta_stickers = []
        previews, preview_sounds = [], []
        sound_count = 0
        first_img = None
        for i, (motif, text, emoji, notes) in enumerate(pack["stickers"], 1):
            if pack["animated"]:
                frames = animated_frames(motif, text)
                img_bytes = animated_webp_bytes(frames, 500 * 1024)
                first_img = first_img or frames[0]
            else:
                img = sticker_image(motif, text)
                img_bytes = webp_bytes(img, 100 * 1024)
                first_img = first_img or img
            image_name = "stiker_%02d.webp" % i
            entries[image_name] = img_bytes
            write_b64(os.path.join(preview_dir, image_name + ".b64"), img_bytes)
            previews.append("previews/%s/%s.b64" % (pid, image_name))
            sound_name, sound_ms = None, -1
            if notes:
                wav = os.path.join(tmp, "%s_%02d.wav" % (pid, i))
                sound_ms = synth_wav(notes, wav)
                sound_name = "suara_%02d.opus" % i
                opus_path = os.path.join(tmp, "%s_%02d.opus" % (pid, i))
                encode_opus(wav, opus_path)
                with open(opus_path, "rb") as f:
                    entries[sound_name] = f.read()
                if len(entries[sound_name]) > 256 * 1024:
                    raise SystemExit("suara >256KB: " + sound_name)
                write_b64(os.path.join(preview_dir, sound_name + ".b64"),
                          entries[sound_name])
                preview_sounds.append("previews/%s/%s.b64" % (pid, sound_name))
                sound_count += 1
            else:
                preview_sounds.append(None)
            meta_stickers.append({
                "image": image_name, "sound": sound_name, "emoji": emoji,
                "text": text, "textWhite": True, "soundMs": sound_ms,
            })
        tray = Image.new("RGB", (96, 96), (0, 0, 0))
        tray.paste(first_img.resize((88, 88), Image.LANCZOS), (4, 4))
        buf = io.BytesIO()
        tray.save(buf, "PNG", optimize=True)
        if len(buf.getvalue()) > 50 * 1024:
            raise SystemExit("tray >50KB: " + pid)
        entries["tray.png"] = buf.getvalue()
        meta = {"app": "LexStiker", "format": 1, "name": pack["name"],
                "animated": pack["animated"], "catalogId": pid,
                "stickers": meta_stickers}
        entries["pack.json"] = json.dumps(meta, ensure_ascii=False).encode("utf-8")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for name in sorted(entries):
                info = zipfile.ZipInfo(name, date_time=(2026, 12, 31, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, entries[name])
        zip_bytes = buf.getvalue()
        os.makedirs(os.path.join(ROOT, "packs"), exist_ok=True)
        write_b64(os.path.join(ROOT, "packs", pid + ".zip.b64"), zip_bytes)
        size = len(zip_bytes)  # ukuran ZIP hasil decode (dicek aplikasi)
        catalog["packs"].append({
            "id": pid, "name": pack["name"], "category": pack["category"],
            "description": pack["description"], "animated": pack["animated"],
            "stickerCount": len(pack["stickers"]), "soundCount": sound_count,
            "sizeBytes": size, "zip": "packs/%s.zip.b64" % pid,
            "previews": previews, "previewSounds": preview_sounds,
        })
        print("%-18s %d stiker, %d bersuara, zip %d byte"
              % (pid, len(pack["stickers"]), sound_count, size))
    with open(os.path.join(ROOT, "catalog.json"), "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)
        f.write("\n")
    shutil.rmtree(tmp, ignore_errors=True)
    total = sum(p["sizeBytes"] for p in catalog["packs"])
    print("catalog.json: %d pack, total zip %d byte" % (len(catalog["packs"]), total))


if __name__ == "__main__":
    main()
