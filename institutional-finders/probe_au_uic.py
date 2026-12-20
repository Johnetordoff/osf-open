import json,urllib.request,urllib.parse,urllib.error
for name,prefix,doi,title in [('AU','10.57912','10.57912/30483305','Discussion Guide for Community'),('UIC','10.25417','10.25417/uic.25653189','School Nurse Information Needs')]:
    for path in ['/dois/'+doi,'/dois?'+urllib.parse.urlencode({'query':f'prefix:{prefix} AND titles.title:"{title}"','page[size]':'5','page[number]':'1'})]:
        out={'provider':name,'kind':'search' if '?' in path else 'exact'}
        try:
            req=urllib.request.Request('https://api.datacite.org'+path,headers={'Accept':'application/json','User-Agent':'OpenScholarshipFinder/1.0 (+https://github.com/Johnetordoff/osf-open)'})
            with urllib.request.urlopen(req,timeout=12) as r:
                out['status']=r.status
                data=json.load(r).get('data',[])
                rows=data if isinstance(data,list) else [data]
                out['rows']=[{'id':x.get('id'),'type':x.get('type'),'state':x.get('attributes',{}).get('state'),'url':x.get('attributes',{}).get('url'),'title':x.get('attributes',{}).get('titles',[])[0].get('title') if x.get('attributes',{}).get('titles') else None} for x in rows[:5]]
        except urllib.error.HTTPError as e: out['status']=e.code
        except Exception as e: out['error']=type(e).__name__
        print(json.dumps(out),flush=True)
