// Deterministic network substitute for the local Finder smoke tests.
globalThis.fetch = async (url, options) => {
  if (options.redirect !== "manual" || options.credentials || options.headers.Authorization || options.headers.Cookie) {
    throw new Error("Unexpected transport options");
  }
  const u = new URL(url);
  const title = "Test citation";
  if (u.host === "dataverse.harvard.edu" && u.searchParams.get("persistentId")==="doi:10.7910/DVN/TJCLKP")
    return Response.json({status:"OK",data:{datasetPersistentId:"doi:10.7910/DVN/TJCLKP", versionState:"RELEASED",versionNumber:5,versionMinorNumber:0,metadataBlocks:{citation:{fields:[{typeName:"title",value:title}]}}}});
  if (u.host === "api.figshare.com" && u.pathname === "/v2/articles/7504448/versions/3")
    return Response.json({id:7504448, version:3, doi:"10.6084/m9.figshare.7504448.v3",title});
  if (u.host === "datadryad.org" && decodeURIComponent(u.pathname).endsWith("doi:10.5061/dryad.j1fd7"))
    return Response.json({identifier:"doi:10.5061/dryad.j1fd7",curationStatus:"Published",title});
  if (u.host === "api.datacite.org") {
    const params=u.searchParams;
    const client=params.get("client-id");
    const polar=client==="pangaea.repository";
    if (u.pathname === "/dois/10.48550/arxiv.1706.03762") return Response.json({data:{id:"10.48550/arxiv.1706.03762",type:"dois",relationships:{client:{data:{type:"clients",id:"arxiv.content"}}},attributes:{doi:"10.48550/arxiv.1706.03762",titles:[{title}],state:"findable",types:{resourceTypeGeneral:"Preprint"}}}});
    if (polar && params.get("query")!=='titles.title:"sea surface temperature"') throw new Error("Expected title phrase");
    if (!polar && client!=="bl.mendeley") throw new Error("Unknown DataCite account");
    const id=polar?"10.1594/PANGAEA.52349":"10.17632/scz6zzcwn3.2";
    return Response.json({data:[{id,type:"dois",relationships:{client:{data:{type:"clients",id:client}}},
      attributes:{doi:id,titles:[{title}],state:"findable"}}]});
  }
  if(u.host==="eutils.ncbi.nlm.nih.gov" && u.pathname==="/entrez/eutils/esummary.fcgi" &&
      u.searchParams.get("db")==="pmc" && u.searchParams.get("id")==="7840891")
    return Response.json({result:{uids:["7840891"],"7840891":{uid:"7840891",title,articleids:[{idtype:"pmcid",value:"PMC7840891"}]}}});
  if(u.host==="zenodo.org" && u.pathname==="/api/records/10916799")
    return Response.json({id:10916799,metadata:{title,doi:"10.5281/zenodo.10916799",publication_date:"2024-04-04",access_right:"open",creators:[{name:"Sample"}]}});
  throw new Error("Unexpected upstream request");
};
