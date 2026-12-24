import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {publicationAssets} from './gateway-page.mjs';
import {bundleReview} from './bundle.mjs';

const read=name=>readFile(new URL(name,import.meta.url));
const logo=await read('../../marketing/finder-logos/master.png');
const catalog=JSON.parse(await read('institutions.json'));
const {assets,offline}=await publicationAssets(logo);
test('campus IDs bind to exact URLs and hold categories stay outside the publishing picker',()=>{
  assert.equal(catalog.length,187);
  const ids=new Set();
  for(const [index,c] of catalog.entries()){
    assert.equal(c.id,String(index+1).padStart(3,'0'));
    assert.equal(c.profile,'https://r1-research-finder.johnetordoff.chatgpt.site/campus/'+c.id+'/');
    assert.ok(c.repositories.some(r=>r.guide),c.id);
    for(const d of c.discovery)assert.ok(!offline.includes(d.id));
    for(const r of c.repositories){
      assert.equal(r.id,c.id+'-'+createHash('sha256').update(r.url).digest('hex').slice(0,12));
      assert.ok(!ids.has(r.id)); ids.add(r.id);
      assert.ok(['repository','collection'].includes(r.scope));
      assert.ok(['api','mediated','manual','unverified'].includes(r.route),r.id);
      for(const dest of [r.url,r.guide].filter(Boolean)){
        const u=new URL(dest);
        assert.equal(u.protocol,'https:');
        assert.match(u.hostname,/^[a-z0-9.-]+\.[a-z]+$/);
        assert.ok(!u.username && !u.password && !u.port);
        assert.match(u.search,/^(?:\?g=\d+(?:&p=\d+)?)?$/);
        assert.match(u.hash,/^(?:#page=\d+)?$/);
      }
    }
  }
  assert.equal(ids.size,305);
});
test('each deposit route has a label in every language and shows for the selected destination',async()=>{
  const locales=JSON.parse(await read('gateway-labels.json'));
  const source=String(await read('gateway.js'));
  const key=source.match(/el\(info,'p',t\[('route'\+[^\]]+(?:\[0\][^\]]*)?)\]\)/)[1];
  const label=new Function('selected','return '+key);
  for(const route of new Set(catalog.flatMap(c=>c.repositories.map(r=>r.route))))
    for(const [name,t] of Object.entries(locales))assert.ok(t[label({route})]?.trim(),name+' '+route);
});
test('six interface languages and a self-contained offline build with a matching CSP',async()=>{
  const locales=JSON.parse(await read('gateway-labels.json'));
  assert.deepEqual(Object.keys(locales).sort(),['ar','en','es','fr','ru','zh-hans']);
  for(const t of Object.values(locales)){
    assert.deepEqual(Object.keys(t).sort(),Object.keys(locales.en).sort());
    assert.ok(Object.values(t).every(v=>v.trim()));
  }
  const script=offline.match(/<script>([\s\S]+?)<\/script>/)[1];
  const hash=createHash('sha256').update(script).digest('base64');
  assert.ok(offline.includes("script-src 'sha256-"+hash+"'"));
  assert.doesNotMatch(script,/\b(?:fetch|sendBeacon|XMLHttpRequest|localStorage|sessionStorage)\b|innerHTML/);
  assert.doesNotMatch(offline,/<script [^>]*src=/);
  assert.ok(offline.includes("default-src 'none'"));
});
test('review routes serve public static assets without any external reads or telemetry',async()=>{
  const bundle=await bundleReview();
  const mod=await import('data:text/javascript;base64,'+Buffer.from(bundle+'\nexport {reviewRoute};').toString('base64'));
  const route=(path,opts)=>mod.reviewRoute(new Request('https://example.org'+path,opts));
  for(const [path,[mime,body]] of Object.entries(assets)){
    const response=await route(path);
    assert.equal(response.status,200);
    assert.equal(response.headers.get('content-type'),mime);
    assert.equal(response.headers.get('referrer-policy'),'no-referrer');
    assert.equal(await response.text(),body);
    assert.equal((await route(path,{method:'POST'})).status,404);
    assert.equal((await route(path+'?study=private')).status,400);
  }
  assert.match(await (await route('/review')).text(),/href="\/review\/publish"/);
});
