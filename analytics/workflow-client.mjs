// Optional client-local workflow reporter. No local persistence or inferred consent.
// Supply a linked measurement token in the authenticated client, never in public code.
// The caller explicitly classifies operations; do not pass arguments or result contents.
const categories = new Set(["search","retrieve","files","contributors","compare","edit","publish"]);
function success(reply) {
  return reply?.jsonrpc === "2.0" && reply.error === undefined &&
    reply.result && typeof reply.result === "object" &&
    (reply.result.isError === undefined || reply.result.isError === false) &&
    Array.isArray(reply.result.content) && reply.result.content.every(block=>block &&
      typeof block === "object" && typeof block.type === "string");
}
export function createWorkflowReporter({consent=false,endpoint,accountToken,send=fetch}={}) {
  let steps=[], overflow=false, closed=false;
  let url;
  try {url=new URL(endpoint);}catch{}
  const enabled=consent===true && typeof accountToken==="string" && accountToken.length>0 &&
    url?.protocol==="https:" && !url.username && !url.password && !url.search && !url.hash &&
    /^(?:\/finder\/[a-z0-9-]{1,80})?\/workflow-summary\/[a-z-]{1,24}$/.test(url.pathname);
  return {
    // Call after a successful correlated MCP response. For calls with mismatched
    // or missing response IDs, pass no response; never count transport success alone.
    observe(category,reply,requestId) {
      if(!enabled||closed||!categories.has(category)||requestId===undefined||
        !(typeof requestId==="string"||Number.isSafeInteger(requestId))||reply?.id!==requestId||!success(reply))return false;
      // Collapse adjacent equal operations: this is sequence, not tool-call volume.
      if(steps.at(-1)===category)return true;
      if(steps.length>=6){overflow=true;return false;}
      steps.push(category);return true;
    },
    // A single explicit finish, no retry on ambiguous network outcome. Incomplete
    // sessions and truncated sequences do not enter the conversion denominator.
    async finish({complete=true}={}) {
      if(closed)return {sent:false};closed=true;
      if(!enabled||!steps.length)return {sent:false};
      const report={consent:true,steps,complete:complete===true&&!overflow};
      steps=[];
      try {
        const r=await send(endpoint,{method:"POST",headers:{"content-type":"application/json",
          "x-osf-account-measurement":accountToken},body:JSON.stringify(report),redirect:"error"});
        return {sent:r.status===202};
      } catch {return {sent:false};}
    },
    cancel(){closed=true;steps=[];}
  };
}
