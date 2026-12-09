import os, sys, traceback
sys.path.insert(0, os.getcwd())
import insta
for ad, kapak in (("v_a", None), ("v_b", None), ("v_c", None), ("v_c", "iki_gece/sabit_kart.jpg")):
    try:
        cid = insta.reel_container(f"iki_gece/{ad}.mp4", "test", kapak)
        print(ad, "kapak" if kapak else "kapaksiz", "OK", cid)
    except Exception as e:
        print(ad, "kapak" if kapak else "kapaksiz", "HATA", e)
