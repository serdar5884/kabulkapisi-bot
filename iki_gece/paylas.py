import os, sys, time, requests
sys.path.insert(0, os.getcwd())
import insta, video
URL = "https://raw.githubusercontent.com/serdar5884/kabulkapisi-bot/ornek-video/iki_gece/v_a.mp4"
cap = open("iki_gece/aciklama.txt", encoding="utf-8").read().strip()
if insta.yakinda_paylasildi(cap, dakika=180):
    print("zaten paylasilmis, cikiliyor"); sys.exit(0)
uid = insta._user_id()
data = {"media_type": "REELS", "video_url": URL, "caption": cap, "share_to_feed": "true",
        "cover_url": insta.upload_public("iki_gece/sabit_kart.jpg"), "access_token": insta.IG_TOKEN}
cid = insta._check(requests.post(f"{insta.API}/{uid}/media", timeout=60, data=data), "kapsayici")["id"]
insta._wait_long(cid)
mid = insta._check(requests.post(f"{insta.API}/{uid}/media_publish", timeout=60,
                   data={"creation_id": cid, "access_token": insta.IG_TOKEN}), "yayinlama")["id"]
print("REELS PAYLASILDI", mid)
try:
    insta.publish_story(video.dikey_kare("iki_gece/sabit_kart.jpg", None, "iki_gece/story.jpg"))
    print("hikaye paylasildi")
except Exception as e:
    print("hikaye HATA", e)
