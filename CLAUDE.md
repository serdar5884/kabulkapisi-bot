# kabulkapisi-bot — Kabul Kapısı (@kabulkapisi) Instagram dua botu
- Paylaşım: GitHub Actions (gunluk-dua.yml → bot.py); zamanlama cron-job.org'dan (07:00, 13:00, 17:00, 21:00 TR). Yorum cevapları yorum.py, dakikada bir tetiklenir; repo bu yüzden herkese açık.
- İçerik: dualar.json, listeler.json, bilgi.json; kartlar brand.py, liste_kart.py, bilgi_kart.py; video/Reels video.py, dua_reel.py, animasyon.py.
- Doğruluk: ayet ve hadis dualarında kaynak (sure/ayet, hadis kaynağı) her zaman yazılır; kaynaksız dua ayet/hadis diye sunulmaz.
- Hadis kaynağı (10 Aralık 2026'dan itibaren): yalnızca Riyâzü's-Sâlihîn, Diyanet Yayınları, 3 cilt (2015 baskısı). Metin ve çeviri bu baskıdan alınır; kartta kaynak biçimi "Riyâzü's-Sâlihîn, <hadis no> (Buhârî, Müslim)". Kitabın metni bu repoya konmaz (repo herkese açık, eser telifli); PDF'ler Kabul Kapısı Projesi'nde. İstisna: dualar.json'daki 10 dua (8 hadis duası + 2 özel dua; kaynağı Ebû Dâvûd, Tirmizî, İbn Mâce, Nesâî, Ahmed, Hâkim) kitapta yok ama kullanıcı paylaşılmaya devam etmelerini istedi (10 Aralık 2026) — arşive alma, eski kaynak biçimi kalsın.
- Marka: gece mavisi zemin, sıcak altın ve krem tonları.
- Güvenlik: anahtarlar yalnızca GitHub Secrets'ta (IG_ACCESS_TOKEN, IG_USER_ID, IMGBB_API_KEY, GH_PAT); sohbete token yazılmaz; başka hesaplara otomatik yorum yok.
- Actions: dispatch'ten sonra bekleme döngüsü yok; sonucu kısa bir sorguyla sonra kontrol et.
