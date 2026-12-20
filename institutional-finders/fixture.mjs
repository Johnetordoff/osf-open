globalThis.fetch=async (input,options)=>{
 const u=new URL(input);
 if(options.method!=="GET"||options.redirect!=="manual")throw Error("unsafe transport");
 const isYale=u.origin==="https://dataverse.yale.edu",isUCLA=u.origin==="https://dataverse.ucla.edu";
 const id=isYale?"10.60600/YU/TEST01":"10.25346/S6/TEST01";
 const title="Synthetic institutional citation";
 let response;
 if(isYale||isUCLA){
   if(u.pathname==="/api/search"){
     response={status:"OK",data:{items:[{global_id:"doi:"+id,type:"dataset",name:title,published_at:"2026-01-01"}]}};
   }else if(u.pathname==="/api/datasets/:persistentId/versions/:latest-published"){
     const requested=u.searchParams.get("persistentId");
     response={status:"OK",data:{datasetPersistentId:"doi:"+id,versionState:requested.endsWith("DRAFT1")?"DRAFT":"RELEASED",versionNumber:1,versionMinorNumber:0,metadataBlocks:{citation:{fields:[{typeName:"title",value:title}]}},files:[{restricted:true,label:"do-not-return-filename"}]}};
   }else throw Error("unexpected route");
 }else if(u.origin==="https://data.caltech.edu"||u.origin==="https://prism.northwestern.edu"){
   const r={id:"abcde-fghij",is_published:true,access:{record:"public",files:"restricted"},metadata:{title,publication_date:"2026-01-01"},pids:{doi:{identifier:(u.origin==="https://prism.northwestern.edu"?"10.18131":"10.22002")+"/fixture"}},files:{entries:{private:"never-return"}}};
   if(u.pathname==="/api/records")response={hits:{hits:[r]}};
   else if(u.pathname==="/api/records/abcde-fghij")response=r;
   else if(u.pathname==="/api/records/draft-test1")response={...r,id:"draft-test1",is_published:false};
   else throw Error("unexpected route");
 }else throw Error("unexpected host");
 return new Response(JSON.stringify(response),{headers:{"Content-Type":"application/json"}});
};
