/* Çöl Ralli — çevrimdışı önbellek (service worker)
   Sadece http(s) üzerinden sunulduğunda kayıt olur; file:// ile açılışta gerekmez. */
const SURUM = 'col-ralli-v2';
const KABUK = [
  './',
  './index.html',
  './Çöl Ralli.html',
  './Çöl Ralli (tek dosya).html',
  './three.min.js',
  './manifest.webmanifest',
  './icon-192.png',
  './icon-512.png'
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(SURUM).then((c) =>
      Promise.all(
        KABUK.map((u) => {
          const url = new URL(u, self.location.href).href;
          return c.add(new Request(url, { cache: 'reload' })).catch(() => {});
        })
      )
    ).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((ks) => Promise.all(ks.filter((k) => k !== SURUM).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Önce önbellek; yoksa ağdan al ve önbelleğe koy. Ağ da yoksa kabuk sayfasına düş.
  e.respondWith(
    caches.match(req, { ignoreSearch: true }).then((hit) => {
      if (hit) {
        // Arka planda tazele (takılı kalmasın)
        fetch(req).then((res) => {
          if (res && res.ok) caches.open(SURUM).then((c) => c.put(req, res.clone()));
        }).catch(() => {});
        return hit;
      }
      return fetch(req).then((res) => {
        if (res && res.ok) {
          const kopya = res.clone();
          caches.open(SURUM).then((c) => c.put(req, kopya));
        }
        return res;
      }).catch(() =>
        caches.match(new URL('./Çöl Ralli.html', self.location.href).href).then((r) => r || Response.error())
      );
    })
  );
});
