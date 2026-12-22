"""Kabul Kapısı çocuk bilgi yarışması sesleri: setler/*.json için WaveNet E (paylaşım yok). Var olan dosyaları atlar."""
import base64, glob, json, os, urllib.request, urllib.error
KEY = os.environ["GOOGLE_TTS_API_KEY"]
for yol in sorted(glob.glob("cocuk_yarisma/setler/*.json")):
    ad_set = os.path.basename(yol)[:-5]; M = json.load(open(yol, encoding="utf-8"))
    SATIR = {"giris": M["giris"], "cikis": M["cikis"]}
    for i, (_, ad, soru, _, cevap) in enumerate(M["sorular"], 1):
        SATIR[f"s{i:02d}"] = f"{ad}! {soru}"; SATIR[f"c{i:02d}"] = cevap
    d = f"cocuk_yarisma/ses_setler/{ad_set}"; os.makedirs(d, exist_ok=True)
    for ad, metin in SATIR.items():
        if os.path.exists(f"{d}/{ad}.mp3"): continue
        g = {"input": {"text": metin}, "voice": {"languageCode": "tr-TR", "name": "tr-TR-Wavenet-E"},
             "audioConfig": {"audioEncoding": "MP3", "speakingRate": 1.18 if ad == "giris" else 1.12, "pitch": 3.5 if ad == "giris" else 2.0}}
        r = urllib.request.Request("https://texttospeech.googleapis.com/v1/text:synthesize?key=" + KEY,
                                   data=json.dumps(g).encode(), headers={"Content-Type": "application/json"})
        try:
            open(f"{d}/{ad}.mp3", "wb").write(base64.b64decode(json.load(urllib.request.urlopen(r, timeout=60))["audioContent"]))
        except urllib.error.HTTPError as e:
            print(ad_set, ad, "HTTP", e.code, e.read().decode(errors="ignore")[:200]); break
    print(ad_set, "bitti", len(os.listdir(d)))
