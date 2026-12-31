"""Osmanlı Bilgi Yarışması: 3 bölümün Reels videosu, kapağı ve açıklaması (gece teması)."""
import json, os, subprocess, sys
import osmanli_yarisma as o

AD = ["osmanli_yarisma_1", "osmanli_yarisma_2", "osmanli_yarisma_3"]
KONU = ["Kuruluş ve Yükseliş", "Saray ve Devlet Düzeni", "Bilim, Kültür ve Sanat"]


def uret(i, cikti):
    Y = json.load(open("osmanli_sorular.json", encoding="utf-8"))[i]
    o.tema("gece")
    os.makedirs(cikti, exist_ok=True)
    tmp = os.path.join(cikti, "_k"); os.makedirs(tmp, exist_ok=True)
    h = [s[0] for s in Y["sorular"]]
    b, a = Y["bolum"], Y["alt"]
    liste = []  # (dosya, sure)
    def ekle(ad, sure, **kw):
        p = os.path.join(tmp, ad + ".jpg"); o.kart(p, b, a, h, **kw); liste.append((p, sure))
    o.kart(os.path.join(cikti, "sabit_kart.jpg"), b, a, h, "giris")
    ekle("giris", 3.5, mod="giris")
    durum = {}
    for k, (harf, soru, cevap) in enumerate(Y["sorular"]):
        for say in (3, 2, 1):
            ekle(f"s{k}_{say}", 1.0, mod="soru", aktif=k, durum=dict(durum), soru=soru, say=say)
        durum[harf if list(h).count(harf) == 1 else k] = "dogru"
        ekle(f"c{k}", 2.0, mod="cevap", aktif=k, durum=dict(durum), cevap=cevap)
    ekle("puan", 6.0, mod="puan", durum={x: "dogru" for x in h})
    txt = os.path.join(tmp, "liste.txt")
    with open(txt, "w") as f:
        for p, s in liste:
            f.write(f"file '{p}'\nduration {s}\n")
        f.write(f"file '{liste[-1][0]}'\n")
    toplam = sum(s for _, s in liste)
    muzik = "ses/muzik2.mp3"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", txt,
           "-ss", "20", "-i", muzik,
           "-vf", "fps=30,format=yuv420p", "-af", f"volume=0.35,aformat=channel_layouts=stereo,afade=t=in:d=1,afade=t=out:st={toplam-2}:d=2",
           "-t", str(toplam), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "aac", "-b:a", "128k", "-ac", "2", "-movflags", "+faststart",
           os.path.join(cikti, "sabit_reels.mp4")]
    subprocess.run(cmd, check=True)
    n = len(h)
    open(os.path.join(cikti, "aciklama.txt"), "w", encoding="utf-8").write(
f"""🕌 Osmanlı Bilgi Yarışması {b}: {a}, {n} harf {n} soru!

Her soruda 3 saniyen var. Cevabı sesten önce söyleyebilecek misin?

Kaç harf bildin? Puanını yorumlara yaz 👇
Arkadaşlarına da gönder, kim daha çok bilecek? 💛

Sıradaki bölümler için takip et: @kabulkapisi

#bilgiyarışması #osmanlı #tarih #genelkültür #kabulkapisi
""")
    import shutil; shutil.rmtree(tmp)
    return toplam


if __name__ == "__main__":
    i = int(sys.argv[1])
    print(uret(i, sys.argv[2]))
