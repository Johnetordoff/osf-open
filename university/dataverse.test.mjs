import assert from 'node:assert/strict';
import test from 'node:test';
import {dataverse} from '../plugins/finder-for-university-repositories/scripts/dataverse.mjs';

const id = '10.18130/V3/FIXTURE';
const url = 'https://doi.org/' + id;
const origin = 'https://dataverse.lib.virginia.edu';
const args = {query: 'river & lakes', limit: 1};
const item = {
  type: 'dataset', name: 'River <b>Survey</b>', published_at: '2025-01-04', global_id: 'doi:' + id,
  authors: ['A. Author'], url: origin + '/dataset.xhtml?persistentId=' + encodeURIComponent('doi:' + id),
  description: 'private'
};
const fields = [
  {typeName: 'title', value: 'River Survey'},
  {typeName: 'author', value: [{authorName: {value: 'A. Author'}}]},
  {typeName: 'datasetContact', value: 'private'}
];
const version = {
  datasetPersistentId: item.global_id, versionState: 'RELEASED', releaseTime: '2025-01-04T14:30:00Z',
  versionNumber: 1, versionMinorNumber: 0, metadataBlocks: {citation: {fields}},
  files: [{name: 'private', url: 'https://example.invalid/?token=private'}]
};
const ok = data => ({status: 'OK', data});
const search = changes => dataverse('uva', args, async () => ok({items: [{...item, ...changes}]}));
const lookup = changes => dataverse('uva', {id}, async () => ok({...version, ...changes}));

test('UVA keyword to exact release uses two fixed routes and exposes only citation data', async () => {
  const requests = [];
  const read = async path => {
    requests.push(path);
    return requests.length === 1 ? ok({items: [item]}) : ok(version);
  };
  const [hit] = await dataverse('uva', args, read);
  assert.deepEqual(hit, {id, url, title: 'River Survey', authors: ['A. Author'], authorCount: 1, date: '2025-01-04'});
  const records = await dataverse('uva', {id: hit.id}, read);
  assert.deepEqual(records, [{...hit, version: '1.0', date: version.releaseTime}]);
  assert.deepEqual(requests, [
    origin + '/api/search?q=river+%26+lakes&type=dataset&fq=publicationStatus%3APublished&per_page=1',
    origin + '/api/datasets/:persistentId/versions/:latest-published?persistentId=doi%3A10.18130%2FV3%2FFIXTURE&excludeFiles=true'
  ]);
});

test('only UVA is enabled and invalid inputs never reach a provider', async () => {
  const read = () => assert.fail('no provider request expected');
  for (const key of ['pku', 'harvard', 'UVA', origin, '__proto__', ['uva']]) {
    await assert.rejects(dataverse(key, args, read), /invalid/);
  }
  for (const invalid of [null, [], {}, {id, limit: 1}, {...args, page: 2}, {...args, id},
    {id: '10.18170/DVN/TEST'}, {id: '10.18130/../BAD'}, {id: url + '?token=x'}, {id: 'doi:doi:' + id},
    ...[0, 4, 1.5, true, '2'].map(limit => ({...args, limit})),
    ...['*', '', 'x'.repeat(121), 'x\n', 'name@example.org', 'https://example.org', 'token=private',
      '10.7910/DVN/TEST'].map(query => ({...args, query}))]) {
    await assert.rejects(dataverse('uva', invalid, read), /invalid/);
  }
});

test('search rejects wrong provider, malformed records and conflicting origin or DOI', async () => {
  for (const bad of [{type: 'file'}, {name: ' <b></b> '}, {global_id: 'doi:10.7910/DVN/OTHER'},
    {global_id: 'doi:10.18130/V3/../OTHER'}, {url: 'https://other.invalid/' + id},
    {url: url + '?token=x'}, {url: item.url + '&x=1'}, {url: url + 'DIFFERENT'},
    {authors: [{}]}, {name: 'https://example.invalid/?token=x'}, {published_at: 'unknown'}]) {
    await assert.rejects(search(bad), /schema/);
  }
  for (const changes of [{published_at: null}, {versionState: 'DRAFT'}, {version_state: 'DEACCESSIONED'}]) {
    await assert.rejects(search(changes), /unavailable/);
  }
  for (const malformed of [null, {}, ok(null), ok({items: [null]}), ok({items: [item, item]})]) {
    await assert.rejects(dataverse('uva', args, async () => malformed), /schema/);
  }
  await assert.rejects(dataverse('uva', {...args, limit: 2}, async () => ok({items: [item, item]})), /schema/);
  assert.deepEqual(await dataverse('uva', args, async () => ok({items: []})), []);
});

test('exact release requires a matching DOI, valid version and one public title', async () => {
  for (const changes of [{datasetPersistentId: 'doi:10.18130/V3/OTHER'}, {datasetPersistentURL: url + '?token=x'},
    {versionNumber: 0}, {versionNumber: '1'}, {versionMinorNumber: -1}, {versionMinorNumber: 0.1},
    {versionNumber: true}, {versionNumber: 2 ** 53}, {metadataBlocks: null},
    {metadataBlocks: {citation: {fields: [fields[0], fields[0]]}}}]) {
    await assert.rejects(lookup(changes), /schema/);
  }
  await assert.rejects(lookup({versionState: 'DRAFT'}), /unavailable/);
  for (const input of [url, 'doi:' + id.toLowerCase()]) {
    const [record] = await dataverse('uva', {id: input}, async () => ok(version));
    assert.equal(record.id, id);
  }
});

test('provider errors propagate once without exposing internal messages or trying another route', async () => {
  let calls = 0;
  const busy = new Error('busy');
  await assert.rejects(dataverse('uva', args, async () => {calls++; throw busy;}), e => e === busy);
  assert.equal(calls, 1);
  await assert.rejects(dataverse('uva', {id}, async () => ({status: 'ERROR', message: 'private'})),
    {message: 'unavailable'});
});

test('one restricted row cannot hide a verified published dataset',async()=>{
  const page={};
  const records=await dataverse('uva',{...args,limit:2},async()=>ok({items:[
    {...item,versionState:'DRAFT'},item
  ]}),page);
  assert.equal(records.length,1);
  assert.equal(records[0].id,id);
  assert.equal(page.omittedCount,1);
  assert.equal(page.warnings.length,1);
  await assert.rejects(search({published_at:'2025-02-29'}),/schema/);
  await assert.rejects(search({name:'access_token=example'}),/schema/);
  const [long]=await search({authors:Array.from({length:16},(_,i)=>'Author '+i)});
  assert.equal(long.authorCount,16);
  assert.equal(long.authors.length,12);
});
