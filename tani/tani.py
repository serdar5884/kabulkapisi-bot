"""Paylaşmadan Instagram yükleme denemesi: kapsayıcı oluşturur, video yükler, işlenmesini bekler; YAYINLAMAZ."""
import sys, traceback
sys.path.insert(0, ".")
import insta
for p in ["sabit/sabit_reels.mp4", "tani/b_kisa15.mp4", "tani/c_kucuk.mp4", "cocuk_yarisma_b1/sabit_reels.mp4"]:
    try:
        cid = insta.reel_container(p, "test (paylasilmayacak)", None)
        print("SONUC", p, "OK", cid)
    except Exception as e:
        print("SONUC", p, "HATA", str(e)[:300])
