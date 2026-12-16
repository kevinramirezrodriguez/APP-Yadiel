/* Service worker: la app funciona sin internet una vez instalada.
   Cuando cambies archivos, sube el número de VERSION para que los celulares se actualicen. */
const VERSION = 'v4';
const CACHE = 'yadiel-' + VERSION;
const SHELL = ['./', 'index.html', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png',
               'icons/maskable-512.png', 'icons/apple-touch-icon.png', 'audio/manifest.json',
  'audio/buho.mp3', 'audio/burro.mp3', 'audio/caballo.mp3', 'audio/cerdo.mp3', 'audio/dinosaurio.mp3', 'audio/elefante.mp3', 'audio/gallo.mp3', 'audio/gato.mp3', 'audio/haland.mp3', 'audio/leon.mp3', 'audio/lobo.mp3', 'audio/mono.mp3', 'audio/oso.mp3', 'audio/oveja.mp3', 'audio/pajaro.mp3', 'audio/pato.mp3', 'audio/perro.mp3', 'audio/pollo.mp3', 'audio/rana.mp3', 'audio/serpiente.mp3', 'audio/vaca.mp3'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE)
    .then(c => c.addAll(SHELL.map(u => new Request(u, { cache: 'reload' }))))
    .then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    const ks = await caches.keys();
    await Promise.all(ks.filter(k => k.startsWith('yadiel-') && k !== CACHE).map(k => caches.delete(k)));
    await self.clients.claim();
  })());
});

/* descarga todas las voces/sonidos para usarlos sin internet */
async function precacheAudio() {
  try {
    const r = await fetch('audio/manifest.json', { cache: 'no-cache' });
    const m = await r.json();
    const urls = [...new Set(Object.values(m))];
    const c = await caches.open(CACHE);
    let i = 0;
    const work = async () => {
      while (i < urls.length) {
        const u = urls[i++];
        try { if (!(await c.match(u))) await c.add(u); } catch (err) {}
      }
    };
    await Promise.all([work(), work(), work(), work()]);
  } catch (err) {}
}
self.addEventListener('message', e => {
  if (e.data && e.data.type === 'precache') e.waitUntil(precacheAudio());
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  // páginas y lista de audios: primero red (para recibir actualizaciones), si no hay internet, caché
  if (req.mode === 'navigate' || url.pathname.endsWith('/audio/manifest.json')) {
    e.respondWith(fetch(req).then(r => {
      const cp = r.clone(); caches.open(CACHE).then(c => c.put(req, cp)); return r;
    }).catch(() => caches.match(req).then(r => r || caches.match('index.html'))));
    return;
  }
  // audios mp3: primero red (así se ven los archivos que reemplaces en GitHub); sin internet, caché
  if (url.pathname.endsWith('.mp3')) {
    e.respondWith(fetch(req, { cache: 'no-cache' }).then(r => {
      if (r.ok) { const cp = r.clone(); caches.open(CACHE).then(c => c.put(req, cp)); }
      return r;
    }).catch(() => caches.match(req)));
    return;
  }
  // resto: primero caché
  e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(r => {
    if (r.ok) { const cp = r.clone(); caches.open(CACHE).then(c => c.put(req, cp)); }
    return r;
  })));
});
