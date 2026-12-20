// Strict deterministic substitute: no external traffic; logs only a numeric request marker.
const scenario=process.env.FINDER_FIXTURE;
globalThis.fetch=async(url,options)=>{
  process.stderr.write("REQUEST\n");
  const u=new URL(url);
  if(options.method!=="GET" || options.redirect!=="manual" || options.credentials ||
    options.headers.Authorization || options.headers.Cookie) throw new Error("unsafe transport");
  if(scenario==="rate") return new Response("",{status:429,headers:{"Retry-After":"120"}});
  if(scenario==="redirect") return new Response("",{status:302,headers:{Location:"https://example.invalid/"}});
  if(scenario==="unavailable") return new Response("",{status:503,headers:{"Retry-After":"120"}});
  if(u.origin==="https://api.datacite.org"){
    const id="10.48550/arxiv.1706.03762";
    const row={type:"dois",id:scenario==="bad-id"?"10.48550/arxiv.1706.03763":id,
      relationships:{client:{data:{type:"clients",id:scenario==="bad-client"?"unrelated.repository":"arxiv.content"}}},
      attributes:{doi:id,titles:[{title:"Test citation"}],state:scenario==="private"?"draft":"findable",types:{resourceTypeGeneral:"Preprint"},version:"7"}};
    if(u.pathname==="/dois"){
      if(u.searchParams.get("client-id")!=="arxiv.content"||u.searchParams.get("prefix")!=="10.48550"||
         u.searchParams.get("query")!=='titles.title:"attention"'||u.searchParams.get("page[size]")!=="1")throw Error("wrong search");
      return Response.json({data:scenario==="empty"?[]:[row]});
    }
    if(u.pathname==="/dois/"+id && !u.search)return Response.json({data:row});
  }
  if(u.origin==="https://eutils.ncbi.nlm.nih.gov"&&u.searchParams.get("db")==="pmc"&&u.searchParams.get("retmode")==="json"){
    if(u.pathname==="/entrez/eutils/esearch.fcgi"&&u.searchParams.get("term")==="cell biology"&&
      u.searchParams.get("retmax")==="1"&&u.searchParams.get("retstart")==="0"){
      if(scenario==="empty") return Response.json({esearchresult:{idlist:[]}});
      if(scenario==="bad-search")return Response.json({esearchresult:{errorlist:{phrasesnotfound:["x"]},idlist:[]}});
      return Response.json({esearchresult:{idlist:["7840891"]}});
    }
    if(u.pathname==="/entrez/eutils/esummary.fcgi"&&u.searchParams.get("id")==="7840891"){
      const uid=scenario==="bad-id"?"7840892":"7840891";
      const row={uid,title:"Test citation",articleids:[{idtype:"pmcid",value:scenario==="bad-pmc"?"PMC7840892":"PMC7840891"}]};
      return Response.json({result:{uids:["7840891"],"7840891":row}});
    }
  }
  throw Error("unexpected request");
};
