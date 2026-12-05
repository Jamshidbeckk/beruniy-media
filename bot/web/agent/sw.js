const C='futbol-agenti-v4';
const FILES=['./','./index.html','./game.js','./ui.js','./manifest.webmanifest','./icon-180.png','./icon-192.png','./icon-512.png','/assets/Anton.ttf','/assets/Montserrat.ttf'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
// network first (yangilanishlar tez yetib boradi), internet bo'lmasa — keshdan
self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;
 e.respondWith(fetch(e.request).then(r=>{const cp=r.clone();caches.open(C).then(c=>c.put(e.request,cp));return r}).catch(()=>caches.match(e.request,{ignoreSearch:true})))});
self.addEventListener('push',e=>{let d={};try{d=e.data.json()}catch(x){d={title:'Futbol Agenti',body:e.data?e.data.text():''}}
 e.waitUntil(self.registration.showNotification(d.title||'Futbol Agenti',{body:d.body||'',icon:'icon-192.png',badge:'icon-192.png',data:{url:d.url||'/agent/'}}))});
self.addEventListener('notificationclick',e=>{e.notification.close();const u=(e.notification.data&&e.notification.data.url)||'/agent/';
 e.waitUntil(clients.matchAll({type:'window',includeUncontrolled:true}).then(ws=>{for(const w of ws){if(w.url.includes('/agent')&&'focus' in w)return w.focus()}return clients.openWindow(u)}))});
