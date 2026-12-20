"""Offline checks for the generated portable and Claude local marketplace."""
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import tempfile

from build import HERE, ROOT, DIRECTORY, profiles, data, generate


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def run(root, key):
    meta = read(root/'plugin.json')
    name = root.name
    assert name == meta["name"] == read(root/'.claude-plugin/plugin.json')['name']
    interface = meta['extensions']['com.openai']['interface']
    assert 0<len(interface['shortDescription'])<=30
    for field in ['logo','logoDark','composerIcon','composerIconDark']:
        assert (root/interface[field]).read_bytes().startswith(b'\x89PNG')
    assert (root/'skills'/name/'SKILL.md').is_file()
    for path,var in [('mcp.json','PLUGIN_ROOT'),('.mcp.json','CLAUDE_PLUGIN_ROOT')]:
        mcp=read(root/path)['mcpServers'][name]
        assert mcp['command']=='node' and mcp['args']==['${'+var+'}/scripts/server.mjs']
    payload=[]
    def send(method,**params):
        payload.append(dict(jsonrpc='2.0',id=len(payload)+1,method=method,params=params))
    def call(tool,**args):
        send('tools/call',name=tool,arguments=args)
    send('initialize',protocolVersion='2025-06-18')
    send('tools/list')
    call('modify_record')
    common=name==DIRECTORY
    prefix='university' if common else name[11:].replace('-','_')
    scope={'source':key} if common else {}
    call(prefix+'_record',id='?',**scope)
    call(prefix+'_search',query='secret=abc',**scope)
    call(prefix+'_search',query='test',source='S9090909090909090909')
    call(prefix+'_search',query='test',limit=1,**scope)
    call(prefix+'_record',id='10.18130/V3/DEMO' if key=='uva' else 'W1234',**scope)
    if common:
        call('find_repositories',query='TUScholarShare',country='US')
        call('university_search',query='test',source='S4377196340')
    proc=subprocess.run(['node','--import',str(HERE/'fixture.mjs'),'scripts/server.mjs'],
        cwd=root,input=''.join(json.dumps(q)+'\n' for q in payload),text=True,capture_output=True,
        check=True,timeout=20,env={**os.environ,'FIXTURE_SOURCE':key})
    out=list(map(json.loads,proc.stdout.splitlines()))
    assert [x['id'] for x in out]==list(range(1,len(payload)+1))
    assert out[0]['result']['serverInfo']['version']==meta['version']
    tools=out[1]['result']['tools']
    assert len(tools)==(3 if common else 2) and all(t['annotations']['readOnlyHint'] for t in tools)
    assert out[2]['error']['code']==-32602 and all(out[n]['result']['isError'] for n in [3,4,5])
    hit=out[6]['result']['structuredContent']
    record=out[7]['result']['structuredContent']
    assert hit['source']==record['source']==key and hit['records'][0]['id']==record['record']['id']
    if common:
        assert out[8]['result']['structuredContent']['results'][0]['id']==key
        assert out[9]['result']['isError']


if __name__=='__main__':
    rows=data()
    sources={r['id']:r for r in rows}
    assert len(rows)==len(sources)>10000
    assert all(r['route']=='Directory only' for r in rows if 'opendata.pku.edu.cn' in r['url'])
    assert sources['S4377196806']['slug']=='finder-for-harvard-dataverse'
    run(ROOT,'S4306402624')
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/'market'
        generate(out)
        expected={r['slug'] for r in profiles()}
        for catalog in ['.agents/plugins/marketplace.json','.claude-plugin/marketplace.json']:
            entries=read(out/catalog)['plugins']
            assert len(entries)==len(expected) and {p['name'] for p in entries}==expected
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            jobs=[]
            for r in profiles():
                assert sources[r['id']]['slug']==r['slug']
                jobs.append(pool.submit(run,out/'plugins'/r['slug'],r['id']))
            for job in jobs:
                job.result()
        print('Offline MCP search and record verification passed for the directory and',len(jobs),'profiles.')
