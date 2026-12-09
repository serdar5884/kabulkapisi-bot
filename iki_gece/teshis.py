import os, sys, traceback
sys.path.insert(0, os.getcwd())
import insta
cap = open("iki_gece/aciklama.txt", encoding="utf-8").read().strip()
try:
    print("son 90 dk icinde bu aciklamayla paylasim:", insta.yakinda_paylasildi(cap, dakika=90))
except Exception:
    traceback.print_exc()
try:
    print("reels kapsayicisi deneniyor (yayinlanmayacak)...")
    cid = insta.reel_container("iki_gece/sabit_reels.mp4", "test", "iki_gece/sabit_kart.jpg")
    print("kapsayici OK:", cid)
except Exception:
    traceback.print_exc()
