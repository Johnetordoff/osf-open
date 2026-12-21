import {publicationAssets} from './gateway-page.mjs';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
export async function bundleReview() {
  const read=(p)=>readFile(new URL(p,import.meta.url),'utf8');
  const assets={};
  const logo=await readFile(new URL('../../marketing/finder-logos/master.png',import.meta.url));
  if (createHash('sha256').update(logo).digest('hex')!=='052928257b6d02b97af1711ab7a6f64dc9320c4adbbd5bf498d293649f81d93c') throw Error('Unrecognized brand asset');
  const gateway=await publicationAssets(logo);
  Object.assign(assets,gateway.assets);
  assets['/review']=['text/html; charset=utf-8',(await read('index.html')).replace('/* gateway styles */',()=>gateway.css)];
  for (const name of ['engine','finder','report','runner','app'])
    assets['/review/'+name+'.mjs']=['text/javascript; charset=utf-8',await read(name+'.mjs')];
  return 'const reviewAssets='+JSON.stringify(assets)+';\n'+(await read('finder.mjs')).replace(/^export /gm,'')+'\n'+await read('host.mjs');
}
