"""One bounded local-MCP QA pass; does not publish or affect production analytics."""
import argparse,concurrent.futures,json,subprocess,sys,time,sqlite3
from pathlib import Path
from runtime import PROFILES,ROOT
def run(key,pack,db):
    p=PROFILES[key];root=pack/('finder-for-'+key)
    proc=subprocess.Popen([sys.executable,str(root/'runtime.py'),key,'--qa','--metrics',str(db)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    seq=0
    def call(method,params):
        nonlocal seq
        seq+=1;proc.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq,'method':method,'params':params},ensure_ascii=False)+'\n');proc.stdin.flush()
        r=json.loads(proc.stdout.readline());assert r['id']==seq
        return r['result']
    def tool(op,args):
        r=call('tools/call',{'name':key+'_'+op,'arguments':args})
        return json.loads(r['content'][0]['text'])
    result={'provider':key,'kind':p['kind'],'scope':'recent page only' if p['kind']=='oai' else 'provider search','locales':{},'record':None}
    try:
        hello=call('initialize',{'protocolVersion':'2025-03-26'});result['protocol']=hello['serverInfo']['version'];assert len(call('tools/list',{})['tools'])==2
        # The four OAI providers have bounded one-page coverage, not full search.
        # These are public words from the first previously observed repository citation.
        recent={'amsterdam':'voriconazole','heidelberg':'Somatotope','milan':'Sarcopenia','leiden':'ageism'}
        first=None
        if p.get('hold'):
            r=tool('search',{'query':'climate','locale':'en'});result['hold']=r.get('error')
        else:
            for loc in p['locales']:
                term=recent.get(key,p['terms'][loc])
                r=tool('search',{'query':term,'limit':1,'locale':loc})
                if 'error' in r:
                    result['locales'][loc]={'outcome':r['error']};break
                rows=r['data']['records'];result['locales'][loc]={'outcome':'match' if rows else 'no_match','count':len(rows),'label':r['label']}
                if rows and first is None: first=(rows[0],loc)
                # For OAI use one fetch, and test remaining label-only separately offline.
                time.sleep(2.1)
                if p['kind']=='oai': break
            if first and not any(v['outcome'].startswith('http_') or v['outcome'] in ('provider_cooldown','provider_hold','network') for v in result['locales'].values()):
                row,loc=first;r=tool('record',{'id':row['id'],'locale':loc})
                if 'error' in r: result['record']={'outcome':r['error']}
                else: result['record']={'outcome':'match' if r['data']['id']==row['id'] and r['data']['title']==row['title'] else 'mismatch','id':row['id'],'title':row['title'],'url':row['recordURL']}
        # Validate corrected protocol with disallowed private input without provider request.
        bad=tool('search',{'query':'password=private-fixture','locale':'en'})
        result['privacyGuard']=bad.get('error')=='invalid_public_keyword'
        return result
    finally:
        proc.stdin.close();proc.wait(timeout=5)
def main():
    a=argparse.ArgumentParser();a.add_argument('--output',type=Path,default=ROOT/'qa-receipts.json');a.add_argument('--db',type=Path,default=ROOT/'qa.sqlite');a.add_argument('--packages',type=Path,default=ROOT/'packages-011');args=a.parse_args()
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        rows=list(pool.map(lambda k:run(k,args.packages,args.db),(k for k,p in PROFILES.items() if p['kind']!='openaire')))
    with sqlite3.connect(args.db) as c:
        metrics=c.execute('select provider,operation,locale,outcome,traffic,sum(n) from metrics group by provider,operation,locale,outcome,traffic order by provider,operation,locale').fetchall()
    result={'testedAt':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'mode':'local MCP stdio, real repository calls; not native ChatGPT','results':rows,'aggregateLocalQA':metrics,'productionAnalytics':'not deployed','publicPublication':'not submitted'}
    args.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(result,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
