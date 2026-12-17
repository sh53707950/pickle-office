const CACHE_NAME = 'pickle-office-v1451';

self.addEventListener('install', (event) => {
  /* v1.12: 새 캐시가 준비되면 바로 활성화해, 홈 화면 앱(구 manifest·구 CSS 캐시)이 남지 않게 한다 */
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(self.clients.claim());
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
