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
  if(scenario==="oversize")return new Response("{}",{headers:{"Content-length":"8000001"}});
  if(scenario==="unreadable")return new Response("not JSON");
  const mixed=["mixed","ordered","missing-row","all-invalid","foreign-uid","bad-list"].includes(scenario);
  const secondPage=scenario==="page-two";
  if(u.origin==="https://api.datacite.org"){
    const id=scenario==="legacy"?"10.48550/arxiv.hep-th/9901001":"10.48550/arxiv.1706.03762";
    const row={type:"dois",id:scenario==="bad-id"?"10.48550/arxiv.1706.03763":id,
      relationships:{client:{data:{type:"clients",id:scenario==="bad-client"?"unrelated.repository":"arxiv.content"}}},
      attributes:{doi:id,titles:[{title:"Test citation"}],state:scenario==="private"?"draft":"findable",types:{resourceTypeGeneral:"Preprint"},version:"7"}};
    if(scenario==="signed-link"){
      row.attributes.rightsList=[{rightsUri:"https://example.invalid/file?X-Amz-Signature=SENSITIVE"}];
      row.attributes.creators=[{givenName:{toString:"invalid"},familyName:"Ortega"}];
    }
    if(scenario==="wrong-type")row.attributes.types.resourceTypeGeneral="Dataset";
    if(scenario==="no-type")delete row.attributes.types;
    if(scenario==="foreign-record"){
      row.id="10.48550/arxiv.1706.03763";
      row.attributes.doi=row.id;
    }
    if(scenario==="empty-title")row.attributes.titles=[{title:"<b> </b>"}];
    if(u.pathname==="/dois"){
      if(u.searchParams.get("client-id")!=="arxiv.content"||u.searchParams.get("prefix")!=="10.48550"||
         u.searchParams.get("query")!=='titles.title:"attention"'||u.searchParams.get("page[size]")!==(mixed?"3":"1")||
         u.searchParams.get("page[number]")!==(secondPage?"2":"1"))throw Error("wrong search");
      if(mixed){
        const other={...row,relationships:{client:{data:{type:"clients",id:"other.repository"}}}};
        return Response.json({data:scenario==="all-invalid"?[null,other]:[other,row,row],meta:{total:6}});
      }
      if(secondPage){
        row.id="10.48550/arxiv.1706.03763";
        row.attributes.doi=row.id;
        return Response.json({data:[row],meta:{total:2}});
      }
      return Response.json({data:scenario==="empty"?[]:[row]});
    }
    if(u.pathname==="/dois/"+id && !u.search)return Response.json({data:row});
  }
  if(u.origin==="https://eutils.ncbi.nlm.nih.gov"&&u.searchParams.get("db")==="pmc"&&u.searchParams.get("retmode")==="json"){
    if(u.pathname==="/entrez/eutils/esearch.fcgi"&&u.searchParams.get("term")==="cell biology"&&
      u.searchParams.get("retmax")===(mixed?"3":"1")&&u.searchParams.get("retstart")===(secondPage?"1":"0")){
      if(scenario==="empty") return Response.json({esearchresult:{idlist:[]}});
      if(scenario==="bad-search")return Response.json({esearchresult:{errorlist:{phrasesnotfound:["x"]},idlist:[]}});
      if(scenario==="bad-list")return Response.json({esearchresult:{idlist:[null,["7840891"],{}]}});
      if(mixed)return Response.json({esearchresult:{idlist:[["7840891"],"7840892","7840891"],count:"6"}});
      if(secondPage)return Response.json({esearchresult:{idlist:["7840892"],count:"2"}});
      return Response.json({esearchresult:{idlist:["7840891"]}});
    }
    if(u.pathname==="/entrez/eutils/esummary.fcgi"&&u.searchParams.get("id")===(mixed?"7840892,7840891":secondPage?"7840892":"7840891")){
      const uid=scenario==="bad-id"?"7840892":"7840891";
      const row={uid,title:"Test citation",articleids:[{idtype:"pmcid",value:scenario==="bad-pmc"?"PMC7840892":"PMC7840891"}]};
      if(scenario==="bad-shape")row.uid=["7840891"];
      if(scenario==="article-error")row.error="incomplete";
      if(scenario==="conflicting-id")row.articleids.push({idtype:"pmcid",value:"PMC7840892"});
      if(scenario==="signed-link")row.source="https://example.invalid/file?item=2&amp;view_only=SENSITIVE";
      if(scenario==="unsafe-doi")row.articleids.push({idtype:"doi",value:"10.1234/fake?access_token=SENSITIVE"});
      if(scenario==="foreign-uid")return Response.json({result:{uids:["7840891","7840893"],"7840891":row}});
      if(scenario==="all-invalid")return Response.json({result:{uids:["7840891"],"7840891":{...row,title:""}}});
      if(scenario==="ordered")return Response.json({result:{uids:["7840891","7840892"],"7840891":row,"7840892":{uid:"7840892",title:"Test citation"}}});
      if(scenario==="mixed")return Response.json({result:{uids:["7840891","7840892"],"7840891":row,"7840892":{uid:"7840892",title:""}}});
      if(secondPage)return Response.json({result:{uids:["7840892"],"7840892":{...row,uid:"7840892",articleids:[{idtype:"pmcid",value:"PMC7840892"}]}}});
      return Response.json({result:{uids:["7840891"],"7840891":row}});
    }
  }
  throw Error("unexpected request");
};
