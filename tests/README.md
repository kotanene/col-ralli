# Testler

`tests/marionette.py` oyunu **headless Firefox** içinde açar ve Marionette protokolüyle
uçtan uca dener. Node/npm veya ek Python paketi gerekmez.

## Gereksinimler

- `firefox` (PATH'te; farklı bir yol için `FIREFOX=/yol/firefox`)
- `python3` (3.8+)

## Çalıştırma

```bash
python3 tests/marionette.py            # oyun + tek dosya derlemesi
python3 tests/marionette.py --hizli    # yalnızca ana oyun (daha kısa)
python3 tests/marionette.py --pwa      # + HTTP/PWA/service worker/çevrimdışı testi
python3 tests/marionette.py --gorunur  # tarayıcı penceresini göster
```

Başsız (ekransız) sunucularda WebGL açılamadığı için sanal ekranla çalıştırın:

```bash
xvfb-run -a -s "-screen 0 1440x900x24" python3 tests/marionette.py --pwa --gorunur
```

GitHub Actions (`tests.yml`) da böyle yapar. Çıkış kodu 0 ise tüm kontroller geçmiştir.

Çok yavaş ortamlarda (ör. yazılımsal WebGL ile ~1 kare/sn) test, kare hızını ölçüp
oyun döngüsündeki sürekli çizimi `__CPG__.renderAtla(true)` ile kapatır; fizik, arayüz,
fotoğraf yakalama ve diğer mantıklar tam hızda test edilmeye devam eder. Normal donanımda
çizim açık kalır. Testler kendi geçici Firefox profilini ve boş
bir Marionette portunu kullanır; çalışan başka bir tarayıcıyı etkilemez. Test sonunda
`localStorage` temizlenir.

## Kapsam

| Bölüm | Doğrulananlar |
| --- | --- |
| Açılış / menü | hazır durumu, ilk dünya, üretilen engeller/toplanabilirler, canlı dünya, bloom |
| Serbest sürüş | geri sayım, hızlanma, NaN kontrolü, yıldız toplama (puan/kredi/XP), zıplama + iniş, su, engel çarpışması, sınır uyarısı, duraklat/devam |
| Harita | tam harita, işaret koyma, hızlı seyahat |
| Fotoğraf | mod, filtre, JPEG yakalama, filtre temizliği |
| Kamera / ışık | 4 kamera modu, gece, dinamik döngü, varsayılan, gece farları |
| Klavye | C, M, Tab/Esc, V, P, W |
| Zaman denemesi | 12 kontrol noktası, bitiş, altın madalya, ödül, kalıcı rekor, hayalet kaydı ve izleme |
| Garaj | yükseltme satın alma + performans etkisi, boya, başarımlar |
| Dünyalar | kar (buz fiziği), yeşil, önbellek temizliği, çöl |
| Dil | TR/EN |
| Gamepad | Start ile başlatma, analog direksiyon + gaz + nitro, bağlantı kopması |
| Kalıcılık | sayfa yenilendikten sonra profil/rekor |
| Tek dosya | `build.py` çıktısı dış istek olmadan açılıyor ve sürüş çalışıyor |
| PWA (--pwa) | service worker kaydı, kabuk önbelleği, manifest, sunucu kapalıyken açılış |
