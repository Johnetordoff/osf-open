"""One bounded anonymous public metadata probe; no credentials or raw payloads."""
import json, urllib.request, urllib.parse, urllib.error
providers=[("FIU","https://dataverse.fiu.edu","10.34703/gzx1-9v95/KAVZFP"),("GMU","https://dataverse.orc.gmu.edu","10.13021/ORC2020/XXLVXM")]
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw): return None
opener=urllib.request.build_opener(NoRedirect())
for name,origin,doi in providers:
    routes=[("dataverse",origin+"/api/datasets/:persistentId/?"+urllib.parse.urlencode({"persistentId":"doi:"+doi})),("datacite","https://api.datacite.org/dois/"+"/".join(urllib.parse.quote(s,safe="") for s in doi.split("/")))]
    for route,url in routes:
        out={"provider":name,"route":route}
        try:
            req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"OpenScholarshipFinder/1.0 (+https://github.com/Johnetordoff/osf-open)"})
            with opener.open(req,timeout=12) as response:
                out["status"]=response.status
                raw=response.read(8000001)
                if len(raw)>8000000: raise ValueError("size")
                body=json.loads(raw)
                if route=="datacite":
                    row=body.get("data",{});a=row.get("attributes",{})
                    out.update({"row_type":row.get("type"),"id":row.get("id"),"doi":a.get("doi"),"state":a.get("state"),"type":a.get("types",{}).get("resourceTypeGeneral"),"url":a.get("url")})
                else:
                    a=body.get("data",{});v=a.get("latestVersion",{})
                    out.update({"status_value":body.get("status"),"persistentUrl":a.get("persistentUrl"),"datasetVersionState":v.get("versionState"),"identifier":a.get("identifier"),"authority":a.get("authority")})
        except urllib.error.HTTPError as e: out["status"]=e.code
        except Exception as e: out["error"]=type(e).__name__
        print(json.dumps(out),flush=True)
