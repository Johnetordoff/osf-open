import test from 'node:test';
import assert from 'node:assert/strict';
import {indexed} from '../plugins/finder-for-university-repositories/scripts/indexes.mjs';
import {datacite} from '../plugins/finder-for-university-repositories/scripts/datacite.mjs';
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

test('mixed pages retain checked records and suppress unverifiable rows on both indexes',async()=>{
  for(const [provider,row,bad] of [[alex,hit,{...hit,locations:[]}],[aire,product,{...product,instances:[]}]]) {
    const page={};
    const records=await indexed(provider,{...args,limit:2},async()=>({results:[bad,row]}),page);
    assert.equal(records.length,1);
    assert.equal(records[0].title,'River');
    assert.equal(records[0].authorCount,null);
    assert.equal(page.omittedCount,1);
    assert.equal(page.warnings.length,1);
    await assert.rejects(indexed(provider,{...args,limit:2},async()=>({results:[bad,bad]}),{}),/schema/);
  }
});

test('a malformed keyword or mixed request never calls the index',async()=>{
  const denied=async()=>assert.fail('invalid query reached metadata service');
  for (const query of ['private@example.org','  Bearer test','refresh_token=sample','view_only:sample','client_secret=sample',
    'api-key=sample','https://example.invalid/','X-Amz-Signature=sample','x\n','', 'x'.repeat(121)]) {
    await assert.rejects(indexed(alex,{query,limit:1},denied),/invalid/);
  }
  for (const malformed of [{...args,id:'W10'},{...args,limit:0},{...args,limit:4},null,[]]) {
    await assert.rejects(indexed(aire,malformed,denied),/invalid/);
  }
});

test('sanitize returned metadata, keep confirmed counts and omit sensitive strings',async()=>{
  const unsafe={...hit,display_name:'view_only=sample'};
  await assert.rejects(indexed(alex,{id:'W10'},async()=>unsafe),/schema/);
  const [safe]=await indexed(alex,{id:'W10'},async()=>({...hit,authorships:[
    {author:{display_name:'A Author'}},{author:{display_name:'client_secret=sample'}}
  ]}));
  assert.equal(safe.authorCount,2);
  assert.deepEqual(safe.authors,['A Author']);
  assert.equal(JSON.stringify(safe).includes('sample'),false);
});

test('rejected response streams are cancelled before use',async()=>{
  for (const [status,headers,expected] of [[302,{},/redirect/],[503,{},/busy/],
    [200,{'Content-Type':'application/json-other'},/schema/],
    [200,{'Content-Type':'application/json','Content-Length':'4200000'},/size/]]) {
    let cancelled=false;
    const stream=new ReadableStream({cancel(){cancelled=true;}});
    const get=transport(async()=>new Response(stream,{status,headers}));
    await assert.rejects(get('OpenAlex','https://api.openalex.org/works/W10'),expected);
    assert.equal(cancelled,true);
  }
});

test('DataCite needs both the repository account and its host, and keywords stay literal',async()=>{
  const source='gdcc.jhu';
  const row={id:'10.7281/t1/abc',relationships:{client:{data:{id:'gdcc.jhu'}}},attributes:{state:'findable',
    titles:[{title:'River'}],creators:[{name:'Lee, A'}],publicationYear:2020,url:'https://archive.data.jhu.edu/x'}};
  const [r]=await datacite(source,{query:'river) OR client:*',limit:1},async link=>{
    const p=new URL(link).searchParams;
    assert.equal(p.get('client-id'),'gdcc.jhu');
    assert.equal(p.get('query'),'river AND or AND client');
    return {data:[row]};
  });
  assert.deepEqual(r,{id:row.id,title:'River',authors:['Lee, A'],authorCount:1,date:'2020',
    url:'https://doi.org/10.7281/t1/abc',resolver:'https://doi.org/10.7281/t1/abc'});
  assert.deepEqual(await datacite(source,{id:r.id},async()=>({data:row})),[r]);
  const other={...row,relationships:{client:{data:{id:'kmot.rdr'}}}};
  const elsewhere={...row,attributes:{...row.attributes,url:'https://other.example/archive.data.jhu.edu'}};
  const draft={...row,attributes:{...row.attributes,state:'registered'}};
  for(const data of [other,elsewhere,draft,{...row,id:'10.7281/other'},undefined])
    await assert.rejects(datacite(source,{id:r.id},async()=>({data})),/schema/);
  await assert.rejects(datacite('cern.zenodo',{id:r.id},()=>assert.fail()),/invalid/);
  for(const id of ['W1','10.7281/../x','10.7281/a?b',''])
    await assert.rejects(datacite(source,{id},()=>assert.fail()),/invalid/);
});

test('a fixed host adds the repository page and rejects files, queries and other hosts',async()=>{
  const lehigh={...alex,host:'preserve.lehigh.edu'};
  const page=async landing_page_url=>(await indexed(lehigh,{id:'W10'},async()=>({...hit,locations:[{...location,landing_page_url}]})))[0].repositoryUrl;
  assert.equal(await page('https://preserve.lehigh.edu/node/1'),'https://preserve.lehigh.edu/node/1');
  assert.equal(await page('http://preserve.lehigh.edu/etd/1'),'https://preserve.lehigh.edu/etd/1');
  for(const url of ['https://preserve.lib.lehigh.edu/islandora/object/preserve:1','https://preserve.lehigh.edu.example/node/1',
    'https://user@preserve.lehigh.edu/node/1','https://preserve.lehigh.edu/node/1?token=x','https://preserve.lehigh.edu/a/thesis.pdf',
    'https://preserve.lehigh.edu/system/files/1','https://preserve.lehigh.edu/','not a url',null]) assert.equal(await page(url),null,String(url));
  const [plain]=await indexed(alex,{id:'W10'},async()=>hit);
  assert.equal(Object.hasOwn(plain,'repositoryUrl'),false);
});

test('a legacy Islandora collection or object ID is never sent as a record ID',async()=>{
  for(const id of ['preserve:root','islandora:root','preserve:theses-dissertations','info:fedora/preserve:1','S7407055445'])
    await assert.rejects(indexed({route:'OpenAlex',id:'S7407055445'},{id},()=>assert.fail()),/invalid/);
});
