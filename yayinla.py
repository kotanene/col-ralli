#!/usr/bin/env python3
"""Çöl Ralli — GitHub'a tek komutla yayınlama yardımcısı.

Yaptıkları:
  1. GitHub hesabını doğrular
  2. Depoyu oluşturur (varsa devam eder)
  3. GitHub Pages'i "GitHub Actions" kaynağıyla açar
  4. `main` dalını push eder (token'ı diske/remote adresine yazmaz)
  5. Yayın adresini yazdırır; `pages.yml` iş akışı siteyi yayınlar

Kullanım:
    python3 yayinla.py
    python3 yayinla.py --kullanici omer --repo col-ralli --public
    GITHUB_TOKEN=... python3 yayinla.py

Gereken token izinleri (classic PAT): repo, workflow
(Fine-grained: Contents RW, Administration RW, Workflows RW, Pages RW + All repositories)

Token'ı GitHub'da işlem bitince iptal edebilirsin.
"""
import argparse
import base64
import getpass
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

KOK = os.path.dirname(os.path.abspath(__file__))
API = "https://api.github.com"


def istek(yol, token, yontem="GET", veri=None):
    url = yol if yol.startswith("http") else API + yol
    govde = None if veri is None else json.dumps(veri).encode("utf-8")
    req = urllib.request.Request(url, data=govde, method=yontem)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "col-ralli-yayinla")
    if govde is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            ham = r.read().decode("utf-8")
            return r.status, (json.loads(ham) if ham else None)
    except urllib.error.HTTPError as e:
        ham = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(ham)
        except Exception:
            return e.code, {"message": ham[:300]}


def git(*argumanlar, ortam=None, sessiz=False):
    r = subprocess.run(
        ["git", "-C", KOK] + list(argumanlar),
        env=ortam,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    if r.returncode != 0:
        if not sessiz:
            print(r.stdout.strip())
        raise SystemExit("git komutu başarısız: git " + " ".join(argumanlar))
    return r.stdout.strip()


def main():
    ap = argparse.ArgumentParser(description="Çöl Ralli'yi GitHub'a yayınla")
    ap.add_argument("--kullanici", help="GitHub kullanıcı adı")
    ap.add_argument("--repo", default="col-ralli", help="Depo adı (varsayılan: col-ralli)")
    ap.add_argument("--private", action="store_true", help="Özel depo oluştur (Pages için ücretli plan gerekir)")
    ap.add_argument("--aciklama", default="Çöl Ralli — tarayıcıda 3B açık dünya sürüş oyunu")
    ap.add_argument("--token", help="GitHub token (verilmezse ortamdan veya gizli sorudan alınır)")
    a = ap.parse_args()

    token = a.token or os.environ.get("GITHUB_TOKEN") or ""
    if not token:
        print("GitHub Personal Access Token gerekli (classic: repo + workflow).")
        print("Oluştur: GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)")
        token = getpass.getpass("Token (yazarken görünmez): ").strip()
    if not token:
        raise SystemExit("Token boş; işlem iptal edildi.")

    print("• Hesap doğrulanıyor…")
    kod, kullanici = istek("/user", token)
    if kod != 200:
        raise SystemExit("Token doğrulanamadı (%s): %s" % (kod, (kullanici or {}).get("message", kullanici)))
    login = kullanici["login"]
    if a.kullanici and a.kullanici.lower() != login.lower():
        raise SystemExit("Token %s hesabına ait, --kullanici %s ile uyuşmuyor." % (login, a.kullanici))
    print("  ✓ %s olarak giriş yapıldı" % login)

    print("• Depo hazırlanıyor: %s/%s" % (login, a.repo))
    kod, veri = istek("/repos/%s/%s" % (login, a.repo), token)
    if kod == 404:
        kod, veri = istek(
            "/user/repos",
            token,
            "POST",
            {
                "name": a.repo,
                "description": a.aciklama,
                "private": bool(a.private),
                "has_issues": True,
                "has_wiki": False,
                "auto_init": False,
            },
        )
        if kod == 422:
            raise SystemExit("Depo oluşturulamadı: %s" % (veri or {}).get("message", veri))
        if kod not in (200, 201):
            raise SystemExit("Depo oluşturulamadı (%s): %s" % (kod, (veri or {}).get("message", veri)))
        print("  ✓ Depo oluşturuldu")
    elif kod == 200:
        print("  ✓ Depo zaten var, üzerine push edilecek")
    else:
        raise SystemExit("Depo denetlenemedi (%s): %s" % (kod, (veri or {}).get("message", veri)))
    ozel = bool(veri.get("private"))

    print("• GitHub Pages açılıyor (kaynak: GitHub Actions)…")
    kod, pveri = istek("/repos/%s/%s/pages" % (login, a.repo), token)
    if kod == 200:
        print("  ✓ Pages zaten açık")
        if (pveri or {}).get("build_type") not in (None, "workflow"):
            istek("/repos/%s/%s/pages" % (login, a.repo), token, "PUT", {"build_type": "workflow"})
    elif kod == 404:
        kod, pveri = istek("/repos/%s/%s/pages" % (login, a.repo), token, "POST", {"build_type": "workflow"})
        if kod in (200, 201):
            print("  ✓ Pages açıldı")
        elif ozel:
            print("  ! Özel depoda Pages açılamadı (%s). Depoyu public yapınca pages.yml otomatik dener." % kod)
        else:
            print("  ! Pages API ile açılamadı (%s): %s — push sonrası pages.yml 'enablement' ile deneyecek." % (kod, (pveri or {}).get("message", pveri)))
    else:
        print("  ! Pages durumu okunamadı (%s): %s" % (kod, (pveri or {}).get("message", pveri)))

    print("• Git uzak adresi ayarlanıyor…")
    uzak = "https://github.com/%s/%s.git" % (login, a.repo)
    mevcut = subprocess.run(["git", "-C", KOK, "remote", "get-url", "origin"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    if mevcut.returncode == 0:
        git("remote", "set-url", "origin", uzak)
    else:
        git("remote", "add", "origin", uzak)
    dal = git("branch", "--show-current") or "main"
    if dal != "main":
        print("  ! Geçerli dal %s; iş akışları main bekliyor. `git branch -m main` önerilir." % dal)

    print("• Push ediliyor: %s → %s" % (dal, uzak))
    # Token'ı komut satırına/remote adresine yazmamak için geçici GIT_ASKPASS betiği
    fd, ask = tempfile.mkstemp(prefix="cr-ask-", suffix=".sh")
    try:
        with os.fdopen(fd, "w") as f:
            f.write('#!/bin/sh\ncase "$1" in\n  *sername*) echo "x-access-token" ;;\n  *) echo "$CR_TOKEN" ;;\nesac\n')
        os.chmod(ask, 0o700)
        ortam = os.environ.copy()
        ortam.update({"GIT_ASKPASS": ask, "GIT_TERMINAL_PROMPT": "0", "CR_TOKEN": token})
        cikti = git("push", "-u", "origin", "main", ortam=ortam)
        if cikti:
            print("  " + cikti.replace("\n", "\n  "))
        # main dışındaki dalı da gönder (varsa)
        if dal not in ("main",):
            git("push", "-u", "origin", dal, ortam=ortam)
    finally:
        try:
            os.remove(ask)
        except OSError:
            pass

    adres = "https://%s.github.io/%s/" % (login, a.repo)
    print("\n✓ Kod GitHub'a gönderildi: https://github.com/%s/%s" % (login, a.repo))
    if ozel:
        print("  Not: Depo özel. GitHub Pages ücretsiz hesaplarda yalnızca public depolarda yayınlanır.")
    else:
        print("• GitHub Actions 'GitHub Pages'e Yayınla' iş akışını çalıştırıyor (1-3 dk).")
        print("  Yayın adresi: %s" % adres)
        print("  İlerleme: https://github.com/%s/%s/actions" % (login, a.repo))
    print("\nGüvenlik: kullandığın token'ı GitHub → Settings → Developer settings → Tokens bölümünden iptal edebilirsin.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nİptal edildi.")
        sys.exit(130)
