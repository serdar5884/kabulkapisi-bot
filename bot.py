"""
Kabul Kapısı — Instagram dua botu

Her çalıştığında bugünün duasını seçer, kartını çizer ve Instagram'a paylaşır.
  Günde 4 paylaşım: 07:00 özel dua, 13:00 Kur'an duası, 17:00 özel dua, 21:00 hadis duası
  * Cuma sabahı      -> Cuma duası
  * Kandil akşamı    -> kandile özel dua (dualar.json > kandil_tarihleri)

Ortam değişkenleri:
  DRY_RUN=1        sadece kartı ve açıklamayı üretir, paylaşmaz
  MODE=post        (varsayılan) bugünün duasını paylaşır
  MODE=onizleme    önümüzdeki 3 günün (9 kart) kartlarını gorseller/onizleme/ içine çizer
  TARIH=2026-12-10 testi belirli bir güne göre yapar (YYYY-AA-GG)
  VAKIT=sabah|ogle|ikindi|aksam|ozet  boşsa Türkiye saatine göre seçilir
"""
import json
import os, re
import sys
from datetime import date, datetime, timedelta, timezone

import animasyon
import brand
import insta
import video

HERE = os.path.dirname(os.path.abspath(__file__))
TR_TZ = timezone(timedelta(hours=3))
DRY_RUN = os.getenv("DRY_RUN", "0") == "1"
ZORLA = os.getenv("ZORLA", "0") == "1"
# elle paylaşılacak vakitler (bot bu vakitleri atlar): "YYYY-AA-GG_vakit"
ELLE = {"2026-11-22_ozet"}   # elle paylaşılacak "YYYY-AA-GG_vakit" anahtarları (bot bunları atlar)
ELLE_VAKITLER = set(filter(None, os.getenv("ELLE_VAKITLER", "").split(",")))   # her gün elle paylaşılan vakitler (21:00 şablonlu Reels)
MODE = (os.getenv("MODE") or "post").strip().lower()
BASLANGIC = date(2026, 11, 11)          # sıralamanın başladığı gün
HISTORY_FILE = os.path.join(HERE, "gecmis.json")

with open(os.path.join(HERE, "dualar.json"), encoding="utf-8") as f:
    DB = json.load(f)

KANDIL_TAG = {"regaip": "#regaipkandili", "mirac": "#miraçkandili", "berat": "#beratkandili",
              "kadir": "#kadirgecesi", "mevlid": "#mevlidkandili"}


def bugun():
    t = os.getenv("TARIH", "").strip()
    return date.fromisoformat(t) if t else datetime.now(TR_TZ).date()


VAKITLER = ("sabah", "ogle", "ikindi", "aksam")
# her vaktin türü: sabah özel dua, öğle Kur'an duası, akşam hadis duası
VAKIT_HAVUZ = {"sabah": "ozel", "ogle": "kuran", "ikindi": "ozel", "aksam": "hadis"}
VAKIT_BASLIK = {"sabah": "Günün Duası", "ogle": "Kur'an'dan Bir Dua", "ikindi": "Günün Duası", "aksam": "Hadislerden Bir Dua"}
VAKIT_TAG = {"sabah": ["#gününduası", "#sabahduası"], "ogle": ["#kuran", "#ayet"], "ikindi": ["#gününduası"], "aksam": ["#hadis", "#akşamduası"]}


def vakit_bul():
    v = (os.getenv("VAKIT") or "").strip().lower()
    if v in VAKITLER or v == "ozet":
        return v
    saat = datetime.now(TR_TZ).hour
    return "sabah" if saat < 11 else ("ogle" if saat < 15 else ("ikindi" if saat < 19 else "aksam"))


def _tanri_yok(dua):
    """Hiçbir duada 'tanrı' kelimesi geçmesin (Allah / ilah kullanılır)."""
    if isinstance(dua, dict) and dua.get("metin"):
        m = re.sub(r"\b[Tt]anrı", "ilah", dua["metin"])
        if m != dua["metin"]:
            dua = dict(dua, metin=m)
    return dua


def sec(gun, vakit):
    r = _sec(gun, vakit)
    return (_tanri_yok(r[0]),) + tuple(r[1:])


def _sec(gun, vakit):
    """Günün ve vaktin duasını döndürür: (dua, tur, baslik, etiketler)."""
    og = DB.get("ozel_gunler", {}).get(gun.isoformat(), {}).get(vakit)   # bayram, arefe, Ramazan, Aşure vb. (Diyanet takvimi)
    if og and og in DB.get("ozel_gun", {}):
        k = DB["ozel_gun"][og]
        if k.get("cift"):   # iki duası tek kartta, her zamanki kart biçimiyle (kandil kartı değil)
            return k, "kandil", k["baslik"], list(k.get("etiket", []))
        return k, "kandil", k["baslik"], list(k.get("etiket", [])) + ["#dinigünler"]
    kandil = DB.get("kandil_tarihleri", {}).get(gun.isoformat())
    if vakit == "aksam" and kandil and kandil in DB["kandil"]:
        k = DB["kandil"][kandil]
        return k, "kandil", k["baslik"], [KANDIL_TAG.get(kandil, "#kandil"), "#kandilmesajları"]
    gecen = (gun - BASLANGIC).days
    if vakit == "sabah" and gun.weekday() == 4:   # Cuma sabahı
        cuma = DB["cuma"]
        return cuma[(gecen // 7) % len(cuma)], "cuma", "Hayırlı Cumalar", ["#hayırlıcumalar", "#cumamesajları"]
    zit = {"sabah": ("aksam",), "ikindi": ("sabah", "aksam"), "aksam": ("sabah",), "ogle": ("sabah", "aksam")}.get(vakit, ())
    havuz_adi = VAKIT_HAVUZ[vakit]
    if vakit in ("ogle", "aksam"):   # gün aşırı yer değiştirir: çift gün öğle Kur'an/akşam hadis, tek gün tersi
        havuz_adi = ("kuran", "hadis")[(gecen + (vakit == "aksam")) % 2]
    if vakit == "ikindi" and gun.weekday() != 4 and gecen % 2 == 1:   # tek günlerde ikindi de kaynaklı: ayet/hadis dönüşümlü
        havuz_adi = ("kuran", "hadis")[(gecen // 2) % 2]
    if havuz_adi in ("kuran", "hadis"):   # sıra her gün bir ilerler; öğleye akşam duası düşerse sonrakine geç
        liste = DB[havuz_adi]
        i = (gecen + (len(liste) // 2 if vakit == "ikindi" else 0)) % len(liste)   # ikindi, aynı günün öğle/akşamıyla aynı duaya düşmesin
        while liste[i].get("vakit") in zit:
            i = (i + 1) % len(liste)
        dua = liste[i]
        havuz = None
    else:
        havuz = [e for e in DB[havuz_adi] if e.get("vakit") not in zit]
    if havuz is None:
        pass
    elif havuz_adi == "ozel":   # günde 2 özel dua: sabah çift, ikindi tek sıradaki
        i = (gecen * 2 + (1 if vakit == "ikindi" else 0)) % len(havuz)
        dua = havuz[i]
        if vakit == "ikindi" and gun.weekday() != 4:   # aynı gün sabahla aynı konu gelmesin
            sabah = _sec(gun, "sabah")[0]
            while dua.get("tema") and dua.get("tema") == sabah.get("tema"):
                i = (i + 1) % len(havuz)
                dua = havuz[i]
    else:
        dua = havuz[gecen % len(havuz)]
    tema_tag = {"borç": ["#borçduası"], "hasta": ["#şifaduası"], "dert": ["#sıkıntıduası"],
                "çocuk": ["#evlatduası"], "aile": ["#aileduası"], "rızık": ["#rızıkduası"],
                "sınav": ["#sınavduası"], "yolculuk": ["#yolculukduası"], "kısmet": ["#kısmetduası"],
                "hasret": ["#hasretduası"], "gece": ["#geceduası"], "sabah": ["#sabahduası"],
                "şükür": ["#şükür"]}.get(dua.get("tema"), [])
    vtag = VAKIT_TAG[vakit]
    baslik = VAKIT_BASLIK[vakit]
    if havuz_adi == "kuran":
        vtag, baslik = ["#kuran", "#ayet"], "Kur'an'dan Bir Dua"
    elif havuz_adi == "hadis":
        vtag = (["#hadis"] if dua.get("tur") == "hadis" else ["#duaisteği"]) + (["#akşamduası"] if vakit == "aksam" else [])
        baslik = "Hadislerden Bir Dua" if dua.get("tur") == "hadis" else VAKIT_BASLIK["sabah"]
    tur = havuz_adi if havuz_adi in ("kuran", "hadis") else vakit
    return dua, tur, baslik, tema_tag + vtag + ["#amin"]


GONDER = {"borç": "borcu olan", "hasta": "hastası olan", "dert": "içi daralan", "çocuk": "evladı olan",
          "aile": "ailesi için dua isteyen", "rızık": "rızık derdi olan", "sınav": "sınava hazırlanan",
          "yolculuk": "yola çıkacak", "kısmet": "kısmetini bekleyen", "hasret": "özlem çeken",
          "gece": "uykusu kaçan", "sabah": "güne bu duayla başlayacak", "şükür": "şükretmeyi seven"}
DOLGU_TAG = ["#dua", "#dualar", "#duaisteği", "#islam"]


def caption(dua, tur, baslik, tags, konu=None):
    acilis = {"sabah": "🌅 Hayırlı sabahlar, bu satırları okuyan sana bir dua var",
              "ikindi": "Bu satırları okuyan sana bir dua var",
              "ogle": "📖 Kur'an-ı Kerim'den bir dua, bu satırları okuyan herkes için",
              "aksam": "🌙 Hayırlı akşamlar, bu satırları okuyan sana bir dua var",
              "kuran": "📖 Kur'an-ı Kerim'den bir dua, bu satırları okuyan herkes için",
              "hadis": "Peygamber Efendimizin dualarından biri, bu satırları okuyan sana",
              "cuma": "🕌 Hayırlı Cumalar",
              "kandil": dua.get("acilis") or f"✨ {baslik} mübarek olsun"}[tur]
    if tur == "hadis" and dua.get("tur") != "hadis":
        acilis = "Bu satırları okuyan sana bir dua var"
    h = sum(map(ord, dua.get("metin", "")))   # aynı duada hep aynı kalıp, duadan duaya farklı
    if tur in ("sabah", "ikindi", "aksam") or (tur == "hadis" and dua.get("tur") != "hadis"):
        acilis = [acilis, "Bu duayı kime okumak isterdin?", "Şimdi içinden bir kişiyi an ve oku 🤍"][h % 3] if konu else acilis
    parts = [f"🤲 {konu}\n{acilis}" if konu else acilis]
    if dua.get("okunus"):
        parts.append(f"🕋 Okunuşu: {dua['okunus']}")
    parts.append(("Anlamı: " if dua.get("okunus") else "") + dua["metin"])
    if dua.get("kaynak"):
        parts.append(f"📖 {dua['kaynak']}")
    kime = GONDER.get(dua.get("tema"), "sevdiğin")
    parts.append([f"Âmin yaz ve bu duayı {kime} birine gönder 💌",
                  f"🔖 İhtiyacın olduğunda aç, kaydet. Âmin yaz, {kime} birine gönder 💌",
                  f"Bu dua kimin için? Aklına gelene gönder, âmin yaz 💌"][(h // 3) % 3])
    alltags = []
    for t in [t for t in tags if t.lower() != "#amin"] + insta.BASE_TAGS + DOLGU_TAG:   # #amin zaten çağrıda geçiyor
        if t.lower() not in [a.lower() for a in alltags] + ["#kabulkapisi"]:
            alltags.append(t)
    parts.append(" ".join(alltags[:4] + ["#kabulkapisi"]))   # Instagram sınırı 5: marka etiketi her zaman var
    return "\n\n".join(parts)[:2150]


def kart(gun, dua, tur, baslik, out, vakit="ogle"):
    dt = datetime(gun.year, gun.month, gun.day)
    zs = brand.zeminler()
    if zs:   # arkaplanlar/ klasöründeki görseller sırayla döner
        zemin = zs[((gun - BASLANGIC).days * len(VAKITLER) + VAKITLER.index(vakit)) % len(zs)]
        brand.make_photo_card(out, dua.get("kart_metin", dua["metin"]), zemin, baslik=baslik, kaynak=dua.get("kaynak"),
                              date=dt, kandil=(tur == "kandil"))
        return zemin
    brand.make_card(out, dua.get("kart_metin", dua["metin"]), baslik=baslik, kaynak=dua.get("kaynak"),
                    date=dt, kandil=(tur == "kandil"))
    return None


def gecmis_oku():
    try:
        with open(HISTORY_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def onizleme():
    d = os.path.join(brand.OUT_DIR, "onizleme")
    os.makedirs(d, exist_ok=True)
    g = bugun()
    for i in range(3):
        gun = g + timedelta(days=i)
        for v in VAKITLER:
            dua, tur, baslik, tags = sec(gun, v)
            kart(gun, dua, tur, baslik, os.path.join(d, f"{gun.isoformat()}_{v}_{tur}.jpg"), v)
            print(f"{gun} {v} [{tur}] {dua['metin'][:60]}...")


DERLEME = [("borç", "Borçlular İçin 5 Dua", "#borçduası"), ("hasta", "Hastalar İçin 5 Şifa Duası", "#şifaduası"),
           ("çocuk", "Çocuklarımız İçin 5 Dua", "#evlatduası"), ("dert", "Dertliler İçin 5 Dua", "#sıkıntıduası"),
           ("aile", "Ailemiz İçin 5 Dua", "#aileduası")]


def derleme(gun):
    """Pazar ikindisi: bir temadan 5 dua + kapak (kaydırmalı gönderi)."""
    hafta = (gun - BASLANGIC).days // 7
    tema, baslik, tag = DERLEME[hafta % len(DERLEME)]
    lst = [e for e in DB["ozel"] if e.get("tema") == tema]
    tur = hafta // len(DERLEME)
    secilen = [lst[(tur * 5 + i) % len(lst)] for i in range(5)]
    zs = brand.zeminler()
    dt = datetime(gun.year, gun.month, gun.day)
    yollar = [brand.make_cover(os.path.join(brand.OUT_DIR, f"derleme_{gun}_0.jpg"), baslik,
                               "Kaydır, sana uygun olanı kaydet", zs[hafta % len(zs)])]
    for i, e in enumerate(secilen, 1):
        yollar.append(brand.make_photo_card(os.path.join(brand.OUT_DIR, f"derleme_{gun}_{i}.jpg"), e["metin"],
                                            zs[(hafta + i) % len(zs)], date=dt))
    cap = "\n\n".join([f"🤲 {baslik}", "Kaydır, sana en çok dokunanı kaydet ve ihtiyacı olana gönder.",
                        "Âmin yazmayı unutma 🤲\nDuaya ihtiyacı olan birini etiketle 👇",
                        " ".join([tag, "#dua", "#amin", "#kabulkapisi"])])
    return yollar, cap


BILGI_BASLANGIC = date(2026, 11, 20)
BILGI_TAG = {"adab": ["#duanınadabı", "#dua"], "vakit": ["#duavakitleri", "#dua"], "esma": ["#esmaülhüsna", "#esma"],
             "peygamber": ["#peygamberlerinduaları", "#dua"], "teselli": ["#ayet", "#teselli"],
             "gunluk": ["#günlükdualar", "#dua"]}


def bilgi(gun):
    """17:00 bilgi gönderisi: kaynaklı seri (adab, esmâ, peygamberler, teselli, vakitler, günlük dualar)."""
    import bilgi_kart
    with open(os.path.join(HERE, "bilgi.json"), encoding="utf-8") as f:
        posts = json.load(f)
    post = posts[(gun - BILGI_BASLANGIC).days % len(posts)]
    klasor = os.path.join(brand.OUT_DIR, f"bilgi_{gun}")
    yollar = bilgi_kart.hepsi(post, klasor)
    mp4 = None
    if os.getenv("REELS", "1") == "1":
        try:
            _, mp4 = bilgi_kart.reel(post, klasor, os.path.join(klasor, "bilgi.mp4"))
        except Exception as e:
            print("[bilgi] Reels üretilemedi:", e)
    kaynaklar = []
    for k in post["kartlar"]:
        if k.get("kaynak") and k["kaynak"] not in kaynaklar:
            kaynaklar.append(k["kaynak"])
    tags = ["#kabulkapisi"] + BILGI_TAG.get(post["seri"], ["#dua"]) + ["#amin"]
    parcalar = [f"📚 {post['baslik']}", post.get("ozet", "")]
    if kaynaklar:
        parcalar.append("📖 Kaynaklar:\n" + "\n".join("• " + k for k in kaynaklar))
    parcalar += ["Kaydet, dua ederken hatırla 🤲\nİhtiyacı olan birine gönder 👇", " ".join(tags[:5])]
    return yollar, mp4, "\n\n".join(p for p in parcalar if p)


LISTE_BASLANGIC = date(2026, 11, 25)
LISTE_GUNLER_ESKI = {0, 2, 4}                     # 10 Aralık 2026'ya kadar: Pzt, Çar, Cum
LISTE_DEGISIM = date(2026, 12, 10)                 # bu günden itibaren haftada 5 gün
LISTE_GUNLER = {int(x) for x in os.getenv("LISTE_GUNLER", "0,1,2,3,4").split(",") if x.strip()}   # Pzt–Cum
LISTE_HERGUN = date(2026, 12, 12)                  # bu günden itibaren hafta sonu dahil her gün
LISTE_SABAH = date(2026, 12, 16)                   # bu günden itibaren 07:00'de de liste (Cuma sabahı ve özel gün sabahı hariç)


def dua_reel_sabit_video(gorsel, out, gun, parca=3, sure=4.0):
    """Tek görseli 3 parça x 4 sn müzikli Reels yapar."""
    import subprocess
    import muzik as _mz
    muzik, bas = _mz.sec(gun.toordinal())
    gir, f = [], ""
    for i in range(parca):
        gir += ["-loop", "1", "-framerate", "30", "-t", str(sure), "-i", gorsel]
        f += f"[{i}:v]scale=1080:1920,format=yuv420p,setsar=1[v{i}];"
    f += "".join(f"[v{i}]" for i in range(parca)) + f"concat=n={parca}:v=1:a=0[v]"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *gir, "-ss", str(bas), "-t", str(parca * sure), "-i", muzik,
                    "-filter_complex", f, "-map", "[v]", "-map", f"{parca}:a", "-t", str(parca * sure),
                    "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out], check=True)
    return out


def _gunler(gun):
    if gun >= LISTE_HERGUN:
        return {0, 1, 2, 3, 4, 5, 6}
    return LISTE_GUNLER_ESKI if gun < LISTE_DEGISIM else LISTE_GUNLER


def liste_gunu(gun):
    return gun.weekday() in _gunler(gun) and gun >= LISTE_BASLANGIC


def sabah_liste_gunu(gun):
    """07:00'de dua yerine liste çıkar mı: 16 Aralık 2026'dan itibaren; Cuma sabahı (Cuma kartı) ve özel gün sabahı hariç."""
    if os.getenv("SABAH_LISTE", "1") != "1" or gun < LISTE_SABAH or gun.weekday() == 4:
        return False
    return not DB.get("ozel_gunler", {}).get(gun.isoformat(), {}).get("sabah")


def liste_sirasi(gun, vakit="ikindi"):
    """Başlangıçtan bu ana kadar kaçıncı liste (her paylaşılan listede bir ilerler; plan değişince sıra kopmaz)."""
    n = 0
    for i in range((gun - LISTE_BASLANGIC).days):
        g = LISTE_BASLANGIC + timedelta(days=i)
        n += (g.weekday() in _gunler(g)) + sabah_liste_gunu(g)
    if vakit == "ikindi" and sabah_liste_gunu(gun):
        n += 1
    return n


def liste_gonderi(gun, secim=None, vakit="ikindi"):
    """Liste Reels'i: merak kapağı + tek uzun kaynaklı liste görseli. secim: başlıktan bir parça."""
    import liste_kart
    with open(os.path.join(HERE, "listeler.json"), encoding="utf-8") as f:
        posts = json.load(f)
    p = posts[liste_sirasi(gun, vakit) % len(posts)]
    if secim:
        uy = [x for x in posts if secim.lower() in x["baslik"].lower()]
        if not uy:
            raise SystemExit(f"Liste bulunamadı: {secim}")
        p = uy[0]
    k = os.path.join(brand.OUT_DIR, f"liste_{gun}_{vakit}")
    os.makedirs(k, exist_ok=True)
    lst = liste_kart.liste(os.path.join(k, "liste.jpg"), p["ust"], p["baslik"], p["maddeler"], p.get("dipnot"))
    if p.get("kademeli"):   # merak sorulu kapak + maddelerin birer birer açıldığı Reels
        kap = liste_kart.kapak_soru(os.path.join(k, "kapak.jpg"), p["ust"], p["merak"], p.get("rozet", f"{len(p['maddeler'])} BİLGİ"))
        mp4 = liste_kart.reel_kademeli(os.path.join(k, "kare"), p["ust"], p["baslik"], p["maddeler"], p.get("dipnot"),
                                       os.path.join(k, "liste.mp4"), muzik_bas=gun.toordinal(), kapak_jpg=kap)
    else:
        kap = liste_kart.kapak(os.path.join(k, "kapak.jpg"), p["ust"], p["kapak"], p.get("soru", "Hangileri?"))
        mp4 = liste_kart.reel(lst, kap, os.path.join(k, "liste.mp4"), muzik_bas=gun.toordinal())
    tags = list(dict.fromkeys(["#kabulkapisi"] + p.get("etiket", []) + ["#dua", "#amin"]))[:5]
    cap = "\n\n".join([p["acilis"], ("Cevabı videoda, sonuna kadar izle 👆" if p.get("kademeli") else "Yetişemediysen durdurup oku 👆") + "\n📌 Kaydet, ihtiyacı olana gönder. Kaynaklar görselde.", p["yorum"], " ".join(tags)])
    return kap, lst, mp4, cap


def hikaye(kart_path, zemin):
    if os.getenv("STORY", "1") != "1":
        return
    try:
        dikey = video.dikey_kare(kart_path, zemin, kart_path.replace(".jpg", "_story.jpg"))
        insta.publish_story(dikey)
    except Exception as e:
        print("::warning::[insta] hikâye paylaşılamadı (gönderi yine de yayında):", e)


def gunun_ozeti():
    """Akşam: o gün paylaşılan duaların hepsi tek Reels'te (22:30)."""
    gun = bugun()
    anahtar = f"{gun.isoformat()}_ozet"
    hist = gecmis_oku()
    if anahtar in hist.get("paylasilanlar", []) and not DRY_RUN and not ZORLA:
        print("Bugünün özeti zaten paylaşıldı."); return
    ozet_vakit = [v for v in VAKITLER if not (v == "ikindi" and (os.getenv("BILGI", "0") == "1" or os.getenv("LISTE", "0") == "1"))]
    zs = brand.zeminler()
    tarih = f"{gun.day} {brand.AYLAR[gun.month - 1]} {gun.year}"
    kapak = brand.make_cover(os.path.join(brand.OUT_DIR, f"ozet_{gun}_0.jpg"), "Günün Duaları",
                             "Sabah · Öğle · İkindi · Akşam", zs[(gun - BASLANGIC).days % len(zs)], buton=f"{len(ozet_vakit)} DUA BİR ARADA", ok=False)
    kartlar, ozet_satir, sureler = [kapak], [], []
    simge = {"sabah": "🌅", "ogle": "📖", "ikindi": "🤲", "aksam": "🌙"}
    gun_tag = []
    for i, v in enumerate(ozet_vakit, 1):
        dua, tur, baslik, tags = sec(gun, v)
        gun_tag.extend(t for t in tags if t in ("#borçduası", "#şifaduası", "#sıkıntıduası", "#evlatduası", "#aileduası"))
        p = os.path.join(brand.OUT_DIR, f"ozet_{gun}_{i}.jpg")
        kart(gun, dua, tur, baslik, p, v)
        kartlar.append(p)
        sureler.append(video.okuma_suresi(dua["metin"]))
        ozet_satir.append(f"{simge[v]} {dua['metin'][:60].rsplit(' ', 1)[0]}…")
    mp4 = video.ozet_reel(kartlar, zs[0], os.path.join(brand.OUT_DIR, f"ozet_{gun}.mp4"), sureler_kart=sureler)
    print("[özet] kart süreleri (sn):", sureler)
    cap = "\n\n".join(["🌙 Günün duaları bir arada", "\n".join(ozet_satir),
                        "Gün içinde kaçırdıysan hepsini tek videoda izle. Hangisine âmin dersin? 🤲",
                        "Duaya ihtiyacı olan birini etiketle 👇",
                        " ".join(list(dict.fromkeys(["#kabulkapisi", "#borçduası", "#şifaduası"] + gun_tag +
                                                    ["#gününduaları", "#dua"]))[:5])])
    print(cap)
    if DRY_RUN:
        print("DRY_RUN=1 -> özet paylaşılmadı:", mp4); return
    if not insta.enabled():
        sys.exit(1)
    insta.publish_reel(mp4, cap, kapak)
    hikaye(kapak, zs[0])
    son = (hist.get("paylasilanlar", []) + [anahtar])[-30:]
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump({"paylasilanlar": son}, f)


def kontrol():
    """Paylaşım yapmadan anahtarları dener."""
    hata = False
    try:
        import facebook
        facebook.kontrol()
    except Exception as e:
        print("Facebook kontrol hatası:", e)
    for ad, val in (("IG_ACCESS_TOKEN", insta.IG_TOKEN), ("IMGBB_API_KEY", insta.IMGBB_KEY), ("GH_PAT", insta.GH_PAT)):
        print(f"{ad}: {'VAR' if val else 'EKSİK'}")
        hata |= not val
    if insta.SYSTEM_TOKEN:
        print("Token türü: EAA (Unified/Facebook) -> IG_USER_ID:", insta.IG_USER_ID or "EKSİK")
        for path, fields in (("me", "id,name"), ("me/accounts", "name,instagram_business_account{id,username}")):
            r = insta.requests.get(f"{insta.API}/{path}", params={"fields": fields, "access_token": insta.IG_TOKEN}, timeout=30)
            print(f"{path}:", r.text[:600])
        if insta.IG_USER_ID:
            r = insta.requests.get(f"{insta.API}/{insta.IG_USER_ID}", params={"fields": "username", "access_token": insta.IG_TOKEN}, timeout=30)
            j = r.json(); print("Instagram hesabı:", j.get("username"), j.get("error", {}).get("message", ""))
            hata |= j.get("username", "").lower() != "kabulkapisi"
        else:
            hata = True
    else:
      try:
        r = insta.requests.get(f"{insta.API}/me", params={"fields": "user_id,username", "access_token": insta.IG_TOKEN}, timeout=30)
        j = r.json()
        print("Instagram hesabı:", j.get("username"), "| hata:" if "error" in j else "", j.get("error", {}).get("message", ""))
        if j.get("username", "").lower() != "kabulkapisi":
            hata = True
      except Exception as e:
        print("Instagram kontrol hatası:", e); hata = True
    try:
        test = os.path.join(brand.OUT_DIR, "logo.png")
        print("imgbb yükleme:", insta.upload_public(test))
    except Exception as e:
        print("imgbb hatası:", e); hata = True
    if hata:
        sys.exit("KONTROL BAŞARISIZ")
    print("KONTROL BAŞARILI")


def main():
    if MODE == "kontrol":
        kontrol()
        return
    if MODE == "yorum":   # yorumlara dua cevabı
        import yorum
        if not insta.enabled():
            sys.exit(1)
        yorum.calistir(dry_run=DRY_RUN)
        return
    if MODE == "sabit":   # sabit/ (ya da liste girdisinde adı verilen) klasördeki Reels'i bir kez paylaşır
        d = os.path.join(HERE, os.getenv("LISTE_SEC") or "sabit")
        cap = open(os.path.join(d, "aciklama.txt"), encoding="utf-8").read().strip()
        if DRY_RUN:
            print("DRY_RUN=1 -> sabit gönderi paylaşılmadı"); return
        insta.publish_reel(os.path.join(d, "sabit_reels.mp4"), cap, os.path.join(d, "sabit_kart.jpg"))
        if os.path.exists(os.path.join(d, "hikaye_yok")):   # hikâyeyi kullanıcı kendisi paylaşıyor
            print("hikaye_yok -> IG hikâyesi paylaşılmadı"); return
        try:
            insta.publish_story(video.dikey_kare(os.path.join(d, "sabit_kart.jpg"), None, os.path.join(d, "story.jpg")))
        except Exception as e:
            print("::warning::[insta] hikâye paylaşılamadı:", e)
        return
    if MODE == "post" and vakit_bul() == "ozet":
        if os.getenv("OZET", "0") != "1":   # günün özeti kaldırıldı (etkileşim düşük); OZET=1 ile geri açılır
            print("Günün özeti kapalı.")
            return
        if f"{bugun().isoformat()}_ozet" in ELLE and not ZORLA:
            print("Bugünün özeti atlanıyor (ELLE).")
            return
        return gunun_ozeti()
    if MODE == "dua_reel":   # yeni dua Reels formatını tek bir duayla dener (LISTE_SEC: tema, örn. borç)
        import dua_reel
        with open(os.path.join(HERE, "dualar.json"), encoding="utf-8") as f:
            havuz = json.load(f)
        tema = os.getenv("LISTE_SEC", "").strip() or "borç"
        aday = [("hadis", e) for e in havuz["hadis"] if e.get("tema") == tema] + \
               [("ozel", e) for e in havuz["ozel"] if e.get("tema") == tema]
        tur, dua = aday[0]
        gun = bugun()
        zs = brand.zeminler()
        k = os.path.join(brand.OUT_DIR, f"dua_reel_{gun}")
        konu, _, sayfa, kap = dua_reel.hazirla(dua, tur, zs[gun.toordinal() % len(zs)], k,
                                              date=datetime(gun.year, gun.month, gun.day))
        mp4 = dua_reel.reel(sayfa, os.path.join(k, "dua.mp4"))
        tags = {"borç": "#borçduası", "hasta": "#şifaduası", "dert": "#sıkıntıduası",
                "çocuk": "#evlatduası", "aile": "#aileduası"}.get(tema, "#dua")
        cap = (f"🤲 {konu}\n\n{dua['metin']}\n\n📖 {dua.get('kaynak', '')}\n\n"
               "Âmin yazmayı unutma 🤲\nDuaya ihtiyacı olan birini etiketle 👇\n\n"
               f"#kabulkapisi #dua {tags} #amin #duaisteği")
        print(f"--- dua_reel ---\n{cap}\n---")
        if DRY_RUN:
            print("DRY_RUN=1 -> paylaşılmadı:", mp4); return
        if not insta.enabled():
            sys.exit(1)
        insta.publish_reel(mp4, cap, kap)
        return
    if MODE == "liste":   # tek bir listeyi elle Reels olarak paylaş (LISTE_SEC: başlıktan parça)
        kap, lst, mp4, cap = liste_gonderi(bugun(), os.getenv("LISTE_SEC", "").strip())
        print(f"--- liste ---\n{cap}\n---")
        if DRY_RUN:
            print("DRY_RUN=1 -> paylaşılmadı:", mp4); return
        if not insta.enabled():
            sys.exit(1)
        insta.publish_reel(mp4, cap, kap)
        return
    if MODE == "reels_test":   # videoyu yükler ama YAYINLAMAZ
        gun = bugun(); dua, tur, baslik, tags = sec(gun, "sabah")
        out = os.path.join(brand.OUT_DIR, "test.jpg"); z = kart(gun, dua, tur, baslik, out, "sabah")
        mp4, _ = video.reel(out, z, out.replace(".jpg", ".mp4"))
        cid = insta.reel_container(mp4, "test")
        print("REELS TEST BAŞARILI (yayınlanmadı), kapsayıcı:", cid)
        return
    if MODE == "onizleme":
        onizleme()
        return
    gun = bugun()
    vakit = vakit_bul()
    anahtar = f"{gun.isoformat()}_{vakit}"
    if (anahtar in ELLE or vakit in ELLE_VAKITLER) and not ZORLA:
        print(f"{anahtar} elle paylaşılacak, bot atlıyor.")
        return
    hist = gecmis_oku()
    if anahtar in hist.get("paylasilanlar", []) and not DRY_RUN and not ZORLA:
        print(f"{gun} {vakit} paylaşımı zaten yapıldı, tekrar paylaşılmıyor.")
        return

    og_k = DB.get("ozel_gunler", {}).get(gun.isoformat(), {}).get(vakit)
    kd_k = DB.get("kandil_tarihleri", {}).get(gun.isoformat()) if vakit == "aksam" else None
    ozel_k = og_k if (og_k and og_k in DB.get("ozel_gun", {})) else (kd_k if (kd_k and kd_k in DB["kandil"]) else None)
    if ozel_k and os.getenv("OZEL_KART", "1") == "1":   # özel gün / kandil: hazır görselli 9:16 kart -> Reels + hikâye
        import ozel_kart
        dua, tur, baslik, tags = sec(gun, vakit)
        k = os.path.join(brand.OUT_DIR, f"ozel_{gun}_{vakit}")
        os.makedirs(k, exist_ok=True)
        kart_yol = ozel_kart.uret(os.path.join(k, "ozel.jpg"), ozel_k, dua["metin"], baslik, dua.get("kaynak"), dua.get("cift"))
        mp4 = dua_reel_sabit_video(kart_yol, os.path.join(k, "ozel.mp4"), gun)
        cap = caption(dua, "kandil", baslik, tags)
        print(f"--- {gun} {vakit} [özel gün kartı: {ozel_k}] ---\n{cap}\n---")
        if DRY_RUN:
            print("DRY_RUN=1 -> paylaşılmadı:", mp4, kart_yol)
            return
        if not insta.enabled():
            sys.exit(1)
        insta.publish_reel(mp4, cap, kart_yol)
        try:
            insta.publish_story(kart_yol)
        except Exception as e:
            print("::warning::[insta] hikâye paylaşılamadı:", e)
        son = (hist.get("paylasilanlar", []) + [anahtar])[-30:]
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump({"paylasilanlar": son}, f)
        return

    if vakit == "sabah" and gun.weekday() == 4 and os.getenv("CUMA_KART", "1") == "1" and not DB.get("kandil_tarihleri", {}).get(gun.isoformat()) and not DB.get("ozel_gunler", {}).get(gun.isoformat(), {}).get("sabah"):
        import cuma_kart, dua_reel
        k = os.path.join(brand.OUT_DIR, f"cuma_{gun}")
        os.makedirs(k, exist_ok=True)
        no = (gun - date(2026, 11, 27)).days // 7
        mesaj = cuma_kart.MESAJLAR[no % len(cuma_kart.MESAJLAR)]
        kart_yol = cuma_kart.kart(os.path.join(k, "cuma.jpg"), mesaj)
        mp4 = dua_reel_sabit_video(kart_yol, os.path.join(k, "cuma.mp4"), gun)
        cap = "\n\n".join(["🕌 Hayırlı Cumalar", mesaj, "Âmin yazmayı unutma 🤲\nCuma'nı kutlamak istediğin herkese gönder 💚",
                            "#hayırlıcumalar #cuma #cumamesajları #amin #kabulkapisi"])
        print(f"--- {gun} {vakit} [cuma kartı] ---\n{cap}\n---")
        if DRY_RUN:
            print("DRY_RUN=1 -> paylaşılmadı:", mp4)
            return
        if not insta.enabled():
            sys.exit(1)
        insta.publish_reel(mp4, cap, kart_yol)
        try:
            insta.publish_story(kart_yol)
        except Exception as e:
            print("::warning::[insta] hikâye paylaşılamadı:", e)
        son = (hist.get("paylasilanlar", []) + [anahtar])[-30:]
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump({"paylasilanlar": son}, f)
        return
    sabah_lst = vakit == "sabah" and sabah_liste_gunu(gun)
    if (vakit == "ikindi" and liste_gunu(gun) or sabah_lst) and os.getenv("LISTE", "1") == "1" and os.path.exists(os.path.join(HERE, "listeler.json")):
        kap, lst, mp4, cap = liste_gonderi(gun, vakit=vakit)   # 07:00 ve 17:00: kapak + liste Reels'i
        print(f"--- {gun} {vakit} [liste] ---\n{cap}\n---")
        if DRY_RUN:
            print("DRY_RUN=1 -> paylaşılmadı:", mp4)
            return
        if not insta.enabled():
            sys.exit(1)
        insta.publish_reel(mp4, cap, kap)
        if os.getenv("STORY", "1") == "1":
            try:
                insta.publish_story(lst)   # liste zaten 9:16
            except Exception as e:
                print("::warning::[insta] hikâye paylaşılamadı:", e)
    elif vakit == "ikindi" and os.getenv("BILGI", "0") == "1":   # 17:00: bilgi gönderisi (carousel + Reels)
        yollar, mp4, cap = bilgi(gun)
        print(f"--- {gun} {vakit} [bilgi] ---\n{cap}\n---")
        if DRY_RUN:
            print("DRY_RUN=1 -> paylaşılmadı:", yollar, mp4)
            return
        if not insta.enabled():
            sys.exit(1)
        insta.publish_carousel(yollar, cap)
        if mp4:
            try:
                insta.publish_reel(mp4, cap, yollar[0])
            except Exception as e:
                print("[insta] bilgi Reels'i paylaşılamadı (carousel yayında):", e)
        hikaye(yollar[0], None)
    elif vakit == "ikindi" and gun.weekday() == 6 and os.getenv("DERLEME", "0") == "1":   # Pazar: haftalık derleme
        yollar, cap = derleme(gun)
        print(f"--- {gun} {vakit} [derleme] ---\n{cap}\n---")
        if DRY_RUN:
            print("DRY_RUN=1 -> paylaşılmadı:", yollar)
            return
        if not insta.enabled():
            sys.exit(1)
        insta.publish_carousel(yollar, cap)
        hikaye(yollar[0], None)
    else:
        dua, tur, baslik, tags = sec(gun, vakit)
        out = os.path.join(brand.OUT_DIR, f"kart_{anahtar}.jpg")
        zemin = kart(gun, dua, tur, baslik, out, vakit)
        cap = caption(dua, tur, baslik, tags)
        print(f"--- {gun} {vakit} [{tur}] ---\n{cap}\n---")
        mp4 = None
        reels_vakit = os.getenv("REELS_VAKITLER", "sabah,ogle,ikindi,aksam").split(",")
        kapak_reel = out
        if os.getenv("REELS", "1") == "1" and vakit in reels_vakit and os.getenv("DUA_REEL", "1") == "1":
            try:   # konu kapağı (ızgara) + hareketli kart, üstte konu başlığı
                import dua_reel
                yap = dua_reel.hareketli if os.getenv("ANIMASYON", "0") == "1" else dua_reel.sabit
                konu, kapak_reel, mp4, _ = yap(dua, tur, zemin, out.replace(".jpg", "_reel"),
                                              out.replace(".jpg", ".mp4"), vakit=vakit,
                                              date=datetime(gun.year, gun.month, gun.day),
                                              muzik_bas=(gun.toordinal() + VAKITLER.index(vakit)))
                cap = caption(dua, tur, baslik, tags, konu=konu)
            except Exception as e:
                print("[dua_reel] olmadı, eski hareketli karta dönülüyor:", e)
                kapak_reel, mp4 = out, None
        if not mp4 and os.getenv("REELS", "1") == "1" and vakit in reels_vakit:   # 13:00 ve 17:00 normal fotoğraf
            try:
                try:   # hareketli kart (arşiv/yedek): arka plan -> panel -> yazılar soluktan nete -> parlayan buton
                    mp4, _ = animasyon.hareketli_reel(dua["metin"], zemin, out.replace(".jpg", ".mp4"),
                                                      kaynak=dua.get("kaynak"), date=datetime(gun.year, gun.month, gun.day),
                                                      ses_anahtar=os.path.basename(out))
                except Exception as e:
                    print("[animasyon] olmadı, sade video:", e)
                    mp4, _ = video.reel(out, zemin, out.replace(".jpg", ".mp4"))
            except Exception as e:
                print("[video] üretilemedi, görsel olarak paylaşılacak:", e)
        if DRY_RUN:
            print("DRY_RUN=1 -> paylaşılmadı. Kart:", out, "Video:", mp4)
            return
        if not insta.enabled():
            sys.exit(1)
        paylasildi = False
        if mp4:
            try:
                insta.publish_reel(mp4, cap, kapak_reel)   # ızgara kapağı
                paylasildi = True
            except Exception as e:
                print("[insta] Reels başarısız:", e)
                if insta.yakinda_paylasildi(cap):
                    print("[insta] gönderi aslında yayında, görsel gönderiye dönülmüyor")
                    paylasildi = True
        if not paylasildi:
            insta.publish_carousel([out], cap)
        hikaye(out, zemin)
    son = (hist.get("paylasilanlar", []) + [anahtar])[-30:]
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump({"paylasilanlar": son}, f)
    if vakit == "sabah" and gun.toordinal() % 7 == 0 and not DRY_RUN:   # haftada bir (24 saat kuralına takılmaz)
        if insta.refresh_token() is False:
            print("::error::Instagram anahtarı yenilenemedi; 60 gün dolmadan elle yenile")
            sys.exit(1)


if __name__ == "__main__":
    main()
