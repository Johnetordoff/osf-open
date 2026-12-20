// Shared production candidate; configure secrets with the hosting runtime only.
export const finderSources = Object.freeze([
  {key:"earthdata", name:"Finder for NASA Earthdata", origin:"https://nasa-earthdata-finder.johnetordoff.chatgpt.site", env:"EARTHDATA"},
  {key:"sciencebase", name:"Finder for USGS ScienceBase", origin:"https://usgs-sciencebase-finder.johnetordoff.chatgpt.site", env:"SCIENCEBASE"},
  {key:"osti", name:"Finder for DOE OSTI", origin:"https://doe-osti-finder.johnetordoff.chatgpt.site", env:"OSTI"}
]);
const day=t=>new Date(t).toISOString().slice(0,10);
const json=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:{"content-type":"application/json","cache-control":"no-store","x-content-type-options":"nosniff","referrer-policy":"no-referrer"}});
function authorized(request,env){
  const expected=env?.FINDER_MAINTENANCE_SECRET;
  const supplied=request.headers.get("x-finder-service-auth");
  if(typeof expected!=="string"||!/^[a-f0-9]{64}$/.test(expected)||!supplied||supplied.length!==64)return false;
  let diff=0;
  for(let i=0;i<64;i++)diff|=expected.charCodeAt(i)^supplied.charCodeAt(i);
  return diff===0;
}
async function grouped(db,sql,args=[]){
  const result=await db.prepare(sql).bind(...args).all();
  if(!Array.isArray(result?.results))throw Error("Invalid database result");
  return result.results;
}
function counters(rows){
  let successes=0,errors=0;
  for(const row of rows){
    if(!["success","error"].includes(row.outcome)||!Number.isSafeInteger(row.calls)||row.calls<0)throw Error("Invalid aggregate");
    if(row.outcome==="success")successes+=row.calls;
    else errors+=row.calls;
  }
  return {successes,errors};
}
export function maintenanceHandler(key,{clock=Date.now}={}){
  if(!finderSources.some(s=>s.key===key))throw Error("Unregistered source");
  return async function handle(request,env){
    const path=new URL(request.url).pathname;
    if(path!=="/internal/finder-metrics"&&path!=="/internal/finder-retention")return null;
    if(!authorized(request,env))return json({error:"Unauthorized"},403);
    const write=path.endsWith("retention");
    if(request.method!==(write?"POST":"GET"))return json({error:"Method not allowed"},405);
    const now=clock(),from=day(now-34*86400000),to=day(now);
    const db=env?.DB;
    if(!db)return json({error:"Unavailable"},503);
    try{
      if(write){
        const results=await db.batch([
          db.prepare("DELETE FROM finder_account_day WHERE day<?").bind(from),
          db.prepare("DELETE FROM finder_measure_preferences WHERE expires_ms<=?").bind(now)
        ]);
        if(results.length!==2||results.some(r=>r.success!==true))throw Error("Retention not confirmed");
        return json({product:key,kind:"retention",checked_at:new Date(now).toISOString(),account_rows_deleted:results[0].meta?.changes??null,preferences_deleted:results[1].meta?.changes??null});
      }
      const qa=counters(await grouped(db,"SELECT outcome,SUM(calls) AS calls FROM finder_qa WHERE product=? AND day>=? AND day<=? AND traffic='owner_private_qa' GROUP BY outcome",[key,from,to]));
      const publicEnabled=env.FINDER_MODE==="production"&&typeof env.FINDER_OWNER_EMAIL==="string"&&env.FINDER_OWNER_EMAIL.includes("@")&&/^[a-f0-9]{64}$/.test(env.FINDER_ACCOUNT_SALT||"");
      // Empty staging data is unmeasured, never a measured zero. Account pairs
      // are distinct participating accounts in one Site/month, never people.
      if(!publicEnabled)return json({product:key,kind:"metrics",checked_at:new Date(now).toISOString(),from,to,mode:"staging",qa,public_quality:null,consented_monthly_accounts:null});
      const external=await grouped(db,"SELECT operation,outcome,latency,traffic,SUM(calls) AS calls FROM finder_public_quality WHERE product=? AND day>=? AND day<=? GROUP BY operation,outcome,latency,traffic",[key,from,to]);
      const quality=external.map(row=>{
        if(!["search","record"].includes(row.operation)||!["success","error"].includes(row.outcome)||!["lt250ms","250-999ms","1-4s","1-4.999s","1-4.9s","5s_plus"].includes(row.latency)||!["anonymous","signed_in_unmeasured","consented"].includes(row.traffic)||!Number.isSafeInteger(row.calls)||row.calls<0)throw Error("Unexpected fixed category");
        return {operation:row.operation,outcome:row.outcome,latency:row.latency,traffic:row.traffic,calls:row.calls};
      });
      const months=await grouped(db,"SELECT month,COUNT(DISTINCT account_digest) AS accounts FROM finder_account_day WHERE product=? AND day>=? AND day<=? GROUP BY month",[key,from,to]);
      return json({product:key,kind:"metrics",checked_at:new Date(now).toISOString(),from,to,mode:"production",qa,public_quality:quality,consented_monthly_accounts:months.map(row=>({month:row.month,accounts:row.accounts}))});
    }catch{return json({error:"Measurement unavailable"},503);}
  };
}
export async function readFinderSources(env,{fetcher=fetch,operation="metrics"}={}){
  if(!["metrics","retention"].includes(operation))throw Error("Unsupported operation");
  // Service access token authorizes the private Site boundary; the separate
  // runtime secret protects the internal endpoint even after public release.
  return Promise.all(finderSources.map(async s=>{
    try{
      const auth=env?.["FINDER_"+s.env+"_MAINTENANCE_SECRET"];
      const service=env?.["FINDER_"+s.env+"_SITE_SERVICE_TOKEN"];
      if(!/^[a-f0-9]{64}$/.test(auth||"")||!service)throw Error("Not configured");
      const response=await fetcher(s.origin+"/internal/finder-"+operation,{
        method:operation==="retention"?"POST":"GET",redirect:"error",
        signal:AbortSignal.timeout(6000),
        headers:{"x-finder-service-auth":auth,"OAI-Sites-Authorization":"Bearer "+service}
      });
      if(!response.ok)throw Error("Unavailable");
      const data=await response.json();
      if(data.product!==s.key||data.kind!==operation||typeof data.checked_at!=="string"||!Number.isFinite(Date.parse(data.checked_at)))throw Error("Invalid receipt");
      // Do not relay arbitrary response bodies, external identities or tokens.
      if(operation==="retention"){
        for(const key of ["account_rows_deleted","preferences_deleted"])if(!Number.isSafeInteger(data[key])||data[key]<0)throw Error("Unconfirmed deletion");
        return {key:s.key,name:s.name,status:"verified",checked_at:data.checked_at,account_rows_deleted:data.account_rows_deleted,preferences_deleted:data.preferences_deleted};
      }
      if(!["staging","production"].includes(data.mode)||!data.qa||!Number.isSafeInteger(data.qa.successes)||data.qa.successes<0||!Number.isSafeInteger(data.qa.errors)||data.qa.errors<0)throw Error("Invalid aggregate");
      const result={key:s.key,name:s.name,status:"verified",mode:data.mode,checked_at:data.checked_at,qa:{successes:data.qa.successes,errors:data.qa.errors},public_quality:null,consented_monthly_accounts:null};
      if(data.mode==="production"){
        if(!Array.isArray(data.public_quality)||!Array.isArray(data.consented_monthly_accounts))throw Error("Invalid aggregate");
        result.public_quality=data.public_quality.map(r=>{
          if(!["search","record"].includes(r.operation)||!["success","error"].includes(r.outcome)||!["lt250ms","250-999ms","1-4s","1-4.999s","1-4.9s","5s_plus"].includes(r.latency)||!["anonymous","signed_in_unmeasured","consented"].includes(r.traffic)||!Number.isSafeInteger(r.calls)||r.calls<0)throw Error("Invalid fixed category");
          return {operation:r.operation,outcome:r.outcome,latency:r.latency,traffic:r.traffic,calls:r.calls};
        });
        result.consented_monthly_accounts=data.consented_monthly_accounts.map(r=>{
          if(!/^\\d{4}-\\d{2}$/.test(r.month)||!Number.isSafeInteger(r.accounts)||r.accounts<0)throw Error("Invalid count");
          return {month:r.month,accounts:r.accounts};
        });
      }
      return result;
    }catch{return {key:s.key,name:s.name,status:"unknown",mode:null,qa:null,public_quality:null,consented_monthly_accounts:null};}
  }));
}
