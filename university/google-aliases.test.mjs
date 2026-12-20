import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';

test('Antigravity compact university tools preserve canonical Gemini schemas and scope',()=>{
  const temp=mkdtempSync(join(tmpdir(),'osf-agy-alias-'));
  try{
    const out=join(temp,'build');
    const build=spawnSync('python3',['-B','university/build.py','--output',out,'--source','S7407051236'],{encoding:'utf8',timeout:15000});
    assert.equal(build.status,0,build.stderr);
    const slug='finder-for-eth-zurich-research-collection';
    const cwd=join(out,'plugins',slug);
    function run(flag, names){
      const requests=[
        {jsonrpc:'2.0',id:1,method:'tools/list'},
        {jsonrpc:'2.0',id:2,method:'tools/call',params:{name:names[0],arguments:{}}},
        {jsonrpc:'2.0',id:3,method:'tools/call',params:{name:'other_research_search',arguments:{query:'test'}}}
      ];
      const p=spawnSync('node',['scripts/server.mjs',...flag],{cwd,input:requests.map(x=>JSON.stringify(x)).join('\n')+'\n',encoding:'utf8',timeout:15000});
      assert.equal(p.status,0,p.stderr);
      const [list,invalid,unknown]=p.stdout.trim().split('\n').map(JSON.parse);
      assert.deepEqual(list.result.tools.map(t=>t.name),names);
      assert.equal(invalid.result.isError,true);
      assert.equal(unknown.error.code,-32602);
      return list.result.tools;
    }
    const original=run([],['eth_zurich_research_collection_search','eth_zurich_research_collection_record']);
    const compact=run(['--antigravity-tool-aliases'],['repo_search','repo_record']);
    const shape=tools=>tools.map(({name,...t})=>t);
    assert.deepEqual(shape(original),shape(compact));
    assert.ok(compact.every(t=>('mcp_'+slug+'_r_'+t.name).length<=64));
    assert.ok(original.every(t=>t.annotations.readOnlyHint&&!t.annotations.destructiveHint));
  }finally{rmSync(temp,{recursive:true,force:true})}
});
