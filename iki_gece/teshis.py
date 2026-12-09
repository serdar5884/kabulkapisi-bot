import os, sys, requests
sys.path.insert(0, os.getcwd())
import insta
url = "https://raw.githubusercontent.com/serdar5884/kabulkapisi-bot/ornek-video/iki_gece/v_a.mp4"
uid = insta._user_id()
r = requests.post(f"{insta.API}/{uid}/media", timeout=60, data={"media_type": "REELS", "video_url": url,
                  "caption": "test", "share_to_feed": "true", "access_token": insta.IG_TOKEN})
print("kapsayici:", r.status_code, r.text[:200])
try:
    cid = r.json()["id"]
    insta._wait_long(cid)
    print("video_url OK", cid)
except Exception as e:
    print("video_url HATA", str(e)[:300])
