// Futbol agenti — o'yin mantig'i (bot/agency.py bilan bir xil qoidalar, telefonda ishlaydi)
'use strict';
const SEASON_WEEKS=20,COMM=0.10,START_CASH=30000,RETIRE_AT=50_000_000;
const LEAGUES=[
 ['uz','O‘zbekiston','🇺🇿',1,['Oltin Burgut','Registon Arslonlari','Amudaryo Sherlari','Chorvoq FC']],
 ['ru','Rossiya','🇷🇺',2,['Volga Bo‘rilari','Neva Yelkani','Ural Temirchilari','Sibir Ayiqlari']],
 ['tr','Turkiya','🇹🇷',3,['Bosfor Yulduzlari','Anadolu Burgutlari','Egey To‘lqini','Kapadokya FC']],
 ['pt','Portugaliya','🇵🇹',4,['Dengiz Ritsarlari','Atlantika FC','Douro Qayiqchilari','Algarve Quyoshi']],
 ['nl','Niderlandiya','🇳🇱',5,['Shimol Bo‘roni','Kanal Yulduzi','Lola Bog‘i FC','Tegirmon FC']],
 ['fr','Fransiya','🇫🇷',6,['Sena Qirollari','Provans Lochinlari','Bretan Dengizchilari','Alp Burgutlari']],
 ['it','Italiya','🇮🇹',7,['Rim Gladiatorlari','Toskana Arslonlari','Vezuviy FC','Laguna Ritsarlari']],
 ['de','Germaniya','🇩🇪',8,['Reyn Burgutlari','Qora O‘rmon FC','Ruhr Konchilari','Elba Ritsarlari']],
 ['es','Ispaniya','🇪🇸',9,['Qizil Qal’a FC','Janub Buqalari','Oltin Qirg‘oq','Tog‘ Ritsarlari']],
 ['en','Angliya','🇬🇧',10,['Temza Qirollari','Shimol Sherlari','Port Dengizchilari','Ko‘mir Konchilari']],
];
const CLUBS={};
for(const [lg,ln,fl,t,cs] of LEAGUES)cs.forEach((c,i)=>{CLUBS[lg+i]={id:lg+i,name:c,lg,league:ln,flag:fl,tier:t,lvl:54+t*3+[4,1,-1,-4][i]}});
const CLUBL=Object.values(CLUBS);
const FIRST=['Aziz','Bobur','Doniyor','Elyor','Farhod','G‘ayrat','Husan','Ilhom','Jahongir','Kamron','Lochin','Mirjalol','Nodir','Ravshan','Sherzod','Temur','Umid','Xurshid','Yusuf','Zafar','Javlon','Behruz','Sanjar','Asilbek','Diyorbek','Islom','Muhammadali','Sardorbek','Abdulaziz','Ulug‘bek','Shahzod','Otabek','Firdavs','Akmal'];
const LAST=['Karimov','Toshev','Rahimov','Qodirov','Ergashev','Yo‘ldoshev','Nazarov','Sobirov','Ismoilov','Xolmatov','Mamatqulov','Rustamov','Jo‘rayev','Saidov','Abdullayev','Normatov','Haydarov','To‘xtayev','Ortiqov','Valiyev'];
const POS=['GK','CB','CB','LB','RB','CDM','CM','CM','CAM','LW','RW','ST','ST'];
const ATT={ST:.35,LW:.22,RW:.22,CAM:.18,CM:.08,CDM:.04};
const BRANDS=['Shamol Sport','Lochin Krossovka','Bahor Sharbat','Nur Telekom','Tezkor Taksi','Oltin Vaqt Soatlari','Samo Avia','Ipak Bank','Quvvat Energetik','Kosmo O‘yinlar'];
const RIVALS=['Qora Mushuk Agentligi','Oltin Qo‘l Menejment','Shark Sport Group','Tulki & Hamkorlar'];
const STAFF={office:['Ofis','🏢','mijozlar uchun joy',[60e3,250e3,1e6,4e6]],scout:['Skaut','🔎','kuchliroq iqtidorlar',[40e3,180e3,700e3,3e6]],
 coach:['Murabbiy','🏋️','futbolchilar tezroq o‘sadi',[50e3,200e3,800e3,3e6]],cm:['Tijorat menejeri','🤝','ko‘proq va kattaroq homiylar',[45e3,190e3,750e3,3e6]],
 academy:['Akademiya','🎓','har mavsum bepul iqtidor',[300e3,1.5e6,6e6]]};
const SLOTS=[3,5,8,12,16],RENT=[150,1200,4000,12000,30000];
const LUX=[['watch','⌚','Shveytsariya soati',25e3],['car','🏎','Sport mashina',250e3],['flat','🏙','Toshkentda penthaus',1.2e6],['yacht','🛥','Yaxta',8e6],['villa','🏝','Dengiz bo‘yida villa',15e6],['jet','🛩','Shaxsiy samolyot',35e6]];
const MILESTONES=[[250e3,'Chorak million'],[1e6,'Millioner'],[5e6,'Katta o‘yinchi'],[20e6,'Magnat'],[RETIRE_AT,'Afsonaviy boylik']];
const TITLES=[[0,'Yangi agent'],[10,'Mahalliy agent'],[20,'Shahar agenti'],[35,'Milliy agent'],[50,'Mashhur agent'],[65,'Xalqaro agent'],[80,'Super agent'],[92,'Afsonaviy agent']];
const SAY={yes:['Kelishdik! Qo‘l berib ko‘rishamiz 🤝','Mayli, shartlaringizga roziman!','Bu futbolchi bizga juda kerak — imzolaymiz!'],
 counter:['Qimmat… Lekin mana yangi taklifimiz:','Hmm. Biroz ko‘taramiz, ammo boshqa ko‘tarmaymiz:','Prezident bilan gaplashdim. Taklifimiz:'],
 walk:['Yo‘q, bu juda qimmat. Boshqa futbolchi qidiramiz.','Muzokara tugadi. Xayr!','Bu narxga butun jamoani olsa bo‘ladi 😤']};

// ---- random helpers (Python random bilan bir xil ma'noda)
const rnd=Math.random,randint=(a,b)=>a+Math.floor(rnd()*(b-a+1)),uniform=(a,b)=>a+rnd()*(b-a),choice=a=>a[Math.floor(rnd()*a.length)];
const gauss=(m,s)=>m+s*Math.sqrt(-2*Math.log(1-rnd()))*Math.cos(2*Math.PI*rnd());
const uid=()=>Math.random().toString(16).slice(2,8);
const I=Math.trunc,clamp=(v,a,b)=>Math.max(a,Math.min(b,v));

// ---- formulas
const fair=ovr=>I(1500*1.12**(ovr-50));
function value(p){const f=p.age<=20?1.3:p.age<=23?1.15:p.age<=28?1:p.age<=31?.7:.4;return I(50000*1.16**(p.ovr-50)*f*(1+Math.max(0,p.pot-p.ovr)/40))}
const stars=pot=>clamp(Math.round((pot-60)/7),1,5);
const access=rep=>I(clamp(1+Math.floor(rep/9),1,10));
const title=rep=>TITLES.filter(t=>rep>=t[0]).pop()[1];
const W=s=>s.season*SEASON_WEEKS+s.wk;
const yr=s=>2025+s.season;
const POSN={GK:'darvozabon',CB:'markaziy himoyachi',LB:'chap himoyachi',RB:'o‘ng himoyachi',CDM:'tayanch yarim himoyachi',CM:'yarim himoyachi',CAM:'hujumkor yarim himoyachi',LW:'chap qanot hujumchisi',RW:'o‘ng qanot hujumchisi',ST:'hujumchi'};
const r1=x=>Math.round(x*10)/10;
function closeSeg(s,p,clubName){p.hist=p.hist||[];if(!(p.sa||p.sf))return;
 p.hist.push({y:yr(s),club:clubName||'Klubsiz',fee:p.sf||0,apps:p.sa||0,avg:p.sn?r1(p.ss/p.sn):null});p.sa=p.ss=p.sn=p.sf=0}
const REPORT=['','Salohiyati cheklangan, lekin mehnatkash va intizomli.','O‘rta darajadagi klublar uchun ishonchli futbolchi bo‘la oladi.','Kuchli klublarda asosiy tarkibda o‘ynay oladi.','Milliy terma jamoa darajasiga chiqishi mumkin.','Kelajakda jahon darajasidagi yulduzga aylanishi mumkin.'];
function hashStr(t){let h=2166136261;for(const ch of t){h^=ch.charCodeAt(0);h=Math.imul(h,16777619)}return h>>>0}
function interested(s,p){const cur=clubOf(p),acc=access(s.rep);const out=[];
 for(const o of s.inbox)if(o.type==='offer'&&o.cid===p.id&&!o.renew){const c=CLUBS[o.club];if(!out.find(x=>x.name===c.name))out.push({name:c.name,flag:c.flag,league:c.league,offer:true})}
 const cs=CLUBL.filter(c=>c.tier<=Math.min(10,acc+1)&&c.lvl>=p.ovr-5&&c.lvl<=p.ovr+3&&(!cur||c.id!==cur.id)&&!out.find(x=>x.name===c.name));
 let h=hashStr(p.id+':'+W(s));while(out.length<3&&cs.length){const i=h%cs.length;const c=cs.splice(i,1)[0];out.push({name:c.name,flag:c.flag,league:c.league,offer:false});h=Math.floor(h/7)+13}
 return out}
function cand(s,pri,h,b,p){if(!s._cand||pri>s._cand.pri)s._cand={pri,h,b,pid:p?p.id:null,face:p?p.id:null}}
function publish(s,c,wk,y){s.papers=s.papers||[];s.papers.unshift({id:uid(),y:y||yr(s),wk:wk||s.wk,h:c.h,b:c.b,face:c.face,season:s.season});s.papers.length=Math.min(s.papers.length,15);s.fresh=s.papers[0].id}
const clubOf=p=>CLUBS[p.club||''];
function money(n){n=Math.round(n||0);const a=Math.abs(n);const s=a>=1e6?(a/1e6).toFixed(1).replace('.0','')+'M':a>=1e4?Math.round(a/1e3)+'K':a>=1e3?(a/1e3).toFixed(1).replace('.0','')+'K':String(a);return (n<0?'-':'')+'$'+s}

function newPlayer(lo,hi,age,potBonus=0){const ovr=randint(lo,hi);age=age||randint(16,20);const pot=Math.min(95,ovr+randint(4,16)+potBonus+Math.max(0,20-age)*2);
 return {id:uid(),name:choice(FIRST)+' '+choice(LAST),pos:choice(POS),age,ovr,pot,club:null,sal:0,left:0,happy:70,form:0,goals:0,apps:0,want:null,sp:null}}
function placeAtClub(p,tierMax=1){const cs=CLUBL.filter(c=>c.tier<=tierMax).sort((a,b)=>Math.abs(a.lvl-p.ovr-4)-Math.abs(b.lvl-p.ovr-4));
 const c=cs[randint(0,Math.min(2,cs.length-1))];Object.assign(p,{club:c.id,sal:I(fair(p.ovr)*uniform(.8,1)),left:SEASON_WEEKS*randint(1,2)});return p}

// ---- state
function note(s,i,t){s.log.unshift({i,t,w:`${s.season}-mavsum, ${s.wk}-hafta`});s.log.length=Math.min(s.log.length,30)}
function newState(bonus=1){const s={v:2,cash:START_CASH*bonus,rep:5,season:1,wk:1,lv:{office:0,scout:0,coach:0,cm:0,academy:0},lux:[],clients:[],scout:[],rivals:[],inbox:[],log:[],ms:[],
 earned:0,deals:0,retired:0,bribes:[],pitches:0,scout_at:0,best:0,weeks:0,goals:0,sold:0};
 const first=placeAtClub(newPlayer(54,57,18,6));first.report={y:2026,t:REPORT[stars(first.pot)]};s.clients.push(first);
 note(s,'💡','Maslahat: «Keyingi hafta» tugmasi vaqtni oldinga suradi. Mijozlaringizni kattaroq klublarga joylang — maosh qancha katta bo‘lsa, ulushingiz shuncha ko‘p.');
 note(s,'👋',`Agentligingiz ochildi! Birinchi mijozingiz — ${first.name} (${first.ovr}). Har hafta uning maoshidan 10% sizniki.`);
 s.log.reverse();refreshScout(s);return s}
const worth=s=>s.cash+LUX.filter(l=>s.lux.includes(l[0])).reduce((a,l)=>a+l[3],0);
const slots=s=>SLOTS[s.lv.office];
const weeklyCost=s=>RENT[s.lv.office]+['scout','coach','cm','academy'].reduce((a,k)=>a+350*s.lv[k]**2,0);
const income=s=>s.clients.reduce((a,p)=>a+I(p.sal*COMM)+(p.sp?I(p.sp.weekly*COMM):0),0);

function refreshScout(s){const sl=s.lv.scout;s.scout=[];
 for(let i=0;i<3+sl;i++){const p=placeAtClub(newPlayer(49+sl*2,57+sl*3,0,sl*2),1+Math.floor(sl/2));p.cost=Math.max(1000,I(value(p)*.02));p.req=Math.max(0,(p.pot-78)*2);s.scout.push(p)}
 s.rivals=[];const acc=access(s.rep);
 for(let i=0;i<2;i++){const p=newPlayer(62,66+acc*2,randint(21,29));let cs=CLUBL.filter(c=>c.tier<=acc&&Math.abs(c.lvl-p.ovr)<=6);if(!cs.length)cs=CLUBL.slice(0,4);
  const c=choice(cs);Object.assign(p,{club:c.id,sal:I(fair(p.ovr)*uniform(.7,.9)),left:SEASON_WEEKS*randint(1,3),happy:30});p.cost=I(value(p)*.03);p.req=Math.max(0,(p.ovr-60)*2);p.rival=choice(RIVALS);s.rivals.push(p)}
 s.scout_at=W(s)}

// ---- offers
function mkOffer(s,p,club,renew=false,pitched=false){const f=fair(p.ovr)*(1+(club.lvl-p.ovr)/60);const sal=I(f*uniform(.82,1.05)*(pitched?1.1:1));
 const o={id:uid(),type:'offer',cid:p.id,club:club.id,sal,start:sal,max:I(sal*uniform(1.08,1.38)*(1+s.rep/400)),yrs:p.age<30?randint(2,4):randint(1,2),
  exp:W(s)+2,round:0,renew,fee:(renew||!p.club)?0:I(value(p)*uniform(.85,1.25))};
 o.afee=I(Math.max(o.fee*.08,sal*3));if(!renew&&rnd()<.15&&s.rep>=8)o.bribe=I(sal*uniform(4,8));return o}
function mood(p,club,sal){let h=55+(sal/Math.max(1,fair(p.ovr))-1)*70;const gap=club.lvl-p.ovr;h+=Math.min(gap,5)*3-Math.max(0,gap-6)*5;
 const cur=clubOf(p);if(cur&&cur.id!==club.id)h+=(club.lvl-cur.lvl)*1.5;return I(clamp(h,0,100))}
function genOffers(s,p){const acc=access(s.rep),cur=clubOf(p);if(s.inbox.filter(o=>o.cid===p.id&&o.type==='offer').length>=2)return;
 const ch=.13+Math.max(0,p.form-6.3)*.12+(cur?0:.25)+(p.want==='club'?.15:0);if(rnd()>ch)return;
 const cs=CLUBL.filter(c=>c.tier<=acc&&p.ovr-10<=c.lvl&&c.lvl<=p.ovr+4&&(!cur||c.id!==cur.id)).sort((a,b)=>b.lvl-a.lvl);if(!cs.length)return;
 const club=cs[Math.min(cs.length-1,Math.floor(rnd()**2*cs.length))];const no=mkOffer(s,p,club);s.inbox.unshift(no);
 cand(s,2,`${club.name} ${p.name}ni olmoqchi`,`${club.league} klubi ${club.name} ${p.age} yoshli ${POSN[p.pos]} ${p.name}ga jiddiy qiziqish bildirmoqda. Klub vakillari futbolchi agenti bilan bog‘lanib, haftasiga ${money(no.sal)} maosh va ${no.yrs} yillik shartnoma taklif qilgan. ${cur?cur.name+' futbolchini qo‘yib yuborishga tayyormi — hozircha noma’lum.':'Futbolchi hozir erkin agent, shuning uchun transfer to‘lovi talab qilinmaydi.'}`,p);note(s,'📨',`${club.flag} ${club.name} ${p.name}ga qiziqmoqda!`)}

// ---- the week
function playWeek(s){const ev=[];s.fresh=null;const pw=s.wk,py=yr(s);s.pitches=0;s.weeks=(s.weeks||0)+1;const coach=s.lv.coach;
 for(const p of [...s.clients]){const c=clubOf(p);
  if(c&&p.ovr>=c.lvl-7){let r=6.2+(p.ovr-c.lvl)/9+gauss(0,.75);r=Math.round(clamp(r,4,10)*10)/10;p.form=p.form?Math.round((p.form*.5+r*.5)*10)/10:r;p.apps++;p.sa=(p.sa||0)+1;p.ss=(p.ss||0)+r;p.sn=(p.sn||0)+1;p.ys=(p.ys||0)+r;p.yn=(p.yn||0)+1;
   if(rnd()<(ATT[p.pos]||.01)*(1+(r-6)/3)){p.goals++;s.goals=(s.goals||0)+1}
   if(r>=8.8){ev.push(`⭐ ${p.name} haftaning eng yaxshi o‘yinchisi bo‘ldi (${r})`);s.rep=Math.min(100,s.rep+.1);cand(s,1,`${p.name} maydonda hukmronlik qildi`,`${c.name} safida o‘ynayotgan ${p.age} yoshli ${POSN[p.pos]} ${p.name} hafta o‘yinida ${r} baho olib, haftaning eng yaxshi futbolchisi deb topildi. Mutaxassislar uning o‘sishini diqqat bilan kuzatmoqda — tez orada kattaroq klublar qiziqib qolishi ajablanarli emas.`,p)}}
  else p.form=Math.round(Math.max(0,p.form-.5)*10)/10;
  if(p.age<=24&&p.ovr<p.pot&&rnd()<.16+coach*.05+Math.max(0,p.form-6)*.04){p.ovr++;if(p.ovr%5===0)ev.push(`📈 ${p.name} reytingi ${p.ovr} ga yetdi`)}
  if(p.age>=31&&rnd()<.07+(p.age-31)*.03)p.ovr--;
  let t=c?62+(p.sal/Math.max(1,fair(p.ovr))-1)*60+(p.form?8:-22)-Math.max(0,p.ovr-6-c.lvl)*4:p.happy-10;if(p.sp)t+=6;
  p.happy=I(clamp(p.happy+(t-p.happy)*.25,0,100));
  if(p.want){if(W(s)>p.want_by){s.clients.splice(s.clients.indexOf(p),1);s.rep=Math.max(0,s.rep-3);ev.push(`💔 ${p.name} talabi bajarilmadi — u «${choice(RIVALS)}»ga o‘tib ketdi`);continue}}
  else if(p.happy<33&&c){p.want=p.sal<fair(p.ovr)*.9?'money':'club';p.want_by=W(s)+5;cand(s,3,`${p.name} noroziligini yashirmayapti`,p.want==='money'?`${c.name} futbolchisi ${p.name} jurnalistlarga hozirgi maoshi (${money(p.sal)}/hafta) uning darajasiga mos emasligini aytdi. Agenti 5 hafta ichida masalani hal qilmasa, futbolchi boshqa agentlikka o‘tishi mumkin.`:`${p.name} ${c.name}da o‘sish imkoniyati yo‘qligini ochiq aytdi va kattaroq klubga o‘tish istagini bildirdi. Agentiga 5 hafta muhlat berildi.`,p);ev.push(`😠 ${p.name}: `+(p.want==='money'?'«Menga ko‘proq maosh kerak!»':'«Men kattaroq klubda o‘ynashni xohlayman!»')+' — 5 hafta muhlat')}
  else if(p.happy<45&&rnd()<.04){s.clients.splice(s.clients.indexOf(p),1);const rv=choice(RIVALS);ev.push(`🦊 «${rv}» norozi ${p.name}ni o‘ziga og‘dirib oldi!`);cand(s,4,`${p.name} agentini almashtirdi`,`Uzoq davom etgan kelishmovchiliklardan so‘ng ${p.name} «${rv}» bilan shartnoma imzoladi. Bu agentligingiz uchun og‘ir yo‘qotish.`,p);continue}
  if(c){p.left--;if(p.left===4&&!s.inbox.some(o=>o.renew&&o.cid===p.id)){s.inbox.unshift(mkOffer(s,p,c,true));ev.push(`📝 ${c.name} ${p.name} bilan shartnomani uzaytirmoqchi`)}
   if(p.left<=0){ev.push(`📭 ${p.name}ning shartnomasi tugadi — endi u erkin agent`);Object.assign(p,{club:null,sal:0,form:0});if(p.want==='money')p.want=null}}
  const sp=p.sp;
  if(sp){sp.left--;if(sp.left<=0){p.sp=null;ev.push(`🔚 ${p.name}ning «${sp.brand}» homiylik shartnomasi tugadi`)}}
  else if(p.ovr>=58&&!s.inbox.some(o=>o.type==='sponsor'&&o.cid===p.id)&&rnd()<.03+.03*s.lv.cm+Math.max(0,p.form-7)*.03){
   const o={id:uid(),type:'sponsor',cid:p.id,brand:choice(BRANDS),weekly:I(fair(p.ovr)*uniform(.25,.6)*(1+.25*s.lv.cm)),weeks:SEASON_WEEKS,exp:W(s)+3};
   s.inbox.unshift(o);ev.push(`🤝 «${o.brand}» ${p.name}ga homiylik taklif qildi`)}
  genOffers(s,p)}
 const inc=income(s),cost=weeklyCost(s);s.cash+=inc-cost;s.earned+=inc;s.last={inc,cost};
 for(const b of [...s.bribes])if(W(s)>=b.at){s.bribes.splice(s.bribes.indexOf(b),1);
  if(b.caught){s.rep=Math.max(0,s.rep-15);s.cash-=b.amt*2;cand(s,6,'JANJAL: agentning yashirin kelishuvi fosh bo‘ldi',`Jurnalistik tekshiruv natijasida agentlik ${b.club} rahbariyatidan yashirin to‘lov olgani aniqlandi. Federatsiya agentlikka ${money(b.amt*2)} jarima soldi, agentlikning obro‘si jiddiy zarar ko‘rdi.`,null);ev.push(`📰 JANJAL! Gazetalar ${b.club} bilan yashirin kelishuvingizni fosh qildi. Obro‘ −15, jarima ${money(b.amt*2)}`)}}
 s.inbox=s.inbox.filter(o=>o.exp>=W(s));
 if(W(s)-(s.scout_at||0)>=4){refreshScout(s);ev.push('🔎 Skautlaringiz yangi hisobot tayyorladi')}
 s.wk++;if(s.wk>SEASON_WEEKS)ev.push(...seasonEnd(s));
 if(s._cand){publish(s,s._cand,pw,py);delete s._cand}
 for(const e of [...ev].reverse()){const k=e.indexOf(' ');note(s,e.slice(0,k),e.slice(k+1))}
 return ev}
function seasonEnd(s){const ev=[`🏁 ${s.season}-mavsum yakunlandi!`];const best=[...s.clients].sort((a,b)=>(b.yn?b.ys/b.yn:0)-(a.yn?a.ys/a.yn:0))[0];
 cand(s,5,`${yr(s)}-yil mavsumi yakunlandi`,`Agentlik ${s.clients.length} nafar mijoz bilan mavsumni yakunladi.`+(best&&best.yn?` Mavsumning eng yaxshi mijozi — ${best.name}: ${best.yn} o‘yinda o‘rtacha ${r1(best.ys/best.yn)} baho, ${best.goals} gol.`:'')+` Hisobda ${money(s.cash)}, obro‘ ${Math.round(s.rep)}/100.`,best||null);
 for(const p of [...s.clients]){if(p.apps>=12&&p.goals>=10){ev.push(`🥇 ${p.name} mavsumda ${p.goals} gol urdi!`);s.rep=Math.min(100,s.rep+1)}
  closeSeg(s,p,clubOf(p)?clubOf(p).name:null);if(clubOf(p))p.sf=0;p.ys=p.yn=0;p.age++;p.goals=p.apps=0;if(p.age>=34&&rnd()<(p.age-33)*.3){s.clients.splice(s.clients.indexOf(p),1);ev.push(`👋 ${p.name} ${p.age} yoshida futbolni tark etdi`)}}
 s.rep=Math.min(100,s.rep+s.clients.filter(p=>p.happy>=60).length/5);
 for(let i=0;i<s.lv.academy;i++){const p=placeAtClub(newPlayer(55,60,16,8));p.cost=0;p.req=0;p.acad=true;s.scout.unshift(p);ev.push(`🎓 Akademiyangizdan iqtidor chiqdi: ${p.name} (${stars(p.pot)}★)`)}
 s.season++;s.wk=1;return ev}

// ---- actions
const find=(s,cid)=>s.clients.find(p=>p.id===cid);
function actNext(s){return {ok:true,events:playWeek(s)}}
function actSign(s,pid){const p=[...s.scout,...s.rivals].find(x=>x.id===pid);if(!p)return {error:'Bu futbolchi endi mavjud emas'};
 if(s.clients.length>=slots(s))return {error:'Ofisda joy yo‘q. Ofisni kengaytiring yoki kimnidir qo‘yib yuboring'};
 if(s.rep<p.req)return {error:`Bu futbolchi sizni hali tanimaydi: obro‘ ${p.req} kerak (sizda ${I(s.rep)})`};
 if(s.cash<p.cost)return {error:`Pul yetmaydi: ${money(p.cost)} kerak`};
 s.cash-=p.cost;for(const k of ['cost','req','rival','acad'])delete p[k];p.report={y:yr(s),t:REPORT[stars(p.pot)]};if(p.happy<55)p.happy=55;
 s.scout=s.scout.filter(x=>x.id!==pid);s.rivals=s.rivals.filter(x=>x.id!==pid);s.clients.push(p);note(s,'✍️',`${p.name} agentligingiz mijoziga aylandi`);
 return {ok:true,msg:`✍️ ${p.name} bilan agentlik shartnomasi imzolandi!`}}
function actRescout(s){const fee=3000*(1+s.lv.scout);if(s.cash<fee)return {error:`Pul yetmaydi: ${money(fee)} kerak`};s.cash-=fee;refreshScout(s);return {ok:true,msg:'🔎 Skautlar yangi ro‘yxat tayyorladi'}}
function actPitch(s,cid,clubId){const p=find(s,cid),c=CLUBS[clubId];if(!p||!c)return {error:'Topilmadi'};
 if(c.tier>access(s.rep))return {error:`${c.league} klublari bilan gaplashish uchun obro‘ yetmaydi`};
 if(s.pitches>=3)return {error:'Bu hafta 3 ta qo‘ng‘iroq qildingiz. Keyingi haftani kuting'};
 if(s.inbox.some(o=>o.type==='offer'&&o.cid===cid&&o.club===clubId))return {error:'Bu klubning taklifi allaqachon xabarlaringizda'};
 s.pitches++;const gap=c.lvl-p.ovr;const ch=.75-Math.max(0,gap)*.09-Math.max(0,-gap-8)*.05+(p.form-6)*.08+s.rep/400;
 if(p.ovr<c.lvl-8||rnd()>ch)return {ok:true,pitched:false,msg:choice([`📞 ${c.name}: «Rahmat, hozircha bizga kerak emas.»`,`📞 ${c.name} sport direktori telefonni ko‘tarmadi…`,`📞 ${c.name}: «${p.name}? Uni yaxshi bilmaymiz.»`])};
 const o=mkOffer(s,p,c,false,true);s.inbox.unshift(o);return {ok:true,pitched:true,oid:o.id,msg:`📞 ${c.name} qiziqdi va taklif yubordi!`}}
function actRelease(s,cid){const p=find(s,cid);if(!p)return {error:'Topilmadi'};s.clients=s.clients.filter(x=>x!==p);s.inbox=s.inbox.filter(o=>o.cid!==cid);return {ok:true,msg:`${p.name} bilan hamkorlik tugadi`}}
function actOffer(s,oid,act,pct){const o=s.inbox.find(x=>x.id===oid&&x.type==='offer');if(!o)return {error:'Bu taklif endi amal qilmaydi'};
 const p=find(s,o.cid),c=CLUBS[o.club];if(!p){s.inbox=s.inbox.filter(x=>x!==o);return {error:'Futbolchi endi sizning mijozingiz emas'}}
 if(act==='reject'){s.inbox=s.inbox.filter(x=>x!==o);return {ok:true,result:'reject'}}
 if(act==='counter'){if(![10,20,35,50].includes(pct))return {error:'Foizni tanlang'};const ask=I(o.sal*(1+pct/100));
  if(ask<=o.max){o.sal=ask;return signDeal(s,o,p,c)}
  const walk=.3+.2*o.round+(ask/o.max-1)*1.2;if(o.round>=2||rnd()<walk){s.inbox=s.inbox.filter(x=>x!==o);return {ok:true,result:'walk',say:choice(SAY.walk)}}
  o.round++;o.sal=Math.max(o.sal+1,I(o.sal+(o.max-o.sal)*uniform(.35,.85)));return {ok:true,result:'counter',say:choice(SAY.counter)}}
 if(act==='bribe'){if(!o.bribe)return {error:'Bunday taklif yo‘q'};const b=o.bribe;o.sal=I(o.sal*.9);s.cash+=b;
  s.bribes.push({amt:b,club:c.name,at:W(s)+randint(2,10),caught:rnd()<.3});const r=signDeal(s,o,p,c,true);r.bribe=b;return r}
 if(act==='accept')return signDeal(s,o,p,c);return {error:'Noma’lum harakat'}}
function signDeal(s,o,p,c,bribed=false){const m=mood(p,c,o.sal)-(bribed?15:0);
 if(m<30&&!bribed)return {ok:true,result:'player_no',say:`${p.name}: «${c.name}? Bu shartlarga rozi emasman!»`};
 s.inbox=s.inbox.filter(x=>x.id!==o.id);const old=clubOf(p);
 if(!o.renew){closeSeg(s,p,old?old.name:null);p.sf=o.fee}
 Object.assign(p,{club:c.id,sal:o.sal,left:o.yrs*SEASON_WEEKS,happy:Math.max(m,40)});
 if(!o.renew)publish(s,{h:`RASMAN: ${p.name} — ${c.name} futbolchisi`,b:`${c.league} klubi ${c.name} ${old?old.name+' klubidan ':''}${p.age} yoshli ${POSN[p.pos]} ${p.name}ni ${o.fee?money(o.fee)+' evaziga ':''}sotib oldi. Shartnoma ${o.yrs} yilga mo‘ljallangan, futbolchi haftasiga ${money(o.sal)} maosh oladi. Futbolchi agenti bitimni «karyeradagi eng muhim qadam» deb atadi.`,face:p.id});
 if(p.want==='money'&&o.sal>=fair(p.ovr)*.9)p.want=null;if(p.want==='club'&&(!old||c.lvl>=old.lvl+3))p.want=null;
 s.cash+=o.afee;s.earned+=o.afee;s.deals++;if(!o.renew){s.rep=Math.min(100,s.rep+.3+c.tier*.2);p.form=0;s.sold=(s.sold||0)+1}
 if(!bribed&&o.bribe)s.rep=Math.min(100,s.rep+1);
 note(s,'🤝',`${p.name} → ${c.flag} ${c.name}: ${money(o.sal)}/hafta, ${o.yrs} yil`+(o.fee?`, transfer ${money(o.fee)}`:''));
 return {ok:true,result:'deal',say:choice(SAY.yes),afee:o.afee,weekly:I(o.sal*COMM),up:I((o.sal/o.start-1)*100)}}
function actSponsor(s,oid,yes){const o=s.inbox.find(x=>x.id===oid&&x.type==='sponsor');if(!o)return {error:'Bu taklif endi amal qilmaydi'};
 s.inbox=s.inbox.filter(x=>x!==o);const p=find(s,o.cid);if(!yes||!p)return {ok:true,msg:'Homiylik rad etildi'};
 p.sp={brand:o.brand,weekly:o.weekly,left:o.weeks};p.happy=Math.min(100,p.happy+10);note(s,'🤝',`${p.name} × «${o.brand}»: ${money(o.weekly)}/hafta`);
 return {ok:true,msg:`🤝 Homiylik imzolandi! Sizga har hafta +${money(o.weekly*COMM)}`}}
function actRaise(s,cid){const p=find(s,cid);if(!p||!clubOf(p))return {error:'Topilmadi'};if(p.raised===W(s))return {error:'Bu hafta allaqachon gaplashdingiz'};
 p.raised=W(s);const c=clubOf(p),f=fair(p.ovr);if(p.sal>=f*1.05)return {ok:true,msg:`${c.name}: «U allaqachon yaxshi maosh oladi!»`};
 if(rnd()<.35+s.rep/200+(p.form-6)*.1){p.sal=I(Math.max(p.sal,f*uniform(.95,1.12)));p.happy=Math.min(100,p.happy+15);if(p.want==='money')p.want=null;return {ok:true,msg:`💰 ${c.name} rozi bo‘ldi! Yangi maosh: ${money(p.sal)}/hafta`}}
 p.happy=Math.max(0,p.happy-5);return {ok:true,msg:`❌ ${c.name} maoshni oshirishdan bosh tortdi`}}
function actUpgrade(s,k){if(!STAFF[k])return {error:'Topilmadi'};const lv=s.lv[k],pr=STAFF[k][3];if(lv>=pr.length)return {error:'Eng yuqori daraja'};
 if(s.cash<pr[lv])return {error:`Pul yetmaydi: ${money(pr[lv])} kerak`};s.cash-=pr[lv];s.lv[k]++;if(k==='scout')refreshScout(s);return {ok:true,msg:`${STAFF[k][1]} ${STAFF[k][0]}: ${s.lv[k]+1}-daraja!`}}
function actBuy(s,item){const it=LUX.find(x=>x[0]===item);if(!it)return {error:'Topilmadi'};if(s.lux.includes(item))return {error:'Bu sizda bor'};
 if(s.cash<it[3])return {error:`Pul yetmaydi: ${money(it[3])} kerak`};s.cash-=it[3];s.lux.push(item);s.rep=Math.min(100,s.rep+1);note(s,it[1],`Siz ${it[2]} sotib oldingiz!`);return {ok:true,msg:`${it[1]} ${it[2]} — endi sizniki!`}}
function actRetire(s){if(worth(s)<RETIRE_AT)return {error:`Nafaqaga chiqish uchun boylik ${money(RETIRE_AT)} bo‘lishi kerak`};
 const n=s.retired+1,ns=newState(1+n);ns.retired=n;ns.hof=[...(s.hof||[]),{n,worth:worth(s),seasons:s.season,deals:s.deals}];
 return {ok:true,new:ns,msg:`🏖 Tabriklaymiz! Siz ${n}-marta boy bo‘lib nafaqaga chiqdingiz. Yangi karyera ${money(ns.cash)} bilan boshlanadi.`}}
function achievements(s){const out=[];const w=worth(s);s.best=Math.max(s.best||0,w);
 for(const [lim,name] of MILESTONES){const k=s.retired+':'+lim;if(w>=lim&&!s.ms.includes(k)){s.ms.push(k);out.push(`🏆 Yutuq: «${name}» — boylik ${money(lim)}`)}}return out}

// ---- public view (Mini App bilan bir xil shakl)
function pubPlayer(s,p){const c=clubOf(p);const d={};for(const k of ['id','name','pos','age','ovr','sal','left','happy','form','goals','apps','want','cost','req','rival','acad'])d[k]=p[k]??null;
 Object.assign(d,{stars:stars(p.pot),value:value(p),fair:fair(p.ovr),club:c?{id:c.id,name:c.name,flag:c.flag,lvl:c.lvl,league:c.league}:null,sp:p.sp||null});
 if(p.want)d.want_left=p.want_by-W(s);
 d.avg=p.yn?r1(p.ys/p.yn):null;d.posn=POSN[p.pos];d.hist=(p.hist||[]).slice();if(p.sa||p.sf)d.hist.push({y:yr(s),club:c?c.name:'Klubsiz',fee:p.sf||0,apps:p.sa||0,avg:p.sn?r1(p.ss/p.sn):null,now:true});
 d.report=p.report||null;d.end=c?yr(s)+Math.floor((s.wk-1+p.left)/SEASON_WEEKS):null;if(s.clients.includes(p))d.interested=interested(s,p);
 d.offers=s.inbox.filter(o=>o.cid===p.id).length;return d}
function pubInbox(s,o){const p=find(s,o.cid);if(!p)return null;const d={...o};delete d.max;d.left=o.exp-W(s);d.player={name:p.name,ovr:p.ovr,pos:p.pos,sal:p.sal};
 if(o.type==='offer'){const c=CLUBS[o.club];d.clubd={name:c.name,flag:c.flag,lvl:c.lvl,league:c.league};d.mood=mood(p,c,o.sal)}return d}
function view(s){const acc=access(s.rep);return {year:yr(s),papers:s.papers||[],fresh:s.fresh||null,cash:s.cash,worth:worth(s),rep:I(s.rep),title:title(s.rep),season:s.season,wk:s.wk,weeks:SEASON_WEEKS,slots:slots(s),cost:weeklyCost(s),income:income(s),
 last:s.last||null,earned:s.earned,deals:s.deals,retired:s.retired,retire_at:RETIRE_AT,clients:s.clients.map(p=>pubPlayer(s,p)),inbox:s.inbox.map(o=>pubInbox(s,o)).filter(Boolean),
 scout:s.scout.map(p=>pubPlayer(s,p)),rivals:s.rivals.map(p=>pubPlayer(s,p)),rescout:3000*(1+s.lv.scout),pitches:3-s.pitches,log:s.log.slice(0,20),access:acc,
 leagues:LEAGUES.map(([id,name,flag,tier])=>({id,name,flag,tier,open:tier<=acc,need:(tier-1)*9,clubs:[0,1,2,3].map(i=>CLUBS[id+i])})),
 staff:Object.entries(STAFF).map(([k,v])=>({k,name:v[0],icon:v[1],what:v[2],lv:s.lv[k]+(k==='academy'?0:1),price:s.lv[k]<v[3].length?v[3][s.lv[k]]:null})),
 lux:LUX.map(([id,icon,name,price])=>({id,icon,name,price,own:s.lux.includes(id)})),pct:[10,20,35,50],
 stats:{best:s.best||0,weeks:s.weeks||0,goals:s.goals||0,sold:s.sold||0,earned:s.earned,hof:s.hof||[]}}}

// ---- local "API" (saqlash telefonning xotirasida)
const SAVE='futbol-agenti-v1';
function gLoad(){try{const t=localStorage.getItem(SAVE);if(t)return JSON.parse(t)}catch(e){}return newState()}
function gSave(s){try{localStorage.setItem(SAVE,JSON.stringify(s))}catch(e){}}
let GS=gLoad();
function gameApi(a,b={}){let res={};const s=GS;
 switch(a){case 'ag':break;case 'ag_next':res=actNext(s);break;case 'ag_sign':res=actSign(s,b.id);break;case 'ag_scout':res=actRescout(s);break;
  case 'ag_pitch':res=actPitch(s,b.cid,b.club);break;case 'ag_release':res=actRelease(s,b.cid);break;case 'ag_offer':res=actOffer(s,b.oid,b.act,+b.pct||0);break;
  case 'ag_sponsor':res=actSponsor(s,b.oid,!!b.yes);break;case 'ag_raise':res=actRaise(s,b.cid);break;case 'ag_up':res=actUpgrade(s,b.k);break;case 'ag_buy':res=actBuy(s,b.id);break;
  case 'ag_retire':res=actRetire(s);if(res.new){GS=res.new;delete res.new}break;
  case 'ag_reset':GS=newState();break;case 'ag_seen':s.fresh=null;break;default:return {error:'Noma’lum amal'}}
 if(res.error)return res;const ach=achievements(GS);gSave(GS);return Object.assign(view(GS),res,{ach})}
if(typeof module!=='undefined')module.exports={newState,playWeek,actNext,actSign,actPitch,actOffer,actSponsor,actRaise,actUpgrade,actBuy,actRetire,actRescout,actRelease,view,worth,achievements,CLUBS,STAFF,LUX,access,slots,find,clubOf,money};
