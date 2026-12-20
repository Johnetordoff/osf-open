// Deterministic network substitute for local Finder smoke/workflow tests. No live traffic.
let requests=0;
if(process.env.FINDER_RECEIPT==="1")process.on("exit",()=>console.error("fixture_requests="+requests));
const title="Test citation";
const second="Second fixture citation";
const excluded="Excluded fixture";
const creators=[{name:"Sample Author"}];
const blocked=query=>String(query||"").includes("rate limit test");
const limited=()=>new Response("",{status:429,headers:{"Retry-After":"60"}});
const dataverse=(id)=>{
  const first=id==="10.7910/DVN/TJCLKP";
  if(!first&&id!=="10.7910/DVN/TEST2")throw new Error("Unknown Harvard fixture");
  return {datasetPersistentId:"doi:"+id,versionState:"RELEASED",versionNumber:first?5:1,versionMinorNumber:0,releaseTime:"2024-04-04",
    license:first?{name:"CC0"}:null,termsOfUse:first?"Verify reuse terms":null,
    metadataBlocks:{citation:{fields:[{typeName:"title",value:first?title:second},{typeName:"author",value:[{authorName:{value:"Sample Author"}}]}]}},
    files:[{label:"data.csv",dataFile:{filesize:12},restricted:!first}]};
};
const figshare=(v)=>{
  if(![2,3].includes(v))throw new Error("Unknown Figshare fixture");
  return {id:7504448,version:v,doi:"10.6084/m9.figshare.7504448.v"+v,title:v===3?title:second,
    is_public:true,published_date:"2024-04-04",authors:[{full_name:"Sample Author"}],license:v===3?{name:"CC BY 4.0"}:null,
    files:[{name:"data.csv",size:13}],is_embargoed:v===2};
};
const dryad=(id)=>{
  const first=id==="10.5061/dryad.j1fd7";
  if(!first&&id!=="10.5061/dryad.test2")throw new Error("Unknown Dryad fixture");
  return {identifier:"doi:"+id,curationStatus:"Published",title:first?title:second,publicationDate:"2024-04-04",
    authors:[{firstName:"Sample",lastName:"Author"}],versionNumber:first?2:1,license:first?"CC0":null,abstract:"Fixture abstract",keywords:["fixture"]};
};
const indexed=(id,client)=>{
  const polar=client==="pangaea.repository",first=polar?id==="10.1594/PANGAEA.865017":id==="10.17632/by74pydg42.1";
  if(!first&&id!==(polar?"10.1594/PANGAEA.52349":"10.17632/scz6zzcwn3.2"))throw new Error("Unknown DataCite fixture");
  return {id,type:"dois",relationships:{client:{data:{type:"clients",id:client}}},attributes:{doi:id,titles:[{title:first?title:second}],state:"findable",creators,publicationYear:2024,version:first?"1":"2",rightsList:first?[{rights:"CC BY 4.0"}]:[],descriptions:[{descriptionType:"Abstract",description:"Fixture abstract"}],publisher:"Fixture publisher"}};
};
const zenodo=id=>{
  if(![10916799,8347255].includes(id))throw new Error("Unknown Zenodo fixture");
  const first=id===10916799;
  return {id,conceptrecid:4000,conceptdoi:"10.5281/zenodo.4000",metadata:{title:first?title:second,doi:"10.5281/zenodo."+id,publication_date:"2024-04-04",access_right:"open",creators,version:first?"2":"1",license:first?{id:"cc-by-4.0"}:null},files:[{key:"data.csv",size:first?12:13,checksum:"md5:"+ (first?"a":"b").repeat(32)}]};
};
globalThis.fetch = async (url, options) => {
  requests++;
  if (options.redirect !== "manual" || options.credentials || options.headers.Authorization || options.headers.Cookie) throw new Error("Unexpected transport options");
  const u = new URL(url);
  if(u.host==="dataverse.harvard.edu"){
    if(u.pathname==="/api/search"){
      if(blocked(u.searchParams.get("q")))return limited();
      const p=u.searchParams;
      if(!p.get("q")||p.get("type")!=="dataset"||p.get("fq")!=="publicationStatus:Published"||
          !["0","3"].includes(p.get("start")))throw new Error("Invalid Dataverse query");
      const row={type:"dataset",name:title,global_id:"doi:10.7910/DVN/TJCLKP",versionState:"RELEASED",authors:["Sample Author"],fileCount:1};
      const items=p.get("start")==="0"?[row]:[
        {...row,versionState:"DRAFT",name:excluded},
        {...row,name:second,global_id:"doi:10.7910/DVN/TEST2"}
      ];
      return Response.json({status:"OK",data:{items,total_count:5}});
    }
    if(u.pathname==="/api/datasets/:persistentId/versions/:latest-published")
      return Response.json({status:"OK",data:dataverse(u.searchParams.get("persistentId")?.replace(/^doi:/,""))});
  }
  if(u.host==="api.figshare.com"){
    if(u.pathname==="/v2/articles/search"&&options.method==="POST"){
      const {search_for:q,page}=JSON.parse(options.body);
      if(blocked(q))return limited();
      if(!q||![1,2].includes(page))throw new Error("Invalid Figshare search");
      return Response.json(page===1?[figshare(3)]:[
        {...figshare(3),title:excluded,is_public:false},
        {...figshare(2),id:7504449,doi:"10.6084/m9.figshare.7504449.v2"}
      ]);
    }
    const m=/^\/v2\/articles\/7504448(?:\/versions\/([23]))?$/.exec(u.pathname);
    if(m)return Response.json(figshare(Number(m[1]||3)));
  }
  if(u.host==="datadryad.org"){
    if(u.pathname==="/api/v2/search"){
      if(blocked(u.searchParams.get("q")))return limited();
      if(!u.searchParams.get("q")||!["1","2"].includes(u.searchParams.get("page")))throw new Error("Invalid Dryad search");
      const row=dryad("10.5061/dryad.j1fd7");
      const items=u.searchParams.get("page")==="1"?[row]:[
        {...row,title:excluded,curationStatus:"Withdrawn"},
        dryad("10.5061/dryad.test2")
      ];
      return Response.json({_embedded:{"stash:datasets":items},total:5});
    }
    const path=decodeURIComponent(u.pathname);
    if(path.startsWith("/api/v2/datasets/doi:"))return Response.json(dryad(path.slice("/api/v2/datasets/doi:".length)));
  }
  if(u.host==="api.datacite.org"){
    if(u.pathname==="/dois"){
      const params=u.searchParams,client=params.get("client-id"),q=params.get("query"),polar=client==="pangaea.repository";
      if(!polar&&client!=="bl.mendeley")throw new Error("Unknown DataCite account");
      if(blocked(q))return limited();
      if(polar&&q!=='titles.title:"sea surface temperature"')throw new Error("Expected title phrase");
      if(!q||!["1","2"].includes(params.get("page[number]"))||params.get("prefix")!==(polar?"10.1594":"10.17632"))throw new Error("Invalid DataCite search");
      const row=indexed(polar?"10.1594/PANGAEA.865017":"10.17632/by74pydg42.1",client);
      const items=[row];
      if(params.get("page[number]")==="2"){
        row.attributes.titles=[{title:excluded}];
        row.relationships.client.data.id="other.repository";
        items.push(indexed(polar?"10.1594/PANGAEA.52349":"10.17632/scz6zzcwn3.2",client));
      }
      return Response.json({data:items,meta:{total:5}});
    }
    if(u.pathname.startsWith("/dois/")){
      const id=u.pathname.slice(6),polar=id.startsWith("10.1594/");
      return Response.json({data:indexed(id,polar?"pangaea.repository":"bl.mendeley")});
    }
  }
  if(u.host==="zenodo.org"){
    if(u.pathname==="/api/records"||u.pathname==="/api/records/"){
      if(blocked(u.searchParams.get("q")))return limited();
      if(!u.searchParams.get("q")||!["1","2"].includes(u.searchParams.get("page"))||u.searchParams.get("type")!=="dataset"||u.searchParams.get("all_versions")!=="true")throw new Error("Invalid Zenodo search");
      const hits=u.searchParams.get("page")==="1"?[zenodo(10916799)]:[
        {id:"invalid",metadata:{title:excluded}},zenodo(8347255)
      ];
      return Response.json({hits:{hits,total:{value:5,relation:"eq"}}});
    }
    const m=/^\/api\/records\/(10916799|8347255)$/.exec(u.pathname);
    if(m)return Response.json(zenodo(Number(m[1])));
  }
  throw new Error("Unexpected upstream request");
};
