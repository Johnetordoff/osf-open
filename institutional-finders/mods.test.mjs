// Synthetic records. Element use follows MODS 3.7 and the Tulane Digital Library guidelines.
import test from 'node:test';
import assert from 'node:assert/strict';
import {parseMODS, parseXML} from './runtime/mods.mjs';

const NS = 'http://www.loc.gov/mods/v3';
const body = p => `
  <${p}titleInfo type="alternative"><${p}title>Never the title</${p}title></${p}titleInfo>
  <${p}titleInfo usage="primary"><${p}nonSort>The</${p}nonSort><${p}title>river &amp; the city</${p}title><${p}subTitle>a study</${p}subTitle></${p}titleInfo>
  <${p}name type="personal"><${p}namePart type="given">Ada B.</${p}namePart><${p}namePart type="family">Example</${p}namePart><${p}namePart type="date">1900-1980</${p}namePart>
    <${p}role><${p}roleTerm type="code" authority="marcrelator">aut</${p}roleTerm><${p}roleTerm type="text">Author</${p}roleTerm></${p}role></${p}name>
  <${p}name><${p}namePart>Sample, Zo&#xEB;</${p}namePart><${p}role><${p}roleTerm type="text">Creator</${p}roleTerm></${p}role></${p}name>
  <${p}name type="corporate"><${p}namePart>Digitization Lab</${p}namePart><${p}role><${p}roleTerm type="text">Facsimilist</${p}roleTerm></${p}role></${p}name>
  <${p}name><${p}namePart>Unstated, R.</${p}namePart></${p}name>
  <${p}subject><${p}name><${p}namePart>Subject, Person</${p}namePart><${p}role><${p}roleTerm>author</${p}roleTerm></${p}role></${p}name><${p}titleInfo><${p}title>Subject title</${p}title></${p}titleInfo></${p}subject>
  <${p}relatedItem type="host"><${p}titleInfo><${p}title>Collection title</${p}title></${p}titleInfo><${p}name><${p}namePart>Editor, Host</${p}namePart><${p}role><${p}roleTerm>author</${p}roleTerm></${p}role></${p}name></${p}relatedItem>
  <${p}identifier type="local">fixture:1</${p}identifier><${p}identifier type="local" invalid="yes">old:1</${p}identifier>
  <${p}location><${p}url usage="primary display">https://example.invalid/fixture-1</${p}url></${p}location>`;
const expected = {title: 'The river & the city: a study', authors: ['Example, Ada B.', 'Sample, Zoë'],
  otherNames: [{name: 'Digitization Lab', roles: ['Facsimilist']}, {name: 'Unstated, R.', roles: []}], version: '3.7',
  identifiers: [{type: 'local', value: 'fixture:1'}], urls: ['https://example.invalid/fixture-1']};
const plain = `<mods xmlns="${NS}" version="3.7">${body('')}</mods>`;

test('default, mods: and arbitrary prefixes give the same record', () => {
  assert.deepEqual(parseMODS('<?xml version="1.0"?>\n' + plain), [expected]);
  for (const p of ['mods', 'm']) assert.deepEqual(parseMODS(`<${p}:mods xmlns:${p}="${NS}" version="3.7">${body(p + ':')}</${p}:mods>`), [expected]);
});

test('collections and delivery wrappers keep every record; an empty one is empty', () => {
  assert.equal(parseMODS(`<modsCollection xmlns="${NS}">${plain}${plain}</modsCollection>`).length, 2);
  assert.deepEqual(parseMODS(`<r:record xmlns:r="urn:wrapper"><r:metadata>${plain}</r:metadata></r:record>`), [expected]);
  assert.deepEqual(parseMODS(`<modsCollection xmlns="${NS}"/>`), []);
});

test('elements of another namespace are ignored, even with the same local name', () => {
  assert.deepEqual(parseMODS('<mods><titleInfo><title>No namespace</title></titleInfo></mods>'), []);
  const [r] = parseMODS(`<mods xmlns="${NS}" xmlns:x="urn:x"><x:titleInfo><x:title>Wrong</x:title></x:titleInfo><titleInfo><title>Right</title></titleInfo></mods>`);
  assert.equal(r.title, 'Right');
  assert.deepEqual(r.authors, []);
});

test('comments, CDATA and quoted angle brackets', () => {
  const [r] = parseMODS(`<mods xmlns="${NS}"><!-- <titleInfo> --><titleInfo displayLabel="a > b"><title><![CDATA[R & D <1>]]></title></titleInfo></mods>`);
  assert.equal(r.title, 'R & D <1>');
});

test('a record without its own title is refused, never given a related one', () => {
  for (const inner of ['', '<titleInfo type="alternative"><title>Other</title></titleInfo>', '<relatedItem><titleInfo><title>Host</title></titleInfo></relatedItem>'])
    assert.throws(() => parseMODS(`<mods xmlns="${NS}">${inner}</mods>`), /schema/);
});

test('unsafe or malformed XML is refused', () => {
  for (const xml of ['', 'text', null, '<a>', '<a></b>', '<a/><b/>', '<a b="1" b="2"/>', '<p:a/>', '<a>&unknown;</a>', '<a>&#0;</a>', '<a> & </a>',
    '<a b=1/>', '<a><!-- </a>', '<!DOCTYPE a [<!ENTITY x "y">]><a>&x;</a>', '<a>'.repeat(70) + '</a>'.repeat(70)])
    assert.throws(() => parseXML(xml), /schema/, String(xml).slice(0, 40));
});
