const CACHE = "ai-news-gemini-20261212-v2";
const SHELL = [
  "./",
  "./article-format.js",
  "./article-quiz.js",
  "./quiz-data.js",
  "./quiz.css",
  "./article-learning.js",
  "./learning-data.js",
  "./learning.css",
  "./feeds/latest.json",
  "./feeds/editorial-openings.json",
  "./manifest.webmanifest",
  "./icons/icon-192.png?v=20261017",
  "./icons/icon-512.png?v=20261017",
  "./icons/apple-touch-icon.png?v=20261017",
  "./editorial/",
  "./editorial/styles.css",
  "./editorial/app.js",
];

self.addEventListener("install", event =>
  event.waitUntil(
    caches.open(CACHE).then(cache => cache.addAll(SHELL)).then(() => self.skipWaiting())
  )
);

self.addEventListener("activate", event =>
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(key => key !== CACHE).map(key => caches.delete(key))))
      .then(() => self.clients.claim())
  )
);

self.addEventListener("fetch", event => {
  if (event.request.method !== "GET") return;
  const reqUrl = new URL(event.request.url);
  if (reqUrl.origin !== self.location.origin) return;

  if (event.request.mode === "navigate") {
    event.respondWith(
      fetch(event.request, { cache: "no-store" })
        .then(response => {
          if (response.ok) caches.open(CACHE).then(cache => cache.put(event.request, response.clone()));
          return response;
        })
        .catch(async () => (await caches.match(event.request)) || caches.match("./"))
    );
    return;
  }

  const networkFirstPaths = [
    "/feeds/latest.json",
    "/feeds/editorial-openings.json",
    "/article-format.js",
    "/article-quiz.js",
    "/quiz-data.js",
    "/quiz.css",
    "/article-learning.js",
    "/learning-data.js",
    "/learning.css",
    "/editorial/",
    "/editorial/index.html",
    "/editorial/app.js",
    "/editorial/styles.css",
  ];
  if (networkFirstPaths.some(p => reqUrl.pathname.endsWith(p)) || reqUrl.pathname.includes("/images/")) {
    event.respondWith(
      fetch(event.request, { cache: "no-store" })
        .then(response => {
          if (!response.ok) return response;
          return caches.open(CACHE).then(cache => cache.put(event.request, response.clone()).then(() => response));
        })
        .catch(() => caches.match(event.request))
    );
    return;
  }

  event.respondWith(
    caches.match(event.request).then(
      cached =>
        cached ||
        fetch(event.request).then(response => {
          const copy = response.clone();
          caches.open(CACHE).then(cache => cache.put(event.request, copy));
          return response;
        })
    )
  );
});

self.addEventListener("push", event => {
  let data = {};
  try {
    data = event.data ? event.data.json() : {};
  } catch {
    data = { body: event.data?.text() || "新しいAIニュースが届きました。" };
  }
  event.waitUntil(
    self.registration.showNotification(data.title || "AIニュースが届きました", {
      body: data.body || "アプリで記事とインフォグラフィックを確認できます。",
      icon: "./icons/icon-192.png?v=20261017",
      badge: "./icons/apple-touch-icon.png?v=20261017",
      tag: data.tag || "ai-news-update",
      data: { url: data.url || "./" },
    })
  );
});

self.addEventListener("notificationclick", event => {
  event.notification.close();
  const target = new URL(event.notification.data?.url || "./", self.location.href).href;
  event.waitUntil(
    clients.matchAll({ type: "window", includeUncontrolled: true }).then(windows => {
      const existing = windows.find(client => new URL(client.url).origin === self.location.origin);
      if (existing) return existing.navigate(target).then(() => existing.focus());
      return clients.openWindow(target);
    })
  );
});
