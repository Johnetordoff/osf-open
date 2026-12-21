// Emit a single file for offline use. Redirect stdout to save the HTML.
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {publicationAssets} from './gateway-page.mjs';
const logo=await readFile(new URL('../../marketing/finder-logos/master.png',import.meta.url));
if(createHash('sha256').update(logo).digest('hex')!=='052928257b6d02b97af1711ab7a6f64dc9320c4adbbd5bf498d293649f81d93c')
  throw Error('Unrecognized brand asset');
process.stdout.write((await publicationAssets(logo)).offline);
