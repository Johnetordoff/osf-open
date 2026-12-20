"""Bounded read-only live source qualifier, QA metrics only; no adoption."""
import json,urllib.request,urllib.parse,urllib.error,time
from pathlib import Path
profiles=json.loads(Path(__file__).with_name('r1_openaire_profiles.json').read_text())
base='https://api.openaire.eu/graph/v3/research-products'
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None
opener=urllib.request.build_opener(NoRedirect())
def call(url,profile,operation):
    start=time.monotonic()
    try:
        req=urllib.request.Request(url,headers={'Accept':'application/json','User-Agent':'OpenScholarshipFinder/1.0 (+https://github.com/Johnetordoff/osf-open)'})
        with opener.open(req,timeout=12) as r:
            raw=r.read(8000001)
            if len(raw)>8000000:raise ValueError('size')
            body=json.loads(raw)
            print(json.dumps({'product':profile['key'],'operation':operation,'status':r.status,'latency_ms':round((time.monotonic()-start)*1000),'traffic':'verified_qa','phase':'source_diagnostic'}),flush=True)
            return body
    except urllib.error.HTTPError as e:
        print(json.dumps({'product':profile['key'],'operation':operation,'status':e.code,'traffic':'verified_qa'}),flush=True)
        if e.code in (429,503): raise SystemExit('provider cooldown; stop all remaining probes')
    except Exception as e:
        print(json.dumps({'product':profile['key'],'operation':operation,'error':type(e).__name__,'traffic':'verified_qa'}),flush=True)
    return None
def scope(row,source):
    if not isinstance(row,dict):return False
    return any(p.get('key')==source for p in row.get('collectedFrom',[]) if isinstance(p,dict)) or any((i.get('hostedBy') or {}).get('key')==source or (i.get('collectedFrom') or {}).get('key')==source for i in row.get('instances',[]) if isinstance(i,dict))
for p in profiles:
    time.sleep(1.1)
    d=call(base+'?'+urllib.parse.urlencode({'relCollectedFromDatasourceId':p['source'],'search':'research','pageSize':5,'page':1}),p,'search')
    if not isinstance(d,dict):continue
    rows=d.get('results',[])
    print(json.dumps({'product':p['key'],'result_count':len(rows),'header':d.get('header',{}).get('numFound'),'sample':[{'id':r.get('id'),'title':r.get('mainTitle'),'collectedFrom':r.get('collectedFrom'),'instances':[{'hostedBy':i.get('hostedBy'),'collectedFrom':i.get('collectedFrom'),'urls':i.get('urls'),'url':i.get('url'),'accessRight':i.get('accessRight')} for i in r.get('instances',[])[:2]]} for r in rows[:2]]}),flush=True)
    item=next((r for r in rows if scope(r,p['source']) and isinstance(r.get('id'),str) and r.get('mainTitle')),None)
    if not item:continue
    time.sleep(1.1)
    exact=call(base+'/'+urllib.parse.quote(item['id'],safe=''),p,'exact')
    passed=bool(exact and scope(exact,p['source']) and exact.get('id')==item['id'] and exact.get('mainTitle')==item.get('mainTitle'))
    print(json.dumps({'product':p['key'],'source_identity_pass':passed,'id':item['id'],'title':item['mainTitle']}),flush=True)
