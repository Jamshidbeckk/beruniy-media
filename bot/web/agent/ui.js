// ---- Futbol agenti 2.0 (agentlik boshqaruvi)
let AG=null,AGT='ofis',AGN=null;
const fm=n=>{n=Math.round(n||0);const a=Math.abs(n),s=a>=1e6?(a/1e6).toFixed(1).replace('.0','')+'M':a>=1e4?Math.round(a/1e3)+'K':a>=1e3?(a/1e3).toFixed(1).replace('.0','')+'K':a;return (n<0?'-':'')+'$'+s};
const agMood=h=>h>=65?'😃':h>=45?'🙂':h>=30?'😐':'😠';
function agStars(n){return '★'.repeat(n)+'<i>'+'★'.repeat(5-n)+'</i>'}
function agToast(t){const e=document.createElement('div');e.className='agtoast';e.textContent=t;document.body.appendChild(e);setTimeout(()=>e.remove(),2800)}
async function agentView(){const r=await api('ag');agSet(r);agDraw()}
function agSet(r){AG=r;if(r.ach&&r.ach.length){hap('success');flash('rgba(255,215,94,.6)');r.ach.forEach((x,i)=>setTimeout(()=>agToast(x),i*1600))}}
async function agDo(a,b){const r=await api(a,b||{});if(r.error){alertMsg(r.error);return null}agSet(r);return r}
function agDraw(){const r=AG;if(!$('fx'))return;const nx=r.access<10?r.leagues[r.access].need:100,pv=r.access<10?r.leagues[r.access-1].need:0,pr=Math.min(100,Math.round((r.rep-pv)/Math.max(1,nx-pv)*100));
 const nin=r.inbox.length,nw=r.clients.filter(c=>c.want).length;
 fx(`<div class="panel agh"><div class="agt"><span>💼</span><div><div style="font:italic 400 28px Anton;line-height:1">AGENTLIGIM</div><small>${esc(r.title)} · ${r.season}-mavsum, ${r.wk}/${r.weeks}-hafta</small></div><b>${fm(r.cash)}<small>hisobda</small></b></div>
 <div class="agbar"><i style="width:${pr}%"></i></div><div class="bal" style="margin-top:6px">Obro‘ ${r.rep}/100 · ${r.leagues.filter(l=>l.open).map(l=>l.flag).join('')} ligalar ochiq${r.access<10?` · keyingisi: ${r.leagues[r.access].flag} (${nx})`:''}</div>
 <div class="agflow"><span>📥 ${fm(r.income)}<small>haftalik daromad</small></span><span>📤 ${fm(r.cost)}<small>ofis xarajati</small></span><span>💎 ${fm(r.worth)}<small>boylik</small></span></div>
 <button class="agnext" onclick="agNext()"><b>▶ KEYINGI HAFTA</b><small>${r.season}-mavsum · ${r.wk}/${r.weeks}-hafta</small></button></div>
 <div class="agtabs t5">${[['ofis','🏢','Ofis',nin],['mij','👥','Mijozlar',nw],['sk','🔎','Skaut',0],['biz','💎','Biznes',0],['top','📊','Statistika',0]].map(t=>`<button class="${AGT===t[0]?'on':''}" onclick="AGT='${t[0]}';agDraw()">${t[1]}<br>${t[2]}${t[3]?`<em>${t[3]}</em>`:''}</button>`).join('')}</div><div id="agb"></div>`);
 ({ofis:agOfis,mij:agMij,sk:agSk,biz:agBiz,top:agTop})[AGT]()}
async function agNext(){const b=document.querySelector('.agnext');if(b)b.disabled=true;tap();const r=await agDo('ag_next');if(!r){agDraw();return}
 const ev=(r.events||[]).filter(e=>!e.startsWith('🔎'));if(ev.length){sheet(`<div class="agneg"><div style="font:italic 400 30px Anton">${r.wk===1?`${r.season-1}-MAVSUM YAKUNI`:'HAFTA NATIJALARI'}</div><div class="bal" style="margin:2px 0 10px">Daromad ${fm(r.last&&r.last.inc)} · xarajat ${fm(r.last&&r.last.cost)}</div>
  <div class="aglog" style="text-align:left">${ev.map(e=>`<div><i>${esc(e.split(' ')[0])}</i><span>${esc(e.slice(e.indexOf(' ')+1))}</span></div>`).join('')}</div><button class="btn" onclick="closeSheet()">Davom etish</button></div>`)}
 else agToast(`▶ ${r.wk}-hafta · +${fm(r.last&&r.last.inc)}`);agDraw()}
// ---- Ofis: inbox + log
function agOfis(){const r=AG;let h='';const want=r.clients.filter(c=>c.want);
 if(want.length)h+=want.map(c=>`<button class="agalert" onclick="AGT='mij';agDraw()">😠 <b>${esc(c.name)}</b> ${c.want==='money'?'ko‘proq maosh':'kattaroq klub'} xohlaydi — ${c.want_left} hafta qoldi</button>`).join('');
 h+=`<div class="sec" style="font-size:18px">📬 Xabarlar <span class="bal">${r.inbox.length}</span></div>`;
 if(!r.inbox.length)h+=`<div class="panel bal" style="line-height:1.5">Hozircha takliflar yo‘q. «Keyingi hafta»ni bosing yoki «Mijozlar» bo‘limida klublarga o‘zingiz qo‘ng‘iroq qiling.</div>`;
 for(const o of r.inbox){if(o.type==='offer'){const c=o.clubd;h+=`<div class="agc agoff"><div class="agrow"><span class="agfl">${c.flag}</span><div style="flex:1;min-width:0"><div class="agn">${esc(c.name)}${o.renew?' <small class="tag">uzaytirish</small>':''}</div><div class="bal">${esc(o.player.name)} (${o.player.ovr}) uchun · ${o.left<=0?'oxirgi hafta':o.left+' hafta amal qiladi'}</div></div><b class="agbig">${fm(o.sal)}<small>/hafta</small></b></div>
  <div class="agchips"><span>${o.yrs} yil</span>${o.fee?`<span>transfer ${fm(o.fee)}</span>`:''}<span>sizga ${fm(o.afee)} + ${fm(o.sal*.1)}/hafta</span><span>${agMood(o.mood)} futbolchi</span>${o.bribe?'<span class="bad">🤫 yashirin taklif</span>':''}</div>
  <button class="agof" onclick="agOpen('${o.id}')"><span>Muzokara qilish</span><em>→</em></button></div>`}
 else if(o.type==='sponsor')h+=`<div class="agc agsp"><div class="agrow"><span class="agfl">🤝</span><div style="flex:1;min-width:0"><div class="agn">«${esc(o.brand)}»</div><div class="bal">${esc(o.player.name)}ga homiylik · ${o.weeks} hafta</div></div><b class="agbig">${fm(o.weekly)}<small>/hafta</small></b></div>
  <div class="bal" style="margin:6px 0">Sizning ulushingiz: <b style="color:#7dff9a">+${fm(o.weekly*.1)}/hafta</b> · futbolchi xursand bo‘ladi</div><div class="agbtn"><button onclick="agSp('${o.id}',1)">✅ Qabul</button><button class="hard" onclick="agSp('${o.id}',0)">Rad etish</button></div></div>`}
 h+=`<div class="sec" style="font-size:18px">📰 Yangiliklar</div><div class="panel aglog">${r.log.map(l=>`<div><i>${esc(l.i)}</i><span>${esc(l.t)}<small>${esc(l.w)}</small></span></div>`).join('')}</div>`;
 $('agb').innerHTML=h}
async function agSp(oid,yes){const r=await agDo('ag_sponsor',{oid,yes:yes?1:0});if(r){if(yes){hap('success');flash('rgba(125,255,154,.45)')}agToast(r.msg);agDraw()}}
// ---- Mijozlar
function agPCard(c,act,extra,below){const cl=c.club;return `<div class="agc${c.want?' inj':''}"><div class="agp"><div class="ago"><b>${c.ovr}</b><small>${c.pos}</small></div><div style="flex:1;min-width:0"><div class="agn">${esc(c.name)}</div><div class="ags">${agStars(c.stars)} <span>${c.age} yosh</span></div>
 <div class="bal">${cl?`${cl.flag} ${esc(cl.name)}`:'🆓 Erkin agent (klubsiz)'}</div>${extra||''}</div>${act||''}</div>${below||''}</div>`}
function agMij(){const r=AG;let h=`<div class="sec" style="font-size:18px">Mijozlarim <span class="bal">${r.clients.length}/${r.slots}</span></div>`;
 if(!r.clients.length)h+=`<div class="panel bal">Mijoz yo‘q. «Skaut» bo‘limidan iqtidor toping.</div>`;
 for(const c of r.clients){h+=agPCard(c,'','',`
  <div class="agstat"><span>${c.club?fm(c.sal)+'<small>maosh/hafta</small>':'—<small>maosh yo‘q</small>'}</span><span>${c.club?Math.ceil(c.left/20*10)/10+' yil<small>'+c.left+' hafta</small>':'—<small>shartnoma</small>'}</span><span>${c.form?c.form.toFixed(1):'—'}<small>forma</small></span><span>${agMood(c.happy)} ${c.happy}<small>kayfiyat</small></span></div>
  <div class="bal" style="margin:2px 0 4px">⚽ ${c.goals} gol, ${c.apps} o‘yin · qiymati ${fm(c.value)} · bozor maoshi ${fm(c.fair)}${c.sp?` · 🤝 ${esc(c.sp.brand)} ${fm(c.sp.weekly)}/hafta`:''}</div>
  ${c.want?`<div class="agi">😠 ${c.want==='money'?'Ko‘proq maosh xohlaydi':'Kattaroq klubga o‘tmoqchi'} — ${c.want_left} hafta qoldi, aks holda raqib agentlikka ketadi!</div>`:''}
  <div class="agbtn"><button onclick="agPitchSheet('${c.id}')">📞 Klubga taklif<small>bu hafta ${r.pitches} ta qo‘ng‘iroq</small></button><button class="hard" onclick="agRaise('${c.id}')" ${c.club?'':'disabled style="opacity:.4;grid-column:auto"'}>💰 Maoshni oshirish<small>klub bilan gaplash</small></button></div>
  <button class="agrel" onclick="agRel('${c.id}')">Hamkorlikni tugatish</button>`)}
 $('agb').innerHTML=h}
function agPitchSheet(cid){const c=AG.clients.find(x=>x.id===cid);if(!c)return;
 sheet(`<div class="agneg"><div style="font:italic 400 28px Anton">KLUBGA QO‘NG‘IROQ</div><div class="bal" style="margin:4px 0 10px">${esc(c.name)} · ${c.pos} · reyting ${c.ovr}. Klub darajasi futbolchidan ancha yuqori bo‘lsa, rad etishi mumkin. Bu hafta ${AG.pitches} ta qo‘ng‘iroq qoldi.</div>
 ${AG.leagues.map(l=>`<div class="aglg${l.open?'':' lock'}"><div class="aglgh">${l.flag} ${esc(l.name)}${l.open?'':` <small>🔒 obro‘ ${l.need}</small>`}</div>${l.open?`<div class="agcl">${l.clubs.map(k=>`<button onclick="agPitch('${cid}','${k.id}')" class="${k.lvl>c.ovr+6?'hi':k.lvl<c.ovr-8?'lo':''}${c.club&&c.club.id===k.id?' cur':''}" ${c.club&&c.club.id===k.id?'disabled':''}><b>${k.lvl}</b>${esc(k.name)}</button>`).join('')}</div>`:''}</div>`).join('')}
 <button class="btn ghostb" style="margin-top:10px" onclick="closeSheet()">Yopish</button></div>`)}
async function agPitch(cid,club){const r=await agDo('ag_pitch',{cid,club});if(!r)return;if(r.pitched){hap('success');closeSheet();agDraw();agOpen(r.oid)}else{hap('error');agToast(r.msg);agPitchSheet(cid)}}
async function agRaise(cid){const r=await agDo('ag_raise',{cid});if(r){agToast(r.msg);agDraw()}}
function agRel(cid){const go=async()=>{const r=await agDo('ag_release',{cid});if(r){agToast(r.msg);agDraw()}};const t='Bu futbolchi bilan hamkorlikni tugatasizmi? Uning maoshidan ulush olmay qolasiz.';try{tg.showConfirm(t,ok=>{if(ok)go()})}catch(e){if(confirm(t))go()}}
// ---- negotiation
function agOpen(oid){const o=AG.inbox.find(x=>x.id===oid);if(!o)return;AGN={o};agNeg()}
function agNeg(say,kind){const o=AGN.o,c=o.clubd;
 sheet(`<div class="agneg"><div class="agclub">${c.flag}<b>${esc(c.name)}</b><small>${esc(c.league)} · klub darajasi ${c.lvl} · ${esc(o.player.name)} (${o.player.ovr})</small></div>
 <div class="agbub ${kind||''}" id="agbub">${esc(say||(o.renew?'Shartnomani uzaytirmoqchimiz. Shartlarimiz:':'Salom, agent! Futbolchingiz bizga yoqdi. Shartlarimiz:'))}</div>
 <div class="agamt"><small>Futbolchi maoshi</small><b>${fm(o.sal)}<i>/hafta</i></b><span>${o.yrs} yillik shartnoma${o.fee?` · transfer ${fm(o.fee)}`:''}</span>
 <span>Sizga: <em>${fm(o.afee)}</em> bir martalik + <em>${fm(o.sal*.1)}/hafta</em></span>${o.sal>o.start?`<span class="up">Boshlang‘ich taklifdan +${Math.round((o.sal/o.start-1)*100)}%</span>`:''}</div>
 <div class="agmood">${agMood(o.mood)} <b>${esc(o.player.name)}</b>: ${o.mood>=60?'«Zo‘r taklif, roziman!»':o.mood>=40?'«Yomon emas…»':o.mood>=30?'«Unchalik yoqmayapti.»':'«Bunga rozi bo‘lmayman!»'}${o.player.sal?` <small>hozir ${fm(o.player.sal)}</small>`:''}</div>
 <div class="bal" style="text-align:center;margin:4px 0 8px">Ko‘proq so‘ra — lekin klub ketib qolishi mumkin!${o.round?` · ${o.round}/3 raund`:''}</div>
 <div class="agpct">${AG.pct.map(p=>`<button onclick="agAct('counter',${p})">+${p}%<small>${fm(o.sal*(1+p/100))}</small></button>`).join('')}</div>
 <button class="btn" onclick="agAct('accept')">✅ Qabul qilish</button>
 ${o.bribe?`<div class="agbribe">🤫 Klub direktori yashirincha <b>${fm(o.bribe)}</b> «sovg‘a» taklif qilyapti — agar maoshni 10% kamroq qilib hoziroq imzolasangiz. Futbolchi norozi bo‘ladi, gazetalar bilib qolsa — obro‘ va jarima!<button onclick="agAct('bribe')">Pulni olish</button></div>`:''}
 <button class="btn ghostb" onclick="agAct('reject')">❌ Rad etish</button></div>`)}
async function agAct(act,pct){const o=AGN.o;tap();const bub=$('agbub');bub.className='agbub think';bub.innerHTML='<i></i><i></i><i></i>';document.querySelectorAll('.agneg button').forEach(x=>x.disabled=true);
 const [r]=await Promise.all([api('ag_offer',{oid:o.id,act,pct}),new Promise(z=>setTimeout(z,act==='reject'?200:900+Math.random()*700))]);
 if(r.error){closeSheet();alertMsg(r.error);return}agSet(r);
 if(r.result==='counter'){hap('warning');AGN.o=r.inbox.find(x=>x.id===o.id)||o;agNeg(r.say,'cnt');return}
 if(r.result==='player_no'){hap('error');AGN.o=r.inbox.find(x=>x.id===o.id)||o;agNeg(r.say+' Maoshni ko‘taring yoki rad eting.','cnt');return}
 if(r.result==='deal'){hap('success');flash('rgba(125,255,154,.55)');sheet(`<div class="agneg done"><div class="ic">${r.bribe?'🤫':'🤝'}</div><h2>BITIM!</h2><p>${esc(r.say)}</p>
  <div class="agamt"><small>${esc(o.player.name)} → ${esc(o.clubd.name)}</small><b>${fm(r.afee)}</b><span>bir martalik agent haqi${r.bribe?` + ${fm(r.bribe)} yashirin`:''}</span><span>va har hafta <em>+${fm(r.weekly)}</em></span>${r.up>0?`<span class="up">Muzokarada +${r.up}% ko‘proq olding!</span>`:''}</div>
  <button class="btn" onclick="closeSheet()">Zo‘r!</button></div>`);agDraw();return}
 if(r.result==='walk'){hap('error');sheet(`<div class="agneg done"><div class="ic">🚪</div><h2>KLUB KETDI</h2><p>${esc(r.say)}</p><button class="btn ghostb" onclick="closeSheet()">Yopish</button></div>`);agDraw();return}
 closeSheet();agDraw()}
// ---- Skaut
function agSk(){const r=AG;let h=`<div class="sec" style="font-size:18px">🔎 Yosh iqtidorlar</div><div class="bal" style="margin:-4px 0 8px">Skaut hisoboti har 4 haftada yangilanadi. Salohiyat (★) qancha yuqori bo‘lsa, shuncha o‘sadi.</div>`;
 const sign=p=>`<button class="agsign" onclick="agSign('${p.id}')" ${r.rep<p.req?'disabled':''}>${r.rep<p.req?'🔒 obro‘ '+p.req:'Imzolash'}<small>${p.cost?fm(p.cost):'bepul'}</small></button>`;
 h+=r.scout.map(p=>agPCard(p,sign(p),p.acad?'<div class="bal" style="color:#ffd34d">🎓 akademiya</div>':'')).join('')||'<div class="panel bal">Ro‘yxat bo‘sh.</div>';
 h+=`<button class="btn ghostb" onclick="agScout()">🔄 Hoziroq yangi hisobot · ${fm(r.rescout)}</button>`;
 if(r.rivals.length)h+=`<div class="sec" style="font-size:18px">🦊 Raqiblarning norozi mijozlari</div><div class="bal" style="margin:-4px 0 8px">Boshqa agentliklardan ketmoqchi bo‘lgan tajribali futbolchilar.</div>`+r.rivals.map(p=>agPCard(p,sign(p),`<div class="bal">«${esc(p.rival)}» mijozi · ${fm(p.sal)}/hafta</div>`)).join('');
 $('agb').innerHTML=h}
async function agSign(id){const r=await agDo('ag_sign',{id});if(r){hap('success');flash('rgba(255,215,94,.5)');agToast(r.msg);agDraw()}}
async function agScout(){const r=await agDo('ag_scout');if(r){tap();agToast(r.msg);agDraw()}}
// ---- Biznes
function agBiz(){const r=AG;let h=`<div class="sec" style="font-size:18px">🏢 Agentlik xodimlari</div>`;
 h+=r.staff.map(s=>`<div class="sitem"><i>${s.icon}</i><div>${esc(s.name)} <span style="color:var(--gold)">${s.lv?s.lv+'-daraja':'yo‘q'}</span><small>${esc(s.what)}${s.k==='office'?` · ${r.slots} ta joy`:''}</small></div>${s.price?`<button onclick="agUp('${s.k}')">${fm(s.price)}</button>`:'<span class="bal">MAX</span>'}</div>`).join('');
 h+=`<div class="bal" style="margin:2px 0 10px">Haftalik xarajat: ${fm(r.cost)} (ijara va maoshlar)</div><div class="sec" style="font-size:18px">💎 Hashamat</div>`;
 h+=r.lux.map(l=>`<div class="sitem"><i>${l.icon}</i><div>${esc(l.name)}<small>${l.own?'sizniki ✔':'boylik va obro‘ uchun'}</small></div>${l.own?'<span class="bal">✔</span>':`<button onclick="agBuy('${l.id}')">${fm(l.price)}</button>`}</div>`).join('');
 const p=Math.min(100,Math.round(r.worth/r.retire_at*100));
 h+=`<div class="panel" style="margin-top:12px"><div style="font:italic 400 24px Anton">🏖 NAFAQAGA CHIQISH</div><p class="lead" style="margin:4px 0 8px">Boyligingiz ${fm(r.retire_at)} ga yetganda nafaqaga chiqib, yangi karyerani kattaroq boshlang‘ich pul bilan boshlaysiz.${r.retired?` Siz ${r.retired} marta nafaqaga chiqqansiz.`:''}</p>
 <div class="agbar"><i style="width:${p}%"></i></div><div class="bal" style="margin:6px 0 10px">${fm(r.worth)} / ${fm(r.retire_at)}</div><button class="btn" ${p<100?'disabled':''} onclick="agRetire()">Nafaqaga chiqish</button></div>`;
 $('agb').innerHTML=h}
async function agUp(k){const r=await agDo('ag_up',{k});if(r){hap('success');agToast(r.msg);agDraw()}}
async function agBuy(id){const r=await agDo('ag_buy',{id});if(r){hap('success');flash('rgba(255,215,94,.6)');agToast(r.msg);agDraw()}}
function agRetire(){const go=async()=>{const r=await agDo('ag_retire');if(r){flash('rgba(255,215,94,.8)');alertMsg(r.msg);AGT='ofis';agDraw()}};const t='Nafaqaga chiqasizmi? Agentlik yangidan boshlanadi.';try{tg.showConfirm(t,ok=>{if(ok)go()})}catch(e){if(confirm(t))go()}}
// ---- Statistika
function agTop(){const r=AG,st=r.stats;$('agb').innerHTML=`<div class="sec" style="font-size:18px">📊 Karyeram</div><div class="panel"><div class="agstat" style="grid-template-columns:repeat(2,1fr)">
 <span>${fm(st.best)}<small>eng katta boylik</small></span><span>${fm(st.earned)}<small>jami daromad</small></span><span>${r.deals}<small>bitimlar</small></span><span>${st.sold}<small>transferlar</small></span>
 <span>${st.weeks}<small>o‘ynalgan hafta</small></span><span>${st.goals}<small>mijozlar goli</small></span></div></div>
 <div class="sec" style="font-size:18px">🏛 Shon-shuhrat zali</div><div class="panel">${st.hof.length?st.hof.map(h=>`<div class="rt"><b>${h.n}</b><span>${fm(h.worth)} · ${h.seasons} mavsum · ${h.deals} bitim</span></div>`).join(''):'<div class="bal">Hali nafaqaga chiqmagansiz. Boylik '+fm(r.retire_at)+' ga yetganda bu yerda nomingiz paydo bo‘ladi.</div>'}</div>
 <div class="panel bal" style="line-height:1.5">💾 O‘yin shu telefonda avtomatik saqlanadi. Internet shart emas.</div>
 <button class="btn ghostb" onclick="agReset()">🔄 O‘yinni boshidan boshlash</button>`}
function agReset(){if(confirm('Barcha progress o‘chadi. Boshidan boshlaysizmi?')){agSet(gameApi('ag_reset'));AGT='ofis';agDraw()}}
