import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {readFileSync} from 'node:fs';
import app from './dist/server/index.js';
const db=new DatabaseSync(':memory:');db.exec(readFileSync('drizzle/0000_registry.sql','utf8'));
const DB={prepare:sql=>({bind:(...a)=>({run:()=>db.prepare(sql).run(...a),first:()=>db.prepare(sql).get(...a)})})};
const src=readFileSync('worker/adapters.js','utf8');const configs=[...src.matchAll(/ (\w+):\{key:'(\d+)',slug:'([^']+)',school:'([^']+)',host:'([^']+)',series:'([^']+)',title:'([^']+)'\}/g)].map(m=>({path:m[1],key:m[2],slug:m[3],school:m[4],host:m[5],series:m[6]}));assert.equal(configs.length,7);
let active,mode='good',calls=0;
const body=(c,id='1001',series=c.series)=>'<record><header><identifier>oai:'+c.host+':'+series+'-'+id+'</identifier><setSpec>publication:'+series+'</setSpec></header><metadata><oai_dc:dc xmlns:oai_dc="http://www.openarchives.org/OAI/2.0/oai_dc/" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Water &amp; research</dc:title><dc:identifier>https://'+c.host+'/'+series+'/1</dc:identifier></oai_dc:dc></metadata></record>';
globalThis.fetch=async(url)=>{
 calls++;assert.equal(new URL(url).host,active.host);
 if(mode==='throttle')return new Response('',{status:429,headers:{'Retry-After':'7200'}});
 const u=new URL(url),op=u.searchParams.get('verb');if(op==='ListRecords'&&!u.searchParams.has('resumptionToken'))assert.equal(u.searchParams.get('set'),'publication:'+active.series);
 if(mode==='dtd')return new Response('<!DOCTYPE oai><OAI-PMH/>');
 const content=mode==='scope'?body(active,'1001','other'):body(active);
 return new Response('<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><'+op+'>'+content+(op==='ListRecords'?'<resumptionToken>abc123</resumptionToken>':'')+'</'+op+'></OAI-PMH>');
};
const reset=()=>db.exec('DELETE FROM direct_rate; DELETE FROM provider_hold;');
const req=(c,method,params={},headers={},id=1)=>app.fetch(new Request('https://example.invalid/'+c.path+'/mcp',{method:'POST',headers:{'content-type':'application/json',...headers},body:JSON.stringify({jsonrpc:'2.0',...(id===null?{}:{id}),method,params})}),{DB});
for(const c of configs){
 active=c; reset();let r=(await(await req(c,'initialize',{protocolVersion:'2025-11-25'})).json()).result;assert.equal(r.serverInfo.name,c.slug);
 assert.equal((await req(c,'notifications/initialized',{}, {},null)).status,202);
 r=(await(await req(c,'tools/list')).json()).result;assert.equal(r.tools.length,2);assert.ok(r.tools.every(t=>t.annotations.readOnlyHint));
 assert.equal((await req(c,'tools/list',{},{origin:'https://bad.invalid'})).status,403);
 for(const locale of ['en','es','fr','ar','zh','ru']){
  reset();const s=(await(await req(c,'tools/call',{name:'search',arguments:{query:'water',locale}},{'x-finder-test':'registry-qa'})).json()).result;
  assert.equal(s.isError,false,JSON.stringify(s));assert.equal(s.structuredContent.locale,locale);assert.equal(s.structuredContent.count,1);assert.equal(s.structuredContent.records[0].title,'Water & research');
  reset();const l=(await(await req(c,'tools/call',{name:'lookup',arguments:{id:s.structuredContent.records[0].id,locale}},{'x-finder-test':'registry-qa'})).json()).result;assert.equal(l.structuredContent.records[0].url,s.structuredContent.records[0].url);
  reset();const pg=(await(await req(c,'tools/call',{name:'search',arguments:{query:'water',locale,continuation:s.structuredContent.continuation}})).json()).result;assert.equal(pg.structuredContent.count,1)
 }
 reset();const before=calls;const rej=(await(await req(c,'tools/call',{name:'search',arguments:{query:'password=test'}})).json()).result;assert.equal(rej.isError,true);assert.equal(calls,before);
 const other=(await(await req(c,'tools/call',{name:'lookup',arguments:{id:'oai:other.edu:other-1001'}})).json()).result;assert.equal(other.isError,true);assert.equal(calls,before);
 reset();mode='scope';const wrong=(await(await req(c,'tools/call',{name:'search',arguments:{query:'water'}})).json()).result;assert.equal(wrong.structuredContent.count,0);
 reset();mode='dtd';const dtd=(await(await req(c,'tools/call',{name:'search',arguments:{query:'water'}})).json()).result;assert.ok(dtd.isError);
 reset();mode='throttle';await req(c,'tools/call',{name:'search',arguments:{query:'water'}});const n=calls;await req(c,'tools/call',{name:'search',arguments:{query:'water'}});assert.equal(calls,n);mode='good';reset();
 console.log(c.key,c.path,'six locales, exact pairs, continuation, scope, XML and throttle checks passed (fixtures)');
}
const rows=db.prepare('SELECT * FROM finder_quality').all();assert.ok(rows.some(r=>r.channel==='declared_registry_qa'));assert.ok(!JSON.stringify(rows).includes('water'));assert.ok(!JSON.stringify(rows).includes('password'));console.log('7 candidates x 6 locales, local fixtures only');
