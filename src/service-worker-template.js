/* Generated precache includes only versioned public application files. No API,
   auth responses, user content, remote requests or film bytes are cached. */
const CACHE_NAME = "__SACREDMILES_VERSION__";
const PUBLIC_FILES = __SACREDMILES_PRECACHE__;
const FILES = new Set(PUBLIC_FILES);
const isPublicNavigation = path => path === "/" || path === "/tours" || /^\/destinations\/[a-z0-9-]+\/?$/.test(path);

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE_NAME).then(cache =>
    cache.addAll(PUBLIC_FILES.map(path => new Request(path, {cache:"reload"})))
  ));
});
self.addEventListener("activate", event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys
    .filter(name => name.startsWith("sacredmiles-public-") && name !== CACHE_NAME)
    .map(name => caches.delete(name)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);
  // Authorization/session/account info, APIs, external links/maps, POSTs and video stay network-only.
  if (request.method !== "GET" || url.origin !== self.location.origin ||
      url.pathname.startsWith("/api/") || url.pathname === "/api" ||
      url.pathname.startsWith("/stories/") || request.headers.has("range")) return;
  if (request.mode === "navigate") {
    event.respondWith(fetch(request).catch(async () => {
      const cache = await caches.open(CACHE_NAME);
      return cache.match(isPublicNavigation(url.pathname) ? "/index.html" : "/offline.html");
    }));
    return;
  }
  if (!FILES.has(url.pathname) || url.search) return;
  event.respondWith(caches.open(CACHE_NAME).then(async cache => (await cache.match(url.pathname)) || fetch(request)));
});
