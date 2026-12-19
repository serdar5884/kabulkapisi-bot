"""Kabul Kapısı çocuk bilgi yarışması: her satırı birkaç coşkulu erkek sesiyle okur (paylaşım yok)."""
import base64, json, os, urllib.request, urllib.error
M = json.load(open("cocuk_yarisma/metin.json", encoding="utf-8"))
SATIR = {"giris": M["giris"], "cikis": M["cikis"], "giris_bolum": M.get("giris_bolum", M["giris"]), "giris_bes": M.get("giris_bes", M["giris"])}
for i, (_, ad, soru, _, cevap) in enumerate(M["sorular"], 1):
    SATIR[f"s{i:02d}"] = f"{ad}! {soru}"
    SATIR[f"c{i:02d}"] = cevap
SESLER_HEPSI = {"puck": ("tr-TR-Chirp3-HD-Puck", 1.05, None), "fenrir": ("tr-TR-Chirp3-HD-Fenrir", 1.05, None),
          "sadachbia": ("tr-TR-Chirp3-HD-Sadachbia", 1.05, None), "achird": ("tr-TR-Chirp3-HD-Achird", 1.05, None),
          "wavenet-e": ("tr-TR-Wavenet-E", 1.12, 2.0)}
SESLER = {"wavenet-e": SESLER_HEPSI["wavenet-e"]}
KEY = os.environ["GOOGLE_TTS_API_KEY"]
for kisa, (ses, hiz, perde) in SESLER.items():
    d = f"cocuk_yarisma/ses/{kisa}"; os.makedirs(d, exist_ok=True)
    for ad, metin in SATIR.items():
        ac = {"audioEncoding": "MP3", "speakingRate": hiz}
        if perde is not None: ac["pitch"] = perde
        g = {"input": {"text": metin}, "voice": {"languageCode": "tr-TR", "name": ses}, "audioConfig": ac}
        r = urllib.request.Request("https://texttospeech.googleapis.com/v1/text:synthesize?key=" + KEY,
                                   data=json.dumps(g).encode(), headers={"Content-Type": "application/json"})
        try:
            open(f"{d}/{ad}.mp3", "wb").write(base64.b64decode(json.load(urllib.request.urlopen(r, timeout=60))["audioContent"]))
        except urllib.error.HTTPError as e:
            print(kisa, ad, "HTTP", e.code, e.read().decode(errors="ignore")[:200]); break
    print(kisa, "bitti", len(os.listdir(d)))
