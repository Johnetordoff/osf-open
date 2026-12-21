const byId=id=>document.getElementById(id);
const locale=byId('locale');
const requested=navigator.language.split('-')[0];
locale.value=requested==='zh'?'zh-hans':Object.hasOwn(locales,requested)?requested:'en';
function hashChoice(){
  const id=location.hash.slice(1);
  return /^[0-9]{3}(?:-[0-9a-f]{12})?$/.test(id)?id:'';
}
let gateway;
function language(){
  const prior=gateway?.snapshot();
  const t=locales[locale.value];
  document.documentElement.lang=locale.value;
  document.documentElement.dir=locale.value==='ar'?'rtl':'ltr';
  document.title='Study Ledger · '+t.heading;
  byId('heading').textContent=t.heading;
  byId('intro').textContent=t.intro;
  const counts={en:['institutions','destinations'],es:['instituciones','destinos'],
    fr:['établissements','destinations'],ar:['مؤسسة','وجهة'],ru:['учреждений','вариантов размещения'], 'zh-hans':['所机构','个目标']};
  const [a,b]=counts[locale.value];
  byId('counts').textContent=institutions.length+' '+a+' · '+institutions.reduce((n,c)=>n+c.repositories.length,0)+' '+b;
  gateway=mountGateway(byId('picker'),{institutions,labels:t,initial:prior?.id??hashChoice(),prior});
}
locale.onchange=language;
language();
window.addEventListener('hashchange',()=>gateway.choose(hashChoice()));
