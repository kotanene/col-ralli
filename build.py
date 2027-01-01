#!/usr/bin/env python3
"""Çöl Ralli — tek dosyalık sürüm derleyicisi.

Kaynak:  Çöl Ralli.html  (+ three.min.js, manifest, ikonlar, sw.js)
Çıktı:   Çöl Ralli (tek dosya).html  — three.min.js gömülü, çevrimdışı tek dosya.

Kullanım:
    python3 build.py                 # derle ve yaz
    python3 build.py --kontrol       # sadece doğrula (çıktı güncel mi?)
    python3 build.py --kaynak X --cikti Y
"""
import argparse
import hashlib
import os
import re
import sys

KOK = os.path.dirname(os.path.abspath(__file__))
KAYNAK = os.path.join(KOK, "Çöl Ralli.html")
CIKTI = os.path.join(KOK, "Çöl Ralli (tek dosya).html")
THREE = os.path.join(KOK, "three.min.js")

ETIKET = '<script src="three.min.js"></script>'


def derle(kaynak=KAYNAK, cikti=CIKTI, three=THREE):
    with open(kaynak, "r", encoding="utf-8") as f:
        html = f.read()
    with open(three, "r", encoding="utf-8") as f:
        lib = f.read()

    if "</script" in lib.lower():
        raise SystemExit("three.min.js içinde </script dizisi var; satır içine gömülemez.")
    if lib.lstrip().startswith("<") is False and "THREE" not in lib[:4000]:
        raise SystemExit("three.min.js beklenen içerikte değil.")

    adet = html.count(ETIKET)
    if adet != 1:
        raise SystemExit(f"Kaynakta {ETIKET!r} tam olarak 1 kez bulunmalı, bulunan: {adet}")

    gomulu = (
        "<script>/* three.js r128 (MIT) — tek dosya sürümü için gömüldü */\n"
        + lib
        + "\n</script>"
    )
    tek = html.replace(ETIKET, gomulu, 1)

    # Tek dosya sürümü manifest/sw dosyalarına bağımlı olmasın
    tek = tek.replace('<link rel="manifest" href="manifest.webmanifest">\n', "", 1)
    satirlar = tek.split("\n")
    satirlar = [x for x in satirlar if "serviceWorker" not in x and "PWA:" not in x]
    tek = "\n".join(satirlar)
    return tek


def main():
    ap = argparse.ArgumentParser(description="Çöl Ralli tek dosya derleyicisi")
    ap.add_argument("--kaynak", default=KAYNAK)
    ap.add_argument("--cikti", default=CIKTI)
    ap.add_argument("--three", default=THREE)
    ap.add_argument("--kontrol", action="store_true", help="yazmadan yalnızca güncellik denetimi")
    a = ap.parse_args()

    tek = derle(a.kaynak, a.cikti, a.three)
    yeni_ozet = hashlib.sha256(tek.encode("utf-8")).hexdigest()[:16]

    if a.kontrol:
        if not os.path.exists(a.cikti):
            print("EKSİK:", a.cikti)
            sys.exit(1)
        with open(a.cikti, encoding="utf-8") as f:
            eski = f.read()
        eski_ozet = hashlib.sha256(eski.encode("utf-8")).hexdigest()[:16]
        if eski != tek:
            print(f"GÜNCEL DEĞİL: kaynak derlemesi {yeni_ozet}, çıktı {eski_ozet}. `python3 build.py` çalıştır.")
            sys.exit(1)
        print(f"GÜNCEL: {os.path.basename(a.cikti)} ({len(tek) / 1024:.0f} KB, {yeni_ozet})")
        return

    with open(a.cikti, "w", encoding="utf-8") as f:
        f.write(tek)
    print(f"Yazıldı: {os.path.basename(a.cikti)} ({len(tek) / 1024:.0f} KB, {yeni_ozet})")
    print(f"Kaynak : {os.path.basename(a.kaynak)} ({os.path.getsize(a.kaynak) / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
