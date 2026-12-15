"""Dua Reels'i için her gün farklı renk + desen (fener sahnesi yerine) ve merak sorulu kapak.

Renk ve desen gün/vakit sırasıyla döner, böylece art arda iki dua aynı görünmez.
Marka korunur: yuvarlak logo, altın süsler, "Âmin demeyi unutma" + @kabulkapisi.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import brand

W, H = 1080, 1920
F = brand.FONTS

# ad, üst renk, alt renk, desen rengi, vurgu (başlık/süs), yazı, panel
TEMALAR = [
    ("gece",     (24, 36, 58),   (12, 18, 30),   (212, 175, 55),  (226, 186, 90),  (248, 240, 222), (10, 16, 28, 150)),
    ("zumrut",   (14, 70, 56),   (6, 34, 28),    (212, 175, 55),  (230, 192, 98),  (246, 240, 224), (4, 26, 22, 150)),
    ("krem",     (250, 244, 228), (236, 224, 196), (176, 140, 60), (150, 108, 30),  (32, 40, 56),    (255, 252, 244, 215)),
    ("bordo",    (92, 22, 38),   (44, 10, 20),   (222, 182, 96),  (236, 196, 110), (250, 238, 222), (34, 6, 14, 150)),
    ("lacivert", (16, 62, 82),   (8, 28, 42),    (120, 200, 196), (232, 196, 110), (240, 246, 244), (4, 22, 32, 150)),
    ("mor",      (52, 32, 84),   (22, 14, 40),   (214, 178, 96),  (232, 194, 112), (246, 238, 250), (16, 8, 30, 150)),
    ("toprak",   (120, 78, 44),  (58, 36, 20),   (240, 204, 140), (248, 214, 150), (252, 244, 230), (40, 24, 12, 150)),
]
DESENLER = ("yildiz", "kemer", "rozet")


def secim(sira):
    """sira: gün*4 + vakit sırası. Renk 7'li, desen 3'lü döner: 21 farklı görünüm."""
    return TEMALAR[sira % len(TEMALAR)], DESENLER[(sira // 2) % len(DESENLER)]


def _f(ad, boy):
    return ImageFont.truetype(os.path.join(F, ad), boy)


def _zemin(tema, desen):
    _, ust, alt, dc, vurgu, _, _ = tema
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / (H - 1)
        d.line([(0, y), (W, y)], fill=tuple(int(ust[i] + (alt[i] - ust[i]) * k) for i in range(3)))
    kat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    k = ImageDraw.Draw(kat)
    acik = sum(ust) > 600
    a = 80 if acik else 60
    if desen == "yildiz":            # sekiz köşeli yıldız ızgarası
        s = 135
        for gy in range(-1, H // s + 2):
            for gx in range(-1, W // s + 2):
                cx, cy = gx * s + (s // 2 if gy % 2 else 0), gy * s
                for rot in (0, 45):
                    p = [(cx + 44 * math.cos(math.radians(rot + 90 * j)), cy + 44 * math.sin(math.radians(rot + 90 * j))) for j in range(4)]
                    k.polygon(p, outline=dc + (a,), width=2)
                k.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], outline=dc + (a,), width=2)
    elif desen == "kemer":           # iç içe mihrap kemerleri
        for i in range(9):
            g = 470 - i * 46
            top = 250 + i * 40
            bb = [W // 2 - g, top, W // 2 + g, top + 2 * g]
            k.arc(bb, 180, 360, fill=dc + (a + 10,), width=3)
            k.line([(W // 2 - g, top + g), (W // 2 - g, H)], fill=dc + (a + 10,), width=3)
            k.line([(W // 2 + g, top + g), (W // 2 + g, H)], fill=dc + (a + 10,), width=3)
        for i in range(0, H, 60):    # yan bordür
            k.ellipse([22, i, 34, i + 12], outline=dc + (a,), width=2)
            k.ellipse([W - 34, i, W - 22, i + 12], outline=dc + (a,), width=2)
    else:                            # rozet: merkezde büyük çiçek, köşelerde küçükleri
        def rozet(cx, cy, r, aa):
            for j in range(16):
                aci = math.radians(j * 22.5)
                x, y = cx + r / 2 * math.cos(aci), cy + r / 2 * math.sin(aci)
                k.ellipse([x - r / 2, y - r / 2, x + r / 2, y + r / 2], outline=dc + (aa,), width=2)
            k.ellipse([cx - r * 1.05, cy - r * 1.05, cx + r * 1.05, cy + r * 1.05], outline=dc + (aa,), width=3)
        rozet(W // 2, H // 2 + 40, 380, a)
        for cx, cy in ((0, 0), (W, 0), (0, H), (W, H)):
            rozet(cx, cy, 230, a)
    img = Image.alpha_composite(img.convert("RGBA"), kat)
    # orta ışıltı
    isik = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(isik).ellipse([90, 520, W - 90, 1400], fill=vurgu + (34 if not acik else 0,))
    img = Image.alpha_composite(img, isik.filter(ImageFilter.GaussianBlur(140)))
    # çift altın çerçeve
    c = ImageDraw.Draw(img)
    c.rectangle([30, 30, W - 31, H - 31], outline=vurgu + (200,), width=3)
    c.rectangle([44, 44, W - 45, H - 45], outline=vurgu + (110,), width=1)
    return img


def _logo(img, y=120, boy=150):
    lp = os.path.join(brand.BASE, "gorseller", "logo.png")
    lg = Image.open(lp).convert("RGBA").resize((boy, boy), Image.LANCZOS)
    m = Image.new("L", (boy, boy), 0)
    ImageDraw.Draw(m).ellipse([0, 0, boy - 1, boy - 1], fill=255)
    img.paste(lg, ((W - boy) // 2, y), m)


def _sar(d, metin, f, en):
    satir, cur = [], ""
    for w in metin.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= en:
            cur = t
        else:
            satir.append(cur)
            cur = w
    if cur:
        satir.append(cur)
    return satir


def _sigdir(d, metin, ad, en, max_h, bas, alt, ara=1.28):
    for b in range(bas, alt - 1, -2):
        f = _f(ad, b)
        s = _sar(d, metin, f, en)
        if len(s) * b * ara <= max_h:
            return f, s, b
    f = _f(ad, alt)
    return f, _sar(d, metin, f, en), alt


def _ust(t):
    return t.replace("i", "İ").replace("ı", "I").upper()


def _susle(d, y, renk, yari=160):
    cx = W // 2
    d.line([(cx - yari, y), (cx - 26, y)], fill=renk, width=3)
    d.line([(cx + 26, y), (cx + yari, y)], fill=renk, width=3)
    d.polygon([(cx, y - 11), (cx + 11, y), (cx, y + 11), (cx - 11, y)], fill=renk)
    for s in (-1, 1):
        d.ellipse([cx + s * yari - 5, y - 5, cx + s * yari + 5, y + 5], fill=renk)


def _alt(img, tema, metin="Âmin demeyi unutma"):
    _, _, _, _, vurgu, yazi, _ = tema
    d = ImageDraw.Draw(img)
    f = _f("CormorantGaramond-500-italic.ttf", 50)
    d.text((W // 2, H - 250), metin, font=f, fill=vurgu, anchor="mm")
    eski = brand.W
    brand.W = W
    try:
        brand.imza(d, H - 190, _f("Montserrat-500.ttf", 34), yazi[:3])
    finally:
        brand.W = eski


SORU = {"borç": "Borç yükü ağırlaşınca hangi dua okunur?",
        "hasta": "Şifa beklerken hangi dua okunur?",
        "dert": "İçin daralınca ne okumalı?",
        "çocuk": "Evladın için bu duayı okudun mu?",
        "aile": "Evine huzur için hangi dua okunur?",
        "rızık": "Rızkı daralan hangi duayı okumalı?",
        "sınav": "Sınavdan önce hangi dua okunur?",
        "yolculuk": "Evden çıkarken hangi dua okunur?",
        "kısmet": "Hayırlı kısmet için hangi dua okunur?",
        "hasret": "Özlediğin biri için ne dua edilir?",
        "gece": "Uyumadan önce son okuyacağın dua hangisi?",
        "sabah": "Güne hangi duayla başlamalı?",
        "şükür": "Şükrünü hangi sözlerle dile getirirsin?"}


def soru(dua, tur, konu):
    if dua.get("soru"):
        return dua["soru"]
    if dua.get("tema") in SORU:
        return SORU[dua["tema"]]
    if dua.get("tur") == "ayet" or tur == "kuran":
        return "Kur'an'da geçen bu duayı biliyor musun?"
    if dua.get("tur") == "hadis":
        return "Peygamberimizin öğrettiği bu duayı biliyor musun?"
    return "Bugün kimin için âmin diyeceksin?"


def kapak(dua, tur, konu, tema, desen, out):
    _, _, _, _, vurgu, yazi, _ = tema
    img = _zemin(tema, desen)
    _logo(img, 300)
    d = ImageDraw.Draw(img)
    ust = _ust(konu)
    fu = _f("Montserrat-700.ttf", 36)
    d.text((W // 2, 530), ust, font=fu, fill=vurgu, anchor="mm")
    _susle(d, 590, vurgu, 130)
    f, satir, b = _sigdir(d, _ust(soru(dua, tur, konu)), "Montserrat-800.ttf", 880, 520, 92, 62, 1.22)
    y = 960 - len(satir) * b * 1.22 / 2
    for s in satir:
        d.text((W // 2, y), s, font=f, fill=yazi, anchor="mt")
        y += b * 1.22
    # hap düğme
    fb = _f("Montserrat-700.ttf", 40)
    t = "OKU, ÂMİN DE"
    tw = d.textlength(t, font=fb)
    by = max(y + 70, 1260)
    d.rounded_rectangle([W // 2 - tw / 2 - 50, by, W // 2 + tw / 2 + 50, by + 92], radius=46, fill=vurgu)
    d.text((W // 2, by + 46), t, font=fb, fill=tema[2] if sum(tema[1]) < 600 else (255, 255, 255), anchor="mm")
    _alt(img, tema, "Kabul Kapısı")
    img.convert("RGB").save(out, quality=94)
    return out


def _kelimeler(metin):
    """*vurgulu* kısımları işaretli kelime listesi: [(kelime, vurgu_mu)]."""
    out, v = [], False
    for w in metin.split():
        bas = w.startswith("*")
        if bas:
            v = True
        son = w.endswith("*") or w.endswith("*.") or w.endswith("*,")
        out.append((w.replace("*", ""), v))
        if son:
            v = False
    return out


def _sar_k(d, kel, f, en):
    satir, cur = [], []
    for w in kel:
        t = " ".join(x[0] for x in cur + [w])
        if cur and d.textlength(t, font=f) > en:
            satir.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        satir.append(cur)
    return satir


def sayfa(dua, konu, tema, desen, out):
    _, _, _, _, vurgu, yazi, panel = tema
    img = _zemin(tema, desen)
    _logo(img, 150)
    d = ImageDraw.Draw(img)
    fk = _f("Montserrat-800.ttf", 58)
    ks = _sar(d, _ust(konu), fk, 900)
    kel = _kelimeler(dua["metin"])
    kaynak = dua.get("kaynak")
    fk2 = _f("Montserrat-700.ttf", 30)
    ks2 = _sar(d, kaynak, fk2, 800) if kaynak else []
    ara = 1.42
    for b in range(80, 38, -2):      # yazı boyu: kısa duada büyük, uzunda küçülür
        f = _f("Montserrat-500.ttf", b)
        satir = _sar_k(d, kel, f, 820)
        blok = len(satir) * b * ara
        if blok + len(ks2) * 40 <= 860:
            break
    fv = _f("Montserrat-700.ttf", b)
    ic = blok + (len(ks2) * 40 + 40 if ks2 else 0)
    baslik_h = len(ks) * 72 + 70
    toplam = baslik_h + 60 + ic + 120
    y = max(360, (300 + 1620 - toplam) / 2 + 40)
    for s_ in ks:
        d.text((W // 2, y), s_, font=fk, fill=vurgu, anchor="mt")
        y += 72
    _susle(d, y + 30, vurgu, 150)
    py1 = y + 90
    py2 = py1 + ic + 120
    kat = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(kat).rounded_rectangle([80, py1, W - 80, py2], radius=38, fill=panel, outline=vurgu + (150,), width=2)
    img.alpha_composite(kat)
    d = ImageDraw.Draw(img)
    yy = py1 + 60
    bosluk = d.textlength(" ", font=f)
    for s_ in satir:
        gen = sum(d.textlength(w, font=fv if v else f) for w, v in s_) + bosluk * (len(s_) - 1)
        x = (W - gen) / 2
        for w, v in s_:
            d.text((x, yy), w, font=fv if v else f, fill=vurgu if v else yazi)
            x += d.textlength(w, font=fv if v else f) + bosluk
        yy += b * ara
    if ks2:
        ky = yy + 30
        for s_ in ks2:
            d.text((W // 2, ky), s_, font=fk2, fill=vurgu, anchor="mt")
            ky += 40
    _alt(img, tema)
    img.convert("RGB").save(out, quality=94)
    return out


def uret(dua, tur, konu, sira, klasor):
    os.makedirs(klasor, exist_ok=True)
    tema, desen = secim(sira)
    kap = kapak(dua, tur, konu, tema, desen, os.path.join(klasor, "kapak.jpg"))
    say = sayfa(dua, konu, tema, desen, os.path.join(klasor, "sayfa.jpg"))
    return kap, say, tema[0], desen
