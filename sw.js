const CACHE_NAME = 'pickle-office-v153';

self.addEventListener('install', (event) => {
  /* v1.12: 새 캐시가 준비되면 바로 활성화해, 홈 화면 앱(구 manifest·구 CSS 캐시)이 남지 않게 한다 */
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
    /* v1.51: 새 버전 활성화를 페이지에 알린다 — 이미 제어 중이던 페이지는 한 번만 자동 새로고침 */
    .then(() => self.clients.matchAll({ type: 'window', includeUncontrolled: true }))
    .then((list) => {
      list.forEach((c) => { try { c.postMessage({ type: 'po-sw-activated', cache: CACHE_NAME }); } catch (e) {} });
    })
  );
});

self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin) return;
  /* v1.10: 앱 파일(.apk)·app/ 경로는 캐시를 거치지 않고 항상 서버의 최신 파일을 받는다
     (공지사항의 "안드로이드 앱 내려받기"가 구버전 파일을 주지 않도록) */
  if (/\.apk$/i.test(url.pathname) || url.pathname.indexOf('/app/') !== -1) {
    event.respondWith(fetch(event.request, { cache: 'no-store' }));
    return;
  }
  /* v1.41: 새 파일을 먼저 받고, 실패하면 캐시(오프라인)로 돌아간다 */
  event.respondWith(fetch(event.request, { cache: 'no-cache' }).catch(() => caches.match(event.request)));
});

/* v1.49: 백그라운드 웹 푸시 수신 및 알림 클릭 시 해당 방·메시지로 이동 */
self.addEventListener('push', (event) => {
  let payload = {};
  try {
    payload = event.data ? event.data.json() : {};
  } catch (e) {
    payload = { body: event.data ? String(event.data.text()) : '' };
  }
  const title = payload.title || 'HO그룹 총괄비서실';
  const options = {
    body: payload.body || '새 메시지가 도착했어요.',
    icon: './icon-192.png',
    badge: './icon-192.png',
    tag: payload.tag || ('po-' + (payload.room || 'hall')),
    renotify: true,
    silent: !!payload.silent,
    data: {
      url: payload.url || './',
      room: payload.room || 'hall',
      key: payload.key || ''
    }
  };
  event.waitUntil(self.registration.showNotification(title, options));
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const data = (event.notification && event.notification.data) || {};
  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((clients) => {
      for (let i = 0; i < clients.length; i++) {
        const c = clients[i];
        if ('focus' in c) {
          c.focus();
          try { c.postMessage({ type: 'po-notif-click', room: data.room || '', key: data.key || '' }); } catch (e) {}
          return;
        }
      }
      if (self.clients.openWindow) return self.clients.openWindow(data.url || './');
    })
  );
});
