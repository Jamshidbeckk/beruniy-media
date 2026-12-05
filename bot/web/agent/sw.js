const C='futbol-agenti-v1';
const FILES=['./','./index.html','./game.js','./ui.js','./manifest.webmanifest','./icon-180.png','./icon-192.png','./icon-512.png','/assets/Anton.ttf','/assets/Montserrat.ttf'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
// network first (yangilanishlar tez yetib boradi), internet bo'lmasa — keshdan
self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;
 e.respondWith(fetch(e.request).then(r=>{const cp=r.clone();caches.open(C).then(c=>c.put(e.request,cp));return r}).catch(()=>caches.match(e.request,{ignoreSearch:true})))});
