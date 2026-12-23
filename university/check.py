"""Offline checks for the generated portable and Claude local marketplace."""
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from build import HERE, ROOT, DIRECTORY, build, profiles, data, generate

sys.path.insert(0,str(HERE.parent/'scripts'))
from r1_repositories import completed  # noqa: E402


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def run(root, key, sources=None):
    meta = read(root/'plugin.json')
    name = root.name
    mirror=read(root/'.claude-plugin/plugin.json')
    assert name == meta["name"] == mirror["name"]
    assert all(meta[k]==mirror[k] for k in ["description","version","keywords","author"])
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
    call(prefix+'_record',id='10.18130/V3/DEMO' if key=='uva' else '10.1234/demo' if '.' in key else 'W1234',**scope)
    if common:
        call('find_repositories',query='TUScholarShare',country='US')
        call('university_search',query='test',source='S4377196340')
    private=['private@example.org','client_secret=sample','  Bearer sample','X-Amz-Signature=sample',
             'api-key=sample','view_only: sample','https://example.invalid/','access_token=sample',
             'https://www.aiddata.org','www.aiddata.org/path','www.aiddata.org?token=sample',
             'www.aiddata.org:443','user@www.aiddata.org','www..aiddata.org']
    first_denial=len(payload)
    for value in private:
        call(prefix+'_search',query=value,**scope)
        if common:
            call('find_repositories',query=value)
    call(prefix+'_search',query='www.aiddata.org',**scope)
    call(prefix+'_search',query='a'*121,**scope)
    if common:
        call('find_repositories',query='a'*301)
    after_denials=len(payload)
    if common:
        for profile in profiles():
            call('find_repositories',query=profile['slug'],country=profile['country'])
            call('find_repositories',query=profile['id'])
        for query in ['MIT','NYU','Temple University','ETH Zürich']:
            call('find_repositories',query=query)
        for page in [1,2]:
            call('find_repositories',query='University',page=page)
        directory_cases={
            'www.aiddata.org':'fairsharing_::a33f5792b2a9a51ddd0111b3ac6e0e76',
            'WWW.ABDN.AC.UK':'re3data_____::e0a115538333d6754bf725f5744684f7',
            sources['S4306402498']['name']:'S4306402498',
            sources['S4306513423']['name']:'S4306513423',
            'ETH Zu\u0308rich':'S7407051236',
            'Lehigh University':'S7407055445',
            'Lehigh Preserve':'S7407055445',
            'preserve.lehigh.edu':'S7407055445',
            'preserve.lib.lehigh.edu':'opendoar____::a8166da05c5a094f7dc03724b41886e5',
        }
        for value in directory_cases:
            call('find_repositories',query=value)
        call('find_repositories',query='𐐀'*300)
    proc=subprocess.run(['node','--import',str(HERE/'fixture.mjs'),'scripts/server.mjs'],
        cwd=root,input=''.join(json.dumps(q)+'\n' for q in payload),text=True,capture_output=True,
        check=True,timeout=20,env={**os.environ,'FIXTURE_SOURCE':key})
    assert proc.stderr.splitlines()==['fixture_requests=2'],(name,proc.stderr)
    out=list(map(json.loads,proc.stdout.splitlines()))
    assert [x['id'] for x in out]==list(range(1,len(payload)+1))
    assert out[0]['result']['serverInfo']['version']==meta['version']
    tools=out[1]['result']['tools']
    expected={prefix+'_search',prefix+'_record'}
    if common: expected.add('find_repositories')
    assert len(tools)==len(expected) and {t['name'] for t in tools}==expected
    assert all(t['annotations']['readOnlyHint'] and not t['annotations']['destructiveHint'] for t in tools)
    guide=(root/'README.md').read_text(encoding='utf-8')
    assert all(tool in guide for tool in expected),(name,'guide omits tool')
    assert all(msg['result']['isError'] for msg in out[first_denial:after_denials]),name
    assert out[2]['error']['code']==-32602 and all(out[n]['result']['isError'] for n in [3,4,5])
    hit=out[6]['result']['structuredContent']
    record=out[7]['result']['structuredContent']
    assert hit['source']==record['source']==key and hit['records'][0]['id']==record['record']['id']
    assert hit['omittedCount']==0 and not hit['warnings']
    assert hit['records'][0]['title']==record['record']['title']=='Demo'
    assert hit['records'][0]['url']==record['record']['url']
    assert record['record']['authorCount'] is None
    if common:
        queries={t['name']:t['inputSchema']['properties']['query'] for t in tools if 'query' in t['inputSchema']['properties']}
        assert queries['find_repositories']['maxLength']==300 and queries['university_search']['maxLength']==120
        extra=iter(row['result']['structuredContent'] for row in out[after_denials:])
        for profile in profiles():
            by_slug,by_key=next(extra),next(extra)
            assert by_slug['results'][0]['localFinder']==profile['slug'],profile['slug']
            assert by_key['total']==1 and by_slug['results'][0]==by_key['results'][0]
        for expected_id in ['S4306400425','S7407052293','S4306402624','S7407051236']:
            assert next(extra)['results'][0]['id']==expected_id
        first,second=next(extra),next(extra)
        assert first['hasMore'] and first['total']==second['total']
        assert len({r['id'] for page in [first,second] for r in page['results']})==20
        for expected_id in directory_cases.values():
            assert next(extra)['results'][0]['id']==expected_id,expected_id
        assert next(extra)['total']==0
        assert out[8]['result']['structuredContent']['results'][0]['id']==key
        assert out[9]['result']['isError']


if __name__=='__main__':
    rows=data()
    sources={r['id']:r for r in rows}
    assert len(rows)==len(sources)>10000
    assert all(r['route']=='Directory only' for r in rows if 'opendata.pku.edu.cn' in r['url'])
    assert sources['S4377196806']['slug']=='finder-for-harvard-dataverse'
    run(ROOT,'S4306402624',sources)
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
            # Built apart from the 29 profiles. The brand gate still applies before an OpenAI listing.
            for r in completed():
                build(Path(d)/'completed',r)
                jobs.append(pool.submit(run,Path(d)/'completed'/r['slug'],r['id']))
            for job in jobs:
                job.result()
        print('Offline MCP search and record verification passed for the directory and',len(jobs),'profiles.')
