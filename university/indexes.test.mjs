import test from 'node:test';
import assert from 'node:assert/strict';
import {indexed} from '../plugins/finder-for-university-repositories/scripts/indexes.mjs';
import {transport} from '../plugins/finder-for-university-repositories/scripts/http.mjs';

const alex={route:'OpenAlex',id:'S123'};
const aire={route:'OpenAIRE',id:'opendoar____::abc'};
const args={query:'river & soil',limit:1};
const location={source:{id:'https://openalex.org/S123',type:'repository'},landing_page_url:'http://hdl.handle.net/2433/123'};
const hit={id:'https://openalex.org/W10',display_name:'<b>River</b>',locations:[location]};
const product={id:'doi_________::abc',mainTitle:'River',instances:[{hostedBy:{key:aire.id}}]};

test('OpenAlex filters on location and verifies the same ID on read',async()=>{
  const [match]=await indexed(alex,args,async link=>{
    const url=new URL(link);
    assert.equal(url.origin,'https://api.openalex.org');
    assert.equal(url.searchParams.get('filter'),'locations.source.id:S123');
    assert.equal(url.searchParams.get('search'),args.query);
    return {results:[hit]};
  });
  assert.equal(match.resolver,'https://hdl.handle.net/2433/123');
  assert.equal(match.title,'River');
  assert.deepEqual(await indexed(alex,{id:match.id},async()=>hit),[match]);
  await assert.rejects(indexed(alex,{id:'W11'},async()=>hit),/schema/);
  await assert.rejects(indexed({...alex,id:'S124'},{id:match.id},async()=>hit),/schema/);
  assert.deepEqual(await indexed(alex,args,async()=>({results:[]})),[]);
});

test('ignore unrelated locations, file and signed links, and malformed IDs',async()=>{
  for(const landing_page_url of ['https://example.com/file.pdf','https://doi.org/10.1234/test?token=foo',
      'https://hdl.handle.net/1234/../private', 'https://doi.org@invalid.com/10.1234/abc']){
    const [r]=await indexed(alex,{id:'W10'},async()=>({...hit,locations:[{...location,landing_page_url},
      {...location,source:{id:'https://openalex.org/S222',type:'repository'}}]}));
    assert.equal(r.resolver,null);
  }
  for(const id of ['W1#test','../../','S123',null]) await assert.rejects(indexed(alex,{id},()=>assert.fail()),/invalid/);
  for(const results of [null,[hit,hit],[{...hit,display_name:''}],[{...hit,locations:[{source:{...location.source,type:'journal'}}]}]])
    await assert.rejects(indexed(alex,args,async()=>({results})),/schema/);
});

test('OpenAIRE hostedBy is mandatory even when keywords or author affiliations match',async()=>{
  const [r]=await indexed(aire,args,async link=>{
    assert.equal(new URL(link).searchParams.get('filter'),'instances.hostedBy.key:'+aire.id);
    return {results:[product]};
  });
  assert.equal(r.id,product.id);
  assert.deepEqual(await indexed(aire,{id:r.id},async()=>product),[r]);
  await assert.rejects(indexed(aire,{id:'other::wrong'},async()=>product),/schema/);
  await assert.rejects(indexed(aire,{id:r.id},async()=>({...product,instances:[]})),/schema/);
  await assert.rejects(indexed(aire,{id:'https://evil.invalid/'},()=>assert.fail()),/invalid/);
});

test('fixed origins, timeouts, bounded payload and cooldown on throttle',async()=>{
  const url='https://api.openalex.org/works/W1';
  let calls=0;
  const read=transport(async (href,opts)=>{
    calls++;
    assert.equal(href,url);
    assert.equal(opts.redirect,'manual');
    assert.equal(opts.method,'GET');
    assert.equal(opts.credentials,'omit');
    assert.ok(opts.signal);
    return new Response(null,{status:429,headers:{'Retry-After':'7200'}});
  });
  for(const unsafe of ['https://other.invalid/works/W1','https://me@api.openalex.org/works/W1',url+'#bad',url.replace('/works','/sources')])
    await assert.rejects(read('OpenAlex',unsafe),/invalid/);
  await assert.rejects(read('OpenAlex',url),/busy/);
  await assert.rejects(read('OpenAlex',url),/busy/);
  assert.equal(calls,1);
  for(const [code,body,error] of [[302,'',/redirect/],[403,'',/unavailable/],[200,'bad',/schema/],[200,' '.repeat(4194305),/size/]]){
    const access=transport(async()=>new Response(body,{status:code,headers:{'content-type':'application/json'}}));
    await assert.rejects(access('OpenAlex',url),error);
  }
  const healthy=transport(async()=>Response.json(hit));
  assert.deepEqual(await healthy('OpenAlex',url),hit);
});
