#!/usr/bin/env python3
"""Tambahkan kata kunci pencarian (v0.2.6) ke catalog.json.

Kata kunci = sinonim/istilah meme Indonesia + frasa chat umum +
teks stiker yang dikenal dari deskripsi, supaya pencarian di
aplikasi mendekati tujuan pengguna ("lau sape" dll) walau frasa
itu tidak ada di nama pack. Isi stiker tidak diubah sama sekali;
hanya field "keywords" per pack yang ditambah/diperbarui.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG = os.path.join(HERE, "..", "catalog.json")

CATEGORY_TAGS = {
    "Meme": "meme anomali plenger receh viral fyp kata teks chat "
            "lu siapa lau sape siapa kamu ngakak ketawa lucu",
    "Reaksi": "reaksi reaction ekspresi muka chat lu siapa lau sape "
              "siapa kamu ngambek kesel marah sedih",
    "Lucu": "lucu gemas imut cute ngakak ketawa receh",
    "Cinta": "bucin cinta sayang pacar gebetan love romantis ayang "
             "kangen rindu salting malu",
    "Sapaan": "sapaan halo hai hello salam terima kasih makasih "
              "semangat pagi",
    "Ulang Tahun": "ulang tahun birthday hbd ultah kue cake lilin "
                   "selamat",
    "Malam": "malam night bulan bintang tidur",
    "Semangat": "semangat motivasi pagi kerja fokus bisa gas",
    "Bergerak": "bergerak gif animasi gerak",
    "Gaming": "gaming game main mabar",
    "Lainnya": "stiker sticker",
}

# Sinonim per kata nama pack yang sering dicari dengan kata lain.
WORD_TAGS = {
    "kucing": "cat oyen meong kitty mpus",
    "anjing": "dog doge guguk",
    "hamster": "tikus cute",
    "monyet": "monkey kera",
    "singa": "lion",
    "capybara": "kapibara",
    "cicak": "tokek hijau",
    "kelinci": "bunny rabbit",
    "bunga": "flower mawar",
    "peluk": "hug hugging",
    "hug": "peluk",
    "emoji": "emot emoticon smiley",
    "emot": "emoji",
    "natal": "christmas merry santa pohon",
    "christmas": "natal merry",
    "imlek": "lunar gong angpao sincia",
    "lunar": "imlek",
    "makanan": "makan laper lapar food snack jajan",
    "snack": "makanan jajan",
    "cake": "kue ulang tahun birthday",
    "birthday": "ulang tahun hbd ultah",
    "boneka": "plush teddy squishy",
    "squishy": "boneka",
    "pink": "merah muda",
    "hitam": "black gelap",
    "black": "hitam",
    "putih": "white",
    "white": "putih",
    "biru": "blue",
    "blue": "biru",
    "kuning": "yellow",
    "yellow": "kuning",
    "coklat": "brown cokelat",
    "brown": "coklat",
    "laut": "sea pantai ocean ombak ikan",
    "pita": "ribbon coquette",
    "ribbon": "pita",
    "hati": "heart love",
    "marah": "ngambek kesel sewot emosi bete",
    "ngambek": "marah kesel cuek jutek",
    "sedih": "nangis galau gamon patah hati sad",
    "gamon": "galau sedih patah hati gagal move on",
    "kangen": "rindu miss",
    "salting": "malu gugup blushing",
    "bucin": "cinta sayang pacar gebetan",
    "viral": "fyp trending tiktok",
    "tiktok": "viral fyp",
    "aesthetic": "estetik aestetik",
    "skena": "outfit fashion gaya",
    "outfit": "skena fashion",
    "pantun": "puisi sajak",
    "keluarga": "family hari raya lebaran",
    "virtual": "online daring",
    "edan": "buset gila anjir waduh",
    "teman": "friend bestie sahabat",
    "friend": "teman bestie",
    "sendiri": "alone jomblo single",
    "domisili": "tinggal rumah mana dimana",
    "terimakasih": "makasih thanks thank thx tengkyu",
    "semangat": "motivasi fighting gas",
    "malam": "night bulan bintang",
    "pagi": "morning kopi sarapan",
    "keychain": "gantungan kunci",
    "jepitan": "rambut hairclip",
    "gift": "hadiah kado",
    "doodle": "gambar coretan",
    "icon": "ikon simbol",
    "bubble": "chat gelembung",
    "gen": "alpha gen alpha",
    "dry": "dry text singkat",
    "just": "just friend teman aja",
    "burung": "bird ayam bebek",
    "ikan": "fish hiu laut",
    "hewan": "animal binatang anabul",
    "bebek": "duck beki",
    "lumba": "dolphin lumba lumba symphony",
    "pentol": "pentolan bakso",
    "anabul": "kucing hewan peliharaan",
    "ubi": "kucing ubi viral",
    "cuking": "kucing",
    "brat": "ijo hijau brat",
    "chat": "receh obrolan dry text",
    "filter": "efek lucu",
    "ungkapan": "kata hati perasaan",
    "mood": "gak mood bete males",
    "gym": "fitness otot academia latihan",
    "academia": "gym fitness latihan",
    "nubcat": "kucing biru",
    "shitpost": "meme random 3d",
    "laranjo": "oranye orange meme brasil",
    "sextou": "jumat weekend",
    "sabadou": "sabtu weekend",
    "pibble": "anak anjing puppy",
    "tebakan": "tebak plesetan makanan",
    "masbro": "capybara kapibara",
    "beki": "bebek duck",
    "pergepengan": "gepeng stickman",
    "bergerak": "gif animasi gerak",
}

# Teks stiker/frasa yang dikenal per pack (dari deskripsi kurasi).
PACK_PHRASES = {
    "kata-marah-2026": "ngambek marah kesel bete",
    "stiker-anomali-3": "nyeri heart ga mut prank",
    "anomali-kata-plenger": "plenger reaksi chat",
    "kata-kata-viral-2026": "caper les go bebeh nais ingfo viral",
    "kata-bucin-lucu": "bucin pacar gebetan sayang",
    "anomali-meme-random": "tuh tau teri makasih fak coy pun makanan",
    "lucu-aman": "laper sinyal hilang baterai tipis",
    "halo-lex": "halo makasih sampai jumpa dadah",
    "semangat-pagi": "semangat fokus bisa kerja",
}


def keywords_for(pack):
    words = []

    def add(text):
        for w in re.findall(r"[a-z0-9]+", (text or "").lower()):
            if w not in words:
                words.append(w)

    add(pack.get("name"))
    add(pack.get("creator"))
    add(pack.get("category"))
    add(CATEGORY_TAGS.get(pack.get("category"), ""))
    for token in re.findall(r"[a-z0-9]+", (pack.get("name") or "").lower()):
        add(WORD_TAGS.get(token, ""))
    add(PACK_PHRASES.get(pack.get("id"), ""))
    if pack.get("animated"):
        add("bergerak gif animasi")
    if pack.get("soundCount"):
        add("bersuara suara audio bunyi")
    # Frasa chat meme paling umum untuk pack teks meme/reaksi:
    # pengguna mencarinya persis seperti bunyi stikernya.
    if pack.get("category") in ("Meme", "Reaksi"):
        add("lau sape lu siapa siapa kamu")
    return words[:60]


def main():
    with open(CATALOG, encoding="utf-8") as f:
        data = json.load(f)
    for pack in data["packs"]:
        pack["keywords"] = keywords_for(pack)
    with open(CATALOG, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("keywords ditambahkan ke", len(data["packs"]), "pack,",
          os.path.getsize(CATALOG), "byte")


if __name__ == "__main__":
    main()
