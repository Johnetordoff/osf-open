import json,urllib.request,urllib.error,time,sys,pathlib,concurrent.futures
ROOT=pathlib.Path(__file__).resolve().parent
BASE='https://european-mcp-finders.johnetordoff.chatgpt.site'
PROFILE_FILE=ROOT/'profiles.json' if (ROOT/'profiles.json').exists() else ROOT.parent/'eu-finders/profiles.json'
PROFILES=json.loads(PROFILE_FILE.read_text())
OUT=ROOT/'receipts';OUT.mkdir(exist_ok=True)
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**kw):return None
opener=urllib.request.build_opener(NoRedirect)
def test(key,full):
 p=PROFILES[key];locale=p['locales'][0];term={'trinity':'climate','milan':'clima','leiden':'klimaat'}.get(key,p['terms'][locale]);url=f'{BASE}/{key}/mcp';steps=[];receipt={'key':key,'url':url,'locale':locale,'started_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'steps':steps,'passed':False}
 def rpc(method,params=None,notify=False):
  call={'jsonrpc':'2.0','method':method,'params':params or {}}
  if not notify:call['id']=len(steps)+1
  step={'request':call,'request_time_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())};steps.append(step)
  t=time.monotonic()
  try:
   req=urllib.request.Request(url,data=json.dumps(call,ensure_ascii=False).encode(),headers={'Content-Type':'application/json','Accept':'application/json, text/event-stream','MCP-Protocol-Version':'2025-11-25','X-Finder-Test':'registry-qa'})
   with opener.open(req,timeout=25) as r:
    step['http']=r.status;raw=r.read(500000);step['response']=json.loads(raw) if raw else None
  except urllib.error.HTTPError as e:step['http']=e.code;step['error']='HTTP '+str(e.code)
  except Exception as e:step['error']=type(e).__name__
  step['elapsed_ms']=round((time.monotonic()-t)*1000)
  return step.get('response',{}),step.get('http',0)
 try:
  a,h=rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'OSF Independent QA Client','version':'1'}})
  assert h==200 and a['result']['serverInfo']['version']=='0.3.0'
  _,h=rpc('notifications/initialized',notify=True);assert h==202
  a,h=rpc('tools/list');assert h==200 and set(x['name'] for x in a['result']['tools'])=={'search','lookup'}
  assert all(x['annotations']['readOnlyHint'] for x in a['result']['tools'])
  assert all(locale in x['inputSchema']['properties']['locale']['enum'] for x in a['result']['tools'])
  receipt['handshake_passed']=True
  if full:
   a,h=rpc('tools/call',{'name':'search','arguments':{'query':term,'locale':locale,'limit':3 if p['kind']=='openaire' else 1}})
   assert h==200 and not a['result']['isError'], 'search returned error: '+str(a.get('result',{}).get('content',[]))[:200]
   s=a['result']['structuredContent'];assert s['locale']==locale and 1<=len(s['records'])<= (3 if p['kind']=='openaire' else 1),'no bounded record'
   record=s['records'][0];assert record['url'].startswith('https://')
   time.sleep(2.2)
   a,h=rpc('tools/call',{'name':'lookup','arguments':{'id':record['id'],'locale':locale}})
   assert h==200 and not a['result']['isError'],'lookup returned error: '+str(a.get('result',{}).get('content',[]))[:200]
   t=a['result']['structuredContent'];assert t['locale']==locale and len(t['records'])==1;assert all(record[k]==t['records'][0][k] for k in ['title','id','url'])
   receipt['record']={k:record[k] for k in ['id','title','url']};receipt['passed']=True
 except Exception as e:receipt['blocker']=str(e)[:300] or type(e).__name__
 file=OUT/f'{key}-{"full" if full else "handshake"}.json';file.write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n')
 print(key,'handshake=',receipt.get('handshake_passed',False),'end-to-end=',receipt['passed'],receipt.get('record',{}).get('title',''),receipt.get('blocker',''),flush=True)
 return receipt
if __name__=='__main__':
 mode=sys.argv[1]
 if mode=='handshake':
  with concurrent.futures.ThreadPoolExecutor(max_workers=3) as e:list(e.map(lambda k:test(k,False),PROFILES))
 elif mode=='direct':
  with concurrent.futures.ThreadPoolExecutor(max_workers=3) as e:list(e.map(lambda k:test(k,True),[k for k,v in PROFILES.items() if v['kind']!='openaire']))
 elif mode=='index':
  keys=sys.argv[2:]
  if not keys or len(keys)>2 or any(PROFILES.get(k,{}).get('kind')!='openaire' for k in keys):raise SystemExit('Supply one or two indexed keys; confirm shared quota has capacity before invocation.')
  for k in keys:
   result=test(k,True)
   if not result['passed']:break
   time.sleep(2.2)
