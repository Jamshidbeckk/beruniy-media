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
const srv=http.createServer((q,r)=>{r.setHeader('Access-Control-Allow-Origin','*');r.setHeader('Content-Type','application/json; charset=utf-8');if(q.method==='POST'&&(q.url==='/saqla'||q.url==='/yukla'))return post(q,r);if(q.url==='/salom'||q.url==='/'){r.end(JSON.stringify({ok:true,odam:all,baza}))}else{r.statusCode=404;r.end('{}')}});
srv.on('upgrade',(q,s)=>{const yoq=c=>{s.end('HTTP/1.1 '+c+'\r\nConnection: close\r\n\r\n')};const o=q.headers.origin||'',key=q.headers['sec-websocket-key'];
 if(!OK.includes(o)||!key||(q.headers.upgrade||'').toLowerCase()!=='websocket')return yoq('403 Forbidden');
 const ip=String(q.headers['x-forwarded-for']||s.remoteAddress).split(',')[0].trim();if(all>=MAXC||(ips.get(ip)||0)>=30)return yoq('503 Busy');
 let rk='shahar';try{rk=kod(new URL(q.url,'http://x').searchParams.get('xona'))||'shahar'}catch{}
 let R=rooms.get(rk);if(rk==='shahar'){for(let i=1;R&&R.size>=MAXR;i++){rk='shahar'+i;R=rooms.get(rk)}}else if(R&&R.size>=MAXR)return yoq('503 Full');
 if(!R)rooms.set(rk,R=new Map());
 s.write('HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: '+crypto.createHash('sha1').update(key+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').digest('base64')+'\r\n\r\n');
 s.setNoDelay(true);const c={id:nid++,s,p:null,t:Date.now(),n:0,a:null};R.set(c.id,c);all++;ips.set(ip,(ips.get(ip)||0)+1);let B=Buffer.alloc(0),gone=0;
 const ket=()=>{if(gone)return;gone=1;R.delete(c.id);if(!R.size)rooms.delete(rk);all--;const k=ips.get(ip)-1;k>0?ips.set(ip,k):ips.delete(ip);s.destroy()};c.ket=ket;
 s.on('error',ket);s.on('close',ket);s.on('end',ket);s.write(kadr(JSON.stringify({t:'men',id:c.id,xona:rk})));
 s.on('data',d=>{B=Buffer.concat([B,d]);if(B.length>8192)return ket();while(B.length>=2){const op=B[0]&15,fin=B[0]&128,m=B[1]&128;let l=B[1]&127,i=2;if(l===126){if(B.length<4)return;l=B.readUInt16BE(2);i=4}else if(l===127)return ket();if(!m||!fin||l>MAXB)return ket();if(B.length<i+4+l)return;const k=B.subarray(i,i+4),y=Buffer.from(B.subarray(i+4,i+4+l));for(let j=0;j<l;j++)y[j]^=k[j&3];B=B.subarray(i+4+l);
  if(op===8)return ket();if(op===9){s.write(Buffer.concat([Buffer.from([138,l>125?0:l]),l>125?Buffer.alloc(0):y]));continue}if(op!==1)continue;c.t=Date.now();if(++c.n>40)continue;
  let q;try{q=JSON.parse(y.toString())}catch{continue}if(!q||typeof q!=='object')continue;if(q.t==='yoq'){c.p=null;continue}if(q.t==='p'){c.p=toza(q);if(typeof q.a==='string'&&/^[a-z0-9]{8,24}$/.test(q.a)){c.a=q.a;if(c.p.j>0&&(c.p.n||c.p.i)){top.set(q.a,{n:c.p.n,j:c.p.j,i:c.p.i,l:c.p.l});if(top.size>400){const l=[...top].sort((a,b)=>b[1].j-a[1].j).slice(0,200);top.clear();for(const[k,v]of l)top.set(k,v)}}}}}});
});
setInterval(()=>{for(const R of rooms.values()){const l=[];for(const c of R.values())if(c.p)l.push({id:c.id,...c.p});const b=kadr(JSON.stringify({t:'s',l}));for(const c of R.values())if(c.s.writableLength<65536)c.s.write(b)}},100);
setInterval(()=>{const l=[...top.values()].sort((a,b)=>b.j-a.j).slice(0,20),b=kadr(JSON.stringify({t:'top',l,odam:all}));for(const R of rooms.values())for(const c of R.values()){if(c.s.writableLength<65536)c.s.write(b)}},5000);
setInterval(()=>{for(const R of rooms.values())for(const c of R.values())c.n=0},1000);
setInterval(()=>{const n=Date.now();for(const R of rooms.values())for(const c of[...R.values()])if(n-c.t>40000)c.ket()},10000);
srv.listen(PORT,()=>{console.log('Server tayyor: '+PORT);bazaOch()});
