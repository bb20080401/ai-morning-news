const CACHE = "ai-news-gemini-20261207";
const SHELL = ["./", "./article-format.js", "./article-quiz.js", "./quiz-data.js", "./quiz.css", "./article-learning.js", "./learning-data.js", "./feeds/latest.json", "./manifest.webmanifest", "./icons/icon-192.png?v=20261017", "./icons/icon-512.png?v=20261017", "./icons/apple-touch-icon.png?v=20261017", "./learning.css"];
self.addEventListener("install", event => event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL)).then(() => self.skipWaiting())));
self.addEventListener("activate", event => event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key !== CACHE).map(key => caches.delete(key)))).then(() => self.clients.claim())));
self.addEventListener("fetch", event => {
  if (event.request.method !== "GET") return;
  if (new URL(event.request.url).origin !== self.location.origin) return;
  if (event.request.mode === "navigate") {
    event.respondWith(fetch(event.request, {cache:"no-store"}).then(response => {
      if (response.ok) caches.open(CACHE).then(cache => cache.put(event.request, response.clone()));
      return response;
    }).catch(async () => (await caches.match(event.request)) || caches.match("./")));
    return;
  }
  if (["/feeds/latest.json", "/article-format.js", "/article-quiz.js", "/quiz-data.js", "/quiz.css", "/article-learning.js", "/learning-data.js", "/learning.css"].some(path => new URL(event.request.url).pathname.endsWith(path)) || new URL(event.request.url).pathname.includes("/images/")) {
    event.respondWith(fetch(event.request, {cache:"no-store"}).then(response => { if (!response.ok) return response; return caches.open(CACHE).then(cache => cache.put(event.request, response.clone()).then(() => response)); }).catch(() => caches.match(event.request)));
    return;
  }
  event.respondWith(caches.match(event.request).then(cached => cached || fetch(event.request).then(response => {
    const copy = response.clone();
    caches.open(CACHE).then(cache => cache.put(event.request, copy));
    return response;
  })));
});
self.addEventListener("push", event => {
  let data = {};
  try { data = event.data ? event.data.json() : {}; } catch { data = {body:event.data?.text() || "新しいAIニュースが届きました。"}; }
  event.waitUntil(self.registration.showNotification(data.title || "AIニュースが届きました", {
    body: data.body || "アプリで記事とインフォグラフィックを確認できます。",
    icon: "./icons/icon-192.png?v=20261017",
    badge: "./icons/apple-touch-icon.png?v=20261017",
    tag: data.tag || "ai-news-update",
    data: {url: data.url || "./"}
  }));
});
self.addEventListener("notificationclick", event => {
  event.notification.close();
  const target = new URL(event.notification.data?.url || "./", self.location.href).href;
  event.waitUntil(clients.matchAll({type:"window", includeUncontrolled:true}).then(windows => {
    const existing = windows.find(client => new URL(client.url).origin === self.location.origin);
    if (existing) return existing.navigate(target).then(() => existing.focus());
    return clients.openWindow(target);
  }));
});
