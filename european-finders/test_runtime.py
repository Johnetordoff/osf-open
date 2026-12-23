import unittest,json,tempfile,sqlite3
from http.client import IncompleteRead
from unittest.mock import patch
from urllib.error import HTTPError
from pathlib import Path
from runtime import Finder,PROFILES,LOCALES,rpc,public_query,Failure,SharedRateGate,safe_link
class Tests(unittest.TestCase):
    def test_profiles_and_locales(self):
        self.assertEqual(len(PROFILES),10)
        for k,p in PROFILES.items():
            f=Finder(k)
            for locale in p['locales']:
                self.assertEqual(set(LOCALES[locale]),{'search','record','browse','limited','guide'})
                self.assertEqual(public_query(p['terms'][locale]),p['terms'][locale])
                tools=rpc(f,{'id':1,'method':'tools/list'})['result']['tools']
                self.assertEqual(tools[0]['inputSchema']['properties']['locale']['enum'],p['locales'])
    def test_privacy(self):
        def no_fetch(*args): self.fail('private or invalid input reached transport')
        for key in PROFILES:
            f=Finder(key,transport=no_fetch)
            for q in ['Bearer private-fixture','client_secret=private-fixture','view_only: private-fixture','api-key:private-fixture','Authorization: Basic private-fixture','password = private-fixture','private-fixture@example.invalid','https://example.invalid/private-fixture','X-Amz-Signature=private-fixture']:
                self.assertEqual(f.invoke('search',{'query':q})['error'],'invalid_public_keyword')
            self.assertIn('error',f.invoke('record',{'id':'https://foo.invalid'}))
            self.assertIn('error',f.invoke('search',{'query':'climate','locale':'zz'}))
    def test_fixture_and_metrics(self):
        doc={'uuid':'12345678-1234-1234-1234-123456789abc','handle':'123/456','type':'item','name':'Synthetic title','metadata':{'dc.contributor.author':[{'value':'Example Author'}]}}
        payload=json.dumps({'_embedded':{'searchResult':{'_embedded':{'objects':[{'_embedded':{'indexableObject':doc}}]},'page':{'totalElements':1}}}}).encode()
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'counts.sqlite'
            f=Finder('barcelona',db,True,lambda *_:payload)
            r=f.invoke('search',{'query':'clima','locale':'ca'})
            self.assertEqual(r['data']['records'][0]['id'],doc['uuid']);self.assertEqual(r['label'], LOCALES['ca']['search'])
            f.next_request=0
            f.transport=lambda *_:json.dumps(doc).encode()
            self.assertEqual(f.invoke('record',{'id':doc['uuid'],'locale':'es'})['data']['title'],doc['name'])
            f.next_request=0
            self.assertEqual(f.invoke('record',{'id':'12345678-1234-1234-1234-123456789abd'})['error'],'identity_mismatch_or_missing')
            with sqlite3.connect(db) as c:
                rows=c.execute('select provider,operation,locale,outcome,traffic,n from metrics').fetchall()
                self.assertEqual(len(rows),3);self.assertTrue(all(r[4]=='local_qa' for r in rows))
                columns=[r[1] for r in c.execute('pragma table_info(metrics)')]
                self.assertEqual(columns,['day','provider','operation','locale','outcome','latency','traffic','n'])
    def test_oai_subsumption(self):
        f=Finder('heidelberg',transport=lambda *_:b'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><ListRecords/></OAI-PMH>')
        f.p={**f.p,'kind':'oai','endpoint':f.p['direct_endpoint']}
        a=f.invoke('search',{'query':'Forschung','locale':'de'})
        self.assertFalse(a['data']['complete']);self.assertEqual(a['data']['scope'],'one_recent_oai_page_title_author_filter')
        self.assertEqual(a['data']['notice'],LOCALES['de']['limited'])
    def test_dropped_response_does_not_stop_the_server(self):
        with patch('runtime.build_opener') as opener:
            opener.return_value.open.return_value.__enter__.return_value.read.side_effect=IncompleteRead(b'')
            r=rpc(Finder('freiburg'),{'id':1,'method':'tools/call','params':{'name':'freiburg_search','arguments':{'query':'climate'}}})
            self.assertTrue(r['result']['isError']);self.assertIn('network',r['result']['content'][0]['text'])
    def test_lund_joins_several_words_as_a_valid_query(self):
        sent=[]
        def capture(url,params,xml):
            sent.append(params['q']);return b'{"hits":[],"total":0}'
        for query in ['climate change','klimat',"women's  health"]:
            self.assertNotIn('error',Finder('lund',transport=capture).invoke('search',{'query':query}))
        self.assertEqual(sent,['"climate" and "change"','"klimat"','"women\'s" and "health"'])
    def test_one_malformed_record_keeps_its_neighbours(self):
        good={'id':1,'titles':[{'value':'Good'}]};bad={'id':2,'titles':[{'value':'Bad'}],'publication_year':None}
        data=Finder('freiburg',transport=lambda *_:json.dumps({'docs':[good,bad]}).encode()).invoke('search',{'query':'climate'})['data']
        self.assertEqual(([r['id'] for r in data['records']],data['omittedCount']),(['1'],1))
        self.assertIsNone(safe_link('https://[broken'))
    def test_provider_cooldown(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'qa.sqlite'
            with patch('runtime.build_opener') as opener:
                opener.return_value.open.side_effect=HTTPError('https://helda.helsinki.fi/',503,'unavailable',{'Retry-After':'600'},None)
                f=Finder('helsinki',db,True)
                self.assertEqual(f.invoke('search',{'query':'klimat','locale':'sv'})['error'],'http_503')
                self.assertEqual(f.invoke('search',{'query':'climate','locale':'en'})['error'],'provider_cooldown')
                self.assertEqual(Finder('helsinki',db,True).invoke('search',{'query':'climate','locale':'en'})['error'],'provider_cooldown')
                self.assertEqual(opener.return_value.open.call_count,1)
    def test_index_scope_and_exact(self):
        p=PROFILES['trinity'];source=p['source_id'];id='dedup_wf_002::abcd'
        doc={'id':id,'mainTitle':'Synthetic climate title','authors':[{'fullName':'Example Author'}],'collectedFrom':[{'key':source}],'instances':[{'collectedFrom':{'key':source},'pids':[{'scheme':'handle','value':'2262/1234'}]}]}
        f=Finder('trinity',transport=lambda *_:json.dumps({'results':[doc],'header':{'numFound':1}}).encode())
        res=f.invoke('search',{'query':'climate','locale':'ga'})
        self.assertEqual(res['data']['records'][0]['recordURL'],'https://hdl.handle.net/2262/1234')
        self.assertFalse(res['data']['records'][0]['repositoryVersionVerified'])
        f.next_request=0
        self.assertEqual(f.invoke('record',{'id':id})['data']['id'],id)
        doc['collectedFrom']=[{'key':'other'}];f.next_request=0
        self.assertEqual(f.invoke('record',{'id':id})['error'],'source_scope')
    def test_shared_rate_gate(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'rate.sqlite'
            SharedRateGate(path).claim()
            with self.assertRaises(Failure): SharedRateGate(path).claim()
            SharedRateGate(path).defer(9999999999)
            with self.assertRaises(Failure): SharedRateGate(path).claim()
    def test_trinity_direct_not_called(self):
        f=Finder('trinity',transport=lambda *_:self.fail('direct reached transport'))
        self.assertIn('error',f.invoke('record',{'id':'oai:trinity:123'}))

if __name__=='__main__': unittest.main()
