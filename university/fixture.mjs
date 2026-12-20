// Installed only by the offline tests. No network fallback.
globalThis.fetch=async (href,opts)=>{
  if(opts.method!=='GET'||opts.redirect!=='manual') throw Error('unsafe');
  const u=new URL(href);
  if (u.hostname==='dataverse.lib.virginia.edu'){
    const id='doi:10.18130/V3/DEMO';
    return Response.json({status:"OK",data:u.pathname==='/api/search'?
      {items:[{name:'Demo',type:'dataset',published_at:'2026-01-01',global_id:id}]}:
      {versionState:'RELEASED',datasetPersistentId:id,versionNumber:1,versionMinorNumber:0,
       metadataBlocks:{citation:{fields:[{typeName:'title',value:'Demo'}]}}}});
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
