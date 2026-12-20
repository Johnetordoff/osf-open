"""Sequential index QA for the five repository-scoped OpenAIRE candidates."""
from pathlib import Path
import argparse, subprocess, sys,json,time

root=Path(__file__).resolve().parent
terms={'amsterdam':('nl','klimaat'),'heidelberg':('de','Klima'),'milan':('it','clima'),'leiden':('nl','klimaat'),'trinity':('ga','Gaeilge')}
a=argparse.ArgumentParser();a.add_argument('--packages',type=Path,default=root/'packages-011');a.add_argument('--db',type=Path,default=root/'qa.sqlite');a.add_argument('--output',type=Path,default=root/'qa-index.json');args=a.parse_args()
out=[]
for key,(loc,term) in terms.items():
 folder=args.packages/('finder-for-'+key)
 proc=subprocess.Popen([sys.executable,str(folder/'runtime.py'),key,'--qa','--metrics',str(args.db)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 seq=[0]
 def tool(op,args):
  seq[0]+=1;proc.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq[0],'method':'tools/call','params':{'name':key+'_'+op,'arguments':args}},ensure_ascii=False)+'\n');proc.stdin.flush()
  raw=json.loads(proc.stdout.readline());assert raw['id']==seq[0]
  return json.loads(raw['result']['content'][0]['text'])
 row={'provider':key,'localeResults':{},'record':None}
 first=None;stop=False
 for l,q in [(loc,term),('en','climate')]:
  r=tool('search',{'query':q,'limit':3,'locale':l})
  if 'error' in r:
   row['localeResults'][l]={'error':r['error']};stop=True;print(key,l,r['error'],flush=True);break
  docs=r['data']['records'];row['localeResults'][l]={'matches':len(docs),'scope':r['data']['scope'],'label':r['label']}
  if docs and not first: first=(docs[0],l)
  print(key,l,'matches',len(docs),flush=True)
  time.sleep(2.2)
 if first and not stop:
  d,l=first;r=tool('record',{'id':d['id'],'locale':l})
  if 'error' in r: row['record']={'error':r['error']};stop=True
  else:row['record']={'match':r['data']['id']==d['id'] and r['data']['title']==d['title'] and r['data']['recordURL']==d['recordURL'],'id':d['id'],'title':d['title'],'recordURL':d['recordURL'],'repositoryVersionVerified':r['data']['repositoryVersionVerified']}
  print(key,'record',row['record'],flush=True)
 proc.stdin.close();proc.wait(timeout=5);out.append(row)
 args.output.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
 if stop:break
 time.sleep(2.2)
