// Build the same gateway for Pages and a single, self-contained offline file.
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const load=name=>readFile(new URL(name,import.meta.url),'utf8');
export async function publicationAssets(logo){
  const [css,js,directory,catalog,template,init]=await Promise.all([
    'gateway.css','gateway.js','institutions.json','gateway-labels.json','publish.html','publish.js'
  ].map(load));
  const choices=JSON.parse(directory).map(({discovery,...c})=>c);
  const data=JSON.stringify({institutions:choices,locales:JSON.parse(catalog)}).replaceAll('<','\\u003c');
  const code=js+'\nconst {institutions,locales}='+data+';\n';
  const html=template.replace('/* gateway styles */',()=>css)
    .replace('<!-- owl -->',()=>'<img src="data:image/png;base64,'+logo.toString('base64')+'" alt="" width="52" height="52">');
  const offlineJS=code+init;
  const hash=createHash('sha256').update(offlineJS).digest('base64');
  const offline=html.replace('<!-- policy -->',()=>`<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'sha256-${hash}'; base-uri 'none'; form-action 'none'">`)
    .replace('<script type="module" src="/review/publish.mjs"></script>',()=>'<script>'+offlineJS+'</script>');
  const assets={
    '/review/publish':['text/html; charset=utf-8',html],
    '/review/gateway.mjs':['text/javascript; charset=utf-8',code+'export {mountGateway,institutions,locales};'],
    '/review/publish.mjs':['text/javascript; charset=utf-8',"import {mountGateway,institutions,locales} from './gateway.mjs';\n"+init]
  };
  return {assets,offline,css};
}
