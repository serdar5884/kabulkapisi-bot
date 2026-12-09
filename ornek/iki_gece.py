"""Kabul Kapısı — 'Bu Hafta İki Mübarek Gece' animasyonlu Reels (örnek)."""
import math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
LACI1, LACI2 = (10, 20, 44), (24, 40, 78)
ALTIN, ALTIN2 = (224, 179, 90), (246, 214, 140)
KREM, KOYU = (246, 235, 211), (20, 28, 52)
SOLUK = (150, 160, 190)


def F(ad, s):
    return ImageFont.truetype(os.path.join(REPO, "fonts", ad), s)


def ease(t):  # pop: 0->1 küçük taşmayla
    t = max(0.0, min(1.0, t))
    return 1 + 2.7 * (t - 1) ** 3 + 1.7 * (t - 1) ** 2


def yazi_img(metin, font, renk, gen=None, satir=1.25, hiza="orta"):
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    satirlar = []
    for par in metin.split("\n"):
        if gen is None:
            satirlar.append(par); continue
        cur = ""
        for k in par.split():
            dene = (cur + " " + k).strip()
            if d0.textlength(dene, font=font) <= gen:
                cur = dene
            else:
                satirlar.append(cur); cur = k
        satirlar.append(cur)
    lh = int(font.size * satir)
    gw = int(max(d0.textlength(s, font=font) for s in satirlar)) + 8
    im = Image.new("RGBA", (gw, lh * len(satirlar) + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, s in enumerate(satirlar):
        x = (gw - d.textlength(s, font=font)) / 2 if hiza == "orta" else 0
        d.text((x, i * lh), s, font=font, fill=renk)
    return im


def rozet(metin, font, zemin, renk, pad=(34, 16), kenar=None):
    t = yazi_img(metin, font, renk)
    w, h = t.width + pad[0] * 2, t.height + pad[1] * 2 - 6
    im = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, w + 4, h + 4), h // 2, fill=zemin, outline=kenar, width=4 if kenar else 0)
    im.alpha_composite(t, (4 + pad[0], 4 + pad[1] - 2))
    return im


def kutu(baslik, alt, kaynak, ikon, gen=900):
    im = Image.new("RGBA", (gen, 210), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, gen - 1, 209), 30, fill=(22, 36, 72, 240), outline=ALTIN, width=3)
    d.ellipse((30, 45, 150, 165), fill=ALTIN)
    im.alpha_composite(yazi_img(ikon, F("Montserrat-800.ttf", 58), KOYU), (60 if len(ikon) == 1 else 48, 62))
    im.alpha_composite(yazi_img(baslik, F("Montserrat-800.ttf", 46), KREM, hiza="sol"), (185, 30))
    im.alpha_composite(yazi_img(alt, F("Montserrat-500.ttf", 34), ALTIN2, gen - 210, hiza="sol"), (185, 95))
    im.alpha_composite(yazi_img(kaynak, F("Montserrat-500.ttf", 26), SOLUK, hiza="sol"), (185, 165))
    return im


def fener(yanik):
    im = Image.new("RGBA", (220, 360), (0, 0, 0, 0))
    if yanik:
        g = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse((10, 110, 210, 310), fill=(246, 200, 110, 150))
        im.alpha_composite(g.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(im)
    d.ellipse((95, 10, 125, 40), outline=ALTIN, width=6)
    d.polygon([(70, 70), (150, 70), (125, 40), (95, 40)], fill=ALTIN)
    d.rounded_rectangle((60, 70, 160, 290), 14, fill=(255, 225, 140) if yanik else (60, 70, 100), outline=ALTIN, width=8)
    d.line((110, 75, 110, 285), fill=ALTIN, width=5)
    d.polygon([(110, 120), (140, 180), (110, 240), (80, 180)], outline=ALTIN, fill=(255, 245, 200) if yanik else (80, 90, 120))
    d.polygon([(55, 290), (165, 290), (140, 325), (80, 325)], fill=ALTIN)
    return im


def yildiz(r, dolu, renk=ALTIN):
    im = Image.new("RGBA", (r * 2 + 10, r * 2 + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = r + 5
    pts = []
    for i in range(16):
        a = math.pi / 8 * i - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.72
        pts.append((c + rr * math.cos(a), c + rr * math.sin(a)))
    d.polygon(pts, fill=renk if dolu else (255, 255, 255, 25), outline=renk, width=5)
    return im


def hilal_daire(ad, aktif):
    im = Image.new("RGBA", (260, 260), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((20, 30, 230, 240), fill=ALTIN if aktif else (60, 72, 110), outline=ALTIN, width=4)
    d.ellipse((165, 5, 235, 75), fill=ALTIN2)
    d.ellipse((182, -2, 248, 64), fill=(0, 0, 0, 0))
    t = yazi_img(ad, F("Montserrat-800.ttf", 40 if aktif else 34), KOYU if aktif else KREM)
    im.alpha_composite(t, ((260 - t.width) // 2 + 0, 135 - t.height // 2 + 4))
    return im


def takvim(gun, ay, hafta):
    im = Image.new("RGBA", (520, 560), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 60, 500, 540), 40, fill=KREM, outline=ALTIN, width=6)
    d.rounded_rectangle((20, 60, 500, 190), 40, fill=ALTIN)
    d.rectangle((20, 150, 500, 190), fill=ALTIN)
    for x in (140, 380):
        d.rounded_rectangle((x - 14, 25, x + 14, 100), 12, fill=KREM, outline=KOYU, width=4)
    for t, f, y, r in ((ay, F("Montserrat-800.ttf", 64), 85, KOYU), (gun, F("Montserrat-800.ttf", 220), 195, KOYU),
                      (hafta, F("Montserrat-700.ttf", 52), 445, (150, 100, 30))):
        ti = yazi_img(t, f, r)
        im.alpha_composite(ti, ((520 - ti.width) // 2, y))
    # hilal
    d.ellipse((410, 0, 520, 110), fill=ALTIN2)
    d.ellipse((440, -15, 540, 85), fill=(0, 0, 0, 0))
    return im


def zemin():
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H
        d.line((0, y, W, y), fill=tuple(int(LACI1[i] + (LACI2[i] - LACI1[i]) * t) for i in range(3)) + (255,))
    import random
    random.seed(7)
    for _ in range(90):
        x, y, r = random.randint(0, W), random.randint(0, 1450), random.choice((2, 2, 3, 4))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 240, 200, random.randint(80, 200)))
    # alt silüet: cami + hilal
    s = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ds = ImageDraw.Draw(s)
    sil = (8, 14, 32, 255)
    ds.ellipse((760, 1500, 930, 1670), fill=(246, 214, 140, 70))
    ds.ellipse((800, 1520, 960, 1680), fill=(0, 0, 0, 0))
    ds.rectangle((0, 1780, W, H), fill=sil)
    ds.ellipse((-200, 1740, 600, 1900), fill=sil)
    ds.ellipse((350, 1700, 1300, 1900), fill=sil)
    ds.rectangle((240, 1640, 560, 1800), fill=sil)
    ds.ellipse((270, 1530, 530, 1760), fill=sil)
    ds.rectangle((120, 1520, 160, 1800), fill=sil)
    ds.polygon([(110, 1520), (170, 1520), (140, 1460)], fill=sil)
    ds.rectangle((640, 1600, 670, 1790), fill=sil)
    ds.polygon([(632, 1600), (678, 1600), (655, 1550)], fill=sil)
    for x in (300, 400, 500):
        ds.rounded_rectangle((x - 18, 1700, x + 18, 1760), 18, fill=(246, 200, 110, 200))
    im.alpha_composite(s)
    logo = Image.open(os.path.join(REPO, "gorseller", "logo.png")).convert("RGBA").resize((130, 130))
    m = Image.new("L", (130, 130), 0); ImageDraw.Draw(m).ellipse((0, 0, 129, 129), fill=255)
    lg = Image.new("RGBA", (130, 130), (0, 0, 0, 0)); lg.paste(logo, (0, 0), m)
    im.alpha_composite(lg, (W - 175, 60))
    im.alpha_composite(yazi_img("@kabulkapisi", F("Montserrat-700.ttf", 30), ALTIN2), (60, 105))
    return im


# --- sahneler: her sahne "vuruş"lardan oluşur: (altyazı, seslendirme). Öğe zamanı = (vuruş, ek saniye)
TB = F("Montserrat-800.ttf", 92)
TM = F("Montserrat-800.ttf", 64)
RZ = F("Montserrat-800.ttf", 44)
S = []


def sahne(vuruslar, ogeler, yanip=None):
    S.append(dict(vur=vuruslar, ogeler=ogeler, yanip=yanip))


fy, fs = fener(True), fener(False)
BASLIK = yazi_img("Yarın Akşam\nİki Mübarek Gece", TB, KREM, satir=1.15)
sahne([("Yarın akşam iki mübarek gece aynı anda kapını çalıyor.", "Yarın akşam, iki mübarek gece aynı anda kapını çalıyor.")],
      [(BASLIK, 540, 420, (0, 0.1))], yanip=[(fy, fs, 300, 820, (0, 0.5)), (fy, fs, 780, 820, (0, 0.9))])
sahne([("Hazır mısın?", "Hazır mısın?")],
      [(BASLIK, 540, 420, None), (rozet("Hazır mısın?", TM, ALTIN, KOYU, pad=(50, 24)), 540, 1060, (0, 0.2))],
      yanip=[(fy, fy, 300, 820, None), (fy, fy, 780, 820, None)])
sahne([("10 Aralık Perşembe akşamı: Regaip Kandili.", "On Aralık Perşembe akşamı, Regaip Kandili."),
       ("Diyanet takvimine göre üç aylar da aynı gün başlıyor.", "Diyanet takvimine göre, üç aylar da aynı gün başlıyor."),
       ("Perşembeyi Cumaya bağladığı için aynı zamanda Cuma gecesi.", "Perşembeyi Cumaya bağladığı için, aynı zamanda Cuma gecesi.")],
      [(takvim("10", "ARALIK", "PERŞEMBE"), 540, 600, (0, 0.1)),
       (rozet("Regaip Kandili", RZ, ALTIN, KOYU), 540, 960, (0, 0.8)),
       (rozet("Üç ayların ilk günü", F("Montserrat-700.ttf", 36), (0, 0, 0, 0), ALTIN2, kenar=ALTIN2), 540, 1060, (1, 0.2)),
       (rozet("Cuma gecesi", F("Montserrat-700.ttf", 36), (0, 0, 0, 0), ALTIN2, kenar=ALTIN2), 540, 1150, (2, 0.2))])
yil = [(yildiz(64, i < 2), 160 + i * 190, 720, (0, 0.6 + i * 0.25)) for i in range(5)]
sahne([("İmam Şâfiî, duaların kabul olduğu beş geceyi aktarır.", "İmam Şafii, duaların kabul olduğu beş geceyi aktarır."),
       ("Bunlardan ikisi: Recep'in ilk gecesi ve Cuma gecesi.", "Bunlardan ikisi, Recep'in ilk gecesi ve Cuma gecesidir."),
       ("Yarın akşam, Recep'in ilk Cuma gecesi.", "Yarın akşam ise, Recep'in ilk Cuma gecesi.")],
      [(yazi_img("Duanın kabul olduğu\n5 gece", TM, KREM), 540, 330, (0, 0.1)),
       (rozet("İmam Şâfiî · el-Ümm", F("Montserrat-700.ttf", 34), (0, 0, 0, 0), ALTIN2, kenar=ALTIN2), 540, 520, (0, 0.4))] + yil +
      [(rozet("Recep'in ilk gecesi", F("Montserrat-800.ttf", 38), ALTIN, KOYU), 540, 900, (1, 0.3)),
       (rozet("Cuma gecesi", F("Montserrat-800.ttf", 38), ALTIN, KOYU), 540, 1010, (1, 1.6))])
ay4 = [("Zilkade", 330, 640, 0.6, False), ("Zilhicce", 750, 640, 0.8, False),
       ("Muharrem", 330, 960, 1.0, False), ("Recep", 750, 960, 1.6, True)]
sahne([("Recep, Allah'ın haram kıldığı dört aydan biri.", "Recep, Allah'ın haram kıldığı dört aydan biridir.")],
      [(yazi_img("Haram Aylar", TB, KREM), 540, 360, (0, 0.1))] +
      [(hilal_daire(a, ak), x, y, (0, t)) for a, x, y, t, ak in ay4] +
      [(yazi_img("Tevbe Suresi, 36 · Buhârî, Bed'ü'l-halk, 2", F("Montserrat-500.ttf", 30), SOLUK), 540, 1170, (0, 2.0))])
sahne([("Peki bu geceye nasıl hazırlanacaksın?", "Peki, bu geceye nasıl hazırlanacaksın?")],
      [(rozet("?", F("Montserrat-800.ttf", 150), ALTIN, KOYU, pad=(70, 10)), 540, 620, (0, 0.1)),
       (yazi_img("Bu geceye nasıl\nhazırlanacaksın?", TM, KREM), 540, 930, (0, 0.5))])
k1 = kutu("Gecenin son üçte biri", "\"Bana dua eden yok mu?\" buyrulur", "Buhârî, Teheccüd, 14 · Müslim", "1")
k2 = kutu("Az da olsa sadaka", "Sadaka malı eksiltmez", "Müslim, Birr, 69", "2")
k3 = kutu("Bir Fâtiha oku", "Kur'an'ın en büyük suresi", "Buhârî, Tefsîr, 1", "3")
sahne([("Sahih olana yönel.", "Sahih olana yönel."),
       ("Gecenin son üçte birinde kalk; Rabbimiz o vakit dua edeni arar.", "Gecenin son üçte birinde kalk. Rabbimiz o vakit, bana dua eden yok mu, buyurur."),
       ("Az da olsa bir sadaka ver. Sadaka malı eksiltmez.", "Az da olsa bir sadaka ver. Sadaka, malı eksiltmez."),
       ("Bir Fâtiha oku, anlamını düşünerek. O, Kur'an'ın en büyük suresi.", "Bir Fatiha oku, anlamını düşünerek. O, Kur'an'ın en büyük suresidir.")],
      [(rozet("Sahih olana yönel", TM, ALTIN, KOYU, pad=(46, 22)), 540, 300, (0, 0.1)),
       (k1, 540, 520, (1, 0.1)), (k2, 540, 760, (2, 0.1)), (k3, 540, 1000, (3, 0.1))])
logo = Image.open(os.path.join(REPO, "gorseller", "logo.png")).convert("RGBA").resize((330, 330))
lm = Image.new("L", (330, 330), 0); ImageDraw.Draw(lm).ellipse((0, 0, 329, 329), fill=255)
lgb = Image.new("RGBA", (330, 330), (0, 0, 0, 0)); lgb.paste(logo, (0, 0), lm)
ayet = Image.new("RGBA", (900, 330), (0, 0, 0, 0))
ImageDraw.Draw(ayet).rounded_rectangle((0, 0, 899, 329), 34, fill=KREM, outline=ALTIN, width=6)
ti = yazi_img("\"Bana dua edin ki\nduanıza icabet edeyim.\"", F("Montserrat-800.ttf", 52), KOYU); ayet.alpha_composite(ti, ((900 - ti.width) // 2, 55))
ti = yazi_img("Mü'min Suresi, 60. ayet", F("Montserrat-700.ttf", 34), (150, 100, 30)); ayet.alpha_composite(ti, ((900 - ti.width) // 2, 250))
sahne([("Rabbimiz \"Bana dua edin ki duanıza icabet edeyim\" buyuruyor.", "Rabbimiz, bana dua edin ki duanıza icabet edeyim, buyuruyor.")],
      [(lgb, 540, 450, (0, 0.1)), (ayet, 540, 830, (0, 0.6))])
sahne([("Bu gece için duanı yorumlara yaz, birlikte âmin diyelim.", "Bu gece için duanı yorumlara yaz, birlikte amin diyelim."),
       ("Kaydet ve sevdiklerine de hatırlat.", "Kaydet, ve sevdiklerine de hatırlat.")],
      [(yazi_img("Duanı yorumlara yaz,\nbirlikte âmin diyelim", TM, KREM), 540, 520, (0, 0.1)),
       (rozet("Kaydet · Paylaş", RZ, ALTIN, KOYU, pad=(50, 22)), 540, 800, (1, 0.1)),
       (yazi_img("Sevdiklerine de hatırlat", F("Montserrat-700.ttf", 40), ALTIN2), 540, 930, (1, 0.6))])

VOICE = os.getenv("SES", "tr-TR-AhmetNeural")
SESDIR = os.path.join(OUT, "ses_parca")


def seslendir():
    """Her vuruşu edge-tts ile seslendirir, sürelerine göre sahne zamanlarını kurar."""
    import asyncio, edge_tts
    os.makedirs(SESDIR, exist_ok=True)
    t, parcalar = 0.4, []
    for si, sc in enumerate(S):
        sc["bas"], bas_v = t, []
        for vi, (alt, ses) in enumerate(sc["vur"]):
            yol = os.path.join(SESDIR, f"{si:02d}_{vi}.mp3")
            asyncio.run(edge_tts.Communicate(ses, VOICE, rate="+12%", pitch="-8Hz").save(yol))
            sure = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", yol]))
            bas_v.append(t - sc["bas"]); parcalar.append((t, yol))
            t += sure + 0.3
        sc["vbas"] = bas_v
        t += 0.2
        sc["son"] = t
    return t, parcalar


def zamanla():
    for sc in S:
        sc["alt"] = [(sc["vbas"][i], a) for i, (a, _) in enumerate(sc["vur"])]
        sc["ogeler"] = [(im, x, y, -1 if z is None else sc["vbas"][z[0]] + z[1]) for im, x, y, z in sc["ogeler"]]
        sc["yanip"] = [(a, b, x, y, -1 if z is None else sc["vbas"][z[0]] + z[1]) for a, b, x, y, z in (sc["yanip"] or [])]


BG = zemin()
ALT_F = F("Montserrat-700.ttf", 42)
_cache = {}


def altyazi_img(metin):
    if metin not in _cache:
        t = yazi_img(metin, ALT_F, KOYU, gen=900)
        im = Image.new("RGBA", (980, t.height + 50), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle((0, 0, 979, t.height + 49), 26, fill=KREM + (245,), outline=ALTIN, width=4)
        im.alpha_composite(t, ((980 - t.width) // 2, 24))
        _cache[metin] = im
    return _cache[metin]


def yapistir(fr, im, cx, cy, s=1.0, a=1.0):
    if s <= 0.01 or a <= 0.01:
        return
    if abs(s - 1) > 0.005:
        im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
    if a < 0.999:
        im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    fr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def kare(t):
    sc = next(s for s in S if s["bas"] <= t < s["son"] or s is S[-1])
    lt = t - sc["bas"]
    fr = BG.copy()
    cikis = max(0.0, min(1.0, (sc["son"] - t) / 0.35)) if sc is not S[-1] else 1.0
    for im, x, y, t0 in sc["ogeler"]:
        p = 1.0 if t0 < 0 else (lt - t0) / 0.45
        if p <= 0:
            continue
        yapistir(fr, im, x, y, ease(p) * (0.9 + 0.1 * cikis), min(1, p * 2.5) * cikis)
    for on, off, x, y, t0 in (sc["yanip"] or []):
        p = 1.0 if t0 < 0 else (lt - t0) / 0.45
        if p <= 0:
            continue
        yan = t0 < 0 or lt > t0 + 0.6
        yapistir(fr, on if yan else off, x, y + 6 * math.sin(t * 2), ease(p), cikis)
    metin = [m for tt, m in sc["alt"] if lt >= tt][-1]
    ilk = max(tt for tt, m in sc["alt"] if lt >= tt)
    pa = min(1, (lt - ilk) / 0.25)
    yapistir(fr, altyazi_img(metin), 540, 1360 + (1 - pa) * 20, 1, pa * cikis)
    return fr.convert("RGB")


if __name__ == "__main__":
    SURE, parcalar = seslendir()
    zamanla()
    S[0]["bas"] = 0.0
    n = int(SURE * FPS)
    girdi, filt = [], []
    for i, (t, yol) in enumerate(parcalar):
        girdi += ["-i", yol]
        filt.append(f"[{i + 2}:a]adelay={int(t * 1000)}|{int(t * 1000)},volume=1.4,aecho=0.8:0.5:60|110:0.18|0.10,lowpass=f=9000[v{i}]")
    k = len(parcalar)
    filt.append("".join(f"[v{i}]" for i in range(k)) + f"amix=inputs={k}:normalize=0[ses]")
    filt.append(f"[1:a]afade=t=in:d=1,afade=t=out:st={SURE - 2.5}:d=2.5,volume=0.22[muz]")
    filt.append("[ses][muz]amix=inputs=2:normalize=0:duration=longest[a]")
    cikti = os.path.join(OUT, "iki_mubarek_gece_sesli.mp4")
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                           "-i", "-", "-ss", "4", "-i", os.path.join(REPO, "ses", "muzik.mp3")] + girdi +
                          ["-filter_complex", ";".join(filt), "-map", "0:v", "-map", "[a]", "-t", f"{SURE:.2f}",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", cikti], stdin=subprocess.PIPE)
    for i in range(n):
        ff.stdin.write(kare(i / FPS).tobytes())
    ff.stdin.close(); ff.wait()
    print("bitti", cikti, f"{SURE:.1f} sn")
