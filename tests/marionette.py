#!/usr/bin/env python3
"""Çöl Ralli — duman (smoke) testleri.

Headless Firefox + Marionette protokolü ile oyunu gerçek tarayıcıda açar,
temel akışları (başlatma, sürüş, çarpışma, su, zıplama, harita, fotoğraf,
zaman denemesi, hayalet, dünya değiştirme, garaj, dil, gece, gamepad ve
tek dosya derlemesi) uçtan uca doğrular.

Gereksinim: firefox (PATH'te), python3 (harici paket gerekmez).
Kullanım:
    python3 tests/smoke.py            # hepsi
    python3 tests/smoke.py --hizli    # tek dosya / PWA bölümlerini atla
    python3 tests/smoke.py --pwa      # http üzerinden service worker testi de çalıştır
"""
import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANA = os.path.join(KOK, "Çöl Ralli.html")
TEK = os.path.join(KOK, "Çöl Ralli (tek dosya).html")

PROFIL_USER_JS = """\
user_pref("webgl.force-enabled", true);
user_pref("webgl.disabled", false);
user_pref("webgl.disable-fail-if-major-performance-caveat", true);
user_pref("webgl.out-of-process", false);
user_pref("gfx.webrender.software", true);
user_pref("layers.acceleration.force-enabled", true);
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("datareporting.policy.dataSubmissionEnabled", false);
user_pref("browser.startup.homepage_override.mstone", "ignore");
user_pref("browser.aboutwelcome.enabled", false);
user_pref("toolkit.startup.max_resumed_crashes", -1);
user_pref("marionette.port", %d);
"""


def bos_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class Tarayici:
    def __init__(self, yol=None, gorunur=False):
        self.yol = yol or shutil.which("firefox") or shutil.which("firefox-esr")
        if not self.yol:
            raise RuntimeError("firefox bulunamadı (PATH'e ekleyin ya da FIREFOX ortam değişkeni verin)")
        self.prof = tempfile.mkdtemp(prefix="col-ralli-test-")
        self.port = bos_port()
        with open(os.path.join(self.prof, "user.js"), "w") as f:
            f.write(PROFIL_USER_JS % self.port)
        args = [self.yol]
        if not gorunur:
            args.append("--headless")
        args += ["--profile", self.prof, "--marionette", "--no-remote"]
        self.surec = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.sok = None
        for _ in range(160):
            try:
                self.sok = socket.create_connection(("127.0.0.1", self.port), timeout=1)
                break
            except OSError:
                if self.surec.poll() is not None:
                    raise RuntimeError("firefox başlatılamadı (port %d)" % self.port)
                time.sleep(0.25)
        if not self.sok:
            raise RuntimeError("Marionette portuna bağlanılamadı")
        self.sok.settimeout(180)
        self.buf = b""
        self.id = 0
        self._oku()  # el sıkışma
        self.cmd("WebDriver:NewSession", {"capabilities": {}})

    def _oku(self):
        while b":" not in self.buf:
            parca = self.sok.recv(65536)
            if not parca:
                raise RuntimeError("Marionette bağlantısı kapandı")
            self.buf += parca
        n, kalan = self.buf.split(b":", 1)
        n = int(n)
        while len(kalan) < n:
            kalan += self.sok.recv(65536)
        ham, self.buf = kalan[:n], kalan[n:]
        return json.loads(ham.decode("utf-8"))

    def cmd(self, method, params=None):
        self.id += 1
        veri = json.dumps([0, self.id, method, params or {}]).encode("utf-8")
        self.sok.sendall(str(len(veri)).encode() + b":" + veri)
        while True:
            r = self._oku()
            if r[0] == 1 and r[1] == self.id:
                if r[2]:
                    hata = r[2]
                    raise RuntimeError("%s: %s" % (method, hata.get("message", hata) if isinstance(hata, dict) else hata))
                return r[3]

    def git(self, url):
        self.cmd("WebDriver:Navigate", {"url": url})

    def js(self, kod, sure=30000):
        r = self.cmd("WebDriver:ExecuteScript", {"script": kod, "args": [], "scriptTimeout": sure})
        return r.get("value")

    def bekle(self, kosul, sure=20, adim=0.1):
        """kosul: JS ifadesi (doğru dönerse biter)."""
        son = time.time() + sure
        while time.time() < son:
            try:
                if self.js("return !!(" + kosul + ")"):
                    return True
            except RuntimeError:
                pass
            time.sleep(adim)
        return False

    def kapat(self):
        try:
            self.cmd("Marionette:Quit", {"flags": ["eForceQuit"]})
        except Exception:
            pass
        try:
            self.sok.close()
        except Exception:
            pass
        try:
            self.surec.wait(timeout=8)
        except Exception:
            self.surec.kill()
        shutil.rmtree(self.prof, ignore_errors=True)


def dosya_url(yol):
    return "file://" + urllib.parse.quote(yol)


class Test:
    def __init__(self, baslik, hizli=False):
        self.baslik = baslik
        self.hizli = hizli
        self.gecen = 0
        self.kalan = []

    def ok(self, ad, kosul, detay=""):
        if kosul:
            self.gecen += 1
            print("  ✓ %s" % ad)
        else:
            self.kalan.append(ad)
            print("  ✗ %s %s" % (ad, detay))

    def bolum(self, ad):
        print("\n== %s ==" % ad)

    def sonuc(self):
        print("\n%s: %d başarılı, %d başarısız" % (self.baslik, self.gecen, len(self.kalan)))
        for k in self.kalan:
            print("  - BAŞARISIZ:", k)
        return len(self.kalan) == 0


def oyun_ac(t, b, url, tek_dosya=False):
    """Sayfayı açar, hazır olmasını bekler; temel açılış kontrollerini yapar."""
    b.cmd("WebDriver:Navigate", {"url": "about:blank"})
    b.git(url)
    b.bekle("!!window.__CPG__", sure=45)
    b.js("try{localStorage.clear()}catch(e){}; return 1")
    b.cmd("WebDriver:Navigate", {"url": "about:blank"})
    b.git(url)
    hazir = b.bekle("window.__CPG__ && window.__CPG__.hazir()", sure=45)
    t.ok("%s: oyun hazır" % t.baslik, hazir)
    if not hazir:
        hata = b.js("return {yuk: document.getElementById('yuklemeYazi') && document.getElementById('yuklemeYazi').textContent, hata: window.__hatalar, hataKutu: document.getElementById('hataMesaj') && document.getElementById('hataMesaj').textContent}")
        t.ok("%s: açılış hatası ayrıntısı" % t.baslik, False, str(hata))
        return False
    d = b.js("var c=window.__CPG__, d=c.durum(); return {durum:d.durum,dunya:d.dunya,hazir:d.hazir,hatalar:d.hatalar,perdeGizli:d.perdeGizli,arabaSay:d.arabaSay,yildizToplam:d.yildizToplam,engelSay:d.engelSay,trafikSay:d.trafikSay,bulutSay:d.bulutSay,kusSay:d.kusSay,topSay:d.topSay,baslik:d.baslik,post:c.POST}")
    t.ok("menü açılışta", d["durum"] == "menu" and d["perdeGizli"] is False, str(d))
    t.ok("hata kaydı boş", d["hatalar"] == [], str(d["hatalar"]))
    t.ok("ilk dünya yüklendi (çöl)", d["dunya"] == "col" and "Çöl" in d["baslik"], str(d["dunya"]))
    t.ok("toplanabilir ve engeller üretildi", d["yildizToplam"] >= 30 and d["engelSay"] > 100, str((d["yildizToplam"], d["engelSay"])))
    t.ok("canlı dünya öğeleri var", d["trafikSay"] >= 3 and d["bulutSay"] > 0 and d["kusSay"] > 0, str((d["trafikSay"], d["bulutSay"], d["kusSay"])))
    t.ok("bloom son işleme etkin", d["post"] is True)
    # Çok yavaş (yazılımsal WebGL'li) ortamlarda sürekli kare çizimi oyun döngüsünü
    # kilitliyor; kare hızını ölçüp gerekiyorsa döngüdeki çizimi kapat (fotoğraf modu
    # ve diğer açık render çağrıları etkilenmez).
    b.js("window.__kareTest={n:0,t0:performance.now()};(function f(){window.__kareTest.n++;if(performance.now()-window.__kareTest.t0<700)requestAnimationFrame(f)})(); return 1")
    time.sleep(0.8)
    fps = b.js("var k=window.__kareTest; return k.n/((performance.now()-k.t0)/1000)")
    if isinstance(fps, (int, float)) and fps < 12:
        b.js("window.__CPG__.renderAtla(true); return 1")
        print("  i %s: ortam yavaş (%.1f kare/sn) — sürekli çizim kapatıldı, mantık tam hızda test ediliyor" % (t.baslik, fps))
    if tek_dosya:
        t.ok("tek dosya: three gömülü, dış three isteği yok", b.js("return !document.querySelector('script[src]')"))
    return True


def baslat_ve_bekle(b, bekle=3.4):
    b.js("window.__CPG__.tusTemizle(); window.__CPG__.baslat(); return 1")
    return b.bekle("window.__CPG__.durum().durum==='yaris'", sure=8)


def test_oyun(t, b):
    url = dosya_url(ANA)
    if not oyun_ac(t, b, url):
        return
    c = "var c=window.__CPG__;"

    # 1) Serbest sürüş + sayısal kararlılık
    t.bolum("Serbest sürüş, fizik, toplanabilirler")
    b.js(c + "c.sec('mod','serbest'); return 1")
    t.ok("geri sayım başladı", baslat_ve_bekle(b))
    b.js("window.__CPG__.tus.gaz=true; return 1")
    time.sleep(2.2)
    d = b.js(c + "var o=c.oyuncu(), d=c.durum(); return {v:o.v,kmh:d.oyuncu.kmh,x:o.x,z:o.z,y:o.y,hatalar:d.hatalar,sinir:c.W.sinirDuvari?1:0}")
    t.ok("gazla hızlanıyor", d["v"] > 15 and d["v"] == d["v"], str(d))
    t.ok("sürüşte NaN yok", all(isinstance(d[k], (int, float)) and d[k] == d[k] for k in ("x", "z", "y", "v")), str(d))
    t.ok("görsel sınır duvarı kurulu", d["sinir"] == 1)
    b.js("window.__CPG__.tus.gaz=false; return 1")

    # 2) Yıldız toplama, kredi/xp
    r = b.js("""
      var c=window.__CPG__, o=c.oyuncu(), y=c.YILDIZLAR.find(function(y){return y.aktif});
      window.__once={puan:c.durum().puan,kredi:c.durum().kredi,xp:c.durum().xp};
      o.x=y.x; o.z=y.z; o.y=y.y; o.vx=0; o.vz=0; return {y:y.y, x:y.x};
    """)
    time.sleep(0.5)
    r = b.js(c + "var d=c.durum(); return {puan:d.puan,kredi:d.kredi,xp:d.xp,yildizSay:d.yildizSay,once:window.__once,hatalar:d.hatalar}")
    t.ok("yıldız toplandı ve puan arttı", r["yildizSay"] == 1 and r["puan"] >= r["once"]["puan"] + 100, str(r))
    t.ok("yıldız kredi + XP verdi", r["kredi"] > r["once"]["kredi"] and r["xp"] > r["once"]["xp"], str(r))

    # 3) Zıplama / havada kalma / iniş bonusu
    b.js(c + "c.sec('mod','serbest'); c.zipla(8); return 1")
    r = b.js(c + "var o=c.oyuncu(); return {havada:o.havada, vy:o.vy}")
    t.ok("zıplama havada başladı", r["havada"] is True and 5 < r["vy"] <= 8, str(r))
    time.sleep(1.5)
    r = b.js(c + "var o=c.oyuncu(), d=c.durum(); return {havada:o.havada, puan:d.puan, havaMax:c.PROFIL.istat.hava||0, hatalar:d.hatalar, y:o.y, zemin:c.zeminY(o.x,o.z)}")
    t.ok("iniş yapıldı ve süre kaydedildi", (not r["havada"]) and r["havaMax"] > 0.3 and abs(r["y"] - r["zemin"]) < 1.5, str(r))

    # 4) Su (yüzme) davranışı
    b.js(c + "var o=c.oyuncu(), s=c.durum().su; o.x=s.x; o.z=s.z; o.vx=0; o.vz=0; o.havada=false; return 1")
    time.sleep(0.6)
    r = b.js(c + "var o=c.oyuncu(), d=c.durum(); return {su:d.suIcinde, y:o.y, sy:c.W.su.y, hatalar:d.hatalar}")
    t.ok("göle girince su içi algılandı", r["su"] == 1 and abs(r["y"] - r["sy"]) < 1.5, str(r))

    # 5) Engel çarpışması (kaya/ağaç)
    r = b.js("""
      var c=window.__CPG__, o=c.oyuncu(), W=c.W;
      var e=W.engeller[Math.floor(W.engeller.length/2)];
      o.x=e.x-6; o.z=e.z; o.h=0; o.vx=0; o.vz=0; o.y=c.zeminY(o.x,o.z); o._yT=o.y; o.havada=false;
      window.__e={x:e.x,z:e.z,r:e.r}; c.tus.gaz=true; c.tus.turbo=true;
      return window.__e;
    """)
    time.sleep(1.1)
    b.js("window.__CPG__.tusTemizle(); return 1")
    s = b.js(c + "var o=c.oyuncu(); return {x:o.x,z:o.z,e:window.__e,hatalar:c.durum().hatalar}")
    uzak = ((s["x"] - s["e"]["x"]) ** 2 + (s["z"] - s["e"]["z"]) ** 2) ** 0.5
    t.ok("engel aracı durdurdu (içinden geçilmiyor)", uzak >= s["e"]["r"] + 1.0, str(s))

    # 6) Sınır uyarısı
    b.js(c + "var o=c.oyuncu(); o.x=975; o.z=0; o.vx=10; return 1")
    time.sleep(0.3)
    r = b.js(c + "var o=c.oyuncu(); return {x:o.x, uyari:document.getElementById('uyari').textContent, kirmizi:document.getElementById('uyari').classList.contains('kirmizi')}")
    t.ok("harita sınırı uyarısı çıkıyor", r["kirmizi"] and "sınır" in r["uyari"] and r["x"] <= 982.5, str(r))

    # 7) Duraklat / devam
    b.js(c + "c.oyuncuyuPisteAl(); c.duraklat(); return 1")
    r = b.js(c + "var d=c.durum(); return {durum:d.durum, gizli:d.duraklatGizli}")
    t.ok("duraklatma çalışıyor", r["durum"] == "duraklat" and r["gizli"] is False, str(r))
    b.js(c + "c.devamEt(); return 1")
    r = b.js(c + "return window.__CPG__.durum().durum")
    t.ok("devam etme çalışıyor", r == "yaris", str(r))

    # 8) Mini harita + tam harita + işaret + hızlı seyahat
    t.bolum("Harita, işaret, hızlı seyahat")
    r = b.js(c + "return {statik:!!c.W && !!document.getElementById('harita'), hazir:typeof c.haritaHazirla==='function'}")
    b.js(c + "c.haritaAc(); return 1")
    r = b.js("""
      var c=window.__CPG__; var r={durum:c.durum().durum, harita:c.durum().harita,
        nokta:c.hizliNoktalarAl().length, acik:!document.getElementById('haritaTam').classList.contains('gizli')};
      var cv=document.getElementById('haritaBuyuk'), rc=cv.getBoundingClientRect();
      cv.dispatchEvent(new MouseEvent('click',{clientX:rc.left+rc.width*0.5, clientY:rc.top+rc.height*0.5, bubbles:true}));
      r.wp=c.isaretAl(); return r;
    """)
    t.ok("tam harita açıldı ve oyunu duraklattı", r["harita"] and r["acik"] and r["durum"] == "duraklat" and r["nokta"] >= 4, str(r))
    t.ok("haritaya tıklayınca işaret kondu", r["wp"] is not None and abs(r["wp"]["x"]) < 30 and abs(r["wp"]["z"]) < 30, str(r))
    r = b.js("""
      var c=window.__CPG__, n=c.hizliNoktalarAl()[1]; c.hizliSeyahat(n);
      var o=c.oyuncu(), d=c.durum(); return {durum:d.durum, harita:d.harita, x:o.x, z:o.z, nx:n.x, nz:n.z, hatalar:d.hatalar};
    """)
    t.ok("serbest sürüşte hızlı seyahat ışınladı", (not r["harita"]) and r["durum"] == "yaris" and abs(r["x"] - r["nx"]) < 2 and abs(r["z"] - r["nz"]) < 2, str(r))

    # 9) Fotoğraf modu
    t.bolum("Fotoğraf modu")
    r = b.js(c + "document.getElementById('fotoBtn').click(); return {durum:c.durum().durum, foto:c.durum().foto, panel:!document.getElementById('fotoPanel').classList.contains('gizli')}")
    t.ok("fotoğraf modu açıldı", r["foto"] and r["durum"] == "foto" and r["panel"], str(r))
    r = b.js("""
      var c=window.__CPG__; document.querySelector('#fotoFiltre button[data-filtre=noir]').click();
      var f=document.getElementById('gorsel').style.filter;
      var v=c.fotoVeri(); return {f:f, len:v&&v.url?v.url.length:0, pref:v&&v.url.slice(0,15), ad:v&&v.ad, hata:c.durum().hatalar};
    """)
    t.ok("filtre uygulandı", "grayscale" in r["f"], str(r))
    t.ok("kare yakalandı (jpeg data URL)", r["len"] > 5000 and r["pref"] == "data:image/jpeg", str(r)[:200])
    r = b.js("var c=window.__CPG__; c.fotoCik(); return {durum:c.durum().durum, foto:c.durum().foto, f:document.getElementById('gorsel').style.filter}")
    t.ok("fotoğraftan çıkınca filtre temizlendi", r["durum"] == "yaris" and (not r["foto"]) and r["f"] == "", str(r))

    # 10) Kamera kipleri
    t.bolum("Kamera ve gece ışıkları")
    r = b.js(c + "var out=[]; for(var i=0;i<4;i++){c.kameraModAyarla(i); out.push(c.kameraMod)} return out")
    t.ok("4 kamera modu seçilebiliyor", r == [0, 1, 2, 3], str(r))
    b.js(c + "c.kameraModAyarla(0); return 1")
    r = b.js(c + "c.sec('isik','gece'); var d=c.durum(); return {gece:d.gece, fog:c.sahne.fog.color.getHexString(), exp:c.ren.toneMappingExposure}")
    t.ok("gece ışık kipi uygulandı", r["gece"] == 1 and r["exp"] < 1.0, str(r))
    time.sleep(0.8)
    r = b.js(c + "var d=c.durum(); return {far:d.far, far2:d.far2}")
    t.ok("gece farları açıldı", r["far"] > 3.0 and r["far2"] > 3.0, str(r))
    r = b.js(c + "c.sec('isik','dinamik'); return c.durum().gece")
    t.ok("dinamik gündüz-gece döngüsü çalışıyor", 0 <= r <= 1, str(r))
    r = b.js(c + "c.sec('isik','varsayilan'); return {gece:c.durum().gece, fog:c.sahne.fog.color.getHexString()}")
    t.ok("varsayılan ışığa dönüldü", r["gece"] == 0 and r["fog"] != "070a18", str(r))

    # 10b) Klavye kısayolları
    t.bolum("Klavye kısayolları")
    def tus(kod, tur="keydown"):
        b.js("window.dispatchEvent(new KeyboardEvent(%s,{code:%s,bubbles:true})); return 1" % (json.dumps(tur), json.dumps(kod)))
    b.js(c + "c.kameraModAyarla(0); c.sec('sesVol',80); return 1")
    tus("KeyC")
    r = b.js(c + "return {km:c.kameraMod}")
    t.ok("C kamera değiştiriyor", r["km"] == 1, str(r))
    tus("KeyM")
    r = b.js(c + "return c.ayar.sesVol")
    t.ok("M sesi kısıyor", r == 0, str(r))
    tus("KeyM")
    r = b.js(c + "return c.ayar.sesVol")
    t.ok("M sesi geri açıyor", r == 80, str(r))
    tus("Tab")
    r = b.js(c + "var d=c.durum(); return {h:d.harita, d:d.durum}")
    t.ok("Tab haritayı açıyor", r["h"] and r["d"] == "duraklat", str(r))
    tus("Escape")
    r = b.js(c + "var d=c.durum(); return {h:d.harita, d:d.durum}")
    t.ok("Esc haritayı kapatıyor", (not r["h"]) and r["d"] == "yaris", str(r))
    tus("KeyV")
    r = b.js(c + "return c.durum().foto")
    t.ok("V fotoğraf modunu açıyor", r is True, str(r))
    tus("KeyV")
    tus("KeyP")
    r = b.js(c + "var d=c.durum(); return {f:d.foto, d:d.durum, g:d.duraklatGizli}")
    t.ok("P duraklatıyor", r["d"] == "duraklat" and r["g"] is False and (not r["f"]), str(r))
    tus("KeyP")
    r = b.js(c + "return c.durum().durum")
    t.ok("P devam ettiriyor", r == "yaris", str(r))
    tus("KeyW")
    time.sleep(0.15)
    tut = b.js(c + "return c.girdiAl().gaz")
    tus("KeyW", "keyup")
    bos = b.js(c + "return c.girdiAl().gaz")
    t.ok("W basılı tutma gazı ateşliyor", tut is True and bos is False, str((tut, bos)))

    # 11) Zaman denemesi, kontrol noktaları, madalya, hayalet
    t.bolum("Zaman denemesi, madalya, hayalet")
    b.js(c + "c.anaMenuyeDon(); c.sec('mod','zaman'); c.sec('etap',0); return 1")
    r = b.js(c + "var e=c.etap(); return {cp:e&&e.cp.length, uzunluk:e&&e.uzunluk, etapAd:e&&e.ad, segment:document.querySelectorAll('#etapSeg button').length}")
    t.ok("etap oluşturuldu (12 kontrol noktası)", r["cp"] == 12 and r["uzunluk"] > 500 and r["segment"] >= 4, str(r))
    t.ok("zaman denemesi başladı", baslat_ve_bekle(b))
    time.sleep(0.25)
    r = b.js(c + "var d=c.durum(); return {zt:d.zamanDeneme, cp:d.cpIndex, toplam:d.cpToplam, mesafe:d.cpMesafe}")
    t.ok("kontrol noktası takibi aktif", r["zt"] and r["cp"] == 0 and r["toplam"] == 12 and r["mesafe"] > 0, str(r))
    for i in range(12):
        b.js("var c=window.__CPG__, o=c.oyuncu(), e=c.etap(), ci=c.cp().cpIndex; if(e&&ci<e.cp.length){var n=e.cp[ci]; o.x=n.x; o.z=n.z; o.y=n.y||o.y; o.vx=0; o.vz=0} return 1")
        time.sleep(0.28)
    time.sleep(0.4)
    r = b.js(c + "var d=c.durum(); return {durum:d.durum, cp:c.cp(), sonuc:!document.getElementById('sonuc').classList.contains('gizli'), icerik:document.getElementById('sonucIcerik').innerText, hayaletBtn:!document.getElementById('sonucHayalet').classList.contains('gizli'), hayaletN:(c.sonHayalet()||[]).length, kredi:d.kredi, xp:d.xp, hatalar:d.hatalar}")
    t.ok("tüm noktalardan geçince etap bitti", r["durum"] == "sonuc" and r["sonuc"] and r["cp"]["yarisBitti"], str(r)[:220])
    t.ok("sonuç panelinde altın madalya ve yeni rekor var", "Altın" in r["icerik"] and "YENİ REKOR" in r["icerik"], r["icerik"][:160])
    t.ok("hayalet kaydı oluştu", r["hayaletN"] > 10 and r["hayaletBtn"], str(r["hayaletN"]))
    t.ok("etap ödülü verildi (kredi/XP)", r["kredi"] >= 600 and r["xp"] >= 300, str((r["kredi"], r["xp"])))
    r = b.js(c + "return {zaman:JSON.parse(localStorage.getItem('cr_zaman_v1')||'{}'), hayalet:Object.keys(localStorage).filter(function(k){return k.indexOf('cr_hayalet_')===0}).length}")
    t.ok("süre ve hayalet kalıcı kaydedildi", bool(r["hayalet"]) and "col" in r["zaman"], str(r)[:160])
    b.js(c + "document.getElementById('sonucHayalet').click(); return 1")
    time.sleep(0.6)
    r = b.js(c + "var d=c.durum(); return {durum:d.durum, izleme:c.cp().hayaletIzleme, hd:c.hayaletDurum()}")
    t.ok("hayalet izleme başladı", r["durum"] == "yaris" and r["izleme"] and r["hd"] is not None, str(r))
    bitti = b.bekle("window.__CPG__.durum().durum==='menu'", sure=12)
    r = b.js(c + "var d=c.durum(); return {durum:d.durum, izleme:c.cp().hayaletIzleme, hatalar:d.hatalar}")
    t.ok("hayalet turu bitince menüye dönüldü", bitti and (not r["izleme"]) and r["hatalar"] == [], str(r))

    # 12) Garaj: yükseltme + boya + başarımlar
    t.bolum("Garaj, yükseltme, boya, başarımlar")
    r = b.js("""
      var c=window.__CPG__; c.sec('kredi',5000); c.sec('mod','serbest'); c.sec('etap',0); c.garajCiz();
      var k0=c.PROFIL.kredi, hiz0=c.spec().hiz;
      var b=document.querySelector('#garajYukselti button[data-y=motor]'); b.click();
      var lv=c.PROFIL.yukselti[c.ayar.araba]&&c.PROFIL.yukselti[c.ayar.araba].motor;
      var b2=document.querySelector('#boyaSec button[data-boya]:not(.aktif)'); var renk=b2&&b2.dataset.boya; b2.click();
      return {lv:lv, renk:renk, boya:c.PROFIL.boya[c.ayar.araba], k0:k0, kredi:c.PROFIL.kredi, hiz0:hiz0, hiz:c.spec().hiz, basarim:Object.keys(c.PROFIL.basarim), hatalar:c.durum().hatalar};
    """)
    t.ok("motor yükseltmesi satın alındı", r["lv"] == 1 and r["k0"] - r["kredi"] <= 300, str(r)[:200])
    t.ok("yükseltme araç performansına yansıdı", r["hiz"] > r["hiz0"], str((r["hiz0"], r["hiz"])))
    t.ok("boya seçildi", r["renk"] and r["boya"] == r["renk"], str((r["renk"], r["boya"])))
    t.ok("başarımlar tetiklendi", "garaj" in r["basarim"] and "boyaci" in r["basarim"], str(r["basarim"]))

    # 13) Dünya değiştirme (kar: buz, yeşil) + önbellek
    t.bolum("Dünyalar arası geçiş (asenkron yükleme)")
    b.js(c + "c.sec('dunya','kar'); return 1")
    t.ok("kar dünyası yüklendi", b.bekle("window.__CPG__.durum().dunya==='kar' && !window.__CPG__.durum().yukleniyor", sure=40))
    r = b.js(c + "var d=c.durum(); return {baslik:d.baslik, su:d.su, hatalar:d.hatalar, yildiz:d.yildizToplam, engel:d.engelSay, durum:d.durum}")
    t.ok("kar dünyası öğeleri hazır", "Kar" in r["baslik"] and r["su"] and "Donmuş" in r["su"]["ad"] and r["hatalar"] == [] and r["durum"] == "menu", str(r))
    t.ok("kar dünyası başlatılabiliyor", baslat_ve_bekle(b))
    b.js(c + "var o=c.oyuncu(), s=c.durum().su; o.x=s.x; o.z=s.z; o.vx=0; o.vz=0; return 1")
    time.sleep(0.5)
    r = b.js(c + "var d=c.durum(); return {su:d.suIcinde, hatalar:d.hatalar}")
    t.ok("donmuş gölde buz fiziği etkin", r["su"] == 2, str(r))
    b.js(c + "c.anaMenuyeDon(); c.sec('dunya','yesil'); return 1")
    t.ok("yeşil dünya yüklendi", b.bekle("window.__CPG__.durum().dunya==='yesil' && !window.__CPG__.durum().yukleniyor", sure=40))
    r = b.js(c + "var d=c.durum(); return {baslik:d.baslik, hatalar:d.hatalar, obj:window.__CPG__.sahne.children.length}")
    t.ok("yeşil dünya hatasız", "Yeşil" in r["baslik"] and r["hatalar"] == [], str(r))
    time.sleep(3.0)
    r = b.js(c + "return {durumlar:window.__CPG__.durum().durumlar, hatalar:c.durum().hatalar}")
    t.ok("eski dünya önbellekten atıldı, hata yok", len(r["durumlar"]) == 1 and r["durumlar"][0] == "yesil" and r["hatalar"] == [], str(r))
    b.js(c + "c.sec('dunya','col'); return 1")
    t.ok("çöl dünyasına geri dönüldü", b.bekle("window.__CPG__.durum().dunya==='col' && !window.__CPG__.durum().yukleniyor", sure=40))

    # 14) Dil değiştirme
    t.bolum("Dil (TR/EN)")
    r = b.js(c + "c.sec('dil','en'); var r={basla:document.getElementById('basla').innerText, ipucu:document.getElementById('ipucu').innerText, baslik:document.getElementById('baslik').innerText}; c.sec('dil','tr'); r.tr=document.getElementById('basla').innerText; return r")
    t.ok("İngilizce arayüz", "Start Driving" in r["basla"] and "gas" in r["ipucu"].lower(), str(r)[:160])
    t.ok("Türkçeye geri dönüş", "Sürüşe Başla" in r["tr"], str(r["tr"]))

    # 15) Gamepad (sahte kol)
    t.bolum("Gamepad desteği")
    b.js(c + "c.anaMenuyeDon(); window.__pad=null; navigator.getGamepads=function(){return window.__pad?[window.__pad]:[]}; return 1")
    b.js(c + "window.__pad={connected:true,id:'Test Pad',axes:[0,0],buttons:Array.from({length:17},function(_,i){return {pressed:i===9,value:i===9?1:0}})}; return 1")
    time.sleep(0.3)
    r = b.js(c + "return {durum:c.durum().durum}")
    t.ok("gamepad Start ile yarış başladı", r["durum"] == "geri", str(r))
    b.js(c + "window.__pad={connected:true,id:'Test Pad',axes:[0,0],buttons:Array.from({length:17},function(_,i){return {pressed:false,value:0}})}; return 1")
    time.sleep(3.3)
    b.js(c + "window.__pad={connected:true,id:'Test Pad',axes:[0.9,0],buttons:Array.from({length:17},function(_,i){return {pressed:i===7||i===1,value:(i===7||i===1)?1:0}})}; return 1")
    time.sleep(1.2)
    r = b.js(c + "var o=c.oyuncu(), g=c.girdiAl(), d=c.durum(); return {v:o.v, yon:g.yon, gaz:g.gaz, turbo:g.turbo, dir:o.direksiyon, hatalar:d.hatalar}")
    t.ok("analog direksiyon + gaz + nitro çalışıyor", r["v"] > 8 and r["yon"] > 0.5 and r["gaz"] and r["turbo"] and r["dir"] > 0.3, str(r))
    b.js(c + "navigator.getGamepads=function(){return []}; c.tusTemizle(); c.anaMenuyeDon(); return 1")
    time.sleep(0.3)
    r = b.js(c + "var d=c.durum(); return {durum:d.durum, hatalar:d.hatalar}")
    t.ok("gamepad çıkarılınca temizlendi", r["durum"] == "menu" and r["hatalar"] == [], str(r))

    # 16) Kalıcılık: sayfa yeniden yüklenince rekor/profil korunuyor
    t.bolum("Kalıcılık (yeniden yükleme)")
    once = b.js("return {profil:JSON.parse(localStorage.getItem('cr_profil_v1')||'{}'), zaman:JSON.parse(localStorage.getItem('cr_zaman_v1')||'{}')}")
    b.cmd("WebDriver:Navigate", {"url": "about:blank"})
    b.git(url)
    ok = b.bekle("window.__CPG__ && window.__CPG__.hazir()", sure=45)
    r = b.js(c + "var d=c.durum(); return {kredi:d.kredi, xp:d.xp, rekor:d.rekor, hatalar:d.hatalar, basarim:Object.keys(c.PROFIL.basarim), yukselti:c.PROFIL.yukselti, zaman:JSON.parse(localStorage.getItem('cr_zaman_v1')||'{}')}")
    t.ok("yeniden açılışta profil ve rekorlar korundu", ok and "col" in r["zaman"] and r["kredi"] == once["profil"].get("kredi", r["kredi"]) and r["hatalar"] == [], str(r)[:200])
    # test sonrası temiz başlangıç
    b.js("localStorage.clear(); return 1")


def test_tek_dosya(t, b):
    t.bolum("Tek dosya derlemesi (Çöl Ralli (tek dosya).html)")
    if not os.path.exists(TEK):
        t.ok("tek dosya derlemesi mevcut", False, "önce python3 build.py")
        return
    if not oyun_ac(t, b, dosya_url(TEK), tek_dosya=True):
        return
    t.ok("tek dosyada da sürüş başlıyor", baslat_ve_bekle(b))
    b.js("window.__CPG__.tus.gaz=true; return 1")
    time.sleep(1.6)
    b.js("window.__CPG__.tusTemizle(); return 1")
    r = b.js("var c=window.__CPG__, o=c.oyuncu(), d=c.durum(); return {v:o.v, x:o.x, hatalar:d.hatalar, dunya:d.dunya, yildiz:d.yildizToplam}")
    t.ok("tek dosyada araç hareket ediyor, hata yok", r["v"] > 10 and r["hatalar"] == [] and r["dunya"] == "col", str(r))


def test_pwa(t, b):
    t.bolum("HTTP + PWA (manifest, service worker, çevrimdışı önbellek)")
    import http.server
    import functools

    port = bos_port()
    class Sessiz(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    sinif = functools.partial(Sessiz, directory=KOK)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), sinif)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        url = "http://127.0.0.1:%d/%s" % (port, urllib.parse.quote("Çöl Ralli.html"))
        b.cmd("WebDriver:Navigate", {"url": "about:blank"})
        b.git(url)
        t.ok("http üzerinden oyun hazır", b.bekle("window.__CPG__ && window.__CPG__.hazir()", sure=45))
        r = b.cmd("WebDriver:ExecuteAsyncScript", {"script": """
          var cb=arguments[arguments.length-1];
          (async function(){
            try{
              var reg=await Promise.race([navigator.serviceWorker.ready, new Promise(function(_,rej){setTimeout(function(){rej(new Error('zaman aşımı'))},15000)})]);
              var keys=await caches.keys();
              var c=await caches.open(keys[0]);
              var istekler=await c.keys();
              var mf=await fetch('manifest.webmanifest'); var mj=await mf.json();
              cb({scope:reg.scope, aktif:!!reg.active, cache:keys, adet:istekler.length, manifestAd:mj.name, ikon:mj.icons.length, start:mj.start_url});
            }catch(e){cb({hata:String(e)})}
          })();
        """, "args": [], "scriptTimeout": 30000}).get("value")
        t.ok("service worker kayıt ve aktif", r.get("aktif") is True and "hata" not in r, str(r))
        t.ok("uygulama kabuğu önbelleğe alındı", r.get("adet", 0) >= 3, str(r.get("adet")))
        t.ok("manifest geçerli (ad, ikon, start_url)", r.get("manifestAd", "").startswith("Çöl Ralli") and r.get("ikon", 0) >= 3 and r.get("start", "").endswith("Ralli.html"), str(r))

        # Sunucuyu kapatıp çevrimdışı açılışı dene (service worker önbelleği)
        srv.shutdown()
        srv.server_close()
        kapali = True
        b.cmd("WebDriver:Navigate", {"url": "about:blank"})
        b.git(url)
        t.ok("sunucu kapalıyken (çevrimdışı) önbellekten açılıyor", b.bekle("window.__CPG__ && window.__CPG__.hazir()", sure=40))
        r = b.js("var d=window.__CPG__ && window.__CPG__.durum(); return d?{dunya:d.dunya, hatalar:d.hatalar}:null")
        t.ok("çevrimdışı açılış hatasız", bool(r) and r["dunya"] == "col" and r["hatalar"] == [], str(r))
    finally:
        if not locals().get("kapali"):
            srv.shutdown()
            srv.server_close()
        b.js("try{localStorage.clear()}catch(e){}; return 1")


def main():
    ap = argparse.ArgumentParser(description="Çöl Ralli duman testleri")
    ap.add_argument("--hizli", action="store_true", help="tek dosya ve PWA bölümlerini atla")
    ap.add_argument("--pwa", action="store_true", help="HTTP/PWA bölümünü de çalıştır")
    ap.add_argument("--gorunur", action="store_true", help="tarayıcıyı görünür aç")
    a = ap.parse_args()

    t = Test("Çöl Ralli duman testleri")
    b = Tarayici(gorunur=a.gorunur)
    try:
        test_oyun(t, b)
        if not a.hizli:
            test_tek_dosya(t, b)
        if a.pwa:
            test_pwa(t, b)
    finally:
        b.kapat()
    sys.exit(0 if t.sonuc() else 1)


if __name__ == "__main__":
    main()
