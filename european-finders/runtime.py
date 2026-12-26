"""Experimental, read-only repository-scoped MCP stdio adapter. Python standard library only."""
import argparse, datetime as dt, json, os, re, sqlite3, sys, time, unicodedata
from http.client import HTTPException
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlencode, urlsplit, quote
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parent
PROFILES=json.loads((ROOT/'profiles.json').read_text())
LOCALES=json.loads((ROOT/'locales.json').read_text())
UTC=dt.timezone.utc
UUID=re.compile(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}',re.I)
PRIVATE=re.compile(r'https?://|@|bearer\s|authori[sz]ation\s*:|(?:api[-_ ]?key|password|client[-_ ]?secret|view[-_ ]?only|x-amz-signature)\s*[:=]',re.I)
OAI='{http://www.openarchives.org/OAI/2.0/}'
class Failure(Exception): pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

def public_query(q):
    if not isinstance(q,str) or not 1<=len(q.strip())<=120 or PRIVATE.search(q) or any(unicodedata.category(c).startswith('C') for c in q):
        raise Failure('invalid_public_keyword')
    if not all(c.isalnum() or c.isspace() or unicodedata.category(c).startswith('M') or c in "'’‐‑-" for c in q):
        raise Failure('invalid_public_keyword')
    return q.strip()

def text(v): return v.strip()[:600] if isinstance(v,str) else ''
def names(v): return [text(x) for x in v if text(x)][:12]
def safe_link(v):
    if not isinstance(v,str): return None
    try: u=urlsplit(v)
    except ValueError: return None
    if u.scheme!='https' or not u.hostname or u.username or u.password or u.query or u.fragment: return None
    if re.search(r'\.pdf$|/download/|/bitstreams/|/files/',u.path,re.I): return None
    return v[:1000]

def metric(db,key,op,locale,outcome,elapsed,qa):
    # A local development-only aggregate counter. Caller explicitly enables it.
    # No identities, queries, response contents, IDs, or IPs.
    if not db: return
    bucket='lt250ms' if elapsed<.25 else '250-999ms' if elapsed<1 else '1-4.99s' if elapsed<5 else '5s+'
    try:
        with sqlite3.connect(db,timeout=2) as c:
            c.execute('CREATE TABLE IF NOT EXISTS metrics(day TEXT, provider TEXT, operation TEXT, locale TEXT, outcome TEXT, latency TEXT, traffic TEXT, n INTEGER NOT NULL, PRIMARY KEY(day,provider,operation,locale,outcome,latency,traffic))')
            today=dt.datetime.now(UTC).date()
            c.execute('DELETE FROM metrics WHERE day<?',((today-dt.timedelta(days=35)).isoformat(),))
            c.execute('INSERT INTO metrics VALUES(?,?,?,?,?,?,?,1) ON CONFLICT DO UPDATE SET n=n+1',(today.isoformat(),key,op,locale,outcome,bucket,'local_qa' if qa else 'local_opt_in'))
    except (sqlite3.Error,OSError):
        pass # Research functionality must not depend on optional metrics.

class SharedRateGate:
    """A device-local, aggregate OpenAIRE budget (no user identity or research data)."""
    def __init__(self, path=None):
        self.path=Path(path) if path else Path(os.environ.get('XDG_CACHE_HOME',str(Path.home()/'.cache')))/'open-scholarship-finders'/'openaire-rate.sqlite'
    def claim(self):
        now=time.time()
        try:
            self.path.parent.mkdir(parents=True,exist_ok=True)
            with sqlite3.connect(self.path,timeout=3) as c:
                c.execute('CREATE TABLE IF NOT EXISTS calls(ts REAL NOT NULL)')
                c.execute('CREATE TABLE IF NOT EXISTS hold(until_epoch REAL NOT NULL)')
                c.execute('BEGIN IMMEDIATE')
                c.execute('DELETE FROM calls WHERE ts<=?',(now-3600,))
                if c.execute('SELECT MAX(until_epoch) FROM hold').fetchone()[0] and c.execute('SELECT MAX(until_epoch) FROM hold').fetchone()[0]>now: raise Failure('shared_provider_cooldown')
                count,last=c.execute('SELECT COUNT(*),MAX(ts) FROM calls').fetchone()
                if count>=30 or last and now-last<2: raise Failure('shared_provider_cooldown')
                c.execute('INSERT INTO calls VALUES(?)',(now,))
        except (OSError,sqlite3.Error): raise Failure('shared_gate_unavailable')
    def defer(self,until):
        try:
            with sqlite3.connect(self.path,timeout=3) as c:
                c.execute('DELETE FROM hold')
                c.execute('INSERT INTO hold VALUES(?)',(until,))
        except (OSError,sqlite3.Error): pass

class Finder:
    def __init__(self,key,db=None,qa=False,transport=None,rate_db=None):
        self.key=key;self.p=PROFILES[key];self.db=db;self.qa=qa;self.transport=transport
        self.gate=SharedRateGate(rate_db)
        self.next_request=0;self.blocked=False
        self.provider_until=0
        if self.db:
            try:
                with sqlite3.connect(self.db,timeout=2) as c:
                    c.execute('CREATE TABLE IF NOT EXISTS cooldown(provider TEXT PRIMARY KEY, until_epoch REAL NOT NULL)')
                    row=c.execute('SELECT until_epoch FROM cooldown WHERE provider=?',(key,)).fetchone()
                    if row: self.provider_until=row[0]
            except sqlite3.Error: pass
    def get(self,url,params=None,xml=False):
        if self.p.get('hold') or self.blocked: raise Failure('provider_hold')
        if time.time()<self.provider_until: raise Failure('provider_cooldown')
        if time.monotonic()<self.next_request: raise Failure('local_cooldown')
        # Fixed provider endpoint, no client-selected URLs or redirects.
        if urlsplit(url).netloc not in {urlsplit(self.p['endpoint']).netloc,urlsplit(self.p.get('direct_endpoint','')).netloc}: raise Failure('source_scope')
        indexed=urlsplit(url).netloc=='api.openaire.eu'
        if indexed and not self.transport: self.gate.claim()
        self.next_request=time.monotonic()+2
        if self.transport: raw=self.transport(url,params,xml)
        else:
            try:
                if params: url+='?'+urlencode(params)
                req=Request(url,headers={'User-Agent':'OpenScholarshipFinder/0.1 (read-only metadata QA)','Accept':'application/xml,text/xml' if xml else 'application/json'})
                with build_opener(NoRedirect()).open(req,timeout=15) as res:
                    raw=res.read(4_000_001)
            except HTTPError as e:
                if e.code in (401,403): self.blocked=True
                if e.code in (429,503):
                    delay=900 if e.code==429 else 300
                    retry=e.headers.get('Retry-After','')
                    try: delay=max(delay,int(retry))
                    except ValueError:
                        if retry:
                            try: delay=max(delay,parsedate_to_datetime(retry).timestamp()-time.time())
                            except (ValueError,TypeError,OverflowError): pass
                    self.provider_until=time.time()+delay
                    if indexed: self.gate.defer(self.provider_until)
                    if self.db:
                        try:
                            with sqlite3.connect(self.db,timeout=2) as c:
                                c.execute('INSERT INTO cooldown VALUES(?,?) ON CONFLICT(provider) DO UPDATE SET until_epoch=MAX(until_epoch,excluded.until_epoch)',(self.key,self.provider_until))
                        except sqlite3.Error: pass
                raise Failure('http_'+str(e.code))
            except (URLError,TimeoutError,OSError,HTTPException): raise Failure('network')
        if len(raw)>4_000_000: raise Failure('response_too_large')
        try:
            if xml:
                if re.search(br'<!DOCTYPE|<!ENTITY',raw,re.I): raise Failure('unsafe_xml')
                root=ET.fromstring(raw)
                if root.tag!=OAI+'OAI-PMH': raise Failure('schema')
                err=root.find(OAI+'error')
                if err is not None:
                    if err.get('code')=='noRecordsMatch': return root
                    raise Failure('oai_error')
                return root
            return json.loads(raw)
        except (ValueError,ET.ParseError): raise Failure('schema')
    def row(self,doc):
        k=self.p['kind']
        if k=='dspace':
            m=doc['metadata']; vals=lambda field:[x['value'] for x in m.get(field,[]) if isinstance(x.get('value'),str)]
            id=doc['uuid']; handle=doc['handle']
            if not UUID.fullmatch(id) or not re.fullmatch(r'[0-9.]+/[0-9A-Za-z._-]+',handle): raise Failure('schema')
            title=text(doc['name']); authors=names(vals('dc.contributor.author')); date=next(iter(vals('dc.date.issued')),None)
            langs=vals('dc.language.iso'); url='https://hdl.handle.net/'+handle
        elif k=='freidok':
            id=str(doc['id'])
            if not re.fullmatch(r'\d{1,12}',id): raise Failure('schema')
            title=text(doc['titles'][0]['value']); authors=names([x.get('value') for x in doc.get('persons',[]) if x.get('type')=='author'])
            date=doc.get('publication_year',{}).get('value');langs=[x.get('language') for x in doc['titles'] if x.get('language')]
            url='https://freidok.uni-freiburg.de/data/'+id
        else:
            id=doc['_id']
            if not UUID.fullmatch(id) or str(doc.get('isNonLuPublication','0'))!='0': raise Failure('source_scope')
            title=text(doc['mainTitle']);authors=names([x.get('fullName') for x in doc.get('author',[])])
            date=doc.get('publishingYear');langs=[x.get('languageCode') for x in doc.get('language',[]) if x.get('languageCode')]
            url='https://lup.lub.lu.se/search/publication/'+id
        if not title: raise Failure('schema')
        return dict(id=id,title=title,authors=authors,authorCountUnknown=True,date=date,sourceLanguages=langs,recordURL=url,source=self.p['name'])
    def oairow(self,e):
        h=e.find(OAI+'header')
        if h is None or h.get('status')=='deleted': return None
        id=h.findtext(OAI+'identifier','')
        if not self.id_valid(id): return None
        m=e.find(OAI+'metadata')
        if m is None: return None
        dc='{http://purl.org/dc/elements/1.1/}'; dat='{http://datacite.org/schema/kernel-4}'
        def vals(*tags): return [text(x.text) for x in m.iter() if x.tag in tags and text(x.text)]
        titles=vals(dc+'title',dat+'title')
        if not titles: return None
        ids=vals(dc+'identifier',dat+'identifier')
        urls=[safe_link(x) for x in ids]; urls=[x for x in urls if x]
        url=None
        if self.key=='heidelberg': url=self.p['site']+id.rsplit(':',1)[-1]+'/'
        if not url:
            url=next((x for x in urls if urlsplit(x).hostname in ('hdl.handle.net','handle.uba.uva.nl',urlsplit(self.p['site']).hostname)),None)
        if not url: return None
        return dict(id=id,title=titles[0],authors=names(vals(dc+'creator',dat+'creatorName')),authorCountUnknown=True,
                    date=next(iter(vals(dc+'date',dat+'publicationYear')),None),sourceLanguages=vals(dc+'language',dat+'language'),recordURL=url,source=self.p['name'])
    def indexrow(self,doc):
        source=self.p['source_id']; id=doc.get('id')
        if not isinstance(id,str) or not re.fullmatch(r'[A-Za-z0-9_]{1,30}::[A-Za-z0-9_-]{1,100}',id): raise Failure('schema')
        if not any(c.get('key')==source for c in doc.get('collectedFrom',[])): raise Failure('source_scope')
        instances=[i for i in doc.get('instances',[]) if i.get('collectedFrom',{}).get('key')==source or i.get('hostedBy',{}).get('key')==source]
        link=None
        for inst in instances:
            for pid in inst.get('pids',[]):
                handle=pid.get('value','')
                if pid.get('scheme')=='handle' and any(handle.startswith(x) for x in self.p['handle_prefixes']) and re.fullmatch(r'[0-9.]+/[A-Za-z0-9._-]+',handle):
                    link='https://hdl.handle.net/'+handle;break
            if link: break
            for u in inst.get('urls',[]):
                if not isinstance(u,str): continue
                parsed=urlsplit(u)
                if self.key=='heidelberg' and parsed.scheme in ('http','https') and parsed.netloc=='archiv.ub.uni-heidelberg.de':
                    m=re.match(r'^/volltextserver/(\d+)(?:/|$)',parsed.path)
                    if m: link=self.p['site']+m.group(1)+'/';break
                if self.key=='amsterdam' and parsed.netloc=='handle.uba.uva.nl' and parsed.scheme=='https':
                    link=safe_link(u)
                    if link: break
            if link: break
        title=text(doc.get('mainTitle'))
        if not title or not link: raise Failure('source_instance_unverifiable')
        lang=doc.get('language') or {}
        return dict(id=id,title=title,authors=names([x.get('fullName') for x in doc.get('authors',[])]),
                    authorCountUnknown=True,date=doc.get('publicationDate'),sourceLanguages=[lang['code']] if lang.get('code') else [],
                    recordURL=link,source=self.p['name'],metadataIndex='OpenAIRE Graph (CC BY)',repositoryVersionVerified=False,sourceId=source)
    def id_valid(self,id):
        if not isinstance(id,str): return False
        k=self.p['kind']
        if k=='openaire':
            if self.p.get('prefix') and id.startswith(self.p['prefix']): return re.fullmatch(r'oai:[A-Za-z0-9.:_/-]{1,180}',id) is not None
            return re.fullmatch(r'[A-Za-z0-9_]{1,30}::[A-Za-z0-9_-]{1,100}',id) is not None
        if k=='oai': return id.startswith(self.p['prefix']) and re.fullmatch(r'oai:[A-Za-z0-9.:_/-]{1,180}',id) is not None
        if k=='freidok': return re.fullmatch(r'\d{1,12}',id) is not None
        return UUID.fullmatch(id) is not None
    def search(self,q,locale,limit):
        p=self.p;k=p['kind'];endpoint=p['endpoint'];total=None
        if k=='oai':
            # OAI-PMH does not offer full keyword search. One bounded page of recently
            # modified records, no resumption token traversal or false completeness claim.
            since=(dt.datetime.now(UTC).date()-dt.timedelta(days=14)).isoformat()
            root=self.get(endpoint,{'verb':'ListRecords','metadataPrefix':p['format'],'from':since},True)
            rows=[]
            for e in root.findall('.//'+OAI+'record'):
                r=self.oairow(e)
                if r and all(w.casefold() in (r['title']+' '+' '.join(r['authors'])).casefold() for w in q.split()): rows.append(r)
            return dict(records=rows[:limit],scope='one_recent_oai_page_title_author_filter',total=None,complete=False,notice=LOCALES[locale]['limited'])
        if k=='openaire':
            j=self.get(endpoint,{'search':q,'relCollectedFromDatasourceId':p['source_id'],'pageSize':limit})
            docs=j['results'];rows=[];skipped=0
            for d in docs[:limit]:
                try: rows.append(self.indexrow(d))
                except (Failure,KeyError,TypeError,ValueError,AttributeError): skipped+=1
            return dict(records=rows,scope='source_scoped_openaire_index',total=j.get('header',{}).get('numFound'),omittedCount=skipped,complete=False,notice='Indexed public metadata; repository version and access not independently verified.',attribution='OpenAIRE Graph, CC BY')
        if k=='dspace':
            j=self.get(endpoint+'/discover/search/objects',{'query':q,'size':limit})
            sr=j['_embedded']['searchResult']; docs=[x['_embedded']['indexableObject'] for x in sr.get('_embedded',{}).get('objects',[]) if x.get('_embedded',{}).get('indexableObject',{}).get('type')=='item'];total=sr.get('page',{}).get('totalElements')
        elif k=='freidok':
            j=self.get(endpoint,{'search':q,'maxRows':limit,'maxPers':12,'lang':locale,'field':'id,link,titles,publication_year,persons,persons_stat'})
            docs=j['docs'];total=j.get('numFound')
        else:
            # LUP reads q as CQL and rejects several bare words with HTTP 400.
            words=' and '.join('"'+w+'"' for w in q.split())
            j=self.get(endpoint,{'q':words,'format':'json','limit':limit})
            docs=j['hits'];total=j.get('total')
        rows=[]; skipped=0
        for d in docs[:limit]:
            try: rows.append(self.row(d))
            except (Failure,KeyError,TypeError,ValueError,IndexError,AttributeError): skipped+=1
        return dict(records=rows,scope='provider_search',total=total,omittedCount=skipped,complete=False)
    def record(self,id,locale):
        if not self.id_valid(id): raise Failure('invalid_identifier')
        p=self.p;k=p['kind'];ep=p['endpoint']
        if k=='openaire' and id.startswith('oai:'):
            if not p.get('prefix') or p.get('direct_hold'): raise Failure('provider_hold')
            root=self.get(p['direct_endpoint'],{'verb':'GetRecord','metadataPrefix':p['format'],'identifier':id},True)
            rows=[self.oairow(e) for e in root.findall('.//'+OAI+'record')]
        elif k=='openaire':
            j=self.get(ep,{'id':id,'relCollectedFromDatasourceId':p['source_id'],'pageSize':1});rows=[self.indexrow(d) for d in j['results'][:1]]
        elif k=='oai':
            root=self.get(ep,{'verb':'GetRecord','metadataPrefix':p['format'],'identifier':id},True)
            rows=[self.oairow(e) for e in root.findall('.//'+OAI+'record')]
        elif k=='dspace': rows=[self.row(self.get(ep+'/core/items/'+quote(id,safe='')))]
        elif k=='freidok':
            j=self.get(ep,{'publicationId':id,'lang':locale,'maxRows':1,'maxPers':12,'field':'id,link,titles,publication_year,persons,persons_stat'})
            rows=[self.row(d) for d in j['docs'][:1]]
        else:
            j=self.get(ep,{'q':'id exact '+id,'format':'json','limit':1});rows=[self.row(d) for d in j['hits'][:1]]
        if len(rows)!=1 or not rows[0] or rows[0]['id']!=id: raise Failure('identity_mismatch_or_missing')
        return rows[0]
    def invoke(self,op,args):
        start=time.monotonic();locale='en';outcome='invalid'
        try:
            if not isinstance(args,dict) or set(args)-({'query','limit','locale'} if op=='search' else {'id','locale'}): raise Failure('invalid_arguments')
            locale=args.get('locale','en')
            if locale not in self.p['locales']: locale='en';raise Failure('unsupported_locale')
            if op=='search':
                q=public_query(args.get('query'));limit=args.get('limit',3)
                if type(limit)!=int or not 1<=limit<=5: raise Failure('invalid_limit')
                result=self.search(q,locale,limit)
            elif op=='record': result=self.record(args.get('id'),locale)
            else: raise Failure('invalid_operation')
            outcome='success'
            return dict(locale=locale,label=LOCALES[locale]['browse' if op=='search' and self.p['kind']=='oai' else op],sourceMetadataUntranslated=True,data=result)
        except Failure as ex:
            outcome=str(ex);return dict(error=outcome,locale=locale)
        except (KeyError,ValueError,TypeError,IndexError,AttributeError):
            outcome='schema';return dict(error=outcome,locale=locale)
        finally: metric(self.db,self.key,op,locale,outcome,time.monotonic()-start,self.qa)

def rpc(f,req):
    if not isinstance(req,dict): return None
    if 'id' not in req: return None
    id=req['id'];method=req.get('method');p=req.get('params',{})
    def reply(result): return {'jsonrpc':'2.0','id':id,'result':result}
    if method=='initialize': return reply({'protocolVersion':'2025-03-26','capabilities':{'tools':{}},'serverInfo':{'name':'finder-for-'+f.key,'version':'0.1.2'}})
    if method=='ping': return reply({})
    if method=='tools/list':
        tools=[]
        for op,required in [('search','query'),('record','id')]:
            about='Public keywords, up to 120 characters.' if op=='search' else 'The exact record ID that a search returned.'
            props={required:{'type':'string','description':about},'locale':{'type':'string','enum':f.p['locales'],'default':'en','description':'Language of the messages. Titles and IDs stay as published.'}}
            if op=='search': props['limit']={'type':'integer','minimum':1,'maximum':5,'default':3,'description':'Number of results.'}
            desc=LOCALES['en']['browse' if op=='search' and f.p['kind']=='oai' else op]
            tools.append({'name':f.key+'_'+op,'title':('Search ' if op=='search' else 'Read a record from ')+f.p['name'],'description':desc+' — '+f.p['name']+(' (OpenAIRE index; repository version unverified)' if f.p['kind']=='openaire' else ''),'inputSchema':{'type':'object','properties':props,'required':[required],'additionalProperties':False},'annotations':{'readOnlyHint':True,'destructiveHint':False,'idempotentHint':True,'openWorldHint':True}})
        return reply({'tools':tools})
    if method=='tools/call' and isinstance(p,dict) and p.get('name') in (f.key+'_search',f.key+'_record'):
        result=f.invoke(p['name'].rsplit('_',1)[-1],p.get('arguments',{}))
        return reply({'content':[{'type':'text','text':json.dumps(result,ensure_ascii=False)}],'isError':'error' in result})
    return {'jsonrpc':'2.0','id':id,'error':{'code':-32601,'message':'Unsupported method or tool'}}
def main():
    a=argparse.ArgumentParser();a.add_argument('provider',choices=PROFILES);a.add_argument('--metrics',type=Path);a.add_argument('--qa',action='store_true');a.add_argument('--opt-in',action='store_true');args=a.parse_args()
    if args.metrics and not (args.qa or args.opt_in): a.error('metrics requires explicit --qa or --opt-in')
    f=Finder(args.provider,args.metrics,args.qa)
    for line in sys.stdin:
        try:
            req=json.loads(line);r=rpc(f,req)
            if r is not None: print(json.dumps(r,ensure_ascii=False),flush=True)
        except (ValueError,TypeError,AttributeError): print(json.dumps({'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Invalid request'}}),flush=True)
if __name__=='__main__':main()
