// Futbol Agenti — professional menejer interfeysi (jadvallar, sarlavha paneli, pastki tugmalar)
'use strict';
let V=null;const NAV=[];let SORT={k:'ovr',d:-1},PAPER=0,NEG=null;
const $=id=>document.getElementById(id),esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const fm=n=>{n=Math.round(n||0);const a=Math.abs(n),s=a>=1e9?(a/1e9).toFixed(2).replace(/\.?0+$/,'')+' mlrd':a>=1e6?(a/1e6).toFixed(a>=1e7?1:2).replace(/\.?0+$/,'')+' mln':a>=1e4?Math.round(a/1e3)+' ming':a.toLocaleString('en-US');return (n<0?'−':'')+'$'+s};
const full=n=>'$'+Math.round(n||0).toLocaleString('en-US');
const vib=t=>{try{navigator.vibrate&&navigator.vibrate(t)}catch(e){}};
function call(a,b){const r=gameApi(a,b||{});if(r.error){toast(r.error,'err');vib([30,40,30]);return null}const ach=r.ach||[];V=r;ach.forEach((x,i)=>setTimeout(()=>toast(x,'gold'),i*1700));return r}
function toast(t,k){const e=document.createElement('div');e.className='toast '+(k||'');e.textContent=t;document.body.appendChild(e);setTimeout(()=>e.classList.add('out'),2600);setTimeout(()=>e.remove(),3000)}
function modal(h){$('mbox').innerHTML=h;$('modal').classList.add('on')}
function closeModal(){$('modal').classList.remove('on')}
function ask(t,yes){modal(`<p class="mq">${esc(t)}</p><div class="mbtns"><button class="b2" onclick="closeModal()">Yo‘q</button><button class="b1" id="mYes">Ha</button></div>`);$('mYes').onclick=()=>{closeModal();yes()}}

// ---------- SVG: yuzlar va belgilar
function hash(t){let h=2166136261;for(const ch of String(t)){h^=ch.charCodeAt(0);h=Math.imul(h,16777619)}return h>>>0}
function face(id,cls){const h=hash(id),sk=['#f3cfae','#e6b48c','#cf9a6c','#a8714b','#73492d'][h%5],hr=['#1c1411','#3a2416','#6b4527','#b98a4c','#2a2a2a'][(h>>3)%5],hs=(h>>6)%4,bd=(h>>9)%4,sh=['#c8102e','#c8102e','#1f3f8a','#0f6a35'][(h>>12)%4];
 const hair=[`<path d="M10.6 17 Q10 5.5 20 5.5 Q30 5.5 29.4 17 Q28 10.5 20 10.2 Q12 10.5 10.6 17Z" fill="${hr}"/>`,
  `<path d="M11.3 15.5 Q11.5 7.5 20 7.3 Q28.5 7.5 28.7 15.5 Q26.5 11 20 10.8 Q13.5 11 11.3 15.5Z" fill="${hr}" opacity=".85"/>`,
  `<g fill="${hr}"><circle cx="13" cy="11" r="3.6"/><circle cx="17.5" cy="8" r="3.8"/><circle cx="22.5" cy="8" r="3.8"/><circle cx="27" cy="11" r="3.6"/><circle cx="11.3" cy="15" r="2.6"/><circle cx="28.7" cy="15" r="2.6"/></g>`,
  `<path d="M10.5 18 Q9.5 5 21 5.5 Q31 6.5 29.5 17 Q27 9.5 18 11.5 Q14 12.5 10.5 18Z" fill="${hr}"/>`][hs];
 const beard=['',`<path d="M12.5 21 Q13 29.5 20 29.8 Q27 29.5 27.5 21 Q26 26.5 20 26.8 Q14 26.5 12.5 21Z" fill="${hr}" opacity=".28"/>`,
  `<path d="M12 20 Q12 30.5 20 30.6 Q28 30.5 28 20 Q27 26 23.5 25.2 Q20 24.4 16.5 25.2 Q13 26 12 20Z" fill="${hr}"/>`,`<path d="M15.8 24.3 Q20 22.4 24.2 24.3 Q20 23.6 15.8 24.3Z" fill="${hr}" stroke="${hr}" stroke-width="1.3" stroke-linejoin="round"/>`][bd];
 return `<svg class="${cls||'av'}" viewBox="0 0 40 44" aria-hidden="true"><path d="M1 44 Q3 32.5 20 31.5 Q37 32.5 39 44Z" fill="${sh}"/><path d="M15 31.8 L20 36 L25 31.8" fill="none" stroke="#fff" stroke-width="1.4"/><rect x="16.6" y="25" width="6.8" height="7.6" rx="2" fill="${sk}"/><circle cx="10.6" cy="19" r="2.3" fill="${sk}"/><circle cx="29.4" cy="19" r="2.3" fill="${sk}"/><ellipse cx="20" cy="18.5" rx="9.3" ry="10.6" fill="${sk}"/>${hair}${beard}<path d="M14.6 15.6 h3.6 M21.8 15.6 h3.6" stroke="${hr}" stroke-width="1.2" stroke-linecap="round"/><circle cx="16.4" cy="18.4" r="1.15" fill="#1b1b1b"/><circle cx="23.6" cy="18.4" r="1.15" fill="#1b1b1b"/><path d="M20 19.5 v3 h-1.2" fill="none" stroke="#00000044" stroke-width=".9"/><path d="M17.6 25 Q20 26.4 22.4 25" fill="none" stroke="#7a3b2a" stroke-width="1" stroke-linecap="round"/></svg>`}
const IC={
 help:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M9.2 9a3 3 0 0 1 5.6 1c0 2-3 2.6-3 4.4"/><circle cx="12" cy="17.6" r=".6" fill="currentColor"/></svg>',
 back:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg>',
 next:'<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M6 4l11 8-11 8z"/><rect x="18" y="4" width="2.6" height="16" rx="1"/></svg>',
 users:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.6-3.6 3.2-5.5 6.5-5.5s5.9 1.9 6.5 5.5"/><circle cx="17" cy="9" r="2.6"/><path d="M17 14.3c2.6 0 4.2 1.5 4.6 4.2"/></svg>',
 mail:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3.5 6.5l8.5 6.5 8.5-6.5"/></svg>',
 news:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="3" y="4" width="15" height="16" rx="1.5"/><path d="M18 8h3v10a2 2 0 0 1-2 2"/><path d="M6.5 8h8M6.5 12h8M6.5 16h5"/></svg>',
 scout:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/></svg>',
 phone:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M5 3h4l2 5-2.5 1.5a11 11 0 0 0 6 6L16 13l5 2v4a2 2 0 0 1-2 2A17 17 0 0 1 3 5a2 2 0 0 1 2-2z"/></svg>',
 office:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="4" y="3" width="16" height="18" rx="1"/><path d="M8 7h2M14 7h2M8 11h2M14 11h2M8 15h2M14 15h2M10.5 21v-3h3v3"/></svg>',
 gem:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12l3 6-9 12L3 9z"/><path d="M3 9h18M9 3l3 18 3-18"/></svg>',
 chart:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/></svg>',
 smile:'<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10" fill="#1f9d48"/><circle cx="8.6" cy="9.6" r="1.4" fill="#fff"/><circle cx="15.4" cy="9.6" r="1.4" fill="#fff"/><path d="M7.5 14a5 5 0 0 0 9 0" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round"/></svg>',
 meh:'<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10" fill="#c99a1a"/><circle cx="8.6" cy="9.6" r="1.4" fill="#fff"/><circle cx="15.4" cy="9.6" r="1.4" fill="#fff"/><path d="M8 15h8" stroke="#fff" stroke-width="1.8" stroke-linecap="round"/></svg>',
 angry:'<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="10" fill="#c8102e"/><path d="M6.8 8l3.4 1.6M17.2 8l-3.4 1.6" stroke="#fff" stroke-width="1.6" stroke-linecap="round"/><path d="M8 16.4a5 5 0 0 1 8 0" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round"/></svg>',
 target:'<svg viewBox="0 0 24 24" fill="none" stroke="#141414" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="7.5"/><circle cx="12" cy="12" r="2.6" fill="#141414"/><path d="M12 1.5v4.5M12 18v4.5M1.5 12h4.5M18 12h4.5"/></svg>',
 free:'<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="20" height="14" rx="3" fill="#1f3f8a"/><text x="12" y="15.6" font-size="8.5" font-weight="800" text-anchor="middle" fill="#fff" font-family="Montserrat,sans-serif">FA</text></svg>',
 lock:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>',
};
function status(c){if(c.want)return IC.angry;if(c.offers)return IC.target;if(!c.club)return IC.free;return c.happy>=62?IC.smile:c.happy>=40?IC.meh:IC.angry}
function moodWord(h){return h>=65?'Juda mamnun':h>=50?'Mamnun':h>=35?'Unchalik emas':'Norozi'}

// ---------- karkas
function go(scr,arg){NAV.push({scr,arg});draw();$('scr').scrollTop=0}
function back(){if(NAV.length>1)NAV.pop();draw()}
function home(){NAV.length=1;draw()}
const T={home:'AGENTLIK',clients:'MIJOZLAR',player:'',inbox:'XABARLAR',offer:'',sponsor:'HOMIYLIK',scout:'SKAUT HISOBOTI',pitch:'KLUBGA TAKLIF',staff:'XODIMLAR',lux:'HASHAMAT',news:'YANGILIKLAR',stats:'STATISTIKA',week:'HAFTA YAKUNI'};
function draw(){const top=NAV[NAV.length-1],r=V;
 $('sCash').textContent=full(r.cash);$('sWk').textContent=`${r.year}: ${r.wk}-hafta`;$('sRep').textContent=`Obro‘: ${r.rep}`;
 $('hl').innerHTML=NAV.length>1?IC.back:IC.help;$('hl').setAttribute('aria-label',NAV.length>1?'Orqaga':'Yordam');$('hl').onclick=NAV.length>1?back:help;
 const S=SCR[top.scr];const o=S(top.arg)||{};$('ht').textContent=o.title||T[top.scr];$('scr').innerHTML=o.html;
 $('bar').innerHTML=(o.bar||[]).map((b,i)=>`<button class="${b[2]||''}" data-i="${i}">${b[0]}</button>`).join('');
 [...$('bar').children].forEach((el,i)=>el.onclick=o.bar[i][1]);if(o.after)o.after()}
function help(){modal(`<h3>Qanday o‘ynaladi?</h3><div class="hlp"><p><b>Siz futbol agentisiz.</b> Har bir mijozingizning haftalik maoshidan 10% va homiylik shartnomalaridan 10% sizniki. Transfer bo‘lganda bir martalik agent haqi ham olasiz.</p>
 <p><b>Keyingi hafta</b> — vaqtni oldinga suradi. Mavsum 20 hafta.</p><p><b>Klubga taklif</b> — futbolchingizni klubga o‘zingiz taklif qiling (haftasiga 3 ta qo‘ng‘iroq). Klub darajasi futbolchi reytingiga yaqin bo‘lsa, imkoniyat yuqori.</p>
 <p><b>Muzokara</b> — maoshni ko‘tarishni so‘rang, lekin klub ketib qolishi mumkin. Futbolchi ham rozi bo‘lishi kerak.</p><p><b>Talablar</b> — norozi futbolchi 5 hafta ichida talabi bajarilmasa, raqib agentlikka ketadi.</p>
 <p><b>Obro‘</b> — yangi ligalarni ochadi: O‘zbekistondan Angliyagacha. Boylik ${fm(V.retire_at)} bo‘lganda nafaqaga chiqib, yangi karyerani boshlaysiz.</p></div><div class="mbtns"><button class="b1" onclick="closeModal()">Tushunarli</button></div>`)}
function nextWeek(){const r=call('ag_next');if(!r)return;vib(15);
 if(r.fresh){PAPER=0;go('news',{fresh:true,ev:r.events})}else{toast(`${r.wk}-hafta · daromad ${fm(r.last&&r.last.inc)}`);if(r.events&&r.events.length)go('week',r.events);else draw()}}
const NEXT=['<span class="bi">'+IC.next+'</span> Keyingi hafta',nextWeek,'gold'];

// ---------- ekranlar
const SCR={};
SCR.home=()=>{const r=V,nin=r.inbox.length,nw=r.clients.filter(c=>c.want).length,acc=r.leagues.filter(l=>l.open),nx=r.leagues.find(l=>!l.open);
 const tile=(k,ic,t,sub,badge)=>`<button class="tile" onclick="go('${k}')"><span class="ti">${ic}</span><b>${t}</b><small>${sub}</small>${badge?`<em>${badge}</em>`:''}</button>`;
 return {html:`<div class="panel"><table class="kv"><tbody>
  <tr><th>Agent</th><td><b>${esc(r.title)}</b>${r.retired?` · ${r.retired}× nafaqa`:''}</td></tr>
  <tr><th>Haftalik daromad</th><td class="pos">+${full(r.income)}</td></tr><tr><th>Ofis xarajati</th><td class="neg">−${full(r.cost)}</td></tr>
  <tr><th>Boylik</th><td><b>${full(r.worth)}</b></td></tr><tr><th>Mavsum</th><td>${r.season}-mavsum · ${r.wk}/${r.weeks}-hafta</td></tr>
  <tr><th>Ligalar</th><td>${acc.map(l=>l.flag).join(' ')}${nx?` <span class="mut">· keyingisi ${nx.flag} obro‘ ${nx.need}</span>`:''}</td></tr></tbody></table></div>
  <div class="tiles">${tile('clients',IC.users,'Mijozlar',`${r.clients.length} / ${r.slots}`,nw?'!':'')}${tile('inbox',IC.mail,'Xabarlar',nin?nin+' ta taklif':'yangi xabar yo‘q',nin||'')}
  ${tile('news',IC.news,'Yangiliklar',r.papers.length?'gazeta':'hali yo‘q','')}${tile('scout',IC.scout,'Skaut',`${r.scout.length+r.rivals.length} ta futbolchi`,'')}
  ${tile('staff',IC.office,'Xodimlar','ofis va jamoa','')}${tile('lux',IC.gem,'Hashamat','va nafaqa','')}${tile('stats',IC.chart,'Statistika','karyerangiz','')}
  <button class="tile" onclick="help()"><span class="ti">${IC.help}</span><b>Qo‘llanma</b><small>o‘yin qoidalari</small></button></div>`,bar:[NEXT]}};
SCR.clients=()=>{const r=V,k=SORT.k,d=SORT.d;const val=c=>({name:c.name,ovr:c.ovr,avg:c.avg||0,age:c.age,sal:c.sal,end:c.end||0,st:(c.want?0:c.offers?1:2)})[k];
 const list=[...r.clients].sort((a,b)=>(val(a)>val(b)?1:val(a)<val(b)?-1:0)*d);
 const th=(key,t,cls)=>`<th class="${cls||''}${k===key?' on':''}" onclick="SORT={k:'${key}',d:SORT.k==='${key}'?-SORT.d:-1};draw()">${t}${k===key?(d>0?' ▲':' ▼'):''}</th>`;
 const rows=list.map(c=>`<tr onclick="go('player','${c.id}')"><td class="nm">${face(c.id)}<span><b>${esc(c.name)}</b><small>${c.club?esc(c.club.name):'Erkin agent'}</small></span></td>
  <td class="ov">${c.ovr}</td><td class="ag">${c.avg?c.avg.toFixed(1):'–'}</td><td class="st">${status(c)}</td><td>${c.age}</td><td class="mo">${c.club?fm(c.sal):'–'}</td><td class="${c.end&&c.end<=r.year?'hl':''}">${c.end||'–'}</td></tr>`).join('');
 return {title:`MIJOZLAR ${r.clients.length}/${r.slots}`,html:r.clients.length?`<div class="tw"><table class="tb"><thead><tr>${th('name','Ism / Klub','l')}${th('ovr','Rey')}${th('avg','O‘rt')}${th('st','Hol')}${th('age','Yosh')}${th('sal','Maosh')}${th('end','Ktr')}</tr></thead><tbody>${rows}</tbody></table></div>
  <p class="legend"><span>${IC.target} taklif bor</span><span>${IC.smile} mamnun</span><span>${IC.angry} norozi</span><span>${IC.free} erkin agent</span></p>`
  :`<div class="panel empty">Mijozlaringiz yo‘q. «Skaut» bo‘limidan yosh iqtidorlarni toping.</div>`,bar:[['Orqaga',back,''],['Skaut',()=>go('scout'),''],NEXT]}};
SCR.player=id=>{const c=V.clients.find(x=>x.id===id);if(!c){NAV.pop();return SCR[NAV[NAV.length-1].scr](NAV[NAV.length-1].arg)}
 const hist=[...c.hist].reverse().map(h=>`<tr${h.now?' class="now"':''}><td>${h.y}</td><td class="l">${esc(h.club)}</td><td>${h.fee?fm(h.fee):''}</td><td>${h.apps}</td><td class="ag">${h.avg!=null?h.avg.toFixed(1):'–'}</td></tr>`).join('');
 const st=c.want?`<b class="neg">${c.want==='money'?'Ko‘proq maosh talab qilmoqda':'Kattaroq klubga o‘tmoqchi'}</b><br>Muhlat: ${c.want_left} hafta`:`${moodWord(c.happy)} (${c.happy}/100)${c.form?`<br>Forma: ${c.form.toFixed(1)}`:''}`;
 return {title:c.name.toUpperCase(),html:`<div class="phead panel">${face(c.id,'avL')}<div class="boxes"><span class="ov">${c.ovr}</span><span class="ag">${c.avg?c.avg.toFixed(1):'–'}</span><span class="ps">${c.pos}</span></div>
  <div class="pinfo">${c.age} yosh · ${esc(c.posn)}<br>Qiymati: <b>${fm(c.value)}</b><br>${c.club?`${c.club.flag} ${esc(c.club.name)} (${esc(c.club.league)})<br>${fm(c.sal)} haftasiga (${c.end}-yilgacha)`:'Erkin agent — klubsiz'}<br><span class="gold">${'★'.repeat(c.stars)}<span class="dim">${'★'.repeat(5-c.stars)}</span></span> salohiyat</div></div>
  <div class="two"><div class="panel sm"><h4>Qiziqayotganlar</h4>${(c.interested||[]).map(x=>`<div>${x.flag} ${esc(x.name)}${x.offer?' <span class="tag">taklif</span>':''}</div>`).join('')||'<div class="mut">Hozircha yo‘q</div>'}</div>
  <div class="panel sm"><h4>Holati</h4><div>${st}</div><h4 style="margin-top:8px">Homiy</h4><div>${c.sp?`${esc(c.sp.brand)}<br>${fm(c.sp.weekly)}/hafta (${c.sp.left} hafta)`:'<span class="mut">Yo‘q</span>'}</div></div></div>
  ${c.report?`<div class="panel sm ctr"><h4>Skautning dastlabki hisoboti (${c.report.y})</h4><div>${esc(c.report.t)}</div></div>`:''}
  <div class="tw"><table class="tb"><thead><tr><th>Yil</th><th class="l">Klub</th><th>Summa</th><th>O‘yin</th><th>O‘rt</th></tr></thead><tbody>${hist||'<tr><td colspan="5" class="mut">Hali o‘yin yo‘q</td></tr>'}</tbody></table></div>
  <button class="link" onclick="ask('${esc(c.name)} bilan hamkorlikni tugatasizmi? Uning maoshidan ulush olmay qolasiz.',()=>{if(call('ag_release',{cid:'${c.id}'}))back()})">Hamkorlikni tugatish</button>`,
  bar:[['Orqaga',back,''],['<span class="bi">'+IC.phone+'</span> Klubga taklif',()=>go('pitch',c.id),'gold'],['Maoshni oshirish',()=>{const r=call('ag_raise',{cid:c.id});if(r){toast(r.msg);draw()}},'']]}};
SCR.inbox=()=>{const r=V;const rows=r.inbox.map(o=>o.type==='offer'?`<tr onclick="NEG=null;go('offer','${o.id}')"><td class="nm">${face(o.cid)}<span><b>${esc(o.clubd.name)}</b><small>${esc(o.player.name)} · ${o.renew?'uzaytirish':o.clubd.league}</small></span></td><td class="mo">${fm(o.sal)}</td><td>${o.yrs} yil</td><td>${o.fee?fm(o.fee):'–'}</td><td class="${o.left<=0?'hl':''}">${Math.max(0,o.left)}</td></tr>`
  :`<tr onclick="go('sponsor','${o.id}')"><td class="nm">${face(o.cid)}<span><b>«${esc(o.brand)}»</b><small>${esc(o.player.name)} · homiylik</small></span></td><td class="mo">${fm(o.weekly)}</td><td>${o.weeks} h</td><td>–</td><td>${Math.max(0,o.left)}</td></tr>`).join('');
 return {title:`XABARLAR ${r.inbox.length?'('+r.inbox.length+')':''}`,html:r.inbox.length?`<div class="tw"><table class="tb"><thead><tr><th class="l">Klub / Futbolchi</th><th>Maosh</th><th>Muddat</th><th>Transfer</th><th>Hafta</th></tr></thead><tbody>${rows}</tbody></table></div><p class="legend">«Hafta» — taklif necha hafta amal qilishi.</p>`
  :`<div class="panel empty">Yangi takliflar yo‘q. «Keyingi hafta»ni bosing yoki mijozingizni klubga o‘zingiz taklif qiling.</div>`,bar:[['Orqaga',back,''],NEXT]}};
SCR.offer=id=>{const o=V.inbox.find(x=>x.id===id&&x.type==='offer');if(!o){NAV.pop();return SCR[NAV[NAV.length-1].scr](NAV[NAV.length-1].arg)}
 const m=o.mood,mi=m>=60?IC.smile:m>=40?IC.meh:IC.angry,q=m>=60?'«Zo‘r taklif, roziman!»':m>=40?'«Yomon emas…»':m>=30?'«Unchalik yoqmayapti.»':'«Bunga rozi bo‘lmayman!»';
 const say=NEG&&NEG.id===id?NEG.say:(o.renew?'Shartnomani uzaytirmoqchimiz. Shartlarimiz quyidagicha.':'Salom, agent! Futbolchingiz bizga yoqdi. Shartlarimiz quyidagicha.');
 return {title:o.clubd.name.toUpperCase(),html:`<div class="bub${NEG&&NEG.id===id&&NEG.kind?' '+NEG.kind:''}">${esc(say)}</div>
  <div class="panel"><table class="kv"><tbody><tr><th>Futbolchi</th><td><b>${esc(o.player.name)}</b> · ${o.player.pos} · ${o.player.ovr}</td></tr>
  <tr><th>Klub</th><td>${o.clubd.flag} ${esc(o.clubd.name)} · ${esc(o.clubd.league)} · daraja ${o.clubd.lvl}</td></tr>
  ${o.fee?`<tr><th>Transfer summasi</th><td>${full(o.fee)}</td></tr>`:''}<tr><th>Shartnoma</th><td>${o.yrs} yil</td></tr>
  <tr class="big"><th>Maosh / hafta</th><td>${full(o.sal)}${o.sal>o.start?` <span class="pos">+${Math.round((o.sal/o.start-1)*100)}%</span>`:''}</td></tr>
  <tr><th>Agent haqi</th><td class="pos">+${full(o.afee)}</td></tr><tr><th>Haftalik ulush (10%)</th><td class="pos">+${full(o.sal*.1)}</td></tr>
  <tr><th>Hozirgi maoshi</th><td>${o.player.sal?full(o.player.sal):'–'}</td></tr><tr><th>Futbolchi fikri</th><td class="mood">${mi}<span>${q}</span></td></tr>
  <tr><th>Muzokara</th><td>${o.round}/3 raund · ${Math.max(0,o.left)} hafta amal qiladi</td></tr></tbody></table></div>
  <div class="sect">Maoshni ko‘tarishni so‘rash</div><div class="pct">${V.pct.map(p=>`<button onclick="neg('${id}','counter',${p})">+${p}%<small>${fm(o.sal*(1+p/100))}</small></button>`).join('')}</div>
  ${o.bribe?`<div class="bribe"><b>Maxfiy taklif.</b> Klub direktori sizga shaxsan <b>${full(o.bribe)}</b> berishga tayyor — agar maoshni 10% kamroq qilib hoziroq imzolasangiz. Futbolchi norozi bo‘ladi, matbuot bilib qolsa — obro‘ va jarima.<button onclick="neg('${id}','bribe')">Pulni olish</button></div>`:''}`,
  bar:[['Orqaga',back,''],['Rad etish',()=>neg(id,'reject'),''],['Qabul qilish',()=>neg(id,'accept'),'gold']]}};
function neg(id,act,pct){const scr=$('scr');scr.classList.add('busy');setTimeout(()=>{scr.classList.remove('busy');const r=call('ag_offer',{oid:id,act,pct});if(!r){draw();return}
 if(r.result==='counter'){vib(20);NEG={id,say:r.say,kind:'cnt'};draw()}
 else if(r.result==='player_no'){vib([30,40,30]);NEG={id,say:r.say+' Maoshni ko‘taring yoki rad eting.',kind:'no'};draw()}
 else if(r.result==='deal'){vib(40);NAV.pop();PAPER=0;
  modal(`<h3 class="deal">BITIM!</h3><p class="mq">${esc(r.say)}</p><table class="kv"><tbody><tr><th>Agent haqi</th><td class="pos">+${full(r.afee)}${r.bribe?` <span class="neg">(+${full(r.bribe)} maxfiy)</span>`:''}</td></tr><tr><th>Har hafta</th><td class="pos">+${full(r.weekly)}</td></tr>${r.up>0?`<tr><th>Muzokara</th><td class="pos">+${r.up}% ko‘proq</td></tr>`:''}</tbody></table><div class="mbtns"><button class="b1" onclick="closeModal()">Zo‘r!</button></div>`);draw()}
 else if(r.result==='walk'){vib([40,60,40]);NAV.pop();modal(`<h3>KLUB KETDI</h3><p class="mq">${esc(r.say)}</p><div class="mbtns"><button class="b1" onclick="closeModal()">Yopish</button></div>`);draw()}
 else{NAV.pop();draw()}},act==='reject'?0:700)}
SCR.sponsor=id=>{const o=V.inbox.find(x=>x.id===id&&x.type==='sponsor');if(!o){NAV.pop();return SCR[NAV[NAV.length-1].scr](NAV[NAV.length-1].arg)}
 return {html:`<div class="panel"><table class="kv"><tbody><tr><th>Brend</th><td><b>«${esc(o.brand)}»</b></td></tr><tr><th>Futbolchi</th><td>${esc(o.player.name)} · ${o.player.ovr}</td></tr>
  <tr class="big"><th>Futbolchiga / hafta</th><td>${full(o.weekly)}</td></tr><tr><th>Muddat</th><td>${o.weeks} hafta</td></tr><tr><th>Sizning ulushingiz</th><td class="pos">+${full(o.weekly*.1)} / hafta</td></tr>
  <tr><th>Ta’siri</th><td>Futbolchi kayfiyati yaxshilanadi</td></tr></tbody></table></div>`,
  bar:[['Orqaga',back,''],['Rad etish',()=>{if(call('ag_sponsor',{oid:id,yes:0}))back()},''],['Imzolash',()=>{const r=call('ag_sponsor',{oid:id,yes:1});if(r){toast(r.msg,'gold');back()}},'gold']]}};
SCR.pitch=cid=>{const c=V.clients.find(x=>x.id===cid);if(!c){NAV.pop();return SCR[NAV[NAV.length-1].scr](NAV[NAV.length-1].arg)}
 const chance=k=>{const g=k.lvl-c.ovr;return c.ovr<k.lvl-8?['Yo‘q','neg']:g>3?['Past','neg']:g>-3?['O‘rta','mid']:g>-12?['Yuqori','pos']:['O‘rta','mid']};
 const rows=V.leagues.map(l=>`<tr class="lg"><td colspan="3">${l.flag} ${esc(l.name)}${l.open?'':` <span class="lk">${IC.lock} obro‘ ${l.need}</span>`}</td></tr>`+(l.open?l.clubs.map(k=>{const ch=chance(k),cur=c.club&&c.club.id===k.id;
  return `<tr class="${cur?'cur':''}" ${cur?'':`onclick="pitch('${cid}','${k.id}')"`}><td class="l">${esc(k.name)}${cur?' <span class="tag">hozirgi</span>':''}</td><td class="ov">${k.lvl}</td><td class="${ch[1]}">${cur?'–':ch[0]}</td></tr>`}).join(''):'')).join('');
 return {title:'KLUBGA TAKLIF',html:`<div class="panel sm">${face(c.id,'avS')} <b>${esc(c.name)}</b> · ${c.pos} · reyting <b>${c.ovr}</b><br><span class="mut">Bu hafta yana ${V.pitches} ta qo‘ng‘iroq qilish mumkin. Klub darajasi futbolchi reytingidan ancha yuqori bo‘lsa, rad etadi.</span></div>
  <div class="tw"><table class="tb"><thead><tr><th class="l">Klub</th><th>Daraja</th><th>Imkoniyat</th></tr></thead><tbody>${rows}</tbody></table></div>`,bar:[['Orqaga',back,''],NEXT]}};
function pitch(cid,club){const r=call('ag_pitch',{cid,club});if(!r)return;if(r.pitched){vib(30);toast(r.msg,'gold');NEG=null;NAV.pop();go('offer',r.oid)}else{vib([20,30,20]);toast(r.msg);draw()}}
SCR.scout=()=>{const r=V;const row=(p,riv)=>`<tr><td class="nm">${face(p.id)}<span><b>${esc(p.name)}</b><small>${riv?'«'+esc(p.rival)+'»':p.acad?'Akademiya':esc(p.club?p.club.name:'')}</small></span></td><td class="ov">${p.ovr}</td><td class="gold sm">${'★'.repeat(p.stars)}</td><td>${p.age}</td><td>${p.pos}</td>
  <td><button class="mini${r.rep<p.req?' off':''}" onclick="sign('${p.id}')">${r.rep<p.req?IC.lock+p.req:p.cost?fm(p.cost):'Bepul'}</button></td></tr>`;
 return {title:'SKAUT HISOBOTI',html:`<p class="legend">Yosh iqtidorlar — ★ salohiyat. Hisobot har 4 haftada yangilanadi. Narxi — imzo bonusi.</p><div class="tw"><table class="tb"><thead><tr><th class="l">Ism / Klub</th><th>Rey</th><th>Sal</th><th>Yosh</th><th>Poz</th><th>Imzo</th></tr></thead><tbody>${r.scout.map(p=>row(p,0)).join('')||'<tr><td colspan="6" class="mut">Ro‘yxat bo‘sh</td></tr>'}</tbody></table></div>
  ${r.rivals.length?`<div class="sect">Raqib agentliklarning norozi mijozlari</div><div class="tw"><table class="tb"><thead><tr><th class="l">Ism / Agentlik</th><th>Rey</th><th>Sal</th><th>Yosh</th><th>Poz</th><th>Imzo</th></tr></thead><tbody>${r.rivals.map(p=>row(p,1)).join('')}</tbody></table></div>`:''}`,
  bar:[['Orqaga',back,''],[`Yangi hisobot · ${fm(r.rescout)}`,()=>{const x=call('ag_scout');if(x){toast(x.msg);draw()}},'']]}};
function sign(id){const r=call('ag_sign',{id});if(r){vib(40);toast(r.msg,'gold');draw()}}
SCR.staff=()=>{const r=V;return {title:'XODIMLAR',html:`<div class="tw"><table class="tb"><thead><tr><th class="l">Bo‘lim</th><th>Daraja</th><th>Oshirish</th></tr></thead><tbody>${r.staff.map(s=>`<tr><td class="nm2"><b>${esc(s.name)}</b><small>${esc(s.what)}${s.k==='office'?` · ${r.slots} joy`:''}</small></td><td class="ov">${s.lv||'–'}</td><td>${s.price?`<button class="mini" onclick="up('${s.k}')">${fm(s.price)}</button>`:'<span class="mut">MAX</span>'}</td></tr>`).join('')}</tbody></table></div>
  <div class="panel sm">Haftalik xarajat (ijara va maoshlar): <b class="neg">−${full(r.cost)}</b></div>`,bar:[['Orqaga',back,''],NEXT]}};
function up(k){const r=call('ag_up',{k});if(r){vib(30);toast(r.msg,'gold');draw()}}
SCR.lux=()=>{const r=V,p=Math.min(100,Math.round(r.worth/r.retire_at*100));return {title:'HASHAMAT',html:`<div class="tw"><table class="tb"><thead><tr><th class="l">Buyum</th><th>Narx</th><th></th></tr></thead><tbody>${r.lux.map(l=>`<tr><td class="l"><b>${esc(l.name)}</b></td><td>${fm(l.price)}</td><td>${l.own?'<span class="pos">Sizniki</span>':`<button class="mini" onclick="buy('${l.id}')">Sotib olish</button>`}</td></tr>`).join('')}</tbody></table></div>
  <div class="panel"><h4>Nafaqaga chiqish</h4><p class="mut">Boylik ${fm(r.retire_at)} ga yetganda nafaqaga chiqasiz. Yangi karyera kattaroq boshlang‘ich pul bilan boshlanadi.</p><div class="pbar"><i style="width:${p}%"></i></div><p>${full(r.worth)} / ${full(r.retire_at)}</p></div>`,
  bar:[['Orqaga',back,''],['Nafaqaga chiqish',()=>{if(r.worth<r.retire_at){toast(`Boylik ${fm(r.retire_at)} bo‘lishi kerak`,'err');return}ask('Nafaqaga chiqasizmi? Agentlik yangidan boshlanadi.',()=>{const x=call('ag_retire');if(x){modal(`<h3 class="deal">TABRIKLAYMIZ!</h3><p class="mq">${esc(x.msg)}</p><div class="mbtns"><button class="b1" onclick="closeModal()">Boshlash</button></div>`);home()}})},p>=100?'gold':'']]}};
function buy(id){const r=call('ag_buy',{id});if(r){vib(40);toast(r.msg,'gold');draw()}}
SCR.news=arg=>{const r=V,P=r.papers;if(!P.length)return {html:'<div class="panel empty">Hali yangiliklar yo‘q. Bir necha hafta o‘ynang.</div>',bar:[['Orqaga',back,''],NEXT]};
 const i=Math.min(PAPER,P.length-1),p=P[i];if(arg&&arg.fresh)gameApi('ag_seen');
 const ev=(arg&&arg.ev||[]).filter(e=>!e.startsWith('🔎'));
 return {html:`<div class="desk"><div class="tablet"><div class="paper"><div class="mast"><span>AGENT SPORT</span><small>${p.y} · ${p.wk}-hafta</small></div><div class="secs"><b>Futbol</b><span>Transferlar</span><span>Agentlar</span></div>
  <h2>${esc(p.h)}</h2><div class="art">${p.face?face(p.face,'avP'):''}<p>${esc(p.b)}</p></div></div></div>
  <div class="pnav"><button onclick="PAPER=${Math.min(P.length-1,i+1)};draw()" ${i>=P.length-1?'disabled':''}>‹ Oldingi</button><span>${i+1} / ${P.length}</span><button onclick="PAPER=${Math.max(0,i-1)};draw()" ${i<=0?'disabled':''}>Keyingi ›</button></div></div>
  ${ev.length?`<div class="sect">Haftaning boshqa voqealari</div><div class="panel evs">${ev.map(e=>{const k=e.indexOf(' ');return `<div>${esc(e.slice(k+1))}</div>`}).join('')}</div>`:''}`,
  bar:arg&&arg.fresh?[['Ulashish',()=>share(p),''],['Davom etish',()=>{PAPER=0;home()},'gold']]:[['Orqaga',back,''],['Ulashish',()=>share(p),'']]}};
function share(p){const t=`${p.h}\n\n${p.b}\n\n— «Futbol Agenti» o‘yini`;if(navigator.share)navigator.share({title:p.h,text:t}).catch(()=>{});else{try{navigator.clipboard.writeText(t);toast('Matn nusxalandi')}catch(e){}}}
SCR.week=ev=>({title:'HAFTA YAKUNI',html:`<div class="panel evs">${ev.filter(e=>!e.startsWith('🔎')).map(e=>{const k=e.indexOf(' ');return `<div>${esc(e.slice(k+1))}</div>`}).join('')||'<div>Tinch hafta.</div>'}</div><div class="panel sm">Daromad: <b class="pos">+${full(V.last&&V.last.inc)}</b> · xarajat: <b class="neg">−${full(V.last&&V.last.cost)}</b></div>`,bar:[['Davom etish',home,''],NEXT]});
SCR.stats=()=>{const r=V,s=r.stats;return {html:`<div class="panel"><table class="kv"><tbody><tr><th>Eng katta boylik</th><td>${full(s.best)}</td></tr><tr><th>Jami daromad</th><td>${full(s.earned)}</td></tr><tr><th>Bitimlar</th><td>${r.deals}</td></tr><tr><th>Transferlar</th><td>${s.sold}</td></tr><tr><th>O‘ynalgan haftalar</th><td>${s.weeks}</td></tr><tr><th>Mijozlar urgan gollar</th><td>${s.goals}</td></tr><tr><th>Nafaqa</th><td>${r.retired} marta</td></tr></tbody></table></div>
 <div class="sect">Shon-shuhrat zali</div><div class="tw"><table class="tb"><thead><tr><th>#</th><th class="l">Boylik</th><th>Mavsum</th><th>Bitim</th></tr></thead><tbody>${s.hof.map(h=>`<tr><td>${h.n}</td><td class="l">${full(h.worth)}</td><td>${h.seasons}</td><td>${h.deals}</td></tr>`).join('')||'<tr><td colspan="4" class="mut">Hali bo‘sh</td></tr>'}</tbody></table></div>
 <p class="legend">O‘yin shu telefonda avtomatik saqlanadi, internet shart emas.</p><button class="link" onclick="ask('Barcha progress o‘chadi. Boshidan boshlaysizmi?',()=>{call('ag_reset');home()})">O‘yinni boshidan boshlash</button>`,bar:[['Orqaga',back,'']]}};

// ---------- start
V=gameApi('ag');NAV.push({scr:'home'});draw();
