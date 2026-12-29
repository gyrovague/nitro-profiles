/* Nitro Profiles service worker.
   Strategy:
     - the app document (index.html / navigations): NETWORK-FIRST, so any
       online load gets the latest deploy; cache is only the offline fallback.
     - static assets (icons, manifest): stale-while-revalidate (instant, self-healing).
   Updates therefore propagate on their own whenever you're online — no
   cache-version bump and no clearing site data needed for content changes.
   CACHE is just the storage bucket (+ a lever to wipe everything if ever needed). */
const CACHE = "nitro-v14";
const ASSETS = [
  "./",
  "./index.html",
  "./manifest.webmanifest",
  "./icon-192.png",
  "./icon-512.png",
  "./apple-touch-icon.png",
  "./favicon-32.png"
];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

async function networkFirst(req) {
  const cache = await caches.open(CACHE);
  try {
    const res = await Promise.race([
      fetch(req, { cache: "no-store" }),          // bypass the browser HTTP cache so updates actually land
      new Promise((_, rej) => setTimeout(() => rej(new Error("timeout")), 3000))
    ]);
    if (res && res.ok) cache.put(req, res.clone());
    return res;
  } catch (err) {
    const hit = (await cache.match(req)) || (await cache.match("./index.html"));
    if (hit) return hit;
    throw err;
  }
}

async function staleWhileRevalidate(req) {
  const cache = await caches.open(CACHE);
  const hit = await cache.match(req);
  const net = fetch(req)
    .then((res) => { if (res && res.ok) cache.put(req, res.clone()); return res; })
    .catch(() => hit);
  return hit || net;
}

self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET") return;
  const url = new URL(e.request.url);
  if (url.origin !== self.location.origin) return;
  const isDoc = e.request.mode === "navigate" ||
                url.pathname.endsWith("/") ||
                url.pathname.endsWith("index.html");
  e.respondWith(isDoc ? networkFirst(e.request) : staleWhileRevalidate(e.request));
});
