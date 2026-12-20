"""No upstream search calls. Test configured MCP transport discovery only."""
import concurrent.futures,json,pathlib,urllib.request,urllib.error,time
ROOT=pathlib.Path(__file__).resolve().parent
G=json.loads((ROOT/'gemini-settings.merge.json').read_text())['mcpServers']; C=json.loads((ROOT/'claude-mcp.merge.json').read_text())['mcpServers']; assert {k:v['httpUrl'] for k,v in G.items()}=={k:v['url'] for k,v in C.items()}
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**kw): return None
opener=urllib.request.build_opener(NoRedirect)
def probe(entry):
 key,conf=entry;result={'name':key,'endpoint':conf['httpUrl'],'checked_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'pass':False}
 def call(method,params=None,notify=False):
  p={'jsonrpc':'2.0','method':method,'params':params or {}}
  if not notify:p['id']=1
  req=urllib.request.Request(conf['httpUrl'],data=json.dumps(p).encode(),headers={'Content-Type':'application/json','Accept':'application/json, text/event-stream','X-Finder-Test':'registry-qa'})
  with opener.open(req,timeout=15) as r:raw=r.read(100000);return r.status,json.loads(raw) if raw else None
 try:
  h,i=call('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'Configuration QA','version':'1'}});assert h==200 and i['result']['serverInfo']['version']=='0.3.0'; assert call('notifications/initialized',notify=True)[0]==202
  h,t=call('tools/list');assert h==200 and {x['name'] for x in t['result']['tools']}=={'search','lookup'} and all(x['annotations']['readOnlyHint'] for x in t['result']['tools']);result['pass']=True
 except Exception as e:result['error']=str(e)[:200] or type(e).__name__
 print(key,result['pass'],flush=True);return result
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as e: results=list(e.map(probe,G.items()))
(ROOT/'connection-readback.json').write_text(json.dumps(results,indent=2)+'\n')
assert all(r['pass'] for r in results)
