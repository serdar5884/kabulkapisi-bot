import os, sys
sys.path.insert(0, os.getcwd())
import insta
for ad in ("t59", "t65", "t72"):
    try:
        print(ad, "OK", insta.reel_container(f"iki_gece/{ad}.mp4", "test", None))
    except Exception as e:
        print(ad, "HATA", str(e)[:120])
