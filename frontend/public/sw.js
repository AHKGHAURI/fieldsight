// Service worker: only used to show the daily reminder and open "My fields" when it is tapped.
// It does not cache anything (so it can never serve an old version of the app).

self.addEventListener('install', () => self.skipWaiting())
self.addEventListener('activate', (event) => event.waitUntil(self.clients.claim()))

self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  const url = event.notification.data?.url || '/'
  event.waitUntil((async () => {
    const tabs = await self.clients.matchAll({ type: 'window', includeUncontrolled: true })
    const tab = tabs.find((c) => new URL(c.url).origin === self.location.origin)
    if (tab) {
      tab.postMessage({ type: 'open-fields' })
      return tab.focus()
    }
    return self.clients.openWindow(url)
  })())
})
