// Model-free native-client compatibility probe for the reviewed local Finder.
// Run with network isolated and no provider credentials. This is not a live
// repository lookup, native model turn, package approval, or release gate pass.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {resolve} from 'node:path';

const [host, directory] = process.argv.slice(2);
assert(['deepseek-harness','gemini-cli'].includes(host) && directory);
const root = resolve(directory);
const packageName = 'finder-for-zenodo';
const expected = ['cite_zenodo_record','compare_zenodo_records','edit_draft_zenodo',
  'inspect_zenodo_record','research_brief_zenodo','search_zenodo'].sort();
function config(name=packageName) {
  return JSON.parse(execFileSync('python3',['-B',resolve(root,'scripts/configure_finder.py'),
    resolve(root,'plugins',name),'--client',host],{encoding:'utf8',timeout:10000}));
}
if (host === 'deepseek-harness') {
  // Official DeepSeek bridge's real validate/probe service, not generic MCP.
  const {Context} = await import('@deepseek-ai/cordis');
  const {McpClientHost} = await import('@deepseek-ai/dsh-mcp-client');
  const ctx = new Context();
  try {
    await ctx.plugin(McpClientHost);
    const mcp = ctx.get('mcpClientHost');
    assert(mcp,'DeepSeek native service unavailable');
    const cfg=config()[0].insert[0].config;
    const validated=mcp.validate(cfg,['qa','zenodo']);
    assert.equal(validated.reconnect.enabled,false);
    assert.equal(validated.cwd,resolve(root,'plugins',packageName));
    const long=config('finder-for-university-repositories')[0].insert[0].config;
    assert.match(long.serverName,/^[A-Za-z0-9_-]{1,32}$/);
    assert.throws(()=>mcp.validate({...long,serverName:'finder-for-university-repositories'},['qa','invalid']));
    mcp.validate(long,['qa','long']);
    const result=await mcp.probe(validated,{timeoutMs:15000,maxPages:2,maxToolNames:8});
    if (!result.ok) {
      // This namespace has no network or credentials and the only input is public
      // executable metadata; still bound and scrub the local startup diagnostic.
      const safe=String(result.message??'').replaceAll(root,'[checkout]')
        .replaceAll(process.env.HOME??'__unset__','[home]').replace(/[\x00-\x1f\x7f]/g,' ').slice(0,400);
      console.error('DeepSeek local probe failure stage:',result.stage,'diagnostic:',safe);
    }
    assert.equal(result.ok,true,'DeepSeek native connection/discovery failed');
    assert.equal(result.closeConfirmed,true,'DeepSeek native transport cleanup failed');
    assert.equal(result.truncated,false);
    assert.equal(result.serverInfo?.name,packageName);
    assert.deepEqual([...result.toolNames].sort(),expected);
    console.log('DeepSeek native bridge: schema, long-name denial/recovery, real discovery (6 tools), confirmed closure PASS. No provider lookup.');
  } finally {
    await ctx.fiber.dispose();
  }
} else {
  // The same transport implementation used by the real Gemini CLI client.
  const {createTransport} = await import('@google/gemini-cli-core');
  const {Client} = await import('@modelcontextprotocol/sdk/client/index.js');
  const cfg=config().mcpServers[packageName];
  assert.equal(cfg.trust,false);
  const context={sanitizationConfig:{enableEnvironmentVariableRedaction:true,allowedEnvironmentVariables:[],blockedEnvironmentVariables:[]},
    emitMcpDiagnostic:()=>{},isTrustedFolder:()=>false};
  await assert.rejects(()=>createTransport(packageName,cfg,false,context));
  // Only the reviewed checkout in this disposable isolated process is trusted.
  const transport=await createTransport(packageName,cfg,false,{...context,isTrustedFolder:()=>true});
  const client=new Client({name:'finder-native-qa',version:'1.0.0'});
  try {
    await client.connect(transport,{timeout:15000});
    const list=await client.listTools({}, {timeout:10000});
    assert.deepEqual(list.tools.map(t=>t.name).sort(),expected);
    assert(list.tools.every(t=>t.annotations?.readOnlyHint && t.annotations?.destructiveHint===false));
    const denial=await client.callTool({name:'search_zenodo',arguments:{}},undefined,{timeout:10000});
    assert.equal(denial.isError,true);
    await client.ping({timeout:10000});
    console.log('Gemini native transport: trust refusal, real discovery (6 read-only tools), invalid search denial and recovery PASS. No provider lookup.');
  } finally {
    await client.close();
  }
}
