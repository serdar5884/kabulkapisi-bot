"""Osmanlı temalı 'Harf Harf Bilgi Yarışması' kartları (1080x1920). Örnek tasarım."""
import math, os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, S = 1080, 1920, 2
KAGIT = [(248, 238, 214), (240, 224, 188)]
LACI = (17, 40, 76)
TURKUAZ = (28, 120, 138)
BORDO = (122, 28, 40)
ALTIN = (190, 144, 38)
ALTIN_A = (222, 182, 78)
KREM = (252, 246, 230)
YESIL = (46, 140, 96)
TEMALAR = {
    "krem":  dict(KAGIT=[(248, 238, 214), (240, 224, 188)], B1=BORDO, B2=LACI, ALT=TURKUAZ, DISC=LACI, STAR=KREM, STAR_TXT=LACI,
                  FOOT=(70, 52, 30), PAT=(150, 112, 50, 38), LALE=(BORDO, TURKUAZ), ALTIN=ALTIN),
    "gece":  dict(KAGIT=[(14, 30, 60), (7, 15, 34)], B1=(232, 196, 100), B2=(250, 240, 214), ALT=(150, 206, 214), DISC=(92, 22, 36), STAR=(250, 240, 214), STAR_TXT=(14, 30, 60),
                  FOOT=(214, 200, 168), PAT=(222, 182, 78, 30), LALE=((222, 182, 78), (96, 176, 190)), ALTIN=(212, 168, 62)),
    "cini":  dict(KAGIT=[(238, 248, 247), (212, 235, 236)], B1=(14, 66, 100), B2=(122, 28, 40), ALT=(14, 96, 116), DISC=(14, 86, 108), STAR=(255, 255, 255), STAR_TXT=(14, 66, 100),
                  FOOT=(30, 70, 84), PAT=(28, 120, 138, 44), LALE=((122, 28, 40), (28, 120, 138)), ALTIN=(196, 150, 44)),
}
T = dict(TEMALAR["krem"])


def tema(ad):
    global T, ALTIN, KAGIT
    T = dict(TEMALAR[ad]); ALTIN = T["ALTIN"]; KAGIT = T["KAGIT"]



def F(ad, sz):
    return ImageFont.truetype(os.path.join(HERE, "fonts", ad), sz * S)


def _p(pts):
    return [(x * S, y * S) for x, y in pts]


def _yildiz(d, cx, cy, r, fill=None, outline=None, w=0, n=8, ic=0.78):
    """n köşeli (rub el hizb benzeri) yıldız."""
    pts = []
    for i in range(n * 2):
        a = math.pi * i / n - math.pi / 2
        rr = r if i % 2 == 0 else r * ic
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(_p(pts), fill=fill, outline=outline, width=w * S)


def _rubelhizb(d, cx, cy, r, fill=None, outline=None, w=2):
    for ang in (0, math.pi / 4):
        pts = [(cx + r * math.cos(ang + k * math.pi / 2 + math.pi / 4), cy + r * math.sin(ang + k * math.pi / 2 + math.pi / 4)) for k in range(4)]
        d.polygon(_p(pts), fill=fill, outline=outline, width=w * S)


def _lale(d, cx, cy, s, fill):
    """Sade lale (Osmanlı motifi): üç uçlu taç, gövde, sap ve yapraklar."""
    g = [(cx - .5 * s, cy - .75 * s), (cx - .2 * s, cy - .3 * s), (cx, cy - 1.05 * s), (cx + .2 * s, cy - .3 * s), (cx + .5 * s, cy - .75 * s),
         (cx + .42 * s, cy + .05 * s), (cx + .22 * s, cy + .4 * s), (cx, cy + .55 * s), (cx - .22 * s, cy + .4 * s), (cx - .42 * s, cy + .05 * s)]
    d.polygon(_p(g), fill=fill)
    d.line(_p([(cx, cy + .5 * s), (cx, cy + 1.3 * s)]), fill=fill, width=max(2, int(s * .09)) * S)
    d.polygon(_p([(cx, cy + 1.05 * s), (cx + .5 * s, cy + .55 * s), (cx + .18 * s, cy + 1.1 * s)]), fill=fill)
    d.polygon(_p([(cx, cy + 1.05 * s), (cx - .5 * s, cy + .55 * s), (cx - .18 * s, cy + 1.1 * s)]), fill=fill)


def _arka():
    img = Image.new("RGB", (W * S, H * S))
    d = ImageDraw.Draw(img)
    for y in range(H * S):
        t = y / (H * S)
        c = tuple(int(KAGIT[0][i] * (1 - t) + KAGIT[1][i] * t) for i in range(3))
        d.line([(0, y), (W * S, y)], fill=c)
    # soluk çini / geometrik doku
    ov = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    a = 120
    for gy in range(-1, 18):
        for gx in range(-1, 10):
            cx = gx * a + (a // 2 if gy % 2 else 0)
            cy = gy * a
            _yildiz(od, cx, cy, 46, outline=T['PAT'], w=1, n=8, ic=0.6)
    img = Image.alpha_composite(img.convert("RGBA"), ov)
    return img


def _cerceve(img):
    d = ImageDraw.Draw(img)
    for ins, w, col in ((28, 5, ALTIN), (44, 2, ALTIN), (60, 2, TURKUAZ)):
        d.rounded_rectangle([ins * S, ins * S, (W - ins) * S, (H - ins) * S], radius=26 * S, outline=col, width=w * S)
    for x, y in ((28, 28), (W - 28, 28), (28, H - 28), (W - 28, H - 28)):
        _yildiz(d, x, y, 30, fill=T['DISC'], outline=ALTIN, w=3, n=8)
        _yildiz(d, x, y, 12, fill=ALTIN_A, n=8)


def _tepe(img, bolum, alt):
    d = ImageDraw.Draw(img)
    cx = W // 2
    # hilal + yıldız
    d.ellipse([(cx - 34) * S, 98 * S, (cx + 34) * S, 166 * S], fill=ALTIN)
    d.ellipse([(cx - 22) * S, 92 * S, (cx + 46) * S, 160 * S], fill=KAGIT[0])
    _yildiz(d, cx + 22, 128, 11, fill=ALTIN, n=5, ic=0.4)
    d.text((cx * S, 222 * S), "K A B U L   K A P I S I", font=F("Montserrat-700.ttf", 24), fill=ALTIN, anchor="mm")
    d.text((cx * S, 316 * S), "OSMANLI", font=F("CormorantGaramond-700-normal.ttf", 138), fill=T["B1"], anchor="mm")
    d.text((cx * S, 412 * S), "BİLGİ YARIŞMASI", font=F("Montserrat-800.ttf", 54), fill=T["B2"], anchor="mm")
    # lale sırası
    for i, x in enumerate(range(cx - 250, cx + 251, 125)):
        _lale(d, x, 462, 24, T['LALE'][i % 2])
    d.text((cx * S, 540 * S), bolum, font=F("Montserrat-700.ttf", 30), fill=T["B2"], anchor="mm")
    d.text((cx * S, 590 * S), alt, font=F("CormorantGaramond-700-normal.ttf", 40), fill=T["ALT"], anchor="mm")


def _halka(img, harfler, durum, aktif, cx=540, cy=1140, R=418, r=None):
    d = ImageDraw.Draw(img)
    n = len(harfler)
    r = r or (70 if n <= 10 else 54)
    for i, h in enumerate(harfler):
        a = -math.pi / 2 + 2 * math.pi * i / n
        x, y = cx + R * math.cos(a), cy + R * math.sin(a)
        st = durum.get(h, "bekliyor")
        if i == aktif:
            st = "aktif"
        fill, line, tc = {"bekliyor": (T["STAR"], ALTIN, T["STAR_TXT"]), "aktif": (ALTIN_A, BORDO, LACI),
                         "dogru": (YESIL, LACI, KREM), "yanlis": (BORDO, LACI, KREM)}[st]
        _yildiz(d, x, y, r + 8, fill=ALTIN if st != "dogru" else T['DISC'], n=8, ic=0.82)
        _yildiz(d, x, y, r, fill=fill, outline=line, w=3, n=8, ic=0.82)
        d.text((x * S, (y + 4) * S), h, font=F("Montserrat-800.ttf", 56 if n <= 10 else 44), fill=tc, anchor="mm")


def _merkez(img, cx=540, cy=1140, R=300):
    d = ImageDraw.Draw(img)
    d.ellipse([(cx - R - 10) * S, (cy - R - 10) * S, (cx + R + 10) * S, (cy + R + 10) * S], fill=ALTIN)
    d.ellipse([(cx - R) * S, (cy - R) * S, (cx + R) * S, (cy + R) * S], fill=T['DISC'])
    d.ellipse([(cx - R + 14) * S, (cy - R + 14) * S, (cx + R - 14) * S, (cy + R - 14) * S], outline=(120, 100, 52), width=2 * S)
    # üstte sivri kemer (mihrap) süsü
    _yildiz(d, cx, cy - R + 46, 18, fill=ALTIN_A, n=8)


def _satirlar(d, metin, font, genislik):
    sat, cur = [], ""
    for k in metin.split():
        t = (cur + " " + k).strip()
        if d.textlength(t, font=font) <= genislik * S:
            cur = t
        else:
            sat.append(cur); cur = k
    if cur:
        sat.append(cur)
    return sat


def kart(path, bolum, alt, harfler, mod="giris", aktif=-1, durum=None, soru=None, say=3, cevap=None, puan=None):
    img = _arka()
    _cerceve(img)
    _tepe(img, bolum, alt)
    _halka(img, harfler, durum or {}, aktif)
    _merkez(img)
    d = ImageDraw.Draw(img)
    cx, cy = 540, 1140
    if mod == "giris":
        d.text((cx * S, (cy - 70) * S), "Hazır mısın?", font=F("CormorantGaramond-700-normal.ttf", 84), fill=ALTIN_A, anchor="mm")
        d.text((cx * S, (cy + 20) * S), f"{len(harfler)} harf, {len(harfler)} soru", font=F("Montserrat-700.ttf", 40), fill=KREM, anchor="mm")
        d.text((cx * S, (cy + 90) * S), "Osmanlı'ya yolculuk başlıyor!", font=F("CormorantGaramond-600-normal.ttf", 38), fill=(214, 200, 168), anchor="mm")
    elif mod == "soru":
        h = harfler[aktif]
        d.text((cx * S, (cy - 178) * S), h, font=F("Montserrat-800.ttf", 64), fill=ALTIN_A, anchor="mm")
        f = F("CormorantGaramond-700-normal.ttf", 50)
        sat = _satirlar(d, soru, f, 440)
        adim = 62
        if len(sat) > 3:
            f = F("CormorantGaramond-700-normal.ttf", 42); sat = _satirlar(d, soru, f, 470); adim = 50
        y0 = cy - 20 - (len(sat) - 1) * adim / 2
        for i, s in enumerate(sat):
            d.text((cx * S, (y0 + i * adim) * S), s, font=f, fill=KREM, anchor="mm")
        if say:   # say=None: soru okunuyor, sayaç henüz başlamadı (yay tam, rakam yok)
            d.text((cx * S, (cy + 200) * S), str(say), font=F("Montserrat-800.ttf", 84), fill=ALTIN_A, anchor="mm")
        # geri sayım yayı
        R = 308
        d.arc([(cx - R) * S, (cy - R) * S, (cx + R) * S, (cy + R) * S], start=-90, end=-90 + 360 * (say or 3) / 3, fill=ALTIN_A, width=9 * S)
    elif mod == "cevap":
        d.text((cx * S, (cy - 110) * S), "Doğru cevap", font=F("CormorantGaramond-600-normal.ttf", 40), fill=(214, 200, 168), anchor="mm")
        f = F("Montserrat-800.ttf", 58 if len(cevap) < 14 else 46)
        d.text((cx * S, cy * S), cevap.upper().replace("I", "I").replace("i", "İ") if False else cevap, font=f, fill=ALTIN_A, anchor="mm")
        d.line(_p([(cx - 34, cy + 112), (cx - 10, cy + 138), (cx + 38, cy + 82)]), fill=(120, 214, 160), width=12 * S, joint="curve")
    elif mod == "puan":
        d.text((cx * S, (cy - 95) * S), "Kaç harf bildin?", font=F("CormorantGaramond-700-normal.ttf", 62), fill=ALTIN_A, anchor="mm")
        d.text((cx * S, (cy - 10) * S), f"?/{len(harfler)}", font=F("Montserrat-800.ttf", 92), fill=KREM, anchor="mm")
        d.text((cx * S, (cy + 80) * S), "Puanını yorumlara yaz", font=F("CormorantGaramond-600-normal.ttf", 40), fill=(214, 200, 168), anchor="mm")
        d.rounded_rectangle([(cx - 150) * S, (cy + 150) * S, (cx + 150) * S, (cy + 220) * S], radius=35 * S, fill=ALTIN_A)
        d.text((cx * S, (cy + 185) * S), "TAKİP ET", font=F("Montserrat-800.ttf", 34), fill=(14, 30, 60), anchor="mm")
    if mod != "puan":
        d.text((cx * S, 1640 * S), "Cevabı sen söyle, kaç harf bildiğini say!", font=F("CormorantGaramond-600-normal.ttf", 38), fill=T["FOOT"], anchor="mm")
    if mod == "puan":
        d.text((cx * S, 1640 * S), "Sıradaki bölüm için takipte kal!", font=F("CormorantGaramond-600-normal.ttf", 38), fill=T["FOOT"], anchor="mm")
    d.text((cx * S, 1790 * S), "@kabulkapisi", font=F("Montserrat-700.ttf", 36), fill=ALTIN, anchor="mm")
    img = img.convert("RGB").resize((W, H), Image.LANCZOS)
    img.save(path, "JPEG", quality=94)
    return path
