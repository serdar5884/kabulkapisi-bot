import os, sys, requests
sys.path.insert(0, os.getcwd())
import insta, facebook
URL = "https://raw.githubusercontent.com/serdar5884/kabulkapisi-bot/ornek-video/regaip/reels.mp4"
cap = open("regaip/aciklama.txt", encoding="utf-8").read().strip()
ig_cap = facebook.ig_aciklama(cap) if hasattr(facebook, "ig_aciklama") else cap
if insta.yakinda_paylasildi(ig_cap, dakika=240):
    print("zaten paylasilmis"); sys.exit(0)
uid = insta._user_id()
data = {"media_type": "REELS", "video_url": URL, "caption": ig_cap, "share_to_feed": "true",
        "cover_url": insta.upload_public("regaip/kapak.jpg"), "access_token": insta.IG_TOKEN}
cid = insta._check(requests.post(f"{insta.API}/{uid}/media", timeout=60, data=data), "kapsayici")["id"]
insta._wait_long(cid)
mid = insta._check(requests.post(f"{insta.API}/{uid}/media_publish", timeout=60,
                   data={"creation_id": cid, "access_token": insta.IG_TOKEN}), "yayinlama")["id"]
print("IG REELS PAYLASILDI", mid)
try:
    insta.publish_story("regaip/hikaye.jpg"); print("IG HIKAYE PAYLASILDI")
except Exception as e:
    print("hikaye HATA", e)
try:
    print("FB:", facebook.paylas("regaip/reels.mp4", cap))
except Exception as e:
    print("FB HATA", e)
