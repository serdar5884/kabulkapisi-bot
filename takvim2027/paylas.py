# 2027 Dinî Günler Takvimi Reels'i: 12 Aralık 2026 15:00 (TR) tek seferlik paylaşım.
import os, sys, requests
from datetime import datetime, timezone
sys.path.insert(0, os.getcwd())
import insta, facebook

URL = "https://raw.githubusercontent.com/serdar5884/kabulkapisi-bot/ornek-video/takvim2027/reels.mp4"
MP4 = "takvim2027/reels.mp4"
cap = open("takvim2027/aciklama.txt", encoding="utf-8").read().strip()

simdi = datetime.now(timezone.utc)
bas = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)   # 15:00 TR
son = datetime(2026, 12, 12, 15, 0, tzinfo=timezone.utc)   # 18:00 TR'den sonra paylaşma
if not (bas <= simdi <= son):
    print("zaman penceresi disinda, paylasilmadi:", simdi.isoformat()); sys.exit(0)
if insta.yakinda_paylasildi(cap, dakika=600):
    print("zaten paylasilmis"); sys.exit(0)

uid = insta._user_id()
data = {"media_type": "REELS", "video_url": URL, "caption": cap, "share_to_feed": "true",
        "cover_url": insta.upload_public("takvim2027/kapak.jpg"), "access_token": insta.IG_TOKEN}
cid = insta._check(requests.post(f"{insta.API}/{uid}/media", timeout=60, data=data), "kapsayici")["id"]
insta._wait_long(cid)
mid = insta._check(requests.post(f"{insta.API}/{uid}/media_publish", timeout=60,
                   data={"creation_id": cid, "access_token": insta.IG_TOKEN}), "yayinlama")["id"]
print("IG REELS PAYLASILDI", mid)
try:
    if facebook.enabled():
        print("FB REELS PAYLASILDI", facebook.publish_reel(MP4, cap))
    else:
        print("FB kapali (sayfa bilgisi yok)")
except Exception as e:
    print("FB HATA", e)
