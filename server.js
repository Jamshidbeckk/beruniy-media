'use strict';
/* Beruniy ko‘chalari: onlayn shahar serveri. Qo‘shimcha kutubxonasiz WebSocket. */
const http=require('http'),crypto=require('crypto');
const PORT=process.env.PORT||10000,OK=(process.env.ORIGINS||'https://beruniy-kochalari.onrender.com').split(','),MAXC=160,MAXR=20,MAXB=1500;
const rooms=new Map(),ips=new Map();let all=0,nid=1;const top=new Map();
const num=(v,a,b,d=2)=>typeof v==='number'&&isFinite(v)?+Math.min(b,Math.max(a,v)).toFixed(d):0;
const nom=v=>typeof v==='string'?v.replace(/[^\p{L}\p{N} _.‘’'-]/gu,'').trim().slice(0,16):'';
const kod=v=>typeof v==='string'&&/^[a-z0-9]{3,12}$/.test(v)?v:null;
const toza=q=>{const o={x:num(q.x,-9000,9000),z:num(q.z,-9000,9000),h:num(q.h,-999,999,3),v:num(q.v,-70,70,1),c:num(q.c,0,30,0),k:num(q.k,0,20,0),n:nom(q.n)};
 if(typeof q.r==='string'&&/^[0-9A-Z]{8}$/.test(q.r))o.r=q.r;
 if(Array.isArray(q.s))o.s=[num(q.s[0],0,20,0),num(q.s[1],0,1e6,0)];
 if(q.u&&typeof q.u==='object')o.u={id:num(q.u.id,1,1e9,0),t:q.u.t==='q'?'q':'p',i:num(q.u.i,0,20,0),q:num(q.u.q,-999,60,1)};
 if(q.g)o.g=num(q.g,1,1e9,0);if(q.d)o.d=num(q.d,0,1e6,0);if(q.f)o.f=num(q.f,0,9999,2);if(q.e)o.e=1;if(q.y)o.y=1;o.j=num(q.j,0,1e12,0);if(q.i)o.i=num(q.i,1e7,99999999,0);if(q.l)o.l=num(q.l,1,999,0);
 if(Array.isArray(q.w))o.w=q.w.slice(0,3).map(v=>num(v,0,9,0));return o};
const kadr=s=>{const b=Buffer.from(s),l=b.length;let h;if(l<126)h=Buffer.from([129,l]);else if(l<65536){h=Buffer.alloc(4);h[0]=129;h[1]=126;h.writeUInt16BE(l,2)}else{h=Buffer.alloc(10);h[0]=129;h[1]=127;h.writeBigUInt64BE(BigInt(l),2)}return Buffer.concat([h,b])};
/* ---------- o‘yinchi ID raqami va saqlangan o‘yin ----------
   DATABASE_URL berilsa Postgres’da, bo‘lmasa server xotirasida (server uxlasa o‘chadi). */
const XO=new Map();let baza=false,PGx=null;const shifr=(p,t)=>crypto.scryptSync(p,t,24).toString('hex');
async function bazaOch(){const u=process.env.DATABASE_URL;if(!u)return;try{let pg;try{pg=require('pg')}catch{await new Promise((ok,no)=>require('child_process').execFile('npm',['install','pg@8','--no-save','--no-audit','--no-fund'],{cwd:__dirname,timeout:120000},e=>e?no(e):ok()));pg=require('pg')}
 const ich=/^[^.]+$/.test(new URL(u).hostname);PGx=new pg.Pool({connectionString:u,max:4,ssl:ich?false:{rejectUnauthorized:true}});PGx.on('error',e=>console.error('baza: '+e.message));await PGx.query('create table if not exists oyinchi(id bigint primary key, tuz text not null, kod text not null, vaqt bigint not null, malumot text not null)');baza=true;for(const[id,o]of XO)await PGx.query('insert into oyinchi values($1,$2,$3,$4,$5) on conflict(id) do nothing',[id,o.tuz,o.kod,o.vaqt,o.malumot]);console.log('Baza ulandi')}catch(e){PGx=null;baza=false;console.error('Baza ulanmadi: '+e.message);setTimeout(bazaOch,60000).unref()}}
const ol=async id=>{if(baza){const q=await PGx.query('select tuz,kod,vaqt,malumot from oyinchi where id=$1',[id]);return q.rows[0]?{...q.rows[0],vaqt:+q.rows[0].vaqt}:null}return XO.get(id)||null};
const qoy=async(id,o)=>{if(baza)return PGx.query('insert into oyinchi values($1,$2,$3,$4,$5) on conflict(id) do update set vaqt=$4,malumot=$5',[id,o.tuz,o.kod,o.vaqt,o.malumot]);XO.delete(id);XO.set(id,o);if(XO.size>1500)XO.delete(XO.keys().next().value)};
const urin=new Map(),chek=(k,n)=>{const t=Date.now(),o=urin.get(k);if(!o||t>o.t){urin.set(k,{n:1,t:t+36e5});return true}return ++o.n<=n};setInterval(()=>{const t=Date.now();for(const[k,o]of urin)if(t>o.t)urin.delete(k)},6e5).unref();
const teng=(a,b)=>a.length===b.length&&crypto.timingSafeEqual(Buffer.from(a),Buffer.from(b));
async function hisob(yol,ip,m){const id=m&&m.id,kod=m&&m.kod;if(!Number.isInteger(id)||id<1e7||id>99999999||typeof kod!=='string'||!/^\d{6}$/.test(kod))return[400,{xato:'format'}];
 const y='y'+id+'|'+ip,z='z'+id,x=urin.get(y),w=urin.get(z);if(x&&x.n>=12&&Date.now()<x.t||w&&w.n>=200&&Date.now()<w.t)return[429,{xato:'kop'}];const o=await ol(id);if(o&&!teng(shifr(kod,o.tuz),o.kod)){chek(y,12);chek(z,200);return[403,{xato:'kod'}]}
 if(yol==='/yukla')return o?[200,{ok:true,baza,vaqt:o.vaqt,malumot:o.malumot}]:[404,{xato:'yoq',baza}];
 const d=m.malumot,v=m.vaqt;if(typeof d!=='string'||d.length>60000||!Number.isFinite(v)||v<0)return[400,{xato:'format'}];try{const j=JSON.parse(d);if(!j||typeof j!=='object'||Array.isArray(j))throw 0}catch{return[400,{xato:'format'}]}
 if(!o&&!chek('i'+ip,40))return[429,{xato:'kop'}];const tuz=o?o.tuz:crypto.randomBytes(12).toString('hex');await qoy(id,{tuz,kod:o?o.kod:shifr(kod,tuz),vaqt:Math.min(Math.round(v),Date.now()+6e5),malumot:d});return[200,{ok:true,baza}]}
function post(q,r){const o=q.headers.origin||'',ip=String(q.headers['x-forwarded-for']||q.socket.remoteAddress).split(',')[0].trim(),ber=(c,x)=>{r.statusCode=c;r.end(JSON.stringify(x))};if(!OK.includes(o))return ber(403,{xato:'manzil'});r.setHeader('Access-Control-Allow-Origin',o);if(!chek('s'+ip,600))return ber(429,{xato:'kop'});
 let n=0,B=[];q.on('data',d=>{n+=d.length;if(n>250000){q.destroy();return}B.push(d)});q.on('end',()=>{let m;try{m=JSON.parse(Buffer.concat(B).toString())}catch{return ber(400,{xato:'format'})}hisob(q.url,ip,m).then(([c,x])=>ber(c,x)).catch(e=>{console.error('hisob: '+e.message);ber(500,{xato:'server'})})})}
const paused8=new Map(),adminPage="<!doctype html><html lang=\"uz\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Beruniy • Boshqaruv</title>\n<style>*{box-sizing:border-box}body{margin:auto;padding:24px 16px;max-width:890px;background:#091122;color:#e8f4ff;font:15px system-ui}small,label{display:block;color:#a0b9d4}h1{font-size:27px;margin:7px 0 20px}strong{color:#5be9c2}section,article{padding:18px;background:#122039;border:1px solid #2b4260;border-radius:16px;margin-bottom:14px}nav{display:grid;grid-template-columns:repeat(3,1fr);gap:9px}b{display:block;font-size:28px}input,button{font:inherit;border-radius:10px;padding:12px;border:1px solid #415572;color:white;background:#0c172b}input{flex:1;min-width:70px}button{cursor:pointer;background:#54e1bf;color:#092134;font-weight:700;border:none}div,form{display:flex;gap:9px;align-items:center;margin:10px 0}span{flex:1;overflow-wrap:anywhere}article button,#exit{background:#392239;color:#ffb4bb}#status{color:#ffcf84;min-height:22px}[hidden]{display:none}@media(max-width:520px){section{padding:11px}small{font-size:12px}}</style>\n<strong>BERUNIY / 8.0</strong><div><span><h1>Admin panel</h1></span><button hidden id=\"exit\">Chiqish</button></div>\n<form id=\"login\"><input type=\"password\" id=\"key\" autocomplete=\"off\" placeholder=\"Admin kaliti\" aria-label=\"Admin kaliti\" required><button>Kirish</button></form><p id=\"status\"></p>\n<main hidden><nav><section><small>Faol</small><b id=\"active\"></b></section><section><small>Ulanishlar</small><b id=\"total\"></b></section><section><small>Xonalar</small><b id=\"count\"></b></section></nav>\n<section><label for=\"note\">Barcha ulangan o‘yinchilarga xabar</label><form id=\"news\"><input required maxlength=\"120\" id=\"note\" placeholder=\"E’lon matni\"><button>Yuborish</button></form></section>\n<h3>Faol o‘yinchilar</h3><small>Har 5 soniyada yangilanadi. Cheklov shu brauzerda 10 daqiqa amal qiladi.</small><article id=\"list\"></article></main>\n<script nonce=\"NONCE8\">\nconst el=id=>document.getElementById(id),status8=el('status'),main=document.querySelector('main');let token='',timer,seq=0;\nfunction leave(){seq++;token='';clearInterval(timer);timer=null;main.hidden=el('exit').hidden=true;el('login').hidden=false;el('list').replaceChildren();status8.textContent=''}\nasync function send(action='stats',arg=''){\n const id=seq;if(!token)return;\n try{const r=await fetch('/admin/api',{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify({action,arg}),cache:'no-store'});if(id!==seq)return;\n if(!r.ok){if(r.status===401)leave();throw Error(r.status===401?'Kalit noto‘g‘ri':r.status===429?'Biroz kuting':'Amal bajarilmadi')}\n const q=await r.json();if(id!==seq)return;\n el('login').hidden=true;main.hidden=el('exit').hidden=false;status8.textContent=q.msg||'Server faol · '+new Date().toLocaleTimeString('uz-UZ');\n for(const k of ['active','total','count'])el(k).textContent=q[k];\n const list=el('list');list.replaceChildren();if(!q.players.length)list.textContent='Hozir faol o‘yinchi yo‘q';\n for(const a of q.players){const d=document.createElement('div'),s=document.createElement('span'),b=document.createElement('button');s.textContent=a.name+' · #'+a.id+' · '+a.level+'-daraja';b.textContent='10 daq. cheklash';b.onclick=()=>{if(confirm(a.name+' vaqtincha chiqarilsinmi?'))send('pause',a.sid)};d.append(s,b);list.append(d)}\n if(!timer)timer=setInterval(()=>send(),5000)\n }catch(e){if(id===seq||!token)status8.textContent=e.message}}\nel('login').onsubmit=e=>{e.preventDefault();token=el('key').value.trim();el('key').value='';seq++;send()};\nel('exit').onclick=()=>{leave();timer=null};el('news').onsubmit=e=>{e.preventDefault();const t=el('note').value.trim();if(t&&confirm('Barchaga yuborilsinmi?')){el('note').value='';send('news',t)}};\n</script></html>\n";
const active8=()=>{const set=new Map();for(const room of rooms.values())for(const c of room.values())if(c.p&&Date.now()-c.t<30000)set.set(c.a||c.id,c);return [...set.values()]};
function admin8(q,r){
 r.setHeader('Cache-Control','no-store');r.setHeader('X-Content-Type-Options','nosniff');r.setHeader('Referrer-Policy','no-referrer');
 if(q.url==='/admin'||q.url==='/admin/'){
 const nonce=crypto.randomBytes(16).toString('hex');
 r.setHeader('Content-Type','text/html; charset=utf-8');r.setHeader('Content-Security-Policy',"default-src 'none'; script-src 'nonce-"+nonce+"'; connect-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'");
 return r.end(adminPage.replace('NONCE8',nonce))}
 r.setHeader('Content-Type','application/json');
 const err=n=>{r.statusCode=n;r.end('{}')};
 if(q.method!=='POST'||q.url!=='/admin/api')return err(404);
 const want=process.env.BK_OWNER_HASH||'',token=q.headers.authorization||'';
 if(!/^[a-f0-9]{64}$/.test(want)||!token.startsWith('Bearer ')||!crypto.timingSafeEqual(Buffer.from(want,'hex'),crypto.createHash('sha256').update(token.slice(7)).digest()))return err(401);
 let buf='';q.setEncoding('utf8');q.on('data',s=>{buf+=s;if(buf.length>2048)q.destroy()});q.on('end',()=>{
 let m;try{m=JSON.parse(buf)}catch{return err(400)}
 if(!m||!['stats','pause','news'].includes(m.action))return err(400);
 let msg='';
 if(m.action==='news'){
 const text=String(m.arg||'').trim().slice(0,120);if(!text)return err(400);
 for(const R of rooms.values())for(const c of R.values())c.s.write(kadr(JSON.stringify({t:'notice8',text})));msg='E’lon yuborildi'}
 if(m.action==='pause'){
 const c=active8().find(c=>c.sid===m.arg);if(!c?.a)return err(409);
 paused8.set(c.a,Date.now()+600000);
 for(const R of rooms.values())for(const u of R.values())if(u.a===c.a){u.s.write(kadr(JSON.stringify({t:'pause8'})));u.ket()}
 msg='10 daqiqaga cheklandi'}
 const players=active8().map(c=>({sid:c.sid,id:c.id,name:c.p.n||'O‘yinchi',level:c.p.l||1}));
 r.end(JSON.stringify({msg,active:players.length,total:all,count:rooms.size,players}))
 })}
setInterval(()=>{for(const [key,t] of paused8)if(Date.now()>=t)paused8.delete(key)},60000).unref();

const srv=http.createServer((q,r)=>{if(q.url.startsWith('/admin'))return admin8(q,r);r.setHeader('Access-Control-Allow-Origin','*');r.setHeader('Content-Type','application/json; charset=utf-8');if(q.method==='POST'&&(q.url==='/saqla'||q.url==='/yukla'))return post(q,r);if(q.url==='/salom'||q.url==='/'){r.end(JSON.stringify({ok:true,odam:all,active:active8().length,baza}))}else{r.statusCode=404;r.end('{}')}});
srv.on('upgrade',(q,s)=>{const yoq=c=>{s.end('HTTP/1.1 '+c+'\r\nConnection: close\r\n\r\n')};const o=q.headers.origin||'',key=q.headers['sec-websocket-key'];
 if(!OK.includes(o)||!key||(q.headers.upgrade||'').toLowerCase()!=='websocket')return yoq('403 Forbidden');
 const ip=String(q.headers['x-forwarded-for']||s.remoteAddress).split(',')[0].trim();if(all>=MAXC||(ips.get(ip)||0)>=30)return yoq('503 Busy');
 let rk='shahar';try{rk=kod(new URL(q.url,'http://x').searchParams.get('xona'))||'shahar'}catch{}
 let R=rooms.get(rk);if(rk==='shahar'){for(let i=1;R&&R.size>=MAXR;i++){rk='shahar'+i;R=rooms.get(rk)}}else if(R&&R.size>=MAXR)return yoq('503 Full');
 if(!R)rooms.set(rk,R=new Map());
 s.write('HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: '+crypto.createHash('sha1').update(key+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest('base64')+'\r\n\r\n');
 s.setNoDelay(true);const c={sid:crypto.randomUUID(),id:nid++,s,p:null,t:Date.now(),n:0,a:null};R.set(c.id,c);all++;ips.set(ip,(ips.get(ip)||0)+1);let B=Buffer.alloc(0),gone=0;
 const ket=()=>{if(gone)return;gone=1;R.delete(c.id);if(!R.size)rooms.delete(rk);all--;const k=ips.get(ip)-1;k>0?ips.set(ip,k):ips.delete(ip);s.destroy()};c.ket=ket;
 s.on('error',ket);s.on('close',ket);s.on('end',ket);s.write(kadr(JSON.stringify({t:'men',id:c.id,xona:rk})));
 s.on('data',d=>{B=Buffer.concat([B,d]);if(B.length>8192)return ket();while(B.length>=2){const op=B[0]&15,fin=B[0]&128,m=B[1]&128;let l=B[1]&127,i=2;if(l===126){if(B.length<4)return;l=B.readUInt16BE(2);i=4}else if(l===127)return ket();if(!m||!fin||l>MAXB)return ket();if(B.length<i+4+l)return;const k=B.subarray(i,i+4),y=Buffer.from(B.subarray(i+4,i+4+l));for(let j=0;j<l;j++)y[j]^=k[j&3];B=B.subarray(i+4+l);
  if(op===8)return ket();if(op===9){s.write(Buffer.concat([Buffer.from([138,l>125?0:l]),l>125?Buffer.alloc(0):y]));continue}if(op!==1)continue;c.t=Date.now();if(++c.n>40)continue;
  let q;try{q=JSON.parse(y.toString())}catch{continue}if(!q||typeof q!=='object')continue;if(q.t==='yoq'){c.p=null;continue}if(q.t==='p'){if((paused8.get(q.a)||0)>Date.now()){s.write(kadr(JSON.stringify({t:'pause8'})));return ket()}c.p=toza(q);if(typeof q.a==='string'&&/^[a-z0-9]{8,24}$/.test(q.a)){c.a=q.a;if(c.p.j>0&&(c.p.n||c.p.i)){top.set(q.a,{n:c.p.n,j:c.p.j,i:c.p.i,l:c.p.l});if(top.size>400){const l=[...top].sort((a,b)=>b[1].j-a[1].j).slice(0,200);top.clear();for(const[k,v]of l)top.set(k,v)}}}}}});
});
setInterval(()=>{for(const R of rooms.values()){const l=[];for(const c of R.values())if(c.p)l.push({id:c.id,...c.p});const b=kadr(JSON.stringify({t:'s',l}));for(const c of R.values())if(c.s.writableLength<65536)c.s.write(b)}},100);
setInterval(()=>{const l=[...top.values()].sort((a,b)=>b.j-a.j).slice(0,20),b=kadr(JSON.stringify({t:'top',l,odam:all,active:active8().length}));for(const R of rooms.values())for(const c of R.values()){if(c.s.writableLength<65536)c.s.write(b)}},5000);
setInterval(()=>{for(const R of rooms.values())for(const c of R.values())c.n=0},1000);
setInterval(()=>{const n=Date.now();for(const R of rooms.values())for(const c of[...R.values()])if(n-c.t>40000)c.ket()},10000);
srv.listen(PORT,()=>{console.log('Server tayyor: '+PORT);bazaOch()});
