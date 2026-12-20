"""
Kabul Kapısı — yorumlara otomatik dua cevabı

Yorumu okur, kimin için (annem, kardeşim, Ahmet...) ve ne için (şifa, borç, sınav...)
dua istendiğini anahtar kelimelerle bulur, ona uygun bir dua cevabı yazar.
Ücretsiz: yapay zekâ API'si kullanmaz.
"""
import random
import re
from datetime import datetime, timedelta, timezone

import insta

HESAP = "kabulkapisi"
EN_FAZLA = 8           # bir çalışmada en fazla cevap (otomasyon işareti almamak için düşük)
BEKLE = (20, 60)       # cevaplar arası rastgele bekleme (sn)
GUN = 7                # son kaç günün gönderilerine bakılır

# ---------------------------------------------------------------- Türkçe ekler
ARKA = set("aıou")
ON = set("eiöü")
UNLU = ARKA | ON


def _son_unlu(w):
    for c in reversed(w.lower()):
        if c in UNLU:
            return c
    return "e"


def yonelme(kelime, ozel_isim=False):
    """'annen' -> 'annene', 'Ahmet' -> 'Ahmet'e', 'Ayşe' -> 'Ayşe'ye'"""
    u = _son_unlu(kelime)
    ek = "a" if u in ARKA else "e"
    kesme = "'" if ozel_isim else ""
    if kelime[-1].lower() in UNLU:
        return f"{kelime}{kesme}y{ek}"
    return f"{kelime}{kesme}{ek}"


# ------------------------------------------------------------ kim için?
YAKINLAR = ["annem", "babam", "anneannem", "babaannem", "dedem", "ninem", "eşim", "hanımım", "kocam",
            "beyim", "oğlum", "kızım", "çocuğum", "çocuklarım", "evladım", "evlatlarım", "kardeşim",
            "kardeşlerim", "ablam", "abim", "ağabeyim", "teyzem", "halam", "amcam", "dayım", "yeğenim",
            "torunum", "torunlarım", "nişanlım", "arkadaşım", "ailem", "kayınvalidem", "kayınpederim",
            "gelinim", "damadım", "komşum", "hocam", "anne babam", "annemle babam"]
KESIN_DEGIL = {"Allah", "Rabbim", "Rabbimiz", "Amin", "Âmin", "Kabul", "Kapısı", "Lütfen", "Bu", "Ben",
               "Benim", "Bizim", "Hepimiz", "Inşallah", "İnşallah", "Selam", "Selamün", "Hayırlı", "Cuma"}


EKLER = r"(?:e|a|ye|ya|i|ı|u|ü|in|ın|un|ün|le|la|den|dan|de|da|çün|cun)?"


def hedef_bul(metin):
    """(ad, yonelme_hali) döndürür. Bulamazsa ('sen', 'sana').
    'annem', 'anneme', 'Ercan kardeşime', 'Ahmet için' gibi kalıpları tanır."""
    t = metin.lower()
    for y in sorted(YAKINLAR, key=len, reverse=True):
        m = re.search(rf"\b{y}{EKLER}\b", t)
        if m:
            if y in ("anne babam", "annemle babam"):
                return "anne baban", "anne babana"
            iyelik = y[:-1] + "n"          # annem -> annen, kızım -> kızın
            # önünde isim var mı? "Ercan kardeşime" -> "Ercan kardeşin"
            once = metin[:m.start()].split()
            if once:
                isim = once[-1].strip(",.!?")
                if isim[:1].isupper() and isim not in KESIN_DEGIL and len(isim) > 2:
                    iyelik = f"{isim} {iyelik}"
            return iyelik, yonelme(iyelik)
    m = re.search(r"([A-ZÇĞİÖŞÜ][a-zçğıöşü]{2,})(?:\s+[a-zçğıöşü]+)?\s+için", metin)
    if m and m.group(1) not in KESIN_DEGIL:
        ad = m.group(1)
        return ad, yonelme(ad, ozel_isim=True)
    return "sen", "sana"


# ------------------------------------------------------------ ne için?
KONULAR = [
    ("vefat", ["vefat", "rahmetli", "kaybettim", "kaybettik", "öldü", "ahirete", "mekanı", "mekânı", "cenaze", "kabir"]),
    ("sifa", ["hasta", "şifa", "sifa", "ameliyat", "kanser", "tedavi", "yoğun bakım", "hastane", "ağrı", "kemoterapi",
              "tahlil", "rahatsız", "doğum", "kalp", "beyin", "felç", "sağlık"]),
    ("borc", ["borç", "borc", "kredi", "kira", "icra", "haciz", "maddi", "para", "geçim", "rızk", "rizk", "darlık"]),
    ("sinav", ["sınav", "sinav", "yks", "lgs", "kpss", "ales", "okul", "üniversite", "ders", "tez", "mülakat"]),
    ("is", ["iş ", "işsiz", "is bul", "iş bul", "işe gir", "işimiz", "terfi", "atama", "kadro", "dükkan", "esnaf"]),
    ("kismet", ["kısmet", "kismet", "evlilik", "evlen", "hayırlı eş", "nasip", "yuva kur", "düğün"]),
    ("evlat", ["evlat", "bebek", "hamile", "çocuk sahibi", "çocuğumuz olsun", "tüp bebek"]),
    ("huzur", ["huzur", "sıkıntı", "sikinti", "dert", "üzgün", "bunalım", "depresyon", "stres", "kaygı", "korku",
               "yalnız", "mutsuz", "ağlıyorum", "zor günler"]),
    ("hidayet", ["hidayet", "namaz", "yoldan çıktı", "kötü arkadaş", "bağımlı", "kumar", "alkol"]),
    ("yol", ["yolculuk", "askere", "asker", "gurbet", "yurt dışı", "yolda"]),
]

DUALAR = {
    "vefat": [
              "Allah rahmet eylesin, kabrini nurlandırsın, geride kalanlara sabır versin 🤲", "Rabbim mağfiret eylesin, cennetiyle şereflendirsin. Başınız sağ olsun 🤲",
              "Allah rahmet eylesin, mekânı cennet olsun. {k_b} sabır ve metanet versin Rabbim 🤲",
              "Rabbim rahmetiyle muamele etsin, kabrini nurla doldursun. Başınız sağ olsun 🤲",
              "Allah rahmet eylesin, mekânı cennet, makamı âli olsun. Âmin 🤲"],
    "sifa": [
              "Allah şifa versin, acılarını hafifletsin, en kısa zamanda sağlığına kavuştursun 🤲", "Şifayı veren Allah'tır; {k_y} şifa, huzur ve sabır versin inşallah 🤲", "Âmin. Rabbim hastalığı rahmete, ağrıyı afiyete çevirsin 🤲",
              "Âmin, Rabbim {k_y} acil şifalar versin, her ağrısını dindirsin 🤲",
             "Rabbim {k_y} şifa versin, tedavisini kolaylaştırsın, sağlıkla kavuştursun inşallah 🤲",
             "Âmin. Şifayı veren Rabbim {k_y} öyle bir şifa versin ki geride hiçbir hastalık bırakmasın 🤲"],
    "borc": [
              "Rabbim {k_y} helalinden öyle bir kapı açsın ki borçlarını huzurla ödesin 🤲", "Âmin, Allah darlıktan çıkarsın, {k_y} beklemediği yerden ferahlık versin 🤲", "Rabbim borcun yükünü kaldırsın, kalbine ferahlık, rızkına bereket versin 🤲",
              "Âmin, Rabbim {k_y} kimseye muhtaç etmeden borçlarını ödemeyi nasip etsin 🤲",
             "Rabbim {k_y} helalinden bol rızık versin, bütün borçlarını kolaylıkla kapattırsın 🤲",
             "Âmin. Rabbim darlığı genişliğe çevirsin, {k_y} beklemediği yerden rızık versin 🤲"],
    "sinav": [
              "Rabbim {k_y} gayretinin en hayırlı sonucunu nasip etsin, kalbine güven versin 🤲", "Âmin. Allah emeğini zayi etmesin, {k_y} hayırlısıyla başarı nasip etsin 🤲", "Rabbim sınav günü aklını ve kalbini açsın, işini kolaylaştırsın 🤲",
              "Âmin, Rabbim {k_y} zihin açıklığı versin, emeğinin karşılığını en güzel şekilde alsın 🤲",
              "Rabbim {k_y} hayırlı bir başarı nasip etsin, kalbine sükûnet versin inşallah 🤲",
              "Âmin. Rabbim {k_y} sınavında kolaylık, sonucunda sevinç nasip etsin 🤲"],
    "is": [
              "Rabbim {k_y} helal rızıkla dolu hayırlı bir kapı açsın 🤲", "Âmin. Allah emeğini bereketlendirsin, {k_y} hayırlı bir iş nasip etsin 🤲", "Rabbim iş yolunu açık etsin, rızkını helalinden bol etsin 🤲",
              "Âmin, Rabbim {k_y} hayırlı, helal ve bereketli bir iş nasip etsin 🤲",
           "Rabbim {k_y} hayırlı kapılar açsın, emeğini bereketlendirsin inşallah 🤲",
           "Âmin. Rabbim {k_y} kimseye muhtaç etmeyecek hayırlı bir rızık kapısı açsın 🤲"],
    "kismet": [
              "Rabbim {k_y} gönlüne uygun, dinine uygun hayırlı bir yol göstersin 🤲", "Âmin. Allah hayırlı bir eş, huzurlu bir yuva nasip etsin 🤲", "Rabbim kısmetini hayırla açsın, yoluna güzel insanlar çıkarsın 🤲",
              "Âmin, Rabbim {k_y} dinine ve gönlüne uygun hayırlı bir kısmet nasip etsin 🤲",
               "Rabbim {k_y} huzurlu ve mutlu bir yuva nasip etsin inşallah 🤲",
               "Âmin. Rabbim hayırlısıyla karşılaştırsın, kuracağı yuvayı mübarek kılsın 🤲"],
    "evlat": [
              "Rabbim {k_y} sağlıklı, hayırlı, gözünün nuru bir evlat nasip etsin 🤲", "Âmin. Allah beklediği müjdeyi en güzel zamanda nasip etsin 🤲", "Rabbim umudunu yeşertsin, kucağını hayırlı bir evlatla doldursun 🤲",
              "Âmin, Rabbim {k_y} hayırlı ve salih bir evlat nasip etsin 🤲",
              "Rabbim {k_y} gözünü aydınlatacak sağlıklı bir evlat versin inşallah 🤲",
              "Âmin. Rabbim kucağını hayırlı bir evlatla doldursun 🤲"],
    "huzur": [
              "Rabbim {k_n} kalbine sükûnet, gönlüne genişlik versin 🤲", "Âmin. Allah sıkıntıyı kolaylığa çevirsin, {k_y} huzur versin 🤲", "Rabbim yüreğindeki ağırlığı hafifletsin, günlerini ferahlıkla doldursun 🤲",
              "Âmin, Rabbim {k_y} gönül ferahlığı versin, bütün dertlerini kolaylaştırsın 🤲",
              "Rabbim {k_n} kalbindeki yükü kaldırsın, yerine huzur ve sevinç koysun 🤲",
              "Âmin. Rabbim {k_y} öyle bir ferahlık versin ki bu günleri şükürle ansın 🤲"],
    "hidayet": [
              "Rabbim {k_y} doğru yolda sabitlesin, kalbini hayra yöneltsin 🤲", "Âmin. Allah hidayetini artırsın, {k_y} hayırlı insanlarla karşılaştırsın 🤲",
              "Âmin, Rabbim {k_y} hidayet versin, kalbini iyiliğe ve hayra yöneltsin 🤲",
                "Rabbim {k_n} kalbini yumuşatsın, doğru yoldan ayırmasın inşallah 🤲",
                "Âmin. Rabbim {k_y} hayırlı arkadaşlar ve hayırlı bir yol nasip etsin 🤲"],
    "yol": [
              "Rabbim yolunu açık, yol arkadaşını hayırlı etsin, selametle ulaştırsın 🤲", "Âmin. Allah {k_y} sağ salim kavuştursun, her kötülükten korusun 🤲",
              "Âmin, Rabbim {k_y} selamet versin, sağ salim sevdiklerine kavuştursun 🤲",
            "Rabbim yolunu açık etsin, her türlü kazadan beladan muhafaza etsin 🤲",
            "Âmin. Rabbim {k_y} hayırlı yolculuklar nasip etsin, hayırla döndürsün 🤲"],
    "genel": [
              "Rabbim {k_y} hayırlı bir gün, huzurlu bir gönül nasip etsin 🤲", "Âmin. Allah gönlündeki bütün hayırlı dilekleri en güzel zamanda versin 🤲", "Rabbim duanı kabul etsin, {k_y} hayır kapılarını açsın 🤲",
              "Âmin, Rabbim {k_y} gönlünden geçen bütün hayırlı dilekleri nasip etsin 🤲",
              "Rabbim {k_y} hayırlısını versin, dualarını kabul etsin inşallah 🤲",
              "Âmin. Rabbim {k_y} sağlık, huzur ve bereket versin 🤲",
              "Rabbim dualarını kabul etsin, {k_y} hayırlı kapılar açsın 🤲"],
    "amin": [
              "Âmin, Rabbim kabul etsin 🤲", "Allah razı olsun, birlikte âmin 🤲", "Âmin, dualarımız kabul olsun inşallah 💛",
              "Âmin 🤲 Rabbim kabul etsin.", "Ecmain, Rabbim kabul etsin 🤲", "Âmin, Rabbim cümlemizin dualarını kabul etsin 💛",
             "Âmin âmin âmin 🤲", "Rabbim senin dualarını da kabul etsin 🤲", "Âmin, dualarda buluşmak dileğiyle 🤍",
             "Rabbim âmin diyen dilleri mahrum bırakmasın 🌿", "Âmin, Allah razı olsun 💛", "Ecmain 🤲 hayırlı günler",
             "Âmin, Rabbim gönlündeki hayırlı her muradı versin 🤍"],
}

# beddua, hakaret, reklam: cevap verilmez
ATLA = ["beddua", "lanet", "kahrolsun", "geberesi", "ölsün", "belasını", "http", "www.", "takip et", "dm at",
        "bonus kazan", "para kazan", "bonus", "bahis", "kripto"]
REKLAM = re.compile(r"\bdm\b|\bdm[' ]?(ye|e|den)\b|mesaj att|istek kutu|isteklere|isteğe bak|bakar ?m[ıi]s[ıi]n[ıi]z|"
                    r"profilime|profilimize|sayfama|bio|link|takipleş|takip ederseniz|gt\b|karşılıklı", re.I)
AMIN_KELIME = re.compile(r"^[aâ]m+i+n+$|^ecma[iî]n$")
RAZI = re.compile(r"razı olsun|razi olsun|teşekkür|tesekkur|sağ ol|sag ol|maşallah|masallah|çok güzel|harika|güzel paylaşım", re.I)
AMIN_EMOJI = ["🤝", "🤲"]


def amin_mi(metin):
    """Kısa, yalnızca 'âmin' diyen yorum (Amin, Âmin 🤲, Amin ya Rabbim, Ecmain...). Dua isteği içeren yorum sayılmaz."""
    t = metin.lower()
    if konu_bul(metin) or re.search(r"\bdua\b|\bicin\b|\biçin\b", t):
        return False
    kel = re.findall(r"\w+", t)
    if re.fullmatch(r"\W*(allah|rabbim|rabbimiz)? ?(kabul etsin|kabul eylesin)( inşallah)?\W*", t):
        return True
    return 1 <= len(kel) <= 4 and any(AMIN_KELIME.match(k) for k in kel)


def konu_bul(metin):
    t = " " + metin.lower() + " "
    for konu, kelimeler in KONULAR:
        if any(k in t for k in kelimeler):
            return konu
    return None


def sadece_emoji(metin):
    """Harf ya da rakam yok: yalnızca emoji, işaret veya noktalama (👏👏, 🤲, ❤️🌹, !!!)."""
    return not re.search(r"[^\W_]", metin or "")


def cevap_yaz(metin, seed=None):
    r = random.Random(seed)
    t = metin.lower()
    if sadece_emoji(metin):
        return None
    if any(a in t for a in ATLA) or REKLAM.search(metin):
        return None
    if amin_mi(metin):
        return r.choice(AMIN_EMOJI)   # sadece emoji: 🤝 veya 🤲
    konu = konu_bul(metin)
    istek = any(k in t for k in ["dua", "için", "icin", "inşallah", "rabbim", "allah"])
    if not konu and (not istek or (RAZI.search(metin) and not re.search(r"dua (et|edin|eder)|için|icin", t))):
        # dua isteği olmayan yorum (teşekkür, övgü...): kısa teşekkür, soru sorma
        return r.choice(["Rabbim razı olsun 💛", "Allah razı olsun, dualarda buluşalım 🤲", "Teşekkürler, Rabbim kabul etsin 🤲",
                         "Çok teşekkür ederiz, hayırlı günler 🌿", "Allah razı olsun, selam ve dua ile 🤍",
                         "Güzel sözlerin için teşekkürler, Rabbim seni de hayırla ansın 💛"])
    ad, ad_y = hedef_bul(metin)
    sablon = r.choice(DUALAR[konu or "genel"])
    k_n = "senin" if ad == "sen" else ad + ("'in" if ad[0].isupper() else "in")
    if ad[0].isupper() and " " not in ad:   # özel isim: Ahmet'in
        u = _son_unlu(ad)
        ek = {"a": "ın", "ı": "ın", "o": "un", "u": "un", "e": "in", "i": "in", "ö": "ün", "ü": "ün"}[u]
        k_n = f"{ad}'{'n' if ad[-1].lower() in UNLU else ''}{ek}"
    elif ad != "sen":     # annen -> annenin
        u = _son_unlu(ad)
        k_n = ad + {"a": "ın", "ı": "ın", "o": "un", "u": "un", "e": "in", "i": "in", "ö": "ün", "ü": "ün"}[u]
    k_b = "Ailesine" if ad == "sen" else "Sana ve ailene"
    metin_c = sablon.format(k_y=ad_y, k_n=k_n, k_b=k_b)
    metin_c = metin_c.replace(" 🤲", " " + r.choice(["🤲", "🤲", "🤍", "💛", "🌿", "🤲🏻"]))
    if konu != "vefat" and r.random() < 0.3:
        metin_c += r.choice([" Selam ve dua ile.", " Hayırlı günler.", " Dualarımızdasın."])
    return metin_c[0].upper() + metin_c[1:]


# ------------------------------------------------------------ bilgi yarışması puan yorumları
# Yarışma gönderisi açıklamasından tanınır ("Puanını yorumlara yaz", "Bilgi Kapısı", "Bilgi Yarışması").
# Soru sayısı açıklamadaki "20 soru" kalıbından alınır, yoksa 20 sayılır.
YARISMA_IZ = re.compile(r"puan[ıi]n[ıi] yorumlara yaz|bilgi ?kap[ıi]s[ıi]|bilgi ?yar[ıi][şs]mas[ıi]", re.I)
TAM_KELIME = re.compile(r"\bhepsi|\btamam[ıi]n?[ıi]?\b|\btamamen\b|\bfull\b|tam puan|hi[çc] (yanl[ıi][şs]|hata)|eksiksiz", re.I)
NEREDEYSE = re.compile(r"neredeyse (hepsi|tamam)|biri hari[çc]|bir tane hari[çc]|birini bilemedim|bir tanesini bilemedim", re.I)
SIFIR = re.compile(r"\bhi[çc]bir(i|ini|ine)?\b|\bhi[çc] bilemedim|\bhi[çc] bilmedim|\bs[ıi]f[ıi]r\b", re.I)
YARISI = re.compile(r"\byar[ıi]s[ıi]n[ıi]?\b", re.I)
BILDI = re.compile(r"bildim|biliyorum|bildik|bilmi[şs]|bildi\b|bildiler", re.I)
SUKUR = re.compile(r"elhamd|əlhəmd|[əe]l+h[əe]md|hamdolsun|[çc]ok [şs][üu]k[üu]r|[şs][üu]k[üu]rler", re.I)
COCUK_HEDEF = ["kızım", "oğlum", "çocuğum", "çocuklarım", "torunum", "torunlarım", "kardeşim", "yeğenim", "evladım"]


def yarisma_mi(aciklama):
    return bool(aciklama and YARISMA_IZ.search(aciklama))


def soru_sayisi(aciklama):
    m = re.search(r"(\d{1,2})\s*soru", aciklama or "", re.I)
    return int(m.group(1)) if m and 5 <= int(m.group(1)) <= 50 else 20


def puan_bul(metin, toplam):
    """(tur, puan, toplam) döndürür. tur: tam, neredeyse, sayi, sifir, bildi, coklu; puan yoksa (None, ...)."""
    t = metin.lower().replace("ə", "e")
    m = re.search(r"(\d{1,2})\s*/\s*(\d{1,2})", t)                       # 17/20
    if m and int(m.group(2)) >= int(m.group(1)):
        return "sayi", int(m.group(1)), int(m.group(2))
    m = re.search(r"(\d{1,2})\s*'?\s*(?:de|da|te|ta)n?\s+(\d{1,2})\b", t)   # 20'de 17, 20 den 17
    if m and int(m.group(1)) >= int(m.group(2)) and int(m.group(1)) >= 5:
        return "sayi", int(m.group(2)), int(m.group(1))
    sayilar = [int(x) for x in re.findall(r"(?<![\d.:])\d{1,3}(?![\d.:])", t)]
    gecerli = sorted({n for n in sayilar if 0 <= n <= toplam})
    if len(gecerli) > 1:
        return "coklu", None, toplam
    if len(gecerli) == 1:
        n = gecerli[0]
        return ("sifir" if n == 0 else "sayi"), n, toplam
    if sayilar:                       # açıklamadaki soru sayısından büyük: tam bildiğini söylüyor sayılır
        return "bildi", None, toplam
    if SIFIR.search(t):
        return "sifir", 0, toplam
    if NEREDEYSE.search(t):
        return "neredeyse", None, toplam
    if TAM_KELIME.search(t):
        return "tam", toplam, toplam
    if YARISI.search(t) and BILDI.search(t) or re.search(r"yar[ıi]s[ıi]n[ıi] bil", t):
        return "sayi", toplam // 2, toplam
    if BILDI.search(t):
        return "bildi", None, toplam
    return None, None, toplam


YARISMA_CEVAP = {
    "tam": ["Maşallah, çok iyisin! Tam puan 🏆 Rabbim ilmini artırsın 💛",
            "Maşallah, hepsini bilmişsin, çok iyisin! 👏 Rabbim ilmini ziyade etsin 🤲",
            "Tam puan, maşallah! 🌟 Sen bu işi biliyorsun, Rabbim ilmini artırsın 💛",
            "Maşallah, maşallah! Hepsi doğru, çok iyisin 🏆 Yeni bölümlerde de bekliyoruz 💛"],
    "yuksek": ["Maşallah, {p} çok güzel bir puan! 👏 Rabbim ilmini artırsın 💛",
               "Maşallah, {p} harika! Bir dahakine tam puan inşallah 🌟",
               "Tebrikler, {p} yapmışsın, maşallah! 💛 Yeni bölümlerde görüşmek üzere"],
    "neredeyse": ["Maşallah, neredeyse hepsini bilmişsin, çok iyisin! 👏 Bir dahakine tam puan inşallah 🌟",
                  "Maşallah, tam puana çok az kalmış! 💛 Rabbim ilmini artırsın"],
    "orta": ["Güzel, {p} yapmışsın, tebrikler! 👏 Bir sonraki bölümde daha da iyisi inşallah 💪",
             "Tebrikler, {p} güzel bir puan! Yeni bölümler için takipte kal 🌿",
             "Tebrikler, {p} bildin! 👏 Her bölümde biraz daha artacak inşallah 💛"],
    "dusuk": ["Tebrikler, {p} bildin! Önemli olan öğrenmek, bugün yeni şeyler öğrendin 🌿 Bir daha izle, daha çok bileceksin inşallah 💛",
              "{p} güzel bir başlangıç! 💪 Her bölümde biraz daha öğreneceğiz inşallah, takipte kal 💛",
              "Katıldığın için tebrikler, {p} bildin! 🌿 Videoyu bir daha izle, bir dahakine çok daha iyisi inşallah 💛"],
    "sifir": ["Hiç dert etme, önemli olan öğrenmek 🌿 Videoyu bir daha izle, bir dahakine çok daha iyisi inşallah 💛",
              "Olsun, bugün yeni şeyler öğrendin 🌿 Bir daha izleyince göreceksin, çok daha fazlasını bileceksin inşallah 💛"],
    "bildi": ["Maşallah, tebrikler! 👏 Rabbim ilmini artırsın 💛",
              "Maşallah, çok güzel! 🌟 Yeni bölümlerde de bekliyoruz 💛"],
    "coklu": ["Maşallah, hepinize tebrikler! 👏 Birlikte oynamanız ne güzel 💛",
              "Maşallah, hepsine tebrikler! 🌟 Ailece oynamak çok güzel, Rabbim ilminizi artırsın 💛"],
}

# çocuğu/kardeşi için puan yazana ("kızım 15 bildi")
YARISMA_HEDEF = {
    "tam": ["Maşallah, {k} çok iyi! Tam puan 🏆 {ky} tebrikler, Rabbim ilmini artırsın 💛"],
    "yuksek": ["Maşallah, {p} çok güzel! 👏 {ky} tebrikler, Rabbim ilmini artırsın 💛"],
    "neredeyse": ["Maşallah, neredeyse hepsini bilmiş! 👏 {ky} tebrikler 💛"],
    "orta": ["{p} güzel bir puan, {ky} tebrikler! 👏 Bir sonraki bölümde daha da iyisi inşallah 💪"],
    "dusuk": ["{p} güzel bir başlangıç, {ky} tebrikler! 🌿 Birlikte bir daha izleyin, daha çok bilecek inşallah 💛"],
    "sifir": ["Olsun, önemli olan öğrenmek 🌿 Birlikte bir daha izleyin, bir dahakine çok daha iyisi inşallah 💛"],
    "bildi": ["Maşallah, {ky} tebrikler! 👏 Rabbim ilmini artırsın 💛"],
}


def yarisma_cevap(metin, toplam=20, seed=None):
    """Yarışma gönderisine gelen puan yorumuna cevap. Puan yorumu değilse None (normal cevap kullanılır)."""
    t = metin.lower()
    if sadece_emoji(metin) or any(a in t for a in ATLA) or REKLAM.search(metin):
        return None
    tur, puan, toplam = puan_bul(metin, toplam)
    if not tur:
        return None
    if tur == "sayi":
        if puan >= toplam:
            tur = "tam"
        elif puan == 0:
            tur = "sifir"
        else:
            oran = puan / toplam
            tur = "yuksek" if oran >= 0.75 else "orta" if oran >= 0.5 else "dusuk"
    r = random.Random(seed)
    hedef = next((y for y in COCUK_HEDEF if re.search(rf"\b{y}{EKLER}\b", t)), None)
    if hedef and tur in YARISMA_HEDEF:
        ad, ad_y = hedef_bul(metin)
        sablon = r.choice(YARISMA_HEDEF[tur])
        cevap = sablon.format(p=f"{puan}/{toplam}", k=ad, ky=ad_y[0].upper() + ad_y[1:])
    else:
        cevap = r.choice(YARISMA_CEVAP[tur]).format(p=f"{puan}/{toplam}")
    if SUKUR.search(metin) and tur in ("tam", "yuksek", "neredeyse", "bildi"):
        cevap = "Elhamdülillah! " + cevap
    return cevap[0].upper() + cevap[1:]


# ------------------------------------------------------------ Instagram
def _get(path, **params):
    params["access_token"] = insta.IG_TOKEN
    r = insta.requests.get(f"{insta.API}/{path}", params=params, timeout=30)
    return insta._check(r, path)


def calistir(dry_run=False):
    import os, time
    dk = datetime.now(timezone.utc).minute
    if not dry_run and os.getenv("YORUM_HER_TUR", "0") != "1" and 15 <= dk < 45:
        print("[yorum] yarım saat turu atlandı (saatte bir kontrol ediliyor)")
        return 0
    uid = insta._user_id()
    sinir = datetime.now(timezone.utc) - timedelta(days=GUN)
    medya = _get(f"{uid}/media", fields="id,timestamp,comments_count,caption", limit=25).get("data", [])
    adaylar = []
    for m in medya:
        ts = datetime.strptime(m["timestamp"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
        if ts < sinir or not m.get("comments_count"):
            continue
        yarisma = yarisma_mi(m.get("caption"))
        toplam = soru_sayisi(m.get("caption")) if yarisma else 20
        yorumlar = _get(f"{m['id']}/comments", fields="id,text,username,timestamp,replies{username}", limit=50).get("data", [])
        for y in yorumlar:
            if (y.get("username") or "").lower() == HESAP:
                continue
            cevaplar = (y.get("replies") or {}).get("data", [])
            if any((c.get("username") or "").lower() == HESAP for c in cevaplar):
                continue
            metin = y.get("text") or ""
            cevap = (yarisma_cevap(metin, toplam, seed=y["id"]) if yarisma else None) or cevap_yaz(metin, seed=y["id"])
            if not cevap:
                print(f"[yorum] atlandı: {metin[:60]!r}")
                continue
            adaylar.append((amin_mi(metin), y, metin, cevap))
    adaylar.sort(key=lambda a: a[0])   # dua istekleri önce, yalnızca "âmin" yorumları sonra (sınırı onlar tüketmesin)
    cevaplanan = 0
    for amin, y, metin, cevap in adaylar:
        if cevaplanan >= EN_FAZLA:
            print(f"[yorum] sınır ({EN_FAZLA}) doldu, kalanlar sonraki çalışmada")
            break
        print(f"[yorum] @{y.get('username')}: {metin[:70]!r}\n        -> {cevap}")
        if not dry_run:
            if cevaplanan:
                time.sleep(random.uniform(*BEKLE))   # insan hızında
            if not amin and y.get("username") and random.Random(y["id"] + "u").random() < 0.4:
                cevap = f"@{y['username']} {cevap}"
            try:
                r = insta.requests.post(f"{insta.API}/{y['id']}/replies", timeout=30,
                                        data={"message": cevap, "access_token": insta.IG_TOKEN})
                insta._check(r, "yorum cevabı")
            except Exception as e:
                print(f"[yorum] cevap verilemedi: {e}")
                if any(k in str(e).lower() for k in ("limit", "spam", "(#4)", "(#17)", "(#32)", "(#613)", "429")):
                    print("[yorum] hız sınırı sezildi, tur bitiriliyor")
                    return cevaplanan
                continue
        cevaplanan += 1
    print(f"[yorum] {cevaplanan} yoruma cevap {'hazırlandı (DRY_RUN)' if dry_run else 'verildi'}")
    return cevaplanan


if __name__ == "__main__":
    ornekler = ["Annem için dua edin, yarın ameliyat olacak", "Amin", "Ahmet için dua eder misiniz, borç içinde",
                "Kızım YKS'ye girecek dua edin", "Ayşe için şifa duası lütfen", "Babamı geçen hafta kaybettim",
                "Hayırlı bir kısmet için dua edin", "Çok güzel paylaşım", "Benim için dua edin çok sıkıntıdayım",
                "Oğlum askere gidiyor", "Eşimle evlat bekliyoruz dua edin", "Kardeşim kötü arkadaşlara takıldı",
                "Allah kabul etsin", "Amin 🤲", "Âmin ya Rabbim", "Amin inşallah", "Ecmain", "Allah razı olsun", "Teşekkürler çok güzel", "Annem için amin", "Mehmet için dua edin işsiz kaldı", "Merhaba Dm bakabilirmisiniz",
                "isteklere bakar mısınız", "Dm ye bakar mısınız 🌺",
                "Ercan kardeşime dua et, bol para lazımmış", "Anneme şifa duası", "oğlumun sınavı var"]
    for o in ornekler:
        print(f"{o}\n   -> {cevap_yaz(o, seed=o)}")
