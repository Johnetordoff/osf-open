// Installed only by the offline tests. No network fallback.
let requests=0;
process.on("exit",()=>console.error("fixture_requests="+requests));
globalThis.fetch=async (href,opts)=>{
  requests++;
  if(opts.method!=='GET'||opts.redirect!=='manual'||opts.credentials!=='omit'||opts.headers.Authorization||opts.headers.Cookie) throw Error('unsafe');
  const u=new URL(href);
  if (u.hostname==='dataverse.lib.virginia.edu'){
    if(process.env.FIXTURE_SOURCE!=='uva')throw Error('wrong routing');
    if(u.pathname==='/api/search' && u.searchParams.get("fq")!=='publicationStatus:Published')throw Error('scope');
    const id='doi:10.18130/V3/DEMO';
    return Response.json({status:"OK",data:u.pathname==='/api/search'?
      {items:[{name:'Demo',type:'dataset',published_at:'2026-01-01',global_id:id}]}:
      {versionState:'RELEASED',datasetPersistentId:id,versionNumber:1,versionMinorNumber:0,
       metadataBlocks:{citation:{fields:[{typeName:'title',value:'Demo'}]}}}});
  }
  if (u.hostname==='api.datacite.org'){
    const client=process.env.FIXTURE_SOURCE;
    const host={'gdcc.jhu':'archive.data.jhu.edu','pu.dataspace':'datacommons.princeton.edu','uva.libra':'dataverse.lib.virginia.edu'}[client];
    const hit={id:'10.1234/demo',relationships:{client:{data:{id:client}}},
      attributes:{state:'findable',titles:[{title:'Demo'}],url:'https://'+host+'/demo'}};
    if (u.pathname==='/dois' && u.searchParams.get('client-id')===client)
      return Response.json({data:[hit]});
    if (u.pathname==='/dois/10.1234%2Fdemo')return Response.json({data:hit});
    throw Error('wrong source');
  }
  if (u.hostname!=='api.openalex.org') throw Error('unexpected host');
  const source=process.env.FIXTURE_SOURCE;
  const hit={id:'https://openalex.org/W1234',display_name:'Demo',
    locations:[{source:{type:'repository',id:'https://openalex.org/'+source}}]};
  if (u.pathname==='/works' && u.searchParams.get('filter')==='locations.source.id:'+source)
    return Response.json({results:[hit]});
  if (u.pathname==='/works/W1234')return Response.json(hit);
  throw Error('wrong source');
};
