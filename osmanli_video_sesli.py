"""Osmanlı Bilgi Yarışması, seslendirmeli Reels: soru sesle okunur, 3 sn sayaç, sonra cevap sesi (osmanli_ses/ses/ klasöründen)."""
import json, os, shutil, subprocess, sys
import osmanli_yarisma as o


def sure(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))


def uret(i, ses_adi, cikti):
    Y = json.load(open("osmanli_sorular.json", encoding="utf-8"))[i]
    sd = f"osmanli_ses/ses/{ses_adi}"
    o.tema("gece"); os.makedirs(cikti, exist_ok=True)
    tmp = os.path.join(cikti, "_k"); os.makedirs(tmp, exist_ok=True)
    h = [s[0] for s in Y["sorular"]]; b, a = Y["bolum"], Y["alt"]
    liste, sesler, t = [], [], 0.0   # sesler: (dosya, başlangıç sn)
    def ekle(ad, s, **kw):
        nonlocal t
        p = os.path.join(tmp, ad + ".jpg"); o.kart(p, b, a, h, **kw); liste.append((p, s)); t += s
    o.kart(os.path.join(cikti, "sabit_kart.jpg"), b, a, h, "giris")
    g = f"{sd}/giris.mp3"; sesler.append((g, t + 0.2)); ekle("giris", max(3.5, sure(g) + 0.7), mod="giris")
    durum = {}
    for k, (harf, soru, cevap) in enumerate(Y["sorular"]):
        s = f"{sd}/s{k+1:02d}.mp3"; sesler.append((s, t + 0.3))
        ekle(f"o{k}", sure(s) + 0.7, mod="soru", aktif=k, durum=dict(durum), soru=soru, say=None)
        for say in (3, 2, 1):
            ekle(f"s{k}_{say}", 1.0, mod="soru", aktif=k, durum=dict(durum), soru=soru, say=say)
        durum[harf if list(h).count(harf) == 1 else k] = "dogru"
        c = f"{sd}/c{k+1:02d}.mp3"; sesler.append((c, t + 0.2))
        ekle(f"c{k}", max(2.5, sure(c) + 1.3), mod="cevap", aktif=k, durum=dict(durum), cevap=cevap)
    c = f"{sd}/cikis.mp3"; sesler.append((c, t + 0.3))
    ekle("puan", sure(c) + 1.2, mod="puan", durum={x: "dogru" for x in h})
    txt = os.path.join(tmp, "liste.txt")
    with open(txt, "w") as f:
        for p, s in liste: f.write(f"file '{os.path.abspath(p)}'\nduration {s}\n")
        f.write(f"file '{os.path.abspath(liste[-1][0])}'\n")
    girdi = ["-f", "concat", "-safe", "0", "-i", txt, "-stream_loop", "-1", "-ss", "20", "-i", "ses/muzik2.mp3"]
    fc = [f"[1:a]volume=0.13,aformat=channel_layouts=stereo,afade=t=in:d=1,afade=t=out:st={t-2:.2f}:d=2[m]"]
    etiket = ["[m]"]
    for n, (f, bas) in enumerate(sesler):
        girdi += ["-i", f]; ms = int(bas * 1000)
        fc.append(f"[{n+2}:a]aformat=sample_rates=44100:channel_layouts=stereo,adelay={ms}|{ms},volume=1.6[v{n}]"); etiket.append(f"[v{n}]")
    fc.append("".join(etiket) + f"amix=inputs={len(etiket)}:duration=longest:normalize=0,atrim=0:{t:.2f},alimiter=limit=0.95[a]")
    cmd = ["ffmpeg", "-y", "-loglevel", "error"] + girdi + ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]",
           "-vf", "fps=30,format=yuv420p", "-t", f"{t:.2f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
           "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", os.path.join(cikti, "sabit_reels.mp4")]
    subprocess.run(cmd, check=True); shutil.rmtree(tmp); return t


if __name__ == "__main__":
    print(uret(int(sys.argv[1]), sys.argv[2], sys.argv[3]))
