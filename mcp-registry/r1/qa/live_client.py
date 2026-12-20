import json,re,pathlib,time,urllib.request,urllib.error,urllib.parse,html,hashlib,sys
from html.parser import HTMLParser
D=pathlib.Path(__file__).resolve().parent; OUT=D/'receipts';OUT.mkdir(exist_ok=True);BASE='https://r1-repository-mcp-finders.johnetordoff.chatgpt.site'
CFG={'mst':('050','water','en'),'unmc':('146','of','es'),'und':('154','water','fr'),'uri':('161','of','ar'),'usf':('164','of','zh'),'washu':('181','of','ru'),'wayne':('182','of','en')}
class NR(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*a,**kw):return None
opener=urllib.request.build_opener(NR)
class CanonicalLanding(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  a,b=urllib.parse.urlsplit(req.full_url),urllib.parse.urlsplit(newurl)
  if getattr(req,'_one_hop',False) or b.scheme!='https' or a.hostname!=b.hostname or b.username or b.password or b.port or b.query or b.fragment or a.path.rstrip('/')!=b.path.rstrip('/'):return None
  q=super().redirect_request(req,fp,code,msg,headers,newurl);q._one_hop=True;return q
landing_opener=urllib.request.build_opener(CanonicalLanding)
class M(HTMLParser):
 def __init__(self):super().__init__();self.t=[];self.on=False;self.meta=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='meta' and (a.get('name','').lower() in ('citation_title','dc.title','dcterms.title') or a.get('property','').lower()=='og:title'):self.meta.append(a.get('content',''))
  if tag=='title':self.on=True
 def handle_endtag(self,tag):
  if tag=='title':self.on=False
 def handle_data(self,d):
  if self.on:self.t.append(d)
def norm(s):return re.sub(r'[^\w]+',' ',html.unescape(s).casefold()).strip()
def check_page(record):
 u=record['url'];req=urllib.request.Request(u,headers={'User-Agent':'OpenScholarship-Finder/0.1 (+https://github.com/Johnetordoff/osf-open)','Accept':'text/html'})
 try:
  with landing_opener.open(req,timeout=12) as res:
   raw=res.read(900001);assert len(raw)<=900000; p=M();p.feed(raw.decode('utf-8','replace')); title=norm(record['title']);matches=[x for x in p.meta if norm(x)==title];return {'http':res.status,'url':u,'resolved_url':res.geturl(),'title_match':bool(matches) or title in norm(' '.join(p.t)), 'metadata_match':bool(matches)}
 except Exception as e:return {'http':getattr(e,'code',None),'url':u,'title_match':False,'error':str(e)[:200]}
def run(key):
 school,term,locale=CFG[key]; rec={'key':key,'campus_key':school,'remote':f'{BASE}/{key}/mcp','query':term,'locale':locale,'started_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'steps':[],'handshake':False,'search_lookup_match':False,'landing_page_match':False,'pagination_pass':False,'qualified':False}
 def rpc(method,params=None,notify=False):
  p={'jsonrpc':'2.0','method':method,'params':params or {}}
  if not notify:p['id']=len(rec['steps'])+1
  s={'request':p,'time':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())};rec['steps'].append(s)
  try:
   req=urllib.request.Request(rec['remote'],data=json.dumps(p,ensure_ascii=False).encode(),headers={'Content-Type':'application/json','Accept':'application/json, text/event-stream','X-Finder-Test':'registry-qa','MCP-Protocol-Version':'2025-11-25'})
   with opener.open(req,timeout=35) as resp:s['http']=resp.status;raw=resp.read(300000);s['response']=json.loads(raw) if raw else None
  except Exception as e:s['error']=str(e)[:200];s['http']=getattr(e,'code',None)
  return s.get('http'),s.get('response')
 try:
  h,i=rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'OSF registry QA','version':'1'}});assert h==200 and i['result']['serverInfo']['version']=='0.3.0';assert rpc('notifications/initialized',notify=True)[0]==202
  h,t=rpc('tools/list');assert h==200 and {x['name'] for x in t['result']['tools']}=={'search','lookup'} and all(x['annotations']['readOnlyHint'] for x in t['result']['tools']);rec['handshake']=True
  # Source calls strictly spaced; honor result and do not retry unchanged.
  time.sleep(2.3); h,s=rpc('tools/call',{'name':'search','arguments':{'query':term,'locale':locale}});assert h==200 and s['result']['isError'] is False,str(s)[:350];a=s['result']['structuredContent'];assert a['locale']==locale and a['records'],'empty bounded title search';assert 0<a['scanned']<=100;sample=a['records'][0];rec['sample']=sample
  time.sleep(2.3);h,l=rpc('tools/call',{'name':'lookup','arguments':{'id':sample['id'],'locale':locale}});assert h==200 and not l['result']['isError'],str(l)[:350];b=l['result']['structuredContent'];assert b['locale']==locale and len(b['records'])==1 and all(b['records'][0][k]==sample[k] for k in ['id','title','url']);rec['search_lookup_match']=True
  # Verify original public landing page title, not a PDF, redirect or generic repository UI.
  rec['page']=check_page(sample);rec['landing_page_match']=rec['page']['http']==200 and rec['page']['title_match']
  if not rec['landing_page_match']:raise AssertionError('source landing page did not match')
  if a.get('continuation'):
   time.sleep(2.3);h,p=rpc('tools/call',{'name':'search','arguments':{'query':term,'locale':locale,'continuation':a['continuation']}});assert h==200 and not p['result']['isError'],str(p)[:350];pg=p['result']['structuredContent'];assert 0<pg['scanned']<=100 and set(x['id'] for x in a['records']).isdisjoint(x['id'] for x in pg['records']);rec['pagination_pass']=True;rec['second_page_matches']=pg['count']
  else:rec['pagination_pass']=True;rec['note']='No continuation supplied by source.'
  rec['qualified']=True
 except Exception as e:rec['blocker']=str(e)[:350] or type(e).__name__
 rec['finished_utc']=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime());(OUT/f'{key}.json').write_text(json.dumps(rec,indent=2,ensure_ascii=False)+'\n')
 print(key,{k:rec[k] for k in ('handshake','search_lookup_match','landing_page_match','pagination_pass','qualified')},rec.get('blocker',''),rec.get('sample',{}).get('title',''),flush=True)
 return rec
if __name__=='__main__':
 for k in sys.argv[1:]:
  rec=run(k);
  # Stop all if the source reports a global throttle. No repeat or bypass.
  if 'throttled' in rec.get('blocker',''):break
