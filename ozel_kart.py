"""Özel gün kartları (1080x1920): kandil, Ramazan, bayram, Hicri takvim günleri. Her şey kodla çizilir (telifsiz)."""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from cuma_kart import _f, _wrap, _orta, W, H, HERE

ALTIN = (240, 200, 110)
ALTIN2 = (255, 228, 160)
KREM = (250, 244, 228)

TEMA = {
    "kandil":  dict(ust="MÜBAREK GECE", zemin=[(8, 10, 38), (34, 26, 80), (16, 12, 44)], yazi=KREM, vurgu=ALTIN, siluet=(6, 6, 20)),
    "ramazan": dict(ust="RAMAZAN-I ŞERİF", zemin=[(4, 44, 52), (10, 78, 78), (6, 30, 40)], yazi=KREM, vurgu=ALTIN, siluet=(3, 22, 30)),
    "bayram":  dict(ust="BAYRAM", zemin=[(252, 236, 196), (250, 214, 150), (232, 180, 110)], yazi=(20, 70, 52), vurgu=(168, 112, 20), siluet=(22, 84, 62)),
    "acik":    dict(ust="", zemin=[(255, 250, 236), (252, 240, 210), (246, 224, 182)], yazi=(52, 38, 22), vurgu=(176, 120, 24), siluet=(0, 0, 0)),
    "hicri":   dict(ust="HİCRİ TAKVİM", zemin=[(20, 34, 74), (120, 78, 98), (244, 168, 96)], yazi=KREM, vurgu=ALTIN2, siluet=(44, 22, 34)),
}
# özel gün anahtarı -> tema
TEMA_ESLE = {"ramazan_ev": "ramazan", "ramazan_1": "ramazan", "arefe_ramazan": "ramazan",
             "bayram_r1": "bayram", "bayram_r2": "bayram", "bayram_k1": "bayram", "bayram_k2": "bayram",
             "asure": "hicri", "hicri_yilbasi": "hicri", "zilhicce": "hicri", "arefe_kurban": "hicri",
             "recep": "kandil", "saban": "kandil"}


def _gradyan(renkler):
    y = np.linspace(0, 1, H)
    dur = [0, 0.55, 1.0]
    c = np.stack([np.interp(y, dur, [r[k] for r in renkler]) for k in range(3)], axis=1)[:, None, :]
    return Image.fromarray(np.repeat(c, W, axis=1).astype("uint8"), "RGB").convert("RGBA")


def _parilti(img, cx, cy, r, renk, al=120):
    g = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(g)
    for k, a in ((1.0, 0.25), (0.65, 0.4), (0.35, 0.7)):
        gd.ellipse([cx - r * k, cy - r * k, cx + r * k, cy + r * k], fill=renk + (int(al * a),))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(r / 3)))


def _yildizlar(img, n, seed, ymax=1100, renk=(255, 244, 214)):
    r = random.Random(seed)
    k = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(k)
    for _ in range(n):
        x, y, s = r.randint(0, W), r.randint(0, ymax), r.choice((1, 1, 2, 2, 3))
        d.ellipse([x - s, y - s, x + s, y + s], fill=renk + (r.randint(110, 230),))
    img.alpha_composite(k)
    img.alpha_composite(k.filter(ImageFilter.GaussianBlur(3)))


def _hilal(img, cx, cy, R, renk=ALTIN, yildiz=True):
    m = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(m)
    md.ellipse([cx - R, cy - R, cx + R, cy + R], fill=255)
    md.ellipse([cx - R + R * 0.42, cy - R * 0.92, cx + R + R * 0.42 - R * 0.08, cy + R * 0.92], fill=0)
    kat = Image.new("RGBA", img.size, renk + (255,))
    # üstten alta altın geçişi
    gr = np.linspace(1.0, 0.72, H)[:, None, None]
    arr = np.array(kat).astype(float)
    arr[..., :3] *= gr
    kat = Image.fromarray(arr.astype("uint8"), "RGBA")
    kat.putalpha(m)
    _parilti(img, cx - R * 0.2, cy, R * 1.5, renk, 90)
    img.alpha_composite(kat)
    if yildiz:
        _yildiz(img, cx + R * 0.62, cy - R * 0.12, R * 0.2, renk)


def _yildiz(img, cx, cy, R, renk, kose=8, ic=0.5):
    pts = []
    for i in range(kose * 2):
        a = math.pi * i / kose - math.pi / 2
        rr = R if i % 2 == 0 else R * ic
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    k = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(k).polygon(pts, fill=renk + (255,))
    _parilti(img, cx, cy, R * 1.8, renk, 80)
    img.alpha_composite(k)


def _egri(pts, n=14):
    """Kontrol noktalarından yumuşak (Catmull-Rom) eğri."""
    out = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                   + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    out.append(pts[-1])
    return out


def _fener(img, x, y, boy, renk=ALTIN, cam=(255, 190, 90)):
    """Osmanlı tarzı asılı fener: soğan kubbeli kapak, kafesli parlak gövde, püsküllü taban (3x çizim, yumuşak kenar)."""
    S = 3
    w = int(boy * 0.62)
    cw, ch = w * S + 80, int(boy * 1.25) * S
    k = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(k)
    cx = cw // 2
    u = boy * S / 100.0          # birim
    G = renk + (255,)
    GK = tuple(int(c * 0.62) for c in renk) + (255,)
    # ip halkası
    d.ellipse([cx - 5 * u, 0, cx + 5 * u, 10 * u], outline=G, width=max(3, int(1.4 * u)))
    # soğan kubbeli kapak
    ust = 12 * u
    sag = [(cx, ust), (cx + 5 * u, ust + 6 * u), (cx + 15 * u, ust + 14 * u), (cx + 22 * u, ust + 24 * u), (cx + 24 * u, ust + 30 * u)]
    sol = [(2 * cx - px, py) for px, py in sag]
    d.polygon(_egri(sol[::-1][::-1])[::-1] + _egri(sag), fill=G) if False else None
    cap = _egri(sag) + _egri([(2 * cx - px, py) for px, py in sag[::-1]])
    d.polygon(cap, fill=G)
    d.ellipse([cx - 3 * u, ust - 5 * u, cx + 3 * u, ust + 1 * u], fill=G)           # alem topu
    d.rectangle([cx - 25 * u, ust + 30 * u, cx + 25 * u, ust + 35 * u], fill=GK)       # üst bilezik
    # gövde (hafif bombeli cam)
    gy0, gy1 = ust + 35 * u, ust + 92 * u
    sagc = [(cx + 24 * u, gy0), (cx + 28 * u, gy0 + 20 * u), (cx + 26 * u, gy0 + 40 * u), (cx + 19 * u, gy1)]
    govde = _egri(sagc) + _egri([(2 * cx - px, py) for px, py in sagc[::-1]])
    m = Image.new("L", k.size, 0)
    ImageDraw.Draw(m).polygon(govde, fill=255)
    cr = np.zeros((ch, cw, 4), dtype="uint8")
    t = np.clip((np.arange(ch) - gy0) / (gy1 - gy0), 0, 1)[:, None]
    for j, (a, bb) in enumerate(zip((255, 236, 150), cam)):
        cr[..., j] = (a * (1 - t * 0.55) + bb * (t * 0.55)).repeat(cw, axis=1).astype("uint8")
    cr[..., 3] = 255
    cam_img = Image.fromarray(cr, "RGBA")
    cam_img.putalpha(m)
    k.alpha_composite(cam_img)
    d = ImageDraw.Draw(k)
    # kafes: iki dikey + yatay bilezik + sekiz köşeli yıldız
    for dx in (-13, 0, 13):
        d.line([(cx + dx * u, gy0), (cx + dx * 1.1 * u, gy1)], fill=GK, width=max(3, int(1.1 * u)))
    for fy in (gy0 + 18 * u, gy0 + 38 * u):
        d.line([(cx - 27 * u, fy), (cx + 27 * u, fy)], fill=GK, width=max(3, int(1.1 * u)))
    yc, R = gy0 + 28 * u, 7 * u
    pts = [(cx + (R if i % 2 == 0 else R * 0.45) * math.cos(math.pi * i / 8 - math.pi / 2), yc + (R if i % 2 == 0 else R * 0.45) * math.sin(math.pi * i / 8 - math.pi / 2)) for i in range(16)]
    d.polygon(pts, fill=GK)
    d.line(govde + [govde[0]], fill=G, width=max(4, int(1.4 * u)))
    # alt bilezik, taban, püskül
    d.rectangle([cx - 21 * u, gy1, cx + 21 * u, gy1 + 5 * u], fill=GK)
    d.polygon([(cx - 21 * u, gy1 + 5 * u), (cx + 21 * u, gy1 + 5 * u), (cx + 9 * u, gy1 + 16 * u), (cx - 9 * u, gy1 + 16 * u)], fill=G)
    d.line([(cx, gy1 + 16 * u), (cx, gy1 + 24 * u)], fill=G, width=max(3, int(1.2 * u)))
    d.polygon([(cx, gy1 + 22 * u), (cx + 4 * u, gy1 + 32 * u), (cx - 4 * u, gy1 + 32 * u)], fill=G)
    k = k.resize((cw // S, ch // S), Image.LANCZOS)
    # ip + parıltı
    d0 = ImageDraw.Draw(img, "RGBA")
    d0.line([(x, 0), (x, y + 6)], fill=renk + (190,), width=3)
    _parilti(img, x, y + boy * 0.55, boy * 0.95, cam, 120)
    img.alpha_composite(k, (int(x - k.width / 2), int(y)))


def _ark(d, cx, ytaban, gen, yuk, renk):
    """Sivri kemerli pencere."""
    d.rectangle([cx - gen / 2, ytaban - yuk * 0.55, cx + gen / 2, ytaban], fill=renk)
    d.polygon(_egri([(cx - gen / 2, ytaban - yuk * 0.55), (cx - gen * 0.42, ytaban - yuk * 0.85), (cx, ytaban - yuk), (cx + gen * 0.42, ytaban - yuk * 0.85), (cx + gen / 2, ytaban - yuk * 0.55)], 8), fill=renk)


def _kubbe2(d, cx, taban, gen, yuk, renk, alem=True):
    """Yumuşak profilli kubbe + alem."""
    pts = _egri([(cx - gen / 2, taban), (cx - gen * 0.47, taban - yuk * 0.5), (cx - gen * 0.3, taban - yuk * 0.86), (cx, taban - yuk), (cx + gen * 0.3, taban - yuk * 0.86), (cx + gen * 0.47, taban - yuk * 0.5), (cx + gen / 2, taban)], 12)
    d.polygon(pts, fill=renk)
    if alem:
        d.rectangle([cx - 2.5, taban - yuk - 40, cx + 2.5, taban - yuk + 4], fill=renk)
        d.ellipse([cx - 9, taban - yuk - 58, cx + 9, taban - yuk - 40], fill=renk)
        d.polygon([(cx, taban - yuk - 82), (cx + 5, taban - yuk - 58), (cx - 5, taban - yuk - 58)], fill=renk)


def _minare2(d, cx, taban, boy, renk, gen=26):
    """İnce gövde, iki şerefe, sivri külah."""
    top = taban - boy
    d.polygon([(cx - gen / 2, taban + 300), (cx - gen * 0.36, top), (cx + gen * 0.36, top), (cx + gen / 2, taban + 300)], fill=renk)
    for oran, gw in ((0.34, 1.0), (0.12, 0.82)):   # alt ve üst şerefe
        yy = top + boy * oran
        d.rectangle([cx - gen * (0.95 * gw), yy, cx + gen * (0.95 * gw), yy + 11], fill=renk)
        d.polygon([(cx - gen * 0.95 * gw, yy + 11), (cx + gen * 0.95 * gw, yy + 11), (cx + gen * 0.5, yy + 30), (cx - gen * 0.5, yy + 30)], fill=renk)
        for sx in (-1, -0.5, 0, 0.5, 1):
            d.rectangle([cx + gen * 0.9 * gw * sx - 1.5, yy - 14, cx + gen * 0.9 * gw * sx + 1.5, yy], fill=renk)
    d.polygon([(cx - gen * 0.62, top + 4), (cx + gen * 0.62, top + 4), (cx, top - gen * 3.8)], fill=renk)
    d.ellipse([cx - 4, top - gen * 3.8 - 12, cx + 4, top - gen * 3.8 - 3], fill=renk)


def _siluet(img, renk, pencere=(255, 196, 96)):
    S = 2
    zem = img.getpixel((W // 2, 1500))[:3]
    uzak = tuple(int(renk[i] * 0.5 + zem[i] * 0.5) for i in range(3))
    tb = 1800
    # ufuk ışıması: kubbenin arkasında yumuşak altın hâle
    _parilti(img, 540, tb - 220, 520, (255, 196, 110), 70)
    # uzak katman (derinlik)
    uz = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    for cx, g, yk in ((215, 170, 80), (865, 170, 80), (40, 130, 56), (1040, 130, 56)):
        _kubbe2(ImageDraw.Draw(uz), cx * S, (tb - 20) * S, g * S, yk * S, uzak + (255,), False)
    for cx in (300, 780):
        _minare2(ImageDraw.Draw(uz), cx * S, (tb - 10) * S, 300 * S, uzak + (255,), 16 * S)
    img.alpha_composite(uz.resize((W, H), Image.LANCZOS))
    # ön katman: ana kubbe + kademeli yarım kubbeler (Sultanahmet düzeni)
    on = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    od = ImageDraw.Draw(on)
    R = renk + (255,)
    q = lambda v: v * S
    for cx in (110, 970):                                                 # ince, uzun minareler
        _minare2(od, q(cx), q(tb + 10), q(470), R, q(24))
    for cx in (262, 818):
        _minare2(od, q(cx), q(tb + 10), q(330), R, q(18))
    for cx, g, yk in ((205, 190, 82), (875, 190, 82)):                    # dış yarım kubbeler
        _kubbe2(od, q(cx), q(tb + 6), q(g), q(yk), R, False)
    for cx, g, yk in ((345, 250, 128), (735, 250, 128)):                  # iç yarım kubbeler
        _kubbe2(od, q(cx), q(tb - 28), q(g), q(yk), R, False)
    od.rectangle([q(355), q(tb - 150), q(725), q(tb + 40)], fill=R)         # kasnak
    _kubbe2(od, q(540), q(tb - 150), q(380), q(205), R)                   # ana kubbe + alem
    for cx in (395, 685):                                                   # kasnak payandaları
        od.rectangle([q(cx - 10), q(tb - 165), q(cx + 10), q(tb - 100)], fill=R)
    od.rectangle([0, q(tb), W * S, H * S], fill=R)
    on = on.resize((W, H), Image.LANCZOS)
    img.alpha_composite(on)
    # üst kenarlara ince ışık (hacim hissi)
    kenar = on.split()[3].filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1.2))
    ay = Image.new("RGBA", (W, H), pencere + (0,))
    ay.putalpha(kenar.point(lambda v: min(90, v)))
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rectangle([0, 0, W, tb - 20], fill=255)
    ay.putalpha(Image.composite(ay.split()[3], Image.new("L", (W, H), 0), m))
    img.alpha_composite(ay)
    # parlayan kemerli pencereler
    pc = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pc)
    for cx in (440, 490, 540, 590, 640):                                   # kasnak
        _ark(pd, q(cx), q(tb - 70), q(20), q(66), pencere + (235,))
    for cx in (300, 360, 420, 660, 720, 780):                              # orta kat
        _ark(pd, q(cx), q(tb - 8), q(22), q(62), pencere + (225,))
    for cx in (170, 225, 855, 910):
        _ark(pd, q(cx), q(tb - 2), q(18), q(46), pencere + (215,))
    pc = pc.resize((W, H), Image.LANCZOS)
    img.alpha_composite(pc.filter(ImageFilter.GaussianBlur(6)))
    img.alpha_composite(pc)


def _ayrac(d, y, renk):
    d.line([(W / 2 - 250, y), (W / 2 - 40, y)], fill=renk + (200,), width=2)
    d.line([(W / 2 + 40, y), (W / 2 + 250, y)], fill=renk + (200,), width=2)
    d.polygon([(W / 2, y - 12), (W / 2 + 12, y), (W / 2, y + 12), (W / 2 - 12, y)], fill=renk + (255,))


def _logo(img, y=110):
    p = os.path.join(HERE, "gorseller", "logo.png")
    if not os.path.exists(p):
        return
    lg = Image.open(p).convert("RGBA").resize((130, 130))
    m = Image.new("L", lg.size, 0)
    ImageDraw.Draw(m).ellipse([0, 0, 129, 129], fill=255)
    lg.putalpha(m)
    halka = Image.new("RGBA", (146, 146), (0, 0, 0, 0))
    ImageDraw.Draw(halka).ellipse([0, 0, 145, 145], fill=ALTIN + (255,))
    halka.alpha_composite(lg, (8, 8))
    img.alpha_composite(halka, ((W - 146) // 2, y))


def _sus(img, tema):
    t = TEMA[tema]
    if tema in ("kandil", "ramazan"):
        _yildizlar(img, 260, 3, 1250)
        _hilal(img, 800 if tema == "ramazan" else 300, 430, 150)
        for x, y, b in ((90, 90, 250), (1000, 150, 210)) if tema == "ramazan" else ((960, 50, 270), (840, 40, 190), (110, 60, 210)):
            _fener(img, x, y, b)
        _siluet(img, t["siluet"])
    elif tema == "hicri":
        _yildizlar(img, 120, 5, 520)
        _hilal(img, 810, 440, 130)
        _parilti(img, 540, 1640, 700, (255, 188, 96), 150)
        _siluet(img, t["siluet"], (255, 214, 130))
    else:   # bayram: altın yıldız patlamaları + bayrak girlandı
        r = random.Random(9)
        for _ in range(26):
            x, y = r.randint(40, W - 40), r.randint(520, 1500)
            if 130 < x < 950 and 560 < y < 1500:
                x = r.choice((r.randint(30, 120), r.randint(960, 1050)))
            _yildiz(img, x, y, r.randint(10, 26), r.choice(((200, 140, 40), (22, 94, 70), (230, 170, 60))), 8, 0.42)
        d = ImageDraw.Draw(img, "RGBA")
        renk = [(22, 94, 70), (200, 140, 40), (14, 120, 112), (170, 60, 60)]
        for sira, (y0, y1) in enumerate(((60, 150), (150, 210))):
            pass
        pts = [(x, 40 + 70 * math.sin(math.pi * x / W)) for x in range(-20, W + 40, 20)]
        d.line(pts, fill=(120, 80, 20, 255), width=3)
        for i, (x, y) in enumerate(pts[::2]):
            c = renk[i % 4]
            d.polygon([(x - 26, y), (x + 26, y), (x, y + 74)], fill=c + (255,))
        _hilal(img, 540, 330, 120, (200, 140, 40))
        _siluet(img, t["siluet"], (255, 226, 150))


def kart(path, metin, baslik, tema="kandil", kaynak=None):
    t = TEMA[tema]
    img = _gradyan(t["zemin"])
    _sus(img, tema)
    _logo(img, 470 if tema in ("kandil", "ramazan", "hicri", "bayram") else 110)
    d = ImageDraw.Draw(img)
    y = 640
    fu = _f("Montserrat-700.ttf", 34)
    ust = " ".join(t["ust"])
    _orta(d, y, ust, fu, t["vurgu"])
    y += 70
    for sz in (170, 150, 130, 112, 96):
        fb = _f("GreatVibes.ttf", sz)
        if d.textlength(baslik, font=fb) <= W - 150:
            break
    h = _orta(d, y - 10, baslik, fb, t["vurgu"])
    y += h + 50
    _ayrac(d, y, t["vurgu"])
    y += 60
    for sz in (68, 64, 60, 56, 52, 48, 44):
        fm = _f("CormorantGaramond-700-normal.ttf", sz)
        sat = _wrap(d, metin, fm, W - 220)
        lh = int(sz * 1.32)
        if y + len(sat) * lh <= 1400 - (60 if kaynak else 0):
            break
    for s in sat:
        _orta(d, y, s, fm, t["yazi"])
        y += lh
    if kaynak:
        _orta(d, y + 16, "— " + kaynak, _f("CrimsonPro-600.ttf", 34), t["vurgu"])
    __import__("brand").imza(d, H - 110, _f("CrimsonPro-600.ttf", 40), ALTIN2 if tema != "bayram" else KREM)
    img.convert("RGB").save(path, "JPEG", quality=95)
    return path


if __name__ == "__main__":
    os.makedirs("/tmp/ozel2", exist_ok=True)
    kart("/tmp/ozel2/kandil.jpg", "Regaip Kandiliniz mübarek olsun. Üç ayların bu ilk kandilinde Rabbim bu satırları okuyanın dualarını kabul etsin; Recep'i ve Şaban'ı bereketli kılıp hepimizi sağlıkla Ramazan'a ulaştırsın.", "Regaip Kandili", "kandil")
    kart("/tmp/ozel2/ramazan.jpg", "Ramazan geldiğinde cennet kapıları açılır, cehennem kapıları kapanır. Şeytanlar da bağlanır.", "Hayırlı Ramazanlar", "ramazan", "Müslim, Sıyâm, 1; Buhârî, Savm, 5")
    kart("/tmp/ozel2/bayram.jpg", "Ramazan Bayramınız mübarek olsun. Bayramlar küsleri barıştırsın, gönülleri birleştirsin. Rabbim tuttuğumuz oruçları ve kıldığımız namazları kabul etsin.", "Ramazan Bayramı", "bayram")
    kart("/tmp/ozel2/hicri.jpg", "Resûlullah Âşûrâ gününde oruç tutar ve oruç tutmayı emrederdi. Âşûrâ orucunun geçen senenin günahlarına kefâret olacağı bildirilmiştir.", "Aşure Günü", "hicri", "Buhârî, Savm, 69; Müslim, Sıyâm, 197")


# ---------------------------------------------------------------- hazır görselli (kullanıcının sanat çalışmaları) kartlar
ORTA = os.path.join(HERE, "gorseller", "ozel")
FOTO = {   # anahtar -> görsel(ler) ve renkler
    "ramazan": dict(sanat="ramazan.png", ust="RAMAZAN-I ŞERİF", yazi=KREM, vurgu=ALTIN),
    "bayram":  dict(sanat="bayram.png", ust="BAYRAM", yazi=(20, 70, 52), vurgu=(160, 108, 20), acik=True),
    "kandil":  dict(sanat="kandil.png", ust="MÜBAREK GECE", yazi=KREM, vurgu=ALTIN),
    "kadir":   dict(sanat="kadir.png", alt="kadir_cami.png", ust="MÜBAREK GECE", yazi=KREM, vurgu=ALTIN),
    "mevlid":  dict(sanat="mevlid.png", ust="MÜBAREK GECE", yazi=KREM, vurgu=ALTIN2, gul=True),
    "asure":   dict(sanat="asure.png", ust="AŞURE GÜNÜ", yazi=KREM, vurgu=ALTIN2),
}
FOTO_ESLE = {"ramazan_ev": "ramazan", "ramazan_1": "ramazan", "arefe_ramazan": "ramazan",
             "bayram_r1": "bayram", "bayram_r2": "bayram", "bayram_k1": "bayram", "bayram_k2": "bayram",
             "asure": "asure", "recep": "kandil", "saban": "kandil"}   # kandiller: kandil_tarihleri anahtarıyla (regaip/mirac/berat/kadir/mevlid) eşleşir
from PIL import ImageFilter as _IF


def _kenar_renk(im, taraf="alt"):
    a = np.array(im.convert("RGB")).astype(float)
    sat = {"alt": a[-6:, :, :], "ust": a[:6, :, :]}[taraf]
    return tuple(int(v) for v in sat.reshape(-1, 3).mean(axis=0))


def _buyut(im, genislik):
    h = int(im.height * genislik / im.width)
    return im.resize((genislik, h), Image.LANCZOS).filter(_IF.UnsharpMask(radius=2, percent=70, threshold=2))


def _yumusak(art, ust=0.0, alt=0.3, yan=0.0):
    """Sanatın kenarlarını şeffafa soldurur."""
    w, h = art.size
    m = np.ones((h, w), dtype=float)
    yy = np.linspace(0, 1, h)[:, None]
    if alt: m *= np.clip((1 - yy) / alt, 0, 1)
    if ust: m *= np.clip(yy / ust, 0, 1)
    if yan:
        xx = np.linspace(0, 1, w)[None, :]
        m *= np.clip(xx / yan, 0, 1) * np.clip((1 - xx) / yan, 0, 1)
    art = art.convert("RGBA")
    art.putalpha(Image.fromarray((m * 255).astype("uint8"), "L"))
    return art


def foto_kart(path, metin, baslik, anahtar, kaynak=None):
    t = FOTO[anahtar]
    art = Image.open(os.path.join(ORTA, t["sanat"])).convert("RGB")
    acik = t.get("acik")
    if t.get("gul"):   # gül: küçük sanat, dairesel soldurma
        ust_renk, alt_renk = _kenar_renk(art, "ust"), _kenar_renk(art, "alt")
        arka = np.linspace(0, 1, H)[:, None, None]
        bg = np.concatenate([np.array(ust_renk) * (1 - arka) + np.array((24, 28, 70)) * arka], axis=1).repeat(W, axis=1)
        img = Image.fromarray(bg.astype("uint8"), "RGB").convert("RGBA")
        b = _buyut(art, 700)
        m = Image.new("L", b.size, 0)
        ImageDraw.Draw(m).ellipse([20, 10, b.width - 20, b.height - 10], fill=255)
        b = b.convert("RGBA"); b.putalpha(m.filter(_IF.GaussianBlur(60)))
        img.alpha_composite(b, ((W - b.width) // 2, 60))
        art_alt = 60 + b.height
    else:
        b = _buyut(art, W)
        if b.height > 760:   # uzun sanat: ortadan kırp, metne yer kalsın
            fazla = b.height - 760
            b = b.crop((0, int(fazla * 0.35), W, int(fazla * 0.35) + 760))
        ust_renk = _kenar_renk(b, "alt")
        alt_renk = tuple(int(c * (0.93 if acik else 0.55)) for c in ust_renk)
        y = np.linspace(0, 1, H)[:, None, None]
        c0, c1 = np.array(ust_renk), np.array(alt_renk)
        bg = (c0 * (1 - y) + c1 * y).repeat(W, axis=1)
        img = Image.fromarray(bg.astype("uint8"), "RGB").convert("RGBA")
        img.alpha_composite(_yumusak(b, alt=0.28), (0, 0))
        art_alt = b.height
        if t.get("alt"):   # Kadir: altta cami silüeti
            c = _buyut(Image.open(os.path.join(ORTA, t["alt"])).convert("RGB"), W)
            img.alpha_composite(_yumusak(c, ust=0.45, alt=0.0), (0, H - c.height))
    alt_sinir = 1500 if not t.get("alt") else 1250
    ust_sinir = (art_alt - 40) if not t.get("gul") else art_alt - 10

    def ciz(img, y0, yaz):
        d = ImageDraw.Draw(img)
        y = y0
        if yaz:
            _logo(img, y)
        y += 146 + 50
        _orta(d, y, " ".join(t["ust"]), _f("Montserrat-700.ttf", 34), t["vurgu"]) if yaz else None
        y += 70
        for sz in (170, 150, 130, 112, 96):
            fb = _f("GreatVibes.ttf", sz)
            if d.textlength(baslik, font=fb) <= W - 150:
                break
        hh = d.textbbox((0, 0), baslik, font=fb)
        if yaz:
            _orta(d, y - 10, baslik, fb, t["vurgu"])
        y += (hh[3] - hh[1]) + 50
        if yaz:
            _ayrac(d, y, t["vurgu"])
        y += 60
        for sz in (70, 66, 62, 58, 54, 50, 46, 42):
            fm = _f("CormorantGaramond-700-normal.ttf", sz)
            sat = _wrap(d, metin, fm, W - 220)
            lh = int(sz * 1.34)
            if len(sat) * lh <= max(260, min(520, alt_sinir - ust_sinir - 520)):
                break
        for sx in sat:
            if yaz:
                d.text((W / 2, y), sx, font=fm, fill=t["yazi"], anchor="ma")
            y += lh
        if kaynak:
            if yaz:
                _orta(d, y + 16, "— " + kaynak, _f("CrimsonPro-600.ttf", 36), t["vurgu"])
            y += 70
        return y

    kullan = ciz(Image.new("RGBA", (W, H)), 0, False)
    y0 = ust_sinir + max(0, (alt_sinir - ust_sinir - kullan) / 2)
    ciz(img, int(y0), True)
    d = ImageDraw.Draw(img)
    __import__("brand").imza(d, H - 100, _f("CrimsonPro-600.ttf", 40), (120, 80, 20) if acik else ALTIN2)
    img.convert("RGB").save(path, "JPEG", quality=95)
    return path


def uret(path, anahtar, metin, baslik, kaynak=None, cift=None):
    """Özel gün / kandil anahtarına göre uygun kartı üretir (hazır görselli varsa o, yoksa kodla çizilen)."""
    if cift:
        return cift_kart(path, ("EVLATLARIMIZ İÇİN",), [(c["baslik"], c["metin"]) for c in cift], "acik")
    f = anahtar if anahtar in FOTO else ("kandil" if anahtar in ("regaip", "mirac", "berat") else FOTO_ESLE.get(anahtar))
    if f in FOTO:
        return foto_kart(path, metin, baslik, f, kaynak)
    return kart(path, metin, baslik, TEMA_ESLE.get(anahtar, "kandil"), kaynak)


def cift_kart(path, ust, bolumler, tema="kandil"):
    """İki başlıklı tek kart (ör. 'Oğlum için dua' + 'Kızım için dua'). bolumler=[(baslik, metin), ...]"""
    t = TEMA[tema]
    img = _gradyan(t["zemin"])
    if tema == "acik":
        _parilti(img, 540, 200, 420, (255, 214, 130), 110)
        _yildizlar(img, 90, 7, 480, renk=(214, 160, 60))
        _hilal(img, 880, 330, 105, renk=(206, 150, 40))
        _parilti(img, 540, 1900, 600, (250, 200, 120), 120)
    else:
        _yildizlar(img, 150, 7, 480)
        _hilal(img, 880, 330, 105)
    _logo(img, 120)
    d = ImageDraw.Draw(img)
    _orta(d, 318, " ".join(ust), _f("Montserrat-700.ttf", 32), t["vurgu"])
    y = 400
    for i, (baslik, metin) in enumerate(bolumler):
        for sz in (120, 110, 100, 90):
            fb = _f("GreatVibes.ttf", sz)
            if d.textlength(baslik, font=fb) <= W - 200:
                break
        _orta(d, y, baslik, fb, t["vurgu"])
        y += 172
        for sz in (54, 50, 46, 42):
            fm = _f("CormorantGaramond-700-normal.ttf", sz)
            sat = _wrap(d, metin, fm, W - 190)
            if len(sat) * int(sz * 1.36) <= 430:
                break
        for s in sat:
            d.text((W / 2, y), s, font=fm, fill=t["yazi"], anchor="ma")
            y += int(sz * 1.36)
        y += 30
        if i < len(bolumler) - 1:
            _ayrac(d, y, t["vurgu"])
            y += 58
    __import__("brand").imza(d, H - 100, _f("CrimsonPro-600.ttf", 40), t["vurgu"] if tema == "acik" else ALTIN2)
    img.convert("RGB").save(path, "JPEG", quality=95)
    return path
