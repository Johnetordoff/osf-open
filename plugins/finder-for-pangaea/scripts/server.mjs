import {serveDataCite} from './datacite.mjs';

await serveDataCite({
  key: 'pangaea',
  name: 'PANGAEA',
  idHelp: 'A PANGAEA DOI or doi.org link. Only public DataCite metadata is available.',
  client: 'pangaea.repository',
  prefix: '10.1594',
  pattern: /^10\.1594\/pangaea\.\d{1,12}$/i,
  canonical: doi => doi.toUpperCase(),
  titleOnly: true,
  timeout: 18000
});
