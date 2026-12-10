"""
Kabul Kapısı — Facebook sayfası paylaşımı

Instagram'a giden her Reels'in aynısını Facebook sayfasına Reels olarak gönderir.
insta.publish_reel() başarılı olduktan sonra çağrılır; burada çıkan hata Instagram'ı etkilemez.

Ortam değişkenleri (GitHub Secrets / Variables):
  FB_PAGE_ID      Facebook sayfasının kimliği
  FB_PAGE_TOKEN   Sayfa erişim token'ı (pages_manage_posts, pages_read_engagement)
  FB_VAKITLER     (isteğe bağlı) yalnızca bu vakitlerde paylaş, örn. "sabah,aksam".
                  Boşsa her Reels Facebook'a da gider.
"""
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import requests

GRAPH = "https://graph.facebook.com/v21.0"
RUPLOAD = "https://rupload.facebook.com/video-upload/v21.0"
PAGE_ID = os.getenv("FB_PAGE_ID", "").strip()
TOKEN = os.getenv("FB_PAGE_TOKEN", "").strip()
VAKITLER = set(filter(None, os.getenv("FB_VAKITLER", "").replace(" ", "").split(",")))


def enabled():
    return bool(PAGE_ID and TOKEN)


def _vakit():
    v = (os.getenv("VAKIT") or "").strip().lower()
    if v:
        return v
    saat = datetime.now(ZoneInfo("Europe/Istanbul")).hour
    return "sabah" if saat < 11 else ("ogle" if saat < 15 else ("ikindi" if saat < 19 else "aksam"))


def _check(r, ne):
    try:
        j = r.json()
    except Exception:
        j = {}
    if r.status_code >= 400 or "error" in j:
        raise RuntimeError(f"{ne} başarısız ({r.status_code}): {j.get('error', r.text[:300])}")
    return j


def publish_reel(video_path, caption):
    """Videoyu sayfaya Reels olarak yükler ve yayınlar. Video kimliğini döndürür."""
    j = _check(requests.post(f"{GRAPH}/{PAGE_ID}/video_reels", timeout=60,
                             data={"upload_phase": "start", "access_token": TOKEN}), "fb reels başlatma")
    vid = j["video_id"]
    boyut = os.path.getsize(video_path)
    with open(video_path, "rb") as f:
        _check(requests.post(f"{RUPLOAD}/{vid}", data=f, timeout=300,
                             headers={"Authorization": f"OAuth {TOKEN}", "offset": "0",
                                      "file_size": str(boyut)}), "fb video yükleme")
    _check(requests.post(f"{GRAPH}/{PAGE_ID}/video_reels", timeout=60,
                         data={"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
                               "description": caption, "access_token": TOKEN}), "fb reels yayınlama")
    print(f"[facebook] ✅ Reels paylaşıldı (video id: {vid})")
    return vid


IG_SATIR = "📲 Instagram'da da takip et: instagram.com/kabulkapisi"


FB_SATIR = "📘 Facebook'ta da bizi bul: facebook.com/kabulkapisi"


def ig_aciklama(caption):
    """Instagram açıklamasına, etiketlerden hemen önce Facebook sayfasının adını ekler."""
    return satir_ekle(caption, FB_SATIR)


def fb_aciklama(caption):
    """Instagram açıklamasına, etiketlerden hemen önce Instagram bağlantısı ekler."""
    return satir_ekle(caption, IG_SATIR)


def satir_ekle(caption, ek):
    satirlar = caption.rstrip().split("\n")
    i = len(satirlar)
    while i > 0 and satirlar[i - 1].strip().startswith("#"):
        i -= 1
    if i == len(satirlar):
        return caption.rstrip() + "\n\n" + ek
    ust = "\n".join(satirlar[:i]).rstrip()
    return ust + "\n\n" + ek + "\n\n" + "\n".join(satirlar[i:])


def paylas(video_path, caption):
    """Instagram'dan sonra çağrılır; hiçbir durumda hata fırlatmaz."""
    caption = fb_aciklama(caption)
    if not enabled():
        return None
    if VAKITLER and _vakit() not in VAKITLER:
        print(f"[facebook] bu vakit ({_vakit()}) Facebook'ta paylaşılmıyor")
        return None
    try:
        return publish_reel(video_path, caption)
    except Exception as e:
        print("[facebook] ⚠️ paylaşılamadı:", e)
        return None


def kontrol():
    """Token ve sayfa erişimini dener (MODE=kontrol içinde çağrılır)."""
    if not enabled():
        print("Facebook: FB_PAGE_ID / FB_PAGE_TOKEN tanımlı değil (Facebook paylaşımı kapalı)")
        return
    r = requests.get(f"{GRAPH}/{PAGE_ID}", params={"fields": "name", "access_token": TOKEN}, timeout=30)
    print("Facebook sayfası:", r.json())
    r = requests.get(f"{GRAPH}/debug_token", params={"input_token": TOKEN, "access_token": TOKEN}, timeout=30)
    d = r.json().get("data", {})
    son = d.get("expires_at")
    print("Facebook token geçerli:", d.get("is_valid"), "| bitiş:",
          "süresiz" if son == 0 else (datetime.fromtimestamp(son).isoformat() if son else "?"),
          "| izinler:", d.get("scopes"))
