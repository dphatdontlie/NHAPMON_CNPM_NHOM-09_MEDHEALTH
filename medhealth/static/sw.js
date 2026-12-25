const appPaths = new Set(['/', '/mobile', '/desktop']);

self.addEventListener('activate', (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);
  if (event.request.mode !== 'navigate' || url.origin !== self.location.origin || !appPaths.has(url.pathname)) return;
  event.respondWith(fetch(event.request).catch(() => new Response(
    '<!doctype html><html lang="vi"><meta charset="utf-8"><title>MedHealth ngoại tuyến</title><h1>MedHealth</h1><p>Cần kết nối với máy chủ để mở ứng dụng. Kết nối lại rồi tải lại trang.</p></html>',
    { status: 503, headers: { 'Content-Type': 'text/html; charset=UTF-8', 'Cache-Control': 'no-store' } },
  )));
});
