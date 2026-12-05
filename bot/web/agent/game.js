// Futbol Agenti — o'yin mantig'i (telefonda ishlaydi). Ikki tilli: o'zbekcha / ruscha.
'use strict';
const SEASON_WEEKS=20,COMM=0.10,START_CASH=30000,RETIRE_AT=50_000_000;
const WINDOWS=[[1,4],[10,12]],NT_WEEKS=[8,16];
let LANG='uz';const tt=(u,r)=>LANG==='ru'?r:u;
const LEAGUES=[
 ['uz','O‘zbekiston','Узбекистан','🇺🇿',1,['Oltin Burgut','Registon Arslonlari','Amudaryo Sherlari','Chorvoq FC','Bodomzor FC','Sirdaryo To‘lqini','Tog‘ Burgutlari','Qumtepa FC']],
 ['ru','Rossiya','Россия','🇷🇺',2,['Volga Bo‘rilari','Neva Yelkani','Ural Temirchilari','Sibir Ayiqlari','Kama Ritsarlari','Don Kazaklari','Baykal FC','Oka Lochinlari']],
 ['tr','Turkiya','Турция','🇹🇷',3,['Bosfor Yulduzlari','Anadolu Burgutlari','Egey To‘lqini','Kapadokya FC','Kizilirmak FC','Toros Burgutlari','Marmara Shamoli','Pamukkale FC']],
 ['pt','Portugaliya','Португалия','🇵🇹',4,['Dengiz Ritsarlari','Atlantika FC','Douro Qayiqchilari','Algarve Quyoshi','Minho Burgutlari','Tejo Kemachilari','Madeyra FC','Sintra Ritsarlari']],
 ['nl','Niderlandiya','Нидерланды','🇳🇱',5,['Shimol Bo‘roni','Kanal Yulduzi','Lola Bog‘i FC','Tegirmon FC','Dyuna FC','Polder Yulduzi','Ijsel FC','Delta Bo‘roni']],
 ['fr','Fransiya','Франция','🇫🇷',6,['Sena Qirollari','Provans Lochinlari','Bretan Dengizchilari','Alp Burgutlari','Luara Lochinlari','Rona Ritsarlari','Normandiya FC','Garonna Sherlari']],
 ['it','Italiya','Италия','🇮🇹',7,['Rim Gladiatorlari','Toskana Arslonlari','Vezuviy FC','Laguna Ritsarlari','Po Burgutlari','Sitsiliya Bo‘rilari','Dolomit FC','Adriatika Yulduzi']],
 ['de','Germaniya','Германия','🇩🇪',8,['Reyn Burgutlari','Qora O‘rmon FC','Ruhr Konchilari','Elba Ritsarlari','Mozel FC','Garz Ayiqlari','Alp Etagi FC','Boltiq Yelkani']],
 ['es','Ispaniya','Испания','🇪🇸',9,['Qizil Qal’a FC','Janub Buqalari','Oltin Qirg‘oq','Tog‘ Ritsarlari','Kastiliya Ritsarlari','Ebro FC','Sierra Burgutlari','Galisiya To‘lqini']],
 ['en','Angliya','Англия','🇬🇧',10,['Temza Qirollari','Shimol Sherlari','Port Dengizchilari','Ko‘mir Konchilari','Tuman Shahri FC','Qirol Qo‘riqchilari','Yorkshir Bo‘rilari','Janub Qirg‘og‘i']],
];
const CLUBS={};
for(const [lg,ln,lr,fl,t,cs] of LEAGUES)cs.forEach((c,i)=>{CLUBS[lg+i]={id:lg+i,name:c,lg,lu:ln,lr,flag:fl,tier:t,lvl:54+t*3+[4,1,-1,-4,3,0,-2,-3][i]}});
const CLUBL=Object.values(CLUBS);
const lgName=c=>tt(c.lu,c.lr);
const FIRST=['Aziz','Bobur','Doniyor','Elyor','Farhod','G‘ayrat','Husan','Ilhom','Jahongir','Kamron','Lochin','Mirjalol','Nodir','Ravshan','Sherzod','Temur','Umid','Xurshid','Yusuf','Zafar','Javlon','Behruz','Sanjar','Asilbek','Diyorbek','Islom','Muhammadali','Sardorbek','Abdulaziz','Ulug‘bek','Shahzod','Otabek','Firdavs','Akmal'];
const LAST=['Karimov','Toshev','Rahimov','Qodirov','Ergashev','Yo‘ldoshev','Nazarov','Sobirov','Ismoilov','Xolmatov','Mamatqulov','Rustamov','Jo‘rayev','Saidov','Abdullayev','Normatov','Haydarov','To‘xtayev','Ortiqov','Valiyev'];
const POS=['GK','CB','CB','LB','RB','CDM','CM','CM','CAM','LW','RW','ST','ST'];
const ATT={ST:.35,LW:.22,RW:.22,CAM:.18,CM:.08,CDM:.04};
const BRANDS=['Shamol Sport','Lochin Krossovka','Bahor Sharbat','Nur Telekom','Tezkor Taksi','Oltin Vaqt Soatlari','Samo Avia','Ipak Bank','Quvvat Energetik','Kosmo O‘yinlar'];
const RIVALS=['Qora Mushuk Agentligi','Oltin Qo‘l Menejment','Shark Sport Group','Tulki & Hamkorlar'];
const STAFF={office:[['Ofis','Офис'],['mijozlar uchun joy','места для клиентов'],[60e3,250e3,1e6,4e6]],scout:[['Skaut','Скаут'],['kuchliroq iqtidorlar','более сильные таланты'],[40e3,180e3,700e3,3e6]],
 coach:[['Murabbiy','Тренер'],['futbolchilar tezroq o‘sadi','игроки растут быстрее'],[50e3,200e3,800e3,3e6]],cm:[['Tijorat menejeri','Коммерческий менеджер'],['ko‘proq va kattaroq homiylar','больше и крупнее спонсоры'],[45e3,190e3,750e3,3e6]],
 academy:[['Akademiya','Академия'],['har mavsum bepul iqtidor','бесплатный талант каждый сезон'],[300e3,1.5e6,6e6]]};
const SLOTS=[3,5,8,12,16],RENT=[150,1200,4000,12000,30000];
const LUX=[['watch','Shveytsariya soati','Швейцарские часы',25e3],['car','Sport mashina','Спорткар',250e3],['flat','Toshkentda penthaus','Пентхаус в Ташкенте',1.2e6],['yacht','Yaxta','Яхта',8e6],['villa','Dengiz bo‘yida villa','Вилла у моря',15e6],['jet','Shaxsiy samolyot','Частный самолёт',35e6]];
const TITLES=[[0,'Yangi agent','Новичок'],[10,'Mahalliy agent','Местный агент'],[20,'Shahar agenti','Городской агент'],[35,'Milliy agent','Национальный агент'],[50,'Mashhur agent','Известный агент'],[65,'Xalqaro agent','Международный агент'],[80,'Super agent','Суперагент'],[92,'Afsonaviy agent','Легендарный агент']];
const POSN={GK:['darvozabon','вратарь'],CB:['markaziy himoyachi','центральный защитник'],LB:['chap himoyachi','левый защитник'],RB:['o‘ng himoyachi','правый защитник'],CDM:['tayanch yarim himoyachi','опорный полузащитник'],CM:['yarim himoyachi','полузащитник'],CAM:['hujumkor yarim himoyachi','атакующий полузащитник'],LW:['chap qanot hujumchisi','левый вингер'],RW:['o‘ng qanot hujumchisi','правый вингер'],ST:['hujumchi','нападающий']};
const posn=p=>tt(...POSN[p]);
const REPORT=[[],['Salohiyati cheklangan, lekin mehnatkash va intizomli.','Потенциал ограничен, но трудолюбив и дисциплинирован.'],['O‘rta darajadagi klublar uchun ishonchli futbolchi bo‘la oladi.','Может стать надёжным игроком для клубов среднего уровня.'],['Kuchli klublarda asosiy tarkibda o‘ynay oladi.','Способен играть в основе сильных клубов.'],['Milliy terma jamoa darajasiga chiqishi mumkin.','Может дорасти до уровня национальной сборной.'],['Kelajakda jahon darajasidagi yulduzga aylanishi mumkin.','Может стать звездой мирового уровня.']];
const SAY={yes:[['Kelishdik! Qo‘l berib ko‘rishamiz.','Договорились! По рукам.'],['Mayli, shartlaringizga roziman!','Хорошо, мы согласны на ваши условия!'],['Bu futbolchi bizga juda kerak — imzolaymiz!','Этот игрок нам очень нужен — подписываем!']],
 counter:[['Qimmat… Lekin mana yangi taklifimiz.','Дорого… Но вот наше новое предложение.'],['Hmm. Biroz ko‘taramiz, ammo boshqa ko‘tarmaymiz.','Хм. Немного поднимем, но больше не будем.'],['Prezident bilan gaplashdim. Yangi taklifimiz.','Я поговорил с президентом. Наше новое предложение.']],
 walk:[['Yo‘q, bu juda qimmat. Boshqa futbolchi qidiramiz.','Нет, это слишком дорого. Будем искать другого игрока.'],['Muzokara tugadi. Xayr!','Переговоры окончены. До свидания!'],['Bu narxga butun jamoani olsa bo‘ladi!','За такие деньги можно купить всю команду!']]};
const say=k=>tt(...choice(SAY[k]));
const TRAITS={greedy:['Ochko‘z','Жадный','Ko‘proq maosh talab qiladi','Требует больше денег'],loyal:['Sodiq','Преданный','Raqiblarga ketmaydi, sabrli','Не уходит к конкурентам, терпелив'],
 star:['Yulduz','Звезда','Faqat katta klublarni xohlaydi','Хочет только в большие клубы'],worker:['Mehnatkash','Трудяга','Tezroq o‘sadi','Растёт быстрее'],calm:['Xotirjam','Спокойный','Kayfiyati barqaror','Стабильное настроение']};
const TRAITW=[['greedy',2],['loyal',2],['star',1.5],['worker',2],['calm',2.5]];
const pickTrait=()=>{let x=rnd()*TRAITW.reduce((a,t)=>a+t[1],0);for(const [k,w] of TRAITW){if((x-=w)<0)return k}return 'calm'};
const REGIONS={br:{n:['Braziliya','Бразилия'],flag:'🇧🇷',cost:25000,ovr:[52,60],pot:[8,20],F:['Thiago','Lucas','Rafael','Gabriel','Mateus','Vinicius','Caio','Bruno','Diego','Felipe'],L:['Souza','Lima','Pereira','Costa','Almeida','Barbosa','Ribeiro','Carvalho','Teixeira','Moraes']},
 af:{n:['Afrika','Африка'],flag:'🌍',cost:12000,ovr:[48,58],pot:[4,24],F:['Kwame','Ousmane','Sadio','Yaw','Chidi','Moussa','Kofi','Ibrahim','Samuel','Amadou'],L:['Mensah','Diallo','Traore','Okafor','Boateng','Kone','Owusu','Camara','Adeyemi','Toure']},
 as:{n:['Osiyo','Азия'],flag:'🌏',cost:8000,ovr:[50,57],pot:[3,12],F:['Kenji','Min-jun','Arman','Daniyar','Hiroshi','Ji-ho','Takumi','Nurlan','Ali','Reza'],L:['Tanaka','Kim','Nurlanov','Park','Suzuki','Lee','Sato','Akhmetov','Karimi','Rahimi']},
 eu:{n:['Yevropa','Европа'],flag:'🇪🇺',cost:40000,ovr:[58,64],pot:[4,10],F:['Luca','Jonas','Mateo','Nikola','Pavel','Emil','Hugo','Marco','Sven','Tomas'],L:['Novak','Horvat','Berg','Rossi','Petrov','Lindqvist','Moreau','Jansen','Kowalski','Fischer']}};
const DIFF={easy:{cash:2,rival:.75,max:1.08,cost:.8,n:['Oson','Лёгкий']},normal:{cash:1,rival:1,max:1,cost:1,n:['O‘rta','Средний']},hard:{cash:.5,rival:1.3,max:.93,cost:1.25,n:['Qiyin','Сложный']}};
const D=s=>DIFF[s.diff||'normal'];
const DAILY=[['weeks',5,'5 hafta o‘ynang','Сыграйте 5 недель'],['deals',1,'1 ta bitim imzolang','Подпишите 1 сделку'],['pitch',3,'Klublarga 3 marta qo‘ng‘iroq qiling','Позвоните в клубы 3 раза'],
 ['sponsors',1,'1 ta homiylik imzolang','Подпишите 1 спонсорство'],['trips',1,'1 ta skaut safari uyushtiring','Организуйте 1 скаутскую поездку'],['press',1,'Matbuot anjumanida qatnashing','Проведите пресс-конференцию'],['signs',1,'Yangi mijoz imzolang','Подпишите нового клиента']];
const relOf=(s,cid)=>(s.rel&&s.rel[cid])||0;
const relAdd=(s,cid,v)=>{s.rel=s.rel||{};s.rel[cid]=clamp((s.rel[cid]||0)+v,-10,10)};
const cnt=(s,k,v=1)=>{s.cnt=s.cnt||{};s.cnt[k]=(s.cnt[k]||0)+v};

// ---- random helpers
const rnd=Math.random,randint=(a,b)=>a+Math.floor(rnd()*(b-a+1)),uniform=(a,b)=>a+rnd()*(b-a),choice=a=>a[Math.floor(rnd()*a.length)];
const gauss=(m,s)=>m+s*Math.sqrt(-2*Math.log(1-rnd()))*Math.cos(2*Math.PI*rnd());
const uid=()=>Math.random().toString(16).slice(2,8);
const I=Math.trunc,clamp=(v,a,b)=>Math.max(a,Math.min(b,v)),r1=x=>Math.round(x*10)/10;

// ---- formulas
const fair=ovr=>I(1500*1.12**(ovr-50));
function value(p){const f=p.age<=20?1.3:p.age<=23?1.15:p.age<=28?1:p.age<=31?.7:.4;return I(50000*1.16**(p.ovr-50)*f*(1+Math.max(0,p.pot-p.ovr)/40)*(1+Math.min(p.caps||0,30)*.01)*(1+Math.min((p.tro||[]).length,10)*.03)*(p.inj?.85:1))}
const stars=pot=>clamp(Math.round((pot-60)/7),1,5);
const access=rep=>I(clamp(1+Math.floor(rep/9),1,10));
const title=rep=>{const t=TITLES.filter(t=>rep>=t[0]).pop();return tt(t[1],t[2])};
const W=s=>s.season*SEASON_WEEKS+s.wk;
const yr=s=>2025+s.season;
const clubOf=p=>CLUBS[p.club||''];
const winOpen=wk=>WINDOWS.some(([a,b])=>wk>=a&&wk<=b);
const winEnd=wk=>{const w=WINDOWS.find(([a,b])=>wk>=a&&wk<=b);return w?w[1]:wk};
const nextWin=wk=>{const w=WINDOWS.find(([a])=>a>wk);return w?w[0]:WINDOWS[0][0]};
function money(n){n=Math.round(n||0);const a=Math.abs(n);const s=a>=1e6?(a/1e6).toFixed(1).replace('.0','')+'M':a>=1e4?Math.round(a/1e3)+'K':a>=1e3?(a/1e3).toFixed(1).replace('.0','')+'K':String(a);return (n<0?'-':'')+'$'+s}
function hashStr(t){let h=2166136261;for(const ch of t){h^=ch.charCodeAt(0);h=Math.imul(h,16777619)}return h>>>0}

function newPlayer(lo,hi,age,potBonus=0){const ovr=randint(lo,hi);age=age||randint(16,20);const pot=Math.min(95,ovr+randint(4,16)+potBonus+Math.max(0,20-age)*2);
 return {id:uid(),name:choice(FIRST)+' '+choice(LAST),pos:choice(POS),age,ovr,pot,club:null,sal:0,left:0,happy:70,form:0,goals:0,apps:0,want:null,sp:null,caps:0,inj:0,trait:pickTrait()}}
function placeAtClub(p,tierMax=1){const cs=CLUBL.filter(c=>c.tier<=tierMax).sort((a,b)=>Math.abs(a.lvl-p.ovr-4)-Math.abs(b.lvl-p.ovr-4));
 const c=cs[randint(0,Math.min(2,cs.length-1))];Object.assign(p,{club:c.id,sal:I(fair(p.ovr)*uniform(.8,1)),left:SEASON_WEEKS*randint(1,2)});return p}
function closeSeg(s,p,clubName){p.hist=p.hist||[];if(!(p.sa||p.sf))return;
 p.hist.push({y:yr(s),club:clubName||tt('Klubsiz','Без клуба'),fee:p.sf||0,apps:p.sa||0,avg:p.sn?r1(p.ss/p.sn):null});p.sa=p.ss=p.sn=p.sf=0}

// ---- state
function note(s,i,t){s.log.unshift({i,t,w:tt(`${s.season}-mavsum, ${s.wk}-hafta`,`${s.season}-й сезон, неделя ${s.wk}`)});s.log.length=Math.min(s.log.length,30)}
function newState(bonus=1,lang,diff){if(lang)LANG=lang;diff=DIFF[diff]?diff:'normal';const s={v:4,diff,lang:LANG,cash:START_CASH*bonus*DIFF[diff].cash,rel:{},cnt:{},rep:5,season:1,wk:1,lv:{office:0,scout:0,coach:0,cm:0,academy:0},lux:[],clients:[],scout:[],rivals:[],inbox:[],log:[],ach:[],
 earned:0,deals:0,retired:0,bribes:[],pitches:0,scout_at:0,best:0,weeks:0,goals:0,sold:0,se:0,sponsors:0,honest:0,bribed:0,scandals:0,caps:0,maxTier:0,bestOvr:0,rivalWins:0,goals20:0,
 rv:RIVALS.map((n,i)=>({name:n,str:[1.7,1.35,1.05,.8][i],se:0,rep:[14,10,8,6][i],cl:[6,5,4,3][i]})),sfx:true};
 const first=placeAtClub(newPlayer(54,57,18,6));first.report={y:yr(s),t:tt(...REPORT[stars(first.pot)])};s.clients.push(first);
 note(s,'👋',tt(`Agentligingiz ochildi! Birinchi mijozingiz — ${first.name} (${first.ovr}). Har hafta uning maoshidan 10% sizniki.`,`Ваше агентство открыто! Первый клиент — ${first.name} (${first.ovr}). Каждую неделю 10% его зарплаты — ваши.`));
 note(s,'💡',tt('Transfer oynalari: 1–4 va 10–12-haftalar. Bu haftalarda klublar ko‘proq taklif yuboradi.','Трансферные окна: недели 1–4 и 10–12. В эти недели клубы присылают больше предложений.'));
 refreshScout(s);newTables(s);return s}
function migrate(s){if(s.v<3)migrate3(s);if(s.v<4){s.v=4;s.diff=s.diff||'normal';s.rel=s.rel||{};s.cnt=s.cnt||{};for(const p of [...s.clients,...s.scout,...s.rivals])p.trait=p.trait||pickTrait();newTables(s)}return s}
function migrate3(s){Object.assign(s,{v:3,lang:s.lang||'uz',ach:s.ach||[],se:0,sponsors:0,honest:0,bribed:0,scandals:0,caps:0,maxTier:0,bestOvr:0,rivalWins:0,goals20:0,sfx:true,
 rv:RIVALS.map((n,i)=>({name:n,str:[1.7,1.35,1.05,.8][i],se:0,rep:[14,10,8,6][i],cl:[6,5,4,3][i]}))});for(const p of s.clients){p.caps=p.caps||0;p.inj=p.inj||0}}
const worth=s=>s.cash+LUX.filter(l=>s.lux.includes(l[0])).reduce((a,l)=>a+l[3],0);
const slots=s=>SLOTS[s.lv.office];
const weeklyCost=s=>I((RENT[s.lv.office]+['scout','coach','cm','academy'].reduce((a,k)=>a+350*s.lv[k]**2,0))*D(s).cost);
const income=s=>s.clients.reduce((a,p)=>a+I(p.sal*COMM)+(p.sp?I(p.sp.weekly*COMM):0),0);

function refreshScout(s){const sl=s.lv.scout;const keep=(s.scout||[]).filter(p=>p.region&&W(s)-(s.tripAt||0)<8);s.scout=keep;
 for(let i=0;i<3+sl;i++){const p=placeAtClub(newPlayer(49+sl*2,57+sl*3,0,sl*2),1+Math.floor(sl/2));p.cost=Math.max(1000,I(value(p)*.02));p.req=Math.max(0,(p.pot-78)*2);s.scout.push(p)}
 s.rivals=[];const acc=access(s.rep);
 for(let i=0;i<2;i++){const p=newPlayer(62,66+acc*2,randint(21,29));let cs=CLUBL.filter(c=>c.tier<=acc&&Math.abs(c.lvl-p.ovr)<=6);if(!cs.length)cs=CLUBL.slice(0,4);
  const c=choice(cs);Object.assign(p,{club:c.id,sal:I(fair(p.ovr)*uniform(.7,.9)),left:SEASON_WEEKS*randint(1,3),happy:30});p.cost=I(value(p)*.03);p.req=Math.max(0,(p.ovr-60)*2);p.rival=choice(RIVALS);s.rivals.push(p)}
 s.scout_at=W(s)}
function interested(s,p){const cur=clubOf(p),acc=access(s.rep);const out=[];
 for(const o of s.inbox)if(o.type==='offer'&&o.cid===p.id&&!o.renew){const c=CLUBS[o.club];if(!out.find(x=>x.name===c.name))out.push({name:c.name,flag:c.flag,offer:true})}
 const cs=CLUBL.filter(c=>c.tier<=Math.min(10,acc+1)&&c.lvl>=p.ovr-5&&c.lvl<=p.ovr+3&&(!cur||c.id!==cur.id)&&!out.find(x=>x.name===c.name));
 let h=hashStr(p.id+':'+W(s));while(out.length<3&&cs.length){const c=cs.splice(h%cs.length,1)[0];out.push({name:c.name,flag:c.flag,offer:false});h=Math.floor(h/7)+13}
 return out}

// ---- news
function cand(s,pri,h,b,p){if(!s._cand||pri>s._cand.pri)s._cand={pri,h,b,face:p?p.id:null}}
function publish(s,c,wk,y){s.papers=s.papers||[];s.papers.unshift({id:uid(),y:y||yr(s),wk:wk||s.wk,h:c.h,b:c.b,face:c.face});s.papers.length=Math.min(s.papers.length,15);s.fresh=s.papers[0].id}

// ---- offers
function mkOffer(s,p,club,renew=false,pitched=false){const f=fair(p.ovr)*(1+(club.lvl-p.ovr)/60);const sal=I(f*uniform(.82,1.05)*(pitched?1.1:1));
 const o={id:uid(),type:'offer',cid:p.id,club:club.id,sal,start:sal,max:I(sal*uniform(1.08,1.38)*(1+s.rep/400)*(1+relOf(s,club.id)*.02)*D(s).max),yrs:p.age<30?randint(2,4):randint(1,2),
  exp:W(s)+2,round:0,renew,fee:(renew||!p.club)?0:I(value(p)*uniform(.85,1.25))};
 if(!renew&&p.club)o.exp=Math.min(o.exp,s.season*SEASON_WEEKS+winEnd(s.wk));
 o.afee=I(Math.max(o.fee*.08,sal*3));if(!renew&&rnd()<.15&&s.rep>=8)o.bribe=I(sal*uniform(4,8));return o}
function mood(p,club,sal){let h=55+(sal/Math.max(1,fair(p.ovr))-1)*70*(p.trait==='greedy'?1.4:1)-(p.trait==='greedy'?6:0);const gap=club.lvl-p.ovr;h+=Math.min(gap,5)*3*(p.trait==='star'?1.6:1)-Math.max(0,gap-6)*5-(p.trait==='star'&&gap<-3?10:0);
 const cur=clubOf(p);if(cur&&cur.id!==club.id)h+=(club.lvl-cur.lvl)*1.5;return I(clamp(h,0,100))}
function genOffers(s,p){const acc=access(s.rep),cur=clubOf(p);if(p.inj||s.inbox.filter(o=>o.cid===p.id&&o.type==='offer').length>=2)return;
 if(cur&&!winOpen(s.wk))return;
 const ch=(.13+Math.max(0,p.form-6.3)*.12+(cur?0:.25)+(p.want==='club'?.15:0)+(p.hype?.3:0))*(cur?1.7:1);if(p.hype)p.hype--;if(rnd()>ch)return;
 const cs=CLUBL.filter(c=>c.tier<=acc&&p.ovr-10<=c.lvl&&c.lvl<=p.ovr+4&&(!cur||c.id!==cur.id)).sort((a,b)=>b.lvl-a.lvl);if(!cs.length)return;
 if(cur&&p.ovr>=70&&cs.length>=3&&rnd()<.22&&!s.inbox.some(o=>o.type==='auction'&&o.cid===p.id)){const bids=cs.slice(0,Math.min(cs.length,randint(2,3))).map(c=>mkOffer(s,p,c));
  const fee=I(value(p)*uniform(.95,1.3));bids.forEach(b=>{b.fee=I(fee*uniform(.95,1.1));b.afee=I(Math.max(b.fee*.08,b.sal*3));delete b.bribe});
  s.inbox.unshift({id:uid(),type:'auction',cid:p.id,bids,round:0,exp:Math.min(W(s)+2,s.season*SEASON_WEEKS+winEnd(s.wk))});
  cand(s,4,tt(`${p.name} uchun transfer jangi!`,`Трансферная битва за ${p.name}!`),tt(`${bids.length} ta klub — ${bids.map(b=>CLUBS[b.club].name).join(', ')} — ${p.name}ni olish uchun bir vaqtda taklif yubordi. Agent narxni ko‘tarishga urinadimi yoki eng yaxshi taklifni qabul qiladimi?`,`${bids.length} клуба — ${bids.map(b=>CLUBS[b.club].name).join(', ')} — одновременно сделали предложения по ${p.name}. Будет ли агент поднимать цену или примет лучшее предложение?`),p);
  note(s,'⚔️',tt(`${p.name} uchun transfer jangi boshlandi`,`Началась трансферная битва за ${p.name}`));return}
 const club=cs[Math.min(cs.length-1,Math.floor(rnd()**2*cs.length))];const no=mkOffer(s,p,club);s.inbox.unshift(no);
 cand(s,2,tt(`${club.name} ${p.name}ni olmoqchi`,`${club.name} хочет подписать ${p.name}`),
  tt(`${lgName(club)} klubi ${club.name} ${p.age} yoshli ${posn(p.pos)} ${p.name}ga jiddiy qiziqish bildirmoqda. Klub vakillari agent bilan bog‘lanib, haftasiga ${money(no.sal)} maosh va ${no.yrs} yillik shartnoma taklif qilgan. ${cur?cur.name+' futbolchini qo‘yib yuborishga tayyormi — hozircha noma’lum.':'Futbolchi erkin agent, transfer to‘lovi talab qilinmaydi.'}`,
     `Клуб ${club.name} (${lgName(club)}) всерьёз интересуется ${p.age}-летним игроком (${posn(p.pos)}) ${p.name}. Представители клуба связались с агентом и предложили ${money(no.sal)} в неделю и контракт на ${no.yrs} г. ${cur?'Готов ли '+cur.name+' отпустить игрока — пока неизвестно.':'Игрок — свободный агент, трансферная плата не требуется.'}`),p);
 note(s,'📨',tt(`${club.flag} ${club.name} ${p.name}ga qiziqmoqda!`,`${club.flag} ${club.name} интересуется ${p.name}!`))}

// ---- one match
function playMatch(s,p,c){const fx=(s.fx||{})[c.id];const opp=fx?CLUBS[fx.opp]:choice(CLUBL.filter(x=>x.lg===c.lg&&x.id!==c.id)),home=fx?fx.home:rnd()<.5;
 let r=6.2+(p.ovr-c.lvl)/9+gauss(0,.75);r=r1(clamp(r,4,10));
 const str=(c.lvl-opp.lvl)/12;let gf=fx?fx.gf:Math.max(0,Math.round(gauss(1.35+str+(home?.2:0),1))),ga=fx?fx.ga:Math.max(0,Math.round(gauss(1.15-str+(home?0:.2),1)));
 const scored=gf>0&&rnd()<(ATT[p.pos]||.01)*(1+(r-6)/3)*1.4;
 const ev=[];const mins=()=>randint(3,90);
 if(scored)ev.push([mins(),tt(`GOL! ${p.name} to‘pni darvozaga yo‘lladi!`,`ГОЛ! ${p.name} отправляет мяч в ворота!`),'g']);
 for(let i=scored?1:0;i<gf;i++)ev.push([mins(),tt(`GOL! ${c.name} hisobni oshirdi.`,`ГОЛ! ${c.name} увеличивает счёт.`),'g2']);
 for(let i=0;i<ga;i++)ev.push([mins(),tt(`${opp.name} gol urdi.`,`${opp.name} забивает.`),'a']);
 if(r>=7.5)ev.push([mins(),tt(`${p.name} ajoyib o‘yin ko‘rsatmoqda — tribunalar olqishlayapti.`,`${p.name} показывает отличную игру — трибуны аплодируют.`),'n']);
 if(r<5.6)ev.push([mins(),tt(`${p.name} xatoga yo‘l qo‘ydi, murabbiy norozi.`,`${p.name} ошибается, тренер недоволен.`),'n']);
 if(rnd()<.18)ev.push([mins(),tt(`${p.name} sariq kartochka oldi.`,`${p.name} получает жёлтую карточку.`),'y']);
 if(p.pos==='GK'&&r>=7.2)ev.push([mins(),tt(`${p.name} ajoyib seyv qildi!`,`${p.name} совершает великолепный сейв!`),'n']);
 ev.sort((a,b)=>a[0]-b[0]);
 p.last={opp:opp.name,club:c.name,home,gf,ga,r,ev,wk:s.wk,y:yr(s)};return {r,scored}}


// ---- league tables, fixtures, cup
const LEAGUE_WEEKS=18,CUP_WEEKS={16:'qf',17:'sf',18:'f'};
function newTables(s){s.lt={};for(const [lg] of LEAGUES){s.lt[lg]={};for(let i=0;i<8;i++)s.lt[lg][lg+i]=[0,0,0,0,0,0]}s.fx={};s.cup=null}
function goals(m){return Math.max(0,Math.round(gauss(m,1)))}
function matchRes(a,b){const d=(a.lvl-b.lvl)/12;return [goals(Math.max(.3,1.4+d)),goals(Math.max(.2,1.1-d))]}
function leagueRound(s,ev){if(!s.lt)newTables(s);s.fx={};if(s.wk>LEAGUE_WEEKS)return;
 for(const [lg] of LEAGUES){const ids=[0,1,2,3,4,5,6,7].map(i=>lg+i).sort(()=>rnd()-.5);
  for(let i=0;i<8;i+=2){const a=CLUBS[ids[i]],b=CLUBS[ids[i+1]],[ga,gb]=matchRes(a,b),t=s.lt[lg];
   s.fx[a.id]={opp:b.id,home:true,gf:ga,ga:gb};s.fx[b.id]={opp:a.id,home:false,gf:gb,ga:ga};
   const A=t[a.id],B=t[b.id];A[4]+=ga;A[5]+=gb;B[4]+=gb;B[5]+=ga;if(ga>gb){A[0]+=3;A[1]++;B[3]++}else if(ga<gb){B[0]+=3;B[1]++;A[3]++}else{A[0]++;B[0]++;A[2]++;B[2]++}}}
 const k=CUP_WEEKS[s.wk];if(!k)return;
 if(k==='qf')s.cup={teams:LEAGUES.filter(l=>l[4]>=3).map(([lg])=>table(s,lg)[0].id),rounds:[]};
 const c=s.cup;if(!c)return;const next=[],res=[];
 for(let i=0;i<c.teams.length;i+=2){const a=CLUBS[c.teams[i]],b=CLUBS[c.teams[i+1]];let [x,y]=matchRes(a,b);let pen=false;if(x===y){pen=true;rnd()<.5?x++:y++}
  res.push({a:a.id,b:b.id,x,y,pen});next.push(x>y?a.id:b.id)}
 c.rounds.push({k,res});c.teams=next;if(k==='f'){c.winner=next[0];const w=CLUBS[c.winner];
  ev.push(tt(`🏆 Yevropa kubogi g‘olibi — ${w.name}!`,`🏆 Победитель Кубка Европы — ${w.name}!`));
  const mine=s.clients.filter(p=>p.club===w.id);for(const p of mine){p.tro=p.tro||[];p.tro.push({y:yr(s),t:'cup'});s.rep=Math.min(100,s.rep+1.5)}
  cand(s,mine.length?5:2,tt(`${w.name} — Yevropa kubogi g‘olibi!`,`${w.name} — обладатель Кубка Европы!`),tt(`Finalda ${w.name} raqibini mag‘lub etib, Yevropa kubogini qo‘lga kiritdi.`+(mine.length?` Agentligingiz mijozlari ${mine.map(p=>p.name).join(', ')} ham chempionlar safida!`:''),`В финале ${w.name} обыграл соперника и завоевал Кубок Европы.`+(mine.length?` Среди чемпионов — клиенты вашего агентства: ${mine.map(p=>p.name).join(', ')}!`:'')),mine[0]||null)}}
function table(s,lg){const t=(s.lt||{})[lg]||{};return Object.entries(t).map(([id,r])=>({id,name:CLUBS[id].name,p:r[1]+r[2]+r[3],w:r[1],d:r[2],l:r[3],gf:r[4],ga:r[5],pts:r[0]})).sort((a,b)=>b.pts-a.pts||(b.gf-b.ga)-(a.gf-a.ga)||b.gf-a.gf)}
function seasonTrophies(s){const ev=[];for(const [lg,lu,lr] of LEAGUES){const ch=table(s,lg)[0];if(!ch)continue;const mine=s.clients.filter(p=>p.club===ch.id);
  for(const p of mine){p.tro=p.tro||[];p.tro.push({y:yr(s)-1,t:'lg',lg});s.rep=Math.min(100,s.rep+1)}
  if(mine.length)ev.push(tt(`🏆 ${ch.name} — ${lu} chempioni! Mijozlaringiz: ${mine.map(p=>p.name).join(', ')}`,`🏆 ${ch.name} — чемпион (${lr})! Ваши клиенты: ${mine.map(p=>p.name).join(', ')}`))}
 s.lastChamps=LEAGUES.map(([lg])=>({lg,id:(table(s,lg)[0]||{}).id}));return ev}

// ---- press conference
function mkPress(s){const cs=s.clients,p=choice(cs),c=clubOf(p);const kinds=['rumor','form','want','agency','future'].filter(k=>k==='agency'||k==='future'||(k==='rumor'&&c&&s.inbox.some(o=>o.cid===p.id))||(k==='form'&&c&&p.form&&p.form<6.3)||(k==='want'&&p.want));
 const k=choice(kinds.length?kinds:['agency']);
 const Q={rumor:[tt(`Mish-mishlarga ko‘ra, ${p.name} ${c?c.name:''}dan ketmoqchi. Izohingiz?`,`По слухам, ${p.name} хочет покинуть ${c?c.name:''}. Ваш комментарий?`),
   [[tt('Hammasi mumkin — eng yaxshi taklifni kutamiz','Всё возможно — ждём лучшего предложения'),{offer:p.id,rel:c?[c.id,-1]:null}],[tt(`${p.name} ${c?c.name:''}da baxtli`,`${p.name} счастлив в ${c?c.name:''}`),{happy:[p.id,6],rel:c?[c.id,1]:null}],[tt('Izoh yo‘q','Без комментариев'),{}]]],
  form:[tt(`${p.name} formasi tushib ketdi. U tarkibdan chiqishi kerakmi?`,`${p.name} потерял форму. Ему пора на скамейку?`),
   [[tt('Men unga ishonaman — u qaytadi','Я в него верю — он вернётся'),{happy:[p.id,8]}],[tt('Bu murabbiyning qarori','Это решение тренера'),{rel:c?[c.id,1]:null}],[tt('Ha, unga tanaffus kerak','Да, ему нужен отдых'),{happy:[p.id,-10],rep:.5}]]],
  want:[tt(`${p.name} norozi deyishmoqda. Bu haqiqatmi?`,`Говорят, ${p.name} недоволен. Это правда?`),
   [[tt('Masalani tez orada hal qilamiz','Скоро решим вопрос'),{wantPlus:[p.id,2]}],[tt('Bu ichki masala','Это внутренний вопрос'),{}],[tt('U shartnomani hurmat qilishi kerak','Он должен уважать контракт'),{happy:[p.id,-8],rel:c?[c.id,2]:null}]]],
  agency:[tt('Ba’zilar agentlar futbolni buzyapti deyishadi. Nima deysiz?','Некоторые говорят, что агенты портят футбол. Что скажете?'),
   [[tt('Biz futbolchilar huquqini himoya qilamiz','Мы защищаем права игроков'),{rep:1}],[tt('Bozor qonunlari shunday','Таковы законы рынка'),{cash:5000}],[tt('Tanqidchilar shunchaki hasad qilyapti','Критики просто завидуют'),{rep:-1,cash:15000}]]],
  future:[tt('Mijozlaringizdan qaysi biri kelajakda yulduz bo‘ladi?','Кто из ваших клиентов станет звездой?'),
   [[tt(`Albatta, ${p.name}!`,`Конечно, ${p.name}!`),{happy:[p.id,10],hype:p.id}],[tt('Hammasi birdek iqtidorli','Все одинаково талантливы'),{happyAll:3}],[tt('Vaqt ko‘rsatadi','Время покажет'),{}]]]};
 const [q,opts]=Q[k];return {k,q,opts:opts.map(o=>({t:o[0],fx:o[1]}))}}
function actPress(s,i){const pr=s.press;if(!pr)return {error:tt('Matbuot anjumani yo‘q','Пресс-конференции нет')};const o=pr.opts[i];if(!o)return {error:'?'};s.press=null;cnt(s,'press');const f=o.fx,out=[];
 const P=id=>find(s,id);
 if(f.happy){const p=P(f.happy[0]);if(p){p.happy=I(clamp(p.happy+f.happy[1],0,100));out.push(tt(`${p.name} kayfiyati ${f.happy[1]>0?'ko‘tarildi':'tushdi'}`,`Настроение ${p.name} ${f.happy[1]>0?'улучшилось':'ухудшилось'}`))}}
 if(f.rel){relAdd(s,f.rel[0],f.rel[1]);out.push(tt(`${CLUBS[f.rel[0]].name} bilan munosabat ${f.rel[1]>0?'yaxshilandi':'yomonlashdi'}`,`Отношения с ${CLUBS[f.rel[0]].name} ${f.rel[1]>0?'улучшились':'ухудшились'}`))}
 if(f.rep){s.rep=clamp(s.rep+f.rep,0,100);out.push(tt(`Obro‘ ${f.rep>0?'+':''}${f.rep}`,`Репутация ${f.rep>0?'+':''}${f.rep}`))}
 if(f.cash){s.cash+=f.cash;out.push(tt(`Intervyu uchun +${money(f.cash)}`,`За интервью +${money(f.cash)}`))}
 if(f.wantPlus){const p=P(f.wantPlus[0]);if(p&&p.want){p.want_by+=f.wantPlus[1];out.push(tt(`${p.name} yana ${f.wantPlus[1]} hafta kutadi`,`${p.name} подождёт ещё ${f.wantPlus[1]} нед.`))}}
 if(f.happyAll){for(const p of s.clients)p.happy=Math.min(100,p.happy+f.happyAll);out.push(tt('Barcha mijozlar mamnun','Все клиенты довольны'))}
 if(f.hype){const p=P(f.hype);if(p){p.hype=(p.hype||0)+1;out.push(tt(`${p.name}ga klublar qiziqishi ortdi`,`Интерес клубов к ${p.name} вырос`))}}
 if(f.offer){const p=P(f.offer);if(p){p.hype=(p.hype||0)+1;out.push(tt('Klublar qiziqishi ortdi','Интерес клубов вырос'))}}
 return {ok:true,msg:out.join(' · ')||tt('Jurnalistlar javobingizni yozib oldi','Журналисты записали ваш ответ')}}

// ---- transfer battle
function actAuction(s,oid,act,i){const a=s.inbox.find(x=>x.id===oid&&x.type==='auction');if(!a)return {error:tt('Bu jang tugagan','Эта битва окончена')};
 const p=find(s,a.cid);if(!p){s.inbox=s.inbox.filter(x=>x!==a);return {error:tt('Futbolchi endi sizning mijozingiz emas','Игрок больше не ваш клиент')}}
 if(!winOpen(s.wk))return {error:tt('Transfer oynasi yopilgan','Трансферное окно закрыто')};
 if(act==='raise'){if(a.round>=3)return {error:tt('Klublar boshqa ko‘tarmaydi','Клубы больше не поднимут')};a.round++;const msgs=[];
  for(const b of a.bids){if(b.out)continue;const ask=b.sal*1.12;if(ask<=b.max){b.sal=I(Math.min(b.max,b.sal*uniform(1.07,1.15)));b.afee=I(Math.max(b.fee*.08,b.sal*3));msgs.push(tt(`${CLUBS[b.club].name}: +${money(b.sal)}`,`${CLUBS[b.club].name}: ${money(b.sal)}`))}else{b.out=true;relAdd(s,b.club,-1);msgs.push(tt(`${CLUBS[b.club].name} jangdan chiqdi`,`${CLUBS[b.club].name} выбыл`))}}
  if(a.bids.every(b=>b.out)){s.inbox=s.inbox.filter(x=>x!==a);return {ok:true,result:'over',msg:tt('Barcha klublar jangdan chiqdi!','Все клубы вышли из борьбы!')}}
  return {ok:true,result:'raised',msg:msgs.join(' · ')}}
 if(act==='accept'){const b=a.bids[i];if(!b||b.out)return {error:'?'};const c=CLUBS[b.club];
  s.inbox.unshift(b);const r=signDeal(s,b,p,c);if(r.result==='deal'){s.inbox=s.inbox.filter(x=>x!==a);for(const o of a.bids)if(o!==b&&!o.out)relAdd(s,o.club,-1)}else s.inbox=s.inbox.filter(x=>x!==b);return r}
 return {error:'?'}}

// ---- scout trips
function actTrip(s,reg){const R=REGIONS[reg];if(!R)return {error:'?'};const cost=I(R.cost*(1+.3*s.lv.scout));
 if(W(s)-(s.tripAt||-99)<4)return {error:tt(`Skautlar hali safardan qaytmadi. Keyingi safar ${4-(W(s)-s.tripAt)} haftadan keyin`,`Скауты ещё в пути. Следующая поездка через ${4-(W(s)-s.tripAt)} нед.`)};
 if(s.cash<cost)return {error:tt(`Pul yetmaydi: ${money(cost)} kerak`,`Не хватает денег: нужно ${money(cost)}`)};
 s.cash-=cost;s.tripAt=W(s);cnt(s,'trips');const found=[];
 for(let i=0;i<3;i++){const p=newPlayer(R.ovr[0]+s.lv.scout,R.ovr[1]+s.lv.scout,randint(16,20),0);p.pot=Math.min(95,p.ovr+randint(R.pot[0],R.pot[1])+s.lv.scout*2);
  p.name=choice(R.F)+' '+choice(R.L);p.nat=R.flag;p.region=reg;p.club=null;p.sal=0;p.cost=Math.max(1500,I(value(p)*.02));p.req=Math.max(0,(p.pot-80)*2);s.scout.unshift(p);found.push(p)}
 return {ok:true,msg:tt(`${R.flag} ${R.n[0]}dan 3 ta iqtidor topildi: ${found.map(p=>p.name).join(', ')}`,`${R.flag} Найдено 3 таланта (${R.n[1]}): ${found.map(p=>p.name).join(', ')}`)}}

// ---- daily task
function dailyCheck(s,today){if(!today)return [];const out=[];s.cnt=s.cnt||{};const val=k=>k==='deals'?s.deals:k==='sponsors'?(s.sponsors||0):(s.cnt[k]||0);
 if(!s.daily||s.daily.d!==today){const t=choice(DAILY);s.daily={d:today,k:t[0],n:t[1],base:val(t[0]),done:false}}
 const d=s.daily;if(!d.done&&val(d.k)-d.base>=d.n){d.done=true;const rw=I(Math.max(10000,income(s)*3)*(s.diff==='hard'?.7:1));s.cash+=rw;d.rw=rw;out.push(tt(`Kunlik vazifa bajarildi! +${money(rw)}`,`Ежедневное задание выполнено! +${money(rw)}`))}
 return out}
function dailyView(s){const d=s.daily;if(!d)return null;const t=DAILY.find(x=>x[0]===d.k);const val=d.k==='deals'?s.deals:d.k==='sponsors'?(s.sponsors||0):((s.cnt||{})[d.k]||0);
 return {t:tt(t[2],t[3]),prog:Math.min(d.n,val-d.base),n:d.n,done:d.done,rw:d.rw||null}}

// ---- the week
function playWeek(s){const ev=[];s.fresh=null;const pw=s.wk,py=yr(s);s.pitches=0;s.weeks=(s.weeks||0)+1;cnt(s,'weeks');const coach=s.lv.coach;
 leagueRound(s,ev);
 if(pw===WINDOWS[0][0])ev.push(tt('🔔 Yozgi transfer oynasi ochildi (1–4-haftalar)','🔔 Открылось летнее трансферное окно (недели 1–4)'));
 if(pw===WINDOWS[1][0])ev.push(tt('🔔 Qishki transfer oynasi ochildi (10–12-haftalar)','🔔 Открылось зимнее трансферное окно (недели 10–12)'));
 for(const p of [...s.clients]){const c=clubOf(p);
  if(p.inj>0){p.inj--;p.form=r1(Math.max(0,p.form-.4));if(!p.inj)ev.push(tt(`💪 ${p.name} jarohatdan tuzaldi`,`💪 ${p.name} восстановился после травмы`))}
  else if(c&&p.ovr>=c.lvl-7){const m=playMatch(s,p,c),r=m.r;p.form=p.form?r1(p.form*.5+r*.5):r;p.apps++;p.sa=(p.sa||0)+1;p.ss=(p.ss||0)+r;p.sn=(p.sn||0)+1;p.ys=(p.ys||0)+r;p.yn=(p.yn||0)+1;
   if(m.scored){p.goals++;s.goals=(s.goals||0)+1}
   if(r>=8.8){ev.push(tt(`⭐ ${p.name} haftaning eng yaxshi o‘yinchisi bo‘ldi (${r})`,`⭐ ${p.name} — лучший игрок недели (${r})`));s.rep=Math.min(100,s.rep+.1);
    cand(s,1,tt(`${p.name} maydonda hukmronlik qildi`,`${p.name} доминировал на поле`),tt(`${c.name} safida o‘ynayotgan ${p.age} yoshli ${posn(p.pos)} ${p.name} hafta o‘yinida ${r} baho olib, haftaning eng yaxshi futbolchisi deb topildi. Tez orada kattaroq klublar qiziqib qolishi ajablanarli emas.`,`${p.age}-летний ${posn(p.pos)} ${c.name} ${p.name} получил оценку ${r} и признан лучшим игроком недели. Неудивительно, если скоро им заинтересуются клубы покрупнее.`),p)}
   if(rnd()<.012+(p.age>30?.012:0)){p.inj=randint(1,6);ev.push(tt(`🤕 ${p.name} jarohat oldi — ${p.inj} hafta o‘ynamaydi`,`🤕 ${p.name} травмирован — пропустит ${p.inj} нед.`));
    cand(s,3,tt(`${p.name} jarohat oldi`,`${p.name} получил травму`),tt(`${c.name} futbolchisi ${p.name} o‘yin davomida jarohat oldi. Shifokorlar uning ${p.inj} hafta maydonga chiqa olmasligini ma’lum qildi.`,`Игрок ${c.name} ${p.name} получил травму по ходу матча. Врачи сообщили, что он пропустит ${p.inj} нед.`),p)}}
  else p.form=r1(Math.max(0,p.form-.5));
  if(p.age<=24&&p.ovr<p.pot&&!p.inj&&rnd()<.16+coach*.05+Math.max(0,p.form-6)*.04+(p.trait==='worker'?.06:0)){p.ovr++;if(p.ovr%5===0)ev.push(tt(`📈 ${p.name} reytingi ${p.ovr} ga yetdi`,`📈 Рейтинг ${p.name} достиг ${p.ovr}`))}
  if(p.age>=31&&rnd()<.07+(p.age-31)*.03)p.ovr--;
  s.bestOvr=Math.max(s.bestOvr||0,p.ovr);
  let t=c?62+(p.sal/Math.max(1,fair(p.ovr))-1)*60*(p.trait==='greedy'?1.5:1)-(p.trait==='greedy'?6:0)+(p.form||p.inj?8:-22)-Math.max(0,p.ovr-6-c.lvl)*4*(p.trait==='star'?2:1)+(p.trait==='loyal'?5:0):p.happy-10;if(p.sp)t+=6;
  p.happy=I(clamp(p.happy+(t-p.happy)*(p.trait==='calm'?.12:.25),0,100));
  if(p.want){if(W(s)>p.want_by){s.clients.splice(s.clients.indexOf(p),1);s.rep=Math.max(0,s.rep-3);const rv=choice(RIVALS);ev.push(tt(`💔 ${p.name} talabi bajarilmadi — u «${rv}»ga o‘tib ketdi`,`💔 Требование ${p.name} не выполнено — он ушёл в «${rv}»`));continue}}
  else if(p.happy<33&&c){p.want=(p.trait==='star'&&p.ovr>c.lvl+2)?'club':(p.sal<fair(p.ovr)*.9||p.trait==='greedy')?'money':'club';p.want_by=W(s)+(p.trait==='loyal'?8:5);
   cand(s,3,tt(`${p.name} noroziligini yashirmayapti`,`${p.name} не скрывает недовольства`),p.want==='money'?tt(`${c.name} futbolchisi ${p.name} jurnalistlarga hozirgi maoshi (${money(p.sal)}/hafta) darajasiga mos emasligini aytdi. Agenti 5 hafta ichida masalani hal qilmasa, futbolchi boshqa agentlikka o‘tishi mumkin.`,`Игрок ${c.name} ${p.name} заявил журналистам, что его зарплата (${money(p.sal)}/нед.) не соответствует уровню. Если агент не решит вопрос за 5 недель, игрок может уйти в другое агентство.`):tt(`${p.name} ${c.name}da o‘sish imkoniyati yo‘qligini ochiq aytdi va kattaroq klubga o‘tish istagini bildirdi. Agentiga 5 hafta muhlat berildi.`,`${p.name} открыто заявил, что в ${c.name} ему некуда расти, и хочет перейти в клуб посильнее. Агенту дано 5 недель.`),p);
   ev.push(`😠 ${p.name}: `+(p.want==='money'?tt('«Menga ko‘proq maosh kerak!»','«Мне нужна зарплата побольше!»'):tt('«Men kattaroq klubda o‘ynashni xohlayman!»','«Я хочу играть в клубе посильнее!»'))+tt(' — 5 hafta muhlat',' — 5 недель'))}
  else if(p.happy<45&&p.trait!=='loyal'&&rnd()<.04){s.clients.splice(s.clients.indexOf(p),1);const rv=choice(RIVALS);ev.push(tt(`🦊 «${rv}» norozi ${p.name}ni o‘ziga og‘dirib oldi!`,`🦊 «${rv}» переманило недовольного ${p.name}!`));
   cand(s,4,tt(`${p.name} agentini almashtirdi`,`${p.name} сменил агента`),tt(`Uzoq kelishmovchiliklardan so‘ng ${p.name} «${rv}» bilan shartnoma imzoladi. Bu agentligingiz uchun og‘ir yo‘qotish.`,`После долгих разногласий ${p.name} подписал контракт с «${rv}». Тяжёлая потеря для вашего агентства.`),p);continue}
  if(c){p.left--;if(p.left===4&&!s.inbox.some(o=>o.renew&&o.cid===p.id)){s.inbox.unshift(mkOffer(s,p,c,true));ev.push(tt(`📝 ${c.name} ${p.name} bilan shartnomani uzaytirmoqchi`,`📝 ${c.name} хочет продлить контракт с ${p.name}`))}
   if(p.left<=0){ev.push(tt(`📭 ${p.name}ning shartnomasi tugadi — endi u erkin agent`,`📭 Контракт ${p.name} истёк — теперь он свободный агент`));closeSeg(s,p,c.name);Object.assign(p,{club:null,sal:0,form:0});if(p.want==='money')p.want=null}}
  const sp=p.sp;
  if(sp){sp.left--;if(sp.left<=0){p.sp=null;ev.push(tt(`🔚 ${p.name}ning «${sp.brand}» homiylik shartnomasi tugadi`,`🔚 Спонсорский контракт ${p.name} с «${sp.brand}» завершён`))}}
  else if(p.ovr>=58&&!s.inbox.some(o=>o.type==='sponsor'&&o.cid===p.id)&&rnd()<.03+.03*s.lv.cm+Math.max(0,p.form-7)*.03){
   const o={id:uid(),type:'sponsor',cid:p.id,brand:choice(BRANDS),weekly:I(fair(p.ovr)*uniform(.25,.6)*(1+.25*s.lv.cm)),weeks:SEASON_WEEKS,exp:W(s)+3};
   s.inbox.unshift(o);ev.push(tt(`🤝 «${o.brand}» ${p.name}ga homiylik taklif qildi`,`🤝 «${o.brand}» предлагает ${p.name} спонсорство`))}
  genOffers(s,p)}
 // national team break
 if(NT_WEEKS.includes(pw)){const called=s.clients.filter(p=>!p.inj&&p.ovr>=68&&(p.ovr>=74||(p.yn&&p.ys/p.yn>=6.7))&&rnd()<.5);
  for(const p of called){if(p.nat&&rnd()<.4)continue;p.caps=(p.caps||0)+1;s.caps=(s.caps||0)+1;p.happy=Math.min(100,p.happy+8);s.rep=Math.min(100,s.rep+.3)}
  if(called.length){const best=called.sort((a,b)=>b.ovr-a.ovr)[0];ev.push(tt(`🇺🇿 Terma jamoaga chaqirildi: ${called.map(p=>p.name).join(', ')}`,`🇺🇿 Вызваны в сборную: ${called.map(p=>p.name).join(', ')}`));
   cand(s,4,tt(`${best.name} milliy terma jamoada!`,`${best.name} в национальной сборной!`),tt(`O‘zbekiston terma jamoasi bosh murabbiyi navbatdagi o‘yinlar uchun tarkibni e’lon qildi. Ro‘yxatda agentligingiz mijozi ${best.name} ham bor — bu uning ${best.caps}-chaqiruvi.${called.length>1?` Yana ${called.length-1} nafar mijozingiz ham chaqirildi.`:''}`,`Главный тренер сборной Узбекистана объявил состав. В списке — клиент вашего агентства ${best.name}, это его ${best.caps}-й вызов.${called.length>1?` Вызваны ещё ${called.length-1} ваших клиента.`:''}`),best)}}
 const inc=income(s),cost=weeklyCost(s);s.cash+=inc-cost;s.earned+=inc;s.se=(s.se||0)+inc;s.last={inc,cost};
 // rival agencies
 const base=2400*1.45**(s.season-1);for(const r of s.rv){r.se+=I(base*r.str*D(s).rival*uniform(.6,1.4));if(rnd()<.05)r.rep=Math.min(100,r.rep+1)}
 for(const b of [...s.bribes])if(W(s)>=b.at){s.bribes.splice(s.bribes.indexOf(b),1);
  if(b.caught){if(b.cid)relAdd(s,b.cid,-3);s.rep=Math.max(0,s.rep-15);s.cash-=b.amt*2;s.scandals=(s.scandals||0)+1;cand(s,6,tt('JANJAL: agentning yashirin kelishuvi fosh bo‘ldi','СКАНДАЛ: тайная сделка агента раскрыта'),tt(`Jurnalistik tekshiruv natijasida agentlik ${b.club} rahbariyatidan yashirin to‘lov olgani aniqlandi. Federatsiya ${money(b.amt*2)} jarima soldi, agentlik obro‘si jiddiy zarar ko‘rdi.`,`Журналистское расследование показало, что агентство получило тайный платёж от руководства ${b.club}. Федерация выписала штраф ${money(b.amt*2)}, репутация агентства серьёзно пострадала.`),null);
   ev.push(tt(`📰 JANJAL! Gazetalar ${b.club} bilan yashirin kelishuvingizni fosh qildi. Obro‘ −15, jarima ${money(b.amt*2)}`,`📰 СКАНДАЛ! Газеты раскрыли тайную сделку с ${b.club}. Репутация −15, штраф ${money(b.amt*2)}`))}}
 s.inbox=s.inbox.filter(o=>o.exp>=W(s));
 if(W(s)-(s.scout_at||0)>=4){refreshScout(s);ev.push(tt('🔎 Skautlaringiz yangi hisobot tayyorladi','🔎 Скауты подготовили новый отчёт'))}
 if(!s.press&&s.clients.length&&rnd()<.14)s.press=mkPress(s);
 if(pw===WINDOWS[0][1]||pw===WINDOWS[1][1])ev.push(tt('🔒 Transfer oynasi yopildi','🔒 Трансферное окно закрылось'));
 s.wk++;if(s.wk>SEASON_WEEKS)ev.push(...seasonEnd(s));
 if(s._cand){publish(s,s._cand,pw,py);delete s._cand}
 for(const e of [...ev].reverse()){const k=e.indexOf(' ');note(s,e.slice(0,k),e.slice(k+1))}
 return ev}
function agencyTable(s){return [...s.rv.map(r=>({name:r.name,se:r.se,rep:r.rep,cl:r.cl,me:false})),{name:tt('Sizning agentligingiz','Ваше агентство'),se:s.se||0,rep:I(s.rep),cl:s.clients.length,me:true}].sort((a,b)=>b.se-a.se)}
function seasonEnd(s){const ev=[tt(`🏁 ${s.season}-mavsum yakunlandi!`,`🏁 ${s.season}-й сезон завершён!`)];
 const tab=agencyTable(s),place=tab.findIndex(x=>x.me)+1;
 if(place===1){s.rivalWins=(s.rivalWins||0)+1;s.rep=Math.min(100,s.rep+3)}else if(place===2)s.rep=Math.min(100,s.rep+1);
 ev.push(tt(`🏆 Agentliklar reytingida ${place}-o‘rin (mavsum daromadi ${money(s.se||0)})`,`🏆 ${place}-е место в рейтинге агентств (доход сезона ${money(s.se||0)})`));
 const best=[...s.clients].sort((a,b)=>(b.yn?b.ys/b.yn:0)-(a.yn?a.ys/a.yn:0))[0];
 cand(s,5,place===1?tt('Yilning eng yaxshi agentligi — sizniki!','Лучшее агентство года — ваше!'):tt(`${yr(s)}-yil mavsumi yakunlandi`,`Сезон ${yr(s)} завершён`),
  tt(`Agentlik mavsumni ${s.clients.length} nafar mijoz bilan, agentliklar reytingida ${place}-o‘rinda yakunladi.`,`Агентство завершило сезон с ${s.clients.length} клиентами и ${place}-м местом в рейтинге агентств.`)+(best&&best.yn?tt(` Mavsumning eng yaxshi mijozi — ${best.name}: ${best.yn} o‘yinda o‘rtacha ${r1(best.ys/best.yn)} baho, ${best.goals} gol.`,` Лучший клиент сезона — ${best.name}: ${best.yn} матчей, средняя оценка ${r1(best.ys/best.yn)}, ${best.goals} голов.`):''),best||null);
 for(const p of [...s.clients]){if(p.goals>=20)s.goals20=(s.goals20||0)+1;if(p.apps>=12&&p.goals>=10){ev.push(tt(`🥇 ${p.name} mavsumda ${p.goals} gol urdi!`,`🥇 ${p.name} забил ${p.goals} голов за сезон!`));s.rep=Math.min(100,s.rep+1)}
  const c=clubOf(p);closeSeg(s,p,c?c.name:null);p.ys=p.yn=0;p.age++;p.goals=p.apps=0;
  if(p.age>=34&&rnd()<(p.age-33)*.3){s.clients.splice(s.clients.indexOf(p),1);ev.push(tt(`👋 ${p.name} ${p.age} yoshida futbolni tark etdi`,`👋 ${p.name} завершил карьеру в ${p.age} лет`))}}
 s.rep=Math.min(100,s.rep+s.clients.filter(p=>p.happy>=60).length/5);
 for(let i=0;i<s.lv.academy;i++){const p=placeAtClub(newPlayer(55,60,16,8));p.cost=0;p.req=0;p.acad=true;s.scout.unshift(p);ev.push(tt(`🎓 Akademiyangizdan iqtidor chiqdi: ${p.name} (${stars(p.pot)}★)`,`🎓 Из вашей академии вышел талант: ${p.name} (${stars(p.pot)}★)`))}
 s.lastTable={season:s.season,rows:tab.map(x=>({name:x.name,se:x.se,me:x.me}))};
 ev.push(...seasonTrophies(s));newTables(s);
 s.se=0;for(const r of s.rv){r.se=0;r.cl=clamp(r.cl+randint(-1,2),2,16)}
 s.season++;s.wk=1;return ev}

// ---- actions
const find=(s,cid)=>s.clients.find(p=>p.id===cid);
function actNext(s){return {ok:true,events:playWeek(s)}}
function actSign(s,pid){const p=[...s.scout,...s.rivals].find(x=>x.id===pid);if(!p)return {error:tt('Bu futbolchi endi mavjud emas','Этот игрок больше недоступен')};
 if(s.clients.length>=slots(s))return {error:tt('Ofisda joy yo‘q. Ofisni kengaytiring yoki kimnidir qo‘yib yuboring','Нет мест в офисе. Расширьте офис или отпустите кого-то')};
 if(s.rep<p.req)return {error:tt(`Bu futbolchi sizni hali tanimaydi: obro‘ ${p.req} kerak (sizda ${I(s.rep)})`,`Игрок вас пока не знает: нужна репутация ${p.req} (у вас ${I(s.rep)})`)};
 if(s.cash<p.cost)return {error:tt(`Pul yetmaydi: ${money(p.cost)} kerak`,`Не хватает денег: нужно ${money(p.cost)}`)};
 s.cash-=p.cost;for(const k of ['cost','req','rival','acad'])delete p[k];p.report={y:yr(s),t:tt(...REPORT[stars(p.pot)])};if(p.happy<55)p.happy=55;
 s.scout=s.scout.filter(x=>x.id!==pid);s.rivals=s.rivals.filter(x=>x.id!==pid);s.clients.push(p);cnt(s,'signs');note(s,'✍️',tt(`${p.name} agentligingiz mijoziga aylandi`,`${p.name} стал клиентом агентства`));
 return {ok:true,msg:tt(`${p.name} bilan agentlik shartnomasi imzolandi!`,`Контракт с ${p.name} подписан!`)}}
function actRescout(s){const fee=3000*(1+s.lv.scout);if(s.cash<fee)return {error:tt(`Pul yetmaydi: ${money(fee)} kerak`,`Не хватает денег: нужно ${money(fee)}`)};s.cash-=fee;refreshScout(s);return {ok:true,msg:tt('Skautlar yangi ro‘yxat tayyorladi','Скауты подготовили новый список')}}
function actPitch(s,cid,clubId){const p=find(s,cid),c=CLUBS[clubId];if(!p||!c)return {error:tt('Topilmadi','Не найдено')};
 if(c.tier>access(s.rep))return {error:tt(`${lgName(c)} klublari bilan gaplashish uchun obro‘ yetmaydi`,`Недостаточно репутации для клубов лиги «${lgName(c)}»`)};
 if(p.club&&!winOpen(s.wk))return {error:tt(`Transfer oynasi yopiq. Keyingi oyna ${nextWin(s.wk)}-haftada ochiladi (erkin agentlarni istalgan vaqtda taklif qilish mumkin)`,`Трансферное окно закрыто. Следующее откроется на ${nextWin(s.wk)}-й неделе (свободных агентов можно предлагать всегда)`)};
 if(p.inj)return {error:tt('Jarohatlangan futbolchini hech kim olmaydi','Травмированного игрока никто не возьмёт')};
 if(s.pitches>=3)return {error:tt('Bu hafta 3 ta qo‘ng‘iroq qildingiz. Keyingi haftani kuting','На этой неделе уже 3 звонка. Ждите следующей недели')};
 if(s.inbox.some(o=>o.type==='offer'&&o.cid===cid&&o.club===clubId))return {error:tt('Bu klubning taklifi allaqachon xabarlaringizda','Предложение этого клуба уже во входящих')};
 s.pitches++;cnt(s,'pitch');const gap=c.lvl-p.ovr;const ch=.75-Math.max(0,gap)*.09-Math.max(0,-gap-8)*.05+(p.form-6)*.08+s.rep/400+relOf(s,c.id)*.02;
 if(p.ovr<c.lvl-8||rnd()>ch)return {ok:true,pitched:false,msg:choice([tt(`${c.name}: «Rahmat, hozircha bizga kerak emas.»`,`${c.name}: «Спасибо, пока не нужно.»`),tt(`${c.name} sport direktori telefonni ko‘tarmadi…`,`Спортивный директор ${c.name} не взял трубку…`),tt(`${c.name}: «${p.name}? Uni yaxshi bilmaymiz.»`,`${c.name}: «${p.name}? Мы его плохо знаем.»`)])};
 const o=mkOffer(s,p,c,false,true);s.inbox.unshift(o);return {ok:true,pitched:true,oid:o.id,msg:tt(`${c.name} qiziqdi va taklif yubordi!`,`${c.name} заинтересовался и прислал предложение!`)}}
function actRelease(s,cid){const p=find(s,cid);if(!p)return {error:tt('Topilmadi','Не найдено')};s.clients=s.clients.filter(x=>x!==p);s.inbox=s.inbox.filter(o=>o.cid!==cid);return {ok:true,msg:tt(`${p.name} bilan hamkorlik tugadi`,`Сотрудничество с ${p.name} завершено`)}}
function actOffer(s,oid,act,pct){const o=s.inbox.find(x=>x.id===oid&&x.type==='offer');if(!o)return {error:tt('Bu taklif endi amal qilmaydi','Это предложение больше не действует')};
 const p=find(s,o.cid),c=CLUBS[o.club];if(!p){s.inbox=s.inbox.filter(x=>x!==o);return {error:tt('Futbolchi endi sizning mijozingiz emas','Игрок больше не ваш клиент')}}
 if(act==='reject'){s.inbox=s.inbox.filter(x=>x!==o);if(!o.renew&&rnd()<.5)relAdd(s,c.id,-1);return {ok:true,result:'reject'}}
 if(!o.renew&&p.club&&!winOpen(s.wk))return {error:tt('Transfer oynasi yopilgan','Трансферное окно закрыто')};
 if(act==='counter'){if(![10,20,35,50].includes(pct))return {error:tt('Foizni tanlang','Выберите процент')};const ask=I(o.sal*(1+pct/100));
  if(ask<=o.max){o.sal=ask;return signDeal(s,o,p,c)}
  const walk=.3+.2*o.round+(ask/o.max-1)*1.2;if(o.round>=2||rnd()<walk){s.inbox=s.inbox.filter(x=>x!==o);relAdd(s,c.id,-1);return {ok:true,result:'walk',say:say('walk')}}
  o.round++;o.sal=Math.max(o.sal+1,I(o.sal+(o.max-o.sal)*uniform(.35,.85)));return {ok:true,result:'counter',say:say('counter')}}
 if(act==='bribe'){if(!o.bribe)return {error:tt('Bunday taklif yo‘q','Такого предложения нет')};const b=o.bribe;o.sal=I(o.sal*.9);s.cash+=b;s.bribed=(s.bribed||0)+1;
  s.bribes.push({cid:c.id,amt:b,club:c.name,at:W(s)+randint(2,10),caught:rnd()<.3});const r=signDeal(s,o,p,c,true);r.bribe=b;return r}
 if(act==='accept')return signDeal(s,o,p,c);return {error:tt('Noma’lum harakat','Неизвестное действие')}}
function signDeal(s,o,p,c,bribed=false){const m=mood(p,c,o.sal)-(bribed?15:0);
 if(m<30&&!bribed)return {ok:true,result:'player_no',say:tt(`${p.name}: «${c.name}? Bu shartlarga rozi emasman!»`,`${p.name}: «${c.name}? На таких условиях я не согласен!»`)};
 s.inbox=s.inbox.filter(x=>x.id!==o.id);const old=clubOf(p);
 if(!o.renew){closeSeg(s,p,old?old.name:null);p.sf=o.fee}
 Object.assign(p,{club:c.id,sal:o.sal,left:o.yrs*SEASON_WEEKS,happy:Math.max(m,40)});
 if(!o.renew){s.maxTier=Math.max(s.maxTier||0,c.tier);publish(s,{h:tt(`RASMAN: ${p.name} — ${c.name} futbolchisi`,`ОФИЦИАЛЬНО: ${p.name} — игрок ${c.name}`),
  b:tt(`${lgName(c)} klubi ${c.name} ${old?old.name+' klubidan ':''}${p.age} yoshli ${posn(p.pos)} ${p.name}ni ${o.fee?money(o.fee)+' evaziga ':''}sotib oldi. Shartnoma ${o.yrs} yilga mo‘ljallangan, futbolchi haftasiga ${money(o.sal)} maosh oladi. Agent bitimni «karyeradagi eng muhim qadam» deb atadi.`,
   `Клуб ${c.name} (${lgName(c)}) ${o.fee?'за '+money(o.fee)+' ':''}приобрёл ${p.age}-летнего игрока (${posn(p.pos)}) ${p.name}${old?' из '+old.name:''}. Контракт рассчитан на ${o.yrs} г., зарплата — ${money(o.sal)} в неделю. Агент назвал сделку «самым важным шагом в карьере».`),face:p.id})}
 if(p.want==='money'&&o.sal>=fair(p.ovr)*.9)p.want=null;if(p.want==='club'&&(!old||c.lvl>=old.lvl+3))p.want=null;
 s.cash+=o.afee;s.earned+=o.afee;s.se=(s.se||0)+o.afee;s.deals++;relAdd(s,c.id,bribed?2:1);if(!o.renew){s.rep=Math.min(100,s.rep+.3+c.tier*.2);p.form=0;s.sold=(s.sold||0)+1}
 if(!bribed&&o.bribe){s.rep=Math.min(100,s.rep+1);s.honest=(s.honest||0)+1}
 note(s,'🤝',`${p.name} → ${c.flag} ${c.name}: ${money(o.sal)}/${tt('hafta','нед.')}, ${o.yrs} ${tt('yil','г.')}`+(o.fee?`, ${tt('transfer','трансфер')} ${money(o.fee)}`:''));
 return {ok:true,result:'deal',say:say('yes'),afee:o.afee,weekly:I(o.sal*COMM),up:I((o.sal/o.start-1)*100)}}
function actSponsor(s,oid,yes){const o=s.inbox.find(x=>x.id===oid&&x.type==='sponsor');if(!o)return {error:tt('Bu taklif endi amal qilmaydi','Это предложение больше не действует')};
 s.inbox=s.inbox.filter(x=>x!==o);const p=find(s,o.cid);if(!yes||!p)return {ok:true,msg:tt('Homiylik rad etildi','Спонсорство отклонено')};
 p.sp={brand:o.brand,weekly:o.weekly,left:o.weeks};p.happy=Math.min(100,p.happy+10);s.sponsors=(s.sponsors||0)+1;note(s,'🤝',`${p.name} × «${o.brand}»: ${money(o.weekly)}/${tt('hafta','нед.')}`);
 return {ok:true,msg:tt(`Homiylik imzolandi! Sizga har hafta +${money(o.weekly*COMM)}`,`Спонсорство подписано! Вам +${money(o.weekly*COMM)} в неделю`)}}
function actRaise(s,cid){const p=find(s,cid);if(!p||!clubOf(p))return {error:tt('Topilmadi','Не найдено')};if(p.raised===W(s))return {error:tt('Bu hafta allaqachon gaplashdingiz','На этой неделе вы уже говорили')};
 p.raised=W(s);const c=clubOf(p),f=fair(p.ovr);if(p.sal>=f*1.05)return {ok:true,msg:tt(`${c.name}: «U allaqachon yaxshi maosh oladi!»`,`${c.name}: «Он и так хорошо получает!»`)};
 if(rnd()<.35+s.rep/200+(p.form-6)*.1){p.sal=I(Math.max(p.sal,f*uniform(.95,1.12)));p.happy=Math.min(100,p.happy+15);if(p.want==='money')p.want=null;return {ok:true,good:true,msg:tt(`${c.name} rozi bo‘ldi! Yangi maosh: ${money(p.sal)}/hafta`,`${c.name} согласен! Новая зарплата: ${money(p.sal)}/нед.`)}}
 p.happy=Math.max(0,p.happy-5);return {ok:true,msg:tt(`${c.name} maoshni oshirishdan bosh tortdi`,`${c.name} отказался повышать зарплату`)}}
function actUpgrade(s,k){if(!STAFF[k])return {error:tt('Topilmadi','Не найдено')};const lv=s.lv[k],pr=STAFF[k][2];if(lv>=pr.length)return {error:tt('Eng yuqori daraja','Максимальный уровень')};
 if(s.cash<pr[lv])return {error:tt(`Pul yetmaydi: ${money(pr[lv])} kerak`,`Не хватает денег: нужно ${money(pr[lv])}`)};s.cash-=pr[lv];s.lv[k]++;if(k==='scout')refreshScout(s);return {ok:true,msg:`${tt(...STAFF[k][0])}: ${s.lv[k]+(k==='academy'?0:1)}-${tt('daraja','уровень')}!`}}
function actBuy(s,item){const it=LUX.find(x=>x[0]===item);if(!it)return {error:tt('Topilmadi','Не найдено')};if(s.lux.includes(item))return {error:tt('Bu sizda bor','Это у вас уже есть')};
 if(s.cash<it[3])return {error:tt(`Pul yetmaydi: ${money(it[3])} kerak`,`Не хватает денег: нужно ${money(it[3])}`)};s.cash-=it[3];s.lux.push(item);s.rep=Math.min(100,s.rep+1);note(s,'💎',tt(`Siz ${it[1]} sotib oldingiz!`,`Вы купили: ${it[2]}!`));return {ok:true,msg:tt(`${it[1]} — endi sizniki!`,`${it[2]} — теперь ваше!`)}}
function actRetire(s){if(worth(s)<RETIRE_AT)return {error:tt(`Nafaqaga chiqish uchun boylik ${money(RETIRE_AT)} bo‘lishi kerak`,`Для выхода на пенсию нужно состояние ${money(RETIRE_AT)}`)};
 const n=s.retired+1,ns=newState(1+n,s.lang);ns.retired=n;ns.ach=s.ach.slice();ns.tg=s.tg;ns.sfx=s.sfx;ns.hof=[...(s.hof||[]),{n,worth:worth(s),seasons:s.season,deals:s.deals}];
 return {ok:true,new:ns,msg:tt(`Tabriklaymiz! Siz ${n}-marta boy bo‘lib nafaqaga chiqdingiz. Yangi karyera ${money(ns.cash)} bilan boshlanadi.`,`Поздравляем! Вы ${n}-й раз ушли на пенсию богатым. Новая карьера начинается с ${money(ns.cash)}.`)}}

// ---- achievements
const ACH=[
 ['deal1','Birinchi bitim','Первая сделка','Birinchi shartnomani imzolang','Подпишите первый контракт',s=>s.deals>=1],
 ['deal10','Tajribali muzokarachi','Опытный переговорщик','10 ta bitim','10 сделок',s=>s.deals>=10],
 ['deal50','Bitimlar ustasi','Мастер сделок','50 ta bitim','50 сделок',s=>s.deals>=50],
 ['tier3','Bosfor sari','К Босфору','Mijozni Turkiya ligasiga joylang','Устройте клиента в Турцию',s=>s.maxTier>=3],
 ['tier6','Yevropa eshigi','Двери Европы','Mijozni Fransiya ligasiga joylang','Устройте клиента во Францию',s=>s.maxTier>=6],
 ['tier10','Angliyaga yo‘l','Путь в Англию','Mijozni Angliya ligasiga joylang','Устройте клиента в Англию',s=>s.maxTier>=10],
 ['sp1','Birinchi homiy','Первый спонсор','Homiylik shartnomasini imzolang','Подпишите спонсорский контракт',s=>s.sponsors>=1],
 ['sp10','Reklama yulduzi','Рекламная звезда','10 ta homiylik','10 спонсорств',s=>s.sponsors>=10],
 ['ovr80','Katta iqtidor','Большой талант','Mijoz reytingi 80 ga yetsin','Рейтинг клиента — 80',s=>s.bestOvr>=80],
 ['ovr90','Jahon yulduzi','Звезда мирового уровня','Mijoz reytingi 90 ga yetsin','Рейтинг клиента — 90',s=>s.bestOvr>=90],
 ['w250k','Chorak million','Четверть миллиона','Boylik $250K','Состояние $250K',s=>worth(s)>=250e3],
 ['w1m','Millioner','Миллионер','Boylik $1M','Состояние $1M',s=>worth(s)>=1e6],
 ['w5m','Katta o‘yinchi','Крупный игрок','Boylik $5M','Состояние $5M',s=>worth(s)>=5e6],
 ['w20m','Magnat','Магнат','Boylik $20M','Состояние $20M',s=>worth(s)>=20e6],
 ['w50m','Afsonaviy boylik','Легендарное богатство','Boylik $50M','Состояние $50M',s=>worth(s)>=50e6],
 ['cl8','Katta agentlik','Большое агентство','8 ta mijoz','8 клиентов',s=>s.clients.length>=8],
 ['cl16','To‘la ofis','Полный офис','16 ta mijoz','16 клиентов',s=>s.clients.length>=16],
 ['honest3','Halol agent','Честный агент','3 marta porani rad eting','Откажитесь от взятки 3 раза',s=>s.honest>=3],
 ['bribe1','Qora pul','Чёрные деньги','Pora oling','Возьмите взятку',s=>s.bribed>=1],
 ['scandal','Janjalli agent','Скандальный агент','Janjalga qoling','Попадите в скандал',s=>s.scandals>=1],
 ['caps1','Terma jamoa','Сборная','Mijozingiz terma jamoaga chaqirilsin','Клиента вызовут в сборную',s=>s.caps>=1],
 ['caps10','Terma jamoa yetkazuvchisi','Поставщик сборной','10 ta terma chaqiruv','10 вызовов в сборную',s=>s.caps>=10],
 ['rival1','Yilning agentligi','Агентство года','Mavsumni reytingda 1-o‘rinda yakunlang','Завершите сезон на 1-м месте',s=>s.rivalWins>=1],
 ['goals20','Gol mashinasi','Голевая машина','Mijoz mavsumda 20 gol ursin','Клиент забьёт 20 голов за сезон',s=>s.goals20>=1],
 ['season5','Faxriy','Ветеран','5-mavsumga yeting','Дойдите до 5-го сезона',s=>s.season>=5],
 ['season10','Tirik afsona','Живая легенда','10-mavsumga yeting','Дойдите до 10-го сезона',s=>s.season>=10],
 ['jet','Osmondagi agent','Агент в небе','Shaxsiy samolyot sotib oling','Купите частный самолёт',s=>s.lux.includes('jet')],
 ['staff','To‘liq jamoa','Полная команда','Barcha xodimlarni maksimal darajaga chiqaring','Прокачайте весь персонал до максимума',s=>Object.keys(STAFF).every(k=>s.lv[k]>=STAFF[k][2].length)],
 ['retire','Nafaqa','Пенсия','Boy bo‘lib nafaqaga chiqing','Уйдите на пенсию богатым',s=>s.retired>=1],
];
function achievements(s){const out=[];s.best=Math.max(s.best||0,worth(s));s.ach=s.ach||[];
 for(const a of ACH)if(!s.ach.includes(a[0])&&a[5](s)){s.ach.push(a[0]);out.push(tt(`Yutuq: «${a[1]}»`,`Достижение: «${a[2]}»`))}return out}

// ---- public view
function pubPlayer(s,p){const c=clubOf(p);const d={};for(const k of ['id','name','pos','age','ovr','sal','left','happy','form','goals','apps','want','cost','req','rival','acad','caps','inj'])d[k]=p[k]??null;
 Object.assign(d,{stars:stars(p.pot),value:value(p),fair:fair(p.ovr),club:c?{id:c.id,name:c.name,flag:c.flag,lvl:c.lvl,league:lgName(c)}:null,sp:p.sp||null});
 if(p.want)d.want_left=p.want_by-W(s);
 d.avg=p.yn?r1(p.ys/p.yn):null;d.posn=posn(p.pos);d.hist=(p.hist||[]).slice();if(p.sa||p.sf)d.hist.push({y:yr(s),club:c?c.name:tt('Klubsiz','Без клуба'),fee:p.sf||0,apps:p.sa||0,avg:p.sn?r1(p.ss/p.sn):null,now:true});
 d.report=p.report||null;d.end=c?yr(s)+Math.floor((s.wk-1+p.left)/SEASON_WEEKS):null;if(s.clients.includes(p)){d.interested=interested(s,p);d.last=p.last||null}
 d.offers=s.inbox.filter(o=>o.cid===p.id).length;d.trait=p.trait?{k:p.trait,n:tt(TRAITS[p.trait][0],TRAITS[p.trait][1]),d:tt(TRAITS[p.trait][2],TRAITS[p.trait][3])}:null;d.nat=p.nat||null;d.tro=(p.tro||[]).length;
 if(c)d.rel=relOf(s,c.id);return d}
function pubInbox(s,o){const p=find(s,o.cid);if(!p)return null;const d={...o};delete d.max;d.left=o.exp-W(s);d.player={name:p.name,ovr:p.ovr,pos:p.pos,sal:p.sal};
 if(o.type==='offer'){const c=CLUBS[o.club];d.clubd={name:c.name,flag:c.flag,lvl:c.lvl,league:lgName(c)};d.mood=mood(p,c,o.sal);d.rel=relOf(s,c.id)}
 if(o.type==='auction')d.bids=o.bids.map(b=>{const c=CLUBS[b.club];return {club:c.name,flag:c.flag,lvl:c.lvl,league:lgName(c),sal:b.sal,fee:b.fee,afee:b.afee,yrs:b.yrs,out:!!b.out,mood:mood(p,c,b.sal),rel:relOf(s,c.id)}});
 return d}
function view(s){const acc=access(s.rep);return {lang:LANG,year:yr(s),papers:s.papers||[],fresh:s.fresh||null,cash:s.cash,worth:worth(s),rep:I(s.rep),title:title(s.rep),season:s.season,wk:s.wk,weeks:SEASON_WEEKS,
 win:winOpen(s.wk),nextWin:nextWin(s.wk),winEnd:winEnd(s.wk),slots:slots(s),cost:weeklyCost(s),income:income(s),
 last:s.last||null,earned:s.earned,deals:s.deals,retired:s.retired,retire_at:RETIRE_AT,clients:s.clients.map(p=>pubPlayer(s,p)),inbox:s.inbox.map(o=>pubInbox(s,o)).filter(Boolean),
 scout:s.scout.map(p=>pubPlayer(s,p)),rivals:s.rivals.map(p=>pubPlayer(s,p)),rescout:3000*(1+s.lv.scout),pitches:3-s.pitches,log:s.log.slice(0,20),access:acc,
 leagues:LEAGUES.map(([id,lu,lr,flag,tier])=>({id,name:tt(lu,lr),flag,tier,open:tier<=acc,need:(tier-1)*9,clubs:[0,1,2,3].map(i=>CLUBS[id+i])})),
 staff:Object.entries(STAFF).map(([k,v])=>({k,name:tt(...v[0]),what:tt(...v[1]),lv:s.lv[k]+(k==='academy'?0:1),price:s.lv[k]<v[2].length?v[2][s.lv[k]]:null})),
 lux:LUX.map(([id,u,r,price])=>({id,name:tt(u,r),price,own:s.lux.includes(id)})),pct:[10,20,35,50],
 agencies:agencyTable(s),diff:s.diff||'normal',diffName:tt(...D(s).n),press:s.press?{q:s.press.q,opts:s.press.opts.map(o=>o.t)}:null,daily:dailyView(s),
 tables:LEAGUES.map(([lg,lu,lr,flag,tier])=>({lg,name:tt(lu,lr),flag,tier,rows:table(s,lg),mine:s.clients.filter(p=>p.club&&CLUBS[p.club].lg===lg).map(p=>p.club)})),
 cup:s.cup?{rounds:s.cup.rounds.map(r=>({k:r.k,res:r.res.map(x=>({a:CLUBS[x.a].name,b:CLUBS[x.b].name,x:x.x,y:x.y,pen:x.pen}))})),winner:s.cup.winner?CLUBS[s.cup.winner].name:null}:null,
 regions:Object.entries(REGIONS).map(([k,R])=>({k,name:tt(...R.n),flag:R.flag,cost:I(R.cost*(1+.3*s.lv.scout))})),tripIn:Math.max(0,4-(W(s)-(s.tripAt??-99))),rels:s.rel||{},lastTable:s.lastTable||null,sfx:s.sfx!==false,tg:s.tg||null,
 achList:ACH.map(a=>({id:a[0],name:tt(a[1],a[2]),desc:tt(a[3],a[4]),got:(s.ach||[]).includes(a[0])})),
 stats:{best:s.best||0,weeks:s.weeks||0,goals:s.goals||0,sold:s.sold||0,earned:s.earned,hof:s.hof||[],caps:s.caps||0,sponsors:s.sponsors||0}}}

// ---- local "API" (saqlash telefon xotirasida)
const SAVE=(typeof window!=='undefined'&&window.TGMODE)?'futbol-agenti-tg':'futbol-agenti-v1';
function gLoad(){try{const t=localStorage.getItem(SAVE);if(t){const s=migrate(JSON.parse(t));LANG=s.lang||'uz';return s}}catch(e){}return newState()}
function gSave(s){try{localStorage.setItem(SAVE,JSON.stringify(s))}catch(e){}}
function exportSave(){return btoa(unescape(encodeURIComponent(JSON.stringify(GS))))}
function importSave(code){try{const s=migrate(JSON.parse(decodeURIComponent(escape(atob(code.trim())))));if(!s||!s.clients||!s.lv)throw 0;GS=s;LANG=s.lang||'uz';gSave(GS);return true}catch(e){return false}}
let GS=gLoad();
function gameApi(a,b={}){let res={};const s=GS;
 switch(a){case 'ag':break;case 'ag_next':res=actNext(s);break;case 'ag_sign':res=actSign(s,b.id);break;case 'ag_scout':res=actRescout(s);break;
  case 'ag_pitch':res=actPitch(s,b.cid,b.club);break;case 'ag_release':res=actRelease(s,b.cid);break;case 'ag_offer':res=actOffer(s,b.oid,b.act,+b.pct||0);break;
  case 'ag_sponsor':res=actSponsor(s,b.oid,!!b.yes);break;case 'ag_raise':res=actRaise(s,b.cid);break;case 'ag_up':res=actUpgrade(s,b.k);break;case 'ag_buy':res=actBuy(s,b.id);break;
  case 'ag_retire':res=actRetire(s);if(res.new){GS=res.new;delete res.new}break;
  case 'ag_reset':GS=newState(1,s.lang,b.diff);GS.tg=s.tg;GS.sfx=s.sfx;break;case 'ag_press':res=actPress(s,+b.i);break;case 'ag_auction':res=actAuction(s,b.oid,b.act,+b.i);break;case 'ag_trip':res=actTrip(s,b.reg);break;case 'ag_seen':s.fresh=null;break;
  case 'ag_lang':LANG=b.lang==='ru'?'ru':'uz';s.lang=LANG;break;case 'ag_sfx':s.sfx=!!b.on;break;case 'ag_tg':s.tg=b.tg||null;break;
  default:return {error:'?'}}
 if(res.error)return res;const ach=achievements(GS);const dl=dailyCheck(GS,b.today||localDay());gSave(GS);return Object.assign(view(GS),res,{ach,dailyDone:dl})}
function localDay(){const d=new Date();return d.getFullYear()+'-'+(d.getMonth()+1)+'-'+d.getDate()}
if(typeof module!=='undefined')module.exports={newState,playWeek,actNext,actSign,actPitch,actOffer,actSponsor,actRaise,actUpgrade,actBuy,actRetire,actRescout,actRelease,view,worth,achievements,CLUBS,CLUBL,STAFF,LUX,access,slots,find,clubOf,money,setLang:l=>LANG=l,mkOffer,winOpen,actPress,actAuction,actTrip,dailyCheck,table};
