const cacheName='gc-52d59bfeebc55b',files=["./","index.html","style.css","portal.css","portal.js","manifest.webmanifest","icon.svg","cartao.svg","oracao.webp","192.png","512.png","app.js"];
self.oninstall = (e) =>
  e.waitUntil(caches.open(cacheName).then((c) => c.addAll(files)));
self.onactivate = (e) =>
  e.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((k) => k.startsWith("gc-") && k !== cacheName)
            .map((k) => caches.delete(k)),
        ),
      )
      .then(() => clients.claim()),
  );
self.onfetch = (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;
  url.hash = "";
  if (e.request.mode === "navigate") {
    e.respondWith(
      caches
        .open(cacheName)
        .then((c) =>
          c.match(new URL("index.html", self.registration.scope).href),
        )
        .then((hit) => hit || fetch(e.request)),
    );
  } else if (
    files.some((f) => new URL(f, self.registration.scope).href === url.href)
  ) {
    e.respondWith(
      caches
        .open(cacheName)
        .then((c) => c.match(url.href))
        .then((hit) => hit || fetch(e.request)),
    );
  }
};
