import {test} from "node:test";
import assert from "node:assert/strict";
import {lookupFinder, assessFinder} from "./finder.mjs";

// Public citation fields checked against native Finder records. Provider envelopes,
// related identifiers, errors and edge cases below are synthetic, not live results.
const zenodo = {id:10916799, status:"published", doi:"10.5281/zenodo.10916799",
  metadata:{title:"Matplotlib: Visualization with Python", version:"v3.8.4"}};
const figshare = {id:35443633, is_public:true, version:2,
  doi:"10.6084/m9.figshare.35443633.v2", title:"Climatic predictors of reconstructed conception occurrence"};
const pid = "10.7910/DVN/RV80FW";
const harvard = {datasetPersistentId:"doi:" + pid, versionState:"RELEASED", versionNumber:1, versionMinorNumber:0,
  metadataBlocks:{citation:{fields:[{typeName:"title", value:"US 2020 General Official Election Results in Tabular Format"},
    {typeName:"publication",value:[{publicationURL:{value:"https://osf.io/preprints/socarxiv/kqxy8_v1/"}}]}]}}};
const get = (ref, fixture, expected) => lookupFinder(ref, async (url, opts) => {
  if (expected) assert.equal(url, expected);
  assert.equal(opts.redirect, "manual");
  assert.equal(opts.credentials, "omit");
  assert.equal(opts.referrerPolicy, "no-referrer");
  assert.deepEqual(opts.headers, {accept:"application/json"});
  return Response.json(fixture);
});
test("Zenodo verifies a specific release, excludes file links and refuses a different DOI", async () => {
  const result = await get("zenodo:10916799", {...zenodo, files:[{link:"file:private"}]},
    "https://zenodo.org/api/records/10916799");
  assert.deepEqual(result, {id:"10916799", title:zenodo.metadata.title, source:"Zenodo", doi:zenodo.doi,
    url:"https://zenodo.org/records/10916799", version:"v3.8.4", related:[]});
  await assert.rejects(get(result.url, {...zenodo, doi:"10.5281/zenodo.592536"}));
  await assert.rejects(get(result.url, {...zenodo, status:"draft"}));
  await assert.rejects(get(result.url, {...zenodo, id:[10916799]}));
  await assert.rejects(get(result.url, {...zenodo, is_published:false}));
});
test("Figshare checks the pinned version and DOI and rejects a private result", async () => {
  const result = await get("figshare:35443633.v2", figshare, "https://api.figshare.com/v2/articles/35443633/versions/2");
  assert.equal(result.id, "35443633.v2");
  assert.equal(result.url, "https://doi.org/" + figshare.doi);
  await assert.rejects(get("figshare:35443633.v3", figshare));
  await assert.rejects(get("figshare:35443633", {...figshare, doi:figshare.doi.replace(".v2", ".v3")}));
  await assert.rejects(get("figshare:35443633", {...figshare, is_public:false}));
  assert.equal((await get("https://figshare.com/articles/dataset/example/35443633/2", figshare)).id, result.id);
});
test("Harvard latest-published endpoint requires the requested public DOI", async () => {
  const dv = data => get("dataverse:" + pid, {status:"OK", data},
    "https://dataverse.harvard.edu/api/datasets/:persistentId/versions/:latest-published?persistentId=doi%3A10.7910%2FDVN%2FRV80FW");
  const item = await dv(harvard);
  assert.equal(item.version,"1.0");
  assert.equal(item.doi,pid);
  assert.deepEqual(item.related,["https://osf.io/kqxy8_v1/"]);
  await assert.rejects(dv({...harvard,versionState:"DRAFT"}));
  await assert.rejects(dv({...harvard,datasetPersistentId:"doi:10.7910/DVN/OTHER"}));
});
test("DataCite cross-checks a Finder citation, validates ID and DOI, rejects nonpublic metadata", async () => {
  const attributes = {titles:[{title:zenodo.metadata.title}], state:"findable", doi:zenodo.doi};
  const dc = overrides => get("https://doi.org/" + zenodo.doi,
    {data:{type:"dois", id:zenodo.doi, attributes:{...attributes, ...overrides}}}, "https://api.datacite.org/dois/" + zenodo.doi);
  const item = await dc({doi:zenodo.doi.toUpperCase()});
  assert.equal(assessFinder(item, {doi:zenodo.doi}).status,"match");
  await assert.rejects(dc({state:"registered"}));
  await assert.rejects(dc({doi:figshare.doi}));
});
test("Crossref relation handling cites only clean identifiers, preserves versions, never equates related work", async () => {
  const doi = "10.31235/osf.io/kqxy8_v1";
  const item = await get("crossref:" + doi, {status:"ok", message:{DOI:doi,title:["<i>Title</i>"],
    relation:{"references":[{id:"https://osf.io/h79ws/"},{id:"https://osf.io/7cpyw/?view_only=omit"},
    {id:"https://evil.example/"},{id:pid},{id:pid}]}}}, "https://api.crossref.org/works/" + doi);
  assert.equal(item.title,"Title");
  assert.deepEqual(item.related,["https://osf.io/h79ws/",pid]);
  assert.equal(assessFinder(item,{doi:"doi:" + doi}).status,"match");
  assert.equal(assessFinder(item,{doi:doi.replace("_v1","_v2")}).status,"different");
  assert.equal(assessFinder(item,{doi:pid}).status,"uncertain");
  assert.match(assessFinder(item,{registration:"h79ws"}).note,/Related/);
  assert.equal(assessFinder(item,{title:"Title"}).status,"uncertain");
  assert.equal(assessFinder(null,{}).status,"missing");
});
test("invalid or private references are rejected before any request", async () => {
  let attempted = false;
  for (const ref of [null, [], 1, {}, "zenodo:0","figshare:42.v0","https://zenodo.org/records/2?token=redacted",
    "https://internal.example/","https://doi.org.evil.example/10.1234/draft","10.1234/../../draft",
    "doi:10.1234/private%2fsecret","doi:10.1234/view_only=omit","10.1234/hey#private", "10.1234/a\n",
    "dataverse:10.7910/DVN/RV80FW&version=DRAFT", "10.1234/" + "A".repeat(230)]) {
    await assert.rejects(lookupFinder(ref, () => { attempted = true; }), /Use zenodo/);
  }
  assert.equal(attempted,false);
});
test("bounded JSON only, with no redirect follow or internal exception disclosure", async () => {
  for (const response of [new Response("blocked",{status:403}), Response.redirect("https://unknown.example/"),
    new Response("{}",{headers:{"content-type":"text/html"}}), Response.json("x".repeat(2100000)),
    Response.json({},{headers:{"content-length":"3000000"}}), null]) {
    await assert.rejects(lookupFinder("figshare:35443633", () => {
      if (!response) throw new Error("server diagnostic");
      return response;
    }), {message:"Figshare could not confirm the record. Check the public identifier or try later."});
  }
});
test("Zenodo denial allows only a separately attributed, exact public Zenodo DOI through DataCite", async () => {
  const routes = [];
  const read = (override = {}) => lookupFinder("zenodo:10916799", url => {
    routes.push(url);
    if (url.startsWith("https://zenodo.org/")) return new Response(null, {status:403});
    return Response.json({data:{type:"dois", id:zenodo.doi, relationships:{client:{data:{id:"cern.zenodo",type:"clients"}}},
      attributes:{state:"findable", doi:zenodo.doi, titles:[{title:zenodo.metadata.title}],
        url:"https://zenodo.org/doi/" + zenodo.doi, ...override}}});
  });
  const item = await read();
  assert.deepEqual(routes, ["https://zenodo.org/api/records/10916799","https://api.datacite.org/dois/10.5281/zenodo.10916799"]);
  assert.equal(item.source, "DataCite (Zenodo DOI)");
  assert.equal(item.id, "10916799");
  assert.equal(item.doi, zenodo.doi);
  await assert.rejects(read({url:"https://zenodo.org/records/592536"}));
  await assert.rejects(read({relatedIdentifiers:[{relationType:"HasVersion"}]}));
  await assert.rejects(read({state:"draft"}));
});
test("honor provider cooldown, never retry or suppress unrelated sources", async () => {
  let calls = 0;
  const blocked = () => { calls++; return new Response(null,{status:429,headers:{"Retry-After":"3600"}}); };
  await assert.rejects(lookupFinder("zenodo:10916799", blocked), e => e.status === 429 && e.retryAfter >= 3599);
  await assert.rejects(lookupFinder("zenodo:15256985", blocked), e => e.status === 429 && e.retryAfter >= 3599);
  assert.equal(calls,1);
  assert.equal((await get("figshare:35443633",figshare)).doi,figshare.doi);
});
