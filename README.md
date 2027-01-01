# Çöl Ralli — Açık Dünya Sürüş

Tarayıcıda çalışan 3 boyutlu açık dünya sürüş oyunu. Çöl, kar ve yeşil olmak üzere üç
dünyada; serbest sürüş ya da zaman denemesi modunda oynanır. Kurulum, sunucu veya internet
gerektirmez: `Çöl Ralli.html` dosyasına çift tıklamak yeterlidir (`file://` üzerinden çalışır).

## Dosyalar

| Dosya | Açıklama |
| --- | --- |
| `Çöl Ralli.html` | **Ana kaynak.** Oyun kodu (HTML + CSS + JS) burada; `three.min.js` ayrı yüklenir. |
| `three.min.js` | three.js r128 (MIT). |
| `Çöl Ralli (tek dosya).html` | `build.py` ile üretilen tek dosyalık sürüm (three.js gömülü). Elle düzenlemeyin. |
| `index.html` | Kök adrese girildiğinde oyunu açan yönlendirme sayfası (GitHub Pages / statik sunucu). |
| `build.py` | Tek dosyalık sürümü derler (`python3 build.py`). |
| `yayinla.py` | Tek komutla GitHub'a yayınlar: depo oluşturur, Pages'i açar, `main`'i push eder. |
| `manifest.webmanifest`, `sw.js`, `icon-192.png`, `icon-512.png` | PWA dosyaları (ana sayfa + çevrimdışı önbellek). Yalnızca http(s) üzerinden sunulduğunda devreye girer. |
| `tests/marionette.py` | Headless Firefox + Marionette ile uçtan uca duman testleri. |
| `tests/README.md` | Testlerin nasıl çalıştırılacağı. |
| `.github/workflows/` | GitHub Actions: Pages'e yayınlama (`pages.yml`) ve duman testleri (`tests.yml`). |

## Nasıl oynanır?

- **Doğrudan:** `Çöl Ralli.html` dosyasını tarayıcıda açın (çevrimdışı çalışır).
- **Tek dosya:** `Çöl Ralli (tek dosya).html` dosyasını herhangi bir yere kopyalayıp açın.
- **PWA / telefondan:** klasörü herhangi bir statik sunucuyla yayınlayın; örn.
  `python3 -m http.server 8000` → `http://localhost:8000/Çöl%20Ralli.html`.
  Tarayıcı "Uygulamayı yükle" seçeneği sunar, service worker sayesinde internet olmadan da açılır.

### Kontroller

| Eylem | Klavye | Gamepad | Dokunmatik |
| --- | --- | --- | --- |
| Gaz / fren | `W` / `S` veya `↑` / `↓` | RT / LT (veya A / D-pad aşağı) | ekran butonları |
| Direksiyon | `A` `D` veya `←` `→` | Sol çubuk (analog) | ekran butonları |
| Nitro | `Space` | B / RB | buton |
| El freni (drift) | `Shift` | X | buton |
| Kamera | `C` | Y | — |
| Yola dön | `R` | LB | — |
| Duraklat | `P` / `Esc` | Start | buton |
| Harita + işaret + hızlı seyahat | `Tab` | Back | buton |
| Fotoğraf modu | `V` | — | buton |
| Korna | `H` | — | — |
| Ses aç/kapat | `M` | — | — |
| Tam ekran | `F` | — | — |

## Özellikler

**Sürüş ve fizik**
- Araç başına farklı hız, ivme, tutuş ve arazi kabiliyeti; analog direksiyon girişi.
- Yüzey fiziği: asfalt, kum/toprak, su (yüzme), kar dünyasında buz (kaygan göl), eğim etkisi.
- Dikey fizik: tepelerden zıplama, havada kalma, iniş bonusu; su sıçraması, toz, lastik izleri.
- Nitro (dolu/boşalma + bekleme süresi), hız pedleri, nitro fıçıları; drift ölçümü ve puan.
- Engel çarpışmaları: kaya, ağaç, kaktüs, palmiye, çadır, tabela, park hâlindeki araçlar (uzamsal ızgara ile hızlı sorgu).
- Görsel harita sınırı (kaya duvarı) ve sınıra yaklaşınca uyarı.

**Dünyalar (3)**
- Çöl, Kar, Yeşil: her birinin kendi renk paleti, yolları, hava durumu, bitki örtüsü ve gölü.
- Asenkron yükleme (ilerleme çubuğu), eski dünyayı bellekten atma ve önbelleğe alma.
- Canlı dünya: yol trafiği (3 araç), kuş sürüleri, yuvarlanan diken topları, sürüklenen bulutlar, ışıldayan su.

**Modlar ve ilerleme**
- **Serbest sürüş:** açık dünyada yıldız topla, kredi/XP kazan, keşfet.
- **Zaman denemesi:** her dünyada 4 etap (1 döngü + 3 rota). Kontrol noktaları, canlı yön oku,
  altın/gümüş/bronz hedefleri, madalya ödülleri (₡ + XP), **en iyi tura ait hayalet** kaydı ve izleme.
- **Profil:** kalıcı kredi, XP, seviye, 11 başarım, istatistikler.
- **Garaj:** motor (hız/ivme), lastik (tutuş/arazi), nitro (süre/bekleme) olmak üzere 3 seviyeli 3 yükseltme; 10 renkli boya.
- 5 araç: Kırmızı Şimşek, Mavi Fırtına, Sarı Çakal, Yeşil Vadi, Beyaz Serap.

**Sunum**
- Bloom (parlaklık) son işleme efekti; "Yüksek / Orta / Düşük" grafik kalitesi.
- Işık kipleri: **Varsayılan** (dünyanın kendi atmosferi), **Gece** (farlar açılır), **Dinamik** (gündüz-gece döngüsü).
- Russo One yazı tipi gömülü (çevrimdışı), HUD: hız, nitro, süre/puan, yıldız sayacı, işaret mesafesi, yüzey, mini harita.
- Tam ekran harita: yollar, yıldızlar, kontrol noktaları, işaretleme (tıkla koy / tıkla kaldır), yakınlaştırma, hızlı seyahat (serbest sürüşte).
- Fotoğraf modu: serbest kamera (sürükle / tekerlek), 5 filtre, JPEG indirme.
- Ses: WebAudio ile sentezlenen motor, rüzgâr, ortam, çarpma, nitro, kontrol noktası sesleri ve prosedürel müzik; ayrı efekt/müzik ses düzeyi.
- Türkçe / İngilizce arayüz, duraklatma, sonuç ekranı, bildirimler, başarım bildirimleri, yükleme ekranı ve hata katmanı.
- Gamepad (analog direksiyon, tetikler, menü kısayolları), dokunmatik butonlar, klavye.

## Kayıt anahtarları (localStorage)

| Anahtar | İçerik |
| --- | --- |
| `cr_ayar_v2` | Ayarlar (dünya, araç, kamera, grafik, ışık, dil, mod, etap, ses düzeyleri). Eski sürümdeki `ses`/`muzik` alanları `sesVol`/`muzikVol`'a taşınır. |
| `cr_profil_v1` | Kredi, XP, yükseltmeler, boyalar, başarımlar, istatistikler. |
| `cr_zaman_v1` | `{dünya: {etap: {sure, madalya, hayalet}}}` rekorları. |
| `cr_hayalet_<dünya>_<etap>` | Hayalet örnekleri: `[t*10, x, y*10, z, h*100]`, 10 Hz. |
| `cr_acik_v2` | Serbest sürüş rekorları (puan, yıldız). |
| `cr_isaret_v1` | Dünya başına harita işareti. |

Menüdeki "Rekorları Sil" tüm bu anahtarları temizler.

## Mimari (Çöl Ralli.html)

Tek bir `<script>` bloğu bölümlere ayrılmıştır:

1. **Bölüm 1 — Ayarlar ve profil:** `AYAR_VARSAYILAN`, `ayar`, `depo`, `PROFIL`, `BOYALAR`, `YUKSELTME`, `ARABA_SPEC`, `yukseltiAl`, `aracSpec`, `nitroSure/nitroBekle`, i18n (`C`, `dilUygula`).
2. **Bölüm 2 — Render ve dünyalar:** hata yakalama, WebGL kurulumu, bloom hattı (`rtYap`, `postCiz`), gökyüzü/HDRI, malzeme yardımcıları, dünya tanımları (`DUNYA_TANIM`), prosedürel dünya üretimi (`dunyaOlusturAsync`), engel sistemi (`engelEkle`, `engelYakin`), `araba()`, `dunyaYukle`, `dunyaAktiflestir`, `dunyaYokEt`, ses motoru.
3. **Bölüm 3 — Durum, arayüz, giriş:** oyun durumu, kayıt/ödül/başarım mantığı, HUD, menü/garaj, etaplar ve hayalet, yükleme/duraklatma, dünya seçimi, tam harita, fotoğraf modu, klavye/dokunmatik/gamepad, mini harita, `etapBitir`.
4. **Bölüm 4 — Oyun döngüsü:** ışık kipleri (`isikKipUygula`), canlı dünya güncellemeleri, oyuncu fiziği (`oyuncuFizik`), toplanabilirler, `guncelle`, kamera, `gorselGuncelle`, `renderYap`, `baslatOyun`, test API'si (`window.__CPG__`).

Yeni dünya eklemek için `DUNYA_TANIM`'a tanım, `dunyaOlusturAsync` içine üretici ekleyin; yeni araç için `ARABA_SPEC`'e bir kayıt yeterlidir.

### Test API'si

Konsolda `__CPG__` nesnesi hata ayıklama için hazırdır: `__CPG__.durum()`, `__CPG__.baslat()`,
`__CPG__.sec('dunya','kar')`, `__CPG__.etapBitir()`, `__CPG__.hayaletIzle()`, `__CPG__.fotoVeri()`,
`__CPG__.cp()`, `__CPG__.hata()` gibi.

## GitHub'a yayınlama

Klasör zaten bir git deposudur (`main` dalı). GitHub'da boş bir depo açıp elle push edebilirsin:

```bash
git remote add origin https://github.com/KULLANICI/col-ralli.git
git push -u origin main
```

Ya da `yayinla.py` her şeyi kendisi yapar (depo oluşturma, Pages'i açma, push):

```bash
python3 yayinla.py                # kullanıcı adı ve token gizli sorulur
```

Token: GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic);
**`repo`** ve **`workflow`** izinleri yeterlidir (kısa süreli oluşturup sonra iptal edebilirsin).
Push sonrası `.github/workflows/pages.yml` siteyi `https://KULLANICI.github.io/col-ralli/`
adresine yayınlar; `tests.yml` her push'ta duman testlerini çalıştırır.

## Geliştirme

```bash
python3 build.py            # tek dosya sürümünü üret
python3 build.py --kontrol  # tek dosya güncel mi?
python3 tests/marionette.py # duman testleri (--hizli, --pwa, --gorunur)
```

Yardımcı betikler yalnızca Python 3 standart kütüphanesi ve `firefox` kullanır; Node/npm
gerekmez. `three.min.js` sürümü r128'dir; yükseltirken `THREE` global API'sine (geometri,
`InstancedMesh`, `ShaderMaterial`, render hedefleri) uyumluluğu kontrol edin.

### Bilinen sınırlar

- Bloom, WebGL2 + float/yarı-float render hedefleri ister; desteklenmeyen tarayıcılarda oyun doğrudan render'a düşer (`POST_ACIK`).
- Hayalet kaydı 10 Hz'dir ve en fazla 9000 örnek (~15 dk) tutulur.
- Otomatik testler headless Firefox'un yazılımsal WebGL'i ile çalışır; ses duyulamaz, yalnızca durum doğrulanır.
- PWA (service worker) yalnızca `http(s)` altında çalışır; `file://` açılışında devre dışıdır.

## Lisans / Kaynaklar

- three.js r128 — MIT.
- Russo One yazı tipi — SIL Open Font License 1.1 (dosyaya gömülü).
- Oyun kodu, modeller, dokular ve sesler prosedürel olarak bu proje içinde üretilmiştir.
