"""Paylaşmadan Instagram yükleme denemesi: kapsayıcı oluşturur, video yükler, işlenmesini bekler; YAYINLAMAZ."""
import sys, traceback
sys.path.insert(0, ".")
import insta
for p in ["tani/d_uzun_minik.mp4", "tani/e_kisa_buyuk.mp4", "tani/f_55sn.mp4"]:
    try:
        cid = insta.reel_container(p, "test (paylasilmayacak)", None)
        print("SONUC", p, "OK", cid)
    except Exception as e:
        print("SONUC", p, "HATA", str(e)[:300])
