// DOI metadata for one repository. Each needs its DataCite account and its landing-page host,
// because an account can hold several collections. The filter only narrows the search.
import {citation, verifiedPage} from "./indexes.mjs";

const API="https://api.datacite.org/dois";
const REPOSITORIES={
  "gdcc.jhu":{host:"archive.data.jhu.edu",filter:""},
  "pu.dataspace":{host:"datacommons.princeton.edu",filter:" AND prefix:10.34770"},
  "uva.libra":{host:"dataverse.lib.virginia.edu",filter:' AND publisher:"University of Virginia Dataverse"'}
};
const DOI=/^10\.\d{4,9}\/[a-z0-9._()/-]{1,200}$/i;
const check=(value,code="schema")=>{ if(!value) throw Error(code); };

function record(hit,client,host) {
  const a=hit?.attributes;
  check(DOI.test(hit?.id) && a?.state==="findable" && Array.isArray(a.creators??[]) && Array.isArray(a.titles));
  check(hit.relationships?.client?.data?.id===client && URL.canParse(a.url) && new URL(a.url).hostname===host);
  const link="https://doi.org/"+hit.id;
  return citation(hit.id,a.titles[0]?.title,(a.creators??[]).map(c=>c?.name),
    a.publicationYear?String(a.publicationYear):null,link,[link],a.creators?.length??null);
}

export async function datacite(source,{id,query,limit},read,page) {
  check(Object.hasOwn(REPOSITORIES,source),"invalid");
  const {host,filter}=REPOSITORIES[source];
  if(id!==undefined) {
    check(DOI.test(id) && !/\/\.{0,2}(?:\/|$)/.test(id),"invalid");
    const {data}=await read(API+"/"+encodeURIComponent(id.toLowerCase()))??{};
    check(data?.id?.toLowerCase()===id.toLowerCase());
    return [record(data,source,host)];
  }
  // Letters and numbers only, so keywords cannot act as search operators.
  const words=query.toLowerCase().match(/[\p{L}\p{M}\p{N}]+/gu);
  check(words,"invalid");
  const response=await read(API+"?"+new URLSearchParams({"client-id":source,"page[size]":limit,"disable-facets":"true",
    query:words.join(" AND ")+filter}));
  return verifiedPage(response?.data,limit,hit=>record(hit,source,host),page);
}
