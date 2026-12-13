"""Kabul Kapısı: aynı duayla duaya uygun ses örnekleri (paylaşım yok, sadece mp3 üretir).
GitHub Actions'ta elle çalıştırılmak için. Google sesleri GOOGLE_TTS_API_KEY ister; yoksa yalnız Edge örnekleri çıkar."""
import asyncio, base64, html, json, os, re, subprocess, sys, urllib.error, urllib.request

METIN = os.environ.get("METIN", "").strip() or json.load(open("dualar.json", encoding="utf-8"))["ozel"][2]["metin"]
MUZIK, CIKTI = "ses/muzik.mp3", "ses_ornekleri"
# (ad, ses, hız, perde) — Chirp 3 HD sesleri perde ve SSML almaz, düz metinle okunur
GOOGLE = [("2b-wavenet-e-son-yavas", "tr-TR-Wavenet-E", 0.85, -3.0),
          ("5-chirp-charon", "tr-TR-Chirp3-HD-Charon", 0.88, None),
          ("6-chirp-orus", "tr-TR-Chirp3-HD-Orus", 0.88, None),
          ("7-chirp-algenib", "tr-TR-Chirp3-HD-Algenib", 0.88, None),
          ("8-chirp-iapetus", "tr-TR-Chirp3-HD-Iapetus", 0.88, None)]
EDGE = []


def ssml(m):   # cümle sonlarında ağırbaşlı duraklar; duanın son iki kelimesi ("ihsan eyle") uzatılarak, yavaş okunur
    m = html.escape(m.strip())
    son = re.search(r"(\S+\s+\S+?)([.!?]*)$", m)
    if son:
        m = m[:son.start()] + '<break time="200ms"/><prosody rate="68%">' + son.group(1) + "</prosody>" + son.group(2)
    m = re.sub(r"([.!?])\s+", r'\1 <break time="650ms"/> ', m)
    return "<speak>" + re.sub(r",\s+", ', <break time="250ms"/> ', m) + "</speak>"


def google(ses, hiz, perde, yol):
    ac = {"audioEncoding": "MP3", "speakingRate": hiz}
    if perde is None:
        g = {"input": {"text": METIN}}
    else:
        g, ac["pitch"] = {"input": {"ssml": ssml(METIN)}}, perde
    g.update({"voice": {"languageCode": "tr-TR", "name": ses}, "audioConfig": ac})
    r = urllib.request.Request("https://texttospeech.googleapis.com/v1/text:synthesize?key=" + os.environ["GOOGLE_TTS_API_KEY"],
                               data=json.dumps(g).encode(), headers={"Content-Type": "application/json"})
    with open(yol, "wb") as f:
        try:
            f.write(base64.b64decode(json.load(urllib.request.urlopen(r, timeout=60))["audioContent"]))
        except urllib.error.HTTPError as e:   # anahtarlı adres yazdırılmaz, yalnız hata gövdesi
            raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='ignore')[:200]}")


def edge(ses, hiz, ton, yol):
    import edge_tts
    asyncio.run(edge_tts.Communicate(METIN, ses, rate=hiz, pitch=ton).save(yol))


def karistir(ham, ad):
    """Baş/son sessizliği keser, hafif yankı verir, ney müziğini sesin altına kısık koyar."""
    kes = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02"
    temiz = ham[:-4] + ".wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", ham, "-af",
                    f"{kes},areverse,{kes},areverse,aecho=0.8:0.6:40:0.12,loudnorm=I=-16:TP=-1.5", temiz], check=True)
    d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", temiz]))
    t = d + 3.2
    af = (f"[0:a]afade=t=in:d=1,afade=t=out:st={t - 1.8:.2f}:d=1.8,volume=0.13[m];"
          "[1:a]adelay=1200|1200,apad[s];[m][s]amix=inputs=2:duration=first:normalize=0[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "47", "-t", f"{t:.2f}", "-i", MUZIK, "-i", temiz,
                    "-filter_complex", af, "-map", "[a]", "-c:a", "libmp3lame", "-b:a", "160k",
                    os.path.join(CIKTI, ad + ".mp3")], check=True)
    print(ad, f"{d:.1f} sn konuşma")


os.makedirs(CIKTI, exist_ok=True)
isler = [(a, lambda y, s=s, h=h, p=p: google(s, h, p, y)) for a, s, h, p in GOOGLE] if os.environ.get("GOOGLE_TTS_API_KEY") else []
isler += [(a, lambda y, s=s, h=h, t=t: edge(s, h, t, y)) for a, s, h, t in EDGE]
for ad, yap in isler:
    try:
        ham = os.path.join(CIKTI, ad + "_ham.mp3")
        yap(ham)
        karistir(ham, ad)
        os.remove(ham)
    except Exception as e:
        print(ad, "olmadı:", type(e).__name__, str(e)[:200])
