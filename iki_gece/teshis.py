import os, sys, requests
sys.path.insert(0, os.getcwd())
import insta
uid = insta._user_id(); T = insta.IG_TOKEN; A = insta.API
r = requests.get(f"{A}/{uid}/media", params={"fields": "id,caption,timestamp,media_product_type", "limit": 100, "access_token": T}, timeout=60).json()
rows = []
for m in r.get("data", []):
    met = {}
    for k in ("views", "reach", "saved", "shares", "likes", "comments"):
        try:
            j = requests.get(f"{A}/{m['id']}/insights", params={"metric": k, "access_token": T}, timeout=30).json()
            met[k] = j["data"][0]["values"][0]["value"]
        except Exception:
            met[k] = None
    bas = (m.get("caption") or "").strip().split("\n")[0][:60]
    rows.append((met.get("views") or met.get("reach") or 0, m["timestamp"][:16], bas, met))
rows.sort(key=lambda x: -x[0])
print("toplam", len(rows))
for v, ts, bas, met in rows:
    print(f"{v:>7} | {ts} | kayit {met['saved']} | paylas {met['shares']} | begeni {met['likes']} | yorum {met['comments']} | {bas}")
# 1796850417
