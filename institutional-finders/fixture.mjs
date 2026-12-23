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
  const query = u.searchParams.get('q') ?? u.searchParams.get('query');
  const asked = query?.replace(/^any,contains,/, '');
  if (asked === 'limit fixture') return new Response(null, {status:429, headers:{'Retry-After':'90'}});
  if (asked === 'offline fixture') return new Response(null, {status:404});
  if (asked === 'redirect fixture') return new Response(null, {status:302, headers:{Location:'https://example.invalid/'}});
  if (asked === 'huge fixture') return new Response('{}', {headers:{'Content-Length':'8000001'}});
  if (asked === 'unreadable fixture') return new Response('invalid');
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
  if (['https://maine.primo.exlibrisgroup.com', 'https://library.search.tulane.edu'].includes(u.origin)) {
    const p = u.searchParams, id = n => 'alma99000000000000' + n;
    if (!p.get('vid') || p.get('tab') !== 'FIXTURE_TAB' || p.get('scope') !== 'FIXTURE_SCOPE') throw Error('unsafe scope');
    const doc = (n, display, category = 'Alma-D') => ({delivery:{deliveryCategory:[category]},
      pnx:{control:{recordid:[id(n)]}, display}});
    const row = doc(1, {title:[title], creator:['Example, Ada B., author.$$QExample, Ada B.'],
      contributor:['Sample, C., thesis advisor.$$QSample, C.'], creationdate:['2026']});
    if (u.pathname === '/primaws/rest/pub/pnxs') {
      const words = query?.match(/^any,contains,([\p{L}\p{N} ]+)$/u)?.[1];
      if (!words) throw Error('unsafe query');
      if (words === 'empty fixture') return Response.json({docs:[], info:{total:0}});
      const print = doc(3, {title:['never-return']}, 'Alma-P');
      if (words === 'invalid fixture') return Response.json({docs:[null, print], info:{total:8}});
      const next = doc(2, {title:['Second citation']});
      return Response.json({docs:p.get('offset') === '4' ? [null, print, next, next] : [row], info:{total:8}});
    }
    const wanted = u.pathname.split('/primaws/rest/pub/pnxs/L/')[1];
    if (wanted === id(3)) return Response.json(doc(3, {title:['never-return']}, 'Alma-P'));
    if (wanted) return Response.json(row);
  }
  if (u.origin === 'https://dataverse.harvard.edu') {
    const p = u.searchParams, bc = '10.7910/DVN/BCTEST';
    if (u.pathname !== '/api/search' || p.get('subtree') !== 'bc' || p.get('type') !== 'dataset' ||
        p.get('fq') !== 'publicationStatus:Published') throw Error('unsafe scope');
    const row = {type:'dataset', global_id:'doi:' + bc + '1', name:title, published_at:'2026-01-01T00:00:00Z',
      authors:['Example, Ada  B. (Thesis advisor)', 'O\u2019Sample, Zo\u00eb', 'Example Research Center;  Boston College']};
    const next = {...row, global_id:'doi:' + bc + '2', name:'Second citation', authors:undefined};
    const pid = query.match(/^dsPersistentId:"doi:(.+)"$/)?.[1];
    if (!pid && /[^\p{L}\p{N} ]/u.test(query)) throw Error('unsafe scope');
    const items = pid === bc + '1' || pid === bc + '9' ? [row] : pid ? [] :
      rows(row, next, {...row, versionState:'DRAFT', name:'never-return'}, p.get('start') === '4');
    return Response.json({status:'OK', data:{items, total_count:items.length ? 8 : 0}});
  }
  if (u.origin === 'https://thescholarship.ecu.edu') {
    const p = u.searchParams, value = (...names) => names.map((value, place) => ({value, place}));
    const uuid = n => '00000000-0000-4000-8000-00000000000' + n;
    const item = {type:'item', uuid:uuid(1), handle:'10342/101', inArchive:true, discoverable:true, withdrawn:false,
      metadata:{'dc.title':value(title), 'dc.contributor.author':value('Example, Ada B.', 'van Sample, C.'),
        'dc.contributor.advisor':value('never-return'), 'dc.date.issued':value('2026-01')}};
    const next = {...item, uuid:uuid(2), handle:'10342/102', metadata:{'dc.title':value('Second citation')}};
    if (u.pathname === '/server/api/discover/search/objects') {
      if (p.get('dsoType') !== 'item' || /[^\p{L}\p{N} ]/u.test(query)) throw Error('unsafe scope');
      const hidden = {...item, uuid:uuid(3), withdrawn:true, metadata:{'dc.title':value('never-return')}};
      const found = rows(item, next, hidden, p.get('page') === '1');
      return Response.json({_embedded:{searchResult:{page:{totalElements:found.length ? 8 : 0},
        ...(found.length && {_embedded:{objects:found.map(indexableObject => ({_embedded:{indexableObject}}))}})}}});
    }
    const wanted = u.pathname.match(/^\/server\/api\/core\/items\/(.+)$/)?.[1];
    if (wanted === uuid(4)) return Response.json({...item, uuid:wanted, handle:'99999/1'});
    if (wanted === uuid(5)) return Response.json({...item, uuid:wanted, withdrawn:true, metadata:{}});
    if (wanted === uuid(6)) return new Response(null, {status:401});
    if (wanted) return Response.json(item);
  }
  throw Error('unexpected provider request');
};
