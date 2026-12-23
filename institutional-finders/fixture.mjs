// Only installed via node --import in offline tests. Simulate a provider clock
// to exercise pacing and cooldown without sleeping for every fixture request.
let calls = 0, tick = Date.UTC(2026, 0, 1);
Date.now = () => tick;
process.on('exit', () => console.error('fixture_requests=' + calls));
globalThis.fetch = async (input, options) => {
  calls++;
  tick += 1250;
  const u = new URL(input);
  if (options.method !== 'GET' || options.redirect !== 'manual' || options.credentials ||
      options.headers.Authorization || options.headers.Cookie) throw Error('unsafe transport');
  const yale = u.origin === 'https://dataverse.yale.edu', ucla = u.origin === 'https://dataverse.ucla.edu';
  const id = yale ? '10.60600/YU/TEST01' : '10.25346/S6/TEST01';
  const title = 'Synthetic institutional citation';
  const query = u.searchParams.get('q');
  if (query === 'limit fixture') return new Response(null, {status:429, headers:{'Retry-After':'90'}});
  if (query === 'offline fixture') return new Response(null, {status:404});
  if (query === 'redirect fixture') return new Response(null, {status:302, headers:{Location:'https://example.invalid/'}});
  if (query === 'huge fixture') return new Response('{}', {headers:{'Content-Length':'8000001'}});
  if (query === 'unreadable fixture') return new Response('invalid');
  function rows(row, next, hidden, secondPage) {
    if (query === 'empty fixture') return [];
    if (query === 'invalid fixture') return [null, hidden];
    if (secondPage) return [null, hidden, next, next];
    return [row];
  }
  if (yale || ucla) {
    if (u.pathname === '/api/search') {
      const p = u.searchParams;
      if (p.get('fq') !== 'publicationStatus:Published' || p.get('type') !== 'dataset') throw Error('unsafe scope');
      const row = {global_id:'doi:' + id, type:'dataset', name:title, published_at:'2026-01-01'};
      const next = {...row, global_id:'doi:' + id.replace('01','02'), name:'Second citation'};
      const hidden = {...row, versionState:'DRAFT', name:'never-return'};
      const items = rows(row, next, hidden, p.get('start') === '4');
      return Response.json({status:'OK', data:{items,total_count:items.length ? 8 : 0}});
    }
    if (u.pathname === '/api/datasets/:persistentId/versions/:latest-published') {
      const pid = u.searchParams.get('persistentId'), draft = pid.endsWith('DRAFT1');
      return Response.json({status:'OK', data:{
        datasetPersistentId:draft ? pid : 'doi:' + id, versionState:draft ? 'DRAFT' : 'RELEASED',
        versionNumber:1, versionMinorNumber:0,
        metadataBlocks:{citation:{fields:[null,{typeName:'title',value:title}]}},
        termsOfUse:'https://example.invalid/?signature=never-return',
        files:[{restricted:true,label:'do-not-return-filename'}]
      }});
    }
  } else if (u.origin === 'https://data.caltech.edu' || u.origin === 'https://prism.northwestern.edu') {
    const prism = u.origin === 'https://prism.northwestern.edu';
    const prefix = prism ? '10.18131' : '10.22002';
    const row = {id:'abcde-fghij', is_published:true, access:{record:'public', files:'restricted'},
      metadata:{title, publication_date:'2026-01-01'}, pids:{doi:{identifier:prefix+'/fixture'}},
      files:{entries:{private:'never-return'}}};
    if (u.pathname === '/api/records') {
      const next = {...row, id:'abcde-fghik', pids:{doi:{identifier:prefix+'/fixture2'}},
        metadata:{title:'Second citation', creators:[{person_or_org:{given_name:'A',family_name:'Researcher'}}]},
        access:{record:'public',files:'public',embargo:{active:true}}};
      const hidden = {...row, id:'draft-test1', is_published:false, metadata:{title:'never-return'}};
      const hits = rows(row, next, hidden, u.searchParams.get('page') === '2');
      return Response.json({hits:{hits, total:{value:hits.length ? 8 : 0, relation:hits.length ? 'gte' : 'eq'}}});
    }
    if (['/api/records/abcde-fghij','/api/records/aaaaa-bbbbb'].includes(u.pathname)) return Response.json(row);
    if (u.pathname === '/api/records/wrong-scope') {
      const other = prism ? '10.22002' : '10.18131';
      return Response.json({...row,id:'wrong-scope',pids:{doi:{identifier:other+'/fixture'}}});
    }
    if (u.pathname === '/api/records/draft-test1') return Response.json({...row,id:'draft-test1',is_published:false});
  }
  throw Error('unexpected provider request');
};
