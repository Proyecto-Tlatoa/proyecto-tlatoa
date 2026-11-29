/**
 * Service Worker — Proyecto Tlatoa (Modo PWA Offline)
 * Versionado automáticamente en cada compilación por tools/build_pages_site.py.
 */

const CACHE_NAME = 'tlatoa-pages-9721e789fd';
const ASSETS_TO_CACHE = [
    './',
    './index.html',
    './404.html',
    './site.webmanifest',
    './assets/css/tlatoa.css',
    './assets/css/app.css',
    './assets/js/photos.js',
    './assets/js/export.js',
    './assets/js/map.js',
    './assets/js/app.js',
    './assets/js/redirect404.js',
    './assets/banner.png',
    './assets/favicon.svg',
    './assets/favicon.ico',
    './assets/icons/icon-192.png',
    './assets/icons/icon-512.png',
    './assets/icons/apple-touch-icon-180.png',
    './assets/img/tecolote.svg',
    './assets/vendor/bootstrap/css/bootstrap.min.css',
    './assets/vendor/bootstrap/js/bootstrap.bundle.min.js',
    './assets/vendor/bootstrap-icons/bootstrap-icons.min.css',
    './assets/vendor/bootstrap-icons/fonts/bootstrap-icons.woff2',
    './data/search_index.json',
    './data/mexico_paths.json'
];

self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) => {
            return Promise.allSettled(
                ASSETS_TO_CACHE.map((asset) => cache.add(asset))
            );
        })
    );
    self.skipWaiting();
});

self.addEventListener('activate', (event) => {
    event.waitUntil(
        caches.keys().then((keys) => {
            return Promise.all(
                keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))
            );
        })
    );
    self.clients.claim();
});

self.addEventListener('fetch', (event) => {
    if (event.request.method !== 'GET') return;

    const reqUrl = new URL(event.request.url);
    if (reqUrl.origin !== self.location.origin) {
        return;
    }

    // Network-First para documentos HTML y el índice JSON principal
    const isDataOrNav =
        event.request.mode === 'navigate' ||
        reqUrl.pathname.endsWith('/index.html') ||
        reqUrl.pathname.endsWith('search_index.json');

    if (isDataOrNav) {
        event.respondWith(
            fetch(event.request)
                .then((response) => {
                    if (response && response.ok) {
                        const copy = response.clone();
                        caches.open(CACHE_NAME).then((c) => c.put(event.request, copy));
                    }
                    return response;
                })
                .catch(async () => {
                    const cached = await caches.match(event.request);
                    if (cached) return cached;
                    if (event.request.mode === 'navigate') {
                        return caches.match('./index.html');
                    }
                    return Response.error();
                })
        );
        return;
    }

    // Cache-First para assets locales y fotografías cacheadas
    event.respondWith(
        caches.match(event.request).then((cached) => {
            if (cached) return cached;
            return fetch(event.request).then((response) => {
                if (response && response.ok && reqUrl.pathname.includes('/assets/')) {
                    const copy = response.clone();
                    caches.open(CACHE_NAME).then((c) => c.put(event.request, copy));
                }
                return response;
            });
        })
    );
});
